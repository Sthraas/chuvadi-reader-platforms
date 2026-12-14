using ChuvadiReader.Linux.Platform;
using Xunit;

namespace ChuvadiReader.Linux.Tests;

/// <summary>BUG-21 / BUG-25 on Linux: what the recovery panel says and when, as Windows' MainWindow does.</summary>
public class PageRecoveryTests
{
    private DateTime _now = new(2026, 12, 4, 0, 0, 0, DateTimeKind.Utc);

    [Fact]
    public void A_lost_page_shows_the_panel_with_reopen_and_close_only()
    {
        var r = new PageRecovery(() => _now);
        var p = r.OnLost();
        Assert.True(r.Showing);
        Assert.True(r.Lost);
        Assert.Equal("Chuvadi's window stopped working", p.Title);
        Assert.StartsWith("Its display stopped, often because a file needed more memory than it had. ", p.Body);
        Assert.Contains("reopening the window shows them again, starting at Home", p.Body);
        Assert.False(p.CanWait);
        Assert.DoesNotContain("This has happened", p.Body);
        Assert.False(r.OnWait());   // nothing to wait for
        Assert.True(r.Showing);
    }

    [Fact]
    public void A_page_not_answering_offers_to_wait_and_waiting_brings_it_back()
    {
        var r = new PageRecovery(() => _now);
        var p = r.OnUnresponsive()!;
        Assert.Equal("Chuvadi's window isn't responding", p.Title);
        Assert.StartsWith("It may be busy with a very large file.", p.Body);
        Assert.True(p.CanWait);
        Assert.Null(r.OnUnresponsive());   // already showing
        Assert.True(r.OnWait());
        Assert.False(r.Showing);
    }

    [Fact]
    public void A_page_lost_after_not_answering_becomes_lost_and_counts_both()
    {
        var r = new PageRecovery(() => _now);
        r.OnUnresponsive();
        var p = r.OnLost();
        Assert.False(p.CanWait);
        Assert.Equal(2, r.RecentLosses);   // as Windows counts
        Assert.Null(r.OnUnresponsive());   // a lost page isn't "not answering"
    }

    [Fact]
    public void The_same_loss_reported_twice_counts_once()
    {
        var r = new PageRecovery(() => _now);
        r.OnLost();
        r.OnLost();
        Assert.Equal(1, r.RecentLosses);
    }

    [Fact]
    public void Two_losses_within_ten_minutes_add_the_advice_and_older_ones_drop_out()
    {
        var r = new PageRecovery(() => _now);
        r.OnLost();
        r.OnReopened();
        Assert.False(r.Showing);
        Assert.False(r.Lost);
        _now = _now.AddMinutes(4);
        var p = r.OnLost();
        Assert.Contains("This has happened 2 times in the last few minutes.", p.Body);
        Assert.Contains("close that file first", p.Body);

        r.OnReopened();
        _now = _now.AddMinutes(11);   // both earlier ones are now over 10 minutes old
        p = r.OnLost();
        Assert.Equal(1, r.RecentLosses);
        Assert.DoesNotContain("This has happened", p.Body);
    }
}
