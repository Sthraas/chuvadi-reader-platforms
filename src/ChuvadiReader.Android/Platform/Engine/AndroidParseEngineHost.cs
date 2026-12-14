using System.Collections.Concurrent;
using ChuvadiReader.Platform;
using global::Android.App;
using global::Android.Content;
using global::Android.OS;
using AProcess = global::Android.OS.Process;

namespace ChuvadiReader.Android.Platform.Engine;

/// <summary>
/// D-202 step 4 (D1, E2; D-249): the Android host's <see cref="IParseEngineHost"/>. Each start binds a fresh engine
/// service in its own process (<see cref="ViewEngineService"/>, <see cref="ToolEngine1Service"/>), hands it three pipes and returns their app ends as the
/// kit's streams; the kit does the rest (time limits, noticing a death, restarts, back-off, reopening).
/// <list type="bullet">
/// <item><b>When.</b> E2: the viewing engine starts with the first document, never with the app
/// (<see cref="EngineStartsWhen.FirstDocument"/>).</item>
/// <item><b>Memory.</b> D-221: the managed heap is capped for every process of the app (Mono reads one setting per app,
/// see the csproj), and the app ends an engine whose whole resident size passes the stop: 768 MB, or 512 MB on a
/// low-memory phone. The stop is the runtime's "Out of memory" line to the kit, so the bar says "it needed too much
/// memory".</item>
/// <item><b>Death.</b> When an engine dies its pipe ends close, so the kit's read fails at once; Binder's death notice
/// completes <see cref="IEngineProcess.Exited"/>.</item>
/// <item><b>Files.</b> The engine is the app's own user (not an isolated process, D-198 note A), so it opens the working
/// copies by path as the desktop engine does.</item>
/// </list>
/// </summary>
public sealed class AndroidParseEngineHost : IParseEngineHost
{
    /// <summary>D-221: the managed-heap cap the csproj gives Mono (<c>MONO_GC_PARAMS=max-heap-size</c>), in bytes.</summary>
    public const long HeapCapBytes = 512L << 20;

    /// <summary>D-221: the whole-process stop on most phones, and on low-memory phones (3 GB or less, or the low-RAM flag).</summary>
    public const long StopBytes = 768L << 20, LowMemoryStopBytes = 512L << 20;

    /// <summary>How often the app reads an engine's resident size.</summary>
    public static readonly TimeSpan WatchEvery = TimeSpan.FromMilliseconds(100);

    private static readonly Type[] ToolSlots = [typeof(ToolEngine1Service), typeof(ToolEngine2Service)];
    private readonly SemaphoreSlim _tools = new(ToolSlots.Length, ToolSlots.Length);
    private readonly ConcurrentDictionary<Type, bool> _toolBusy = new();
    private readonly object _viewGate = new();
    private Running? _view;

    public AndroidParseEngineHost()
    {
        var stop = IsLowMemoryPhone() ? LowMemoryStopBytes : StopBytes;
        Profile = new EngineProfile(new EngineStart(HeapCapBytes, stop), EngineStartsWhen.FirstDocument);
    }

    /// <summary>Always: the engine is part of the app.</summary>
    public bool HasEngine => true;

    public EngineProfile Profile { get; }

    /// <summary>Test builds only: the engines honour the testing requests (crash, allocate, spin, depth).</summary>
    public bool Tests { get; init; }

    /// <summary>The engines started so far (the device checks read it in the log).</summary>
    public int Starts { get; private set; }

