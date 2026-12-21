using ChuvadiReader.Core.Documents;

namespace ChuvadiReader.Core.Reader;

/// <summary>
/// D-207 / D-210: what every save from a PDF tab goes through. The work keeps the source as it was when it began
/// (<see cref="BeginWork"/>); a save into the source first checks the file is still that one
/// (<see cref="SourceGuard"/>), and every save keeps the source's lock (<see cref="SourceLock"/>). A save that
/// can't do both stops with a plain sentence and writes nothing.
/// </summary>
public static class TabSave
{
    /// <summary>Keeps the source as it is now for this tab's unsaved work, once (the first change). Throws
    /// <see cref="SourceChangedException"/> when the file already moved or changed since the tab opened it.</summary>
    public static SourceCopy BeginWork(ReaderTab tab)
    {
        if (tab.WorkSource is { } kept) return kept;
        if (tab.Path is null) throw new InvalidOperationException("This tab has no file.");
        return tab.WorkSource = SourceGuard.Take(tab.Path, tab.Opened);
    }

    /// <summary>Forgets the kept source (the work was saved into the file, or discarded).</summary>
    public static void EndWork(ReaderTab tab) => tab.WorkSource = null;

    /// <summary>The source bytes and lock for a save. <paramref name="intoSource"/>: the save replaces the source.</summary>
    /// <exception cref="SourceChangedException">Saving into a source that moved or changed.</exception>
    /// <exception cref="LockNeedsPasswordException">Keeping the lock needs a password the tab doesn't have.</exception>
    public static (byte[] Source, SaveLock Lock) Prepare(ReaderTab tab, bool intoSource, ChuvadiReader.Core.Engine.IViewEngine? engine = null, ChuvadiReader.Core.Engine.IJobEngine? jobs = null)
    {
        if (tab.Path is null) throw new InvalidOperationException("This tab has no file.");
        if (intoSource) SourceGuard.CheckUnchanged(tab.Path, tab.Opened, tab.WorkSource);
        var source = tab.WorkSource?.Bytes ?? SourceGuard.Take(tab.Path, tab.Opened).Bytes;
        var readWith = SourceLock.PlanReadWith(tab.Password, tab.OwnerPassword);
        var facts = Facts(tab, source, readWith, [tab.Password], engine, jobs) ?? SourceLock.Facts(() => new MemoryStream(source, writable: false), readWith, [tab.Password]);
        return (source, SourceLock.Plan(facts, tab.Password, tab.OwnerPassword, intoSource));
    }

    /// <summary>D-239 2: the tab's lock, read where the file is read: the viewing engine, from the tab's path, while the
    /// file there is still the one opened; otherwise from the tab's own copy in a job's engine. Null with no engine (the
    /// caller reads it here, as before). No bytes cross to the viewing engine and nothing is parsed in the app.</summary>
    public static LockFacts? Facts(ReaderTab tab, byte[]? source, string? readWith, IEnumerable<string?> passwords,
        ChuvadiReader.Core.Engine.IViewEngine? engine, ChuvadiReader.Core.Engine.IJobEngine? jobs)
    {
        var asked = passwords.Where(p => !string.IsNullOrEmpty(p)).Select(p => p!).Distinct(StringComparer.Ordinal).ToList();
        if (engine is not null && tab.Path is { } path && tab.Opened is { } opened && FileStamp.Of(path) == opened)
        {
            return ChuvadiReader.Core.Engine.EngineReads.Ask(engine, ChuvadiReader.Core.Engine.EngineReads.LockFacts, new ChuvadiReader.Core.Engine.LockFactsArgs(path, readWith, asked),
                ChuvadiReader.Core.Engine.ReadJson.Default.LockFactsArgs, ChuvadiReader.Core.Engine.ReadJson.Default.LockFacts, []);
        }

        if (jobs is null) return null;
        source ??= tab.WorkSource?.Bytes ?? (tab.Path is null ? null : File.ReadAllBytes(tab.Path));
        if (source is null) return null;
        return ChuvadiReader.Core.Engine.EngineJobs.AskWithData(jobs, ChuvadiReader.Core.Engine.EngineJobs.LockFacts, new ChuvadiReader.Core.Engine.LockFactsJobArgs(readWith, asked),
            ChuvadiReader.Core.Engine.JobJson.Default.LockFactsJobArgs, ChuvadiReader.Core.Engine.JobJson.Default.LockFacts, tab.FileName, default, source)?.Result;
    }

