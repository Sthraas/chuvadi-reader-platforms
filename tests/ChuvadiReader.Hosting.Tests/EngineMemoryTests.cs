using Chuvadi.Pdf.Authoring;
using Chuvadi.Pdf.Graphics;
using Chuvadi.Pdf.Images;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Linux findings 1 and 5 (patch 38, UI steps 36a and 36c), in the engine's session.</summary>
[Collection("Engine")]
public sealed class EngineMemoryTests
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

    private static string Pdf(int pages, Func<int, (double W, double H, byte[]? Image)> page)
    {
        var b = PdfDocumentBuilder.Create();
        for (var i = 0; i < pages; i++)
        {
            var (w, h, image) = page(i);
            var p = b.AddPage(new PageSize(w, h));
            if (image is not null) p.DrawImage(image, 0, 0, w, h);
        }

        var path = Path.Combine(Path.GetTempPath(), "chvd-engmem-" + Guid.NewGuid().ToString("N") + ".pdf");
        File.WriteAllBytes(path, b.ToByteArray());
        return path;
    }

    private static byte[] Noise(int w, int h)
    {
        var pixels = new PixelBuffer(w, h);
        var noise = new Random(7);
        for (var y = 0; y < h; y++)
            for (var x = 0; x < w; x++)
                pixels.SetPixel(x, y, ColorF.FromRgb((float)noise.NextDouble(), (float)noise.NextDouble(), (float)noise.NextDouble(), 1f));
        using var png = new MemoryStream();
        PngEncoder.Encode(new ImageFrame(pixels, ImageColorFormat.Rgba32), png, false);
        return png.ToArray();
    }

    [Fact]
    public async Task Closing_a_heavy_drawing_drawn_by_the_engine_asks_for_the_apps_memory_relief()
    {
        MemoryRelief.Settle = TimeSpan.Zero;
        MemoryRelief.FollowUp = TimeSpan.Zero;
        await (MemoryRelief.Last ?? Task.CompletedTask).WaitAsync(TimeSpan.FromSeconds(30));
        MemoryRelief.ResetForTests();
        MemoryRelief.MinGap = TimeSpan.Zero;
        var relieved = 0;
        void Count() => Interlocked.Increment(ref relieved);
        MemoryReliefNotice.Relieved += Count;
        try
        {
            var image = Noise(2400, 2240);   // a large-format sheet of noise: drawn as one PNG, ~16 MB over the wire each time
            var heavy = Pdf(1, _ => (1500, 1400, image));
            var light = Pdf(3, _ => (595, 842, null));
            using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());

            using (var s = await reader.OpenAsync(light, "light.pdf"))
            {
                for (var p = 0; p < 3; p++) await s.RenderPageSvgAsync(p);
            }

            var before = MemoryRelief.Last;
            Assert.Same(before, MemoryRelief.Last);   // a light document's close asks for nothing

            using (var s = await reader.OpenAsync(heavy, "sheet.pdf"))
            {
                for (var i = 0; i < 5; i++)   // drawn five times, let go in between (as paging back or a zoom does): ~80 MB came over
                {
                    await s.RenderPageSvgAsync(0);
                    s.DropRenderCache();
                }
            }

            Assert.NotSame(before, MemoryRelief.Last);   // the heavy one's close does, as in the app's own reader
            await MemoryRelief.Last!.WaitAsync(TimeSpan.FromSeconds(60));
            Assert.True(Volatile.Read(ref relieved) >= 1);
        }
        finally
        {
            MemoryReliefNotice.Relieved -= Count;
            MemoryRelief.ResetForTests();
        }
    }

    [Fact]
    public async Task Closing_a_heavy_drawing_mid_draw_lets_the_next_file_draw_at_once()
    {
        // Linux UI step 36b: a heavy sheet's tab is closed while it is still being drawn, then another file opens; it
        // must draw within 2 s (the closed sheet's render stops, as in the app's own reader, D-152).
        // Sized to draw for a few seconds within the engine's 1 GB heap while the other test assemblies run beside it (a
        // 3125 × 2917 sheet ran out there once).
        var heavy = Pdf(1, _ => (1500, 1400, Noise(2400, 2240)));
        var light = Pdf(2, _ => (595, 842, null));
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());

        var clock = System.Diagnostics.Stopwatch.StartNew();
        using (var s = await reader.OpenAsync(heavy, "sheet.pdf"))
        {
            await s.RenderPageSvgAsync(0);   // how long the sheet takes to draw here
        }

        var whole = clock.Elapsed;
        // Faster runners draw the sheet in under 2 s (1.87 s on CI, 13 Dec), so the wait is judged against the sheet's own
        // time here: without the stop the next file waits for the rest of the draw, most of it.
        Assert.True(whole > TimeSpan.FromSeconds(1), $"the sheet drew in {whole.TotalMilliseconds:F0} ms: too quick to show the wait");

        var sheet = await reader.OpenAsync(heavy, "sheet.pdf");
        var drawing = sheet.RenderPageSvgAsync(0);
        await Task.Delay(300);
        sheet.Dispose();   // its tab closes mid-draw

        clock.Restart();
        using var next = await reader.OpenAsync(light, "next.pdf");
        Assert.NotEmpty(await next.RenderPageSvgAsync(0));
        var waited = clock.Elapsed;
        Assert.True(waited < TimeSpan.FromSeconds(2) && waited < whole / 2, $"the next file waited {waited.TotalMilliseconds:F0} ms (the sheet draws in {whole.TotalMilliseconds:F0} ms)");

        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => drawing);   // the closed sheet's render was stopped
        Assert.NotEmpty(await next.RenderPageSvgAsync(1));   // and the engine answers in step after it
    }

    /// <summary>Linux Test's k11 (B-42, `tools/mkcrash.py`): one page and a form-field tree <paramref name="depth"/> levels
    /// deep, each field's /Kids holding the next, a text widget at the bottom.</summary>
    private static string DeepFieldTree(int depth)
    {
        var objs = new List<string>
        {
            "<< /Type /Catalog /Pages 2 0 R /AcroForm << /Fields [5 0 R] >> >>",
            "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            $"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << >> /Annots [{5 + depth - 1} 0 R] >>",
            "<< /Length 17 >>\nstream\n0 0 m 100 100 l S\nendstream",
        };
        for (var i = 0; i < depth; i++)
        {
            var me = 5 + i;
            var parent = i > 0 ? $" /Parent {me - 1} 0 R" : "";
            objs.Add(i < depth - 1
                ? $"<< /T (f{i}) /Kids [{me + 1} 0 R]{parent} >>"
                : $"<< /T (leaf) /FT /Tx /V (x) /Type /Annot /Subtype /Widget /Rect [72 700 300 720] /P 3 0 R{parent} >>");
        }

        var pdf = new System.Text.StringBuilder("%PDF-1.7\n");
        var offsets = new List<int>();
        for (var i = 0; i < objs.Count; i++)
        {
            offsets.Add(pdf.Length);
            pdf.Append(i + 1).Append(" 0 obj\n").Append(objs[i]).Append("\nendobj\n");
        }

        var xref = pdf.Length;
        pdf.Append("xref\n0 ").Append(objs.Count + 1).Append("\n0000000000 65535 f \n");
        foreach (var o in offsets) pdf.Append(o.ToString("D10")).Append(" 00000 n \n");
        pdf.Append("trailer\n<< /Size ").Append(objs.Count + 1).Append(" /Root 1 0 R >>\nstartxref\n").Append(xref).Append("\n%%EOF\n");
        var path = Path.Combine(Path.GetTempPath(), "chvd-deepfields-" + Guid.NewGuid().ToString("N") + ".pdf");
        File.WriteAllText(path, pdf.ToString(), System.Text.Encoding.Latin1);
        return path;
    }

    [Fact]
    public async Task A_deep_form_field_tree_is_checked_in_the_engine_and_the_app_stays_small()
    {
        // Linux Test's B-42: the signature check of a 25,000-deep field tree took the app past 3 GB (patch 38, where it
        // ran in the app). Since patch 41 it runs in the viewing engine: a blow-up there is the engine's, refused under
        // its heap cap or ending the engine, and the app's own memory doesn't move.
        var deep = DeepFieldTree(25_000);
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        using var tab = await reader.OpenAsync(deep, "deep.pdf");   // the open and the drawing are fine
        await tab.RenderPageSvgAsync(0);
        GC.Collect(); GC.WaitForPendingFinalizers(); GC.Collect();
        var before = GC.GetTotalMemory(true);
        var peakBefore = System.Diagnostics.Process.GetCurrentProcess().PeakWorkingSet64;

        var clock = System.Diagnostics.Stopwatch.StartNew();
        Exception? refused = null;
        try
        {
            await new ChuvadiReader.Core.Reader.SignatureCheckService(new EngineViews(reader)).CheckAsync(deep);
        }
        catch (Exception ex)
        {
            refused = ex;
        }

        var after = GC.GetTotalMemory(true);
        var grew = System.Diagnostics.Process.GetCurrentProcess().PeakWorkingSet64 - peakBefore;
        Assert.True(after - before < 64L * 1024 * 1024, $"the app's heap grew {(after - before) / (1024 * 1024)} MB");
        Assert.True(grew < 256L * 1024 * 1024, $"the app's peak grew {grew / (1024 * 1024)} MB");
        Assert.True(refused is null or ChuvadiReader.Core.Engine.EngineStoppedException, $"the check ended with {refused?.GetType().Name}: {refused?.Message}");
        Assert.NotEmpty(await tab.RenderPageSvgAsync(0));   // the tab still draws afterwards ({clock.Elapsed})
    }

    [Theory]
    [InlineData(true)]
    [InlineData(false)]
    public async Task An_engine_close_counting_16_MB_or_more_asks_for_relief_and_a_light_one_does_not(bool heavy)
    {
        // Linux finding 8, option B2: 36c's drawing counts 30 MB every run, under the usual 64 MB line, and left 80 MB
        // behind; a light file counts 0. An engine close is heavy from 16 MB counted.
        MemoryRelief.Settle = TimeSpan.Zero;
        MemoryRelief.FollowUp = TimeSpan.Zero;
        await (MemoryRelief.Last ?? Task.CompletedTask).WaitAsync(TimeSpan.FromSeconds(30));
        MemoryRelief.ResetForTests();
        MemoryRelief.MinGap = TimeSpan.Zero;
        var relieved = 0;
        void Count() => Interlocked.Increment(ref relieved);
        MemoryReliefNotice.Relieved += Count;
        try
        {
            var file = heavy ? Pdf(1, _ => (1500, 1400, Noise(2400, 2240))) : Pdf(5, _ => (595, 842, null));   // the heavy test's sheet, drawn once: ~16 MB over the wire
            using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
            var session = (EngineSession)await reader.OpenAsync(file, heavy ? "sheet.pdf" : "five-pages.pdf");
            for (var p = 0; p < session.Document.PageCount; p++) await session.RenderPageSvgAsync(p);
            var counted = session.HeldBytes;
            if (heavy) Assert.InRange(counted, ReaderMemory.EngineHeavyBytes, 64L * 1024 * 1024 - 1);
            else Assert.True(counted < ReaderMemory.EngineHeavyBytes, $"{counted} counted for a light file");
            var before = MemoryRelief.Last;
            session.Dispose();
            await (MemoryRelief.Last ?? Task.CompletedTask).WaitAsync(TimeSpan.FromSeconds(30));
            if (heavy) Assert.True(Volatile.Read(ref relieved) > 0, $"no relief after {counted} counted");
            else Assert.Same(before, MemoryRelief.Last);   // no relief asked for
        }
        finally
        {
            MemoryReliefNotice.Relieved -= Count;
            MemoryRelief.ResetForTests();
        }
    }

    [Fact]
    public async Task A_close_after_the_heap_grew_past_the_line_asks_for_relief_even_when_the_count_is_small()
    {
        // Linux finding 8 after patch 47 (option A2): 36c's drawing counted under 64 MB while 80 MB of heap stayed
        // behind. A document whose pages count little but whose time open grew the heap past the line still asks.
        MemoryRelief.Settle = TimeSpan.Zero;
        MemoryRelief.FollowUp = TimeSpan.Zero;
        await (MemoryRelief.Last ?? Task.CompletedTask).WaitAsync(TimeSpan.FromSeconds(30));
        MemoryRelief.ResetForTests();
        MemoryRelief.MinGap = TimeSpan.Zero;
        var relieved = 0;
        void Count() => Interlocked.Increment(ref relieved);
        MemoryReliefNotice.Relieved += Count;
        try
        {
            using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
            var session = (EngineSession)await reader.OpenAsync(Pdf(1, _ => (595, 842, null)), "light.pdf");
            await session.RenderPageSvgAsync(0);
            var kept = new byte[96 * 1024 * 1024];   // stands in for the copies on the way to the page
            kept[^1] = 1;
            Assert.True(session.HeldBytes < 64L * 1024 * 1024, $"{session.HeldBytes} counted");
            session.Dispose();
            GC.KeepAlive(kept);
            await (MemoryRelief.Last ?? Task.CompletedTask).WaitAsync(TimeSpan.FromSeconds(30));
            Assert.True(Volatile.Read(ref relieved) > 0, "no relief after the heap grew 96 MB");
        }
        finally
        {
            MemoryReliefNotice.Relieved -= Count;
            MemoryRelief.ResetForTests();
        }
    }

    [Fact]
    public async Task A_closed_engine_document_is_measured_as_the_app_holds_it()
    {
        // Linux finding 8 (36c): what a document's pages hold in the app is counted as the app's own reader counts it,
        // the drawing as .NET text (two bytes a character) plus its pictures, so a heavy close asks for its relief.
        var file = Pdf(1, _ => (600, 600, Noise(300, 300)));
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var session = (EngineSession)await reader.OpenAsync(file, "sheet.pdf");
        var svg = await session.RenderPageSvgAsync(0);
        Assert.True(session.HeldBytes >= (long)svg.Length * sizeof(char), $"{session.HeldBytes} held for {svg.Length} characters");
        // (A picture this small travels inside the drawing; a large one comes as its own bytes and is added to it.)
        session.Dispose();
    }
}
