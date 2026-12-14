namespace ChuvadiReader.Linux.Platform;

/// <summary>
/// BUG-21 / BUG-25 on Linux, as on Windows (<c>MainWindow.OnWebViewLost</c>, <c>ShowRecovery</c>): when the page's web
/// process stops, or stops answering, the window shows a native panel instead of a frozen page, and "Reopen the window"
/// starts a new page over the same app (open files and unsaved changes come back, starting at Home).
/// This class decides what the panel says and keeps count; the host shows the panel and starts the new page.
/// </summary>
public sealed class PageRecovery
{
    private readonly Func<DateTime> _now;
    private readonly List<DateTime> _losses = new();

    public PageRecovery(Func<DateTime>? now = null) => _now = now ?? (() => DateTime.UtcNow);

    /// <summary>The panel shows (the page is lost, or not answering and not yet waited on).</summary>
    public bool Showing { get; private set; }

    /// <summary>The page's process is gone: only Reopen or Close are offered.</summary>
    public bool Lost { get; private set; }

    /// <summary>Pages lost or not answering in the last 10 minutes, this one included (as Windows counts).</summary>
    public int RecentLosses => _losses.Count;

    /// <summary>The page's web process stopped. Returns the panel to show.</summary>
    public Panel OnLost()
    {
        if (Lost)
        {
            return Text(unresponsive: false);   // already counted (WebKit can report the same loss twice)
        }

        Lost = true;
        Showing = true;
        Count();
        return Text(unresponsive: false);
    }

    /// <summary>The page stopped answering (its process is still there). Null when nothing changes: the page is already
    /// lost, or the panel already shows.</summary>
    public Panel? OnUnresponsive()
    {
        if (Lost || Showing)
        {
            return null;
        }

        Showing = true;
        Count();
        return Text(unresponsive: true);
    }

    /// <summary>The person chose to wait: the page comes back as it was. False when there's nothing to wait for (the
    /// page is gone).</summary>
    public bool OnWait()
    {
        if (Lost)
        {
            return false;
        }

        Showing = false;
        return true;
    }

    /// <summary>A new page is starting.</summary>
    public void OnReopened()
    {
        Lost = false;
        Showing = false;
    }

    private void Count()   // as Windows counts: a page lost or not answering, in the last 10 minutes
    {
        var now = _now();
        _losses.Add(now);
        _losses.RemoveAll(t => now - t > TimeSpan.FromMinutes(10));
    }

    private Panel Text(bool unresponsive)
    {
        var title = unresponsive ? "Chuvadi's window isn't responding" : "Chuvadi's window stopped working";
        var body = unresponsive
            ? "It may be busy with a very large file. You can keep waiting, or reopen the window now. "
            : "Its display stopped, often because a file needed more memory than it had. ";
        body += "Your open files and unsaved changes are kept: reopening the window shows them again, starting at Home. "
                + "Only something you were typing into a box at that moment may be lost.";
        if (_losses.Count >= 2)
        {
            body += "\n\nThis has happened " + _losses.Count + " times in the last few minutes. If it happens again when you go back "
                    + "to the same file or to Arrange, close that file first.";
        }

        return new Panel(title, body, CanWait: unresponsive);
    }

    public sealed record Panel(string Title, string Body, bool CanWait);
}
