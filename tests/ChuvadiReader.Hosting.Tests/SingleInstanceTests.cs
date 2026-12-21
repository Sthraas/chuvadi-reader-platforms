using ChuvadiReader.Core.Lifecycle;
using ChuvadiReader.Core.Reader;
using ChuvadiReader.Hosting;
using ChuvadiReader.Hosting.Desktop;
using ChuvadiReader.Platform;
using Xunit;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>Single instance (W-A / L-A / F-1). Runs the real mutex/pipe path on Windows runners and the
/// real lock-file/socket path on Linux and macOS runners, within one process.</summary>
// Linux finding 6: not beside the engine tests, whose real engines (crash and memory cases included) can push the
// hand-over's answer past its wait on a 2-core runner. The app's own wait isn't in question: nothing runs beside it at start.
[Collection("Engine")]
public sealed class SingleInstanceTests : IDisposable
{
    private readonly string _app = "Chuvadi.Test." + Guid.NewGuid().ToString("N")[..8];
    private readonly string _dir = Path.Combine(Path.GetTempPath(), "chvd-si-" + Guid.NewGuid().ToString("N"));
    private readonly List<IDisposable> _owned = new();

    public SingleInstanceTests() => Directory.CreateDirectory(_dir);

    public void Dispose()
    {
        foreach (var d in _owned) d.Dispose();
        try { Directory.Delete(_dir, true); } catch (IOException) { }
    }

    private DesktopSingleInstance Claim(params string[] args)
    {
        var i = DesktopSingleInstance.Claim(args, _app);
        _owned.Add(i);
        return i;
    }

    private string Pdf(string name)
    {
        var p = Path.Combine(_dir, name);
        File.WriteAllText(p, "%PDF-1.7");
        return p;
    }

    private static bool RunNow(Action a, TimeSpan _) { a(); return true; }

    [Fact]
    public void A_stalled_launch_doesnt_stop_the_running_copy_listening()
    {
        // NEW-1 (D-240 2): a launch that connects, sends half a message and goes quiet used to end the listener for good
        // (its 2 s read time-out was taken for the app closing); every later launch then opened its own window.
        var lines = new List<string>();
        var primary = DesktopSingleInstance.Claim([], _app, log: l => { lock (lines) lines.Add(l); });
        _owned.Add(primary);
        var received = new List<string>();
        primary.FilesReceived += f => received.AddRange(f);
        primary.StartListening(RunNow);
        Thread.Sleep(200);

        using (var stalled = Stall())
        {
            Thread.Sleep(2600);   // past the listener's 2 s read
        }

        var a = Pdf("after-stall.pdf");
        var next = Claim(a);
        Assert.Equal(InstanceRole.HandedOver, next.Role);
        Assert.Equal([a], received);
        lock (lines) Assert.Contains(lines, l => l.StartsWith("Chuvadi hand-over: a launch's hand-over failed", StringComparison.Ordinal));
    }

    [Fact]
    public void A_hand_over_that_fails_in_the_running_copy_doesnt_stop_it_listening()
    {
        var primary = Claim();
        var fail = true;
        var received = new List<string>();
        primary.FilesReceived += f => received.AddRange(f);
        primary.StartListening((act, _) => { if (fail) { fail = false; throw new InvalidOperationException("the window is busy"); } act(); return true; });
        Thread.Sleep(200);

        Assert.Equal(InstanceRole.Standalone, Claim(Pdf("first.pdf")).Role);   // that one opens its own window, as before
        var b = Pdf("second.pdf");
        Assert.Equal(InstanceRole.HandedOver, Claim(b).Role);   // and the listener is still there for the next
        Assert.Equal([b], received);
    }

    [Fact]
    public void Each_launch_writes_one_line()
    {
        var lines = new List<string>();
        void Log(string l) { lock (lines) lines.Add(l); }
        var primary = DesktopSingleInstance.Claim([], _app, log: Log);
        _owned.Add(primary);
        primary.StartListening(RunNow);
        var two = new[] { Pdf("x.pdf"), Pdf("y.pdf") };
        var second = DesktopSingleInstance.Claim(two, _app, log: Log);
        _owned.Add(second);
        Assert.Equal(InstanceRole.HandedOver, second.Role);
        Assert.StartsWith("Chuvadi launch: handed over 2 files to the running copy in ", second.LaunchLine, StringComparison.Ordinal);
        Assert.StartsWith("Chuvadi launch: the running copy (0 files, ", primary.LaunchLine, StringComparison.Ordinal);
        SpinWait.SpinUntil(() => { lock (lines) return lines.Count >= 2; }, TimeSpan.FromSeconds(5));
        lock (lines)
        {
            Assert.Equal(2, lines.Count);   // one each: the first launch's written off its start-up path
            Assert.Contains(primary.LaunchLine, lines);
            Assert.Contains(second.LaunchLine, lines);
        }
    }

