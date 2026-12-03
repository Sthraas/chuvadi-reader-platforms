using System.IO.Compression;
using System.Text;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Engine step 2 (D-202): a Word document is read in the engine, and the app shows exactly what it showed
/// when it read the document itself; refusals and damage read as before.</summary>
public class EngineWordTests
{
    private static string Root()
    {
        var here = AppContext.BaseDirectory;
        return Path.GetFullPath(Path.Combine(here, "..", "..", "..", "..", ".."));
    }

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

    private static string Json(WordView v) =>
        Encoding.UTF8.GetString(System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(v with { LoadedBytes = 0 }, EngineJson.Default.WordView));

    [Theory]
    [InlineData("discharge.docx")]
    [InlineData("landscape.docx")]
    public void A_document_read_in_the_engine_is_the_apps_own(string file)
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        Assert.NotNull(reader.Engine);
        var viaEngine = new DocxViewService(engine: new EngineViews(reader)).Load(Office(file));
        var inApp = new DocxViewService().Load(Office(file));
        Assert.True(viaEngine.Blocks.Count > 0);
        Assert.Equal(Json(inApp), Json(viaEngine));
        Assert.True(reader.Engine!.Requests >= 1, "nothing went to the engine");
    }

    /// <summary>A tiny document nested deeper than the limit (built here; never a real file).</summary>
    private static string Nested(int depth)
    {
        var path = Path.Combine(Path.GetTempPath(), $"chvd-nested-{Guid.NewGuid():N}.docx");
        using var zip = ZipFile.Open(path, ZipArchiveMode.Create);
        void Put(string name, string text) { using var w = new StreamWriter(zip.CreateEntry(name).Open()); w.Write(text); }
        Put("[Content_Types].xml", "<?xml version=\"1.0\"?><Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\"><Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/><Default Extension=\"xml\" ContentType=\"application/xml\"/><Override PartName=\"/word/document.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml\"/></Types>");
        Put("_rels/.rels", "<?xml version=\"1.0\"?><Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\"><Relationship Id=\"rId1\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument\" Target=\"word/document.xml\"/></Relationships>");
        var body = new StringBuilder("<?xml version=\"1.0\"?><w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\"><w:body>");
        for (var i = 0; i < depth; i++) body.Append("<w:sdt><w:sdtContent>");
        body.Append("<w:p><w:r><w:t>deep</w:t></w:r></w:p>");
        for (var i = 0; i < depth; i++) body.Append("</w:sdtContent></w:sdt>");
        body.Append("</w:body></w:document>");
        Put("word/document.xml", body.ToString());
        return path;
    }

    [Fact]
    public void A_refused_or_damaged_document_reads_as_it_does_in_the_app()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var engine = new DocxViewService(engine: new EngineViews(reader));
        var app = new DocxViewService();

        var deep = Nested(300);
        var a = Assert.Throws<DocumentViewException>(() => app.Load(deep));
        var b = Assert.Throws<DocumentViewException>(() => engine.Load(deep));
        Assert.Equal(a.Reason, b.Reason);
        Assert.Equal(a.Message, b.Message);

        var junk = Path.Combine(Path.GetTempPath(), $"chvd-junk-{Guid.NewGuid():N}.docx");
        File.WriteAllBytes(junk, Encoding.ASCII.GetBytes("this is not a Word document"));
        var c = Assert.ThrowsAny<Exception>(() => app.Load(junk));
        var d = Assert.ThrowsAny<Exception>(() => engine.Load(junk));
        Assert.Equal(c is DocumentViewException cv ? cv.Reason.ToString() : "other", d is DocumentViewException dv ? dv.Reason.ToString() : "other");
        Assert.Equal(c.Message, d.Message);
    }

    [Fact]
    public void Without_an_engine_the_app_reads_it_as_before()
    {
        using var reader = new EnginePdfReader(new ChuvadiReader.Platform.NoParseEngineHost(), new PageImages(), new Owner());
        Assert.Null(reader.Engine);
        Assert.Null(new EngineViews(reader).LoadWord(Office("discharge.docx"), null, false, default));
        Assert.True(new DocxViewService(engine: new EngineViews(reader)).Load(Office("discharge.docx")).Blocks.Count > 0);
    }
}
