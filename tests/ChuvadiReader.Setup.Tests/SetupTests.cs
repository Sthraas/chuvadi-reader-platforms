using System.IO.Compression;
using ChuvadiReader.Setup;
using Xunit;

namespace ChuvadiReader.Setup.Tests;

/// <summary>A registry hive in memory: key → (value name → value).</summary>
internal sealed class MemoryHive : IRegistryHive
{
    public readonly Dictionary<string, Dictionary<string, object>> Keys = new(StringComparer.OrdinalIgnoreCase);
    private static string N(string? name) => name ?? "";
    private Dictionary<string, object> Ensure(string key)
    {
        // creating a key creates its parents, as the registry does
        var parts = key.Split('\\');
        for (int i = 1; i <= parts.Length; i++)
        {
            var k = string.Join('\\', parts.Take(i));
            if (!Keys.ContainsKey(k)) Keys[k] = new(StringComparer.OrdinalIgnoreCase);
        }
        return Keys[key];
    }
    public string? GetString(string key, string? name) => Keys.TryGetValue(key, out var v) && v.TryGetValue(N(name), out var o) ? o as string : null;
    public void SetString(string key, string? name, string value) => Ensure(key)[N(name)] = value;
    public void SetDword(string key, string name, int value) => Ensure(key)[name] = value;
    public void DeleteValue(string key, string name) { if (Keys.TryGetValue(key, out var v)) v.Remove(name); }
    public void DeleteTree(string key)
    {
        foreach (var k in Keys.Keys.Where(k => k.Equals(key, StringComparison.OrdinalIgnoreCase) || k.StartsWith(key + "\\", StringComparison.OrdinalIgnoreCase)).ToList()) Keys.Remove(k);
    }
    public void DeleteKeyIfEmpty(string key)
    {
        if (!Keys.TryGetValue(key, out var v) || v.Count > 0) return;
        if (Keys.Keys.Any(k => k.StartsWith(key + "\\", StringComparison.OrdinalIgnoreCase))) return;
        Keys.Remove(key);
    }
}

public sealed class SetupTests : IDisposable
{
    private readonly string _root = Path.Combine(Path.GetTempPath(), "chvd-setup-test-" + Guid.NewGuid().ToString("N"));
    public void Dispose() { try { Directory.Delete(_root, true); } catch (IOException) { } }

    private InstallLayout Layout(InstallScope scope = InstallScope.CurrentUser) =>
        new(scope, f => Path.Combine(_root, f.ToString()));

    private static MemoryStream Zip(params (string Name, string Text)[] files)
    {
        var ms = new MemoryStream();
        using (var z = new ZipArchive(ms, ZipArchiveMode.Create, leaveOpen: true))
            foreach (var (name, text) in files)
            {
                using var w = new StreamWriter(z.CreateEntry(name).Open());
                w.Write(text);
            }
        ms.Position = 0;
        return ms;
    }

    [Fact]
    public void Install_puts_every_file_in_place_and_lists_them()
    {
        var l = Layout();
        var r = new FileInstaller(l.InstallDir, l.FileList).Install(Zip(("ChuvadiReader.Windows.exe", "app"), ("runtimes/win-x64/native/WebView2Loader.dll", "dll"), ("EULA.txt", "terms")));
        Assert.Equal(3, r.Files.Count);
        Assert.Equal("app", File.ReadAllText(l.AppExe));
        Assert.True(File.Exists(Path.Combine(l.InstallDir, "runtimes", "win-x64", "native", "WebView2Loader.dll")));
        Assert.Contains(InstallLayout.FileListName, File.ReadAllLines(l.FileList));
    }

    [Fact]
    public void Update_removes_files_the_new_version_no_longer_has_and_keeps_strangers()
    {
        var l = Layout();
        var fi = new FileInstaller(l.InstallDir, l.FileList);
        fi.Install(Zip(("ChuvadiReader.Windows.exe", "v1"), ("old.dll", "x"), ("sub/gone.dll", "y")));
        File.WriteAllText(Path.Combine(l.InstallDir, "persons-own-note.txt"), "not ours");
        fi.Install(Zip(("ChuvadiReader.Windows.exe", "v2")));
        Assert.Equal("v2", File.ReadAllText(l.AppExe));
        Assert.False(File.Exists(Path.Combine(l.InstallDir, "old.dll")));
        Assert.False(Directory.Exists(Path.Combine(l.InstallDir, "sub")));
        Assert.True(File.Exists(Path.Combine(l.InstallDir, "persons-own-note.txt")));
    }

