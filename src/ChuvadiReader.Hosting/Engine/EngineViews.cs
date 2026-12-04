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

    /// <summary>Above this a workbook's model isn't sent whole: it stays in the engine and the viewer asks for the rows
    /// it shows (D-202 B1).</summary>
    public const long WholeModelBytes = 32L * 1024 * 1024;

    /// <summary>The size used (<see cref="WholeModelBytes"/>; tests set a smaller one).</summary>
    public long WholeModelLimit { get; init; } = WholeModelBytes;

    public WorkbookView? LoadWorkbook(string path, string? password, System.Globalization.CultureInfo culture, CancellationToken cancellationToken)
    {
        if (Engine is not { } engine) return null;
        var payload = engine.SendAsync(EngineWire.LoadWorkbook,
                System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new WorkbookRequest(path, password, culture.Name, WholeModelLimit), EngineJson.Default.WorkbookRequest),
                EngineLimits.Open, Path.GetFileName(path), cancellationToken, path)
            .GetAwaiter().GetResult();
        if (payload.Length > 0 && payload[0] == EngineWire.WholeModel)
        {
            return System.Text.Json.JsonSerializer.Deserialize(payload.AsSpan(1), EngineJson.Default.WorkbookView)
                ?? throw new InvalidDataException("The engine sent an empty workbook.");
        }

        if (payload.Length == 0 || payload[0] != EngineWire.LayoutOnly) throw new InvalidDataException("The engine's answer wasn't a workbook.");

        // D-202 B1: too large to send whole. The cells stay in the engine; the sheets come with their layout, and the
        // viewer asks for the rows it shows.
        var layout = System.Text.Json.JsonSerializer.Deserialize(payload.AsSpan(1), EngineJson.Default.WorkbookLayout)
            ?? throw new InvalidDataException("The engine sent an empty workbook.");
        var request = new WorkbookRequest(path, password, culture.Name, WholeModelLimit);
        var remote = new EngineWorkbook(engine, request, layout.Id, layout.Book.Sheets.Count);
        return layout.Book with
        {
            Remote = remote,
            Sheets = layout.Book.Sheets.Select((s, i) => s with { Remote = remote.Sheet(i) }).ToList(),
        };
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

    public byte[]? Read(ReadRequest request, CancellationToken cancellationToken = default)
    {
        if (Engine is not { } engine) return null;
        var path = request.Passwords.Keys.FirstOrDefault();
        return engine.SendAsync(EngineWire.RunReader, System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(request, ReadJson.Default.ReadRequest),
            EngineLimits.Open, path is null ? null : Path.GetFileName(path), cancellationToken).GetAwaiter().GetResult();
    }

    private T? Ask<T>(byte op, byte[] request, System.Text.Json.Serialization.Metadata.JsonTypeInfo<T> type, string? fileName, string? path, CancellationToken cancellationToken)
        where T : class
    {
        if (Engine is not { } engine) return null;
        var payload = engine.SendAsync(op, request, EngineLimits.Open, fileName, cancellationToken, path).GetAwaiter().GetResult();
        return System.Text.Json.JsonSerializer.Deserialize(payload, type) ?? throw new InvalidDataException("The engine sent an empty answer.");
    }
}
