using System;
using System.IO;
using System.Threading;

namespace ChuvadiReader.Windows.Platform;

/// <summary>
/// Resolves the folder WebView2 uses for its user data (which holds its on-disk
/// HTTP cache for the app's CSS/JS).
///
/// The folder is keyed to the app *version*. Within a version it stays the same,
/// so WebView2 reuses one profile and there is no first-run profile setup on each
/// launch (that setup is what caused the brief white flashes). When the app is
/// updated to a new version, the key changes, so the update lands on a fresh,
/// empty folder that physically cannot contain a previous version's assets —
/// guaranteed on any machine, not just in development.
///
/// Nothing important is lost when the folder rotates across versions: theme and
/// preferences are stored on disk via IAppStorage, not in WebView2 storage.
///
/// D-240 (NEW-1, Windows side):
/// - A fallback copy (single instance's Standalone role: a copy was already running but didn't answer) gets
///   its own folder, removed on exit. Sharing the running copy's folder made WebView2 join that copy's browser,
///   and when that copy was busy the fallback hung without ever drawing its window.
/// - The start-up clean-up skips folders still in use by another running copy (another build, or a fallback
///   copy), instead of deleting what it can of them under that copy's feet.
/// </summary>
internal static class WebViewCache
{
    /// <summary>Held open (not shared) for this process's life inside the folder it uses: how another copy's
    /// clean-up knows the folder is in use. Closed by Windows when the process ends, however it ends.</summary>
    private const string InUseMark = ".chuvadi-in-use";

    private static readonly object Gate = new();
    private static string? _folder;
    private static FileStream? _mark;
    private static bool _ownFolder;

    /// <summary>
    /// Returns the user-data folder to hand to WebView2, ensuring it exists, marking it in use and pruning
    /// folders left by other app versions or by fallback copies that have ended. Called again when the page is
    /// rebuilt (BUG-21): it returns the same folder.
    /// </summary>
    /// <param name="fallbackCopy">True in a fallback copy (another copy is running): use a folder of its own.</param>
    public static string ResolveAndPrune(bool fallbackCopy)
    {
        lock (Gate)
        {
            if (_folder is not null)
            {
                return _folder;
            }

            var root = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "Chuvadi", "Reader", "WebView2");
            Directory.CreateDirectory(root);

            var name = fallbackCopy
                ? $"s-{Environment.ProcessId}-{Guid.NewGuid():N}"
                : "v-" + VersionToken();
            var folder = Path.Combine(root, name);
            Directory.CreateDirectory(folder);
            _mark = TryHoldMark(folder);
            _ownFolder = fallbackCopy;
            Prune(root, keep: folder);
            _folder = folder;
            return folder;
        }
    }

    /// <summary>On exit: a fallback copy removes its own folder. WebView2's browser can take a moment to let go
    /// of its files after the window closes, so this tries for up to about 2 seconds; anything left is removed
    /// by the next start's clean-up, once nothing holds it.</summary>
    public static void ReleaseOnExit()
    {
        string? folder;
        bool own;
        lock (Gate)
        {
            folder = _folder;
            own = _ownFolder;
            _mark?.Dispose();
            _mark = null;
        }

        if (!own || folder is null)
        {
            return;
        }

        for (var i = 0; i < 8; i++)
        {
            if (TryDelete(folder))
            {
                return;
            }

            Thread.Sleep(250);
        }
    }

    /// <summary>The app version plus the UI build's module id, sanitised for a folder
    /// name. The module id changes on every rebuild, so edited CSS/JS always lands on a
    /// fresh cache folder even though the assembly version is fixed.</summary>
    private static string VersionToken()
    {
        var v = typeof(App).Assembly.GetName().Version;
        var ver = v is null ? "1-0-0-0" : $"{v.Major}-{v.Minor}-{v.Build}-{v.Revision}";
        var mvid = typeof(ChuvadiReader.Ui.App).Assembly.ManifestModule.ModuleVersionId.ToString("N");
        return ver + "-" + mvid.Substring(0, 12);
    }

    private static FileStream? TryHoldMark(string folder)
    {
        try
        {
            return new FileStream(Path.Combine(folder, InUseMark), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
        }
        catch
        {
            return null; // the clean-up's other check (WebView2's own lock) still protects the folder
        }
    }

    private static void Prune(string root, string keep)
    {
        try
        {
            foreach (var pattern in new[] { "v-*", "s-*", "cache-*" })
            {
                foreach (var dir in Directory.GetDirectories(root, pattern))
                {
                    if (!string.Equals(dir, keep, StringComparison.OrdinalIgnoreCase) && !InUse(dir))
                    {
                        TryDelete(dir);
                    }
                }
            }
        }
        catch
        {
            // Best-effort cleanup; never fatal.
        }
    }

    /// <summary>True when another running copy uses <paramref name="dir"/>: it holds our in-use mark (copies
    /// from D-240 on), or WebView2's browser holds its own lock file there (any copy, older builds included).</summary>
    internal static bool InUse(string dir) =>
        IsHeld(Path.Combine(dir, InUseMark)) || IsHeld(Path.Combine(dir, "EBWebView", "lockfile"));

    private static bool IsHeld(string file)
    {
        if (!File.Exists(file))
        {
            return false;
        }

        try
        {
            using var probe = new FileStream(file, FileMode.Open, FileAccess.ReadWrite, FileShare.None);
            return false;
        }
        catch (IOException)
        {
            return true; // open elsewhere
        }
        catch (UnauthorizedAccessException)
        {
            return true; // can't tell: leave the folder alone
        }
    }

    private static bool TryDelete(string dir)
    {
        try
        {
            if (Directory.Exists(dir))
            {
                Directory.Delete(dir, recursive: true);
            }

            return true;
        }
        catch
        {
            return false;
        }
    }
}
