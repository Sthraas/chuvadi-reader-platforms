using System.Collections.Concurrent;
using Chuvadi.Pdf.Authoring;
using Chuvadi.Pdf.Graphics;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Core.Storage;
using ChuvadiReader.Hosting;
using ChuvadiReader.Platform;
using Path = System.IO.Path;

namespace ChuvadiReader.MobileUi.Preview;

/// <summary>Platform facts for the preview: Android phone / tablet, Windows desktop, or the Web portal
/// (<paramref name="web"/>: server-side, no folders, account menu — for checking portal wording).</summary>
public sealed class PreviewPlatform(FormFactor formFactor, bool web = false, bool linux = false) : IPlatformInfo
{
    private WindowButtonLayout? _layout = linux ? GtkLayout("appmenu:minimize,maximize,close") : null;

    public PlatformKind Kind => web ? PlatformKind.Web
        : linux ? PlatformKind.Linux
        : formFactor == FormFactor.Desktop ? PlatformKind.Windows : PlatformKind.Android;

    /// <inheritdoc />
    public event Action? ChromeChanged;

    /// <summary>Linux mode (CHVD_FF=linux): stands in for the Linux host's GTK settings watcher (D-101).</summary>
    public void SetButtonLayout(string gtkDecorationLayout)
    {
        _layout = GtkLayout(gtkDecorationLayout);
        ChromeChanged?.Invoke();
    }

    /// <summary>"close,minimize:maximize" → left [Close, Minimize], right [Maximize]; other names (appmenu, icon,
    /// menu, spacer) are skipped. The preview's stand-in; the Linux host reads GTK's setting itself.</summary>
    public static WindowButtonLayout GtkLayout(string value)
    {
        var sides = value.Split(':');
        return new WindowButtonLayout(Buttons(sides[0]), sides.Length > 1 ? Buttons(sides[1]) : []);

        static WindowButton[] Buttons(string side) => side.Split(',').Select(n => n.Trim() switch
        {
            "minimize" => (WindowButton?)WindowButton.Minimize,
            "maximize" => WindowButton.Maximize,
            "close" => WindowButton.Close,
            _ => null,
        }).OfType<WindowButton>().ToArray();
    }

    public FormFactor FormFactor => formFactor;

    /// <inheritdoc />
    public event Action? FormFactorChanged;

    /// <summary>Stands in for the Android host when the window crosses 600 dp (split screen, a foldable, rotation):
    /// the form factor changes and the Ui is told, so the shell switches phone ↔ tablet (AT-55 check).</summary>
    public void SetFormFactor(FormFactor to)
    {
        if (to == formFactor) return;
        formFactor = to;
        FormFactorChanged?.Invoke();
    }

    public InputKinds Input => formFactor switch
    {
        FormFactor.Desktop => InputKinds.Mouse | InputKinds.Keyboard,
        FormFactor.Tablet => InputKinds.Touch | InputKinds.Pen,   // 12e: a tablet with a pen
        _ => InputKinds.Touch,
    };

    public ShellChrome Chrome => linux ? new ShellChrome(WindowButtons.Right, false, false, true, 12) { ButtonLayout = _layout }
        : web ? new ShellChrome(WindowButtons.None, false, true, false, 0)
        : formFactor == FormFactor.Desktop
        ? new ShellChrome(WindowButtons.Right, false, false, true, 0)
        : new ShellChrome(WindowButtons.None, false, false, false, 0);

    public PlatformCapabilities Capabilities => web
        ? FixedPlatformInfo.DesktopCapabilities with
        {
            PickFolders = false, SaveInPlace = false, WatchFolders = false, RevealInFolder = false,
            SavesAsDownload = true, ServerSide = true,
            // CHVD_DROP=0: the portal before its drop catcher is on (the Web host's D-89 setting until then).
            DropFiles = Environment.GetEnvironmentVariable("CHVD_DROP") != "0",
        }
        : formFactor == FormFactor.Desktop
        ? FixedPlatformInfo.DesktopCapabilities
        : FixedPlatformInfo.DesktopCapabilities with { DropFiles = false }; // as the Android host reports

    public IKeyLabels Keys { get; } = new CtrlKeyLabels();
}

public sealed class MemoryStorage : IAppStorage
{
    private readonly ConcurrentDictionary<string, string> _values = new();

