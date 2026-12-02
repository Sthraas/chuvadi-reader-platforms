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

    [Fact]
    public async Task A_model_too_large_to_send_whole_comes_back_empty_and_the_app_reads_it()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var request = System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(
            new WorkbookRequest(Office("realistic.xlsx"), null, "en-IN", MaxBytes: 100), EngineJson.Default.WorkbookRequest);
        var answer = await reader.Engine!.SendAsync(EngineWire.LoadWorkbook, request, TimeSpan.FromSeconds(30), "realistic.xlsx");
        Assert.Empty(answer);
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
    }
}
