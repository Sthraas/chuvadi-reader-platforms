using System.IO.Compression;
using System.Reflection;

namespace ChuvadiReader.Setup;

/// <summary>The app's files, carried inside setup as one zip resource (none in the uninstaller).</summary>
internal static class Payload
{
    public static Stream? OpenEmbedded() => Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip");

    public static string Version =>
        Assembly.GetExecutingAssembly().GetCustomAttribute<AssemblyInformationalVersionAttribute>()?.InformationalVersion
        ?? Assembly.GetExecutingAssembly().GetName().Version?.ToString(3) ?? "1.0.0";
}

/// <summary>Puts the zip's files into the install folder and keeps a list of them, so an update removes files the
/// new version no longer has and uninstall removes only Chuvadi's own files (never anything else in the folder).</summary>
internal sealed class FileInstaller(string installDir, string fileListPath)
{
    public sealed record Result(IReadOnlyList<string> Files, long Bytes);

    public IReadOnlyList<string> ReadList() =>
        File.Exists(fileListPath)
            ? File.ReadAllLines(fileListPath).Where(l => l.Length > 0).ToList()
            : [];

    /// <summary>Extracts every file. <paramref name="progress"/> gets (bytes done, bytes in all).</summary>
    public Result Install(Stream zip, Action<long, long>? progress = null, CancellationToken ct = default)
    {
        var root = Path.GetFullPath(installDir);
        var rootWithSep = root.EndsWith(Path.DirectorySeparatorChar) ? root : root + Path.DirectorySeparatorChar;
        Directory.CreateDirectory(root);
        var before = ReadList();
        var written = new List<string>();
        var fresh = before.Count == 0;
        long done = 0;
        try
        {
            using var archive = new ZipArchive(zip, ZipArchiveMode.Read);
            var entries = archive.Entries.Where(e => !string.IsNullOrEmpty(e.Name)).ToList();
            long total = entries.Sum(e => e.Length);
            foreach (var entry in entries)
            {
                ct.ThrowIfCancellationRequested();
                var rel = entry.FullName.Replace('/', Path.DirectorySeparatorChar);
                var target = Path.GetFullPath(Path.Combine(root, rel));
                if (!target.StartsWith(rootWithSep, StringComparison.OrdinalIgnoreCase))
                    throw new InvalidDataException("A file in setup points outside the install folder: " + entry.FullName);
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                using (var src = entry.Open())
                using (var dst = new FileStream(target, FileMode.Create, FileAccess.Write, FileShare.None))
                    src.CopyTo(dst);
                File.SetLastWriteTimeUtc(target, entry.LastWriteTime.UtcDateTime);
                written.Add(Path.GetRelativePath(root, target));
                done += entry.Length;
                progress?.Invoke(done, total);
            }
        }
        catch when (fresh)
        {
            // A first install that stops half way leaves nothing behind.
            foreach (var f in written) TryDelete(Path.Combine(root, f));
            RemoveEmptyDirs(root, removeRoot: true);
            throw;
        }

        // An update: files the old version had and this one hasn't.
        var now = new HashSet<string>(written, StringComparer.OrdinalIgnoreCase);
        foreach (var old in before.Where(f => !now.Contains(f))) TryDelete(Path.Combine(root, old));
        RemoveEmptyDirs(root, removeRoot: false);

        var list = written.Append(InstallLayout.FileListName).ToList();
        File.WriteAllLines(fileListPath, list);
        File.SetAttributes(fileListPath, File.GetAttributes(fileListPath) | FileAttributes.Hidden);
        return new Result(written, done);
    }

    /// <summary>Removes the listed files (only those) and then any folder left empty, the install folder too.
    /// <paramref name="later"/> are left for the uninstaller's last step (the installed uninstaller, still open while
    /// it waits for its temp copy; and this list). Returns the files that could not be removed.</summary>
    public IReadOnlyList<string> Uninstall(IReadOnlyCollection<string>? later = null)
    {
        var root = Path.GetFullPath(installDir);
        var rootWithSep = root.EndsWith(Path.DirectorySeparatorChar) ? root : root + Path.DirectorySeparatorChar;
        var keep = new HashSet<string>((later ?? []).Select(Path.GetFullPath), StringComparer.OrdinalIgnoreCase);
        var failed = new List<string>();
        foreach (var f in ReadList())
        {
            var path = Path.GetFullPath(Path.Combine(root, f));
            if (!path.StartsWith(rootWithSep, StringComparison.OrdinalIgnoreCase)) continue;
            if (keep.Contains(path) || string.Equals(path, Path.GetFullPath(fileListPath), StringComparison.OrdinalIgnoreCase)) continue;
            if (!TryDelete(path)) failed.Add(f);
        }
        if (failed.Count == 0 && !keep.Contains(Path.GetFullPath(fileListPath))) TryDelete(fileListPath);
        RemoveEmptyDirs(root, removeRoot: true);
        return failed;
    }

    internal static bool TryDelete(string path)
    {
        try
        {
            if (!File.Exists(path)) return true;
            File.SetAttributes(path, FileAttributes.Normal);
            File.Delete(path);
            return true;
        }
        catch (IOException) { return false; }
        catch (UnauthorizedAccessException) { return false; }
    }

    internal static void RemoveEmptyDirs(string dir, bool removeRoot)
    {
        if (!Directory.Exists(dir)) return;
        foreach (var sub in Directory.GetDirectories(dir)) RemoveEmptyDirs(sub, removeRoot: true);
        if (removeRoot && !Directory.EnumerateFileSystemEntries(dir).Any())
        {
            try { Directory.Delete(dir); } catch (IOException) { } catch (UnauthorizedAccessException) { }
        }
    }
}
