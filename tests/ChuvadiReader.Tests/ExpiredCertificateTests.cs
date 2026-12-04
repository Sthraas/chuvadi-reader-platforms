using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using ChuvadiReader.Core.Documents;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>PR19 (D-236): signing with an expired certificate (or one not valid yet) is said first, and the person may
/// sign anyway; a valid one asks nothing.</summary>
public class ExpiredCertificateTests
{
    private static string Pfx(DateTimeOffset from, DateTimeOffset to)
    {
        using var key = RSA.Create(2048);
        using var cert = new CertificateRequest("CN=Made-up Test Signer, O=Chuvadi Test", key, HashAlgorithmName.SHA256, RSASignaturePadding.Pkcs1)
            .CreateSelfSigned(from, to);
        var path = Path.Combine(Path.GetTempPath(), "chuvadi-test-" + Guid.NewGuid().ToString("N") + ".pfx");
        File.WriteAllBytes(path, cert.Export(X509ContentType.Pfx, "pw"));
        return path;
    }

    [Fact]
    public async Task An_expired_certificate_is_said_first_and_can_still_sign()
    {
        var pfx = Pfx(DateTimeOffset.UtcNow.AddYears(-2), DateTimeOffset.UtcNow.AddDays(-3));
        var who = new CertificateSignService().InspectPfx(pfx, "pw");
        var q = who.ValidityQuestion();
        Assert.NotNull(q);
        Assert.Equal("This certificate has expired", q!.Title);
        Assert.StartsWith("It expired on ", q.Text);
        Assert.Equal(["Sign anyway", "Cancel"], q.Options.Select(o => o.Label));

        var output = TestPdf.TempOutput();
        await TestSigning.SignWithPfxAsync(TestPdf.TextPage("Sign me"), output, pfx, "pw");   // "Sign anyway" signs
        Assert.True(File.Exists(output));
    }

    [Fact]
    public void One_not_valid_yet_is_said_too_and_a_valid_one_asks_nothing()
    {
        var later = new CertificateSignService().InspectPfx(Pfx(DateTimeOffset.UtcNow.AddDays(5), DateTimeOffset.UtcNow.AddYears(1)), "pw");
        Assert.Equal("This certificate isn't valid yet", later.ValidityQuestion()!.Title);
        var now = new CertificateSignService().InspectPfx(Pfx(DateTimeOffset.UtcNow.AddDays(-1), DateTimeOffset.UtcNow.AddYears(1)), "pw");
        Assert.Null(now.ValidityQuestion());
    }
}
