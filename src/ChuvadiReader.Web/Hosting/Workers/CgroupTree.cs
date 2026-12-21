using System.Diagnostics;
using System.Globalization;

namespace ChuvadiReader.Web.Hosting.Workers;

/// <summary>
/// W-1 (D-202; PARSE-PROCESS-NOTES section W-1): memory groups (cgroup v2) for the portal's processes, under the part of
/// the tree systemd delegates to the service (<c>Delegate=memory pids</c>):
/// <code>
/// …/chuvadi-portal.service/gateway                 the gateway (a leaf: cgroup v2 allows no process in an inner node)
/// …/chuvadi-portal.service/workers/&lt;key8&gt;/worker      one person's worker
/// …/chuvadi-portal.service/workers/&lt;key8&gt;/engine-&lt;pid&gt; each of that person's engines: memory.max = the engine's hard
///                                                  cap, no swap, the group ended as one when it runs out
/// </code>
/// The gateway places each worker, and the worker places its engines, right after each starts and before it reads
/// anything. Without delegation (a host without systemd, development, cgroup v1) nothing is placed: the reason is
/// logged once and the processes run under their heap caps (and the engine's own hard cap on Linux), as before.
/// A placement that fails is logged, never thrown: a person's document must not fail for want of a group.
/// The file system root and the process's own group can be given, for tests.
/// </summary>
public sealed class CgroupTree
{
    public const string GatewayLeaf = "gateway";
    public const string WorkersNode = "workers";
    public const string WorkerLeaf = "worker";
    public const string EnginePrefix = "engine-";

    private readonly string _root;
    private readonly ILogger _log;
    private readonly string? _selfGiven;     // for tests: this process's group; otherwise read when needed
    private string? _service;                // the gateway's service group (gateway side), once prepared
    private int _noticeLogged;

    public CgroupTree(ILogger<CgroupTree> log, string root = "/sys/fs/cgroup", string? selfCgroup = null)
    {
        _root = root;
        _log = log;
        _selfGiven = selfCgroup;
    }

    /// <summary>This process's group, relative to the root ("/…"), read now: a worker is moved into its group by the
    /// gateway after it starts, so this is read when it is needed, not when this object is made.</summary>
    private string? Self => _selfGiven ?? ReadSelf();

    /// <summary>True on the gateway once its tree is set up.</summary>
    public bool GatewayReady => _service is not null;

    /// <summary>The worker's person group (<c>workers/&lt;key8&gt;</c>) when the gateway placed it; null otherwise.</summary>
    public string? PersonGroup
    {
        get
        {
            if (Self is not { } self || !self.EndsWith("/" + WorkerLeaf, StringComparison.Ordinal))
            {
                return null;
            }

            var person = Parent(self);
            return person is not null && Parent(person) is { } workers && workers.EndsWith("/" + WorkersNode, StringComparison.Ordinal) ? person : null;
        }
    }

    /// <summary>Gateway: moves the gateway into its leaf and turns on the memory and pids controllers below the service.
    /// False (logged once) when the host doesn't delegate a cgroup v2 tree to the service.</summary>
    public bool PrepareGateway()
    {
        if (_service is not null)
        {
            return true;
        }

        if (!File.Exists(Path.Combine(_root, "cgroup.controllers")) || Self is not { } self)
        {
            return NotHere("no cgroup v2 tree");
        }

        // After a restart within the same service the gateway may already be in its leaf.
        var service = self.EndsWith("/" + GatewayLeaf, StringComparison.Ordinal) ? Parent(self)! : self;
        try
        {
            var controllers = File.ReadAllText(At(service, "cgroup.controllers"));
            if (!controllers.Split(' ', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries).Contains("memory"))
            {
                return NotHere("the memory controller isn't delegated to the service (Delegate=memory pids)");
            }

            Directory.CreateDirectory(At(service, GatewayLeaf));
            File.WriteAllText(At(service, GatewayLeaf, "cgroup.procs"), Environment.ProcessId.ToString(CultureInfo.InvariantCulture));
            Enable(service);
            Directory.CreateDirectory(At(service, WorkersNode));
            Enable(At(service, WorkersNode), absolute: true);
            _service = service;
            _log.LogInformation("Memory groups: on, under {Service}", service);
            return true;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            return NotHere(ex.Message);
        }
    }

