using System.Buffers.Binary;
using System.Text.RegularExpressions;
using ChuvadiReader.Core.Reader;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>D-226 (BUG-25): Arrange's thumbnails are small pictures drawn with Chuvadi's own rasteriser, not full pages
/// with live text; they are kept with the document and let go with it.</summary>
public class ThumbnailTests
{
    private sealed class Owner : ChuvadiReader.Platform.IPageImageOwner
    {
        public string Current => "thumbs";
    }

    internal static (int W, int H) PngSize(ReadOnlySpan<byte> png) =>
        (BinaryPrimitives.ReadInt32BigEndian(png[16..20]), BinaryPrimitives.ReadInt32BigEndian(png[20..24]));

    internal static string TokenOf(string svg) => Regex.Match(svg, "_chvd/pages/([0-9a-f]{32})\\.png").Groups[1].Value;

    [Theory]
    [InlineData(300)]
    [InlineData(1200)]
    public async Task A_thumbnail_is_one_small_picture_no_larger_than_asked(int max)
    {
        var images = new PageImages();
        using var session = await new ChuvadiPdfReader(images, new Owner()).OpenAsync(TestPdf.TextPage("Thumbnail", 612, 792), "t.pdf");
        var svg = await session.RenderThumbnailAsync(0, max);

        Assert.Contains("<image", svg);
        Assert.DoesNotContain("<text", svg);   // no live text in the page's browser
        Assert.True(images.TryGet(TokenOf(svg), "thumbs", out var png));
        var (w, h) = PngSize(png.Span);
        Assert.True(Math.Max(w, h) <= max, $"{w}×{h}");
        Assert.True(Math.Max(w, h) >= max * 0.9 || max * 72d / 792 > 150, $"{w}×{h}");   // as large as asked (up to 150 dpi)
        Assert.True(session.TryGetThumbnail(0, max, out var again));
        Assert.Same(svg, again);
        Assert.False(session.TryGetThumbnail(0, max == 300 ? 1200 : 300, out _));   // each size on its own
        Assert.False(session.TryGetRenderedSvg(0, out _));   // no full page was drawn for it
    }

    [Fact]
    public async Task Thumbnails_are_let_go_with_their_document()
    {
        var images = new PageImages();
        var session = await new ChuvadiPdfReader(images, new Owner()).OpenAsync(TestPdf.TextPage("Gone"), "g.pdf");
        await session.RenderThumbnailAsync(0, 300);
        await session.RenderThumbnailAsync(0, 1200);
        Assert.Equal(2, images.Count);
        session.Dispose();
        Assert.Equal(0, images.Count);
        Assert.Equal(string.Empty, await session.RenderThumbnailAsync(0, 300));
    }
}
