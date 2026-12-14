using System.Diagnostics;
using Chuvadi.Pdf.Authoring;
using Chuvadi.Pdf.Graphics;
using ChuvadiReader.Core.Documents;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>B-45 (D-247 B): the app reads a Word, Excel or text file's bytes itself, with a cancel, and sends them to
/// the engine to parse. A file that never delivers (here a named pipe nobody writes, as Linux Test's /tmp/chvd-stall)
/// holds only its own read: the engine never waits on it, so other files open at once.</summary>
[Collection("Engine")]
public class EngineStuckReadTests
{
    private sealed class Owner : ChuvadiReader.Platform.IPageImageOwner
    {
        public string Current => "test";
    }

    private static ProcessParseEngineHost Host()
    {
        var here = AppContext.BaseDirectory;
        var config = new DirectoryInfo(here).Parent!.Name;
        var root = Path.GetFullPath(Path.Combine(here, "..", "..", "..", "..", ".."));
        return new ProcessParseEngineHost(Path.Combine(root, "src", "ChuvadiReader.Engine", "bin", config, "net10.0"));
    }

    private static string Stall(string extension)
    {
        var path = Path.Combine(Path.GetTempPath(), $"chvd-stall-{Guid.NewGuid():N}{extension}");
        using var p = Process.Start(new ProcessStartInfo("mkfifo", [path]) { UseShellExecute = false })!;
        p.WaitForExit();
        Assert.Equal(0, p.ExitCode);
        return path;
    }

    private static string Pdf()
    {
        var b = PdfDocumentBuilder.Create();
        b.AddPage(new PageSize(300, 300)).DrawText("After 1", 20, 150, "Helvetica-Bold", 24, Color.FromHex("#000000"));
        var path = Path.Combine(Path.GetTempPath(), $"chvd-after-{Guid.NewGuid():N}.pdf");
        File.WriteAllBytes(path, b.ToByteArray());
        return path;
    }

    [Theory]
    [InlineData(".docx")]
    [InlineData(".xlsx")]
    [InlineData(".txt")]
    public async Task A_stuck_file_holds_only_its_own_read_and_a_PDF_opens_beside_it(string extension)
    {
        if (!OperatingSystem.IsLinux()) return;   // a named pipe stands in for the stuck disk
        var stuck = Stall(extension);
        using var reader = new EnginePdfReader(Host(), new PageImages(), new Owner());
        var views = new EngineViews(reader);
        using var stop = new CancellationTokenSource();
        var reading = Task.Run(() => extension switch
        {
            ".docx" => (object?)new DocxViewService(engine: views).Load(stuck, null, stop.Token),
            ".xlsx" => new XlsxViewService(views).Load(stuck, null, stop.Token),
            _ => views.LoadText(stuck, null, TextViewService.DefaultMaxBytes, stop.Token),
        });
        await Task.Delay(500);
        Assert.False(reading.IsCompleted);

        var clock = Stopwatch.StartNew();
        using (var session = await reader.OpenAsync(Pdf(), "after.pdf"))
        {
            Assert.Equal(1, session.Document.PageCount);
        }

        Assert.True(clock.Elapsed < TimeSpan.FromSeconds(10), $"the PDF waited {clock.Elapsed.TotalSeconds:0.0} s");   // 27–28 s before
        Assert.Equal(0, reader.Engine!.Stops);   // nothing was ended to free it

        clock.Restart();
        stop.Cancel();   // closing the stuck tab
        await Assert.ThrowsAnyAsync<OperationCanceledException>(() => reading);
        Assert.True(clock.Elapsed < TimeSpan.FromSeconds(2), $"the close took {clock.Elapsed.TotalSeconds:0.0} s");
    }

    [Fact]
    public void A_read_nobody_stops_gives_up_at_its_limit_with_a_cant_read()
    {
        if (!OperatingSystem.IsLinux()) return;
        var before = ViewerFile.Limit;
        ViewerFile.Limit = TimeSpan.FromSeconds(1);
        try
        {
            var ex = Assert.Throws<IOException>(() => ViewerFile.Read(Stall(".docx"), 1 << 20, n => new InvalidDataException(), CancellationToken.None));
            Assert.Contains("took longer than 1 seconds", ex.Message);
        }
        finally
        {
            ViewerFile.Limit = before;
        }
    }

    [Fact]
    public void A_text_file_past_the_limit_is_refused_before_it_is_read_whole()
    {
        var path = Path.Combine(Path.GetTempPath(), $"chvd-big-{Guid.NewGuid():N}.txt");
        File.WriteAllBytes(path, new byte[2048]);
        var words = new TextViewService(1024);
        var ex = Assert.Throws<DocumentViewException>(() => ViewerFile.Read(path, 1024, words.TooLarge, CancellationToken.None));
        Assert.Contains("too large to view here", ex.Message);
    }
}
