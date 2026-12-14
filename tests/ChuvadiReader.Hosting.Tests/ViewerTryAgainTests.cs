using ChuvadiReader.Core.Engine;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>B-44 (D-247 A): a Word, Excel, text, Markdown or web-page tab whose file stopped Chuvadi's reader gets Try
/// again and Close the file, as a PDF does, and doesn't speak of marks and changes it doesn't have.</summary>
public class ViewerTryAgainTests
{
    private static string Ui(params string[] path) => File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", .. path]));

    [Fact]
    public void A_viewer_says_only_that_the_file_stopped_the_reader()
    {
        var once = EngineStop.From(new EngineStoppedException("stopped", "a.docx"));
        Assert.Equal("This file stopped Chuvadi's reader.", once.ViewerText);
        Assert.DoesNotContain("marks", once.ViewerText, StringComparison.OrdinalIgnoreCase);
        Assert.Equal(EngineStop.EachTimeText, EngineStop.From(new EngineStoppedException("stopped", "a.docx", 2)).ViewerText);
        Assert.Equal(EngineStop.Title, once.Text);   // a PDF's bar keeps its line: its marks and changes are kept

    }

    [Theory]
    [InlineData("DocxView.razor")]
    [InlineData("XlsxView.razor")]
    [InlineData("TextView.razor")]
    [InlineData("MarkdownView.razor")]
    [InlineData("HtmlView.razor")]
    public void Every_viewers_card_offers_Try_again_when_the_file_stopped_the_reader(string viewer)
    {
        var src = Ui("Components", "Viewers", viewer);
        Assert.Contains("OnRetry=\"RetryCallback\"", src);
        Assert.Contains("protected override Task RetryAsync()", src);
    }

    [Fact]
    public void The_card_has_the_PDF_bars_two_choices()
    {
        var card = Ui("Components", "Viewers", "ViewerMessage.razor");
        Assert.Contains(">Try again</button>", card);
        Assert.Contains(">Close the file</button>", card);
        Assert.Contains(">Close this tab</button>", card);   // every other failure keeps its one way out
    }
}
