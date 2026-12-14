using System.Diagnostics;
using Chuvadi.Pdf.Authoring;
using Chuvadi.Pdf.Graphics;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>D-202, engine step 1, piece 2: the app's client against the real engine program (built beside these
/// tests). Pages are the app's own, a crash or a runaway request ends only the engine, the next request starts
/// another, and files that were open come back on it by themselves.</summary>
[Collection("Engine")]
public class EngineClientTests
{
    private static string EngineFolder()
    {
        var here = AppContext.BaseDirectory;   // tests/ChuvadiReader.Hosting.Tests/bin/<Config>/net10.0/
        var config = new DirectoryInfo(here).Parent!.Name;
        var root = Path.GetFullPath(Path.Combine(here, "..", "..", "..", "..", ".."));
        return Path.Combine(root, "src", "ChuvadiReader.Engine", "bin", config, "net10.0");
    }

    private static ProcessParseEngineHost Host(bool tests = false)
    {
        var host = new ProcessParseEngineHost(EngineFolder());
        Assert.True(host.HasEngine, "The engine program wasn't built beside the tests: " + EngineFolder());
        if (tests) host.Environment["CHVD_ENGINE_TESTS"] = "1";
        return host;
    }

    private static string Pdf(string text, int pages = 1)
    {
        var b = PdfDocumentBuilder.Create();
        for (var i = 0; i < pages; i++)
            b.AddPage(new PageSize(300, 300)).DrawText($"{text} {i + 1}", 20, 150, "Helvetica-Bold", 24, Color.FromHex("#000000"));
        var path = Path.Combine(Path.GetTempPath(), $"chvd-engine-{Guid.NewGuid():N}.pdf");
        File.WriteAllBytes(path, b.ToByteArray());
        return path;
    }

    private sealed class Owner : IPageImageOwner
    {
        public string Current => "test";
    }

    [Fact]
    public async Task A_page_read_in_the_engine_is_the_apps_own_page()
    {
        var path = Pdf("Engine", 3);
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        Assert.NotNull(reader.Engine);
        using var session = await reader.OpenAsync(path, "e.pdf");
        Assert.IsType<EngineSession>(session);
        Assert.Equal(3, session.Document.PageCount);

        using var inApp = await new ChuvadiPdfReader().OpenAsync(path, "e.pdf");
        for (var p = 0; p < 3; p++) Assert.Equal(await inApp.RenderPageSvgAsync(p), await session.RenderPageSvgAsync(p));
        Assert.True(session.TryGetRenderedSvg(1, out _));
    }

    [Fact]
    public async Task A_page_drawn_far_from_the_focus_page_is_kept_as_in_the_app()
    {
        // Linux UI step 36a: page through a long file, then jump to its last page. The page script holds back its
        // "page in view" report for a moment after a jump, so the focus page is still the old one when the last page
        // is drawn; the drawing must still be kept (the app's own reader keeps the pages near the one just drawn).
        var path = Pdf("Far", 40);
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        using var session = await reader.OpenAsync(path, "far.pdf");
        session.SetFocusPage(5);
        for (var p = 0; p < 30; p++) await session.RenderPageSvgAsync(p);   // more than the 24 kept
        await session.RenderPageSvgAsync(39);                              // the jump; focus not yet moved
        Assert.True(session.TryGetRenderedSvg(39, out _), "the page just drawn is kept");

        using var inApp = await new ChuvadiPdfReader().OpenAsync(path, "far.pdf");
        inApp.SetFocusPage(5);
        for (var p = 0; p < 30; p++) await inApp.RenderPageSvgAsync(p);
        await inApp.RenderPageSvgAsync(39);
        Assert.True(inApp.TryGetRenderedSvg(39, out _), "as the app's own reader keeps it");
    }

    [Fact]
    public async Task Without_an_engine_the_app_reads_as_before()
    {
        using var reader = new EnginePdfReader(new NoParseEngineHost(), new PageImages(), new Owner());
        Assert.Null(reader.Engine);
        using var session = await reader.OpenAsync(Pdf("Plain"), "p.pdf");
        Assert.IsNotType<EngineSession>(session);
    }

