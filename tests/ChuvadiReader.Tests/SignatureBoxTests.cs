using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using Chuvadi.Pdf.Authoring;
using Chuvadi.Pdf.Documents;
using Chuvadi.Pdf.Graphics;
using Chuvadi.Pdf.Rendering;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Tests;

/// <summary>D-228: the visible signature box of Protect > Sign with certificate. Its place (bottom-right of the last
/// page by default, then where it was dragged), its wording (the certificate's name and the local time, Reason and
/// Place when ticked; never "valid" or "verified"), the optional picture, invisible signing staying as it was, and
/// the warning when a new box would cover an earlier one.</summary>
public sealed class SignatureBoxTests
{
    private static readonly TimeZoneInfo Ist = TimeZoneInfo.CreateCustomTimeZone("test-ist", TimeSpan.FromMinutes(330), "India Standard Time", "India Standard Time");

    private static string Pdf(int pages = 2)
    {
        var b = PdfDocumentBuilder.Create();
        for (int i = 0; i < pages; i++)
        {
            var pb = b.AddPage(new PageSize(595, 842));
            pb.DrawRectangle(0, 0, 595, 842, Color.FromHex("#FFFFFF"), Color.FromHex("#FFFFFF"), 0);
            pb.DrawText($"Discharge summary — page {i + 1}", 60, 760, "Helvetica", 14, Color.FromHex("#000000"));
        }

        return TestPdf.WriteTemp(b.ToByteArray());
    }

    private static string Pfx(string cn)
    {
        using var key = RSA.Create(2048);
        using var cert = new CertificateRequest($"CN={cn}, O=Chuvadi Test", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1)
            .CreateSelfSigned(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddYears(1));
        var path = Path.Combine(Path.GetTempPath(), "chuvadi-test-" + Guid.NewGuid().ToString("N") + ".pfx");
        File.WriteAllBytes(path, cert.Export(X509ContentType.Pfx, "pw"));
        return path;
    }

    /// <summary>TEST FIXTURE ONLY: a 2 × 2 PNG (black and white).</summary>
    private static readonly byte[] TinyPng = Convert.FromBase64String(
        "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAAAAABX3VL4AAAADklEQVR4nGNgYGBgYAAAAAUAAeImBZsAAAAASUVORK5CYII=");

    private static int DarkPixelsIn(string path, int pageIndex, EarlierSignatureBox box)
    {
        using var doc = PdfDocument.Open(path);
        var page = doc.Pages[pageIndex];
        var buf = new PageRasterizer(doc.Objects, new RenderOptions { Dpi = 72, Background = ColorF.White }).Rasterize(page);
        double sx = buf.Width / page.Width, sy = buf.Height / page.Height;
        int dark = 0;
        for (int y = (int)((page.Height - box.Top) * sy) + 2; y < (int)((page.Height - box.Bottom) * sy) - 2; y++)
            for (int x = (int)(box.Left * sx) + 2; x < (int)(box.Right * sx) - 2; x++)
            {
                var p = buf.GetPixelBgra(x, y);
                if (p.R + p.G + p.B < 300) dark++;
            }

        return dark;
    }

    [Fact]
    public void The_box_says_who_signed_and_when_in_local_time_and_never_valid()
    {
        var when = new DateTimeOffset(2026, 11, 30, 19, 50, 0, TimeSpan.Zero);
        Assert.Equal("Digitally signed by A. Shiva\n1 Dec 2026, 01:20 IST",
            SignatureBox.Text("A. Shiva", when, "Approved", "Pune", false, false, Ist));
        var all = SignatureBox.Text("A. Shiva", when, "Approved", "Pune", true, true, Ist);
        Assert.Equal("Digitally signed by A. Shiva\n1 Dec 2026, 01:20 IST\nReason: Approved\nPlace: Pune", all);
        Assert.Equal("Digitally signed by A. Shiva\n1 Dec 2026, 01:20 IST", SignatureBox.Text("A. Shiva", when, " ", null, true, true, Ist)); // ticked but empty: no line
        Assert.Equal("Digitally signed\n1 Dec 2026, 01:20 IST", SignatureBox.Text("", when, null, null, false, false, Ist));
        Assert.DoesNotContain("valid", all, StringComparison.OrdinalIgnoreCase);
        Assert.DoesNotContain("verified", all, StringComparison.OrdinalIgnoreCase);

        var odd = TimeZoneInfo.CreateCustomTimeZone("test-odd", TimeSpan.FromMinutes(345), "+0545", "+0545");
        Assert.EndsWith(" UTC+05:45", SignatureBox.Text("X", when, null, null, false, false, odd));
        Assert.EndsWith(" UTC", SignatureBox.Text("X", when, null, null, false, false, TimeZoneInfo.Utc));
    }

