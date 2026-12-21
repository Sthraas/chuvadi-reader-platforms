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

/// <summary>Arrange (step 3, piece 3): pages to compose, with the scratch folder the app uses. With
/// <paramref name="Output"/> the file is written there (its lock kept, D-223); without it the composed bytes come back.</summary>
public sealed record ComposeArgs(List<BenchPage> Pages, string? NormalizeSize, string Folder, string? Output, bool Working);

public sealed record ProtectArgs(string Source, string Output, PasswordProtectOptions Options, string? SourcePassword);

public sealed record UnprotectArgs(string Source, string Password, string Output);

public sealed record ExportArgs(string Path, string Folder, ExportFormat Format, bool AllPages, int CurrentPage, int Dpi, string? BaseName);

/// <summary>A signature's options as they cross: the time zone in its serialized form (the local zone and a custom
/// one alike).</summary>
public sealed record SignArgs(string Source, string Output, string PfxPath, string PfxPassword, string? Reason, string? Location, string? ContactInfo,
    string? FieldName, DateTimeOffset? SigningTime, SignatureBox? Box, string? TimeZone, bool HasOptions);

/// <summary>A redaction pattern as it crosses: its regex, options, time-out and pages (a rule with a validator stays in
/// the app).</summary>
public sealed record PatternWire(string Pattern, int Options, long TimeoutTicks, int[]? Pages);

public sealed record RedactArgs(string Source, string Output, Dictionary<int, List<NormBox>> Boxes, List<PatternWire> Patterns, bool GlyphOnly,
    string Overlay, double Padding);

/// <summary>Stamp (step 3, piece 5): the tab's source comes as the request's bytes, read through its lock. A header's
/// date is written in the app's culture.</summary>
public sealed record StampArgs(LockWire Lock, DeskWatermark? Watermark, DeskHeaderFooter? HeaderFooter, string FilePath, string Culture);

public sealed record RecoverArgs(string Source, string Folder);

/// <summary>Step 3, piece 8: searches that can take a while run in a job's engine, so viewing never waits behind them.</summary>
public sealed record TextSearchArgs(string Path, string Query, bool CaseSensitive, bool WholeWord, int? PageStart, int? PageEnd, int PageCount);

public sealed record PathJobArgs(string Path);

/// <summary>D-239 2: a tab's lock read from its own copy (the request's bytes), when the file on disk is no longer the one opened.</summary>
public sealed record LockFactsJobArgs(string? ReadWith, List<string> Passwords);

public sealed record YesNo(bool Yes);

/// <summary>Mark's and Protect's save: what is drawn on each page, flattened into the source. With
/// <paramref name="Lock"/> the source is the request's bytes (a tab's, through its lock) and the result comes back;
/// otherwise <paramref name="Source"/> is read and <paramref name="Output"/> written.</summary>
public sealed record MarkArgs(LockWire? Lock, string? Source, string? Output, Dictionary<int, PageRedaction> Redactions, string Overlay,
    Dictionary<int, PageText> Texts, Dictionary<int, PageImage> Images, Dictionary<int, PageShape> Shapes);

/// <summary>Bookmarks written into a tab's source (its bytes go with the request), through its lock.</summary>
public sealed record OutlineArgs(LockWire Lock, List<BookmarkNode> Nodes);

public sealed record ImposeArgs(string Input, string Output, int Rows, int Cols, double SheetW, double SheetH, double Gutter, double Margin, bool Booklet, string Folder);

public sealed record NoAnswer(bool Done = true);

