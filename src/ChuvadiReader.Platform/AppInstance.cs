namespace ChuvadiReader.Platform;

/// <summary>
/// Single instance, tabbed (approved programme-wide, 7 Nov 2026): one running copy per person on a
/// desktop. Opening a file while Chuvadi runs hands it to the running copy, which opens it as a new
/// tab. Windows and Linux use the kit's <c>DesktopSingleInstance</c>; macOS (LaunchServices) and
/// Android (<c>singleTask</c>) are single-instance natively and raise this from their own callbacks.
/// </summary>
public interface IAppInstance
{
    /// <summary>
    /// Files another launch (or the operating system) handed to this running copy, in order. Raised on
    /// the UI thread. The kit's <c>IncomingFiles</c> router subscribes and opens them as documents
    /// (<see cref="IncomingWay.Opened"/>: the person asked for them to be opened).
    /// An empty list means "come to the front" (a launch with no file).
    /// </summary>
    event Action<IReadOnlyList<string>>? FilesReceived;
}

/// <summary>
/// AT-46 (D-240 4): how files reach the app, which decides where they go. The host says which when it passes them to
/// the kit's <c>IncomingFiles.Receive</c>.
/// </summary>
public enum IncomingWay
{
    /// <summary>Dropped on the window (or anything a host can't tell apart): onto Arrange's shelf while Arrange is
    /// showing, otherwise opened. The default, so a host that doesn't say behaves as before.</summary>
    Dropped,

    /// <summary>The person asked the system to open the file with Chuvadi: Open with, Share, a file opened from Finder or
    /// the file manager, a launch with files (and a second launch's hand-over). Always opened as a document, a tab in the
    /// Reader, whatever screen is showing.</summary>
    Opened,
}

/// <summary>Default where nothing hands files over (Web, tests).</summary>
public sealed class NoAppInstance : IAppInstance
{
    public event Action<IReadOnlyList<string>>? FilesReceived { add { } remove { } }
}