    [Fact]
    public void A_dragged_box_stays_on_the_page_and_readable()
    {
        Assert.Equal(new NormBox(0.88, 0.96, 0.12, 0.04), SignatureBox.Clamp(new NormBox(0.95, 1.2, 0.01, 0.0)));
        Assert.Equal(new NormBox(0, 0, 1, 1), SignatureBox.Clamp(new NormBox(-1, -1, 3, 3)));
        var d = SignatureBox.DefaultSpot;
        Assert.True(d.X + d.W < 1 && d.Y + d.H < 1 && d.X > 0.5 && d.Y > 0.75);   // bottom-right, inside the page
    }

    [Fact]
    public async Task A_visible_signature_puts_its_box_on_the_last_page_bottom_right_and_still_verifies()
    {
        var src = Pdf(pages: 2);
        var outp = TestPdf.TempOutput();
        await new CertificateSignService().SignWithPfxAsync(src, outp, Pfx("A. Shiva"), "pw", new CertificateSignOptions
        {
            Reason = "Approved",
            Location = "Pune",
            Box = new SignatureBox(1, SignatureBox.DefaultSpot, ShowReason: true, ShowPlace: true),
            TimeZone = Ist,
        });

        using (var doc = PdfDocument.Open(outp))
        {
            Assert.Empty(EarlierSignatureBox.On(doc, 0));
            var box = Assert.Single(EarlierSignatureBox.On(doc, 1));
            Assert.Equal("Signature1", box.FieldName);
            Assert.InRange(box.Left, 595 * 0.57, 595 * 0.59);
            Assert.InRange(box.Right, 595 * 0.93, 595 * 0.95);
            Assert.InRange(box.Bottom, 842 * 0.05, 842 * 0.07);   // 0.83 + 0.11 = 0.94 from the top
            Assert.InRange(box.Top, 842 * 0.16, 842 * 0.18);
        }

        Assert.True(DarkPixelsIn(outp, 1, EarlierSignatureBox.On(PdfDocument.Open(outp), 1)[0]) > 40);   // its text is drawn

        var s = Assert.Single((await new SignatureCheckService().CheckAsync(outp)).Signatures);
        Assert.Equal("A. Shiva", s.SignerName);
        Assert.True(s.IntegrityVerified);
    }

    [Fact]
    public async Task A_box_with_letters_the_fonts_cant_hold_is_refused_and_nothing_is_written()   // D-210 in D-228
    {
        var outp = TestPdf.TempOutput();
        var e = await Assert.ThrowsAsync<TextNotHeldException>(() => new CertificateSignService().SignWithPfxAsync(Pdf(1), outp, Pfx("A. Shiva"), "pw",
            new CertificateSignOptions { Reason = "ஒப்புதல்", Box = new SignatureBox(0, SignatureBox.DefaultSpot, ShowReason: true) }));
        Assert.StartsWith("These letters can't be saved into the file yet:", e.Message);
        Assert.False(File.Exists(outp) && new FileInfo(outp).Length > 0);

        // Not shown in the box, it isn't drawn, so it isn't refused (the reason is only stored in the signature).
        await new CertificateSignService().SignWithPfxAsync(Pdf(1), outp, Pfx("A. Shiva"), "pw",
            new CertificateSignOptions { Reason = "ஒப்புதல்", Box = new SignatureBox(0, SignatureBox.DefaultSpot, ShowReason: false) });
        Assert.True(new FileInfo(outp).Length > 0);
    }

    [Fact]
    public async Task Without_a_box_signing_stays_invisible()
    {
        var outp = TestPdf.TempOutput();
        await new CertificateSignService().SignWithPfxAsync(Pdf(1), outp, Pfx("A. Shiva"), "pw");
        using var doc = PdfDocument.Open(outp);
        Assert.Empty(EarlierSignatureBox.On(doc, 0));
        Assert.Single((await new SignatureCheckService().CheckAsync(outp)).Signatures);
    }

