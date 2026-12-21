using System.Diagnostics;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using Xunit;
using Path = System.IO.Path;

namespace ChuvadiReader.Hosting.Tests;

/// <summary>D-249 (6), W-1: the portal places each engine (its own memory group) right after it starts, before it is
/// sent anything, through a hook on the kit's process host.</summary>
[Collection("Engine")]
public class EngineAfterStartTests
{
    private static string EngineFolder()
    {
        var here = AppContext.BaseDirectory;
        var config = new DirectoryInfo(here).Parent!.Name;
        var root = Path.GetFullPath(Path.Combine(here, "..", "..", "..", "..", ".."));
        return Path.Combine(root, "src", "ChuvadiReader.Engine", "bin", config, "net10.0");
    }

    [Fact]
    public async Task Each_engine_is_handed_to_the_host_before_its_first_request()
    {
        var seen = new List<(int Pid, long Requests)>();
        EngineConnection? connection = null;
        var host = new ProcessParseEngineHost(EngineFolder())
        {
            AfterStart = p => { lock (seen) seen.Add((p.Id, connection?.Requests ?? 0)); },
        };
        using var engine = connection = new EngineConnection(host, EngineProfile.Desktop.Limits);
        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);

        var (pid, requestsThen) = Assert.Single(seen);
        Assert.True(pid > 0);
        Assert.Equal(0, requestsThen);   // the hook ran before the first request was sent
        Assert.False(Process.GetProcessById(pid).HasExited);
    }

    [Fact]
    public async Task An_engine_the_host_couldnt_place_is_ended_and_its_start_fails()
    {
        var pid = 0;
        var host = new ProcessParseEngineHost(EngineFolder())
        {
            AfterStart = p => { pid = p.Id; throw new IOException("no memory group"); },
        };
        using var engine = new EngineConnection(host, EngineProfile.Desktop.Limits);
        var ex = await Assert.ThrowsAnyAsync<Exception>(() => engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null));
        Assert.Contains("no memory group", ex.ToString());
        Assert.True(pid > 0);
        var until = DateTime.UtcNow.AddSeconds(5);
        while (DateTime.UtcNow < until && Alive(pid)) await Task.Delay(50);
        Assert.False(Alive(pid), "the engine the host couldn't place is still running");
    }

    private static bool Alive(int pid)
    {
        try { return !Process.GetProcessById(pid).HasExited; }
        catch (ArgumentException) { return false; }
    }
}
