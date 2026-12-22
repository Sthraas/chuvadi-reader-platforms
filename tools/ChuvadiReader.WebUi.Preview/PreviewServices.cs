using System.Collections.Concurrent;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Hosting;
using ChuvadiReader.Platform;

namespace ChuvadiReader.WebUi.Preview;

/// <summary>In-memory settings, one set per browser connection.</summary>
internal sealed class MemoryStorage : IAppStorage
{
    private readonly ConcurrentDictionary<string, string> _values = new();

    public Task<string?> GetAsync(string key, CancellationToken ct = default) =>
        Task.FromResult(_values.TryGetValue(key, out var v) ? v : null);

    public Task SetAsync(string key, string value, CancellationToken ct = default)
    {
        _values[key] = value;
        return Task.CompletedTask;
    }
}

/// <summary>No pickers in the preview: every pick is cancelled. For the close questions (D-194) a save can be let
/// through: with PREVIEW_SAVE_DIR set, "Save as" and "Save session" get a new file in that folder.</summary>
internal sealed class NoPicker : IFilePicker
{
    private static string? SaveTo(string suggestedName, string extension)
    {
        var dir = Environment.GetEnvironmentVariable("PREVIEW_SAVE_DIR");
        if (string.IsNullOrEmpty(dir)) return null;
        Directory.CreateDirectory(dir);
        var name = Path.GetFileNameWithoutExtension(suggestedName);
        return Path.Combine(dir, $"{name}-{Guid.NewGuid():N}{extension}");
    }

    public Task<string?> PickDocumentAsync(CancellationToken ct = default) => Task.FromResult<string?>(null);
    public Task<IReadOnlyList<string>> PickDocumentsAsync(CancellationToken ct = default) => Task.FromResult<IReadOnlyList<string>>([]);
    public Task<string?> PickSavePdfAsync(string suggestedName, CancellationToken ct = default) => Task.FromResult(SaveTo(suggestedName, ".pdf"));
    public Task<string?> PickSaveSessionAsync(string suggestedName, CancellationToken ct = default) => Task.FromResult(SaveTo(suggestedName, ".chuvadi-session"));
    // With PREVIEW_SAVE_DIR set, "Open session…" opens the newest session file saved there (the D-206 round trip).
    public Task<string?> PickOpenSessionAsync(CancellationToken ct = default)
    {
        var dir = Environment.GetEnvironmentVariable("PREVIEW_SAVE_DIR");
        if (string.IsNullOrEmpty(dir) || !Directory.Exists(dir)) return Task.FromResult<string?>(null);
        return Task.FromResult(new DirectoryInfo(dir).GetFiles("*.chuvadi-session").OrderByDescending(f => f.LastWriteTimeUtc).FirstOrDefault()?.FullName);
    }
    public Task<string?> PickSaveImageAsync(string suggestedName, CancellationToken ct = default) => Task.FromResult<string?>(null);
    public Task<string?> PickFolderAsync(CancellationToken ct = default) => Task.FromResult<string?>(null);
    public Task<IReadOnlyList<string>> PickImagesAsync(CancellationToken ct = default) => Task.FromResult<IReadOnlyList<string>>([]);
}

internal sealed class NoClipboard : IImageClipboard, IClipboard
{
    public bool CanCopyText => false;
    public bool CanCopyImage => false;
    public Task SetTextAsync(string text, CancellationToken ct = default) => Task.CompletedTask;
    public Task SetImageAsync(byte[] pngBytes, CancellationToken ct = default) => Task.CompletedTask;
}

/// <summary>Accepts drops (so the portal's drop catcher renders); records names, opens nothing.</summary>
internal sealed class PreviewDroppedFiles : IDroppedFiles
{
    public bool IsAvailable => true;
    public long MaxFileBytes => 50L * 1024 * 1024;
    public List<string> Received { get; } = [];

    public Task<IReadOnlyList<string>> ReceiveAsync(IReadOnlyList<DroppedFile> files, CancellationToken ct = default)
    {
        Received.AddRange(files.Select(f => f.Name));
        return Task.FromResult<IReadOnlyList<string>>([]);
    }
}