    [Fact]
    public void Uninstall_removes_only_listed_files_and_the_folder_when_empty()
    {
        var l = Layout();
        var fi = new FileInstaller(l.InstallDir, l.FileList);
        fi.Install(Zip(("ChuvadiReader.Windows.exe", "app"), ("a/b.dll", "b")));
        Assert.Empty(fi.Uninstall());
        Assert.False(Directory.Exists(l.InstallDir));

        fi.Install(Zip(("ChuvadiReader.Windows.exe", "app")));
        File.WriteAllText(Path.Combine(l.InstallDir, "persons-own-note.txt"), "not ours");
        Assert.Empty(fi.Uninstall());
        Assert.True(File.Exists(Path.Combine(l.InstallDir, "persons-own-note.txt")));
        Assert.False(File.Exists(l.AppExe));
    }

    [Fact]
    public void Uninstall_leaves_the_running_uninstaller_and_the_list_for_the_last_step()
    {
        var l = Layout();
        var fi = new FileInstaller(l.InstallDir, l.FileList);
        fi.Install(Zip(("ChuvadiReader.Windows.exe", "app"), ("Uninstall Chuvadi.exe", "un"), ("x/y.dll", "y")));
        Assert.Empty(fi.Uninstall([l.Uninstaller, l.FileList]));
        Assert.False(File.Exists(l.AppExe));
        Assert.False(Directory.Exists(Path.Combine(l.InstallDir, "x")));
        Assert.True(File.Exists(l.Uninstaller));
        Assert.True(File.Exists(l.FileList));
    }

    [Fact]
    public void A_file_pointing_outside_the_folder_is_refused_and_a_first_install_leaves_nothing()
    {
        var l = Layout();
        var fi = new FileInstaller(l.InstallDir, l.FileList);
        Assert.Throws<InvalidDataException>(() => fi.Install(Zip(("ChuvadiReader.Windows.exe", "app"), ("../escape.txt", "no"))));
        Assert.False(File.Exists(Path.Combine(Path.GetDirectoryName(l.InstallDir)!, "escape.txt")));
        Assert.False(Directory.Exists(l.InstallDir));
    }

