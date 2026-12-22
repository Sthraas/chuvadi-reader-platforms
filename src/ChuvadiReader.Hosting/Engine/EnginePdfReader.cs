using System.Collections.Concurrent;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Platform;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// D-202, engine step 1: the app's <see cref="IPdfReader"/>. Where the host has an engine, files are read there and
/// only text and bytes come back; where it has none, the app's own reader is used, exactly as before. The Ui sees the
/// same <see cref="IPdfSession"/> either way.
/// </summary>
public sealed class EnginePdfReader : IPdfReader, IDisposable
{
    private readonly ChuvadiPdfReader _inApp;
    private readonly EngineConnection? _engine;
    private readonly PageImages _images;
    private readonly IPageImageOwner _owner;

    /// <param name="host">The host's engine, if it has one.</param>
    /// <param name="images">Where page images are kept.</param>
    /// <param name="owner">Whose page images they are.</param>
    /// <param name="ledger">The process's record of engine deaths, shared with the writing jobs' engines (portal contract
    /// items 1 and 2).</param>
    public EnginePdfReader(IParseEngineHost host, PageImages images, IPageImageOwner owner, EngineLedger? ledger = null)
    {
        _images = images;
        _owner = owner;
        _inApp = new ChuvadiPdfReader(images, owner);
        if (host.HasEngine)
        {
            var profile = host.Profile;   // W-13: the host's limits and start time (the desktop's unless it says otherwise)
            _engine = new EngineConnection(host, profile.Limits, ledger);
            if (profile.Starts == EngineStartsWhen.SoonAfterFirstScreen) _engine.WarmUpSoon();   // E1: about a second after the first screen, never in its way; E2 starts with the first document
        }
    }

    /// <summary>The engine connection, when there is one (tests and the crash proofs look at it).</summary>
    public EngineConnection? Engine => _engine;

    public async Task<IPdfSession> OpenAsync(string path, string fileName, string? password = null,
        CancellationToken cancellationToken = default, bool transparentBackground = false)
    {
        if (_engine is null) return await _inApp.OpenAsync(path, fileName, password, cancellationToken, transparentBackground).ConfigureAwait(false);
        var request = new OpenRequest(path, fileName, password, transparentBackground);
        var session = new EngineSession(_engine, request, _images, _owner.Current);
        await session.OpenAsync(cancellationToken).ConfigureAwait(false);
        return session;
    }

    public void Dispose() => _engine?.Dispose();
}

/// <summary>D-219: the desktop engine's limits (now kept in the platform contract's <see cref="EngineProfile"/>, W-13);
/// the time limits per request.</summary>
public static class EngineLimits
{
    public static readonly EngineStart Desktop = EngineProfile.Desktop.Limits;

    /// <summary>Per request (section 3).</summary>
    public static readonly TimeSpan Open = TimeSpan.FromSeconds(30), Render = TimeSpan.FromSeconds(30), Small = TimeSpan.FromSeconds(10);
}

/// <summary>One file open in the engine, as the Ui's <see cref="IPdfSession"/>. Everything the person did lives in the
/// app; the engine holds only the open file and its caches, so after a restart the session quietly opens the file
/// again (and puts its layers back) before its next request.</summary>
public sealed class EngineSession : IPdfSession
{
    private const int KeepPages = 24;   // as BUG-20's in-app limit
    private readonly EngineConnection _engine;
    private readonly OpenRequest _request;
    private readonly PageImages _images;
    private readonly string _owner;
    private readonly ConcurrentDictionary<int, (string Svg, string[] Tokens)> _pages = new();
    private readonly ConcurrentDictionary<(int Page, int Max), (string Svg, string[] Tokens)> _thumbs = new();   // D-226
    private readonly Dictionary<string, bool> _layerChanges = new(StringComparer.Ordinal);
    private int _id;
    private int _openedOn = -1;
    private int _focus;
    private int _generation;
    private bool _closed;
    private readonly CancellationTokenSource _closing = new();   // CR21: closing the tab stops its waiting requests
    private EngineStoppedException? _stoppedHere;

    internal EngineSession(EngineConnection engine, OpenRequest request, PageImages images, string owner)
    {
        _engine = engine;
        _request = request;
        _images = images;
        _owner = owner;
        _heapAtOpen = GC.GetTotalMemory(forceFullCollection: false);
    }

    /// <summary>Linux finding 8, option A2: the .NET heap when this document opened, so its close can see how much the
    /// heap grew while it was open (the copies on the way to the page and the Ui's buffers are more than the count).</summary>
    private readonly long _heapAtOpen;

    public PdfDocumentVm Document { get; private set; } = new() { FileName = string.Empty, PageCount = 0 };

    public IReadOnlyList<PdfLayerInfo> Layers { get; private set; } = [];

    public bool CanToggleLayers { get; private set; }

    public int RenderGeneration => _generation;

    public event EventHandler? RenderInvalidated;