    /// <summary>The kinds of <paramref name="passwords"/> for the tab's file (D-239 2: in the engine where there is one).</summary>
    private static Func<string, Chuvadi.Pdf.Encryption.PdfPasswordKind?> Kinds(ReaderTab tab, IEnumerable<string?> passwords,
        ChuvadiReader.Core.Engine.IViewEngine? engine, ChuvadiReader.Core.Engine.IJobEngine? jobs)
    {
        if (Facts(tab, null, tab.Password, passwords, engine, jobs) is { } facts) return facts.KindOf;
        var source = tab.WorkSource?.Bytes ?? File.ReadAllBytes(tab.Path!);
        return pw => SourceLock.Kind(source, pw);
    }

    /// <summary>D-207: true when the file's permissions forbid changes and the tab doesn't hold its owner password,
    /// so Mark and the writing tools must ask for it first.</summary>
    public static bool NeedsOwnerToChange(ReaderTab tab, ChuvadiReader.Core.Engine.IViewEngine? engine = null, ChuvadiReader.Core.Engine.IJobEngine? jobs = null)
    {
        if (tab.Path is null || !string.IsNullOrEmpty(tab.OwnerPassword)) return false;
        if (Facts(tab, null, tab.Password, [], engine, jobs) is { } facts) return SourceLock.ChangesForbidden(facts);
        var source = tab.WorkSource?.Bytes ?? File.ReadAllBytes(tab.Path);
        return SourceLock.ChangesForbidden(source, tab.Password, tab.OwnerPassword);
    }

    /// <summary>Checks <paramref name="password"/> is the file's owner password and keeps it for this tab.
    /// Null when it is; otherwise the sentence to show.</summary>
    public static string? GiveOwnerPassword(ReaderTab tab, string password, ChuvadiReader.Core.Engine.IViewEngine? engine = null, ChuvadiReader.Core.Engine.IJobEngine? jobs = null)
    {
        if (tab.Path is null || string.IsNullOrEmpty(password)) return SourceLock.NotOwnerPassword;
        if (Kinds(tab, [password], engine, jobs)(password) != Chuvadi.Pdf.Encryption.PdfPasswordKind.Owner) return SourceLock.NotOwnerPassword;
        tab.OwnerPassword = password;
        PdfPasswords.Remember(tab.Path, tab.Password, password);
        return null;
    }

    /// <summary>Checks <paramref name="password"/> opens the file as its open (user) password and keeps it for this tab.</summary>
    public static string? GiveOpenPassword(ReaderTab tab, string password, ChuvadiReader.Core.Engine.IViewEngine? engine = null, ChuvadiReader.Core.Engine.IJobEngine? jobs = null)
    {
        if (tab.Path is null || string.IsNullOrEmpty(password)) return SourceLock.NotOpenPassword;
        var kind = Kinds(tab, [password, tab.Password], engine, jobs);
        if (kind(password) != Chuvadi.Pdf.Encryption.PdfPasswordKind.User) return SourceLock.NotOpenPassword;
        // The tab opened with the owner password: keep that as the owner one and this as the open one.
        if (string.IsNullOrEmpty(tab.OwnerPassword) && !string.IsNullOrEmpty(tab.Password)
            && kind(tab.Password!) == Chuvadi.Pdf.Encryption.PdfPasswordKind.Owner)
        {
            tab.OwnerPassword = tab.Password;
        }

        tab.Password = password;
        PdfPasswords.Remember(tab.Path, password, tab.OwnerPassword);
        return null;
    }
}
