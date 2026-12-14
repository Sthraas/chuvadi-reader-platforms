using Microsoft.JSInterop;

namespace ChuvadiReader.Web.Platform;

/// <summary>Typed calls into <c>wwwroot/js/portal.js</c> (<c>window.chvdPortal</c>). Scoped: one per circuit.</summary>
public sealed class BrowserBridge
{
    private readonly IJSRuntime _js;

    public BrowserBridge(IJSRuntime js) => _js = js;

    public sealed record PickRequest(string Ticket, string Accept, bool Multiple, int ChunkBytes, string Base, string Title);

    /// <summary>Opens the browser's file chooser and uploads the chosen files. Returns the server's
    /// file ids, or null/empty when the person cancelled.</summary>
    public ValueTask<string[]?> PickAndUploadAsync(PickRequest request, TimeSpan timeout, CancellationToken ct)
    {
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ct);
        cts.CancelAfter(timeout);
        return _js.InvokeAsync<string[]?>("chvdPortal.pick", cts.Token, request);
    }

    /// <summary>Hands a file to the browser as a download.</summary>
    public ValueTask DownloadAsync(string url, string fileName, CancellationToken ct)
        => _js.InvokeVoidAsync("chvdPortal.download", ct, url, fileName);

    /// <summary>Hands a PDF to the browser to print: "dialog" when its print dialog opened, "tab" when the
    /// person was offered the PDF in its own tab (Safari, or a browser without a PDF viewer), "failed".</summary>
    public ValueTask<string> PrintAsync(string url, CancellationToken ct)
        => _js.InvokeAsync<string>("chvdPortal.print", ct, url);

    /// <summary>Puts a PNG on the clipboard. Returns false when the browser refused.</summary>
    public ValueTask<bool> CopyImageAsync(byte[] png, CancellationToken ct)
    {
        var stream = new DotNetStreamReference(new MemoryStream(png, writable: false));
        return _js.InvokeAsync<bool>("chvdPortal.copyImage", ct, stream);
    }

    /// <summary>Sends the browser to another address of the portal (sign-out, expiry).</summary>
    /// <summary>D-181: turns the browser's own "Leave site?" question on or off for this tab.</summary>
    /// <summary>WT-38: true when the navigation now under way came from the browser's Back or Forward.</summary>
    public ValueTask<bool> TakeBackAsync(CancellationToken ct)
        => _js.InvokeAsync<bool>("chvdPortal.takeBack", ct);

    /// <summary>W-10: one appearance setting from the person's browser (null when absent or storage is blocked).</summary>
    public ValueTask<string?> AppearanceGetAsync(string key, CancellationToken ct)
        => _js.InvokeAsync<string?>("chvdPortal.appearanceGet", ct, key);

    /// <summary>W-10: keeps one appearance setting in the person's browser; false when storage is blocked or full.</summary>
    public ValueTask<bool> AppearanceSetAsync(string key, string value, CancellationToken ct)
        => _js.InvokeAsync<bool>("chvdPortal.appearanceSet", ct, key, value);

    public ValueTask SetLeaveGuardAsync(bool on)
        => _js.InvokeVoidAsync("chvdPortal.guardLeave", on);

    /// <summary>
    /// WT-31: sends the browser to <paramref name="path"/> once the page has made no move (a history change,
    /// a download link) for <paramref name="quiet"/>, or after <paramref name="atMost"/>; from then on the
    /// page makes no in-page move, so nothing can cancel the load. True when the browser was sent.
    /// </summary>
    public async Task<bool> LeaveWhenSettledAsync(string path, TimeSpan quiet, TimeSpan atMost)
    {
        using var cts = new CancellationTokenSource(atMost + TimeSpan.FromSeconds(5));
        return await _js.InvokeAsync<bool>("chvdPortal.leaveWhenSettled", cts.Token, path, (int)quiet.TotalMilliseconds, (int)atMost.TotalMilliseconds).ConfigureAwait(false);
    }

    public async Task LeaveAsync(string path, TimeSpan timeout)
    {
        using var cts = new CancellationTokenSource(timeout);
        await _js.InvokeVoidAsync("chvdPortal.leave", cts.Token, path).ConfigureAwait(false);
    }

    /// <summary>Starts reporting the person's input in this tab (session expiry, D-30).</summary>
    public ValueTask TrackActivityAsync(TimeSpan every) => _js.InvokeVoidAsync("chvdPortal.trackActivity", (int)every.TotalMilliseconds);

    /// <summary>"I'm still here": reports activity now.</summary>
    public ValueTask StillHereAsync() => _js.InvokeVoidAsync("chvdPortal.stillHere");

    /// <summary>Puts text on the clipboard. Returns false when the browser refused.</summary>
    public ValueTask<bool> CopyTextAsync(string text, CancellationToken ct)
        => _js.InvokeAsync<bool>("chvdPortal.copyText", ct, text);

    /// <summary>Opens a link in a new browser tab, without giving it a handle back to the portal.</summary>
    public ValueTask<bool> OpenLinkAsync(string url) => _js.InvokeAsync<bool>("chvdPortal.openLink", url);
}