    internal async Task OpenAsync(CancellationToken ct)
    {
        var reply = EngineWire.Read<OpenReply>(await SendAsync(EngineWire.Open, Json(_request), EngineLimits.Open, ct).ConfigureAwait(false));
        _id = reply.Id;
        _openedOn = _engine.Generation;
        Document = new PdfDocumentVm
        {
            FileName = reply.FileName, PageCount = reply.PageCount, IsEncrypted = reply.IsEncrypted,
            AllowsPrinting = reply.AllowsPrinting, IsXfaForm = reply.IsXfaForm,
        };
        CanToggleLayers = reply.CanToggleLayers;
        Layers = ToInfo(reply.Layers);

        // After a restart: the layers the person changed, back as they were.
        foreach (var (layer, visible) in _layerChanges.ToList())
        {
            var r = EngineWire.Read<LayersReply>(await SendAsync(EngineWire.Layers, Json(new LayerRequest(_id, layer, visible, false)), EngineLimits.Small, ct).ConfigureAwait(false));
            Layers = ToInfo(r.Layers);
        }
    }

    private async Task EnsureOpenAsync(CancellationToken ct)
    {
        ObjectDisposedException.ThrowIf(_closed, this);

        // No loops (D-202): the file that stopped the engine isn't opened again by itself; its tab's Try again makes
        // a new session. Every other file opens again quietly on the new engine.
        if (_stoppedHere is not null) throw _stoppedHere;
        if (_openedOn != _engine.Generation || !_engine.IsRunning) await OpenAsync(ct).ConfigureAwait(false);
    }

    private async Task<byte[]> SendAsync(byte op, byte[] payload, TimeSpan limit, CancellationToken ct)
    {
        // CR21: a request still waiting for its turn when the tab closes is dropped, never sent; nor does a closed tab
        // open its file again on a new engine.
        using var both = CancellationTokenSource.CreateLinkedTokenSource(ct, _closing.Token);
        try
        {
            return await _engine.SendAsync(op, payload, limit, _request.FileName, both.Token, _request.Path).ConfigureAwait(false);
        }
        catch (EngineStoppedException ex) when (ex.Reason != "memory")
        {
            _stoppedHere = ex;   // this file did it
            throw;
        }
    }

    public bool TryGetRenderedSvg(int pageNumber, out string svg)
    {
        if (_pages.TryGetValue(pageNumber, out var page))
        {
            svg = page.Svg;
            return true;
        }

        svg = string.Empty;
        return false;
    }

    public async Task<string> RenderPageSvgAsync(int pageNumber, CancellationToken cancellationToken = default)
    {
        if (_pages.TryGetValue(pageNumber, out var cached)) return cached.Svg;
        if (_closed) return string.Empty;   // as the in-app session: a closed document draws nothing
        var generation = _generation;
        await EnsureOpenAsync(cancellationToken).ConfigureAwait(false);
        var payload = await SendAsync(EngineWire.Render, Json(new PageRequest(_id, pageNumber)), EngineLimits.Render, cancellationToken).ConfigureAwait(false);
        var (svg, tokens) = TakeImages(payload);

        if (generation != _generation || _closed)
        {
            foreach (var t in tokens) _images.Remove(t);   // the layers changed while it was drawn: not kept
            return svg;
        }

        _pages[pageNumber] = (svg, tokens);
        KeepNear(pageNumber);   // as the app's own reader: the pages near the one just drawn, so it is never the one dropped
        return svg;
    }

    /// <summary>The page's images go into the app's own store, under this tab's owner, and the page points at them
    /// there: the app's image address (D-158) serves them as before.</summary>
    private (string Svg, string[] Tokens) TakeImages(byte[] payload)
    {
        var (head, images) = EngineWire.UnpackPage(payload);
        var svg = head.Svg;
        // 36c, Linux finding 8: what this document's pages hold in the app, counted as the app's own reader counts it
        // (the drawing as .NET text, two bytes a character, plus its pictures), not the bytes received: a drawing
        // received as somewhat under 64 MB held about 100 MB here, and its close asked for no relief.
        long held = (long)svg.Length * sizeof(char);
        foreach (var image in images) held += image.Length;
        Interlocked.Add(ref _received, held);
        var tokens = new string[head.Images.Length];
        for (var i = 0; i < head.Images.Length; i++)
        {
            tokens[i] = _images.Add(_owner, images[i]);
            svg = svg.Replace(PageImages.AddressOf(head.Images[i].Token), PageImages.AddressOf(tokens[i]), StringComparison.Ordinal);
        }

        return (svg, tokens);
    }

    public bool TryGetThumbnail(int pageNumber, int maxPixels, out string svg)
    {
        if (_thumbs.TryGetValue((pageNumber, maxPixels), out var t))
        {
            svg = t.Svg;
            return true;
        }

        svg = string.Empty;
        return false;
    }

