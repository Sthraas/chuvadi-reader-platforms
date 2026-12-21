using System.Collections.Concurrent;
using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Encryption;
using Chuvadi.Pdf.IO;
using Chuvadi.Pdf.Primitives;

namespace ChuvadiReader.Core.Documents;

/// <summary>One lock a new file could get, with the files that carry it (D-223).</summary>
/// <param name="FileNames">The source files locked this way.</param>
/// <param name="Description">The lock in words: whether it opens with a password, and what it allows.</param>
/// <param name="Lock">The lock the new file is written with.</param>
public sealed record LockChoice(IReadOnlyList<string> FileNames, string Description, SaveLock Lock);

/// <summary>D-225 (2): a source's permissions forbid taking its pages into a new file, and its permissions password
/// wasn't given; nothing was written.</summary>
public sealed class AssembleNeedsOwnerException(string fileName) : InvalidOperationException(NewFileLock.AssembleNeedsOwnerText(fileName))
{
    public string FileName { get; } = fileName;
}

/// <summary>The sources of a new file are locked in different ways and no lock was chosen; nothing was written.</summary>
public sealed class LockChoiceNeededException(IReadOnlyList<LockChoice> choices) : InvalidOperationException(NewFileLock.ChoiceNeededText)
{
    public IReadOnlyList<LockChoice> Choices { get; } = choices;
}

/// <summary>
/// D-223 (replaces D-207's stop): a new file made from a locked file's pages (Merge, Split and extract, flatten,
/// everything Arrange writes) gets the same open password and permissions as its source, through
/// <see cref="SourceLock.Plan"/> with the passwords given in this run (<see cref="PdfPasswords"/>). Its permissions
/// password is the source's when that is known, otherwise a new one no one holds (as Save as does, D-210). Unlocked
/// sources add no lock. When the locked sources are locked in different ways, the person is asked which lock the
/// new file gets (<see cref="Choices"/>, <see cref="Choose"/>) before the operation runs. Nothing is ever written
/// unlocked from a locked source, and nothing decrypted is written to disk: working files get the lock too.
/// </summary>
public static class NewFileLock
{
    /// <summary>D-225 (2): why a page operation stops for a file whose permissions forbid assembling its pages.</summary>
    public static string AssembleNeedsOwnerText(string fileName) =>
        $"{fileName}'s permissions don't allow taking its pages into a new file. Its permissions password lets you go on; nothing is written without it.";

    /// <summary>D-225 (2): the file is locked and, with the passwords given in this run, its permissions forbid
    /// assembling its pages (merge, split and extract, Arrange). False for unlocked files.</summary>
    public static bool AssembleForbidden(string path)
    {
        using var doc = PdfFiles.Open(path);
        return doc.Encryption is { } e && !e.EffectiveFlags.HasFlag(PdfPermissions.Assemble);
    }

    /// <summary>D-225 (2): checks <paramref name="password"/> is the file's permissions (owner) password and keeps it
    /// for this run. Null when it is; otherwise the sentence to show.</summary>
    public static string? GiveOwnerPassword(string path, string password)
    {
        if (string.IsNullOrEmpty(password) || SourceLock.Kind(SharedRead.AllBytes(path), password) != PdfPasswordKind.Owner)
            return SourceLock.NotOwnerPassword;
        PdfPasswords.Remember(path, PdfPasswords.Both(path).Open, password);
        return null;
    }

    public const string ChoiceNeededText =
        "These files are locked in different ways, and the new file can have only one lock. Nothing was written.";

    private static readonly ConcurrentDictionary<string, (long Length, DateTime Written, string? Open, string? Owner, SaveLock? Lock)> Seen =
        new(OperatingSystem.IsLinux() ? StringComparer.Ordinal : StringComparer.OrdinalIgnoreCase);

    private static readonly ConcurrentDictionary<string, SaveLock> Chosen = new(StringComparer.Ordinal);

    private static readonly ConcurrentDictionary<string, (string? Open, string? Owner)> Made =
        new(OperatingSystem.IsLinux() ? StringComparer.Ordinal : StringComparer.OrdinalIgnoreCase);

    /// <summary>Step 3 (D-202): the locks chosen (D-223) and the files made here, for a job in a short-lived engine.</summary>
    internal static (Dictionary<string, SaveLock> Chosen, Dictionary<string, (string? Open, string? Owner)> Made) Snapshot() => (new(Chosen), new(Made));

    /// <summary>Step 3: what a job chose or made comes back here.</summary>
    internal static void Merge(IEnumerable<KeyValuePair<string, SaveLock>> chosen, IEnumerable<KeyValuePair<string, (string? Open, string? Owner)>> made)
    {
        foreach (var (k, v) in chosen) Chosen[k] = v;
        foreach (var (k, v) in made) Made[Path.GetFullPath(k)] = v;   // keyed as MadeHere looks them up (C:\x\copy.pdf for /x/copy.pdf on Windows)
    }

    /// <summary>The lock a new file from <paramref name="path"/> gets; null when the file has no lock.</summary>
    public static SaveLock? Of(string path)
    {
        var full = Path.GetFullPath(path);
        var info = new FileInfo(full);
        var (open, owner) = PdfPasswords.Both(full);
        if (Seen.TryGetValue(full, out var seen) && seen.Length == info.Length && seen.Written == info.LastWriteTimeUtc
            && seen.Open == open && seen.Owner == owner)
        {
            return seen.Lock;
        }

        SaveLock? result;
        using (var doc = PdfFiles.Open(full))
        {
            result = doc.Encryption is null ? null : SourceLock.Plan(SharedRead.AllBytes(full), open, owner, intoSource: false);
        }

        if (result is { Encryption: null }) result = null;
        Seen[full] = (info.Length, info.LastWriteTimeUtc, open, owner, result);
        return result;
    }

