using ChuvadiReader.Platform;

namespace ChuvadiReader.Web.Platform;

/// <summary>
/// WT-38 (D-249 (a)): the portal's <see cref="IAppLifecycle"/>. The browser's own Back (a phone's back gesture, the
/// Back button) is raised as <see cref="BackRequested"/>, as Android raises its Back, so what's on top (Find, a card,
/// measuring: AT-44, H-36) closes first and the page stays. When nothing takes it, the browser's Back goes ahead as it
/// would anyway; the portal never raises <see cref="HomeRequested"/>, because the browser's own navigation is the
/// "previous screen" there. <see cref="PortalRoot"/> watches for Back and calls <see cref="RaiseBack"/>.
/// Scoped, one per connection.
/// </summary>
public sealed class PortalLifecycle : IAppLifecycle
{
    public event Func<Task>? Suspending;

    public event Action? Resumed;

    public event Func<bool>? BackRequested;

    /// <summary>True when a handler took the Back (the navigation is then held and the address kept).</summary>
    public bool RaiseBack()
    {
        if (BackRequested is not { } handlers)
        {
            return false;
        }

        foreach (var handler in handlers.GetInvocationList().Cast<Func<bool>>())
        {
            if (handler())
            {
                return true;
            }
        }

        return false;
    }

    /// <summary>Not raised on the portal (the page closing is handled by the session); here for the contract.</summary>
    internal bool HasSuspendingHandlers => Suspending is not null || Resumed is not null;
}