[JsonSourceGenerationOptions(PropertyNamingPolicy = JsonKnownNamingPolicy.CamelCase, IncludeFields = true)]   // a freehand shape's points are tuples
[JsonSerializable(typeof(JobRequest))]
[JsonSerializable(typeof(MarkArgs))]
[JsonSerializable(typeof(TextSearchArgs))]
[JsonSerializable(typeof(PathJobArgs))]
[JsonSerializable(typeof(LockFactsJobArgs))]
[JsonSerializable(typeof(LockFacts))]
[JsonSerializable(typeof(YesNo))]
[JsonSerializable(typeof(List<RedactService.RedactSearchMatch>))]
[JsonSerializable(typeof(List<int>))]
[JsonSerializable(typeof(JobReply))]
[JsonSerializable(typeof(PressArgs))]
[JsonSerializable(typeof(PressResult))]
[JsonSerializable(typeof(FlattenArgs))]
[JsonSerializable(typeof(MergeArgs))]
[JsonSerializable(typeof(ExtractArgs))]
[JsonSerializable(typeof(SplitArgs))]
[JsonSerializable(typeof(CountAnswer))]
[JsonSerializable(typeof(ComposeArgs))]
[JsonSerializable(typeof(ImposeArgs))]
[JsonSerializable(typeof(StampArgs))]
[JsonSerializable(typeof(RecoverArgs))]
[JsonSerializable(typeof(RecoveryResult))]
[JsonSerializable(typeof(OutlineArgs))]
[JsonSerializable(typeof(ProtectArgs))]
[JsonSerializable(typeof(UnprotectArgs))]
[JsonSerializable(typeof(ExportArgs))]
[JsonSerializable(typeof(SignArgs))]
[JsonSerializable(typeof(RedactArgs))]
[JsonSerializable(typeof(NoAnswer))]
public sealed partial class JobJson : JsonSerializerContext;

/// <summary>Step 3 (D-202 A2): where writing jobs run. The host kit starts a short-lived engine for each job; null
/// means there is no engine here and the caller runs the job itself.</summary>
public interface IJobEngine
{
    /// <summary>The job's reply (<see cref="EngineJobs.Pack"/>ed: the <see cref="JobReply"/> and the job's bytes), or null
    /// when there is no engine. <paramref name="data"/> goes with the request (a file held in memory).</summary>
    byte[]? RunJob(JobRequest request, ReadOnlyMemory<byte> data, string? fileName, CancellationToken cancellationToken);
}

/// <summary>
/// Engine step 3, piece 2 (D-202 A2): writing jobs (Press, Flatten, Merge, Split, Extract so far) run in a short-lived
/// engine of their own, so a hostile file stops that engine, not the app, and viewing never waits behind a job. The
/// job is the same Core code; the app's in-memory state goes with it and what the job adds comes back.
/// </summary>
public static class EngineJobs
{
    public const string Press = "press", Flatten = "flatten", Merge = "merge", Extract = "extract", Split = "split",
        Compose = "compose", MergeFiles = "merge-files", Impose = "impose",
        Protect = "protect", Unprotect = "unprotect", Export = "export", Sign = "sign", Redact = "redact", Stamp = "stamp",
        Recover = "recover", Outline = "outline", Mark = "mark",
        RedactSearch = "redact-search", Tagged = "tagged", SourceSearch = "source-search", LockFacts = "lock-facts";

    /// <summary>App side: runs job <paramref name="name"/> in its own engine; null when there is none (the caller then
    /// runs it itself).</summary>
    public static TResult? Ask<TArgs, TResult>(IJobEngine? jobs, string name, TArgs args, JsonTypeInfo<TArgs> argsType, JsonTypeInfo<TResult> resultType,
        string? fileName, CancellationToken ct = default)
        where TResult : class
    {
        return AskWithData(jobs, name, args, argsType, resultType, fileName, ct) is { } answer ? answer.Result : null;
    }

    /// <summary>[4 bytes head length][the head as JSON][the bytes]: how a job's request and its reply carry a file.</summary>
    public static byte[] Pack(ReadOnlySpan<byte> json, ReadOnlySpan<byte> data)
    {
        var packed = new byte[4 + json.Length + data.Length];
        System.Buffers.Binary.BinaryPrimitives.WriteInt32LittleEndian(packed, json.Length);
        json.CopyTo(packed.AsSpan(4));
        data.CopyTo(packed.AsSpan(4 + json.Length));
        return packed;
    }