    // CHVD_SLOW_STORAGE=<ms>: answer after a wait, as a real host's storage (a file, a browser store) does. A page
    // then draws once before its first read returns, which is the order real hosts run in (B-33 on Linux).
    private static readonly int SlowMs = int.TryParse(Environment.GetEnvironmentVariable("CHVD_SLOW_STORAGE"), out var ms) ? ms : 0;

    public async Task<string?> GetAsync(string key, CancellationToken ct = default)
    {
        if (SlowMs > 0) await Task.Delay(SlowMs, ct);
        return _values.TryGetValue(key, out var v) ? v : null;
    }

    public Task SetAsync(string key, string value, CancellationToken ct = default)
    {
        _values[key] = value;
        return Task.CompletedTask;
    }
}

/// <summary>"Open" hands back a fresh fixture document; save pickers write to the temp folder.</summary>
public sealed class FixturePicker : IFilePicker
{
    private int _n;

    public Task<string?> PickDocumentAsync(CancellationToken ct = default) =>
        Task.FromResult<string?>(Fixtures.Document($"opened-{Interlocked.Increment(ref _n)}.pdf", 3));

    public Task<IReadOnlyList<string>> PickDocumentsAsync(CancellationToken ct = default) =>
        Environment.GetEnvironmentVariable("CHVD_PICK_FAILS") == "1"   // AR59 proof: an error inside a page's click
            ? throw new InvalidOperationException("Preview: the picker failed (CHVD_PICK_FAILS).")
            : Task.FromResult<IReadOnlyList<string>>(new[] { Fixtures.Document($"opened-{Interlocked.Increment(ref _n)}.pdf", 3) });

    public Task<string?> PickSavePdfAsync(string suggestedName, CancellationToken ct = default) =>
        Task.FromResult<string?>(Environment.GetEnvironmentVariable("CHVD_PICK_SAVE_DIR") is { Length: > 0 } dir
            ? Path.Combine(dir, suggestedName)   // PS13 proof: Save pressed on the suggestion, in the folder given
            : Path.Combine(Fixtures.Folder, "saved-" + suggestedName));

    public Task<string?> PickSaveSessionAsync(string suggestedName, CancellationToken ct = default) =>
        Task.FromResult<string?>(Path.Combine(Fixtures.Folder, suggestedName));

    public Task<string?> PickOpenSessionAsync(CancellationToken ct = default) => Task.FromResult<string?>(null);

    public Task<string?> PickSaveImageAsync(string suggestedName, CancellationToken ct = default) =>
        Task.FromResult<string?>(Path.Combine(Fixtures.Folder, suggestedName));

    public Task<string?> PickFolderAsync(CancellationToken ct = default) => Task.FromResult<string?>(Fixtures.Folder);

    // CHVD_IMAGE / CHVD_PFX: the picture and certificate the pickers "choose" (D-228 proofs). Unset: nothing chosen.
    public Task<IReadOnlyList<string>> PickImagesAsync(CancellationToken ct = default) =>
        Task.FromResult<IReadOnlyList<string>>(Environment.GetEnvironmentVariable("CHVD_IMAGE") is { Length: > 0 } img ? [img] : Array.Empty<string>());

    public Task<string?> PickCertificateAsync(CancellationToken ct = default) =>
        Task.FromResult<string?>(Environment.GetEnvironmentVariable("CHVD_PFX") is { Length: > 0 } pfx ? pfx : "");
}

public sealed class NoClipboard : IImageClipboard, IClipboard
{
    public bool CanCopyText => true;

    public bool CanCopyImage => true;

    public Task SetTextAsync(string text, CancellationToken ct = default) => Task.CompletedTask;

    public Task SetImageAsync(byte[] pngBytes, CancellationToken ct = default) => Task.CompletedTask;
}

/// <summary>Fixture PDFs authored in code with chuvadi-pdf (no binary files), like the Reader tests.</summary>
public static class Fixtures
{
    public static readonly string Folder = Directory.CreateTempSubdirectory("chvd-mobile-preview-").FullName;

    public static string Document(string name, int pages) => Document(Folder, name, pages);