    public async Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default)
    {
        var tool = start.Purpose != "view";
        Type service;
        if (tool)
        {
            await _tools.WaitAsync(ct).ConfigureAwait(false);
            service = ToolSlots.First(t => _toolBusy.TryAdd(t, true));
        }
        else
        {
            service = typeof(ViewEngineService);
            // One viewing engine at a time: the one before is ended (the kit only starts another after a death or
            // a stop), and its process must be gone, or the bind would reach it.
            Running? before;
            lock (_viewGate) before = _view;
            if (before is not null) await before.EndAndWaitAsync().ConfigureAwait(false);
        }

        try
        {
            var running = await BindAsync(service, start, ct).ConfigureAwait(false);
            if (tool)
            {
                _ = running.Exited.ContinueWith(_ =>
                {
                    _toolBusy.TryRemove(service, out var _);
                    _tools.Release();
                }, TaskScheduler.Default);
            }
            else
            {
                lock (_viewGate) _view = running;
            }

            Starts++;
            return running;
        }
        catch
        {
            if (tool)
            {
                _toolBusy.TryRemove(service, out var _);
                _tools.Release();
            }

            throw;
        }
    }

    private async Task<Running> BindAsync(Type service, EngineStart start, CancellationToken ct)
    {
        var context = global::Android.App.Application.Context;
        var connection = new Connection();
        var t0 = SystemClock.ElapsedRealtime();
        if (!context.BindService(new Intent(context, service), connection, Bind.AutoCreate))
        {
            throw new InvalidOperationException("The reader's engine didn't start.");
        }

        IBinder binder;
        try
        {
            binder = await connection.Connected.Task.WaitAsync(TimeSpan.FromSeconds(30), ct).ConfigureAwait(false);
        }
        catch
        {
            Unbind(connection);
            throw;
        }

        // Three pipes; the engine's ends go over Binder (which duplicates them into the engine), and the app closes its
        // copies at once, so the engine's death closes them for good and the kit's read ends there.
        var requests = ParcelFileDescriptor.CreatePipe()!;
        var answers = ParcelFileDescriptor.CreatePipe()!;
        var lastWords = ParcelFileDescriptor.CreatePipe()!;
        int pid;
        using (var data = Parcel.Obtain())
        using (var reply = Parcel.Obtain())
        {
            requests[0].WriteToParcel(data, 0);
            answers[1].WriteToParcel(data, 0);
            lastWords[1].WriteToParcel(data, 0);
            data.WriteInt(Tests ? 1 : 0);
            try
            {
                binder.Transact(EngineBinder.Start, data, reply, 0);
                pid = reply.ReadInt();
            }
            finally
            {
                requests[0].Close();
                answers[1].Close();
                lastWords[1].Close();
            }
        }

        if (pid <= 0)
        {
            requests[1].Close();
            answers[0].Close();
            lastWords[0].Close();
            Unbind(connection);
            throw new InvalidOperationException("The reader's engine didn't start.");
        }

        global::Android.Util.Log.Info("Chuvadi", $"Engine {start.Purpose} started: pid {pid}, {SystemClock.ElapsedRealtime() - t0} ms after the bind");
        return new Running(connection, binder, pid, Plain(requests[1], FileAccess.Write), Plain(answers[0], FileAccess.Read),
                           Plain(lastWords[0], FileAccess.Read), start.HardLimitBytes);
    }

    /// <summary>Test builds only: asks the viewing engine to fill <paramref name="mb"/> MB outside its heap (the proof of
    /// the whole-process stop). Returns when it has, or when the engine was ended doing it.</summary>
    internal void TestFillNative(int mb)
    {
        Running? view;
        lock (_viewGate) view = _view;
        if (!EngineProof.Allowed || view is null) return;
        using var data = Parcel.Obtain();
        using var reply = Parcel.Obtain();
        data.WriteInt(mb);
        try
        {
            view.Binder.Transact(EngineBinder.TestFillNative, data, reply, 0);
        }
        catch (Exception ex) when (ex is RemoteException or Java.Lang.Exception)
        {
            // ended while filling: the point of the proof
        }
    }

    private static FileStream Plain(ParcelFileDescriptor pfd, FileAccess access) =>
        new(new Microsoft.Win32.SafeHandles.SafeFileHandle((IntPtr)pfd.DetachFd(), ownsHandle: true), access, bufferSize: 0);

    private static void Unbind(Connection connection)
    {
        try
        {
            global::Android.App.Application.Context.UnbindService(connection);
        }
        catch (Java.Lang.IllegalArgumentException)
        {
            // not bound any more
        }
    }

    /// <summary>D-221's low-memory phones: 3 GB or less, or Android's own low-RAM flag.</summary>
    public static bool IsLowMemoryPhone()
    {
        var am = (ActivityManager?)global::Android.App.Application.Context.GetSystemService(Context.ActivityService);
        if (am is null)
        {
            return false;
        }

        var info = new ActivityManager.MemoryInfo();
        am.GetMemoryInfo(info);
        return am.IsLowRamDevice || info.TotalMem <= 3L * 1024 * 1024 * 1024;
    }

    private sealed class Connection : Java.Lang.Object, IServiceConnection, IBinderDeathRecipient
    {
        public readonly TaskCompletionSource<IBinder> Connected = new(TaskCreationOptions.RunContinuationsAsynchronously);
        public readonly TaskCompletionSource Died = new(TaskCreationOptions.RunContinuationsAsynchronously);

        public void OnServiceConnected(ComponentName? name, IBinder? service)
        {
            if (service is null)
            {
                Connected.TrySetException(new InvalidOperationException("The reader's engine didn't start."));
                return;
            }

            try
            {
                service.LinkToDeath(this, 0);
            }
            catch (RemoteException)
            {
                Died.TrySetResult();   // gone already
            }

            Connected.TrySetResult(service);
        }

        public void OnServiceDisconnected(ComponentName? name) => Died.TrySetResult();

        public void OnNullBinding(ComponentName? name) =>
            Connected.TrySetException(new InvalidOperationException("The reader's engine didn't start."));

        public void BinderDied() => Died.TrySetResult();
    }

    /// <summary>One engine process, as the kit sees it.</summary>
    private sealed class Running : IEngineProcess
    {
        private readonly Connection _connection;
        private readonly LineQueue _errors = new();
        private readonly long _stopBytes;
        private int _ended;

        public Running(Connection connection, IBinder binder, int pid, Stream input, Stream output, Stream lastWords, long stopBytes)
        {
            _connection = connection;
            Binder = binder;
            Pid = pid;
            Input = input;
            Output = output;
            _stopBytes = stopBytes;
            Exited = connection.Died.Task;
            _ = Exited.ContinueWith(_ => End(kill: false), TaskScheduler.Default);
            new Thread(() => ForwardLastWords(lastWords)) { IsBackground = true, Name = "engine last words" }.Start();
            if (stopBytes > 0)
            {
                new Thread(Watch) { IsBackground = true, Name = "engine memory" }.Start();
            }
        }

        public int Pid { get; }

        public IBinder Binder { get; }

        public Stream Input { get; }

        public Stream Output { get; }

        public TextReader Errors => _errors;

        public Task Exited { get; }

        public void Kill() => End(kill: true);

        public void Dispose() => End(kill: true);

        /// <summary>Ends this engine and waits (up to 3 s) until Android has seen its process go.</summary>
        public async Task EndAndWaitAsync()
        {
            End(kill: true);
            await Task.WhenAny(Exited, Task.Delay(TimeSpan.FromSeconds(3))).ConfigureAwait(false);
        }

        private void End(bool kill)
        {
            if (Interlocked.Exchange(ref _ended, 1) == 1)
            {
                return;
            }

            // Unbind first, so Android doesn't restart the service in a new process for a binding still held.
            Unbind(_connection);
            if (kill)
            {
                AProcess.KillProcess(Pid);   // the app's own process (same user): allowed
            }

            foreach (var s in new[] { Input, Output })
            {
                try
                {
                    s.Dispose();
                }
                catch (IOException)
                {
                    // already broken
                }
            }

            if (kill)
            {
                _errors.Complete();   // a death completes it when the last words have been read
            }
        }

        private void ForwardLastWords(Stream lastWords)
        {
            try
            {
                using var reader = new StreamReader(lastWords);
                while (reader.ReadLine() is { } line)
                {
                    _errors.Add(line);
                }
            }
            catch (IOException)
            {
                // the engine is gone
            }
            finally
            {
                _errors.Complete();
            }
        }

        /// <summary>D-221's stop: the whole engine (managed heap, native memory, the runtime itself) past the limit is
        /// ended, and the kit is told in the runtime's own words, so the reason reads "memory".</summary>
        private void Watch()
        {
            while (Volatile.Read(ref _ended) == 0)
            {
                var rss = EngineProcess.ResidentBytes(Pid);
                if (rss < 0)
                {
                    return;
                }

                if (rss > _stopBytes)
                {
                    global::Android.Util.Log.Warn("Chuvadi", $"Engine pid {Pid} used {rss >> 20} MB, past the stop at {_stopBytes >> 20} MB: ended");
                    _errors.Add($"Out of memory: the engine used {rss >> 20} MB (stop at {_stopBytes >> 20} MB)");
                    return;
                }

                Thread.Sleep(WatchEvery);
            }
        }
    }

    /// <summary>A <see cref="TextReader"/> fed by lines from two places (the engine's last words and the app's memory
    /// watch); <see cref="ReadLine"/> blocks until a line comes or the engine has ended.</summary>
    private sealed class LineQueue : TextReader
    {
        private readonly BlockingCollection<string> _lines = new();

        public void Add(string line)
        {
            try
            {
                _lines.Add(line);
            }
            catch (InvalidOperationException)
            {
                // ended
            }
        }

        public void Complete() => _lines.CompleteAdding();

        public override string? ReadLine()
        {
            try
            {
                return _lines.Take();
            }
            catch (InvalidOperationException)
            {
                return null;   // ended and drained
            }
        }

        public override int Peek() => -1;

        public override int Read() => -1;
    }
}
