using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// Engine step 2 (D-202 A2): the viewers' documents go to the same viewing engine as the PDFs. With no engine
/// (Android, Mac and the portal until their steps, or <c>CHVD_NO_ENGINE=1</c>) every method returns null and the
/// documents are read in the app, as before.
/// </summary>
public sealed class EngineViews(IPdfReader reader) : IViewEngine
{
    private EngineConnection? Engine => (reader as EnginePdfReader)?.Engine;

    public WordView? LoadWord(string path, string? password, bool serverSide, CancellationToken cancellationToken)
    {
        if (Engine is not { } engine) return null;
        var payload = engine.SendAsync(EngineWire.LoadWord,
                System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new WordRequest(path, password, serverSide), EngineJson.Default.WordRequest),
                EngineLimits.Open, Path.GetFileName(path), cancellationToken, path)
            .GetAwaiter().GetResult();
        return System.Text.Json.JsonSerializer.Deserialize(payload, EngineJson.Default.WordView)
            ?? throw new InvalidDataException("The engine sent an empty document.");
    }

    /// <summary>Above this a workbook's model isn't sent whole; the app reads it, until cells come by range (D-202 B1).</summary>
    public const long WholeModelBytes = 32L * 1024 * 1024;

    public WorkbookView? LoadWorkbook(string path, string? password, System.Globalization.CultureInfo culture, CancellationToken cancellationToken)
    {
        if (Engine is not { } engine) return null;
        var payload = engine.SendAsync(EngineWire.LoadWorkbook,
                System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new WorkbookRequest(path, password, culture.Name, WholeModelBytes), EngineJson.Default.WorkbookRequest),
                EngineLimits.Open, Path.GetFileName(path), cancellationToken, path)
            .GetAwaiter().GetResult();
        if (payload.Length == 0) return null;   // too large to send whole: read in the app
        return System.Text.Json.JsonSerializer.Deserialize(payload, EngineJson.Default.WorkbookView)
            ?? throw new InvalidDataException("The engine sent an empty workbook.");
    }

    public TextDocument? LoadText(string path, int? codePage, long maxBytes, CancellationToken cancellationToken) =>
        Ask(EngineWire.LoadText, System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new TextRequest(path, codePage, maxBytes), EngineJson.Default.TextRequest),
            EngineJson.Default.TextDocument, Path.GetFileName(path), path, cancellationToken);

    public MarkdownRenderResult? RenderMarkdown(string markdown, bool allowRemoteImages, CancellationToken cancellationToken = default) =>
        Ask(EngineWire.RenderMarkdown, System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new MarkupRequest(markdown, allowRemoteImages), EngineJson.Default.MarkupRequest),
            EngineJson.Default.MarkdownRenderResult, null, null, cancellationToken);

    public HtmlSanitizeResult? SanitizeHtml(string html, bool allowRemoteImages, string? highlight, CancellationToken cancellationToken = default) =>
        Ask(EngineWire.SanitizeHtml, System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new MarkupRequest(html, allowRemoteImages, highlight), EngineJson.Default.MarkupRequest),
            EngineJson.Default.HtmlSanitizeResult, null, null, cancellationToken);

    private T? Ask<T>(byte op, byte[] request, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> type, string? fileName, string? path, CancellationToken cancellationToken)
        where T : class
    {
        if (Engine is not { } engine) return null;
        var payload = engine.SendAsync(op, request, EngineLimits.Open, fileName, cancellationToken, path).GetAwaiter().GetResult();
        return System.Text.Json.JsonSerializer.Deserialize(payload, type) ?? throw new InvalidDataException("The engine sent an empty answer.");
    }
}
