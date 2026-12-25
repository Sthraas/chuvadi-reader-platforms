using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Text;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Tests;

/// <summary>D-266 (1), Windows Test: a watermark set for "Selected" pages remembers the pages chosen when it is set. The
/// selection at Bind no longer matters, so the watermark can't move to other pages or vanish when nothing is selected.
/// The chosen pages survive duplicating the desk, undo, and a session saved and opened again.</summary>
public sealed class BenchWatermarkPagesTests
{
    private static BenchService NewBench() => new(new ChuvadiPdfReader(), new BenchComposer(), new ExportService());

    private static string[] PageTexts(string pdf)
    {
        using var doc = PdfDocument.Open(pdf);
        var ex = new TextExtractor(doc.Objects, ExtractionStrategy.Layout);
        return Enumerable.Range(0, doc.PageCount).Select(p => ex.ExtractText(doc.Pages[p])).ToArray();
    }

    private static async Task<(BenchService Bench, Desk Desk)> ThreePages()
    {
        var bench = NewBench();
        var desk = bench.AddDesk();
        foreach (var name in new[] { "One", "Two", "Three" })
        {
            var idx = await bench.EnsureSourceAsync(TestPdf.TextPage(name), name + ".pdf");
            bench.AddPageToDesk(desk.Id, idx, 0);
        }
        return (bench, desk);
    }

    private static void Watermark(BenchService bench, Desk desk, bool all) =>
        bench.SetDeskWatermark(desk.Id, "SECRETMARK", "Helvetica", false, false, 40, "#808080", 0.3, 45, all);

    private static bool[] Marked(string pdf) => PageTexts(pdf).Select(t => t.Contains("SECRETMARK", StringComparison.Ordinal)).ToArray();

    [Fact]
    public async Task The_pages_chosen_when_it_is_set_are_stamped_whatever_is_selected_at_Bind()
    {
        var (bench, desk) = await ThreePages();
        bench.ToggleSelect(desk.Pages[1].Id);   // page Two
        Watermark(bench, desk, all: false);
        bench.ClearSelection();
        bench.ToggleSelect(desk.Pages[2].Id);   // page Three selected at Bind

        var output = TestPdf.TempOutput();
        await bench.BindDeskAsync(desk.Id, output);
        Assert.Equal([false, true, false], Marked(output));
    }

    [Fact]
    public async Task Nothing_selected_at_Bind_still_stamps_the_chosen_pages()
    {
        var (bench, desk) = await ThreePages();
        bench.ToggleSelect(desk.Pages[0].Id);
        bench.ToggleSelect(desk.Pages[2].Id);
        Watermark(bench, desk, all: false);
        bench.ClearSelection();

        var output = TestPdf.TempOutput();
        await bench.BindDeskAsync(desk.Id, output);
        Assert.Equal([true, false, true], Marked(output));   // before D-266 (1): no watermark at all
    }

    [Fact]
    public async Task All_pages_is_unchanged()
    {
        var (bench, desk) = await ThreePages();
        Watermark(bench, desk, all: true);
        var output = TestPdf.TempOutput();
        await bench.BindDeskAsync(desk.Id, output);
        Assert.Equal([true, true, true], Marked(output));
    }

    [Fact]
    public async Task A_duplicated_desk_stamps_its_own_copies_of_the_chosen_pages()
    {
        var (bench, desk) = await ThreePages();
        bench.ToggleSelect(desk.Pages[1].Id);
        Watermark(bench, desk, all: false);
        bench.ClearSelection();
        bench.DuplicateDesk(desk.Id);
        var copy = bench.Desks.Single(d => d.Id != desk.Id);

        var output = TestPdf.TempOutput();
        await bench.BindDeskAsync(copy.Id, output);
        Assert.Equal([false, true, false], Marked(output));
    }

    [Fact]
    public async Task A_session_keeps_the_chosen_pages_by_position()
    {
        var (bench, desk) = await ThreePages();
        bench.ToggleSelect(desk.Pages[2].Id);
        Watermark(bench, desk, all: false);
        var dto = bench.ExportSession();
        Assert.Equal([2], dto.Desks.Single(d => d.Name == desk.Name).WatermarkPages);

        var again = NewBench();
        await again.ImportSessionAsync(dto);
        var restored = again.Desks.Single(d => d.Watermark is not null);
        var output = TestPdf.TempOutput();
        await again.BindDeskAsync(restored.Id, output);
        Assert.Equal([false, false, true], Marked(output));
    }

    [Fact]
    public void A_template_takes_the_pages_selected_when_it_is_applied()
    {
        var bench = NewBench();
        var a = bench.AddDesk();
        bench.AddBlankToDesk(a.Id);
        bench.ToggleSelect(a.Pages[0].Id);
        Watermark(bench, a, all: false);
        var template = bench.CaptureTemplate(a.Id, "T")!;
        Assert.Null(template.Watermark!.PageIds);   // another desk's page ids mean nothing

        var b = bench.AddDesk();
        bench.AddBlankToDesk(b.Id);
        bench.AddBlankToDesk(b.Id);
        bench.ClearSelection();
        bench.ToggleSelect(b.Pages[1].Id);
        bench.ApplyTemplate(b.Id, template);
        Assert.Equal([b.Pages[1].Id], b.Watermark!.PageIds);
    }
}
