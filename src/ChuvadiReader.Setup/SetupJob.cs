using System.Diagnostics;
using ChuvadiReader.Setup.Native;

namespace ChuvadiReader.Setup;

/// <summary>The work itself, with no window: the dialog and /quiet both call these.</summary>
internal static class SetupJob
{
    public sealed class Status
    {
        public volatile int Percent;
        public volatile string Step = "";
    }

    public static void Install(InstallLayout layout, IRegistryHive hive, Stream payload, bool openWith, Status status, CancellationToken ct = default)
    {
        SetupLog.Write($"install {Payload.Version} to {layout.InstallDir} ({layout.Scope}), open with: {openWith}");
        status.Step = "Copying files…";
        var files = new FileInstaller(layout.InstallDir, layout.FileList);
        var result = files.Install(payload, (done, total) => status.Percent = total == 0 ? 90 : (int)(done * 90 / total), ct);

        status.Step = "Adding Chuvadi to the Start menu…";
        Shell.CreateShortcut(layout.StartMenuShortcut, layout.AppExe, "Read and work on PDF, Word, Excel, text, Markdown and web files.");
        status.Percent = 94;

        status.Step = openWith ? "Offering Chuvadi in “Open with”…" : "Registering Chuvadi…";
        Registration.RemoveAll(hive);   // an update starts from a clean set (e.g. "Open with" now turned off)
        if (openWith) Registration.WriteOpenWith(hive, layout);
        Registration.WriteUninstallEntry(hive, layout, Payload.Version, result.Bytes, DateTime.Today);
        Shell.AssociationsChanged();
        status.Percent = 100;
        status.Step = "Done.";
        SetupLog.Write($"installed {result.Files.Count} files, {result.Bytes / 1048576} MB");
    }

    /// <summary>Removes Chuvadi. The person's documents are never touched; settings only when asked.</summary>
    public static IReadOnlyList<string> Uninstall(InstallLayout layout, IRegistryHive hive, bool removeSettings, Status status, bool finishLater = false)
    {
        SetupLog.Write($"uninstall from {layout.InstallDir} ({layout.Scope}), remove settings: {removeSettings}");
        status.Step = "Removing Chuvadi's files…";
        var files = new FileInstaller(layout.InstallDir, layout.FileList);
        var left = files.Uninstall(finishLater ? [layout.Uninstaller, layout.FileList] : null);
        status.Percent = 70;

        status.Step = "Removing the Start menu entry and “Open with”…";
        FileInstaller.TryDelete(layout.StartMenuShortcut);
        Registration.RemoveAll(hive);
        Shell.AssociationsChanged();
        status.Percent = 85;

        status.Step = removeSettings ? "Removing your settings…" : "Clearing the page cache…";
        DeleteDir(layout.WebViewCacheDir);
        foreach (var parent in layout.CacheParents) FileInstaller.RemoveEmptyDirs(parent, removeRoot: true);
        if (removeSettings)
            foreach (var dir in layout.SettingsDirs) DeleteDir(dir);
        status.Percent = 100;
        status.Step = "Done.";
        SetupLog.Write(left.Count == 0 ? "uninstalled" : $"uninstalled; {left.Count} files could not be removed: {string.Join(", ", left.Take(5))}");
        return left;
    }

    private static void DeleteDir(string dir)
    {
        try { if (Directory.Exists(dir)) Directory.Delete(dir, recursive: true); }
        catch (IOException ex) { SetupLog.Write($"could not remove {dir}: {ex.Message}"); }
        catch (UnauthorizedAccessException ex) { SetupLog.Write($"could not remove {dir}: {ex.Message}"); }
    }

    /// <summary>Chuvadi running from this folder (it must be closed by the person: it may hold unsaved work, so
    /// setup never ends it).</summary>
    public static bool AppIsRunning(InstallLayout layout)
    {
        foreach (var p in Process.GetProcessesByName(Path.GetFileNameWithoutExtension(InstallLayout.AppExeName)))
        {
            using (p)
            {
                try
                {
                    var path = p.MainModule?.FileName;
                    if (path is null || string.Equals(Path.GetFullPath(path), Path.GetFullPath(layout.AppExe), StringComparison.OrdinalIgnoreCase))
                        return true;
                }
                catch (System.ComponentModel.Win32Exception) { return true; }   // another person's copy we can't read: assume it's ours
                catch (InvalidOperationException) { }                            // it has just closed
            }
        }
        return false;
    }

    /// <summary>The WebView2 Runtime Chuvadi's window needs (part of Windows 11; most Windows 10 PCs have it too).</summary>
    public static bool WebView2Present()
    {
        const string client = @"Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}";
        static bool Has(string? v) => !string.IsNullOrEmpty(v) && v != "0.0.0.0";
        var lm = new WindowsRegistryHive(Microsoft.Win32.RegistryHive.LocalMachine);
        var cu = new WindowsRegistryHive(Microsoft.Win32.RegistryHive.CurrentUser);
        return Has(lm.GetString(@"SOFTWARE\WOW6432Node\" + client, "pv"))
            || Has(lm.GetString(@"SOFTWARE\" + client, "pv"))
            || Has(cu.GetString(@"Software\" + client, "pv"));
    }
}
