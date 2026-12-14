using System.Diagnostics;
using System.Globalization;
using ChuvadiReader.Web.Hosting;
using ChuvadiReader.Web.Hosting.Workers;
using Microsoft.Extensions.Logging;
using Xunit;

namespace ChuvadiReader.Web.Tests;

/// <summary>
/// W-1 (D-202, D-252): the gateway, its workers and their engines are put in their own memory groups under the service's
/// delegated cgroup v2 tree, and the portal runs as before (heap caps only) where there is none. Checked against a
/// stand-in tree in a temporary folder (the files the kernel shows); the kernel's own behaviour (limits enforced, an
/// engine ended for memory without the service) is proven on the real host (W-5).
/// </summary>
[System.Runtime.Versioning.UnsupportedOSPlatform("windows")]
public sealed class CgroupTreeTests : IDisposable
{
    private const string Service = "/system.slice/chuvadi-portal.service";
    private readonly string _root = Path.Combine(Path.GetTempPath(), "chvd-cgroup-" + Guid.NewGuid().ToString("N"));
    private readonly Logs _logs = new();

    private sealed class Logs : ILogger<CgroupTree>
    {
        public List<string> Lines { get; } = new();

        public IDisposable? BeginScope<TState>(TState state) where TState : notnull => null;

        public bool IsEnabled(LogLevel logLevel) => true;

        public void Log<TState>(LogLevel logLevel, EventId eventId, TState state, Exception? exception, Func<TState, Exception?, string> formatter)
            => Lines.Add(logLevel + ": " + formatter(state, exception));
    }

    public CgroupTreeTests()
    {
        Directory.CreateDirectory(Path.Combine(_root, Service.TrimStart('/')));
        File.WriteAllText(Path.Combine(_root, "cgroup.controllers"), "cpuset cpu io memory hugetlb pids rdma misc");
        File.WriteAllText(Path.Combine(_root, Service.TrimStart('/'), "cgroup.controllers"), "memory pids");
    }

    public void Dispose()
    {
        try { Directory.Delete(_root, recursive: true); } catch (IOException) { }
    }

    private string At(params string[] parts) => Path.Combine([_root, Service.TrimStart('/'), .. parts]);

    private CgroupTree Gateway(string self = Service) => new(_logs, _root, self);

    private static Process Sleeper()
        => Process.Start(new ProcessStartInfo("sleep", "30") { UseShellExecute = false })!;

    [Fact]
    public void The_gateway_moves_into_its_leaf_and_turns_the_controllers_on_below_the_service()
    {
        var tree = Gateway();

        Assert.True(tree.PrepareGateway());
        Assert.True(tree.GatewayReady);
        Assert.Equal(Environment.ProcessId.ToString(CultureInfo.InvariantCulture), File.ReadAllText(At("gateway", "cgroup.procs")));
        Assert.Equal("+memory +pids", File.ReadAllText(At("cgroup.subtree_control")));
        Assert.Equal("+memory +pids", File.ReadAllText(At("workers", "cgroup.subtree_control")));
    }

    [Fact]
    public void After_a_restart_inside_its_leaf_the_gateway_finds_the_same_tree()
    {
        Assert.True(Gateway(Service + "/gateway").PrepareGateway());
        Assert.True(File.Exists(At("gateway", "cgroup.procs")));
        Assert.False(Directory.Exists(At("gateway", "gateway")));
    }

    [Fact]
    public void A_worker_is_placed_in_its_persons_group_and_the_group_goes_with_it()
    {
        var tree = Gateway();
        tree.PrepareGateway();
        const string key = "abcd1234ef567890abcd1234ef567890";

        tree.PlaceWorker(4242, key);

        Assert.Equal("4242", File.ReadAllText(At("workers", "abcd1234", "worker", "cgroup.procs")));
        Assert.Equal("+memory +pids", File.ReadAllText(At("workers", "abcd1234", "cgroup.subtree_control")));

        // Once the worker and its engines have gone (the kernel empties the groups), they are removed.
        foreach (var f in Directory.EnumerateFiles(At("workers", "abcd1234"), "*", SearchOption.AllDirectories)) File.Delete(f);
        tree.RemoveWorker(key);
        Assert.False(Directory.Exists(At("workers", "abcd1234")));
    }

