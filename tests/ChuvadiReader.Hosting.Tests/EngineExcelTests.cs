using System.Globalization;
using System.Text;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Engine step 2 (D-202): an Excel workbook is read in the engine, in the app's culture, and the app shows
/// exactly what it showed when it read the workbook itself; one too large to send whole is read in the app (until
/// cells come by range, B1).</summary>
public class EngineExcelTests
{
    private static string Root() => Path.GetFullPath(Path.Combine(AppContext.BaseDirectory, "..", "..", "..", "..", ".."));

    private static string Office(string name) => Path.Combine(Root(), "tests", "ChuvadiReader.Tests", "Fixtures", "Office", name);

    private static ProcessParseEngineHost Host()
    {
        var config = new DirectoryInfo(AppContext.BaseDirectory).Parent!.Name;
        return new ProcessParseEngineHost(Path.Combine(Root(), "src", "ChuvadiReader.Engine", "bin", config, "net10.0"));
    }

    private sealed class Owner : ChuvadiReader.Platform.IPageImageOwner
    {
        public string Current => "test";
    }

    private static string Json(WorkbookView v) =>
        Encoding.UTF8.GetString(System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(v with { LoadedBytes = 0 }, EngineJson.Default.WorkbookView));

    [Theory]
    [InlineData("values.xlsx", "en-IN")]
    [InlineData("formats.xlsx", "en-IN")]
    [InlineData("layout.xlsx", "en-IN")]
    [InlineData("realistic.xlsx", "de-DE")]
    [InlineData("dates1904.xlsx", "en-US")]
    [InlineData("far-cell.xlsx", "en-IN")]
    public void A_workbook_read_in_the_engine_is_the_apps_own_in_the_apps_culture(string file, string culture)
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var c = CultureInfo.GetCultureInfo(culture);
        var viaEngine = new XlsxViewService(new EngineViews(reader)) { Culture = c }.Load(Office(file));
        var inApp = new XlsxViewService { Culture = c }.Load(Office(file));
        Assert.Equal(Json(inApp), Json(viaEngine));
        Assert.True(reader.Engine!.Requests >= 1, "nothing went to the engine");
    }

    private static string Cells(IEnumerable<SheetCell> cells) =>
        string.Join("|", cells.OrderBy(c => c.Row).ThenBy(c => c.Col).Select(c => Encoding.UTF8.GetString(System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(c, EngineJson.Default.SheetCell))));

    /// <summary>D-202 B1: a workbook too large to send whole stays in the engine; every row, Find, a column and the
    /// workbook's text, asked by range, are exactly the app's own.</summary>
    [Theory]
    [InlineData("realistic.xlsx")]
    [InlineData("layout.xlsx")]
    [InlineData("far-cell.xlsx")]
    public void A_workbook_kept_in_the_engine_gives_every_row_find_column_and_text_as_the_app(string file)
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var c = CultureInfo.GetCultureInfo("en-IN");
        var remote = new XlsxViewService(new EngineViews(reader) { WholeModelLimit = 1 }) { Culture = c }.Load(Office(file));
        var local = new XlsxViewService { Culture = c }.Load(Office(file));
        Assert.NotNull(remote.Remote);
        Assert.Equal(local.Sheets.Count, remote.Sheets.Count);
        for (var i = 0; i < local.Sheets.Count; i++)
        {
            SheetView a = local.Sheets[i], b = remote.Sheets[i];
            Assert.Empty(b.Cells);   // the cells stayed in the engine
            Assert.Equal((a.CellCount, a.CellLastRow, a.CellLastCol, a.Name, a.Hidden), (b.CellCount, b.CellLastRow, b.CellLastCol, b.Name, b.Hidden));
            Assert.Equal(Cells(a.Cells), Cells(b.CellsInRows(1, Math.Min(b.CellLastRow, 1048576))));
            Assert.Equal(Cells(a.CellsInRows(2, 40)), Cells(b.CellsInRows(2, 40)));
            foreach (var q in new[] { "a", "1", "total", "zzz-none" })
                Assert.Equal(a.FindCells(q).OrderBy(h => h).ToList(), b.FindCells(q).OrderBy(h => h).ToList());
            Assert.Equal(Cells(a.CellsInColumn(1)), Cells(b.CellsInColumn(1)));
        }

        Assert.Equal(local.ToText(), remote.ToText());
        remote.Remote!.Dispose();
    }

    [Fact]
    public void After_an_engine_restart_a_workbook_kept_there_is_opened_again_by_itself()
    {
        var host = Host();
        host.Environment["CHVD_ENGINE_TESTS"] = "1";
        using var reader = new EnginePdfReader(host, new PageImages(), new Owner());
        var remote = new XlsxViewService(new EngineViews(reader) { WholeModelLimit = 1 }) { Culture = CultureInfo.GetCultureInfo("en-IN") }.Load(Office("realistic.xlsx"));
        var before = Cells(remote.Sheets[0].CellsInRows(1, 30));
        Assert.ThrowsAny<EngineStoppedException>(() => reader.Engine!.SendAsync(EngineWire.TestCrash,
            System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new TestRequest(0), EngineJson.Default.TestRequest), TimeSpan.FromSeconds(30), null).GetAwaiter().GetResult());
        var fresh = new XlsxViewService().Load(Office("realistic.xlsx"));   // nothing cached in the remote sheet for rows 31+
        Assert.NotEmpty(fresh.Sheets);
        Assert.Equal(before, Cells(remote.Sheets[0].CellsInRows(1, 30)));   // cached, still right
        Assert.Equal(remote.Sheets[0].FindCells("1").Count, new XlsxViewService { Culture = CultureInfo.GetCultureInfo("en-IN") }.Load(Office("realistic.xlsx")).Sheets[0].FindCells("1").Count);   // asked again: reopened
    }

    [Fact]
    public void A_file_that_isnt_a_workbook_fails_as_it_does_in_the_app()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var junk = Path.Combine(Path.GetTempPath(), $"chvd-junk-{Guid.NewGuid():N}.xlsx");
        File.WriteAllBytes(junk, Encoding.ASCII.GetBytes("this is not a workbook"));
        var a = Assert.ThrowsAny<Exception>(() => new XlsxViewService().Load(junk));
        var b = Assert.ThrowsAny<Exception>(() => new XlsxViewService(new EngineViews(reader)).Load(junk));
        Assert.Equal(a is DocumentViewException av ? av.Reason.ToString() : "other", b is DocumentViewException bv ? bv.Reason.ToString() : "other");
        Assert.Equal(a.Message, b.Message);
        Assert.NotNull(a.InnerException);   // WT-10: the viewer shows this under Details
        Assert.Equal(a.InnerException.Message, b.InnerException?.Message);
    }
}
