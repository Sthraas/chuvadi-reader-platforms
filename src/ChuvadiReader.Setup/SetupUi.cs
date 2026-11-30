using System.Diagnostics;
using ChuvadiReader.Setup.Native;

namespace ChuvadiReader.Setup;

/// <summary>Setup's window: Windows' task dialog, page by page. Wording is plain and says what happens to the
/// person's things (documents never touched; settings kept unless they choose).</summary>
internal sealed class SetupUi(SetupOptions opts)
{
    private const int RadioMe = 100, RadioEveryone = 101;
    private const int BtnInstall = 1000, BtnRemove = 1001;

    private readonly string _version = Payload.Version;
    private int _result = Program.Cancelled;
    private Process? _elevated;

    // ── install ──────────────────────────────────────────────────────────────────────────────────

    public int RunInstall(Stream payload)
    {
        var userHive = WindowsRegistryHive.For(InstallScope.CurrentUser);
        var machineHive = WindowsRegistryHive.For(InstallScope.AllUsers);
        var userVer = Registration.InstalledVersion(userHive);
        var machineVer = Registration.InstalledVersion(machineHive);

        using var dialog = new TaskDialog();
        if (opts.Continue)
        {
            // The administrator copy: the choices were made in the first window.
            var layout = InstallLayout.For(InstallScope.AllUsers);
            dialog.Show(BusyGate(layout, () => Progress(layout, machineHive, payload, machineVer is not null)));
            return _result;
        }

        InstallScope? fixedScope = userVer is not null ? InstallScope.CurrentUser : machineVer is not null ? InstallScope.AllUsers : null;
        var oldVersion = fixedScope == InstallScope.CurrentUser ? userVer : machineVer;
        bool update = fixedScope is not null;
        var openWithNow = !update || (fixedScope == InstallScope.AllUsers ? machineHive : userHive).GetString(Registration.CapabilitiesKey, "ApplicationName") is not null;

        string Where(InstallScope s) => s == InstallScope.AllUsers ? "for everyone on this computer" : "just for you";
        string FolderLine(InstallScope s) => "Installs to: " + InstallLayout.For(s).InstallDir;
        var intro = "Chuvadi reads and works on PDF, Word, Excel, text, Markdown and web files.";

        var welcome = new TaskPage
        {
            Instruction = update ? $"Update Chuvadi Reader to {_version}" : $"Install Chuvadi Reader {_version}",
            Content = update
                ? $"Chuvadi Reader {oldVersion} is installed {Where(fixedScope!.Value)}. This updates it; your settings and documents stay as they are.\n\n{FolderLine(fixedScope.Value)}"
                : $"{intro}\n\nBy installing, you agree to the <a href=\"eula\">licence terms</a>.\n\n{FolderLine(InstallScope.CurrentUser)}",
            Radios = update ? [] : [(RadioMe, "Just for me (no administrator needed)"), (RadioEveryone, "For everyone on this computer (needs administrator)")],
            DefaultRadio = RadioMe,
            Verification = "Offer Chuvadi in “Open with” for PDF, Word, Excel, text, Markdown and web files",
            VerificationChecked = openWithNow,
            Buttons = [(BtnInstall, update ? "&Update" : "&Install")],
            CommonButtons = TaskDialog.BtnCancel,
            DefaultButton = BtnInstall,
            Footer = SetupJob.WebView2Present() ? null
                : "This PC doesn't have Microsoft's WebView2 Runtime, which Chuvadi's window needs. <a href=\"webview2\">Get it from Microsoft</a> (free), before or after installing.",
            FooterIcon = SetupJob.WebView2Present() ? PageIcon.None : PageIcon.Warning,
            OnShown = d => d.SetShield(BtnInstall, fixedScope == InstallScope.AllUsers && !Environment.IsPrivilegedProcess),
            OnRadio = (d, id) =>
            {
                var s = id == RadioEveryone ? InstallScope.AllUsers : InstallScope.CurrentUser;
                d.SetContent($"{intro}\n\nBy installing, you agree to the <a href=\"eula\">licence terms</a>.\n\n{FolderLine(s)}");
                d.SetShield(BtnInstall, s == InstallScope.AllUsers && !Environment.IsPrivilegedProcess);
            },
            OnLink = (_, href) => OpenLink(href, payload),
            OnButton = (d, id) =>
            {
                if (id != BtnInstall) return false;
                var scope = fixedScope ?? (d.Radio == RadioEveryone ? InstallScope.AllUsers : InstallScope.CurrentUser);
                var openWith = d.Verified;
                if (scope == InstallScope.AllUsers && !Environment.IsPrivilegedProcess)
                {
                    try
                    {
                        _elevated = Process.Start(new ProcessStartInfo(Environment.ProcessPath!,
                            (opts with { AllUsers = true, Continue = true, OpenWith = openWith }).ToArguments()) { UseShellExecute = true, Verb = "runas" });
                        return false;   // this window closes; the administrator copy carries on
                    }
                    catch (System.ComponentModel.Win32Exception ex) when (ex.NativeErrorCode == Program.ElevationRefused)
                    {
                        d.SetContent("Administrator permission wasn't given, so nothing was installed.\n\nChoose “Just for me”, or press Install again.\n\n" + FolderLine(scope));
                        return true;
                    }
                }
                var layout = InstallLayout.For(scope);
                var hive = WindowsRegistryHive.For(scope);
                d.Navigate(BusyGate(layout, () => Progress(layout, hive, payload, update, openWith)));
                return true;
            },
        };

        dialog.Show(welcome);
        if (_elevated is not null)
        {
            _elevated.WaitForExit();
            var code = _elevated.ExitCode;
            _elevated.Dispose();
            return code;
        }
        return _result;
    }