/// <summary>A signed-in Sangam person, as in the handout (12b).</summary>
/// <summary>Sign out asks about unsaved work first, as the portal does (IUnsavedWork, D-194).</summary>
internal sealed class FakeSangamAccount(IServiceProvider services) : IAccount
{
    public bool IsSignedIn { get; private set; } = true;
    public string DisplayName => IsSignedIn ? "Arun S." : "";
    public string? Email => IsSignedIn ? "arun.s@smh.sangam" : null;
    public string? Unit => IsSignedIn ? "Records" : null;
    public event Action? Changed;

    public Task<bool> SignInAsync(CancellationToken ct = default)
    {
        IsSignedIn = true;
        Changed?.Invoke();
        return Task.FromResult(true);
    }

    public async Task SignOutAsync(CancellationToken ct = default)
    {
        if (services.GetService(typeof(IUnsavedWork)) is IUnsavedWork work && work.HasUnsavedWork
            && !await work.ConfirmCloseAsync())
        {
            return;   // Cancel: still signed in
        }

        IsSignedIn = false;
        Changed?.Invoke();
    }
}

/// <summary>Preview platform: any kind at any form factor (the real Web host classifies by browser width).</summary>
internal sealed class PreviewPlatformInfo(PlatformKind kind, FormFactor formFactor, InputKinds input, ShellChrome chrome,
    PlatformCapabilities capabilities, IKeyLabels keys) : IPlatformInfo
{
    private FormFactor formFactor = formFactor;
    public PlatformKind Kind => kind;
    public FormFactor FormFactor => formFactor;
    public event Action? FormFactorChanged;

    /// <summary>AT-55: stands in for the real Web host's switch when the browser window crosses the phone or tablet
    /// width (WebPlatform.Update raises FormFactorChanged), so the shell rebuilds in the same circuit
    /// (POST /_preview/form-factor?ff=phone|tablet|desktop).</summary>
    public void SetFormFactor(FormFactor value)
    {
        formFactor = value;
        FormFactorChanged?.Invoke();
    }
    public InputKinds Input => input;
    public ShellChrome Chrome => chrome;
    public PlatformCapabilities Capabilities => capabilities;
    public IKeyLabels Keys => keys;
}

internal static class PreviewPlatforms
{
    /// <summary>PREVIEW_PLATFORM = web | windows | macos | linux; PREVIEW_FORMFACTOR = desktop | tablet | phone (web only).</summary>
    public static IPlatformInfo From(string? name, string? formFactor)
    {
        var ff = (formFactor ?? "desktop").ToLowerInvariant() switch
        {
            "tablet" => FormFactor.Tablet,
            "phone" => FormFactor.Phone,
            _ => FormFactor.Desktop,
        };
        var touch = ff == FormFactor.Desktop ? InputKinds.Mouse | InputKinds.Keyboard : InputKinds.Touch;
        return (name ?? "web").ToLowerInvariant() switch
        {
            "windows" => new FixedPlatformInfo(PlatformKind.Windows, InputKinds.Mouse | InputKinds.Keyboard,
                new ShellChrome(WindowButtons.Right, false, false, true, 0), FixedPlatformInfo.DesktopCapabilities, new CtrlKeyLabels()),
            "macos" => new FixedPlatformInfo(PlatformKind.MacOS, InputKinds.Mouse | InputKinds.Keyboard,
                new ShellChrome(WindowButtons.Left, true, false, true, 0), FixedPlatformInfo.DesktopCapabilities, new MacKeyLabels()),
            "linux" => new FixedPlatformInfo(PlatformKind.Linux, InputKinds.Mouse | InputKinds.Keyboard,
                new ShellChrome(WindowButtons.Right, false, false, true, 12), FixedPlatformInfo.DesktopCapabilities, new CtrlKeyLabels()),
            // Same values as the Web chat's WebPlatform.WebChrome and capabilities.
            _ => new PreviewPlatformInfo(PlatformKind.Web, ff, touch,
                new ShellChrome(WindowButtons.None, NativeMenuBar: false, AccountMenu: true, TitleBarDrag: false, CornerRadiusPx: 0),
                new PlatformCapabilities { SaveInPlace = false, SavesAsDownload = true, DropFiles = true, ServerSide = true }, new CtrlKeyLabels()),
        };
    }
}
