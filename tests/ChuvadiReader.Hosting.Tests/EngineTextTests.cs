using System.Text;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Engine step 2 (D-202 with D-207's addition): text is decoded, Markdown rendered and HTML sanitised in the
/// engine, and the viewers get exactly what they got when the app did it.</summary>
public class EngineTextTests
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

    private static string Write(string ext, byte[] bytes)
    {
        var p = Path.Combine(Path.GetTempPath(), $"chvd-text-{Guid.NewGuid():N}.{ext}");
        File.WriteAllBytes(p, bytes);
        return p;
    }

    private static string J<T>(T v, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> t) => Encoding.UTF8.GetString(System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(v, t));

    [Fact]
    public void Text_in_every_encoding_reads_as_in_the_app()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var views = new EngineViews(reader);
        var samples = new[]
        {
            Write("txt", Encoding.UTF8.GetBytes("Line one\r\nவணக்கம் line two\n\tTabbed  double  spaces \rlast")),
            Write("txt", [0xEF, 0xBB, 0xBF, .. Encoding.UTF8.GetBytes("BOM first\nsecond")]),
            Write("txt", Encoding.Latin1.GetBytes("café naïve £ 5\n")),
            Write("log", Encoding.Unicode.GetPreamble().Concat(Encoding.Unicode.GetBytes("utf-16 text\nline")).ToArray()),
        };
        foreach (var path in samples)
        {
            var inApp = new TextViewService().Load(path, null);
            var viaEngine = new TextViewService(views).Load(path, null);
            Assert.Equal(J(inApp, EngineJson.Default.TextDocument), J(viaEngine, EngineJson.Default.TextDocument));
            Assert.Equal(inApp.Lines, viaEngine.Lines);
        }

        Assert.True(reader.Engine!.Requests >= samples.Length);
        var a = Assert.Throws<DocumentViewException>(() => new TextViewService().Load(Write("txt", [0x41, 0x00, 0x42]), null));
        var b = Assert.Throws<DocumentViewException>(() => new TextViewService(views).Load(Write("txt", [0x41, 0x00, 0x42]), null));
        Assert.Equal((a.Reason, a.Message), (b.Reason, b.Message));   // binary: refused the same way
    }

    [Fact]
    public void Markdown_and_HTML_render_as_in_the_app_hostile_parts_removed_the_same_way()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var views = new EngineViews(reader);
        const string md = "# Title\n\nSome *text* with [a link](https://example.org) and <script>alert(1)</script>.\n\n## Part two\n\n- one\n- two\n\n![x](http://example.org/x.png)\n";
        foreach (var remote in new[] { false, true })
            Assert.Equal(J(MarkdownRenderer.Render(md, remote), EngineJson.Default.MarkdownRenderResult), J(views.RenderMarkdown(md, remote)!, EngineJson.Default.MarkdownRenderResult));

        const string html = "<html><head><title>T</title><script>evil()</script></head><body onload=\"x()\"><h1>Head</h1><p>find me <a href=\"javascript:bad()\">link</a></p><iframe src=\"x\"></iframe><img src=\"http://example.org/a.png\"></body></html>";
        foreach (var (remote, q) in new[] { (false, (string?)null), (true, "find") })
            Assert.Equal(J(HtmlSanitizer.Sanitize(html, remote, q), EngineJson.Default.HtmlSanitizeResult), J(views.SanitizeHtml(html, remote, q)!, EngineJson.Default.HtmlSanitizeResult));
    }
}