    private TaskPage Progress(InstallLayout layout, IRegistryHive hive, Stream payload, bool update, bool? openWith = null)
    {
        var status = new SetupJob.Status();
        Task? job = null;
        string shown = "";
        var withOpenWith = openWith ?? opts.OpenWith;
        return new TaskPage
        {
            Instruction = (update ? "Updating" : "Installing") + $" Chuvadi Reader {_version}…",
            Content = "Getting ready…",
            Progress = true,
            CommonButtons = TaskDialog.BtnCancel,
            AllowCancel = false,
            OnShown = d =>
            {
                d.EnableButton(TaskDialog.IdCancel, false);
                job = Task.Run(() => SetupJob.Install(layout, hive, payload, withOpenWith, status));
            },
            OnButton = (_, _) => job is { IsCompleted: false },   // no stopping half way
            OnTick = d =>
            {
                d.SetProgress(status.Percent);
                if (status.Step != shown) { shown = status.Step; d.SetContent(shown); }
                if (job is not { IsCompleted: true }) return;
                if (job.IsFaulted)
                {
                    SetupLog.Write("install failed: " + job.Exception);
                    _result = Program.Failed;
                    d.Navigate(ErrorPage("Chuvadi Reader could not be installed", job.Exception!.GetBaseException().Message));
                }
                else
                {
                    _result = Program.Ok;
                    d.Navigate(Done(layout, update));
                }
                job = null;
            },
        };
    }

    private TaskPage Done(InstallLayout layout, bool update) => new()
    {
        Instruction = update ? "Chuvadi Reader is updated" : "Chuvadi Reader is installed",
        Content = "Find it in the Start menu, or right-click a file and choose Open with.",
        Verification = "Open Chuvadi now",
        VerificationChecked = true,
        CommonButtons = TaskDialog.BtnClose,
        OnButton = (d, _) =>
        {
            if (d.Verified) StartApp(layout.AppExe);
            return false;
        },
    };

    // ── uninstall ────────────────────────────────────────────────────────────────────────────────

    public int RunUninstall(InstallLayout layout)
    {
        var hive = WindowsRegistryHive.For(layout.Scope);
        using var dialog = new TaskDialog();
        var ask = new TaskPage
        {
            Title = "Uninstall Chuvadi Reader",
            Instruction = "Remove Chuvadi Reader?",
            Content = "This removes the app, its Start menu entry and “Open with”.\n\nYour documents are not touched, wherever they are (Chuvadi Documents included).",
            Verification = "Also remove my Chuvadi settings (they're kept unless you tick this)",
            VerificationChecked = opts.RemoveSettings,
            Buttons = [(BtnRemove, "&Remove")],
            CommonButtons = TaskDialog.BtnCancel,
            DefaultButton = TaskDialog.IdCancel,
            OnButton = (d, id) =>
            {
                if (id != BtnRemove) return false;
                var removeSettings = d.Verified;
                d.Navigate(BusyGate(layout, () => Removing(layout, hive, removeSettings)));
                return true;
            },
        };
        dialog.Show(ask);
        return _result;
    }

