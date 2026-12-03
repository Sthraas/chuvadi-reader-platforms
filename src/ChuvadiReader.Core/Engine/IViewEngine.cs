using ChuvadiReader.Core.Documents;

namespace ChuvadiReader.Core.Engine;

/// <summary>
/// Engine step 2 (D-202): the viewers' documents (Word now; Excel by range next) read in the engine. The host kit
/// answers it with the same viewing engine the PDFs use; each method returns null when there is no engine here,
/// and the service then reads in the app, as before.
/// </summary>
public interface IViewEngine
{
    /// <summary>The Word document's model, read in the engine; null when there is no engine.</summary>
    /// <exception cref="DocumentViewException">As the in-app reader raises it (password, refused, damaged).</exception>
    /// <exception cref="EngineStoppedException">The file stopped the engine.</exception>
    WordView? LoadWord(string path, string? password, bool serverSide, CancellationToken cancellationToken);

    /// <summary>The workbook's model, read in the engine in <paramref name="culture"/>; null when there is no engine, or
    /// when the model is too large to send whole (it is then read in the app, until cells come by range: D-202 B1).</summary>
    /// <exception cref="DocumentViewException">As the in-app reader raises it.</exception>
    /// <exception cref="EngineStoppedException">The file stopped the engine.</exception>
    WorkbookView? LoadWorkbook(string path, string? password, System.Globalization.CultureInfo culture, CancellationToken cancellationToken) => null;

    /// <summary>A text, Markdown or HTML file decoded in the engine (its lines split by the caller); null when there is no engine.</summary>
    TextDocument? LoadText(string path, int? codePage, long maxBytes, CancellationToken cancellationToken) => null;

    /// <summary>Markdown rendered in the engine; null when there is no engine.</summary>
    MarkdownRenderResult? RenderMarkdown(string markdown, bool allowRemoteImages, CancellationToken cancellationToken = default) => null;

    /// <summary>HTML sanitised in the engine; null when there is no engine.</summary>
    HtmlSanitizeResult? SanitizeHtml(string html, bool allowRemoteImages, string? highlight, CancellationToken cancellationToken = default) => null;

    /// <summary>Step 3 (D-202): a small reader (<see cref="EngineReads"/>) run in the engine; its answer as JSON, or
    /// null when there is no engine.</summary>
    byte[]? Read(ReadRequest request, CancellationToken cancellationToken = default) => null;
}
