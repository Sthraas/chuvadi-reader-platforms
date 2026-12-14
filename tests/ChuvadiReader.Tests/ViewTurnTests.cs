using ChuvadiReader.Core.Documents;
using Xunit;

namespace ChuvadiReader.Tests;

/// <summary>WT-37: a Find highlight on a page the view turns is turned with the page.</summary>
public class ViewTurnTests
{
    private static readonly NormBox Line5 = new(0.1, 0.2, 0.3, 0.02);   // "Line 5:" near the top left, a short wide box

    [Fact]
    public void Unturned_is_unchanged() => Assert.Equal(Line5, ViewTurn.Turn(Line5, 0));

    [Fact]
    public void A_quarter_clockwise_puts_a_top_left_line_at_the_right_running_down()
    {
        var t = ViewTurn.Turn(Line5, 90);
        Assert.Equal(1 - 0.22, t.X, 9);   // the fifth column from the right of the turned page, as Web Test expects
        Assert.Equal(0.1, t.Y, 9);
        Assert.Equal((0.02, 0.3), (t.W, t.H));   // narrow and tall: the line now runs down the screen
    }

    [Fact]
    public void Half_and_three_quarters_turn_the_same_way()
    {
        var h = ViewTurn.Turn(Line5, 180);
        Assert.Equal((1 - 0.4, 1 - 0.22), (Math.Round(h.X, 9), Math.Round(h.Y, 9)));
        var q = ViewTurn.Turn(Line5, 270);
        Assert.Equal((0.2, 1 - 0.4, 0.02, 0.3), (q.X, Math.Round(q.Y, 9), q.W, q.H));
        var back = ViewTurn.Turn(ViewTurn.Turn(Line5, 90), 270);   // a quarter each way is no turn
        Assert.Equal((Line5.X, Line5.Y, Line5.W, Line5.H), (Math.Round(back.X, 9), Math.Round(back.Y, 9), back.W, back.H));
        Assert.Equal(ViewTurn.Turn(Line5, 90), ViewTurn.Turn(Line5, -270));
    }
}
