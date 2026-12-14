using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;

namespace ChuvadiReader.Linux.Platform;

/// <summary>
/// D-202 on Linux: the shared <see cref="ProcessParseEngineHost"/>, started from a thread of its own that lives exactly
/// as long as the engine it started.
/// <para>
/// Why: the engine asks the kernel to end it when its parent dies (<c>PR_SET_PDEATHSIG</c>), and on Linux "parent" is
/// the <em>thread</em> that started it, not the app. The kit starts the engine from a thread-pool thread, and .NET
/// retires a spare pool thread after about 20 s idle: the engine was then killed under the app, and a page being read
/// at that moment blamed its file ("this file stopped the reader"). Measured on patch 38: UI step 36a, 3 of 3 runs.
/// A thread that waits for its own engine never retires first, and it ends with the app, so the engine still goes
/// with the app at once.
/// </para>
/// </summary>
public sealed class LinuxParseEngineHost : IParseEngineHost
{
    private readonly IParseEngineHost _inner;

    public LinuxParseEngineHost(IParseEngineHost? inner = null) => _inner = inner ?? new ProcessParseEngineHost();

    public bool HasEngine => _inner.HasEngine;

    /// <summary>W-13: the wrapped host's limits and start time (the desktop's by default).</summary>
    public EngineProfile Profile => _inner.Profile;

    /// <summary>How many engine parent threads are running (the tests read it).</summary>
    public int ParentThreads => Volatile.Read(ref _parents);

    private int _parents;

    public Task<IEngineProcess> StartAsync(EngineStart start, CancellationToken ct = default)
    {
        ct.ThrowIfCancellationRequested();
        var started = new TaskCompletionSource<IEngineProcess>(TaskCreationOptions.RunContinuationsAsynchronously);
        var thread = new Thread(() =>
        {
            Interlocked.Increment(ref _parents);
            try
            {
                IEngineProcess process;
                try
                {
                    // The start itself runs here, so this thread is the engine's parent.
                    process = _inner.StartAsync(start, CancellationToken.None).GetAwaiter().GetResult();
                }
                catch (Exception ex)
                {
                    started.SetException(ex);
                    return;
                }

                started.SetResult(process);
                try { process.Exited.GetAwaiter().GetResult(); } catch { /* ended either way */ }
            }
            finally
            {
                Interlocked.Decrement(ref _parents);
            }
        }, 256 * 1024)
        {
            IsBackground = true,   // never keeps the app alive; when the app ends, so does this thread, and the engine
            Name = "chvd-engine-parent",
        };
        thread.Start();
        return started.Task;
    }
}