    public static string Document(string folder, string name, int pages)
    {
        Directory.CreateDirectory(folder);
        var b = PdfDocumentBuilder.Create();
        var widths = new[] { 1.0, .96, 1.0, .88, 1.0, .72, 1.0, .94, 1.0, .60, 1.0, .90, 1.0, .80 };
        for (var p = 1; p <= pages; p++)
        {
            const double w = 595, h = 842;
            var pb = b.AddPage(new PageSize(w, h));
            pb.DrawRectangle(0, 0, w, h, Color.FromHex("#FFFFFF"), Color.FromHex("#FFFFFF"), 0);
            pb.DrawText(p == 1 ? "Discharge summary" : $"Page {p}", 60, 90, "Helvetica-Bold", 22, Color.FromHex("#1A1310"));
            var y = h - 140;
            for (var i = 0; i < widths.Length * 2; i++)
            {
                var lw = (w - 120) * widths[i % widths.Length];
                pb.DrawRectangle(60, y, lw, 6, Color.FromHex("#EBE8E2"), Color.FromHex("#EBE8E2"), 0);
                y -= 22;
            }

            if (p == 3)
            {
                // One word near the foot of page 3, for the Find check (Android Test AT-09).
                pb.DrawText("zephyrine", 60, h - 70, "Helvetica", 12, Color.FromHex("#1A1310"));
            }
        }

        var path = Path.Combine(folder, name);
        File.WriteAllBytes(path, b.ToByteArray());
        return path;
    }
}

/// <summary>Preview stand-in for a host's own notices (Android ships the .NET runtime's).</summary>
public sealed class PreviewHostNotices : IHostNotices
{
    public string? Title => ".NET runtime";

    public string ReadText() => "PREVIEW: a host's own third-party notices appear here (Android: the .NET runtime and .NET for Android notices).";
}

/// <summary>Preview stand-in for the Web host's drop handling (D-89 A): stores each dropped file in a temp
/// folder and opens it through the kit's router, as the Web host does with its working copies.</summary>
public sealed class PreviewDroppedFiles(ChuvadiReader.Hosting.IncomingFiles incoming) : IDroppedFiles
{
    private static readonly string Folder = Path.Combine(Path.GetTempPath(), "chvd-preview-drops");

    public bool IsAvailable => true;

    public long MaxFileBytes => 50L * 1024 * 1024;

    public async Task<IReadOnlyList<string>> ReceiveAsync(IReadOnlyList<DroppedFile> files, CancellationToken ct = default)
    {
        Directory.CreateDirectory(Folder);
        var failures = new List<string>();
        var stored = new List<string>();
        foreach (var f in files)
        {
            if (!ChuvadiReader.Core.Documents.DocumentFormatExtensions.IsOpenable(f.Name))
            {
                failures.Add($"Couldn't upload {f.Name}: Chuvadi doesn't open this kind of file.");
                continue;
            }

            var path = Path.Combine(Folder, Guid.NewGuid().ToString("N")[..8] + "-" + Path.GetFileName(f.Name));
            await using (var source = f.OpenRead(ct))
            await using (var target = File.Create(path))
            {
                await source.CopyToAsync(target, ct);
            }

            stored.Add(path);
        }

        incoming.Receive(stored);
        return failures;
    }
}

/// <summary>TESTING ONLY (W-01): counts the window calls the top bar makes, so a browser test can check where a
/// press moves the window. GET /__preview/window-log returns the counts.</summary>
public sealed class PreviewWindowControls : ChuvadiReader.Core.Window.IWindowControls
{
    public int Drags;
    public int Maximizes;

    public bool IsMaximized { get; private set; }

    public event Action? StateChanged;

    public void Minimize()
    {
    }

    public void ToggleMaximize()
    {
        Interlocked.Increment(ref Maximizes);
        IsMaximized = !IsMaximized;
        StateChanged?.Invoke();
    }

    public void Close()
    {
    }

    public void BeginDrag() => Interlocked.Increment(ref Drags);
}

/// <summary>D-234 / AT-44 proof: Back as the Android host raises it — the Ui's Back handlers first (a question, the
/// Find bar, a sheet, a card), then Home, then "leave". POST /__preview/back says which took it.</summary>
public sealed class PreviewLifecycle : ChuvadiReader.Platform.IAppLifecycle
{
    public event Func<Task>? Suspending { add { } remove { } }

    public event Action? Resumed { add { } remove { } }

    public event Func<bool>? BackRequested;

    public event Func<bool>? HomeRequested;

    public int BackCount => BackRequested?.GetInvocationList().Length ?? 0;

    public int HomeCount => HomeRequested?.GetInvocationList().Length ?? 0;

    public string Back()
    {
        if (BackRequested?.GetInvocationList().Cast<Func<bool>>().Any(h => h()) == true) return "back";
        if (HomeRequested?.GetInvocationList().Cast<Func<bool>>().Any(h => h()) == true) return "home";
        return "leave";
    }
}
