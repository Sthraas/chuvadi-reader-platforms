using ChuvadiReader.Ui.Components.Viewers;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>CR21: a very long line is shown as rows of <see cref="SourceLines.RowChars"/>; the text is all there,
/// exactly as stored, and no character is split in two.</summary>
public class LongLineRowsTests
{
    [Fact]
    public void A_long_line_becomes_rows_that_join_back_to_it_exactly()
    {
        var line = string.Concat(Enumerable.Range(0, 3000).Select(i => $"word{i}  \t"));
        var rows = SourceLines.RowsOf(line).ToList();
        Assert.True(rows.Count > 1);
        Assert.All(rows, r => Assert.True(r.Length <= SourceLines.RowChars));
        Assert.Equal(line, string.Concat(rows));
    }

    [Fact]
    public void A_character_made_of_two_halves_is_never_split_between_rows()
    {
        var line = new string('a', SourceLines.RowChars - 1) + "😀" + new string('b', 10);
        var rows = SourceLines.RowsOf(line).ToList();
        Assert.Equal(new string('a', SourceLines.RowChars - 1), rows[0]);
        Assert.StartsWith("😀", rows[1]);
        Assert.Equal(line, string.Concat(rows));
    }
}
