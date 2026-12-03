using ChuvadiReader.Platform;

namespace ChuvadiReader.Android.Platform;

/// <summary>
/// D-240 (Arun, 3 Dec): at start-up, delete the host's working copies that nothing points at, so the app's cache
/// doesn't grow with every document opened and every file saved through Android's picker.
/// <list type="bullet">
/// <item>Only the host's own kinds under <see cref="IAppPaths.WorkingFolder"/>: <c>open/</c> (documents opened),
/// <c>save/</c> (Save as staging) and <c>folder/</c> (picked folders). Everything else there is Foundation's.</item>
/// <item>A copy is kept when its folder's id (32 hex characters) appears anywhere in the app's saved state: every
/// file in <see cref="IAppPaths.AppDataFolder"/> (settings.json holds open tabs, the tab being opened, Recent,
/// pinned files, tags and the watched folder; templates too), except the host's own <c>document-links.json</c>, which
/// lists every copy. So whatever an open tab or Recent points at stays, and so does anything Foundation adds later
/// that saves a path, without this list knowing its key.</item>
/// <item>A copy changed within the last hour is kept anyway: at a cold start an Open with can be importing a file while
/// this runs, before anything has saved its path.</item>
/// </list>
/// The links of deleted copies are dropped as well.
/// </summary>
public static class WorkingCopyTidy
{
    public static readonly string[] Kinds = ["open", "save", "folder"];

    public static readonly TimeSpan Grace = TimeSpan.FromHours(1);

    private const string LinksFile = "document-links.json";

    private static int _started;

    /// <summary>Starts the tidy once per process, in the background; it never holds up the app.</summary>
    public static void RunOnce(IServiceProvider services)
    {
        if (Interlocked.Exchange(ref _started, 1) == 1
            || services.GetService(typeof(IAppPaths)) is not IAppPaths paths
            || services.GetService(typeof(DocumentLinks)) is not DocumentLinks links)
        {
            return;
        }

        _ = Task.Run(() =>
        {
            try
            {
                var result = Run(paths.WorkingFolder, paths.AppDataFolder, links, DateTime.UtcNow);
                global::Android.Util.Log.Info("Chuvadi",
                    $"Working copies: removed {result.Removed} ({result.RemovedBytes / 1024} kB), kept {result.Kept}");
            }
            catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
            {
                global::Android.Util.Log.Warn("Chuvadi", "Working copies: tidy skipped: " + ex.Message);
            }
        });
    }

    public static TidyResult Run(string workingRoot, string appDataFolder, DocumentLinks links, DateTime nowUtc)
    {
        var state = SavedState(appDataFolder);
        var removed = new List<string>();
        long removedBytes = 0;
        var kept = 0;
        foreach (var kind in Kinds)
        {
            var kindFolder = Path.Combine(workingRoot, kind);
            if (!Directory.Exists(kindFolder))
            {
                continue;
            }

            foreach (var folder in Directory.EnumerateDirectories(kindFolder))
            {
                var id = Path.GetFileName(folder);
                if (!IsId(id) || state.Contains(id, StringComparison.OrdinalIgnoreCase) || LastChange(folder) > nowUtc - Grace)
                {
                    kept++;
                    continue;
                }

                var bytes = Size(folder);
                try
                {
                    Directory.Delete(folder, recursive: true);
                    removed.Add(folder);
                    removedBytes += bytes;
                }
                catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
                {
                    kept++;   // in use or not ours to delete: try again next start
                }
            }
        }

        if (removed.Count > 0)
        {
            links.ForgetUnder(removed);
        }

        return new TidyResult(removed.Count, removedBytes, kept);
    }

    /// <summary>The text of everything the app has saved, but the links file (it names every copy).</summary>
    private static string SavedState(string appDataFolder)
    {
        var text = new System.Text.StringBuilder();
        if (Directory.Exists(appDataFolder))
        {
            foreach (var file in Directory.EnumerateFiles(appDataFolder, "*", SearchOption.AllDirectories))
            {
                var name = Path.GetFileName(file);
                if (name.StartsWith(LinksFile, StringComparison.Ordinal))
                {
                    continue;   // document-links.json and its .tmp
                }

                // A state file that can't be read (being written right now) throws, and the whole tidy is skipped:
                // an unread file must never cost a copy it points at.
                text.Append(File.ReadAllText(file)).Append('\n');
            }
        }

        return text.ToString();
    }

    private static bool IsId(string name) => name.Length == 32 && name.All(Uri.IsHexDigit);

    private static DateTime LastChange(string folder)
    {
        var last = Directory.GetLastWriteTimeUtc(folder);
        foreach (var entry in Directory.EnumerateFileSystemEntries(folder, "*", SearchOption.AllDirectories))
        {
            var t = File.GetLastWriteTimeUtc(entry);
            if (t > last)
            {
                last = t;
            }
        }

        return last;
    }

    private static long Size(string folder) =>
        Directory.EnumerateFiles(folder, "*", SearchOption.AllDirectories).Sum(f => new FileInfo(f).Length);
}

public sealed record TidyResult(int Removed, long RemovedBytes, int Kept);
