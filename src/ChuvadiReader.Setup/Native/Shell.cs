using System.Runtime.InteropServices;
using System.Runtime.InteropServices.Marshalling;

namespace ChuvadiReader.Setup.Native;

/// <summary>Start menu shortcut (Windows' ShellLink object, through source-generated COM so trimming keeps it) and
/// telling Explorer that file types changed.</summary>
internal static partial class Shell
{
    private static readonly Guid ClsidShellLink = new("00021401-0000-0000-C000-000000000046");
    private static readonly Guid IidShellLinkW = new("000214F9-0000-0000-C000-000000000046");

    [LibraryImport("ole32.dll")]
    private static partial int CoCreateInstance(in Guid clsid, nint outer, uint context, in Guid iid, out nint obj);

    [LibraryImport("shell32.dll")]
    private static partial void SHChangeNotify(int eventId, uint flags, nint item1, nint item2);

    public static void CreateShortcut(string lnkPath, string target, string description)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(lnkPath)!);
        int hr = CoCreateInstance(ClsidShellLink, 0, 1 /* in-process */, IidShellLinkW, out var ptr);
        Marshal.ThrowExceptionForHR(hr);
        try
        {
            var wrappers = new StrategyBasedComWrappers();
            var link = (IShellLinkW)wrappers.GetOrCreateObjectForComInstance(ptr, CreateObjectFlags.None);
            link.SetPath(target);
            link.SetWorkingDirectory(Path.GetDirectoryName(target)!);
            link.SetDescription(description);
            link.SetIconLocation(target, 0);
            ((IPersistFile)link).Save(lnkPath, 1);
        }
        finally { Marshal.Release(ptr); }
    }

    /// <summary>Explorer re-reads file types and "Open with".</summary>
    public static void AssociationsChanged() => SHChangeNotify(0x08000000 /* SHCNE_ASSOCCHANGED */, 0, 0, 0);
}

[GeneratedComInterface(StringMarshalling = StringMarshalling.Utf16)]
[Guid("000214F9-0000-0000-C000-000000000046")]
internal partial interface IShellLinkW
{
    void GetPath(nint file, int max, nint findData, uint flags);
    void GetIDList(out nint idList);
    void SetIDList(nint idList);
    void GetDescription(nint name, int max);
    void SetDescription(string name);
    void GetWorkingDirectory(nint dir, int max);
    void SetWorkingDirectory(string dir);
    void GetArguments(nint args, int max);
    void SetArguments(string args);
    void GetHotkey(out ushort hotkey);
    void SetHotkey(ushort hotkey);
    void GetShowCmd(out int show);
    void SetShowCmd(int show);
    void GetIconLocation(nint path, int max, out int index);
    void SetIconLocation(string path, int index);
    void SetRelativePath(string path, uint reserved);
    void Resolve(nint hwnd, uint flags);
    void SetPath(string file);
}

[GeneratedComInterface(StringMarshalling = StringMarshalling.Utf16)]
[Guid("0000010b-0000-0000-C000-000000000046")]
internal partial interface IPersistFile
{
    void GetClassID(out Guid clsid);
    [PreserveSig] int IsDirty();
    void Load(string fileName, uint mode);
    void Save(string fileName, int remember);
    void SaveCompleted(string fileName);
    void GetCurFile(out nint fileName);
}
