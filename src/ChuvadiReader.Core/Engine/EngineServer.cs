using System.Text.RegularExpressions;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Platform;

namespace ChuvadiReader.Core.Engine;

/// <summary>
/// D-202, engine step 1: the engine's side of the wire. It answers requests in order on the thread that runs it (the
/// engine program starts it on a 16 MB thread, and sets the runtime's default stack to 16 MB so the reader's own
/// workers get the same), holding open documents by an id. The reading is the app's own <see cref="ChuvadiPdfReader"/>,
/// moved as it is: nothing about how a page is drawn changes, only the process it is drawn in.
/// </summary>
public sealed partial class EngineServer
{
    private const string Owner = "engine";
    private readonly PageImages _images = new();
    private readonly ChuvadiPdfReader _reader;
    private readonly Dictionary<int, IPdfSession> _sessions = new();
    private readonly bool _tests;
    private readonly List<byte[]> _held = new();
    private int _nextId;

    /// <param name="tests">Honour the testing requests (deep recursion, allocation, spin, crash). Only the tests and
    /// the crash proofs turn this on (CHVD_ENGINE_TESTS=1); the app never sends them.</param>
    public EngineServer(bool tests = false)
    {
        _tests = tests;
        _reader = new ChuvadiPdfReader(_images, new FixedOwner(Owner));
    }

    /// <summary>Answers requests from <paramref name="input"/> until it ends or a Quit arrives.</summary>
    public void Serve(Stream input, Stream output)
    {
        while (EngineWire.Read(input) is { } frame)
        {
            if (frame.Code == EngineWire.Quit) break;
            byte status;
            byte[] answer;
            try
            {
                (status, answer) = (EngineWire.Ok, Answer(frame.Code, frame.Payload));
            }
            catch (Exception ex)
            {
                (status, answer) = (EngineWire.Failed, System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(Describe(ex), EngineJson.Default.ErrorReply));
                if (ex is OutOfMemoryException or InsufficientExecutionStackException)
                {
                    // The heap cap refused it cleanly; let go of what can go so the next request has room.
                    foreach (var s in _sessions.Values) s.DropRenderCache();
                    GC.Collect();
                }
            }

            EngineWire.Write(output, status, answer);
        }

        foreach (var s in _sessions.Values) s.Dispose();
        _sessions.Clear();
    }

    private byte[] Answer(byte op, byte[] payload)
    {
        switch (op)
        {
            case EngineWire.Ping:
                return [];
            case EngineWire.Open:
            {
                var r = EngineWire.Read<OpenRequest>(payload);
                var session = _reader.OpenAsync(r.Path, r.FileName, r.Password, CancellationToken.None, r.Transparent).GetAwaiter().GetResult();
                var id = ++_nextId;
                _sessions[id] = session;
                var d = session.Document;
                return Json(new OpenReply(id, d.FileName, d.PageCount, d.IsEncrypted, d.AllowsPrinting, d.IsXfaForm,
                    LayersOf(session), session.CanToggleLayers, session.RenderGeneration));
            }

            case EngineWire.LoadWord:
            {
                // Engine step 2: read here with the app's own reader and limits; the model goes back as JSON.
                var r = EngineWire.Read<WordRequest>(payload);
                var view = Documents.DocxViewService.ReadHere(r.Path, r.Password, r.ServerSide, CancellationToken.None);
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(view, EngineJson.Default.WordView);
            }

            case EngineWire.LoadWorkbook:
            {
                var r = EngineWire.Read<WorkbookRequest>(payload);
                var service = new Documents.XlsxViewService
                {
                    Culture = r.Culture is null ? null : System.Globalization.CultureInfo.GetCultureInfo(r.Culture),
                };
                var book = System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(service.Load(r.Path, r.Password), EngineJson.Default.WorkbookView);
                return book.Length > r.MaxBytes ? [] : book;   // too large to send whole: the app reads it, until B1
            }

            case EngineWire.LoadText:
            {
                var r = EngineWire.Read<TextRequest>(payload);
                var doc = new Documents.TextViewService(r.MaxBytes).Load(r.Path, r.CodePage);
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(doc with { Lines = [] }, EngineJson.Default.TextDocument);   // the app splits the lines
            }

            case EngineWire.RenderMarkdown:
            {
                var r = EngineWire.Read<MarkupRequest>(payload);
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(Documents.MarkdownRenderer.Render(r.Text, r.AllowRemoteImages), EngineJson.Default.MarkdownRenderResult);
            }

            case EngineWire.SanitizeHtml:
            {
                var r = EngineWire.Read<MarkupRequest>(payload);
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(Documents.HtmlSanitizer.Sanitize(r.Text, r.AllowRemoteImages, r.Highlight), EngineJson.Default.HtmlSanitizeResult);
            }

            case EngineWire.Render:
            case EngineWire.Thumbnail:
            {
                string svg;
                if (op == EngineWire.Thumbnail)
                {
                    var t = EngineWire.Read<ThumbnailRequest>(payload);
                    svg = Session(t.Id).RenderThumbnailAsync(t.Page, t.MaxPixels).GetAwaiter().GetResult();   // D-226
                }
                else
                {
                    var r = EngineWire.Read<PageRequest>(payload);
                    svg = Session(r.Id).RenderPageSvgAsync(r.Page).GetAwaiter().GetResult();
                }

                var parts = new List<ImagePart>();
                var bytes = new List<byte[]>();
                foreach (var token in ImageTokens(svg))
                {
                    if (_images.TryGet(token, Owner, out var png))
                    {
                        parts.Add(new ImagePart(token, png.Length));
                        bytes.Add(png.ToArray());
                    }
                }

                return EngineWire.PackPage(new RenderReply(svg, parts.ToArray()), bytes);
            }

            case EngineWire.Focus:
            {
                var r = EngineWire.Read<FocusRequest>(payload);
                Session(r.Id).SetFocusPage(r.Page);
                return [];
            }

            case EngineWire.DropCache:
                Session(EngineWire.Read<IdRequest>(payload).Id).DropRenderCache();
                return [];
            case EngineWire.Layers:
            {
                var r = EngineWire.Read<LayerRequest>(payload);
                var s = Session(r.Id);
                if (r.Reset) s.ResetLayerVisibility();
                else if (r.LayerId is not null) s.SetLayerVisible(r.LayerId, r.Visible);
                return Json(new LayersReply(LayersOf(s), s.RenderGeneration));
            }

            case EngineWire.Close:
            {
                var id = EngineWire.Read<IdRequest>(payload).Id;
                if (_sessions.Remove(id, out var s)) s.Dispose();
                return [];
            }

            case >= EngineWire.TestDepth and <= EngineWire.TestCrash when _tests:
                return Test(op, EngineWire.Read<TestRequest>(payload).Amount);
            default:
                throw new InvalidDataException($"Unknown engine request {op}.");
        }
    }

