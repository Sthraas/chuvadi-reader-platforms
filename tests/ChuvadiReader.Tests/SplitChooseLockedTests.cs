using ChuvadiReader.Core.Reader;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Tests;

/// <summary>AT-43 (WT-32): Split's own "Choose file…" with a file locked by an open password nobody gave says so at
/// once, as the other page operations do. The page count is read with the file's open password, so the lock shows as
/// the library's password question, which Split turns into the WT-32 sentence.</summary>
public class SplitChooseLockedTests
{
    [Fact]
    public async Task A_locked_file_stops_at_its_page_count_with_the_password_question()
    {
        var path = Path.Combine(Path.GetTempPath(), $"sv-locked-{Guid.NewGuid():N}.pdf");
        using (var d = Chuvadi.Pdf.Documents.PdfDocument.Open(TestPdf.TextPage("L")))
        using (var f = File.Create(path))
            d.Save(f, Chuvadi.Pdf.IO.EncryptionOptions.Aes256("pw", "own"));

        await Assert.ThrowsAsync<Chuvadi.Pdf.Primitives.PdfPasswordRequiredException>(() => new PdfToolsService().GetPageCountAsync(path));
        Assert.Equal("sv-locked2.pdf is locked with a password. Open and unlock it first, then try again.",
            ShellService.LockedFirstText("sv-locked2.pdf"));   // the words Android Test expects
    }
}
