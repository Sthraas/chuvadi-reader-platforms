using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Encryption;
using Chuvadi.Pdf.IO;
using Chuvadi.Pdf.Primitives;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>D-239 2: before a tab's save, its lock is read in the viewing engine (from the tab's path, no bytes cross),
/// or from the tab's copy in a job's engine when the file on disk has changed. Every decision is the app's own.</summary>
[Collection("PdfPasswords")]
public class EngineLockTests
{
    private static string Root() => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "..", ".."));

    private static ProcessParseEngineHost Host()
    {
        var config = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Name;
        return new ProcessParseEngineHost(Path.Combine(Root(), "src", "ChuvadiReader.Engine", "bin", config, "net10.0"));
    }

    private sealed class Owner : ChuvadiReader.Platform.IPageImageOwner
    {
        public string Current => "test";
    }

    private static string Rich => Path.Combine(Root(), "tools", "PixelProof", "fixtures", "rich.pdf");

    private static string Locked(string user, string owner, PdfPermissions perms)
    {
        using var doc = PdfDocument.Open(Rich);
        var path = Path.Combine(Path.GetTempPath(), "chvd-lock-" + Guid.NewGuid().ToString("N") + ".pdf");
        using (var fs = File.Create(path)) doc.Save(fs, EncryptionOptions.Aes256(user, owner).WithPermissions(perms));
        return path;
    }

    private static ReaderTab Tab(string path, string? open, string? owner = null) => new()
    {
        Id = Guid.NewGuid().ToString("N"), Path = path, FileName = Path.GetFileName(path), Password = open, OwnerPassword = owner,
        Opened = FileStamp.Of(path),
    };

    private static string Shape(SaveLock l) => $"{l.Encryption is null}|{l.User}|{l.Key}|{l.Flags}|{l.NewOwnerPassword}|{l.OpenPassword}|{(l.NewOwnerPassword ? "new" : l.Owner)}";

    private static string Outcome(Func<SaveLock> plan)
    {
        try { return Shape(plan()); }
        catch (LockNeedsPasswordException e) { return $"asks {e.Need}: {e.Message}"; }
    }

    public static TheoryData<string, string?, string?, string?, bool> Cases => new()
    {
        { "plain", null, null, null, true },
        { "open+owner known, into the source", "u", "o", "u|o", true },
        { "open only, into the source (asks for the owner)", "u", "o", "u|", true },
        { "open only, Save as (a new owner)", "u", "o", "u|", false },
        { "opened with the owner (asks for the open one)", "u", "o", "o|", false },
        { "permissions-only lock, opened without", "", "o", "|", false },
    };

    [Theory]
    [MemberData(nameof(Cases))]
    public async Task The_save_plans_the_same_lock_with_the_engine(string what, string? user, string? owner, string? tabPasswords, bool intoSource)
    {
        var path = user is null ? Rich : Locked(user, owner!, PdfPermissions.Print | PdfPermissions.CopyContents);
        var parts = (tabPasswords ?? "|").Split('|');
        string? open = parts[0].Length > 0 ? parts[0] : null, own = parts[1].Length > 0 ? parts[1] : null;
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        using var _ = await reader.OpenAsync(Rich, "rich.pdf", null);   // the viewing engine is up, as for an open tab
        var views = new EngineViews(reader);
        var before = reader.Engine!.Requests;

        var inApp = Outcome(() => TabSave.Prepare(Tab(path, open, own), intoSource).Lock);
        var inEngine = Outcome(() => TabSave.Prepare(Tab(path, open, own), intoSource, views).Lock);
        Assert.True(reader.Engine.Requests > before, what + ": asked the engine");
        Assert.Equal(inApp, inEngine);
    }

    [Fact]
    public async Task May_it_change_and_which_password_is_which_are_the_apps_answers()
    {
        var path = Locked("u", "o", PdfPermissions.Print);   // no changes allowed
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        using var _ = await reader.OpenAsync(Rich, "rich.pdf", null);
        var views = new EngineViews(reader);

        Assert.True(TabSave.NeedsOwnerToChange(Tab(path, "u")));
        Assert.True(TabSave.NeedsOwnerToChange(Tab(path, "u"), views));
        Assert.Equal(SourceLock.NotOwnerPassword, TabSave.GiveOwnerPassword(Tab(path, "u"), "wrong", views));
        Assert.Equal(SourceLock.NotOwnerPassword, TabSave.GiveOwnerPassword(Tab(path, "u"), "u", views));   // the open one isn't the owner's
        var tab = Tab(path, "u");
        Assert.Null(TabSave.GiveOwnerPassword(tab, "o", views));
        Assert.Equal("o", tab.OwnerPassword);
        Assert.False(TabSave.NeedsOwnerToChange(tab, views));

        var byOwner = Tab(path, "o");   // opened with the owner password: the open one is asked for
        Assert.Equal(SourceLock.NotOpenPassword, TabSave.GiveOpenPassword(byOwner, "wrong", views));
        Assert.Null(TabSave.GiveOpenPassword(byOwner, "u", views));
        Assert.Equal(("u", "o"), (byOwner.Password, byOwner.OwnerPassword));
    }

    [Fact]
    public async Task A_file_changed_on_disk_is_read_from_the_tabs_copy_in_a_jobs_engine()
    {
        var path = Locked("u", "o", PdfPermissions.All);
        var tab = Tab(path, "u", "o");
        TabSave.BeginWork(tab);   // the work keeps its copy
        File.SetLastWriteTimeUtc(path, DateTime.UtcNow.AddMinutes(5));   // the file on disk is no longer the one opened

        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        using var _ = await reader.OpenAsync(Rich, "rich.pdf", null);
        var jobs = new EngineJobRunner(Host());
        var before = reader.Engine!.Requests;
        var inJob = TabSave.Prepare(tab, intoSource: false, new EngineViews(reader), jobs).Lock;
        Assert.Equal(1, jobs.Jobs);
        Assert.Equal(before, reader.Engine.Requests);   // not from the changed file
        Assert.Equal(Shape(TabSave.Prepare(tab, intoSource: false).Lock), Shape(inJob));
    }
}
