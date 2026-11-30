namespace ChuvadiReader.Setup;

internal enum InstallScope { CurrentUser, AllUsers }

/// <summary>Where everything goes, for one scope. Pure: folders come from <paramref name="folder"/>, so tests can
/// give their own.</summary>
internal sealed class InstallLayout(InstallScope scope, Func<Environment.SpecialFolder, string> folder)
{
    public const string ProductName = "Chuvadi Reader";
    public const string Publisher = "Sthraas Intelligence Pvt Ltd";
    public const string AppExeName = "ChuvadiReader.Windows.exe";
    public const string UninstallerName = "Uninstall Chuvadi.exe";
    public const string FileListName = "setup-files.txt";
    public const string UninstallKeyName = "ChuvadiReader";

    public static InstallLayout For(InstallScope scope) => new(scope, f => Environment.GetFolderPath(f, Environment.SpecialFolderOption.DoNotVerify));

    public InstallScope Scope { get; } = scope;

    public string InstallDir => Scope == InstallScope.AllUsers
        ? Path.Combine(folder(Environment.SpecialFolder.ProgramFiles), ProductName)
        : Path.Combine(folder(Environment.SpecialFolder.LocalApplicationData), "Programs", ProductName);

    public string AppExe => Path.Combine(InstallDir, AppExeName);
    public string Uninstaller => Path.Combine(InstallDir, UninstallerName);
    public string FileList => Path.Combine(InstallDir, FileListName);

    public string StartMenuShortcut => Path.Combine(
        folder(Scope == InstallScope.AllUsers ? Environment.SpecialFolder.CommonPrograms : Environment.SpecialFolder.Programs),
        ProductName + ".lnk");

    /// <summary>The person's settings (asked on uninstall; kept unless they tick the box). Per person, also when
    /// Chuvadi was installed for everyone: only the person running the uninstall is cleaned.</summary>
    public IReadOnlyList<string> SettingsDirs =>
    [
        Path.Combine(folder(Environment.SpecialFolder.ApplicationData), "Chuvadi"),
        Path.Combine(folder(Environment.SpecialFolder.ApplicationData), "ChuvadiReader"),   // desk templates before the platform layer
    ];

    /// <summary>WebView2's cache: rebuilt on every start, so always removed.</summary>
    public string WebViewCacheDir => Path.Combine(folder(Environment.SpecialFolder.LocalApplicationData), "Chuvadi", "Reader", "WebView2");

    /// <summary>Folders removed after the cache only if nothing else is left in them.</summary>
    public IReadOnlyList<string> CacheParents =>
    [
        Path.Combine(folder(Environment.SpecialFolder.LocalApplicationData), "Chuvadi", "Reader"),
        Path.Combine(folder(Environment.SpecialFolder.LocalApplicationData), "Chuvadi"),
    ];

    /// <summary>The person's documents. Never touched by setup or uninstall; named here so a test can say so.</summary>
    public string DocumentsDir => Path.Combine(folder(Environment.SpecialFolder.MyDocuments), "Chuvadi Documents");
}
