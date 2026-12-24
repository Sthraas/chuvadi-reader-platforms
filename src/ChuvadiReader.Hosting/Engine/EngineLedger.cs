using System.Security.Cryptography;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>One engine's death, as the kit tells the host (portal contract item 1: Web's W-3 and W-4).</summary>
/// <param name="At">When it died (UTC).</param>
/// <param name="Reason">"time", "memory" or "stopped", as the bar says it.</param>
/// <param name="Purpose">"view" for the viewing engine, "tool" for a writing job's.</param>
/// <param name="FileName">The name of the file it was reading, for the person; null when none.</param>
/// <param name="FilePath">The file's path, when the request named it: viewing requests and reads do (W-17), and writing
/// jobs that read a file named in their request. A job that carried its file's bytes has none, only a fingerprint.</param>
/// <param name="Times">How many times this file has stopped an engine in this process.</param>
/// <param name="Fingerprint">SHA-256 of the whole file, lower-case hex (Web's notes, item 6): of the file at the path, or
/// of the bytes a writing job carried (W-17, D-260); null when there is neither or the file can't be read.</param>
public sealed record EngineDeath(DateTime At, string Reason, string Purpose, string? FileName, string? FilePath, int Times, string? Fingerprint);

/// <summary>
/// D-202 section 6, for every engine in this process: the deaths that drive the back-off (3 in a minute, then rests of
/// 5, 20 and 60 s), how often each file has stopped an engine, and the files refused outright. The viewing engine and
/// every writing job's engine report here, so a hostile file can't get fresh tries by moving between them.
/// </summary>
/// <remarks>
/// Portal contract items 1 and 2: the worker listens to <see cref="Died"/> and reports each death to the gateway (W-3,
/// W-4); a worker that replaces a dead one calls <see cref="Seed"/> with what the gateway kept, so the back-off carries
/// on where it was and a file refused for this person stays refused. Desktop hosts don't need to do anything.
/// </remarks>
public sealed class EngineLedger
{
    private readonly object _gate = new();
    private readonly Queue<DateTime> _deaths = new();
    private readonly Dictionary<string, int> _stopsByFile = new(OperatingSystem.IsLinux() ? StringComparer.Ordinal : StringComparer.OrdinalIgnoreCase);
    private readonly HashSet<string> _refused = new(StringComparer.OrdinalIgnoreCase);
    private readonly Dictionary<string, (long Length, DateTime Written, string Print)> _prints = new(StringComparer.Ordinal);
    private int _restStage;

    /// <summary>Raised after each engine death, off the request's path (the fingerprint is worked out first). A handler
    /// that throws is ignored.</summary>
    public event Action<EngineDeath>? Died;

    /// <summary>The deaths still counting toward the back-off (the last minute), oldest first. What a worker hands on.</summary>
    public IReadOnlyList<DateTime> RecentDeaths
    {
        get
        {
            lock (_gate)
            {
                Prune(DateTime.UtcNow);
                return [.. _deaths];
            }
        }
    }

    /// <summary>The fingerprints refused outright: seeded, and every file that has stopped an engine twice here.</summary>
    public IReadOnlyCollection<string> Refused
    {
        get { lock (_gate) return [.. _refused]; }
    }

    /// <summary>Portal contract item 2: at worker start, what the gateway kept. Deaths older than a minute are dropped;
    /// fingerprints are SHA-256 of the whole file, as <see cref="Fingerprint(string)"/> gives them.</summary>
    public void Seed(IEnumerable<DateTime> recentDeaths, IEnumerable<string> refusedFingerprints)
    {
        ArgumentNullException.ThrowIfNull(recentDeaths);
        ArgumentNullException.ThrowIfNull(refusedFingerprints);
        lock (_gate)
        {
            foreach (var at in recentDeaths.Select(d => d.ToUniversalTime()).Order()) _deaths.Enqueue(at);
            foreach (var print in refusedFingerprints) _refused.Add(print);
            Prune(DateTime.UtcNow);
        }
    }

    /// <summary>How many times <paramref name="path"/> has stopped an engine in this process.</summary>
    public int StopsOf(string path)
    {
        lock (_gate) return _stopsByFile.GetValueOrDefault(path);
    }

    /// <summary>W-17 (D-260): how many times the bytes with fingerprint <paramref name="print"/> (a writing job that
    /// carried its file) have stopped an engine in this process.</summary>
    public int StopsOfPrint(string print)
    {
        lock (_gate) return _stopsByFile.GetValueOrDefault(PrintKey(print));
    }

