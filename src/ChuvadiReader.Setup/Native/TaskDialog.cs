using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;

namespace ChuvadiReader.Setup.Native;

internal enum PageIcon { None, App, Information, Warning, Error, Shield }

/// <summary>One page of Windows' task dialog: what it says and what it offers.</summary>
internal sealed class TaskPage
{
    public string Title { get; init; } = "Chuvadi Reader Setup";
    public string? Instruction { get; set; }
    public string? Content { get; set; }
    public string? Footer { get; set; }
    public string? Expanded { get; set; }
    public PageIcon Icon { get; init; } = PageIcon.App;
    public PageIcon FooterIcon { get; init; } = PageIcon.None;
    public IReadOnlyList<(int Id, string Text)> Buttons { get; init; } = [];
    public int CommonButtons { get; init; }
    public int DefaultButton { get; init; }
    public IReadOnlyList<(int Id, string Text)> Radios { get; init; } = [];
    public int DefaultRadio { get; init; }
    public string? Verification { get; init; }
    public bool VerificationChecked { get; init; }
    public bool Progress { get; init; }
    public bool AllowCancel { get; init; } = true;
    public bool Timer { get; init; }

    /// <summary>Return true to keep the dialog open (the click was handled here).</summary>
    public Func<TaskDialog, int, bool>? OnButton { get; init; }
    public Action<TaskDialog, int>? OnRadio { get; init; }
    public Action<TaskDialog, bool>? OnVerification { get; init; }
    public Action<TaskDialog, string>? OnLink { get; init; }
    public Action<TaskDialog>? OnShown { get; init; }
    public Action<TaskDialog>? OnTick { get; init; }
}

/// <summary>Windows' own task dialog (Common Controls 6), driven page by page. Runs on the calling (STA) thread;
/// a background job reports through <see cref="TaskPage.OnTick"/>, which runs on this thread.</summary>
internal sealed unsafe partial class TaskDialog : IDisposable
{
    public const int IdOk = 1, IdCancel = 2, IdRetry = 4, IdYes = 6, IdNo = 7, IdClose = 8;
    public const int BtnOk = 0x1, BtnYes = 0x2, BtnNo = 0x4, BtnCancel = 0x8, BtnRetry = 0x10, BtnClose = 0x20;

    private const uint WM_USER = 0x0400;
    private const uint TDM_NAVIGATE_PAGE = WM_USER + 101, TDM_CLICK_BUTTON = WM_USER + 102,
        TDM_SET_PROGRESS_BAR_STATE = WM_USER + 104, TDM_SET_PROGRESS_BAR_RANGE = WM_USER + 105, TDM_SET_PROGRESS_BAR_POS = WM_USER + 106,
        TDM_SET_ELEMENT_TEXT = WM_USER + 108, TDM_ENABLE_BUTTON = WM_USER + 111, TDM_ENABLE_RADIO_BUTTON = WM_USER + 112,
        TDM_SET_BUTTON_ELEVATION_REQUIRED_STATE = WM_USER + 115;
    private const int TDE_CONTENT = 0, TDE_EXPANDED = 1, TDE_FOOTER = 2, TDE_INSTRUCTION = 3;
    private const int TDN_CREATED = 0, TDN_NAVIGATED = 1, TDN_BUTTON_CLICKED = 2, TDN_HYPERLINK_CLICKED = 3, TDN_TIMER = 4,
        TDN_RADIO_BUTTON_CLICKED = 6, TDN_VERIFICATION_CLICKED = 8;
    private const int TDF_ENABLE_HYPERLINKS = 0x1, TDF_ALLOW_DIALOG_CANCELLATION = 0x8, TDF_EXPANDED_BY_DEFAULT = 0x80,
        TDF_VERIFICATION_FLAG_CHECKED = 0x100, TDF_SHOW_PROGRESS_BAR = 0x200, TDF_CALLBACK_TIMER = 0x800,
        TDF_SIZE_TO_CONTENT = 0x1000000;
    private const int AppIconResource = 32512;   // .NET puts ApplicationIcon at this id

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    private struct Config
    {
        public uint cbSize;
        public nint hwndParent, hInstance;
        public int dwFlags, dwCommonButtons;
        public nint pszWindowTitle, hMainIcon, pszMainInstruction, pszContent;
        public uint cButtons;
        public nint pButtons;
        public int nDefaultButton;
        public uint cRadioButtons;
        public nint pRadioButtons;
        public int nDefaultRadioButton;
        public nint pszVerificationText, pszExpandedInformation, pszExpandedControlText, pszCollapsedControlText, hFooterIcon, pszFooter;
        public delegate* unmanaged[Stdcall]<nint, uint, nint, nint, nint, int> pfCallback;
        public nint lpCallbackData;
        public uint cxWidth;
    }

