#pragma warning disable CA1416 // Process and pipes on Mac Catalyst: proven on the runners (D-198 §0)
using System.Collections.Concurrent;
using System.Diagnostics;
using System.IO.Pipes;
using System.Runtime.InteropServices;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Platform;

namespace ChuvadiReader.Mac.Platform;

/// <summary>
/// D-202 C1, engine step 4 on the Mac — **off unless <c>CHVD_MAC_ENGINE=1</c>** until the step is approved and Arun
/// has chosen the memory cap (DECISIONS-FOR-ARUN item 1). The engine is this app's own program started again with
/// <see cref="Switch"/>; <c>Program.Main</c> sends it to <see cref="RunEngine"/> before UIKit starts, so it has no
/// window and no Dock icon. What the runners showed (docs/mac/D-198-helper-process-on-mac.md §0) decides the shape:
/// <list type="bullet">
/// <item>The wire is a pair of inherited anonymous pipes, never the console: on Mac Catalyst a child's Console.In
/// throws and Console.Out goes to the system log.</item>
/// <item>The engine ends by itself when the app's end of the pipe closes (the app quit or crashed): Serve sees end of
/// stream.</item>
/// <item>The heap cap cannot be passed to one process: the .NET for Mac start-up code overwrites MONO_GC_PARAMS.
/// So the host watches the engine's physical footprint four times a second and ends it over the limit, saying
/// "Out of memory" on its error stream first, so the kit reports "it needed too much memory".</item>
/// <item>A stack overflow ends the engine by signal (exit 132/139) with nothing written; the kit sees the exit.</item>
/// </list>
/// </summary>
internal sealed class MacParseEngineHost : IParseEngineHost
{
    public const string Switch = "--chvd-engine";
    private static readonly object SpawnGate = new();

    /// <summary>On only when asked (CHVD_MAC_ENGINE=1), and not when CHVD_NO_ENGINE=1 asks to read in the app.</summary>
    public bool HasEngine =>
        Environment.GetEnvironmentVariable("CHVD_MAC_ENGINE") == "1"
        && Environment.GetEnvironmentVariable("CHVD_NO_ENGINE") != "1"
        && Environment.ProcessPath is { } self && File.Exists(self);

    /// <summary>Extra environment for the engine (the crash proofs set CHVD_ENGINE_TESTS).</summary>
    public Dictionary<string, string> EngineEnvironment { get; } = new(StringComparer.Ordinal);

    private static int _started;

    /// <summary>Engines started, for the smoke.</summary>
    public static int Started => _started;