    [Fact]
    public async Task Errors_read_as_they_do_in_the_app()
    {
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        await Assert.ThrowsAsync<FileNotFoundException>(() => reader.OpenAsync("/no/such.pdf", "n.pdf"));

        var junk = Path.Combine(Path.GetTempPath(), $"junk-{Guid.NewGuid():N}.pdf");
        File.WriteAllText(junk, "not a pdf");
        await Assert.ThrowsAsync<Chuvadi.Pdf.Primitives.PdfCorruptionException>(() => reader.OpenAsync(junk, "j.pdf"));

        var locked = Path.Combine(Path.GetTempPath(), $"locked-{Guid.NewGuid():N}.pdf");
        using (var d = Chuvadi.Pdf.Documents.PdfDocument.Open(Pdf("L")))
        using (var f = File.Create(locked))
            d.Save(f, Chuvadi.Pdf.IO.EncryptionOptions.Aes256("pw", "own"));
        Assert.False((await Assert.ThrowsAsync<PasswordNeededException>(() => reader.OpenAsync(locked, "l.pdf"))).PasswordSupplied);
        Assert.True((await Assert.ThrowsAsync<PasswordNeededException>(() => reader.OpenAsync(locked, "l.pdf", "nope"))).PasswordSupplied);
        using var ok = await reader.OpenAsync(locked, "l.pdf", "pw");
        Assert.Equal(1, ok.Document.PageCount);
    }

