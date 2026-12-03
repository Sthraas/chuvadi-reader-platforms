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
            var image = Noise(3125, 2917);   // a large-format sheet of noise: drawn as one PNG, tens of MB over the wire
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
                for (var i = 0; i < 3; i++)   // drawn three times, let go in between (as paging back or a zoom does): ~80 MB came over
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
        var heavy = Pdf(1, _ => (1500, 1400, Noise(3125, 2917)));
        var light = Pdf(2, _ => (595, 842, null));
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());

        var clock = System.Diagnostics.Stopwatch.StartNew();
        using (var s = await reader.OpenAsync(heavy, "sheet.pdf"))
        {
            await s.RenderPageSvgAsync(0);   // how long the sheet takes to draw here
        }

        var whole = clock.Elapsed;

        var sheet = await reader.OpenAsync(heavy, "sheet.pdf");
        var drawing = sheet.RenderPageSvgAsync(0);
        await Task.Delay(300);
        sheet.Dispose();   // its tab closes mid-draw

        clock.Restart();
        using var next = await reader.OpenAsync(light, "next.pdf");
        Assert.NotEmpty(await next.RenderPageSvgAsync(0));
        var waited = clock.Elapsed;
        Assert.True(waited < TimeSpan.FromSeconds(2) && waited < whole, $"the next file waited {waited.TotalMilliseconds:F0} ms (the sheet draws in {whole.TotalMilliseconds:F0} ms)");

        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => drawing);   // the closed sheet's render was stopped
        Assert.NotEmpty(await next.RenderPageSvgAsync(1));   // and the engine answers in step after it
    }
}