    [Fact]
    public void A_worker_group_gets_the_backstop_cap_and_no_swap_when_given()
    {
        var tree = Gateway();
        tree.PrepareGateway();

        tree.PlaceWorker(4242, "abcd1234ef567890abcd1234ef567890", 1792L * 1024 * 1024);
        tree.PlaceWorker(4343, "beef1234ef567890abcd1234ef567890");

        Assert.Equal("1879048192", File.ReadAllText(At("workers", "abcd1234", "worker", "memory.max")));
        Assert.Equal("0", File.ReadAllText(At("workers", "abcd1234", "worker", "memory.swap.max")));
        Assert.Equal("4242", File.ReadAllText(At("workers", "abcd1234", "worker", "cgroup.procs")));
        Assert.False(File.Exists(At("workers", "beef1234", "worker", "memory.max")));
    }

    [Theory]
    [InlineData(1536, 0, 1792)]
    [InlineData(1536, 2048, 2048)]
    [InlineData(384, 0, 640)]
    public void The_worker_group_cap_is_the_heap_cap_plus_256_MB_unless_set(int heapMB, int groupMB, long expectedMB)
    {
        var o = new WorkerOptions { MemoryLimitMB = heapMB, GroupLimitMB = groupMB };
        Assert.Equal(expectedMB * 1024 * 1024, o.GroupLimitBytes);
    }

    [Fact]
    public void A_worker_places_each_engine_beside_it_with_the_engines_hard_cap_no_swap_and_one_group_end()
    {
        var worker = new CgroupTree(_logs, _root, Service + "/workers/abcd1234/worker");
        Directory.CreateDirectory(At("workers", "abcd1234", "worker"));
        using var engine = Sleeper();
        try
        {
            Assert.Equal(Service + "/workers/abcd1234", worker.PersonGroup);
            worker.PlaceEngine(engine, 1L << 30);

            var group = At("workers", "abcd1234", "engine-" + engine.Id.ToString(CultureInfo.InvariantCulture));
            Assert.Equal("1073741824", File.ReadAllText(Path.Combine(group, "memory.max")));
            Assert.Equal("0", File.ReadAllText(Path.Combine(group, "memory.swap.max")));
            Assert.Equal("1", File.ReadAllText(Path.Combine(group, "memory.oom.group")));
            Assert.Equal(engine.Id.ToString(CultureInfo.InvariantCulture), File.ReadAllText(Path.Combine(group, "cgroup.procs")));
        }
        finally
        {
            engine.Kill();
        }
    }

    [Fact]
    public void Without_a_cgroup_v2_tree_nothing_is_placed_and_it_is_said_once()
    {
        File.Delete(Path.Combine(_root, "cgroup.controllers"));   // cgroup v1, or no tree
        var tree = Gateway();

        Assert.False(tree.PrepareGateway());
        Assert.False(tree.PrepareGateway());
        tree.PlaceWorker(4242, "abcd1234ef567890abcd1234ef567890");

        Assert.False(Directory.Exists(At("gateway")));
        Assert.False(Directory.Exists(At("workers")));
        Assert.Single(_logs.Lines, l => l.Contains("Memory groups: off", StringComparison.Ordinal));
    }

    [Fact]
    public void Without_the_memory_controller_delegated_nothing_is_placed()
    {
        File.WriteAllText(At("cgroup.controllers"), "pids");   // no Delegate=memory

        Assert.False(Gateway().PrepareGateway());
        Assert.False(Directory.Exists(At("gateway")));
        Assert.Contains(_logs.Lines, l => l.Contains("Delegate=memory pids", StringComparison.Ordinal));
    }

    [Fact]
    public void An_engine_outside_a_worker_group_runs_under_its_own_caps_and_its_start_never_fails()
    {
        var notPlaced = new CgroupTree(_logs, _root, "/user.slice/session-1.scope");   // development, Single mode
        using var engine = Sleeper();
        try
        {
            Assert.Null(notPlaced.PersonGroup);
            notPlaced.PlaceEngine(engine, 1L << 30);   // doesn't throw: AfterStart throwing would end the engine
            Assert.False(engine.HasExited);
            Assert.Single(_logs.Lines, l => l.Contains("Memory groups: off", StringComparison.Ordinal));
        }
        finally
        {
            engine.Kill();
        }
    }

    [Fact]
    public void A_group_that_cannot_be_written_is_logged_and_the_engine_still_runs()
    {
        var worker = new CgroupTree(_logs, _root, Service + "/workers/abcd1234/worker");
        File.WriteAllText(At("workers"), "not a folder");   // the tree can't be written
        using var engine = Sleeper();
        try
        {
            worker.PlaceEngine(engine, 1L << 30);
            Assert.False(engine.HasExited);
            Assert.Contains(_logs.Lines, l => l.StartsWith("Warning: Memory groups: engine", StringComparison.Ordinal));
        }
        finally
        {
            engine.Kill();
        }
    }
}