    private IPdfSession Session(int id) =>
        _sessions.TryGetValue(id, out var s) ? s : throw new InvalidOperationException("That file isn't open in the engine.");

    private static byte[] Json<T>(T value) =>
        System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(value, typeof(T), EngineJson.Default);

    private static LayerDto[] LayersOf(IPdfSession s) =>
        s.Layers.Select(l => new LayerDto(l.Id, l.Name, l.IsVisibleByDefault, l.IsVisible, l.IsLocked, l.Intents.ToArray(), l.GroupCount)).ToArray();

    [GeneratedRegex(@"_chvd/pages/([0-9a-f]{32})\.png")]
    private static partial Regex ImageAddress();

    private static IEnumerable<string> ImageTokens(string svg) =>
        ImageAddress().Matches(svg).Select(m => m.Groups[1].Value).Distinct(StringComparer.Ordinal);

    /// <summary>How a failure is told to the app, so it says it as it does today.</summary>
    public static ErrorReply Describe(Exception ex) => ex switch
    {
        Chuvadi.Pdf.Primitives.PdfPasswordRequiredException p => new("password", ex.Message, p.PasswordSupplied),
        Documents.DocumentViewException v => new("view", ex.Message, Reason: v.Reason.ToString()),   // step 2: as the viewer knows it
        Chuvadi.Pdf.Primitives.PdfParseException or Chuvadi.Pdf.Primitives.PdfCorruptionException => new("damaged", ex.Message),
        FileNotFoundException or DirectoryNotFoundException => new("notfound", ex.Message),
        IOException or UnauthorizedAccessException => new("io", ex.Message),
        OutOfMemoryException or InsufficientExecutionStackException => new("memory", ex.Message),
        _ => new("failed", ex.Message),
    };

    private byte[] Test(byte op, int amount)
    {
        switch (op)
        {
            case EngineWire.TestDepth:
                // On a thread-pool thread, as the reader's own render worker is: proves the default stack applies there.
                Task.Run(() => Recurse(amount)).GetAwaiter().GetResult();
                return [];
            case EngineWire.TestAllocate:
                for (var i = 0; i < amount; i++) _held.Add(GC.AllocateUninitializedArray<byte>(1024 * 1024));
                foreach (var b in _held) b[0] = 1;
                return [];
            case EngineWire.TestSpin:
                var until = Environment.TickCount64 + amount;
                while (Environment.TickCount64 < until) { }
                return [];
            default:
                if (amount == 0) Environment.FailFast("Engine test crash.");
                Recurse(int.MaxValue);   // a real stack overflow: can't be caught; the process ends
                return [];
        }
    }

    // About 1 KB of stack per frame.
    [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
    private static int Recurse(int depth)
    {
        Span<byte> pad = stackalloc byte[1000];
        pad[0] = (byte)depth;
        return depth <= 0 ? pad[0] : Recurse(depth - 1) + pad[0];
    }

    private sealed class FixedOwner(string owner) : IPageImageOwner
    {
        public string Current => owner;
    }
}