    /// <summary>Gateway: puts a person's worker in <c>workers/&lt;key8&gt;/worker</c>, capped at <paramref name="limitBytes"/> with no swap when given (W-15). Nothing when the tree isn't set up.</summary>
    public void PlaceWorker(int pid, string key, long? limitBytes = null)
    {
        if (_service is null)
        {
            return;
        }

        var person = At(_service, WorkersNode, key[..8]);
        try
        {
            Directory.CreateDirectory(person);
            Enable(person, absolute: true);
            var leaf = Path.Combine(person, WorkerLeaf);
            Directory.CreateDirectory(leaf);
            if (limitBytes is long limit)
            {
                File.WriteAllText(Path.Combine(leaf, "memory.max"), limit.ToString(CultureInfo.InvariantCulture));
                File.WriteAllText(Path.Combine(leaf, "memory.swap.max"), "0");
            }

            File.WriteAllText(Path.Combine(leaf, "cgroup.procs"), pid.ToString(CultureInfo.InvariantCulture));
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            _log.LogWarning("Memory groups: worker {Key} (pid {Pid}) not placed: {Message}", key[..8], pid, ex.Message);
        }
    }

    /// <summary>Gateway: removes a person's groups once their worker has ended (only empty ones can go).</summary>
    public void RemoveWorker(string key)
    {
        if (_service is null)
        {
            return;
        }

        var person = At(_service, WorkersNode, key[..8]);
        if (!Directory.Exists(person))
        {
            return;
        }

        foreach (var group in Directory.EnumerateDirectories(person).ToList())
        {
            TryRemove(group);
        }

        TryRemove(person);
    }

    /// <summary>Worker: the engine host's <c>AfterStart</c>. Puts the engine in its own group beside the worker with
    /// <paramref name="hardLimitBytes"/> as <c>memory.max</c>, no swap, ended as one group; removes the group when the
    /// engine ends. Nothing when the worker wasn't placed.</summary>
    public void PlaceEngine(Process engine, long hardLimitBytes)
    {
        if (PersonGroup is not { } person)
        {
            NotHere("this process isn't in a worker's group");
            return;
        }

        var group = At(person, EnginePrefix + engine.Id.ToString(CultureInfo.InvariantCulture));
        try
        {
            Directory.CreateDirectory(group);
            if (hardLimitBytes > 0)
            {
                File.WriteAllText(Path.Combine(group, "memory.max"), hardLimitBytes.ToString(CultureInfo.InvariantCulture));
            }

            File.WriteAllText(Path.Combine(group, "memory.swap.max"), "0");
            File.WriteAllText(Path.Combine(group, "memory.oom.group"), "1");
            File.WriteAllText(Path.Combine(group, "cgroup.procs"), engine.Id.ToString(CultureInfo.InvariantCulture));
            engine.EnableRaisingEvents = true;
            engine.Exited += (_, _) => TryRemove(group);
            if (engine.HasExited)
            {
                TryRemove(group);
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or InvalidOperationException)
        {
            _log.LogWarning("Memory groups: engine (pid {Pid}) not placed: {Message}", engine.Id, ex.Message);
        }
    }

    private void Enable(string group, bool absolute = false)
    {
        var file = absolute ? Path.Combine(group, "cgroup.subtree_control") : At(group, "cgroup.subtree_control");
        File.WriteAllText(file, "+memory +pids");
    }

    private bool NotHere(string why)
    {
        if (Interlocked.Exchange(ref _noticeLogged, 1) == 0)
        {
            _log.LogWarning("Memory groups: off ({Why}); processes run under their heap caps only", why);
        }

        return false;
    }

    private static void TryRemove(string group)
    {
        try
        {
            Directory.Delete(group);   // only an empty group, and only once its processes have gone
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }
    }

    private string At(string relative, params string[] more)
        => Path.Combine([_root, relative.TrimStart('/'), .. more]);

    private static string? Parent(string path)
    {
        var at = path.LastIndexOf('/');
        return at > 0 ? path[..at] : null;
    }

    /// <summary>This process's cgroup v2 path ("0::/…" in /proc/self/cgroup), or null.</summary>
    private static string? ReadSelf()
    {
        try
        {
            foreach (var line in File.ReadAllLines("/proc/self/cgroup"))
            {
                if (line.StartsWith("0::", StringComparison.Ordinal))
                {
                    return line[3..];
                }
            }
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
        }

        return null;
    }
}
