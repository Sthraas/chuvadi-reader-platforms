using System.Text.RegularExpressions;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>AT-49 (Mobile UI's H-37): a phone or tablet keyboard leaves a search word as it was typed. Every Find box
/// asks for no capitals, no corrections and no spell-check.</summary>
public class FindBoxTypingTests
{
    private static string Ui(params string[] path) => File.ReadAllText(Path.Combine([AppContext.BaseDirectory, "UiSources", .. path]));

    [Theory]
    [InlineData("Reader.razor", "rfind-box", 2)]
    [InlineData("Bench.razor", "sf-input", 1)]
    public void Every_find_box_takes_the_word_as_typed(string page, string box, int count)
    {
        var inputs = Regex.Matches(Ui("Pages", page), $@"<input class=""{box}""[^>]*").Select(m => m.Value).ToList();
        Assert.Equal(count, inputs.Count);
        Assert.All(inputs, i =>
        {
            Assert.Contains(@"autocapitalize=""off""", i);
            Assert.Contains(@"autocorrect=""off""", i);
            Assert.Contains(@"spellcheck=""false""", i);
        });
    }
}
