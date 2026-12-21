using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Encryption;
using Chuvadi.Pdf.IO;
using Chuvadi.Pdf.Primitives;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-207, BUG-19 and B-39 (Windows Test re-test, 2 Dec): encryption is never a restriction. A file unlocked in
/// its tab goes on the Arrange shelf and binds with the password already given; one not yet unlocked is asked for.</summary>
[Collection("PdfPasswords")]
public class ShelfPasswordTests : IDisposable
{
    public ShelfPasswordTests()
    {
        PdfPasswords.ForgetAll();
        NewFileLock.ResetForTests();
    }

    public void Dispose()
    {
        PdfPasswords.ForgetAll();
        NewFileLock.ResetForTests();
    }

    private sealed class Folder(string root) : ChuvadiReader.Platform.IAppPaths
    {
        public string AppDataFolder { get; } = Path.Combine(root, "data");
        public string WorkingFolder { get; } = Path.Combine(root, "work");
        public string? DefaultSaveFolder => null;
    }

    private static string Locked(string user, string owner, PdfPermissions perms)
    {
        var three = TestPdf.TempOutput();
        new PdfToolsService().MergeAsync([TestPdf.TextPage("Locked 1"), TestPdf.TextPage("Locked 2"), TestPdf.TextPage("Locked 3")], three).GetAwaiter().GetResult();
        using var doc = PdfDocument.Open(three);
        using var ms = new MemoryStream();
        doc.Save(ms, EncryptionOptions.Aes256(user, owner).WithPermissions(perms));
        return TestPdf.WriteTemp(ms.ToArray());
    }

    public static TheoryData<int> Locks => new() { (int)PdfPermissions.All, (int)(PdfPermissions.All & ~PdfPermissions.ModifyContents), (int)(PdfPermissions.Print) };

    [Theory]
    [MemberData(nameof(Locks))]
    public async Task A_file_unlocked_in_its_tab_binds_from_the_shelf_with_that_password(int perms)
    {
        var paths = new Folder(Path.Combine(Path.GetTempPath(), "chvd-b39-" + Guid.NewGuid().ToString("N")));
        Directory.CreateDirectory(ScratchFiles.Folder(paths));
        var src = Locked("open-me", "own-" + Guid.NewGuid().ToString("N"), (PdfPermissions)perms);
        var tabs = new TabsService(new ChuvadiPdfReader(), new MemoryStorage());
        var tab = await tabs.OpenAsync(src, "locked.pdf", DocumentFormat.Pdf);
        Assert.True(tab.NeedsPassword);
        await tabs.UnlockAsync(tab.Id, "open-me");
        Assert.NotNull(tab.Session);

        var shell = new ShellService();
        shell.PasswordAskHandler = _ => Task.FromResult<string?>(null);   // the permissions password isn't known
        var bench = new BenchService(new ChuvadiPdfReader(), new BenchComposer(paths), new ExportService(), paths);
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(src, "locked.pdf");
        bench.AddPageToDesk(desk.Id, idx, 2);   // out of order, and one page twice: the page-by-page way
        bench.AddPageToDesk(desk.Id, idx, 0);
        bench.AddPageToDesk(desk.Id, idx, 0);

        var ok = await shell.ConfirmPageOperationAsync([src]);
        if (!((PdfPermissions)perms).HasFlag(PdfPermissions.Assemble))
        {
            Assert.False(ok);   // D-225 (2): assembling is forbidden; its permissions password is asked for
            return;
        }

        Assert.True(ok, string.Join(" | ", shell.Messages.Select(m => m.Text)));
        var output = Path.Combine(Path.GetTempPath(), $"bound-{Guid.NewGuid():N}.pdf");
        await bench.BindDeskAsync(desk.Id, output);
        Assert.True(File.Exists(output));
        using var bound = PdfDocument.Open(output, "open-me");
        Assert.Equal(3, bound.PageCount);
        Assert.Equal(SourceLock.NewOwnerNote, bench.LastWriteNote);   // D-210: said on its own line under "Bound →"
    }

    private static BenchService Bench(out Folder paths)
    {
        paths = new Folder(Path.Combine(Path.GetTempPath(), "chvd-bug19-" + Guid.NewGuid().ToString("N")));
        Directory.CreateDirectory(ScratchFiles.Folder(paths));
        return new BenchService(new ChuvadiPdfReader(), new BenchComposer(paths), new ExportService(), paths);
    }

    [Fact]
    public async Task A_file_whose_password_isnt_known_is_asked_for_again_after_a_wrong_one_and_then_every_tool_has_it()
    {
        var src = Locked("open-me", "own", PdfPermissions.All);
        var bench = Bench(out _);
        var asked = new List<PasswordQuestion>();
        var answers = new Queue<string?>(["nope", "open-me"]);
        bench.OpenPasswordAsk = q => { asked.Add(q); return Task.FromResult(answers.Dequeue()); };

        await bench.AddSourceAsync(src, "locked.pdf");

        Assert.True(bench.HasSources);
        Assert.Equal(2, asked.Count);
        Assert.Null(asked[0].Error);
        Assert.Equal(BenchService.OpenPasswordText("locked.pdf"), asked[0].Text);
        Assert.Equal(TabsService.WrongPassword, asked[1].Error);
        Assert.Equal("open-me", PdfPasswords.Both(src).Open);   // BUG-19: the next tool doesn't ask
    }

    [Fact]
    public async Task Cancel_at_the_password_card_leaves_the_file_off_the_shelf_with_a_plain_reason()
    {
        var src = Locked("open-me", "own", PdfPermissions.All);
        var bench = Bench(out _);
        bench.OpenPasswordAsk = _ => Task.FromResult<string?>(null);
        var ex = await Assert.ThrowsAsync<BenchService.NeedsPasswordException>(() => bench.AddSourceAsync(src, "locked.pdf"));
        Assert.Equal("locked.pdf wasn't added: it needs its password.", ex.Message);
        Assert.False(bench.HasSources);

        bench.OpenPasswordAsk = null;   // nobody to ask (a test, a host without the card): the same plain reason
        await Assert.ThrowsAsync<BenchService.NeedsPasswordException>(() => bench.AddSourceAsync(src, "locked.pdf"));
    }
}
