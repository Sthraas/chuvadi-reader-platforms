using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>Patch 36: the patch 35 re-test bugs.</summary>
public class Patch36FixesTests
{
    /// <summary>AT-33: the text a stamp, a desk's numbering or a footer would write is refused before any save picker
    /// opens (Android's picker makes the file when a name is picked, so a later refusal left an empty file).</summary>
    [Fact]
    public void Stamped_text_the_file_cant_hold_is_found_before_anything_is_picked()
    {
        Assert.Null(StampService.TextNotHeld(new DeskWatermark { Text = "DRAFT" }, new DeskHeaderFooter { FooterEnabled = true, FooterCenter = "Pg {page}" }));
        Assert.StartsWith("These letters can't be saved into the file yet:", StampService.TextNotHeld(new DeskWatermark { Text = "வரைவு" }, null));
        // A held header or footer writes nothing, so its text isn't refused (D-225 (1)).
        var emojiHeader = StampService.TextNotHeld(null, new DeskHeaderFooter { HeaderEnabled = true, HeaderLeft = "Hi 😀" });
        if (LibraryHolds.HeaderFooterHeld) Assert.Null(emojiHeader);
        else Assert.Contains("😀", emojiHeader);
        Assert.Null(StampService.TextNotHeld(new DeskWatermark { Text = "   " }, null));   // an empty watermark writes nothing

        var tamil = new DeskNumbering { Style = NumberStyle.Bates, Prefix = "பக்கம் " };
        Assert.NotNull(StampService.TextNotHeld(null, null, tamil, 3));
        Assert.Null(StampService.TextNotHeld(null, null, tamil, 0));   // no pages, nothing written
        Assert.Null(StampService.TextNotHeld(null, null, new DeskNumbering(), 3));
    }
}

/// <summary>D-225 (1): headers and footers are held, as D-198 holds redaction. Nothing writes one; one already set
/// on a desk is kept on the desk, left out of what is saved, and Bind doesn't ask about two page numbers.</summary>
public class HeaderFooterHeldTests
{
    [Fact]
    public async Task A_held_header_or_footer_writes_nothing_and_the_desk_keeps_it()
    {
        Assert.True(LibraryHolds.HeaderFooterHeld);
        var src = await File.ReadAllBytesAsync(TestPdf.TextPage("Body text", 300, 300));
        var hf = new DeskHeaderFooter { FooterEnabled = true, FooterCenter = "Pg {page}" };
        Assert.Same(src, new StampService().ApplyHeaderFooter(src, hf, [0], "x.pdf", DateTimeOffset.Now));

        var bench = new BenchService(new PlaceholderPdfReader(), new BenchComposer(), new ExportService());
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(TestPdf.TextPage("Body text", 300, 300), "body.pdf");
        bench.AddPageToDesk(desk.Id, idx, 0);
        bench.SetDeskNumbering(desk.Id, new DeskNumbering { Style = NumberStyle.Bates, Prefix = "NUM-" });
        bench.SetDeskHeaderFooter(desk.Id, hf);

        Assert.True(BenchService.HeaderFooterLeftOut(desk));
        Assert.Empty(BenchService.FooterPageNumberSlots(desk));   // AR18 isn't asked: nothing would number twice

        var output = TestPdf.TempOutput();
        await bench.BindDeskAsync(desk.Id, output);
        using var doc = Chuvadi.Pdf.Documents.PdfDocument.Open(output);
        var text = new Chuvadi.Pdf.Text.TextExtractor(doc.Objects, Chuvadi.Pdf.Text.ExtractionStrategy.Layout).ExtractText(doc.Pages[0]);
        Assert.Contains("Body text", text);   // the page's own text is there
        Assert.Contains("NUM-1", text);       // page numbers work as before
        Assert.DoesNotContain("Pg 1", text);  // the footer is left out
        Assert.Equal("Pg {page}", desk.HeaderFooter!.FooterCenter);   // and kept on the desk for when it returns
    }
}

/// <summary>Patch 37, AT-39: Bind with page numbers the file can't hold refuses with the sentence and writes nothing;
/// it never writes the file without the numbers.</summary>
public class NumbersNotHeldTests
{
    [Fact]
    public async Task Bind_with_a_Tamil_prefix_refuses_and_writes_nothing()
    {
        var bench = new BenchService(new PlaceholderPdfReader(), new BenchComposer(), new ExportService());
        var desk = bench.AddDesk();
        var idx = await bench.EnsureSourceAsync(TestPdf.TextPage("Body"), "body.pdf");
        bench.AddPageToDesk(desk.Id, idx, 0);
        bench.SetDeskNumbering(desk.Id, new DeskNumbering { Style = NumberStyle.Bates, Prefix = "பக்கம் " });
        var output = Path.Combine(Path.GetTempPath(), $"at39-{Guid.NewGuid():N}.pdf");

        var ex = await Assert.ThrowsAsync<TextNotHeldException>(() => bench.BindDeskAsync(desk.Id, output));
        Assert.StartsWith("These letters can't be saved into the file yet:", ex.Message);
        Assert.False(File.Exists(output));
    }
}
