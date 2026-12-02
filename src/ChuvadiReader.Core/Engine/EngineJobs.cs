using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.Json.Serialization.Metadata;
using Chuvadi.Pdf.IO;
using Chuvadi.Pdf.Primitives;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;

namespace ChuvadiReader.Core.Engine;

/// <summary>A <see cref="SaveLock"/> as it crosses to a job's engine: its parts, the library's encryption included.</summary>
public sealed record LockWire(string? OpenPassword, bool NewOwnerPassword, string? User, string? Owner, int Flags, string? Key,
    bool Encrypted, bool Aes128, string? EncUser, string? EncOwner, int EncPermissions, bool EncryptMetadata)
{
    public static LockWire From(SaveLock l) => new(l.OpenPassword, l.NewOwnerPassword, l.User, l.Owner, (int)l.Flags, l.Key,
        l.Encryption is not null, l.Encryption?.Algorithm.ToString().Contains("128", StringComparison.Ordinal) == true,
        l.Encryption?.UserPassword, l.Encryption?.OwnerPassword, l.Encryption is { } e ? (int)FlagsOf(e.Permissions) : 0,   // the flags, not the /P mask
        l.Encryption?.EncryptMetadata ?? true);

    /// <summary>The actions a /P mask grants, read back with the library's own <see cref="EncryptionOptions.PermissionMask"/>,
    /// so <see cref="EncryptionOptions.WithPermissions"/> on the other side writes the same mask.</summary>
    internal static PdfPermissions FlagsOf(int mask)
    {
        var none = EncryptionOptions.PermissionMask(PdfPermissions.None);
        var flags = PdfPermissions.None;
        foreach (var f in Enum.GetValues<PdfPermissions>())
        {
            if (f is PdfPermissions.None || f == PdfPermissions.All) continue;
            var bits = EncryptionOptions.PermissionMask(f) & ~none;
            if (bits != 0 && (mask & bits) == bits) flags |= f;
        }

        return flags;
    }

    public SaveLock ToLock()
    {
        EncryptionOptions? enc = null;
        if (Encrypted)
        {
            enc = (Aes128 ? EncryptionOptions.Aes128(EncUser ?? string.Empty, EncOwner ?? string.Empty) : EncryptionOptions.Aes256(EncUser ?? string.Empty, EncOwner ?? string.Empty))
                .WithPermissions((PdfPermissions)EncPermissions).WithEncryptMetadata(EncryptMetadata);
        }

        return new SaveLock(OpenPassword, enc, NewOwnerPassword) { User = User, Owner = Owner, Flags = (PdfPermissions)Flags, Key = Key };
    }
}

/// <summary>The app's in-memory state a job reads, and what it adds: the passwords given (BUG-19), the lock chosen
/// for a set of files and the files made here (D-223).</summary>
public sealed record JobState(Dictionary<string, PasswordPair> Passwords, Dictionary<string, LockWire> Chosen, Dictionary<string, PasswordPair> Made)
{
    public static JobState Capture()
    {
        var (chosen, made) = NewFileLock.Snapshot();
        return new JobState(
            PdfPasswords.Snapshot().ToDictionary(p => p.Key, p => new PasswordPair(p.Value.Open, p.Value.Owner)),
            chosen.ToDictionary(c => c.Key, c => LockWire.From(c.Value)),
            made.ToDictionary(m => m.Key, m => new PasswordPair(m.Value.Open, m.Value.Owner)));
    }

    public void Apply()
    {
        PdfPasswords.Merge(Passwords.Select(p => KeyValuePair.Create(p.Key, (p.Value.Open, p.Value.Owner))));
        NewFileLock.Merge(Chosen.Select(c => KeyValuePair.Create(c.Key, c.Value.ToLock())), Made.Select(m => KeyValuePair.Create(m.Key, (m.Value.Open, m.Value.Owner))));
    }
}

/// <summary>Step 3, piece 2 (D-202 A2): a writing job, by name, with its arguments as JSON and the app's state.</summary>
public sealed record JobRequest(string Name, string Args, JobState State);

/// <summary>The job's answer as JSON, and the state as the job left it (the app takes what it added).</summary>
public sealed record JobReply(string Result, JobState State);

public sealed record PressArgs(string Path, string Folder, PressOptions? Options, long TargetBytes, NewFileNaming Naming);

public sealed record FlattenArgs(string Source, string Output, int Kinds);

public sealed record MergeArgs(List<string> Inputs, string Output);

public sealed record ExtractArgs(string Input, string Output, int Start, int Count);

public sealed record SplitArgs(string Input, string Folder);

public sealed record CountAnswer(int Count);

public sealed record NoAnswer(bool Done = true);

[JsonSourceGenerationOptions(PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase)]
[JsonSerializable(typeof(JobRequest))]
[JsonSerializable(typeof(JobReply))]
[JsonSerializable(typeof(PressArgs))]
[JsonSerializable(typeof(PressResult))]
[JsonSerializable(typeof(FlattenArgs))]
[JsonSerializable(typeof(MergeArgs))]
[JsonSerializable(typeof(ExtractArgs))]
[JsonSerializable(typeof(SplitArgs))]
[JsonSerializable(typeof(CountAnswer))]
[JsonSerializable(typeof(NoAnswer))]
public sealed partial class JobJson : JsonSerializerContext;

