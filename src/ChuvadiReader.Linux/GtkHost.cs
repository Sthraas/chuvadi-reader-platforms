using System.Collections.Concurrent;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.Json;

namespace ChuvadiReader.Linux;

/// <summary>
/// Owns the native callbacks and the GTK main thread. Blazor itself runs on its own
/// synchronization context (<c>Dispatcher.CreateDefault()</c>), so heavy rendering never
/// blocks the window; anything that touches GTK is posted here with <see cref="Post"/>
/// or <see cref="InvokeAsync{T}"/>.
/// </summary>
internal static unsafe class GtkHost
{
    private static readonly ConcurrentQueue<Action> Queue = new();
    private static int _mainThreadId;
    private static LinuxWebViewManager? _manager;

    public static event Action<bool>? MaximizedChanged;

    public static event Action<string[]>? FilesDropped;

    /// <summary>The desktop's window-button layout changed (D-101).</summary>
    public static event Action<string>? ButtonLayoutChanged;

#if CHUVADI_UITEST
    /// <summary>UI test build only: the same event the window's GTK drop target raises.</summary>
    internal static void SimulateDrop(string[] paths) => FilesDropped?.Invoke(paths);

    /// <summary>UI test build only: the event the desktop's "about to sign out" raises, for a desktop that
    /// holds a sign-out but sends no such notice (the GNOME session manager without a portal).</summary>
    internal static void SimulateSessionEnding() => SessionEnding?.Invoke();
#endif

    /// <summary>BUG-25: the page's web process answers again (true) or stopped answering (false).</summary>
    public static event Action<bool>? WebResponsive;

    /// <summary>BUG-25: a button on the recovery panel: "reopen", "wait" or "close".</summary>
    public static event Action<string>? RecoveryAnswer;

    /// <summary>BUG-25: the answer to <see cref="AskAsync"/>'s question: the button's index, -1 when dismissed.</summary>
    private static TaskCompletionSource<int>? _asked;

    /// <summary>For the UI tests: a native question is on screen, waiting for its answer.</summary>
    public static bool AskPending => _asked is not null;

    /// <summary>A native question (when the page can't ask). Main thread. The answer is the button's index; the last
    /// button, Escape or closing the question all give the last index's meaning (cancel).</summary>
    public static Task<int> AskAsync(string title, string detail, string b0, string? b1 = null, string? b2 = null)
    {
        _asked?.TrySetResult(-1);
        _asked = new TaskCompletionSource<int>(TaskCreationOptions.RunContinuationsAsynchronously);
        var task = _asked.Task;
        Native.Ask(title, detail, b0, b1, b2);
        return task;
    }

    /// <summary>AR59: the page's web process stopped ("crashed", "memory" or "api").</summary>
    public static event Action<string>? WebProcessGone;

    public static event Action<string>? ExternalLinkRequested;

    public static event Action? FirstPaint;

    public static event Action? CloseRequested;

    /// <summary>The desktop is about to sign out or shut down and waits a moment for the app (D-194). Main thread.</summary>
    public static event Action? SessionEnding;

    /// <summary>Token, then the chosen paths (empty when cancelled).</summary>
    public static event Action<int, string[]>? DialogResult;

    /// <summary>Print dialog answer: token, then key=value lines (empty when cancelled).</summary>
    public static event Action<int, string[]>? PrintResult;

    /// <summary>UI test builds only: token, then the script result (JSON, or "!error").</summary>
    public static event Action<int, string>? JsResult;

    public static bool IsMainThread => Environment.CurrentManagedThreadId == _mainThreadId;

    /// <summary>Initialises GTK on the calling thread, which becomes the GTK main thread.
    /// Returns false when there is no display.</summary>
    public static bool Init()
    {
        _mainThreadId = Environment.CurrentManagedThreadId;
        return Native.Init(&OnScheme, &OnMessage, &OnWake, &OnWindowEvent) != 0;
    }

    public static void Attach(LinuxWebViewManager manager) => _manager = manager;

    /// <summary>
    /// Runs <paramref name="action"/> on the GTK main thread and waits up to <paramref name="wait"/> for it to
    /// start. If it hasn't started by then (the UI is stuck), it is cancelled so it never runs late, and the
    /// result is false — the kit's single-instance rule F-1 (DesktopSingleInstance.StartListening).
    /// </summary>
    public static bool RunOnMain(Action action, TimeSpan wait)
    {
        if (IsMainThread)
        {
            action();
            return true;
        }

        var state = 0; // 0 waiting, 1 started, 2 cancelled
        var done = new ManualResetEventSlim();
        Post(() =>
        {
            if (Interlocked.CompareExchange(ref state, 1, 0) != 0)
            {
                return;
            }

            try
            {
                action();
            }
            finally
            {
                done.Set();
            }
        });

        if (done.Wait(wait))
        {
            return true;
        }

        if (Interlocked.CompareExchange(ref state, 2, 0) == 0)
        {
            return false;
        }

        done.Wait(); // it started in time: let it finish
        return true;
    }