    private TaskPage Removing(InstallLayout layout, IRegistryHive hive, bool removeSettings)
    {
        var status = new SetupJob.Status();
        Task<IReadOnlyList<string>>? job = null;
        return new TaskPage
        {
            Title = "Uninstall Chuvadi Reader",
            Instruction = "Removing Chuvadi Reader…",
            Content = "Getting ready…",
            Progress = true,
            CommonButtons = TaskDialog.BtnCancel,
            AllowCancel = false,
            OnShown = d =>
            {
                d.EnableButton(TaskDialog.IdCancel, false);
                job = Task.Run(() => SetupJob.Uninstall(layout, hive, removeSettings, status, opts.TempCopy));
            },
            OnButton = (_, _) => job is { IsCompleted: false },
            OnTick = d =>
            {
                d.SetProgress(status.Percent);
                d.SetContent(status.Step);
                if (job is not { IsCompleted: true }) return;
                if (job.IsFaulted)
                {
                    SetupLog.Write("uninstall failed: " + job.Exception);
                    _result = Program.Failed;
                    d.Navigate(ErrorPage("Chuvadi Reader could not be fully removed", job.Exception!.GetBaseException().Message));
                }
                else
                {
                    var left = job.Result;
                    _result = left.Count == 0 ? Program.Ok : Program.Failed;
                    d.Navigate(new TaskPage
                    {
                        Title = "Uninstall Chuvadi Reader",
                        Instruction = "Chuvadi Reader was removed",
                        Content = (removeSettings ? "Your settings were removed too. " : "Your settings are kept, for if you install Chuvadi again. ")
                            + "Your documents were not touched."
                            + (left.Count == 0 ? "" : $"\n\n{left.Count} file(s) were in use and are still in {layout.InstallDir}. You can delete that folder yourself."),
                        CommonButtons = TaskDialog.BtnClose,
                    });
                }
                job = null;
            },
        };
    }

    // ── shared pages ─────────────────────────────────────────────────────────────────────────────

    /// <summary>If Chuvadi is open from this folder, asks the person to close it (it may hold unsaved work, so
    /// setup never closes it for them), then goes on to <paramref name="next"/>.</summary>
    private TaskPage BusyGate(InstallLayout layout, Func<TaskPage> next)
    {
        if (!SetupJob.AppIsRunning(layout)) return next();
        return new TaskPage
        {
            Title = opts.Uninstall ? "Uninstall Chuvadi Reader" : "Chuvadi Reader Setup",
            Icon = PageIcon.Warning,
            Instruction = "Chuvadi is open",
            Content = "Please save your work and close Chuvadi (every window), then press Retry.",
            CommonButtons = TaskDialog.BtnRetry | TaskDialog.BtnCancel,
            OnButton = (d, id) =>
            {
                if (id != TaskDialog.IdRetry) return false;
                if (SetupJob.AppIsRunning(layout)) { d.SetContent("Chuvadi is still open. Please close every Chuvadi window, then press Retry."); return true; }
                d.Navigate(next());
                return true;
            },
        };
    }

    private static TaskPage ErrorPage(string title, string message) => new()
    {
        Icon = PageIcon.Error,
        Instruction = title,
        Content = message + "\n\nWhat setup did is in <a href=\"log\">the setup log</a>.",
        CommonButtons = TaskDialog.BtnClose,
        OnLink = (_, href) => OpenLink(href, null),
    };

    public static void ShowError(string title, string message)
    {
        using var d = new TaskDialog();
        d.Show(ErrorPage(title, message));
    }

    private static void OpenLink(string href, Stream? payload)
    {
        try
        {
            switch (href)
            {
                case "webview2":
                    Process.Start(new ProcessStartInfo("https://developer.microsoft.com/microsoft-edge/webview2/") { UseShellExecute = true })?.Dispose();
                    break;
                case "log":
                    Process.Start(new ProcessStartInfo("notepad.exe", "\"" + SetupLog.Path + "\"") { UseShellExecute = false })?.Dispose();
                    break;
                case "eula" when payload is not null:
                    var text = ReadFromPayload(payload, "EULA.txt");
                    if (text is null) break;
                    var path = Path.Combine(Path.GetTempPath(), "Chuvadi-EULA.txt");
                    File.WriteAllText(path, text);
                    Process.Start(new ProcessStartInfo("notepad.exe", "\"" + path + "\"") { UseShellExecute = false })?.Dispose();
                    break;
            }
        }
        catch (Exception ex) { SetupLog.Write($"link {href}: {ex.Message}"); }
    }

    private static string? ReadFromPayload(Stream payload, string name)
    {
        var at = payload.Position;
        try
        {
            payload.Position = 0;
            using var zip = new System.IO.Compression.ZipArchive(payload, System.IO.Compression.ZipArchiveMode.Read, leaveOpen: true);
            using var r = new StreamReader(zip.GetEntry(name)?.Open() ?? Stream.Null);
            return r.ReadToEnd();
        }
        finally { payload.Position = at; }
    }

    /// <summary>Starts Chuvadi as the person, also from the administrator copy (through Explorer, which runs as
    /// them), so the app never runs as administrator.</summary>
    private static void StartApp(string exe)
    {
        try
        {
            var psi = Environment.IsPrivilegedProcess
                ? new ProcessStartInfo("explorer.exe", "\"" + exe + "\"") { UseShellExecute = false }
                : new ProcessStartInfo(exe) { UseShellExecute = false, WorkingDirectory = Path.GetDirectoryName(exe)! };
            Process.Start(psi)?.Dispose();
        }
        catch (Exception ex) { SetupLog.Write("start app: " + ex.Message); }
    }
}
