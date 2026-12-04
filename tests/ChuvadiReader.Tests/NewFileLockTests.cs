using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Encryption;
using Chuvadi.Pdf.IO;
using Chuvadi.Pdf.Primitives;
using Chuvadi.Pdf.Text;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-223 (1): a new file made from a locked file's pages gets the same open password and permissions; when
/// the sources are locked in different ways, the person picks one, and nothing is written until they do.</summary>
[Collection("PdfPasswords")]
public class NewFileLockTests : IDisposable
{
    public NewFileLockTests()
    {
        PdfPasswords.ForgetAll();
        NewFileLock.ResetForTests();
    }

    public void Dispose()
    {
        PdfPasswords.ForgetAll();
        NewFileLock.ResetForTests();
    }

    private static string Locked(string user, string owner, PdfPermissions perms, string text = "Locked page")
    {
        using var doc = PdfDocument.Open(TestPdf.TextPage(text));
        using var ms = new MemoryStream();
        doc.Save(ms, EncryptionOptions.Aes256(user, owner).WithPermissions(perms));
        return TestPdf.WriteTemp(ms.ToArray());
    }

    private static bool Opens(string path, string password)
    {
        try
        {
            using var d = PdfDocument.Open(path, password);
            return true;
        }
        catch (PdfPasswordRequiredException)
        {
            return false;
        }
    }

    [Fact]
    public async Task Merge_with_a_locked_file_keeps_its_open_password_permissions_and_permissions_password()
    {
        var perms = PdfPermissions.All & ~PdfPermissions.CopyContents;
        var path = Locked("open-me", "own", perms);
        PdfPasswords.Remember(path, "open-me", "own");
        var output = TestPdf.TempOutput();

        await new PdfToolsService().MergeAsync([path, TestPdf.TextPage("Plain")], output);

        Assert.True(PdfDocument.RequiresPassword(output));
        using (var doc = PdfDocument.Open(output, "open-me"))
        {
            Assert.Equal(2, doc.PageCount);
            Assert.Equal(PdfPasswordKind.User, doc.Encryption!.OpenedWith);
            Assert.False(doc.Encryption.Flags.HasFlag(PdfPermissions.CopyContents));
            Assert.True(doc.Encryption.Flags.HasFlag(PdfPermissions.Print));
        }

        using var asOwner = PdfDocument.Open(output, "own");
        Assert.Equal(PdfPasswordKind.Owner, asOwner.Encryption!.OpenedWith);
    }

    [Fact]
    public async Task Split_with_only_the_open_password_keeps_the_lock_and_no_one_holds_its_permissions_password()
    {
        var perms = PdfPermissions.All & ~PdfPermissions.ModifyContents;
        var path = Locked("open-me", "own", perms);
        PdfPasswords.Remember(path, "open-me");
        var folder = Directory.CreateTempSubdirectory("chvd-split-").FullName;

        Assert.Equal(1, await new PdfToolsService().SplitToFolderAsync(path, folder));

        var part = Assert.Single(Directory.GetFiles(folder, "*.pdf"));
        Assert.True(PdfDocument.RequiresPassword(part));
        using (var doc = PdfDocument.Open(part, "open-me"))
        {
            Assert.False(doc.Encryption!.Flags.HasFlag(PdfPermissions.ModifyContents));
        }

        Assert.False(Opens(part, "own"));   // a copy never gives more than its source did
    }

    [Fact]
    public async Task Flatten_keeps_the_lock()
    {
        var path = Locked("open-me", "own", PdfPermissions.All);
        PdfPasswords.Remember(path, "open-me");
        var output = TestPdf.TempOutput();
        await new FlattenService().FlattenToFileAsync(path, output);
        Assert.True(PdfDocument.RequiresPassword(output));
        Assert.True(Opens(output, "open-me"));
    }