    /// <summary>The different locks among <paramref name="paths"/>, each with the files that carry it. Fewer than
    /// two means there is nothing to ask. A file that isn't a readable PDF (a picture on a desk, a file whose
    /// password wasn't given) adds nothing here.</summary>
    public static IReadOnlyList<LockChoice> Choices(IEnumerable<string?> paths) => Collect(paths, swallow: true);

    private static IReadOnlyList<LockChoice> Collect(IEnumerable<string?> paths, bool swallow)
    {
        var byKey = new Dictionary<string, (SaveLock Lock, List<string> Names)>(StringComparer.Ordinal);
        var order = new List<string>();
        foreach (var path in paths.Where(p => !string.IsNullOrEmpty(p)).Select(p => p!).Distinct(StringComparer.Ordinal))
        {
            SaveLock? found;
            try
            {
                found = Of(path);
            }
            catch (Exception ex) when (swallow && ex is not OperationCanceledException)
            {
                continue;   // not a PDF here, or not readable: the operation itself says what is wrong
            }

            if (found is not { Key: { } key } l) continue;
            if (!byKey.TryGetValue(key, out var entry))
            {
                entry = (l, new List<string>());
                byKey[key] = entry;
                order.Add(key);
            }

            entry.Names.Add(Path.GetFileName(path));
        }

        return order.Select(k => new LockChoice(byKey[k].Names, Describe(byKey[k].Lock), byKey[k].Lock)).ToList();
    }

    /// <summary>Notes the person's pick among <paramref name="choices"/> for the operation about to run.</summary>
    public static void Choose(IReadOnlyList<LockChoice> choices, int index) =>
        Chosen[KeyOf(choices.Select(c => c.Lock))] = choices[index].Lock;

    /// <summary>The lock for a new file made from <paramref name="paths"/>: none when no source is locked, the one
    /// lock when they share it, the chosen one when they differ.</summary>
    /// <exception cref="LockChoiceNeededException">The sources differ and nothing was chosen.</exception>
    /// <param name="assembles">The new file takes the sources' pages (merge, split and extract, Arrange): a source whose
    /// permissions forbid that stops it unless its permissions password was given (D-225 (2)). Flatten passes false.</param>
    /// <exception cref="AssembleNeedsOwnerException">A source forbids it and its permissions password wasn't given.</exception>
    public static SaveLock For(IEnumerable<string?> paths, bool assembles = true)
    {
        var list = paths.Where(p => !string.IsNullOrEmpty(p)).Select(p => p!).Distinct(StringComparer.Ordinal).ToList();
        if (assembles)
        {
            foreach (var path in list)
            {
                if (AssembleForbidden(path)) throw new AssembleNeedsOwnerException(Path.GetFileName(path));
            }
        }

        var choices = Collect(list, swallow: false);
        if (choices.Count == 0) return SaveLock.None;
        if (choices.Count == 1) return choices[0].Lock;
        return Chosen.TryGetValue(KeyOf(choices.Select(c => c.Lock)), out var chosen) ? chosen : throw new LockChoiceNeededException(choices);
    }

    /// <summary>Writes a new file: <paramref name="write"/> makes it, then it is locked in memory and written.
    /// <paramref name="working"/>: a file the app itself works from (a desk's working copy, a step of N-up), whose
    /// passwords are noted so the next step and the Reader open it.</summary>
    public static void Write(string outputPath, Action<Stream> write, SaveLock saveLock, bool working = false)
    {
        if (saveLock.Encryption is null)
        {
            using var file = File.Create(outputPath);
            write(file);
            return;
        }

        using var ms = new MemoryStream();
        write(ms);
        WriteBytes(outputPath, ms.ToArray(), saveLock, working);
    }

    /// <summary>As <see cref="Write"/>, from the finished file's bytes with no lock.</summary>
    public static void WriteBytes(string outputPath, byte[] plain, SaveLock saveLock, bool working = false)
    {
        File.WriteAllBytes(outputPath, SourceLock.Lock(plain, saveLock));
        if (saveLock.Encryption is null || !working) return;

        // The permissions password goes with a working copy only when the source's was given: a copy never
        // allows more than its source did.
        var open = string.IsNullOrEmpty(saveLock.User) ? null : saveLock.User;
        var owner = saveLock.NewOwnerPassword ? null : saveLock.Owner;
        PdfPasswords.Remember(outputPath, open, owner);
        Made[Path.GetFullPath(outputPath)] = (open, owner);
    }

    /// <summary>The passwords of a locked working copy the app wrote in this run, so its tab opens without asking.</summary>
    public static bool MadeHere(string path, out string? open, out string? owner)
    {
        var found = Made.TryGetValue(Path.GetFullPath(path), out var p);
        (open, owner) = p;
        return found;
    }

    /// <summary>The lock in words, for the question.</summary>
    public static string Describe(SaveLock saveLock)
    {
        var opens = string.IsNullOrEmpty(saveLock.User) ? "opens without a password" : "opens with its password";
        string Can(PdfPermissions flag, string what) => saveLock.Flags.HasFlag(flag) ? what : "no " + what;
        return $"{opens}; {Can(PdfPermissions.Print, "printing")}, {Can(PdfPermissions.CopyContents, "copying")}, {Can(PdfPermissions.ModifyContents, "changes")}";
    }

    private static string KeyOf(IEnumerable<SaveLock> locks) =>
        string.Join("\n", locks.Select(l => l.Key).Order(StringComparer.Ordinal));

    /// <summary>For tests.</summary>
    public static void ResetForTests()
    {
        Seen.Clear();
        Chosen.Clear();
        Made.Clear();
    }
}