    [Fact]
    public void Open_with_offers_all_seven_types_and_never_takes_the_default()
    {
        var hive = new MemoryHive();
        var l = Layout();
        Registration.WriteOpenWith(hive, l);
        Assert.Equal(7, Registration.OpenWithTypes.Count);
        foreach (var ext in new[] { ".pdf", ".docx", ".xlsx", ".txt", ".md", ".html", ".htm" })
        {
            Assert.Equal("", hive.GetString(@"Software\Classes\" + ext + @"\OpenWithProgids", "Chuvadi.Reader" + ext));
            Assert.Null(hive.GetString(@"Software\Classes\" + ext, null));   // the type's default app is not touched
            Assert.Equal("\"" + l.AppExe + "\" \"%1\"", hive.GetString(@"Software\Classes\Chuvadi.Reader" + ext + @"\shell\open\command", null));
        }
        Assert.Equal(Registration.CapabilitiesKey, hive.GetString(Registration.RegisteredApplicationsKey, Registration.RegisteredName));
    }

    [Fact]
    public void Uninstall_takes_away_only_chuvadis_entries()
    {
        var hive = new MemoryHive();
        hive.SetString(@"Software\Classes\.pdf", null, "SomeoneElse.Pdf");
        hive.SetString(@"Software\Classes\.pdf\OpenWithProgids", "SomeoneElse.Pdf", "");
        hive.SetString(Registration.RegisteredApplicationsKey, "Other App", @"Software\Other\Capabilities");
        var l = Layout();
        Registration.WriteOpenWith(hive, l);
        Registration.WriteUninstallEntry(hive, l, "1.0.0", 200 * 1048576L, new DateTime(2026, 11, 30));
        Registration.RemoveAll(hive);

        Assert.Equal("SomeoneElse.Pdf", hive.GetString(@"Software\Classes\.pdf", null));
        Assert.Equal("", hive.GetString(@"Software\Classes\.pdf\OpenWithProgids", "SomeoneElse.Pdf"));
        Assert.Equal(@"Software\Other\Capabilities", hive.GetString(Registration.RegisteredApplicationsKey, "Other App"));
        Assert.DoesNotContain(hive.Keys.Keys, k => k.Contains("Chuvadi", StringComparison.OrdinalIgnoreCase));
        Assert.DoesNotContain(hive.Keys.Keys, k => k.Equals(@"Software\Classes\.docx", StringComparison.OrdinalIgnoreCase));   // made only by us: gone
        Assert.Null(Registration.InstalledVersion(hive));
    }

    [Fact]
    public void Uninstall_entry_names_the_publisher_and_the_scope()
    {
        var hive = new MemoryHive();
        var l = Layout(InstallScope.AllUsers);
        Registration.WriteUninstallEntry(hive, l, "1.2.3", 300 * 1048576L, new DateTime(2026, 11, 30));
        Assert.Equal("Chuvadi Reader", hive.GetString(Registration.UninstallRoot, "DisplayName"));
        Assert.Equal("Sthraas Intelligence Pvt Ltd", hive.GetString(Registration.UninstallRoot, "Publisher"));
        Assert.Equal("1.2.3", Registration.InstalledVersion(hive));
        Assert.Equal("20261130", hive.GetString(Registration.UninstallRoot, "InstallDate"));
        Assert.EndsWith("/uninstall /allusers", hive.GetString(Registration.UninstallRoot, "UninstallString"));
        Assert.EndsWith("/uninstall /allusers /quiet", hive.GetString(Registration.UninstallRoot, "QuietUninstallString"));
        Assert.Equal(300 * 1024, (int)hive.Keys[Registration.UninstallRoot]["EstimatedSize"]);
    }

    [Fact]
    public void Folders_per_scope_and_documents_never_among_the_removed()
    {
        var me = Layout(InstallScope.CurrentUser);
        var all = Layout(InstallScope.AllUsers);
        Assert.Equal(Path.Combine(_root, "LocalApplicationData", "Programs", "Chuvadi Reader"), me.InstallDir);
        Assert.Equal(Path.Combine(_root, "ProgramFiles", "Chuvadi Reader"), all.InstallDir);
        Assert.Equal(Path.Combine(_root, "Programs", "Chuvadi Reader.lnk"), me.StartMenuShortcut);
        Assert.Equal(Path.Combine(_root, "CommonPrograms", "Chuvadi Reader.lnk"), all.StartMenuShortcut);
        foreach (var d in me.SettingsDirs.Append(me.WebViewCacheDir).Concat(me.CacheParents))
        {
            Assert.False(d.StartsWith(me.DocumentsDir, StringComparison.OrdinalIgnoreCase));
            Assert.False(me.DocumentsDir.StartsWith(d, StringComparison.OrdinalIgnoreCase));
        }
    }

    [Fact]
    public void Options_round_trip_to_the_second_copy()
    {
        var o = SetupOptions.Parse(["/uninstall", "/allusers", "/removesettings", "/tempcopy", "/fromdir", @"C:\Program Files\Chuvadi Reader\"]);
        Assert.True(o.Uninstall && o.AllUsers && o.RemoveSettings && o.TempCopy);
        Assert.Equal(@"/uninstall /allusers /removesettings /tempcopy /fromdir ""C:\Program Files\Chuvadi Reader""", o.ToArguments());
        var i = SetupOptions.Parse(["-quiet", "/NoOpenWith", "/what"]);
        Assert.True(i.Quiet);
        Assert.False(i.OpenWith);
        Assert.Equal(["/what"], i.Unknown);
    }
}
