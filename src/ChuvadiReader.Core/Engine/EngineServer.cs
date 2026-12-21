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
    private readonly Dictionary<int, Documents.WorkbookView> _books = new();   // D-202 B1: too large to send whole
    private readonly bool _tests;
    private readonly List<byte[]> _held = new();
    private readonly List<IntPtr> _nativeHeld = new();   // TestNativeAllocate: memory taken outside .NET, as a library's native code would
    private int _nextId;

    /// <param name="tests">Honour the testing requests (deep recursion, allocation, spin, crash). Only the tests and
    /// the crash proofs turn this on (CHVD_ENGINE_TESTS=1); the app never sends them.</param>
    public EngineServer(bool tests = false)
    {
        _tests = tests;
        _reader = new ChuvadiPdfReader(_images, new FixedOwner(Owner));
    }

    // Linux 36b: the render being answered, so a Cancel for its document stops it.
    private readonly object _running = new();
    private int _runningId = -1;
    private CancellationTokenSource? _runningCancel;

    /// <summary>Answers requests from <paramref name="input"/> until it ends or a Quit arrives. One at a time, in order,
    /// as always; a reading thread beside it acts on a <see cref="EngineWire.Cancel"/> at once (Linux 36b).</summary>
    public void Serve(Stream input, Stream output)
    {
        // Not disposed: the reading thread may still be completing it as the worker leaves on a Quit (it is garbage once
        // both are done).
        var queue = new System.Collections.Concurrent.BlockingCollection<(byte Code, byte[] Payload)>();
        var reading = new Thread(() =>
        {
            try
            {
                while (EngineWire.Read(input, code => EngineWire.CarriesFile(code) ? EngineWire.MaxJobFrame : EngineWire.MaxFrame) is { } frame)
                {
                    if (frame.Code == EngineWire.Cancel)
                    {
                        CancelRunning(EngineWire.Read<IdRequest>(frame.Payload).Id);
                        continue;
                    }

                    queue.Add(frame);
                    if (frame.Code == EngineWire.Quit) break;
                }
            }
            catch (Exception) { /* the input broke: the app is gone */ }
            finally
            {
                try { queue.CompleteAdding(); } catch (Exception) { /* already complete */ }
            }
        }) { IsBackground = true, Name = "engine input" };
        reading.Start();

        foreach (var frame in queue.GetConsumingEnumerable())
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

    private CancellationTokenSource Running(int id)
    {
        var cancel = new CancellationTokenSource();
        lock (_running)
        {
            _runningId = id;
            _runningCancel = cancel;
        }

        return cancel;
    }

    private void NotRunning()
    {
        lock (_running)
        {
            _runningId = -1;
            _runningCancel = null;
        }
    }

    /// <summary>Linux 36b: the document's tab closed; its render, if it is the one being drawn, stops now, as the app's
    /// own reader drops a closed document's render (D-152), so the next file need not wait for it.</summary>
    private void CancelRunning(int id)
    {
        lock (_running)
        {
            if (_runningId == id) _runningCancel?.Cancel();
        }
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
                // Engine step 2: read here with the app's own reader and limits; the model goes back as JSON. B-45: the
                // app read the file's bytes (with a cancel) and sent them, so a stuck disk never reaches the engine.
                var (head, bytes) = EngineJobs.Unpack(payload, "request");
                var r = System.Text.Json.JsonSerializer.Deserialize(head.Span, EngineJson.Default.WordRequest)!;
                var view = Documents.DocxViewService.ReadHere(r.Path, bytes.ToArray(), r.Password, r.ServerSide, CancellationToken.None);
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(view, EngineJson.Default.WordView);
            }

            case EngineWire.LoadWorkbook:
            {
                var (head, bytes) = EngineJobs.Unpack(payload, "request");   // B-45: the bytes the app read
                var r = System.Text.Json.JsonSerializer.Deserialize(head.Span, EngineJson.Default.WorkbookRequest)!;
                var service = new Documents.XlsxViewService
                {
                    Culture = r.Culture is null ? null : System.Globalization.CultureInfo.GetCultureInfo(r.Culture),
                };
                var loaded = service.LoadBytes(bytes.ToArray(), r.Password);
                var whole = System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(loaded, EngineJson.Default.WorkbookView);
                if (whole.Length <= r.MaxBytes) return [EngineWire.WholeModel, .. whole];

                // D-202 B1: too large to send whole. The workbook stays here; its layout goes, and the app asks for the
                // rows it shows.
                var id = ++_nextId;
                _books[id] = loaded;
                var layout = loaded with
                {
                    Sheets = loaded.Sheets.Select(s => s with { Cells = [], CellCount = s.CellCount, CellLastRow = s.CellLastRow, CellLastCol = s.CellLastCol }).ToList(),
                };
                return [EngineWire.LayoutOnly, .. System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new WorkbookLayout(id, layout), EngineJson.Default.WorkbookLayout)];
            }

            case EngineWire.LoadText:
            {
                var (head, bytes) = EngineJobs.Unpack(payload, "request");   // B-45: the bytes the app read
                var r = System.Text.Json.JsonSerializer.Deserialize(head.Span, EngineJson.Default.TextRequest)!;
                var doc = new Documents.TextViewService(r.MaxBytes).FromBytes(r.Path, bytes.ToArray(), r.CodePage);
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

            case EngineWire.RunJob:
                return EngineJobs.Run(payload);

            case EngineWire.RunReader:
                return EngineReads.Run(System.Text.Json.JsonSerializer.Deserialize(payload, ReadJson.Default.ReadRequest)!);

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
                    using var cancel = Running(r.Id);
                    try
                    {
                        svg = Session(r.Id).RenderPageSvgAsync(r.Page, cancel.Token).GetAwaiter().GetResult();
                    }
                    finally
                    {
                        NotRunning();
                    }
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

            case EngineWire.SheetRows:
            {
                var r = EngineWire.Read<SheetRequest>(payload);
                var cells = Book(r.Id).Sheets[r.Sheet].CellsInRows(r.From, r.To);
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new CellList([.. cells]), EngineJson.Default.CellList);
            }

            case EngineWire.SheetFind:
            {
                var r = EngineWire.Read<SheetRequest>(payload);
                var hits = Book(r.Id).Sheets[r.Sheet].FindCells(r.Query ?? string.Empty);
                var flat = new int[hits.Count * 2];
                for (var i = 0; i < hits.Count; i++) (flat[2 * i], flat[2 * i + 1]) = hits[i];
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new HitList(flat), EngineJson.Default.HitList);
            }

            case EngineWire.SheetColumn:
            {
                var r = EngineWire.Read<SheetRequest>(payload);
                var cells = Book(r.Id).Sheets[r.Sheet].Cells.Where(c => c.Col == r.From).Take(Math.Max(1, r.To));
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new CellList([.. cells]), EngineJson.Default.CellList);
            }

            case EngineWire.WorkbookText:
                return System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new TextAnswer(Book(EngineWire.Read<IdRequest>(payload).Id).ToText()), EngineJson.Default.TextAnswer);

            case EngineWire.CloseWorkbook:
                _books.Remove(EngineWire.Read<IdRequest>(payload).Id);
                return [];

            case EngineWire.Close:
            {
                var id = EngineWire.Read<IdRequest>(payload).Id;
                if (_sessions.Remove(id, out var s)) s.Dispose();
                return [];
            }

            case >= EngineWire.TestDepth and <= EngineWire.TestNativeAllocate when _tests:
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
    private Documents.WorkbookView Book(int id) =>
        _books.TryGetValue(id, out var b) ? b : throw new InvalidOperationException("That workbook isn't open in the engine.");

    public static ErrorReply Describe(Exception ex) => ex switch
    {
        Chuvadi.Pdf.Primitives.PdfPasswordRequiredException p => new("password", ex.Message, p.PasswordSupplied),
        Documents.DocumentViewException v => new("view", ex.Message, Reason: v.Reason.ToString(), Detail: v.InnerException?.Message),   // step 2: as the viewer knows it, with the system's own text for Details (WT-10)
        // Step 3: the tools' own refusals come back as the same exceptions, so the Ui says them as before.
        Documents.LockNeedsPasswordException l => new("lock", ex.Message, Reason: l.Need.ToString()),
        Documents.AssembleNeedsOwnerException a => new("assemble", ex.Message, Reason: a.FileName),
        Documents.TextNotHeldException => new("textnotheld", ex.Message),
        Documents.PasswordRemovalRefusedException => new("passwordremoval", ex.Message),
        Documents.LockChoiceNeededException => new("lockchoice", ex.Message),
        Reader.SourceChangedException sc => new("sourcechanged", ex.Message, Reason: sc.Missing ? "missing" : "changed"),
        Chuvadi.Pdf.Primitives.PdfParseException or Chuvadi.Pdf.Primitives.PdfCorruptionException => new("damaged", ex.Message),
        FileNotFoundException or DirectoryNotFoundException => new("notfound", ex.Message),
        IOException or UnauthorizedAccessException => new("io", ex.Message),
        OutOfMemoryException or InsufficientExecutionStackException => new("memory", ex.Message),
        OperationCanceledException => new("cancelled", ex.Message),   // Linux 36b: its tab closed while it was drawn
        InvalidOperationException => new("invalid", ex.Message),   // step 3: a tool's sentence, said as it is
        _ => new("failed", ex.Message),
    };

    private byte[] Test(byte op, int amount)
    {
        switch (op)
        {
            case EngineWire.TestDepth:
                // D-249 (5): on a deep-work thread, where the reader draws pages: proves its stated 16 MB stack (on every
                // runtime, Mono's pool included, whose stack the engine's runtime setting can't raise).
                DeepWork.RunAsync(() => Recurse(amount)).GetAwaiter().GetResult();
                return [];
            case EngineWire.TestAllocate:
                for (var i = 0; i < amount; i++) _held.Add(GC.AllocateUninitializedArray<byte>(1024 * 1024));
                foreach (var b in _held) b[0] = 1;
                return [];
            case EngineWire.TestNativeAllocate:
                // E-1 (D-240): memory outside the managed heap, in 64 MB blocks, which the heap cap doesn't see. Under
                // the Linux engine's RLIMIT_DATA a block past the cap is refused (malloc returns null), which .NET
                // reports as OutOfMemoryException: the "memory" answer, and the engine stays up.
                for (var i = 0; i < (amount + 63) / 64; i++)
                {
                    var block = System.Runtime.InteropServices.Marshal.AllocHGlobal(64 * 1024 * 1024);   // malloc on Linux
                    System.Runtime.InteropServices.Marshal.WriteByte(block, 1);
                    _nativeHeld.Add(block);
                }

                return [];
            case EngineWire.TestSpin:
                var until = Environment.TickCount64 + amount;
                while (Environment.TickCount64 < until) { }
                return [];
            case EngineWire.TestCrash:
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