    [StructLayout(LayoutKind.Sequential, Pack = 1)]
    private struct Button { public int id; public nint text; }

    [LibraryImport("comctl32.dll")]
    private static partial int TaskDialogIndirect(Config* config, int* button, int* radio, int* verified);

    [LibraryImport("user32.dll", EntryPoint = "SendMessageW")]
    private static partial nint SendMessage(nint hwnd, uint msg, nint w, nint l);

    [LibraryImport("kernel32.dll", EntryPoint = "GetModuleHandleW")]
    private static partial nint GetModuleHandle(nint name);

    private readonly List<nint> _strings = [];
    private readonly List<nint> _blocks = [];
    private GCHandle _self;
    private nint _hwnd;
    private TaskPage _page = null!;

    public TaskPage Page => _page;
    public int Radio { get; private set; }
    public bool Verified { get; private set; }

    /// <summary>Shows <paramref name="first"/> and returns the button that closed the dialog.</summary>
    public int Show(TaskPage first)
    {
        _self = GCHandle.Alloc(this);
        _page = first;
        Radio = first.DefaultRadio;
        Verified = first.VerificationChecked;
        var config = Build(first);
        int button, radio, verified;
        int hr = TaskDialogIndirect(config, &button, &radio, &verified);
        if (hr != 0) Marshal.ThrowExceptionForHR(hr);
        Radio = radio;
        Verified = verified != 0;
        return button;
    }

    public void Navigate(TaskPage page)
    {
        _page = page;
        Radio = page.DefaultRadio;
        Verified = page.VerificationChecked;
        SendMessage(_hwnd, TDM_NAVIGATE_PAGE, 0, (nint)Build(page));
    }

    public void Close(int button) => SendMessage(_hwnd, TDM_CLICK_BUTTON, button, 0);

    public void SetProgress(int percent) => SendMessage(_hwnd, TDM_SET_PROGRESS_BAR_POS, Math.Clamp(percent, 0, 100), 0);

    /// <summary>1 normal, 2 error (red), 3 paused (yellow).</summary>
    public void SetProgressState(int state) => SendMessage(_hwnd, TDM_SET_PROGRESS_BAR_STATE, state, 0);

    public void SetContent(string text) => SetText(TDE_CONTENT, text);
    public void SetFooter(string text) => SetText(TDE_FOOTER, text);
    public void SetInstruction(string text) => SetText(TDE_INSTRUCTION, text);
    public void EnableButton(int id, bool on) => SendMessage(_hwnd, TDM_ENABLE_BUTTON, id, on ? 1 : 0);
    public void EnableRadio(int id, bool on) => SendMessage(_hwnd, TDM_ENABLE_RADIO_BUTTON, id, on ? 1 : 0);
    public void SetShield(int id, bool on) => SendMessage(_hwnd, TDM_SET_BUTTON_ELEVATION_REQUIRED_STATE, id, on ? 1 : 0);
    public nint Handle => _hwnd;

    private void SetText(int element, string text)
    {
        var p = Marshal.StringToHGlobalUni(text);
        try { SendMessage(_hwnd, TDM_SET_ELEMENT_TEXT, element, p); }
        finally { Marshal.FreeHGlobal(p); }
    }

    private nint Str(string? s)
    {
        if (s is null) return 0;
        var p = Marshal.StringToHGlobalUni(s);
        _strings.Add(p);
        return p;
    }

    private static nint IconId(PageIcon icon) => icon switch
    {
        PageIcon.App => AppIconResource,
        PageIcon.Warning => unchecked((nint)(ushort)0xFFFF),
        PageIcon.Error => unchecked((nint)(ushort)0xFFFE),
        PageIcon.Information => unchecked((nint)(ushort)0xFFFD),
        PageIcon.Shield => unchecked((nint)(ushort)0xFFFC),
        _ => 0,
    };

