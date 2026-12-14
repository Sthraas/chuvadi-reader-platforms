using ChuvadiReader.Platform;
using ChuvadiReader.Web.Files;
using Microsoft.AspNetCore.Components.Authorization;
using Microsoft.JSInterop;

namespace ChuvadiReader.Web.Platform;

/// <summary>
/// W-10 (D-247 (b)) on the portal (<see cref="IAppearanceStorage"/>, patch 44): the person's appearance settings
/// (theme, size and the rest of <c>AppearanceSettings.Keys</c>) are kept in their own browser, so they outlast the
/// session, which ends with its files (W-11). Nothing about them is kept on the server.
/// <list type="bullet">
/// <item>Each key is scoped to the signed-in person by a hash of their account (<see cref="UserKey"/>), never their id,
/// so two people who share a browser don't see each other's settings.</item>
/// <item>A browser that can't be reached, or whose storage is blocked or full, gives the defaults and keeps nothing;
/// settings are never worth an error.</item>
/// <item>Values over <see cref="MaxValueLength"/> characters aren't kept: appearance values are short, and the browser's
/// storage is the person's own.</item>
/// </list>
/// Scoped, one per connection.
/// </summary>
public sealed class PortalAppearanceStorage : IAppearanceStorage
{
    /// <summary>The longest value kept, in characters.</summary>
    internal const int MaxValueLength = 1024;

    private const string Prefix = "chvd.appearance.";

    private readonly BrowserBridge _browser;
    private readonly AuthenticationStateProvider _auth;
    private string? _scope;

    public PortalAppearanceStorage(BrowserBridge browser, AuthenticationStateProvider auth)
    {
        _browser = browser;
        _auth = auth;
    }

    public bool KeepsAppearance => true;

    public async Task<string?> GetAsync(string key, CancellationToken ct = default)
    {
        var at = await KeyForAsync(key).ConfigureAwait(false);
        if (at is null)
        {
            return null;
        }

        try
        {
            return await _browser.AppearanceGetAsync(at, ct).ConfigureAwait(false);
        }
        catch (Exception ex) when (IsBrowserGone(ex))
        {
            return null;
        }
    }

    public async Task SetAsync(string key, string value, CancellationToken ct = default)
    {
        if (value is null || value.Length > MaxValueLength)
        {
            return;
        }

        var at = await KeyForAsync(key).ConfigureAwait(false);
        if (at is null)
        {
            return;
        }

        try
        {
            await _browser.AppearanceSetAsync(at, value, ct).ConfigureAwait(false);
        }
        catch (Exception ex) when (IsBrowserGone(ex))
        {
            // Not kept: the setting still applies for this session.
        }
    }

    /// <summary>The browser key for a setting of the signed-in person; null when no one is signed in.</summary>
    internal async Task<string?> KeyForAsync(string key)
    {
        if (string.IsNullOrEmpty(key))
        {
            return null;
        }

        if (_scope is null)
        {
            var state = await _auth.GetAuthenticationStateAsync().ConfigureAwait(false);
            if (state.User.FindFirst("sub")?.Value is not { Length: > 0 } sub)
            {
                return null;
            }

            _scope = Prefix + UserKey.FromSub(sub) + ".";
        }

        return _scope + key;
    }

    private static bool IsBrowserGone(Exception ex)
        => ex is JSDisconnectedException or JSException or TaskCanceledException or OperationCanceledException or InvalidOperationException;
}
