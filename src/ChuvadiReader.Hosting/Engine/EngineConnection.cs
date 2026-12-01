using ChuvadiReader.Core.Engine;
using ChuvadiReader.Platform;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// D-202, engine step 1: the app's side of one engine process. One request at a time, in order. The app keeps the
/// clock: a request past its limit ends the engine ("it took too long"). The engine's stderr is watched: the moment
/// the runtime writes that it is dying (a stack overflow, a fatal error), the engine is ended and the request fails at
/// once, without waiting for the process to finish dying (on Windows that took 5–7 s, section 12). The next request
/// starts a new engine; the sessions open their files again on it.
/// </summary>
public sealed class EngineConnection : IDisposable
{
    private static readonly string[] DyingLines = ["Stack overflow", "Fatal error", "Process terminated", "OutOfMemory", "Out of memory"];
    private readonly IParseEngineHost _host;
    private readonly EngineStart _limits;
    private readonly SemaphoreSlim _gate = new(1, 1);
    private IEngineProcess? _process;
    private TaskCompletionSource<string>? _dying;
    private int _generation;
    private bool _disposed;

    public EngineConnection(IParseEngineHost host, EngineStart limits)
    {
        _host = host;
        _limits = limits;
    }

    /// <summary>Counts engine starts; a session opened on an earlier one opens its file again.</summary>
    public int Generation => _generation;

    public bool IsRunning => _process is { Exited.IsCompleted: false };

    /// <summary>How many engines have stopped while a request was running (the crash proofs read it).</summary>
    public int Stops { get; private set; }

    /// <summary>What the runtime last said as an engine died (kept for the bar's detail and the logs).</summary>
    public string? LastDyingLine { get; private set; }

    /// <summary>E1 (D-202): the engine starts about a second after the first screen, in the background.</summary>
    public void WarmUpSoon() => _ = Task.Run(async () =>
    {
        await Task.Delay(1000).ConfigureAwait(false);
        await _gate.WaitAsync().ConfigureAwait(false);
        try { await EnsureStartedAsync(CancellationToken.None).ConfigureAwait(false); }
        catch { /* the first request starts it, and says what's wrong */ }
        finally { _gate.Release(); }
    });

    /// <summary>Sends one request and returns the answer's payload.</summary>
    /// <exception cref="EngineStoppedException">The engine stopped while it was running: too long, too much memory, or a crash.</exception>
    public async Task<byte[]> SendAsync(byte op, byte[] payload, TimeSpan limit, string? fileName, CancellationToken ct = default)
    {
        await _gate.WaitAsync(ct).ConfigureAwait(false);
        try
        {
            ObjectDisposedException.ThrowIf(_disposed, this);
            var process = await EnsureStartedAsync(ct).ConfigureAwait(false);
            var dying = _dying!.Task;
            var exchange = Task.Run(() =>
            {
                EngineWire.Write(process.Input, op, payload);
                return EngineWire.Read(process.Output);
            }, CancellationToken.None);

            var first = await Task.WhenAny(exchange, dying, Task.Delay(limit, CancellationToken.None)).ConfigureAwait(false);
            if (first == exchange && exchange.Result is { } answer)
            {
                if (answer.Code == EngineWire.Ok) return answer.Payload;
                throw ToException(EngineWire.Read<ErrorReply>(answer.Payload), fileName);
            }

            // Past its time, dying, or gone: end it now; the next request starts another.
            var reason = first == exchange || first == dying
                ? (LastDyingLine is { } line && line.Contains("memory", StringComparison.OrdinalIgnoreCase) ? "memory" : "stopped")
                : "time";
            Stops++;
            EndProcess();
            throw new EngineStoppedException(reason, fileName);
        }
        finally
        {
            _gate.Release();
        }
    }

    /// <summary>A request whose answer nobody waits for (focus, drop cache, close). Never starts an engine.</summary>
    public void Post(byte op, byte[] payload)
    {
        if (!IsRunning) return;
        _ = Task.Run(async () =>
        {
            try { await SendAsync(op, payload, EngineLimits.Small, null).ConfigureAwait(false); }
            catch { /* best effort */ }
        });
    }

    private async Task<IEngineProcess> EnsureStartedAsync(CancellationToken ct)
    {
        if (_process is { Exited.IsCompleted: false } running) return running;
        EndProcess();
        var process = await _host.StartAsync(_limits, ct).ConfigureAwait(false);
        var dying = new TaskCompletionSource<string>(TaskCreationOptions.RunContinuationsAsynchronously);
        _ = Task.Run(() => WatchErrors(process, dying));
        _ = process.Exited.ContinueWith(_ => dying.TrySetResult("exited"), TaskScheduler.Default);
        _process = process;
        _dying = dying;
        Interlocked.Increment(ref _generation);
        return process;
    }

    private void WatchErrors(IEngineProcess process, TaskCompletionSource<string> dying)
    {
        try
        {
            while (process.Errors.ReadLine() is { } line)
            {
                if (DyingLines.Any(d => line.Contains(d, StringComparison.OrdinalIgnoreCase)))
                {
                    LastDyingLine = line.Trim();
                    process.Kill();   // don't wait for it to finish dying
                    dying.TrySetResult(line);
                    return;
                }
            }
        }
        catch
        {
            // The stream closed with the process.
        }
    }

    private void EndProcess()
    {
        // Taken once: the time-out path and Dispose can both get here.
        if (Interlocked.Exchange(ref _process, null) is not { } process) return;
        try { process.Kill(); } catch { }
        process.Dispose();
    }

    private static Exception ToException(ErrorReply e, string? fileName) => e.Kind switch
    {
        "password" => new PasswordNeededException(e.Supplied),
        "damaged" => new Chuvadi.Pdf.Primitives.PdfCorruptionException(e.Message),
        "notfound" => new FileNotFoundException(e.Message, fileName),
        "io" => new IOException(e.Message),
        "memory" => new EngineStoppedException("memory", fileName),
        _ => new InvalidOperationException(e.Message),
    };

    public void Dispose()
    {
        if (_disposed) return;
        _disposed = true;
        if (Volatile.Read(ref _process) is { } p)
        {
            try { EngineWire.Write(p.Input, EngineWire.Quit, []); } catch { }
        }

        EndProcess();
    }
}