    [Fact]
    public async Task A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back()
    {
        var path = Pdf("Before", 2);
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        using var session = await reader.OpenAsync(path, "b.pdf");
        var before = await session.RenderPageSvgAsync(0);
        var engine = reader.Engine!;
        var generation = engine.Generation;

        var clock = Stopwatch.StartNew();
        var stopped = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestCrash, Json(new TestRequest(1)), TimeSpan.FromSeconds(30), "c.pdf"));   // a real stack overflow
        clock.Stop();
        Assert.Equal("stopped", stopped.Reason);
        Assert.Equal("c.pdf", stopped.FileName);
        Assert.True(clock.Elapsed < TimeSpan.FromSeconds(5), $"noticed after {clock.Elapsed.TotalMilliseconds:0} ms");
        // Linux finding 7: on the Windows runner the engine's stack-overflow text never reaches its error stream (empty
        // on every run since patch 43, even with the 1 s wait), so the dying line is checked where the runtime writes it.
        // The notice itself (a quick "stopped") and the reopen below are checked everywhere; the line only matters for
        // telling "memory" apart, which Windows' job object decides.
        if (!OperatingSystem.IsWindows()) Assert.Contains("Stack overflow", engine.LastDyingLine ?? "");

        // The file that was open comes back by itself on the next engine, and draws the same.
        session.DropRenderCache();
        Assert.Equal(before, await session.RenderPageSvgAsync(0));
        Assert.True(engine.Generation > generation);
        Assert.Equal(1, engine.Stops);
    }

    [Fact]
    public async Task A_request_past_its_time_ends_the_engine_and_the_next_one_works()
    {
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        var engine = reader.Engine!;
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);   // Linux finding 3: the engine is up, so the clock counts only the request
        var clock = Stopwatch.StartNew();
        var stopped = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestSpin, Json(new TestRequest(60_000)), TimeSpan.FromMilliseconds(800), "slow.pdf"));
        Assert.Equal("time", stopped.Reason);
        // Patch 48 (Web UI saw 4 s missed once on a busy Windows runner): the spin is 60 s, so anything well under it
        // proves the 800 ms limit ended the request; ending the engine itself can take seconds on a loaded runner.
        Assert.True(clock.Elapsed < TimeSpan.FromSeconds(15), $"{clock.Elapsed.TotalMilliseconds:0} ms");

        using var session = await reader.OpenAsync(Pdf("After"), "a.pdf");
        Assert.Equal(1, session.Document.PageCount);
    }

    [Fact]
    public async Task Too_much_memory_is_refused_under_the_heap_cap_and_the_engine_stays_up()
    {
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        var engine = reader.Engine!;
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        var generation = engine.Generation;
        var stopped = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestAllocate, Json(new TestRequest(1500)), TimeSpan.FromSeconds(30), "big.pdf"));   // 1.5 GB against D-219's 1 GB
        Assert.Equal("memory", stopped.Reason);
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        Assert.Equal(generation, engine.Generation);   // the same engine answered: refused, not ended
    }

    [Fact]
    public async Task On_Linux_memory_outside_the_heap_is_refused_under_the_hard_cap_and_the_engine_stays_up()
    {
        // E-1 (D-240): the heap cap doesn't see memory a library takes outside .NET; on Linux the engine's own
        // RLIMIT_DATA (D-219's 1.5 GB) does, as the job object does on Windows.
        if (!OperatingSystem.IsLinux()) return;
        var host = Host(tests: true);
        var mark = Guid.NewGuid().ToString("N");
        host.Environment["CHVD_TEST_MARK"] = mark;   // this test's own engine, whatever other engine tests start beside it
        using var reader = new EnginePdfReader(host, new PageImages(), new Owner());
        var engine = reader.Engine!;
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        var generation = engine.Generation;

        var limits = File.ReadAllLines($"/proc/{EngineProcessId(mark)}/limits").Single(l => l.StartsWith("Max data size"));
        Assert.Contains((3L << 29).ToString(System.Globalization.CultureInfo.InvariantCulture), limits);

        var stopped = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestNativeAllocate, Json(new TestRequest(2048)), TimeSpan.FromSeconds(30), "big.pdf"));   // 2 GB against 1.5 GB
        Assert.Equal("memory", stopped.Reason);
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        Assert.Equal(generation, engine.Generation);   // the same engine answered: refused, not ended
    }

    /// <summary>The engine started with <paramref name="mark"/> in its environment. The newest engine of this process
    /// isn't enough: the other engine test classes run beside this one, and the test failed 1 run in 5 picking theirs.</summary>
    private static int EngineProcessId(string mark) =>
        System.Diagnostics.Process.GetProcessesByName("ChuvadiReader.Engine")
            .Single(p =>
            {
                try { return File.ReadAllText($"/proc/{p.Id}/environ").Split('\0').Contains("CHVD_TEST_MARK=" + mark); }
                catch { return false; }
            }).Id;

    [Fact]
    public async Task A_file_that_stops_the_engine_twice_says_it_does_so_each_time()
    {
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        var engine = reader.Engine!;
        engine.RestScale = 0;   // no waiting in this test
        const string bad = "/files/bad.pdf";
        var first = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestCrash, Json(new TestRequest(0)), TimeSpan.FromSeconds(30), "bad.pdf", default, bad));
        Assert.False(EngineStop.From(first).EachTime);
        Assert.Equal(EngineStop.Title, EngineStop.From(first).Text);
        Assert.Equal("The reader stopped while reading it.", EngineStop.From(first).Detail);

        var second = await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestCrash, Json(new TestRequest(0)), TimeSpan.FromSeconds(30), "bad.pdf", default, bad));
        Assert.Equal(2, second.Times);
        Assert.Equal(EngineStop.EachTimeText, EngineStop.From(second).Text);
        Assert.Equal(2, engine.StopsOf(bad));
        Assert.Equal(0, engine.StopsOf("/files/other.pdf"));
    }

    [Fact]
    public async Task After_three_deaths_in_a_minute_the_next_start_waits()
    {
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        var engine = reader.Engine!;
        engine.RestScale = 0.1;   // 5 s becomes 0.5 s here
        for (var i = 0; i < 3; i++)
        {
            Assert.Equal(TimeSpan.Zero, engine.RestBeforeStart());
            await Assert.ThrowsAsync<EngineStoppedException>(() =>
                engine.SendAsync(EngineWire.TestCrash, Json(new TestRequest(0)), TimeSpan.FromSeconds(30), "x.pdf"));
        }

        Assert.Equal(TimeSpan.FromSeconds(5), engine.RestBeforeStart());
        var clock = Stopwatch.StartNew();
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        Assert.True(clock.Elapsed >= TimeSpan.FromMilliseconds(450), $"started after {clock.Elapsed.TotalMilliseconds:0} ms");
        Assert.Equal(TimeSpan.FromSeconds(20), engine.RestBeforeStart());   // the next wait is longer
    }

    [Fact]
    public async Task After_a_crash_the_replacement_engine_starts_at_once_without_waiting_for_a_request()
    {
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        var engine = reader.Engine!;
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        var before = engine.Generation;
        await Assert.ThrowsAsync<EngineStoppedException>(() =>
            engine.SendAsync(EngineWire.TestCrash, Json(new TestRequest(0)), TimeSpan.FromSeconds(30), "x.pdf"));

        var clock = Stopwatch.StartNew();
        while (!(engine.IsRunning && engine.Generation == before + 1) && clock.Elapsed < TimeSpan.FromSeconds(10))
            await Task.Delay(20);
        Assert.True(engine.IsRunning, "no engine was started after the crash");
        Assert.Equal(before + 1, engine.Generation);

        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);   // the next request uses it
        Assert.Equal(before + 1, engine.Generation);
    }

    [Fact]
    public async Task Closing_a_tab_drops_its_waiting_pages_and_never_opens_its_file_again()
    {
        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
        var engine = reader.Engine!;
        var session = await reader.OpenAsync(Pdf("Closed", pages: 8), "c.pdf");

        // The engine is busy with someone else's request; this tab asks for its pages meanwhile, then closes.
        var sentBefore = engine.Requests;
        var busy = engine.SendAsync(EngineWire.TestSpin, Json(new TestRequest(800)), TimeSpan.FromSeconds(30), null);
        for (var i = 0; i < 200 && engine.Requests == sentBefore; i++) await Task.Delay(10);   // the busy request is in the engine
        Assert.Equal(sentBefore + 1, engine.Requests);
        sentBefore = engine.Requests;
        var pages = Enumerable.Range(1, 8).Select(n => session.RenderPageSvgAsync(n)).ToList();
        session.Dispose();
        await busy;
        foreach (var p in pages)
            await Assert.ThrowsAnyAsync<OperationCanceledException>(() => p);

        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
        await Task.Delay(300);   // the close message is posted, not awaited
        Assert.True(engine.Requests - sentBefore <= 2, $"{engine.Requests - sentBefore} requests went out after the tab closed");   // the ping and the close
        Assert.Equal(string.Empty, await session.RenderPageSvgAsync(3));   // closed: draws nothing, sends nothing
    }

    [Fact]
    public async Task A_thumbnail_drawn_in_the_engine_is_the_apps_own_picture()
    {
        var path = Pdf("Thumb", pages: 2);
        var images = new PageImages();
        using var reader = new EnginePdfReader(Host(), images, new Owner());
        using var session = await reader.OpenAsync(path, "t.pdf");
        var svg = await session.RenderThumbnailAsync(1, 300);
        Assert.True(session.TryGetThumbnail(1, 300, out var cached));
        Assert.Same(svg, cached);

        var mine = new PageImages();
        using var inApp = await new ChuvadiPdfReader(mine, new Owner()).OpenAsync(path, "t.pdf");
        var own = await inApp.RenderThumbnailAsync(1, 300);
        static string Token(string s) => System.Text.RegularExpressions.Regex.Match(s, "_chvd/pages/([0-9a-f]{32})\\.png").Groups[1].Value;
        Assert.True(images.TryGet(Token(svg), "test", out var a));
        Assert.True(mine.TryGet(Token(own), "test", out var b));
        Assert.True(a.Span.SequenceEqual(b.Span), "the engine's thumbnail differs from the app's");
        Assert.Equal(own.Replace(Token(own), "x"), svg.Replace(Token(svg), "x"));
    }

    private static byte[] Json<T>(T value) =>
        System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(value, typeof(T), EngineJson.Default);
}