    [Fact]
    public async Task A_picture_goes_in_the_box_and_anything_but_JPEG_or_PNG_is_refused()
    {
        var svc = new CertificateSignService();
        var pfx = Pfx("A. Shiva");
        var outp = TestPdf.TempOutput();
        await svc.SignWithPfxAsync(Pdf(1), outp, pfx, "pw", new CertificateSignOptions { Box = new SignatureBox(0, SignatureBox.DefaultSpot, Picture: TinyPng) });
        Assert.Single((await new SignatureCheckService().CheckAsync(outp)).Signatures);

        Assert.True(SignatureBox.IsJpegOrPng(TinyPng));
        Assert.True(SignatureBox.IsJpegOrPng(new byte[] { 0xFF, 0xD8, 0xFF, 0xE0, 0 }));
        Assert.False(SignatureBox.IsJpegOrPng("GIF89a....."u8));
        var e = await Assert.ThrowsAsync<InvalidOperationException>(() => svc.SignWithPfxAsync(Pdf(1), TestPdf.TempOutput(), pfx, "pw",
            new CertificateSignOptions { Box = new SignatureBox(0, SignatureBox.DefaultSpot, Picture: "GIF89a....."u8.ToArray()) }));
        Assert.Contains("JPEG or PNG", e.Message);
    }

    [Fact]
    public async Task A_second_box_on_top_of_the_first_is_named_and_signing_still_works()
    {
        var svc = new CertificateSignService();
        var pfx = Pfx("A. Shiva");
        var once = TestPdf.TempOutput();
        var twice = TestPdf.TempOutput();
        var spot = new SignatureBox(0, SignatureBox.DefaultSpot);
        Assert.Empty(svc.CoveredBy(Pdf(1), spot));                                   // nothing signed yet

        await svc.SignWithPfxAsync(Pdf(1), once, pfx, "pw", new CertificateSignOptions { Box = spot });
        Assert.Equal(["Signature1"], svc.CoveredBy(once, spot));                   // right on top of it
        Assert.Equal(["Signature1"], svc.CoveredBy(once, spot with { Shown = new NormBox(0.5, 0.8, 0.2, 0.08) }));   // partly over it
        Assert.Empty(svc.CoveredBy(once, spot with { Shown = new NormBox(0.05, 0.83, 0.36, 0.11) }));                 // beside it

        // D-228 (5): warned, never blocked. The second signature (appended) gets its own box; both stay intact.
        await svc.SignWithPfxAsync(once, twice, pfx, "pw", new CertificateSignOptions { Box = spot with { Shown = new NormBox(0.05, 0.83, 0.36, 0.11) } });
        using (var doc = PdfDocument.Open(twice))
            Assert.Equal(2, EarlierSignatureBox.On(doc, 0).Count);
        var report = await new SignatureCheckService().CheckAsync(twice);
        Assert.Equal(2, report.Signatures.Count);
        Assert.All(report.Signatures, s => Assert.True(s.IntegrityVerified));
    }

    [Theory]
    [InlineData(90)]
    [InlineData(180)]
    [InlineData(270)]
    public async Task On_a_turned_page_the_box_is_where_it_shows(int rotate)
    {
        // The default spot is the bottom-right of the page AS SHOWN; in the page's own space that corner moves with the turn.
        var outp = TestPdf.TempOutput();
        await new CertificateSignService().SignWithPfxAsync(PageRotateTests.Turned(rotate), outp, Pfx("A. Shiva"), "pw",
            new CertificateSignOptions { Box = new SignatureBox(0, SignatureBox.DefaultSpot) });
        using var doc = PdfDocument.Open(outp);
        var b = Assert.Single(EarlierSignatureBox.On(doc, 0));
        double cx = (b.Left + b.Right) / 2 / 200, cy = (b.Bottom + b.Top) / 2 / 400;   // the 200 × 400 fixture, y up
        var (ex, ey) = rotate switch { 90 => (0.885, 0.76), 180 => (0.24, 0.885), _ => (0.115, 0.24) };
        Assert.InRange(cx, ex - 0.04, ex + 0.04);
        Assert.InRange(cy, ey - 0.04, ey + 0.04);
    }
}