    /// <summary>W-17 (D-260): true when the fingerprint <paramref name="print"/> is refused.</summary>
    public bool IsRefusedPrint(string print)
    {
        lock (_gate) return _refused.Contains(print);
    }

    /// <summary>True when anything is refused (a job's bytes are fingerprinted before it starts only then).</summary>
    internal bool AnyRefused
    {
        get { lock (_gate) return _refused.Count > 0; }
    }

    /// <summary>SHA-256 of <paramref name="bytes"/>, lower-case hex: the same value <see cref="Fingerprint(string)"/>
    /// gives for a file holding them.</summary>
    public static string Fingerprint(ReadOnlySpan<byte> bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));

    // A job's bytes are counted under their fingerprint; no path starts this way.
    private static string PrintKey(string print) => "sha256:" + print;

    /// <summary>True when <paramref name="path"/> is a refused file (its fingerprint is on the list). Reads the file only
    /// when something is refused, and once per version of it.</summary>
    public bool IsRefused(string path)
    {
        lock (_gate)
        {
            if (_refused.Count == 0) return false;
        }

        var print = PrintOf(path);
        lock (_gate) return print is not null && _refused.Contains(print);
    }

    /// <summary>D-202 section 6: after 3 engine deaths in a minute, the next start waits 5 s, then 20 s, then 60 s. Zero
    /// when there's no wait.</summary>
    public TimeSpan RestBeforeStart()
    {
        lock (_gate)
        {
            Prune(DateTime.UtcNow);
            if (_deaths.Count < 3)
            {
                _restStage = 0;
                return TimeSpan.Zero;
            }

            return _restStage switch { 0 => TimeSpan.FromSeconds(5), 1 => TimeSpan.FromSeconds(20), _ => TimeSpan.FromSeconds(60) };
        }
    }

    /// <summary>A rest has been taken: the next one is longer.</summary>
    internal void Rested()
    {
        lock (_gate) _restStage++;
    }

    /// <summary>An engine died while reading <paramref name="path"/> (null when the request named none), or, for a
    /// writing job that carried its file's bytes, the bytes with fingerprint <paramref name="print"/> (W-17). Returns how
    /// many times that file has now stopped an engine; the event follows on its own.</summary>
    internal int NoteDeath(string reason, string purpose, string? fileName, string? path, string? print = null)
    {
        var at = DateTime.UtcNow;
        var times = 1;
        var key = path ?? (print is null ? null : PrintKey(print));
        lock (_gate)
        {
            _deaths.Enqueue(at);
            if (key is not null) _stopsByFile[key] = times = _stopsByFile.GetValueOrDefault(key) + 1;
        }

        _ = Task.Run(() =>
        {
            print ??= path is null ? null : PrintOf(path);
            if (print is not null && times >= 2)
            {
                lock (_gate) _refused.Add(print);   // D-202: stopped twice, refused for the rest of this process
            }

            var death = new EngineDeath(at, reason, purpose, fileName, path, times, print);
            foreach (var handler in Died?.GetInvocationList() ?? [])
            {
                try { ((Action<EngineDeath>)handler)(death); }
                catch { /* a listener's fault never reaches the reader */ }
            }
        });
        return times;
    }

    /// <summary>SHA-256 of the whole file, lower-case hex: the value the worker and gateway share (Web's notes, item 6).</summary>
    public static string Fingerprint(string path)
    {
        using var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete, 1 << 16, FileOptions.SequentialScan);
        return Convert.ToHexStringLower(SHA256.HashData(file));
    }

    private string? PrintOf(string path)
    {
        try
        {
            var info = new FileInfo(path);
            if (!info.Exists) return null;
            lock (_gate)
            {
                if (_prints.TryGetValue(path, out var known) && known.Length == info.Length && known.Written == info.LastWriteTimeUtc) return known.Print;
            }

            var print = Fingerprint(path);
            lock (_gate) _prints[path] = (info.Length, info.LastWriteTimeUtc, print);
            return print;
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
        {
            return null;
        }
    }

    private void Prune(DateTime now)
    {
        while (_deaths.Count > 0 && now - _deaths.Peek() > TimeSpan.FromMinutes(1)) _deaths.Dequeue();
    }
}