/// <summary>Step 3 (D-202 A2): where writing jobs run. The host kit starts a short-lived engine for each job; null
/// means there is no engine here and the caller runs the job itself.</summary>
public interface IJobEngine
{
    /// <summary>The job's reply as JSON (<see cref="JobReply"/>), or null when there is no engine.</summary>
    byte[]? RunJob(JobRequest request, string? fileName, CancellationToken cancellationToken);
}

/// <summary>
/// Engine step 3, piece 2 (D-202 A2): writing jobs (Press, Flatten, Merge, Split, Extract so far) run in a short-lived
/// engine of their own, so a hostile file stops that engine, not the app, and viewing never waits behind a job. The
/// job is the same Core code; the app's in-memory state goes with it and what the job adds comes back.
/// </summary>
public static class EngineJobs
{
    public const string Press = "press", Flatten = "flatten", Merge = "merge", Extract = "extract", Split = "split";

    /// <summary>App side: runs job <paramref name="name"/> in its own engine; null when there is none (the caller then
    /// runs it itself).</summary>
    public static TResult? Ask<TArgs, TResult>(IJobEngine? jobs, string name, TArgs args, JsonTypeInfo<TArgs> argsType, JsonTypeInfo<TResult> resultType,
        string? fileName, CancellationToken ct = default)
        where TResult : class
    {
        if (jobs is null) return null;
        var answer = jobs.RunJob(new JobRequest(name, JsonSerializer.Serialize(args, argsType), JobState.Capture()), fileName, ct);
        if (answer is null) return null;
        var reply = JsonSerializer.Deserialize(answer, JobJson.Default.JobReply) ?? throw new InvalidDataException("The job's engine sent an empty answer.");
        reply.State.Apply();
        return JsonSerializer.Deserialize(reply.Result, resultType) ?? throw new InvalidDataException("The job's engine sent an empty result.");
    }

    /// <summary>Engine side: takes the app's state, runs the job, and answers with its result and the state after it.</summary>
    internal static byte[] Run(JobRequest r)
    {
        r.State.Apply();
        string result = r.Name switch
        {
            Press => RunPress(JsonSerializer.Deserialize(r.Args, JobJson.Default.PressArgs)!),
            Flatten => RunFlatten(JsonSerializer.Deserialize(r.Args, JobJson.Default.FlattenArgs)!),
            Merge => RunMerge(JsonSerializer.Deserialize(r.Args, JobJson.Default.MergeArgs)!),
            Extract => RunExtract(JsonSerializer.Deserialize(r.Args, JobJson.Default.ExtractArgs)!),
            Split => RunSplit(JsonSerializer.Deserialize(r.Args, JobJson.Default.SplitArgs)!),
            _ => throw new InvalidOperationException("The engine has no job called " + r.Name + "."),
        };
        return JsonSerializer.SerializeToUtf8Bytes(new JobReply(result, JobState.Capture()), JobJson.Default.JobReply);
    }

    private static string RunPress(PressArgs a)
    {
        var storage = new JobStorage();
        var prefs = new PreferencesService(storage);
        prefs.SetNamingAsync(a.Naming).GetAwaiter().GetResult();
        var press = new PressService(new SaveFolderService(storage), prefs: prefs);
        var result = a.Options is { } o
            ? press.PressAsync(a.Path, a.Folder, o).GetAwaiter().GetResult()
            : press.PressToTargetAsync(a.Path, a.Folder, a.TargetBytes).GetAwaiter().GetResult();
        return JsonSerializer.Serialize(result, JobJson.Default.PressResult);
    }

    private static string RunFlatten(FlattenArgs a)
    {
        new FlattenService().FlattenToFileAsync(a.Source, a.Output, (Chuvadi.Pdf.Operations.AnnotationFlattenKinds)a.Kinds).GetAwaiter().GetResult();
        return JsonSerializer.Serialize(new NoAnswer(), JobJson.Default.NoAnswer);
    }

    private static string RunMerge(MergeArgs a)
    {
        new PdfToolsService().MergeAsync(a.Inputs, a.Output).GetAwaiter().GetResult();
        return JsonSerializer.Serialize(new NoAnswer(), JobJson.Default.NoAnswer);
    }

    private static string RunExtract(ExtractArgs a)
    {
        new PdfToolsService().ExtractRangeAsync(a.Input, a.Output, a.Start, a.Count).GetAwaiter().GetResult();
        return JsonSerializer.Serialize(new NoAnswer(), JobJson.Default.NoAnswer);
    }

    private static string RunSplit(SplitArgs a) =>
        JsonSerializer.Serialize(new CountAnswer(new PdfToolsService().SplitToFolderAsync(a.Input, a.Folder).GetAwaiter().GetResult()), JobJson.Default.CountAnswer);

    /// <summary>A job's settings live only as long as the job.</summary>
    private sealed class JobStorage : IAppStorage
    {
        private readonly Dictionary<string, string> _values = new(StringComparer.Ordinal);

        public Task<string?> GetAsync(string key, CancellationToken ct = default) => Task.FromResult(_values.TryGetValue(key, out var v) ? v : null);

        public Task SetAsync(string key, string value, CancellationToken ct = default)
        {
            _values[key] = value;
            return Task.CompletedTask;
        }
    }
}