    public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default)
    {
        var self = Environment.ProcessPath ?? throw new InvalidOperationException("The app's own program was not found.");
        // Spawning and dropping the parent's copy of the child's ends happen together: an engine started at the same
        // moment must not inherit another engine's ends, or that engine would never see end of stream.
        lock (SpawnGate)
        {
            var toEngine = new AnonymousPipeServerStream(PipeDirection.Out, HandleInheritability.Inheritable);
            var fromEngine = new AnonymousPipeServerStream(PipeDirection.In, HandleInheritability.Inheritable);
            var info = new ProcessStartInfo(self) { UseShellExecute = false, RedirectStandardError = true };
            info.ArgumentList.Add(Switch);
            info.ArgumentList.Add(toEngine.GetClientHandleAsString());
            info.ArgumentList.Add(fromEngine.GetClientHandleAsString());
            info.ArgumentList.Add(start.Purpose);
            foreach (var key in new[] { "CHUVADI_SMOKE", "CHUVADI_SMOKE_STEPS", "CHUVADI_SMOKE_PICK", "CHUVADI_SMOKE_ENGINE", "CHUVADI_SMOKE_ENGINEHOST" })
            {
                info.Environment.Remove(key);
            }

            info.Environment["CHVD_ENGINE_PARENT"] = Environment.ProcessId.ToString(System.Globalization.CultureInfo.InvariantCulture);
            foreach (var (k, v) in EngineEnvironment) info.Environment[k] = v;

            var process = Process.Start(info) ?? throw new InvalidOperationException("The reader's engine didn't start.");
            toEngine.DisposeLocalCopyOfClientHandle();
            fromEngine.DisposeLocalCopyOfClientHandle();
            Interlocked.Increment(ref _started);
            MacSmoke.Log($"engine-start pid={process.Id} purpose={start.Purpose} limit={LimitOf(start) / 1048576}MB");
            return Task.FromResult<IEngineProcess>(new Running(process, toEngine, fromEngine, LimitOf(start)));
        }
    }

    /// <summary>The whole-process cap where the kit names one (D-219: 1.5 GB on desktop), else the heap cap and a half.</summary>
    private static long LimitOf(EngineStart start) =>
        start.HardLimitBytes > 0 ? start.HardLimitBytes : start.HeapLimitBytes > 0 ? start.HeapLimitBytes * 3 / 2 : 0;

    private sealed class Running : IEngineProcess
    {
        private readonly Process _process;
        private readonly Timer? _watch;
        private readonly EngineErrors _errors;

        public Running(Process process, Stream input, Stream output, long limit)
        {
            _process = process;
            Input = input;
            Output = output;
            _errors = new EngineErrors(process.StandardError);
            Exited = process.WaitForExitAsync();
            if (limit > 0)
            {
                _watch = new Timer(_ => Check(limit), null, TimeSpan.FromMilliseconds(250), TimeSpan.FromMilliseconds(250));
            }
        }

        public Stream Input { get; }

        public Stream Output { get; }

        public TextReader Errors => _errors;

        public Task Exited { get; }

        private void Check(long limit)
        {
            try
            {
                if (_process.HasExited)
                {
                    _watch?.Dispose();
                    return;
                }

                var used = Footprint(_process.Id);
                if (used > limit)
                {
                    _watch?.Dispose();
                    _errors.Say($"Out of memory: the engine used {used / 1048576} MB, over its {limit / 1048576} MB limit (ended by the Mac host)");
                    MacSmoke.Log($"engine-over-limit pid={_process.Id} used={used / 1048576}MB limit={limit / 1048576}MB");
                    Kill();
                }
            }
            catch
            {
                // Watching must never be what fails.
            }
        }

        public void Kill()
        {
            try
            {
                if (!_process.HasExited) _process.Kill();
            }
            catch (InvalidOperationException)
            {
                // Already gone.
            }
        }

        public void Dispose()
        {
            _watch?.Dispose();
            Input.Dispose();
            Output.Dispose();
            _process.Dispose();
        }
    }

    /// <summary>The engine's error stream, with lines the host says itself put in front (read before end of stream).</summary>
    private sealed class EngineErrors(TextReader inner) : TextReader
    {
        private readonly ConcurrentQueue<string> _said = new();

        public void Say(string line) => _said.Enqueue(line);

        public override string? ReadLine()
        {
            if (_said.TryDequeue(out var first)) return first;
            var line = inner.ReadLine();
            if (line is not null) return line;
            return _said.TryDequeue(out var last) ? last : null;
        }

        public override Task<string?> ReadLineAsync() => Task.Run(ReadLine);

        public override ValueTask<string?> ReadLineAsync(CancellationToken cancellationToken) => new(Task.Run(ReadLine, cancellationToken));
    }

    // ---- the engine's side --------------------------------------------------------------------------------------

    /// <summary>Runs in the second process, before UIKit: the kit's own engine server on the inherited pipes.</summary>
    public static int RunEngine(string[] args)
    {
        if (args.Length < 3) return 2;
        using var input = new AnonymousPipeClientStream(PipeDirection.In, args[1]);
        using var output = new AnonymousPipeClientStream(PipeDirection.Out, args[2]);
        var tests = Environment.GetEnvironmentVariable("CHVD_ENGINE_TESTS") == "1";
        Exception? failed = null;
        var thread = new Thread(() =>
        {
            try { new EngineServer(tests).Serve(input, output); }
            catch (Exception ex) { failed = ex; }
        }, 16 * 1024 * 1024) { Name = "chuvadi-engine" };
        thread.Start();
        thread.Join();
        if (failed is not null)
        {
            Console.Error.WriteLine("Engine ended: " + failed.GetType().Name + ": " + failed.Message);
            return 1;
        }

        return 0;
    }

    // ---- memory ---------------------------------------------------------------------------------------------------

    [DllImport("/usr/lib/libSystem.dylib")]
    private static extern int proc_pid_rusage(int pid, int flavor, byte[] buffer);

    /// <summary>The process's physical footprint (what Activity Monitor shows as Memory): rusage_info_v0.ri_phys_footprint.</summary>
    internal static long Footprint(int pid)
    {
        var buffer = new byte[256];
        return proc_pid_rusage(pid, 0, buffer) == 0 ? BitConverter.ToInt64(buffer, 72) : 0;
    }
}
