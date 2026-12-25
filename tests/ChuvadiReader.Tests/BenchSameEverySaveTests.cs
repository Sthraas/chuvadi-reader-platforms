using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Text;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Tests;

/// <summary>D-266 (2), Windows Test: pictures (Export pages as images) and scattered-page saves carry the desk's
/// watermark and page numbers, so every way of saving gives the same page Bind gives: each page with its number of the
/// whole desk, exported alone or with the rest.</summary>
public sealed class BenchSameEverySaveTests
{
    private static BenchService NewBench() => new(new ChuvadiPdfReader(), new BenchComposer(), new ExportService());

    private static string Text(string pdf)
    {
        using var doc = PdfDocument.Open(pdf);
        var ex = new TextExtractor(doc.Objects, ExtractionStrategy.Layout);
        return string.Concat(Enumerable.Range(0, doc.PageCount).Select(p => ex.ExtractText(doc.Pages[p])));
    }

    private static async Task<(BenchService, Desk)> Stamped(bool watermark = true, bool numbers = true)
    {
        var bench = NewBench();
        var desk = bench.AddDesk();
        foreach (var name in new[] { "One", "Two", "Three" })
            bench.AddPageToDesk(desk.Id, await bench.EnsureSourceAsync(TestPdf.TextPage(name), name + ".pdf"), 0);
        if (watermark) bench.SetDeskWatermark(desk.Id, "SECRETMARK", "Helvetica", false, false, 40, "#000000", 1, 0, true);
        if (numbers) bench.SetDeskNumbering(desk.Id, new DeskNumbering { Style = NumberStyle.PageOfTotal });
        return (bench, desk);
    }

    private static string Folder()
    {
        var d = Path.Combine(Path.GetTempPath(), "chvd-same-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(d);
        return d;
    }

    [Fact]
    public async Task Scattered_pages_carry_the_watermark_and_their_number_of_the_whole_desk()
    {
        var (bench, desk) = await Stamped();
        var folder = Folder();
        Assert.Equal(3, await bench.ScatterDeskAsync(desk.Id, folder));
        var files = Directory.GetFiles(folder, "*.pdf").Order().ToArray();
        Assert.Equal(3, files.Length);
        for (int i = 0; i < 3; i++)
        {
            var t = Text(files[i]);
            Assert.Contains("SECRETMARK", t);
            Assert.Contains($"Page {i + 1} of 3", t);   // before D-266 (2): no watermark, no number
        }
    }

    [Fact]
    public async Task A_picture_of_a_page_alone_is_the_same_as_with_the_others()
    {
        var (bench, desk) = await Stamped();
        var all = Folder();
        await bench.ExportDeskAsync(desk.Id, all, ExportFormat.Svg, 96, onlySelected: false);
        bench.ToggleSelect(desk.Pages[1].Id);
        var one = Folder();
        await bench.ExportDeskAsync(desk.Id, one, ExportFormat.Svg, 96, onlySelected: true);

        var allFiles = Directory.GetFiles(all).Order().ToArray();
        var oneFile = Assert.Single(Directory.GetFiles(one));
        Assert.Equal(3, allFiles.Length);
        Assert.Equal(File.ReadAllText(allFiles[1]), File.ReadAllText(oneFile));   // page 2 is page 2 of 3, either way
    }

    [Fact]
    public async Task Pictures_carry_the_stamps()
    {
        var (plainBench, plainDesk) = await Stamped(watermark: false, numbers: false);
        var (bench, desk) = await Stamped();
        var plain = Folder();
        var stamped = Folder();
        await plainBench.ExportDeskAsync(plainDesk.Id, plain, ExportFormat.Svg, 96, onlySelected: false);
        await bench.ExportDeskAsync(desk.Id, stamped, ExportFormat.Svg, 96, onlySelected: false);
        var p = Directory.GetFiles(plain).Order().Select(File.ReadAllText).ToArray();
        var s = Directory.GetFiles(stamped).Order().Select(File.ReadAllText).ToArray();
        for (int i = 0; i < 3; i++) Assert.NotEqual(p[i], s[i]);
        Assert.True(s[0].Length > p[0].Length);   // more drawn on the page
    }

    [Fact]
    public async Task Bind_is_unchanged()
    {
        var (bench, desk) = await Stamped();
        var output = TestPdf.TempOutput();
        await bench.BindDeskAsync(desk.Id, output);
        var t = Text(output);
        Assert.Contains("SECRETMARK", t);
        Assert.Contains("Page 3 of 3", t);
    }
}