    /// <summary>A launch that connects and sends the start of a hand-over, then nothing.</summary>
    private IDisposable Stall()
    {
        var name = InstanceName.For(_app);
        Stream stream;
        if (OperatingSystem.IsWindows())
        {
            var pipe = new System.IO.Pipes.NamedPipeClientStream(".", name.PipeName, System.IO.Pipes.PipeDirection.InOut,
                System.IO.Pipes.PipeOptions.Asynchronous | System.IO.Pipes.PipeOptions.CurrentUserOnly);
            pipe.Connect(3000);
            stream = pipe;
        }
        else
        {
            var socket = new System.Net.Sockets.Socket(System.Net.Sockets.AddressFamily.Unix, System.Net.Sockets.SocketType.Stream, System.Net.Sockets.ProtocolType.Unspecified);
            socket.Connect(new System.Net.Sockets.UnixDomainSocketEndPoint(name.SocketPath));
            stream = new System.Net.Sockets.NetworkStream(socket, ownsSocket: true);
        }

        stream.Write([InstanceChannel.Version, 1, 0]);   // the version and half the count
        stream.Flush();
        return stream;
    }

    [Fact]
    public async Task Second_launch_hands_its_files_to_the_running_copy()
    {
        var primary = Claim();
        Assert.Equal(InstanceRole.Primary, primary.Role);
        var got = new TaskCompletionSource<IReadOnlyList<string>>();
        primary.FilesReceived += f => got.TrySetResult(f);
        primary.StartListening(RunNow);

        var a = Pdf("a.pdf");
        var b = Pdf("b.pdf");
        var second = Claim(a, b);

        Assert.Equal(InstanceRole.HandedOver, second.Role);
        Assert.Equal([a, b], await got.Task.WaitAsync(TimeSpan.FromSeconds(5)));
    }

    [Fact]
    public async Task A_launch_while_the_running_copy_is_still_starting_waits_for_it()
    {
        var primary = Claim();
        var got = new TaskCompletionSource<IReadOnlyList<string>>();
        primary.FilesReceived += f => got.TrySetResult(f);
        var a = Pdf("a.pdf");

        var second = Task.Run(() => Claim(a));
        await Task.Delay(500); // primary "paints" late
        primary.StartListening(RunNow);

        Assert.Equal(InstanceRole.HandedOver, (await second).Role);
        Assert.Equal([a], await got.Task.WaitAsync(TimeSpan.FromSeconds(5)));
    }

    [Fact]
    public void A_frozen_running_copy_lets_the_new_launch_open_its_own_window_and_never_takes_the_file()
    {
        var primary = Claim();
        var received = 0;
        primary.FilesReceived += _ => received++;
        primary.StartListening((_, wait) => { Thread.Sleep(wait); return false; }); // UI thread stuck

        var started = DateTime.UtcNow;
        var second = Claim(Pdf("a.pdf"));

        Assert.Equal(InstanceRole.Standalone, second.Role);
        Assert.InRange(DateTime.UtcNow - started, TimeSpan.FromSeconds(4.9), TimeSpan.FromSeconds(8));   // NEW-1 (D-240): 5–6 s
        Thread.Sleep(300);
        Assert.Equal(0, received);
    }

    [Fact]
    public void After_the_running_copy_ends_the_next_launch_is_the_running_copy()
    {
        var first = Claim();
        first.StartListening(RunNow);
        first.Dispose();

        Assert.Equal(InstanceRole.Primary, Claim().Role);
    }

    [Fact]
    public void No_running_copy_at_all_means_primary_without_waiting()
    {
        var started = DateTime.UtcNow;
        Assert.Equal(InstanceRole.Primary, Claim(Pdf("a.pdf")).Role);
        Assert.True(DateTime.UtcNow - started < TimeSpan.FromSeconds(1));
    }

    [Fact]
    public async Task The_background_claim_gives_the_same_answer()
    {
        var first = await DesktopSingleInstance.ClaimAsync([], _app);
        _owned.Add(first);
        first.StartListening(RunNow);
        var second = await DesktopSingleInstance.ClaimAsync([Pdf("a.pdf")], _app);
        _owned.Add(second);
        Assert.Equal((InstanceRole.Primary, InstanceRole.HandedOver), (first.Role, second.Role));
    }

    [Theory]
    [InlineData(new byte[] { 2, 0, 0, 0, 0 })]                 // unknown version
    [InlineData(new byte[] { 1, 65, 0, 0, 0 })]                // 65 files > 64
    [InlineData(new byte[] { 1, 1, 0, 0, 0, 255, 255, 0, 0 })] // a path longer than allowed
    [InlineData(new byte[] { 1, 1, 0, 0, 0, 3, 0, 0, 0, (byte)'a', (byte)'.', (byte)'b' })] // not a full path
    [InlineData(new byte[] { 1, 2, 0, 0 })]                    // truncated
    [InlineData(new byte[] { 1, 0, 0, 0, 0 })]                 // no token length
    public async Task Malformed_hand_overs_are_refused(byte[] message) =>
        Assert.Null(await InstanceChannel.DecodeAsync(new MemoryStream(message), CancellationToken.None));

