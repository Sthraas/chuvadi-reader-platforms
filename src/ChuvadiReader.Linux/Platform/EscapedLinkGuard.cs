namespace ChuvadiReader.Linux.Platform;

/// <summary>
/// B-43 (Linux Test, 3 Dec): a web or mail link that leaves the page as a navigation (a viewer's own link handler
/// missed it) gets the same question as a viewer's link (BUG-01: nothing opens until the person confirms), instead of
/// going straight to the desktop's browser. Links that aren't allowed out are dropped, as before.
/// </summary>
public sealed class EscapedLinkGuard
{
    private readonly Func<string, bool> _isAllowed;
    private readonly Action<string, bool, string?, Func<Task>?> _notify;
    private readonly Func<string, Task<bool>> _open;

    /// <param name="isAllowed">The shared rule (<c>IExternalLinks.IsAllowed</c>).</param>
    /// <param name="notify">The shared question (<c>ShellService.Notify</c>: text, is error, action label, action),
    /// called on the Ui's dispatcher by the caller.</param>
    /// <param name="open">Opens the link outside Chuvadi; false when it couldn't.</param>
    public EscapedLinkGuard(Func<string, bool> isAllowed, Action<string, bool, string?, Func<Task>?> notify, Func<string, Task<bool>> open)
    {
        _isAllowed = isAllowed;
        _notify = notify;
        _open = open;
    }

    public void OnLinkRequested(string url)
    {
        if (!_isAllowed(url)) return;
        var shown = DisplayUrl(url);
        _notify($"Open {shown} in your browser?", false, "Open", async () =>
        {
            if (!await _open(url).ConfigureAwait(false)) _notify($"Couldn't open {shown}.", true, null, null);
        });
    }

    /// <summary>As the viewers show it (<c>ViewerBase.DisplayUrl</c>): host and path, at most 60 characters; a mail
    /// link as its address.</summary>
    public static string DisplayUrl(string url)
    {
        if (!Uri.TryCreate(url, UriKind.Absolute, out var u)) return url;
        if (u.Scheme == Uri.UriSchemeMailto) return u.UserInfo.Length > 0 ? $"{u.UserInfo}@{u.Host}" : url;
        var s = u.Host + (u.AbsolutePath == "/" ? "" : u.AbsolutePath);
        return s.Length > 60 ? s[..57] + "…" : s;
    }
}
