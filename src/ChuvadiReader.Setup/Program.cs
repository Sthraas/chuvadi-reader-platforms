using System.Diagnostics;

namespace ChuvadiReader.Setup;

internal static class Program
{
    public const int Ok = 0, Cancelled = 1602, Failed = 1603, ElevationRefused = 1223;

    [STAThread]
    private static int Main(string[] args)
    {
        var opts = SetupOptions.Parse(args);
        SetupLog.Write($"start {Payload.Version} {string.Join(' ', args)}");
        try
        {
            var payload = Payload.OpenEmbedded();
            // "Uninstall Chuvadi.exe" carries no payload: run on its own it uninstalls.
            if (opts.Uninstall || payload is null)
            {
                payload?.Dispose();
                return Uninstall(opts);
            }
            using (payload) return Install(opts, payload);
        }
        catch (Exception ex)
        {
            SetupLog.Write("failed: " + ex);
            if (!opts.Quiet) SetupUi.ShowError("Chuvadi Reader Setup stopped", ex.Message);
            return Failed;
        }
    }

    private static int Install(SetupOptions opts, Stream payload)
    {
        if (opts.Quiet)
        {
            var scope = opts.AllUsers ? InstallScope.AllUsers : InstallScope.CurrentUser;
            if (scope == InstallScope.AllUsers && !Environment.IsPrivilegedProcess)
            {
                SetupLog.Write("/allusers needs an administrator command prompt");
                return Failed;
            }
            var layout = InstallLayout.For(scope);
            if (SetupJob.AppIsRunning(layout)) { SetupLog.Write("Chuvadi is running; close it first"); return Failed; }
            SetupJob.Install(layout, WindowsRegistryHive.For(scope), payload, opts.OpenWith, new SetupJob.Status());
            return Ok;
        }
        return new SetupUi(opts).RunInstall(payload);
    }

    private static int Uninstall(SetupOptions opts)
    {
        var self = Environment.ProcessPath!;
        var scope = opts.AllUsers || IsUnder(self, Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles))
            ? InstallScope.AllUsers : InstallScope.CurrentUser;
        opts = opts with { Uninstall = true, AllUsers = scope == InstallScope.AllUsers };
        var layout = InstallLayout.For(scope);

        // The copy inside the install folder can't delete itself: a copy in the temp folder does the work.
        if (!opts.TempCopy && IsUnder(self, layout.InstallDir))
        {
            var temp = Path.Combine(Path.GetTempPath(), $"Chuvadi-Uninstall-{Guid.NewGuid():N}.exe");
            File.Copy(self, temp);
            var needsAdmin = scope == InstallScope.AllUsers && !Environment.IsPrivilegedProcess;
            try
            {
                using var child = Process.Start(new ProcessStartInfo(temp, (opts with { TempCopy = true, FromDir = layout.InstallDir }).ToArguments())
                {
                    UseShellExecute = true,
                    Verb = needsAdmin ? "runas" : "",
                });
                // Waits, so a script (and Windows Settings) sees the end; the last step removes this copy after.
                if (child is null) return Failed;
                child.WaitForExit();
                return child.ExitCode;
            }
            catch (System.ComponentModel.Win32Exception ex) when (ex.NativeErrorCode == ElevationRefused)
            {
                FileInstaller.TryDelete(temp);
                return ElevationRefused;
            }
        }

        int code;
        if (opts.Quiet)
        {
            var left = SetupJob.Uninstall(layout, WindowsRegistryHive.For(scope), opts.RemoveSettings, new SetupJob.Status(), opts.TempCopy);
            code = left.Count == 0 ? Ok : Failed;
        }
        else code = new SetupUi(opts).RunUninstall(layout);

        if (opts.TempCopy) FinishLater(self, layout);
        return code;
    }

    internal static bool IsUnder(string path, string dir)
    {
        var d = Path.GetFullPath(dir).TrimEnd('\\', '/') + Path.DirectorySeparatorChar;
        return Path.GetFullPath(path).StartsWith(d, StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>The last step, a moment after this temp copy (and the installed uninstaller that started it)
    /// have closed: removes this copy, the installed uninstaller and the file list, then the install folder only
    /// if it is empty (rmdir without /s never removes anything else).</summary>
    private static void FinishLater(string self, InstallLayout layout)
    {
        var dir = layout.InstallDir.TrimEnd('\\');
        var cmd = $"/d /c ping 127.0.0.1 -n 4 >nul & del /f /q \"{self}\""
            + $" & del /f /q /a \"{layout.Uninstaller}\" & del /f /q /a \"{layout.FileList}\" & rmdir \"{dir}\"";
        try
        {
            Process.Start(new ProcessStartInfo("cmd.exe", cmd)
            {
                UseShellExecute = false,
                CreateNoWindow = true,
                WindowStyle = ProcessWindowStyle.Hidden,
            })?.Dispose();
        }
        catch (System.ComponentModel.Win32Exception) { }
    }
}