    [Fact]
    public async Task Sources_locked_differently_write_nothing_until_one_lock_is_chosen()
    {
        var a = Locked("a-pw", "own-a", PdfPermissions.All, "File A");
        var b = Locked("b-pw", "own-b", PdfPermissions.All & ~(PdfPermissions.Print | PdfPermissions.PrintHighQuality), "File B");
        PdfPasswords.Remember(a, "a-pw");
        PdfPasswords.Remember(b, "b-pw");
        var output = TestPdf.TempOutput();
        var tools = new PdfToolsService();

        var ex = await Assert.ThrowsAsync<LockChoiceNeededException>(() => tools.MergeAsync([a, b], output));
        Assert.Equal(2, ex.Choices.Count);
        Assert.False(File.Exists(output));

        var question = ShellService.NewFileLockQuestion(ex.Choices);
        Assert.Equal("The lock of " + Path.GetFileName(a), question.Options[0].Label);
        Assert.Equal("Opens with its password; printing, copying, changes.", question.Options[0].Detail);
        Assert.Equal("Opens with its password; no printing, copying, changes.", question.Options[1].Detail);

        NewFileLock.Choose(ex.Choices, 1);
        await tools.MergeAsync([a, b], output);
        Assert.True(Opens(output, "b-pw"));
        Assert.False(Opens(output, "a-pw"));
        using var doc = PdfDocument.Open(output, "b-pw");
        Assert.Equal(2, doc.PageCount);
        Assert.False(doc.Encryption!.Flags.HasFlag(PdfPermissions.Print));
    }

    [Fact]
    public void Two_files_with_the_same_open_password_and_permissions_are_one_lock()
    {
        var a = Locked("same", "o1", PdfPermissions.All);
        var b = Locked("same", "o2", PdfPermissions.All);
        PdfPasswords.Remember(a, "same");
        PdfPasswords.Remember(b, "same");
        var one = Assert.Single(NewFileLock.Choices([a, b, TestPdf.TextPage("Plain")]));
        Assert.Equal(2, one.FileNames.Count);
    }

    [Fact]
    public async Task The_shell_asks_which_lock_and_a_cancel_stops_the_operation()
    {
        var a = Locked("a-pw", "own-a", PdfPermissions.All);
        var b = Locked("b-pw", "own-b", PdfPermissions.All);
        PdfPasswords.Remember(a, "a-pw");
        PdfPasswords.Remember(b, "b-pw");
        var shell = new ShellService();
        ChoiceQuestion? asked = null;
        shell.ChoiceAskHandler = q => { asked = q; return Task.FromResult<int?>(null); };

        Assert.False(await shell.ConfirmPageOperationAsync([a, b]));
        Assert.Equal("Which lock should the new file have?", asked!.Title);

        shell.ChoiceAskHandler = _ => Task.FromResult<int?>(0);
        Assert.True(await shell.ConfirmPageOperationAsync([a, b]));
        var output = TestPdf.TempOutput();
        await new PdfToolsService().MergeAsync([a, b], output);
        Assert.True(Opens(output, "a-pw"));

        asked = null;
        shell.ChoiceAskHandler = q => { asked = q; return Task.FromResult<int?>(0); };
        Assert.True(await shell.ConfirmPageOperationAsync([a, TestPdf.TextPage("Plain")]));
        Assert.Null(asked);   // one lock: nothing to ask
    }

    [Fact]
    public async Task A_desk_working_copy_is_locked_and_its_tab_gets_only_the_open_password()
    {
        var paths = new Folder(Path.Combine(Path.GetTempPath(), "chvd-d223-" + Guid.NewGuid().ToString("N")));
        Directory.CreateDirectory(ScratchFiles.Folder(paths));
        var src = Locked("open-me", "own", PdfPermissions.All & ~PdfPermissions.ModifyContents);
        PdfPasswords.Remember(src, "open-me");
        var bench = new BenchService(new PlaceholderPdfReader(), new BenchComposer(paths), new ExportService(), paths);
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(src, "locked.pdf");
        bench.AddPageToDesk(desk.Id, idx, 0);

        var copy = Path.Combine(ScratchFiles.Folder(paths), $"desk-{Guid.NewGuid():N}.pdf");
        await bench.BindDeskAsync(desk.Id, copy);

        Assert.True(PdfDocument.RequiresPassword(copy));
        Assert.True(NewFileLock.MadeHere(copy, out var open, out var owner));
        Assert.Equal("open-me", open);
        Assert.Null(owner);

        var mine = Path.Combine(Path.GetTempPath(), $"bound-{Guid.NewGuid():N}.pdf");
        await bench.BindDeskAsync(desk.Id, mine);
        Assert.True(PdfDocument.RequiresPassword(mine));
        Assert.False(NewFileLock.MadeHere(mine, out _, out _));   // the person's own file asks for its password
    }