    internal static (ReadOnlyMemory<byte> Json, ReadOnlyMemory<byte> Data) Unpack(byte[] packed, string what)
    {
        if (packed.Length < 4) throw new InvalidDataException($"The job's {what} is empty.");
        var head = System.Buffers.Binary.BinaryPrimitives.ReadInt32LittleEndian(packed);
        if (head < 0 || head > packed.Length - 4) throw new InvalidDataException($"The job's {what} is damaged.");
        return (packed.AsMemory(4, head), packed.AsMemory(4 + head));
    }

    /// <summary>As <see cref="Ask"/>, with the bytes the job sent after its answer (a composed file, say).</summary>
    public static (TResult Result, byte[] Data)? AskWithData<TArgs, TResult>(IJobEngine? jobs, string name, TArgs args, JsonTypeInfo<TArgs> argsType,
        JsonTypeInfo<TResult> resultType, string? fileName, CancellationToken ct = default, ReadOnlyMemory<byte> data = default)
        where TResult : class
    {
        if (jobs is null) return null;
        var answer = jobs.RunJob(new JobRequest(name, JsonSerializer.Serialize(args, argsType), JobState.Capture()), data, fileName, ct);
        if (answer is null) return null;
        var (json, bytes) = Unpack(answer, "answer");
        var reply = JsonSerializer.Deserialize(json.Span, JobJson.Default.JobReply) ?? throw new InvalidDataException("The job's engine sent an empty answer.");
        reply.State.Apply();
        var result = JsonSerializer.Deserialize(reply.Result, resultType) ?? throw new InvalidDataException("The job's engine sent an empty result.");
        return (result, bytes.ToArray());
    }

    /// <summary>Engine side: takes the app's state, runs the job, and answers with its result and the state after it.</summary>
    internal static byte[] Run(byte[] packed)
    {
        var (json, input) = Unpack(packed, "request");
        var r = JsonSerializer.Deserialize(json.Span, JobJson.Default.JobRequest) ?? throw new InvalidDataException("The job's request is empty.");
        r.State.Apply();
        byte[] data = [];
        string result = r.Name switch
        {
            Compose => RunCompose(JsonSerializer.Deserialize(r.Args, JobJson.Default.ComposeArgs)!, out data),
            MergeFiles => RunMergeFiles(JsonSerializer.Deserialize(r.Args, JobJson.Default.MergeArgs)!),
            Impose => RunImpose(JsonSerializer.Deserialize(r.Args, JobJson.Default.ImposeArgs)!),
            Protect => RunProtect(JsonSerializer.Deserialize(r.Args, JobJson.Default.ProtectArgs)!),
            Unprotect => RunUnprotect(JsonSerializer.Deserialize(r.Args, JobJson.Default.UnprotectArgs)!),
            Export => RunExport(JsonSerializer.Deserialize(r.Args, JobJson.Default.ExportArgs)!),
            Sign => RunSign(JsonSerializer.Deserialize(r.Args, JobJson.Default.SignArgs)!),
            Redact => RunRedact(JsonSerializer.Deserialize(r.Args, JobJson.Default.RedactArgs)!),
            LockFacts => RunLockFacts(JsonSerializer.Deserialize(r.Args, JobJson.Default.LockFactsJobArgs)!, input.ToArray()),
            RedactSearch => RunRedactSearch(JsonSerializer.Deserialize(r.Args, JobJson.Default.TextSearchArgs)!),
            Tagged => JsonSerializer.Serialize(new YesNo(new RedactService().IsTagged(JsonSerializer.Deserialize(r.Args, JobJson.Default.PathJobArgs)!.Path)), JobJson.Default.YesNo),
            SourceSearch => RunSourceSearch(JsonSerializer.Deserialize(r.Args, JobJson.Default.TextSearchArgs)!),
            Mark => RunMark(JsonSerializer.Deserialize(r.Args, JobJson.Default.MarkArgs)!, input.ToArray(), out data),
            Recover => RunRecover(JsonSerializer.Deserialize(r.Args, JobJson.Default.RecoverArgs)!),
            Outline => RunOutline(JsonSerializer.Deserialize(r.Args, JobJson.Default.OutlineArgs)!, input.ToArray(), out data),
            Stamp => RunStamp(JsonSerializer.Deserialize(r.Args, JobJson.Default.StampArgs)!, input.ToArray(), out data),
            Press => RunPress(JsonSerializer.Deserialize(r.Args, JobJson.Default.PressArgs)!),
            Flatten => RunFlatten(JsonSerializer.Deserialize(r.Args, JobJson.Default.FlattenArgs)!),
            Merge => RunMerge(JsonSerializer.Deserialize(r.Args, JobJson.Default.MergeArgs)!),
            Extract => RunExtract(JsonSerializer.Deserialize(r.Args, JobJson.Default.ExtractArgs)!),
            Split => RunSplit(JsonSerializer.Deserialize(r.Args, JobJson.Default.SplitArgs)!),
            _ => throw new InvalidOperationException("The engine has no job called " + r.Name + "."),
        };
        return Pack(JsonSerializer.SerializeToUtf8Bytes(new JobReply(result, JobState.Capture()), JobJson.Default.JobReply), data);
    }