    /// <summary>Runs <paramref name="action"/> on the GTK main thread (inline if already there).</summary>
    public static void Post(Action action)
    {
        if (IsMainThread)
        {
            action();
            return;
        }

        Queue.Enqueue(action);
        Native.Wake();
    }

    public static Task<T> InvokeAsync<T>(Func<T> func)
    {
        if (IsMainThread)
        {
            return Task.FromResult(func());
        }

        var tcs = new TaskCompletionSource<T>(TaskCreationOptions.RunContinuationsAsynchronously);
        Queue.Enqueue(() =>
        {
            try
            {
                tcs.SetResult(func());
            }
            catch (Exception ex)
            {
                tcs.SetException(ex);
            }
        });
        Native.Wake();
        return tcs.Task;
    }

    /// <summary>Thread-safe: hands a message to blazor.webview.js.</summary>
    public static void SendToPage(string message) => Native.PostMessage(JsonSerializer.Serialize(message));

    [UnmanagedCallersOnly]
    private static void OnWake()
    {
        while (Queue.TryDequeue(out var action))
        {
            try
            {
                action();
            }
            catch (Exception ex)
            {
                Program.Report(ex);
            }
        }
    }

    [UnmanagedCallersOnly]
    private static void OnMessage(byte* message)
    {
        try
        {
            var text = Native.Utf8(message);
            if (text is not null)
            {
                _manager?.Receive(text);
            }
        }
        catch (Exception ex)
        {
            Program.Report(ex);
        }
    }

    [UnmanagedCallersOnly]
    private static void OnScheme(nint request, byte* uri)
    {
        int status = 404;
        string contentType = "text/plain";
        string? cacheControl = null;
        byte[] body = Encoding.UTF8.GetBytes("Not found");
        try
        {
            var u = Native.Utf8(uri);
            if (u is not null && _manager is not null && _manager.TryGetAsset(u, out var s, out var type, out var bytes, out var cache))
            {
                status = s;
                contentType = type;
                body = bytes;
                cacheControl = cache;
            }
        }
        catch (Exception ex)
        {
            Program.Report(ex);
            status = 500;
            body = Encoding.UTF8.GetBytes("Internal error");
        }

        fixed (byte* p = body)
        {
            Native.SchemeRespond(request, status, contentType, p, (nuint)body.Length, cacheControl);
        }
    }

    [UnmanagedCallersOnly]
    private static void OnWindowEvent(int kind, byte* payload)
    {
        try
        {
            var text = Native.Utf8(payload);
            switch ((Native.WindowEvent)kind)
            {
                case Native.WindowEvent.MaximizedChanged:
                    MaximizedChanged?.Invoke(text == "1");
                    break;
                case Native.WindowEvent.CloseRequested:
                    CloseRequested?.Invoke();
                    break;
                case Native.WindowEvent.FilesDropped when text is not null:
                    FilesDropped?.Invoke(text.Split('\n', StringSplitOptions.RemoveEmptyEntries));
                    break;
                case Native.WindowEvent.WebResponsive:
                    WebResponsive?.Invoke(text == "1");
                    break;
                case Native.WindowEvent.Recovery when text is not null:
                    RecoveryAnswer?.Invoke(text);
                    break;
                case Native.WindowEvent.AskResult when text is not null:
                    _asked?.TrySetResult(int.TryParse(text, out var chosen) ? chosen : -1);
                    _asked = null;
                    break;
                case Native.WindowEvent.WebProcessGone:
                    WebProcessGone?.Invoke(text ?? "crashed");
                    break;
                case Native.WindowEvent.ExternalLink when text is not null:
                    ExternalLinkRequested?.Invoke(text);
                    break;
                case Native.WindowEvent.DialogResult when text is not null:
                    var lines = text.Split('\n');
                    DialogResult?.Invoke(int.Parse(lines[0], System.Globalization.CultureInfo.InvariantCulture), lines[1..]);
                    break;
                case Native.WindowEvent.PrintResult when text is not null:
                    var answer = text.Split('\n');
                    PrintResult?.Invoke(int.Parse(answer[0], System.Globalization.CultureInfo.InvariantCulture), answer[1..]);
                    break;
                case Native.WindowEvent.JsResult when text is not null:
                    var nl = text.IndexOf('\n');
                    JsResult?.Invoke(int.Parse(text.AsSpan(0, nl), System.Globalization.CultureInfo.InvariantCulture), text[(nl + 1)..]);
                    break;
                case Native.WindowEvent.ButtonLayout:
                    ButtonLayoutChanged?.Invoke(text ?? string.Empty);
                    break;
                case Native.WindowEvent.FirstPaint:
                    FirstPaint?.Invoke();
                    break;
                case Native.WindowEvent.SessionEnd:
                    SessionEnding?.Invoke();
                    break;
            }
        }
        catch (Exception ex)
        {
            Program.Report(ex);
        }
    }
}
