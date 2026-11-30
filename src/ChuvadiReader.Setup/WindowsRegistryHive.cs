using Microsoft.Win32;

namespace ChuvadiReader.Setup;

/// <summary>HKCU or HKLM, 64-bit view.</summary>
internal sealed class WindowsRegistryHive(RegistryHive which) : IRegistryHive
{
    private RegistryKey Root() => RegistryKey.OpenBaseKey(which, RegistryView.Registry64);

    public static IRegistryHive For(InstallScope scope) =>
        new WindowsRegistryHive(scope == InstallScope.AllUsers ? RegistryHive.LocalMachine : RegistryHive.CurrentUser);

    public string? GetString(string key, string? name)
    {
        using var root = Root();
        using var k = root.OpenSubKey(key);
        return k?.GetValue(name) as string;
    }

    public void SetString(string key, string? name, string value)
    {
        using var root = Root();
        using var k = root.CreateSubKey(key, writable: true);
        k.SetValue(name, value, RegistryValueKind.String);
    }

    public void SetDword(string key, string name, int value)
    {
        using var root = Root();
        using var k = root.CreateSubKey(key, writable: true);
        k.SetValue(name, value, RegistryValueKind.DWord);
    }

    public void DeleteValue(string key, string name)
    {
        using var root = Root();
        using var k = root.OpenSubKey(key, writable: true);
        k?.DeleteValue(name, throwOnMissingValue: false);
    }

    public void DeleteTree(string key)
    {
        using var root = Root();
        root.DeleteSubKeyTree(key, throwOnMissingSubKey: false);
    }

    public void DeleteKeyIfEmpty(string key)
    {
        using var root = Root();
        using (var k = root.OpenSubKey(key))
        {
            if (k is null || k.ValueCount > 0 || k.SubKeyCount > 0) return;
        }
        root.DeleteSubKey(key, throwOnMissingSubKey: false);
    }
}