    private static string RunLockFacts(LockFactsJobArgs a, byte[] source) =>
        JsonSerializer.Serialize(SourceLock.Facts(() => new MemoryStream(source, writable: false), a.ReadWith, a.Passwords), JobJson.Default.LockFacts);

    private static string RunRedactSearch(TextSearchArgs a) =>
        JsonSerializer.Serialize(new RedactService().SearchAsync(a.Path, a.Query, a.CaseSensitive, a.WholeWord, a.PageStart, a.PageEnd).GetAwaiter().GetResult().ToList(),
            JobJson.Default.ListRedactSearchMatch);

    private static string RunSourceSearch(TextSearchArgs a) =>
        JsonSerializer.Serialize(BenchService.SearchPages(a.Path, a.Query, a.PageCount, CancellationToken.None).GetAwaiter().GetResult().ToList(), JobJson.Default.ListInt32);

    private static string RunMark(MarkArgs a, byte[] source, out byte[] data)
    {
        var redactions = a.Redactions.ToDictionary(kv => kv.Key, kv => kv.Value);
        var texts = a.Texts.ToDictionary(kv => kv.Key, kv => kv.Value);
        var images = a.Images.ToDictionary(kv => kv.Key, kv => kv.Value);
        var shapes = a.Shapes.ToDictionary(kv => kv.Key, kv => kv.Value);
        if (a.Lock is { } held)
        {
            data = new RedactService().FlattenAsync(source, held.ToLock(), redactions, a.Overlay, texts, images, shapes).GetAwaiter().GetResult();
        }
        else
        {
            new RedactService().FlattenToFileAsync(a.Source!, a.Output!, redactions, a.Overlay, texts, images, shapes).GetAwaiter().GetResult();
            data = [];
        }

        return Done;
    }

    private static string RunRecover(RecoverArgs a) =>
        JsonSerializer.Serialize(new RecoveryService(new SaveFolderService(new JobStorage())).RecoverAsync(a.Source, a.Folder).GetAwaiter().GetResult(),
            JobJson.Default.RecoveryResult);

    private static string RunOutline(OutlineArgs a, byte[] source, out byte[] data)
    {
        data = new OutlineService().WriteThrough(source, a.Lock.ToLock(), a.Nodes);
        return Done;
    }

    private static string RunStamp(StampArgs a, byte[] source, out byte[] data)
    {
        var culture = System.Globalization.CultureInfo.GetCultureInfo(a.Culture);
        System.Globalization.CultureInfo.CurrentCulture = culture;
        System.Globalization.CultureInfo.DefaultThreadCurrentCulture = culture;   // the stamp runs on the pool
        data = new StampService().ApplyAsync(source, a.Lock.ToLock(), a.Watermark, a.HeaderFooter, a.FilePath).GetAwaiter().GetResult();
        return Done;
    }