    private Config* Build(TaskPage p)
    {
        var c = (Config*)NativeMemory.AllocZeroed((nuint)sizeof(Config));
        _blocks.Add((nint)c);
        c->cbSize = (uint)sizeof(Config);
        c->hInstance = GetModuleHandle(0);
        c->dwFlags = TDF_ENABLE_HYPERLINKS | TDF_SIZE_TO_CONTENT
            | (p.AllowCancel ? TDF_ALLOW_DIALOG_CANCELLATION : 0)
            | (p.VerificationChecked ? TDF_VERIFICATION_FLAG_CHECKED : 0)
            | (p.Progress ? TDF_SHOW_PROGRESS_BAR : 0)
            | (p.Timer || p.Progress ? TDF_CALLBACK_TIMER : 0)
            | (p.Expanded is not null ? TDF_EXPANDED_BY_DEFAULT : 0);
        c->dwCommonButtons = p.CommonButtons;
        c->pszWindowTitle = Str(p.Title);
        c->hMainIcon = IconId(p.Icon);
        c->pszMainInstruction = Str(p.Instruction);
        c->pszContent = Str(p.Content);
        c->pszVerificationText = Str(p.Verification);
        c->pszExpandedInformation = Str(p.Expanded);
        c->hFooterIcon = IconId(p.FooterIcon);
        c->pszFooter = Str(p.Footer);
        c->nDefaultButton = p.DefaultButton;
        c->nDefaultRadioButton = p.DefaultRadio;
        if (p.Buttons.Count > 0)
        {
            var b = (Button*)NativeMemory.AllocZeroed((nuint)(sizeof(Button) * p.Buttons.Count));
            _blocks.Add((nint)b);
            for (int i = 0; i < p.Buttons.Count; i++) { b[i].id = p.Buttons[i].Id; b[i].text = Str(p.Buttons[i].Text); }
            c->pButtons = (nint)b; c->cButtons = (uint)p.Buttons.Count;
        }
        if (p.Radios.Count > 0)
        {
            var r = (Button*)NativeMemory.AllocZeroed((nuint)(sizeof(Button) * p.Radios.Count));
            _blocks.Add((nint)r);
            for (int i = 0; i < p.Radios.Count; i++) { r[i].id = p.Radios[i].Id; r[i].text = Str(p.Radios[i].Text); }
            c->pRadioButtons = (nint)r; c->cRadioButtons = (uint)p.Radios.Count;
        }
        c->pfCallback = &Callback;
        c->lpCallbackData = GCHandle.ToIntPtr(_self);
        return c;
    }

    [UnmanagedCallersOnly(CallConvs = [typeof(CallConvStdcall)])]
    private static int Callback(nint hwnd, uint msg, nint w, nint l, nint data)
    {
        if (GCHandle.FromIntPtr(data).Target is not TaskDialog d) return 0;
        try { return d.OnNotify(hwnd, (int)msg, w, l); }
        catch (Exception ex)
        {
            SetupLog.Write("dialog: " + ex);
            return 0;
        }
    }

    private int OnNotify(nint hwnd, int msg, nint w, nint l)
    {
        _hwnd = hwnd;
        var p = _page;
        switch (msg)
        {
            case TDN_CREATED:
            case TDN_NAVIGATED:
                if (p.Progress) SendMessage(hwnd, TDM_SET_PROGRESS_BAR_RANGE, 0, 100 << 16);
                p.OnShown?.Invoke(this);
                break;
            case TDN_BUTTON_CLICKED:
                if (p.OnButton?.Invoke(this, (int)w) == true) return 1;   // S_FALSE: stay open
                break;
            case TDN_RADIO_BUTTON_CLICKED:
                Radio = (int)w;
                p.OnRadio?.Invoke(this, (int)w);
                break;
            case TDN_VERIFICATION_CLICKED:
                Verified = w != 0;
                p.OnVerification?.Invoke(this, Verified);
                break;
            case TDN_HYPERLINK_CLICKED:
                p.OnLink?.Invoke(this, Marshal.PtrToStringUni(l) ?? "");
                break;
            case TDN_TIMER:
                p.OnTick?.Invoke(this);
                break;
        }
        return 0;
    }

    public void Dispose()
    {
        foreach (var a in _strings) Marshal.FreeHGlobal(a);
        foreach (var b in _blocks) NativeMemory.Free((void*)b);
        _strings.Clear(); _blocks.Clear();
        if (_self.IsAllocated) _self.Free();
    }
}
