using System.Globalization;

namespace ChuvadiReader.Setup;

/// <summary>A registry hive as setup uses it: HKCU for "just me", HKLM for "everyone". Tests give a memory one.</summary>
internal interface IRegistryHive
{
    string? GetString(string key, string? name);
    void SetString(string key, string? name, string value);
    void SetDword(string key, string name, int value);
    void DeleteValue(string key, string name);
    void DeleteTree(string key);
    /// <summary>Deletes the key only when it has no values and no subkeys.</summary>
    void DeleteKeyIfEmpty(string key);
}

/// <summary>Every registry entry Chuvadi's setup writes, and how uninstall takes exactly those away.</summary>
internal static class Registration
{
    public const string UninstallRoot = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + InstallLayout.UninstallKeyName;
    public const string ApplicationsKey = @"Software\Classes\Applications\" + InstallLayout.AppExeName;
    public const string CapabilitiesKey = @"Software\Chuvadi\Reader\Capabilities";
    public const string RegisteredApplicationsKey = @"Software\RegisteredApplications";
    public const string RegisteredName = InstallLayout.ProductName;
    public const string ProgIdPrefix = "Chuvadi.Reader";

    /// <summary>D-222: the seven types Chuvadi is offered for in "Open with". Never made the default: Windows asks
    /// the person, as it should.</summary>
    public static readonly IReadOnlyList<(string Ext, string Kind)> OpenWithTypes =
    [
        (".pdf", "PDF document"),
        (".docx", "Word document"),
        (".xlsx", "Excel workbook"),
        (".txt", "Text file"),
        (".md", "Markdown file"),
        (".html", "Web page"),
        (".htm", "Web page"),
    ];

    public static string ProgId(string ext) => ProgIdPrefix + ext;   // Chuvadi.Reader.pdf

    public static void WriteUninstallEntry(IRegistryHive hive, InstallLayout layout, string version, long installedBytes, DateTime today)
    {
        var u = UninstallRoot;
        var uninstall = SetupOptions.Quote(layout.Uninstaller) + " /uninstall" + (layout.Scope == InstallScope.AllUsers ? " /allusers" : "");
        hive.SetString(u, "DisplayName", InstallLayout.ProductName);
        hive.SetString(u, "DisplayVersion", version);
        hive.SetString(u, "Publisher", InstallLayout.Publisher);
        hive.SetString(u, "DisplayIcon", layout.AppExe + ",0");
        hive.SetString(u, "InstallLocation", layout.InstallDir);
        hive.SetString(u, "InstallDate", today.ToString("yyyyMMdd", CultureInfo.InvariantCulture));
        hive.SetString(u, "UninstallString", uninstall);
        hive.SetString(u, "QuietUninstallString", uninstall + " /quiet");
        hive.SetDword(u, "NoModify", 1);
        hive.SetDword(u, "NoRepair", 1);
        hive.SetDword(u, "EstimatedSize", (int)Math.Min(int.MaxValue, installedBytes / 1024));
    }

    public static void WriteOpenWith(IRegistryHive hive, InstallLayout layout)
    {
        var exe = SetupOptions.Quote(layout.AppExe);
        var open = exe + " \"%1\"";
        var icon = layout.AppExe + ",0";

        // The app itself, so "Open with" shows its name and the types it reads.
        hive.SetString(ApplicationsKey, "FriendlyAppName", InstallLayout.ProductName);
        hive.SetString(ApplicationsKey + @"\DefaultIcon", null, icon);
        hive.SetString(ApplicationsKey + @"\shell\open\command", null, open);
        foreach (var (ext, _) in OpenWithTypes) hive.SetString(ApplicationsKey + @"\SupportedTypes", ext, "");

        // One ProgID per type, listed under the type's OpenWithProgids (offered, not made the default).
        foreach (var (ext, kind) in OpenWithTypes)
        {
            var p = @"Software\Classes\" + ProgId(ext);
            hive.SetString(p, null, kind);
            hive.SetString(p + @"\DefaultIcon", null, icon);
            hive.SetString(p + @"\shell\open\command", null, open);
            hive.SetString(@"Software\Classes\" + ext + @"\OpenWithProgids", ProgId(ext), "");
        }

        // Windows Settings > Default apps lists Chuvadi with these types, so the person can choose it there.
        hive.SetString(CapabilitiesKey, "ApplicationName", InstallLayout.ProductName);
        hive.SetString(CapabilitiesKey, "ApplicationDescription", "Reads and works on PDF, Word, Excel, text, Markdown and web files.");
        foreach (var (ext, _) in OpenWithTypes) hive.SetString(CapabilitiesKey + @"\FileAssociations", ext, ProgId(ext));
        hive.SetString(RegisteredApplicationsKey, RegisteredName, CapabilitiesKey);
    }

    /// <summary>Takes away exactly what <see cref="WriteUninstallEntry"/> and <see cref="WriteOpenWith"/> wrote,
    /// and nothing of anyone else's (the types' own keys stay; only Chuvadi's value under them goes).</summary>
    public static void RemoveAll(IRegistryHive hive)
    {
        foreach (var (ext, _) in OpenWithTypes)
        {
            hive.DeleteTree(@"Software\Classes\" + ProgId(ext));
            hive.DeleteValue(@"Software\Classes\" + ext + @"\OpenWithProgids", ProgId(ext));
            hive.DeleteKeyIfEmpty(@"Software\Classes\" + ext + @"\OpenWithProgids");
            hive.DeleteKeyIfEmpty(@"Software\Classes\" + ext);
        }
        hive.DeleteTree(ApplicationsKey);
        hive.DeleteValue(RegisteredApplicationsKey, RegisteredName);
        hive.DeleteTree(CapabilitiesKey);
        hive.DeleteKeyIfEmpty(@"Software\Chuvadi\Reader");
        hive.DeleteKeyIfEmpty(@"Software\Chuvadi");
        hive.DeleteTree(UninstallRoot);
    }

    /// <summary>The version installed in this hive, or null.</summary>
    public static string? InstalledVersion(IRegistryHive hive) => hive.GetString(UninstallRoot, "DisplayVersion");
    public static string? InstalledDir(IRegistryHive hive) => hive.GetString(UninstallRoot, "InstallLocation");
}