    private static string Done => JsonSerializer.Serialize(new NoAnswer(), JobJson.Default.NoAnswer);

    private static string RunCompose(ComposeArgs a, out byte[] data)
    {
        var composer = new BenchComposer(new JobPaths(a.Folder));
        if (a.Output is { } output)
        {
            composer.ComposeToFileAsync(a.Pages, output, default, a.NormalizeSize, a.Working).GetAwaiter().GetResult();
            data = [];
        }
        else
        {
            data = composer.ComposeAsync(a.Pages, default, a.NormalizeSize).GetAwaiter().GetResult();
        }

        return Done;
    }

    private static string RunMergeFiles(MergeArgs a)
    {
        new BenchComposer().MergeFilesAsync(a.Inputs, a.Output).GetAwaiter().GetResult();
        return Done;
    }

    private static string RunImpose(ImposeArgs a)
    {
        var composer = new BenchComposer(new JobPaths(a.Folder));
        (a.Booklet
            ? composer.ImposeBookletAsync(a.Input, a.Output, a.SheetW, a.SheetH, a.Gutter, a.Margin)
            : composer.ImposeNupAsync(a.Input, a.Output, a.Rows, a.Cols, a.SheetW, a.SheetH, a.Gutter, a.Margin)).GetAwaiter().GetResult();
        return Done;
    }

    private static string RunProtect(ProtectArgs a)
    {
        new PasswordService().ProtectAsync(a.Source, a.Output, a.Options, a.SourcePassword).GetAwaiter().GetResult();
        return Done;
    }

    private static string RunUnprotect(UnprotectArgs a)
    {
        new PasswordService().RemovePasswordAsync(a.Source, a.Password, a.Output).GetAwaiter().GetResult();
        return Done;
    }

    private static string RunExport(ExportArgs a) =>
        JsonSerializer.Serialize(new CountAnswer(new ExportService().ExportAsync(a.Path, a.Folder, a.Format, a.AllPages, a.CurrentPage, a.Dpi, a.BaseName)
            .GetAwaiter().GetResult()), JobJson.Default.CountAnswer);

    private static string RunSign(SignArgs a)
    {
        var options = a.HasOptions
            ? new CertificateSignOptions
            {
                Reason = a.Reason, Location = a.Location, ContactInfo = a.ContactInfo, FieldName = a.FieldName, SigningTime = a.SigningTime, Box = a.Box,
                TimeZone = a.TimeZone is { } zone ? TimeZoneInfo.FromSerializedString(zone) : null,
            }
            : null;
        new CertificateSignService().SignWithPfxAsync(a.Source, a.Output, a.PfxPath, a.PfxPassword, options).GetAwaiter().GetResult();
        return Done;
    }

    private static string RunRedact(RedactArgs a)
    {
        var boxes = a.Boxes.ToDictionary(kv => kv.Key, kv => (IReadOnlyList<NormBox>)kv.Value);
        var rules = a.Patterns.Select(p => new Chuvadi.Pdf.Redaction.PatternRule(
            new System.Text.RegularExpressions.Regex(p.Pattern, (System.Text.RegularExpressions.RegexOptions)p.Options, TimeSpan.FromTicks(p.TimeoutTicks)), p.Pages, null)).ToList();
        new RedactService().ApplyAsync(a.Source, a.Output, boxes, rules, a.GlyphOnly, a.Overlay, a.Padding).GetAwaiter().GetResult();
        return Done;
    }

    /// <summary>The app's scratch folder, in a job's engine.</summary>
    private sealed class JobPaths(string folder) : ChuvadiReader.Platform.IAppPaths
    {
        public string AppDataFolder => folder;

        public string WorkingFolder => folder;

        public string? DefaultSaveFolder => null;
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