    /// <summary>D-226: drawn in the engine too, so a hostile file on Arrange's shelf stops only the engine.</summary>
    public async Task<string> RenderThumbnailAsync(int pageNumber, int maxPixels, CancellationToken cancellationToken = default)
    {
        if (_thumbs.TryGetValue((pageNumber, maxPixels), out var cached)) return cached.Svg;
        if (_closed) return string.Empty;
        var generation = _generation;
        await EnsureOpenAsync(cancellationToken).ConfigureAwait(false);
        var payload = await SendAsync(EngineWire.Thumbnail, Json(new ThumbnailRequest(_id, pageNumber, maxPixels)), EngineLimits.Render, cancellationToken).ConfigureAwait(false);
        var (svg, tokens) = TakeImages(payload);
        if (generation != _generation || _closed)
        {
            foreach (var t in tokens) _images.Remove(t);
            return svg;
        }

        _thumbs[(pageNumber, maxPixels)] = (svg, tokens);
        return svg;
    }

    public void SetFocusPage(int? pageNumber)
    {
        if (pageNumber is not { } p) return;
        _focus = p;
        KeepNear(p);
        _engine.Post(EngineWire.Focus, Json(new FocusRequest(_id, p)));
    }

    /// <summary>BUG-20: the app keeps the drawn pages nearest the view, and lets the far ones' images go.</summary>
    private void KeepNear(int focus)
    {
        if (_pages.Count <= KeepPages) return;
        foreach (var far in _pages.Keys.OrderByDescending(k => Math.Abs(k - focus)).Take(_pages.Count - KeepPages).ToList())
        {
            if (_pages.TryRemove(far, out var gone))
                foreach (var t in gone.Tokens) _images.Remove(t);
        }
    }

    public void DropRenderCache()
    {
        ClearPages();
        _engine.Post(EngineWire.DropCache, Json(new IdRequest(_id)));
    }

    private void ClearPages()
    {
        foreach (var key in _pages.Keys.ToList())
        {
            if (_pages.TryRemove(key, out var gone))
                foreach (var t in gone.Tokens) _images.Remove(t);
        }

        foreach (var key in _thumbs.Keys.ToList())
        {
            if (_thumbs.TryRemove(key, out var gone))
                foreach (var t in gone.Tokens) _images.Remove(t);
        }
    }

    public void SetLayerVisible(string layerId, bool visible)
    {
        _layerChanges[layerId] = visible;
        ChangeLayers(new LayerRequest(_id, layerId, visible, false));
    }

    public void ResetLayerVisibility()
    {
        _layerChanges.Clear();
        ChangeLayers(new LayerRequest(_id, null, false, true));
    }

    private void ChangeLayers(LayerRequest request)
    {
        try
        {
            var r = EngineWire.Read<LayersReply>(SendAsync(EngineWire.Layers, Json(request), EngineLimits.Small, CancellationToken.None).GetAwaiter().GetResult());
            Layers = ToInfo(r.Layers);
        }
        catch (EngineStoppedException)
        {
            // Kept in _layerChanges and put back when the file opens again.
        }

        Interlocked.Increment(ref _generation);
        ClearPages();
        RenderInvalidated?.Invoke(this, EventArgs.Empty);
    }

    public void Dispose()
    {
        if (_closed) return;
        _closed = true;
        try { _closing.Cancel(); } catch (ObjectDisposedException) { }
        ClearPages();
        if (_openedOn == _engine.Generation)
        {
            _engine.Cancel(_id);   // Linux 36b: a page still being drawn stops now, so the next file doesn't wait for it
            _engine.Post(EngineWire.Close, Json(new IdRequest(_id)));
        }

        // Linux 36c: the engine gives its own memory back; the app keeps what the pages brought over the wire (their
        // text and pictures, now garbage) until something collects. A heavy close asks for the same relief as the
        // app's own reader, so the app's heap is collected and the host's trim runs after it.
        // Linux finding 8 after patch 47 (21 Dec): 36c's drawing counted 30 MB and grew the heap 40-47 MB, under the
        // usual 64 MB line both ways, while 80 MB stayed behind. Option B2: an engine close is heavy from 16 MB counted
        // (exact, the same every run; a light file counts 0), and the heap's growth since the open (A2) stays as a
        // second way in. Growth from other tabs counts too; at worst one extra relief, spaced by MemoryRelief.MinGap.
        var grown = Math.Max(0, GC.GetTotalMemory(forceFullCollection: false) - _heapAtOpen);
        ChuvadiReader.Core.Reader.ReaderMemory.AfterEngineClose(Interlocked.Read(ref _received), grown);
    }

    /// <summary>36c: bytes this document's pages and thumbnails hold in the app: their drawings as .NET text (two bytes a
    /// character) and their pictures, the same measure as the app's own reader (Linux finding 8).</summary>
    private long _received;

    /// <summary>For tests: what <see cref="_received"/> holds now.</summary>
    internal long HeldBytes => Interlocked.Read(ref _received);

    private static IReadOnlyList<PdfLayerInfo> ToInfo(LayerDto[] layers) =>
        layers.Select(l => new PdfLayerInfo(l.Id, l.Name, l.IsVisibleByDefault, l.IsVisible, l.IsLocked, l.Intents, l.GroupCount)).ToList();

    private static byte[] Json<T>(T value) =>
        System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(value, typeof(T), EngineJson.Default);
}