    // ── D-225 (2) and WT-32 ──

    [Fact]
    public async Task A_file_that_forbids_assembling_pages_writes_nothing_without_its_permissions_password()
    {
        var path = Locked("", "own", PdfPermissions.All & ~PdfPermissions.Assemble);
        var output = TestPdf.TempOutput();
        var tools = new PdfToolsService();

        var ex = await Assert.ThrowsAsync<AssembleNeedsOwnerException>(() => tools.MergeAsync([path, TestPdf.TextPage("Plain")], output));
        Assert.Equal(Path.GetFileName(path), ex.FileName);
        Assert.False(File.Exists(output));
        await Assert.ThrowsAsync<AssembleNeedsOwnerException>(() => tools.ExtractRangeAsync(path, output, 0, 1));
        Assert.False(File.Exists(output));

        Assert.Equal(SourceLock.NotOwnerPassword, NewFileLock.GiveOwnerPassword(path, "wrong"));
        Assert.Null(NewFileLock.GiveOwnerPassword(path, "own"));
        await tools.MergeAsync([path, TestPdf.TextPage("Plain")], output);
        using var doc = PdfDocument.Open(output, "own");
        Assert.Equal(2, doc.PageCount);
        Assert.False(doc.Encryption!.Flags.HasFlag(PdfPermissions.Assemble));   // the new file keeps the same permissions
    }

    [Fact]
    public async Task Flatten_does_not_assemble_pages_so_it_does_not_ask()
    {
        var path = Locked("", "own", PdfPermissions.All & ~PdfPermissions.Assemble);
        var output = TestPdf.TempOutput();
        await new FlattenService().FlattenToFileAsync(path, output);
        Assert.True(File.Exists(output));
    }

    [Fact]
    public async Task The_page_operation_question_asks_for_the_permissions_password_first_and_again_after_a_wrong_one()
    {
        var path = Locked("", "own", PdfPermissions.All & ~PdfPermissions.Assemble);
        var shell = new ShellService();
        var asked = new List<PasswordQuestion>();
        var answers = new Queue<string?>(["nope", "own"]);
        var pageOpAsked = false;
        shell.PasswordAskHandler = q => { asked.Add(q); return Task.FromResult(answers.Dequeue()); };
        shell.PageOperationAskHandler = _ => { pageOpAsked = true; return Task.FromResult(true); };

        var layered = LayersMeasureSignatureTests.LayeredPdf();   // AT-45: a file that loses something, so D-198 asks
        Assert.True(await shell.ConfirmPageOperationAsync([path, layered]));
        Assert.Equal(2, asked.Count);
        Assert.Equal(NewFileLock.AssembleNeedsOwnerText(Path.GetFileName(path)), asked[0].Text);
        Assert.Null(asked[0].Error);
        Assert.Equal(SourceLock.NotOwnerPassword, asked[1].Error);
        Assert.True(pageOpAsked);   // D-198's question comes after the lock
        Assert.Equal("own", PdfPasswords.Both(path).Owner);

        var other = Locked("", "own2", PdfPermissions.All & ~PdfPermissions.Assemble);
        pageOpAsked = false;
        shell.PasswordAskHandler = _ => Task.FromResult<string?>(null);
        Assert.False(await shell.ConfirmPageOperationAsync([other]));   // Cancel stops it
        Assert.False(pageOpAsked);
    }

