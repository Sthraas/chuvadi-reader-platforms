using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Linux.Platform;
using ChuvadiReader.Platform;
using Xunit;

namespace ChuvadiReader.Linux.Tests;

/// <summary>
/// D-202 on Linux: the engine's PR_SET_PDEATHSIG follows the thread that started it. Each test starts the real engine
/// (built beside the tests) from a thread that lives on past the engine's start, as a pool thread does, then ends that
/// thread, as the pool does to a spare thread after about 20 s idle.
/// </summary>
public class LinuxParseEngineHostTests
{
    private static readonly EngineStart Limits = new(1L << 30, 0);
    private static readonly string EngineFolder = AppContext.BaseDirectory;

    /// <summary>Starts an engine on a thread that waits <paramref name="linger"/> after it, then ends.</summary>
    private static IEngineProcess StartFromPassingThread(IParseEngineHost host, TimeSpan linger)
    {
        IEngineProcess? process = null;
        Exception? failed = null;
        var thread = new Thread(() =>
        {
            try { process = host.StartAsync(Limits).GetAwaiter().GetResult(); }
            catch (Exception ex) { failed = ex; }
            Thread.Sleep(linger);   // past the engine's own start, so its PR_SET_PDEATHSIG is set while this thread lives
        });
        thread.Start();
        thread.Join();
        if (failed is not null) throw failed;
        return process!;
    }

    private static async Task<bool> AnswersPing(IEngineProcess p)
    {
        var ask = Task.Run(() =>
        {
            ChuvadiReader.Core.Engine.EngineWire.Write(p.Input, ChuvadiReader.Core.Engine.EngineWire.Ping, []);
            return ChuvadiReader.Core.Engine.EngineWire.Read(p.Output);
        });
        return await Task.WhenAny(ask, Task.Delay(TimeSpan.FromSeconds(10))) == ask
            && await ask is { Code: ChuvadiReader.Core.Engine.EngineWire.Ok };
    }

    private static async Task<bool> EndsWithin(IEngineProcess p, double seconds) =>
        await Task.WhenAny(p.Exited, Task.Delay(TimeSpan.FromSeconds(seconds))) == p.Exited;

    [Fact]
    public async Task Started_by_the_shared_host_from_a_passing_thread_the_engine_is_killed_with_it()
    {
        // The bug this host exists for: the kit's own start, from a thread that then ends.
        Assert.True(File.Exists(Path.Combine(EngineFolder, "ChuvadiReader.Engine")), "the engine is built beside the tests");
        using var p = StartFromPassingThread(new ProcessParseEngineHost(EngineFolder), TimeSpan.FromSeconds(3));
        Assert.True(await EndsWithin(p, 5), "the kernel ended the engine with its parent thread");
    }

    [Fact]
    public async Task Started_by_the_Linux_host_the_engine_outlives_the_thread_that_asked()
    {
        var host = new LinuxParseEngineHost(new ProcessParseEngineHost(EngineFolder));
        using var p = StartFromPassingThread(host, TimeSpan.FromSeconds(3));
        await Task.Delay(1000);
        Assert.False(p.Exited.IsCompleted, "the engine is still running");
        Assert.True(await AnswersPing(p), "and answers");
        Assert.Equal(1, host.ParentThreads);

        // Its own parent thread goes when the engine does: none left behind.
        p.Kill();
        Assert.True(await EndsWithin(p, 5));
        var until = DateTime.UtcNow.AddSeconds(5);
        while (host.ParentThreads != 0 && DateTime.UtcNow < until) await Task.Delay(50);
        Assert.Equal(0, host.ParentThreads);
    }

    [Fact]
    public async Task A_start_that_fails_says_so_and_leaves_no_thread()
    {
        var host = new LinuxParseEngineHost(new ProcessParseEngineHost(Path.Combine(EngineFolder, "no-such-folder")));
        await Assert.ThrowsAnyAsync<Exception>(() => host.StartAsync(Limits));
        var until = DateTime.UtcNow.AddSeconds(5);
        while (host.ParentThreads != 0 && DateTime.UtcNow < until) await Task.Delay(50);
        Assert.Equal(0, host.ParentThreads);
    }
}