    [Fact]
    public async Task Message_round_trips()
    {
        string[] files = [Path.Combine(_dir, "a b.pdf"), Path.Combine(_dir, "தமிழ்.pdf")];
        var back = await InstanceChannel.DecodeAsync(new MemoryStream(InstanceChannel.Encode(files, "token-123")), CancellationToken.None);
        Assert.Equal(files, back!.Files);
        Assert.Equal("token-123", back.ActivationToken);
        Assert.Null((await InstanceChannel.DecodeAsync(new MemoryStream(InstanceChannel.Encode(files, null)), CancellationToken.None))!.ActivationToken);
    }

    // ── router ──────────────────────────────────────────────────────────────

    private sealed class Instance : IAppInstance
    {
        public event Action<IReadOnlyList<string>>? FilesReceived;

        public void Raise(params string[] files) => FilesReceived?.Invoke(files);
    }

    [Fact]
    public void Router_asks_for_each_file_at_once_in_order_without_waiting_for_the_first_render()
    {
        // D-164: the open is requested as the file arrives; the shell starts on the Reader and it loads meanwhile.
        var ready = new AppReadySignal();
        var open = new OpenDocumentService();
        var instance = new Instance();
        var router = new IncomingFiles(new BenchDropService(), open, ready, instance);
        var delivered = 0;
        router.Delivered += () => delivered++;
        var a = Pdf("a.pdf");
        var b = Pdf("b.docx");

        router.Receive([a, Path.Combine(_dir, "missing.pdf"), Pdf("notes.exe")]);
        instance.Raise(b);
        Assert.Equal(a, open.PendingPath);   // waiting already, before the first render
        Assert.Equal(0, delivered);          // the window comes forward once there is one

        ready.SignalReady();
        Assert.Equal(1, delivered);
        Assert.True(open.TryTake(out var first));
        Assert.True(open.TryTake(out var second));
        Assert.False(open.TryTake(out _));   // asked for once each, not again at the first render
        Assert.Equal((a, b), (first.Path, second.Path));
    }

    [Fact]
    public void A_launch_without_a_file_brings_nothing_forward_at_the_first_render()
    {
        var ready = new AppReadySignal();
        var router = new IncomingFiles(new BenchDropService(), new OpenDocumentService(), ready, new Instance());
        var delivered = 0;
        router.Delivered += () => delivered++;
        router.Receive([]);
        ready.SignalReady();
        Assert.Equal(0, delivered);
    }

    [Fact]
    public void The_shell_starts_on_the_Reader_when_a_file_is_waiting()
    {
        var layout = File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "UiSources", "Layout", "MainLayout.razor"));
        Assert.Matches(@"OpenDoc\.Requested \+= OnOpenRequested;[\s\S]{0,600}if \(OpenDoc\.PendingPath is not null\)\s*\{\s*OnOpenRequested\(\);", layout);
    }

    [Fact]
    public void Router_sends_files_to_the_Bench_when_it_is_open_and_brings_the_window_forward()
    {
        var ready = new AppReadySignal();
        ready.SignalReady();
        var bench = new BenchDropService();
        bench.SetBenchActive(true);
        IReadOnlyList<string>? dropped = null;
        bench.FilesDropped += f => dropped = f;
        var router = new IncomingFiles(bench, new OpenDocumentService(), ready, new Instance());
        var delivered = 0;
        router.Delivered += () => delivered++;
        var a = Pdf("a.pdf");

        router.Receive([a]);
        router.Receive([]); // a launch with no file: just come forward

        Assert.Equal([a], dropped);
        Assert.Equal(2, delivered);
    }

    [Fact]
    public void A_file_opened_with_Chuvadi_opens_as_a_document_even_on_Arrange_and_a_drop_still_goes_to_the_shelf()
    {
        // AT-46 (D-240 4): Open with, Share, a launch with files, a second launch's hand-over: always a Reader tab.
        var ready = new AppReadySignal();
        ready.SignalReady();
        var bench = new BenchDropService();
        bench.SetBenchActive(true);   // Arrange is showing
        var shelf = new List<string>();
        bench.FilesDropped += f => shelf.AddRange(f);
        var open = new OpenDocumentService();
        var opened = new List<string>();
        open.Requested += () => { while (open.TryTake(out var p)) opened.Add(p.Path); };
        var instance = new Instance();
        var router = new IncomingFiles(bench, open, ready, instance);
        string pdf = Pdf("asked.pdf"), text = Pdf("notes.txt"), dropped = Pdf("dropped.pdf"), handed = Pdf("handed.pdf");

        router.Receive([pdf, text], IncomingWay.Opened);
        router.Receive([dropped]);   // a drop on Arrange (the default)
        instance.Raise(handed);   // another launch's files

        Assert.Equal([pdf, text, handed], opened);   // the .txt too: no "Only PDF files can be added to the shelf"
        Assert.Equal([dropped], shelf);
    }
}