    [Fact]
    public async Task A_file_locked_with_an_open_password_stops_before_anything_is_asked()   // WT-32
    {
        var path = Locked("open-me", "own", PdfPermissions.All);
        var shell = new ShellService();
        var pageOpAsked = false;
        shell.PageOperationAskHandler = _ => { pageOpAsked = true; return Task.FromResult(true); };

        Assert.False(await shell.ConfirmPageOperationAsync([path, TestPdf.TextPage("Plain")]));
        Assert.False(pageOpAsked);
        Assert.Contains(shell.Messages, m => m.Text == ShellService.LockedFirstText(Path.GetFileName(path)) && m.IsError);
    }

    private sealed class Folder(string root) : ChuvadiReader.Platform.IAppPaths
    {
        public string AppDataFolder { get; } = Path.Combine(root, "data");
        public string WorkingFolder { get; } = Path.Combine(root, "work");
        public string? DefaultSaveFolder => null;
    }
}

/// <summary>D-223 (3), AR18: a desk whose page numbering and footer both show the page number asks before Bind;
/// each answer keeps what it says, for that Bind only, and the desk keeps its settings.</summary>
public class TwoPageNumbersTests
{
    private static string Text(string pdf)
    {
        using var doc = PdfDocument.Open(pdf);
        var ex = new TextExtractor(doc.Objects, ExtractionStrategy.Layout);
        return string.Concat(Enumerable.Range(0, doc.PageCount).Select(p => ex.ExtractText(doc.Pages[p])));
    }

    [Fact(Skip = "D-225 (1): headers and footers are held until the library fix (HeaderFooter.Apply drops a page's fonts kept by reference); this test returns with it")]
    public async Task Each_answer_keeps_what_it_says_and_the_desk_keeps_its_settings()
    {
        var bench = new BenchService(new PlaceholderPdfReader(), new BenchComposer(), new ExportService());
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(TestPdf.TextPage("Body", 300, 300), "body.pdf");
        bench.AddPageToDesk(desk.Id, idx, 0);
        bench.SetDeskNumbering(desk.Id, new DeskNumbering { Style = NumberStyle.Bates, Prefix = "NUM-" });
        bench.SetDeskHeaderFooter(desk.Id, new DeskHeaderFooter { FooterEnabled = true, FooterLeft = "Kept", FooterCenter = "Pg {page}" });

        Assert.Equal(["Pg {page}"], BenchService.FooterPageNumberSlots(desk));

        async Task<string> Bind()
        {
            var output = TestPdf.TempOutput();
            await bench.BindDeskAsync(desk.Id, output);
            return Text(output);
        }

        var both = await Bind();
        Assert.Contains("NUM-1", both);
        Assert.Contains("Pg 1", both);

        bench.SetPageNumberChoice(desk.Id, PageNumberChoice.NumberingOnly);
        var numbering = await Bind();
        Assert.Contains("NUM-1", numbering);
        Assert.DoesNotContain("Pg 1", numbering);
        Assert.Contains("Kept", numbering);   // the rest of the footer stays

        bench.SetPageNumberChoice(desk.Id, PageNumberChoice.FooterOnly);
        var footer = await Bind();
        Assert.DoesNotContain("NUM-1", footer);
        Assert.Contains("Pg 1", footer);

        Assert.NotNull(desk.Numbering);
        Assert.Equal("Pg {page}", desk.HeaderFooter!.FooterCenter);
    }

    [Fact(Skip = "D-225 (1): headers and footers are held until the library fix (HeaderFooter.Apply drops a page's fonts kept by reference); this test returns with it")]
    public void A_footer_without_a_page_number_or_a_desk_without_numbering_is_not_asked_about()
    {
        var desk = new Desk { Numbering = new DeskNumbering(), HeaderFooter = new DeskHeaderFooter { FooterCenter = "Draft" } };
        Assert.Empty(BenchService.FooterPageNumberSlots(desk));
        desk = new Desk { HeaderFooter = new DeskHeaderFooter { FooterCenter = "Page {page:roman}" } };
        Assert.Empty(BenchService.FooterPageNumberSlots(desk));
        desk.Numbering = new DeskNumbering();
        Assert.Single(BenchService.FooterPageNumberSlots(desk));
    }
}
