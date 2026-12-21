using System.Collections.Concurrent;
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Serialization;

namespace ChuvadiReader.Web.Hosting.Workers;

/// <summary>W-3: a person's worker can't start yet: their reader stopped three times in a minute.</summary>
public sealed class WorkerRestingException(DateTimeOffset until) : Exception("The reader is resting after several stops.")
{
    public DateTimeOffset Until { get; } = until;
}

/// <summary>
/// W-3 and W-4 (D-202 section 6, Foundation contract items 1 and 2): the gateway's per-person crash ledger. It counts
/// the person's worker deaths (seen here) and engine deaths (reported by the worker as they happen); after three in a
/// minute the next worker start waits 5, then 20, then 60 s. It keeps the fingerprints (SHA-256 of the whole file) of
/// files that have stopped an engine twice, so they stay refused when a worker is replaced. A new worker is seeded with
/// both, so the kit's engine back-off carries on where it was. Per person, in memory only, and dropped when the
/// person's worker is ended on purpose (their sessions are over). No file name or content is kept.
/// </summary>
public sealed class CrashLedger
{
    /// <summary>A worker's report of an engine death: one line on its standard output.</summary>
    public const string DeathLinePrefix = "@chvd-engine-death ";

    private static readonly TimeSpan[] Rests = [TimeSpan.FromSeconds(5), TimeSpan.FromSeconds(20), TimeSpan.FromSeconds(60)];
    private static readonly TimeSpan Window = TimeSpan.FromMinutes(1);

    private readonly ConcurrentDictionary<string, Person> _people = new(StringComparer.Ordinal);
    private readonly TimeProvider _time;

    public CrashLedger(TimeProvider? time = null) => _time = time ?? TimeProvider.System;

    /// <summary>The worker of <paramref name="key"/> ended without the gateway ending it on purpose.</summary>
    public void WorkerDied(string key)
    {
        var p = For(key);
        lock (p) p.Deaths.Add(_time.GetUtcNow());
    }

    /// <summary>The worker of <paramref name="key"/> reported an engine death; true when this made the file refused
    /// (its second stop for this person), so the gateway tells the worker.</summary>
    public bool EngineDied(string key, DateTimeOffset at, string? fingerprint)
    {
        var p = For(key);
        lock (p)
        {
            var now = _time.GetUtcNow();
            p.Deaths.Add(at > now || now - at > Window ? now : at);
            if (fingerprint is null || !IsFingerprint(fingerprint))
            {
                return false;
            }

            var times = p.Stops[fingerprint] = p.Stops.GetValueOrDefault(fingerprint) + 1;
            return times >= 2 && p.Refused.Add(fingerprint);
        }
    }

    /// <summary>
    /// Before a new worker starts: when the person's reader stopped three times in the last minute, the time until which
    /// it waits (5, then 20, then 60 s after the last stop); null when it may start. A start allowed after a wait makes
    /// the next wait longer; under three stops in a minute, the waits start again from 5 s.
    /// </summary>
    public DateTimeOffset? RestUntil(string key)
    {
        if (!_people.TryGetValue(key, out var p))
        {
            return null;
        }

        lock (p)
        {
            var now = _time.GetUtcNow();
            Prune(p, now);
            if (p.Deaths.Count < 3)
            {
                p.Stage = 0;
                p.RestedAfter = null;
                return null;
            }

            var last = p.Deaths[^1];
            if (p.RestedAfter == last)
            {
                return null;   // this run of stops has had its wait; a new stop brings the next one
            }

            var until = last + Rests[Math.Min(p.Stage, Rests.Length - 1)];
            if (now < until)
            {
                return until;
            }

            p.RestedAfter = last;
            p.Stage++;
            return null;
        }
    }

    /// <summary>The refused fingerprints for <paramref name="key"/>.</summary>
    public IReadOnlyCollection<string> Refused(string key)
    {
        if (!_people.TryGetValue(key, out var p))
        {
            return [];
        }

        lock (p) return [.. p.Refused];
    }

    /// <summary>What a new worker of <paramref name="key"/> is seeded with (the stops of the last minute and the refused
    /// fingerprints), as the text of its <c>Portal:LedgerSeed</c> setting; null when there is nothing.</summary>
    public string? SeedFor(string key)
    {
        if (!_people.TryGetValue(key, out var p))
        {
            return null;
        }

        lock (p)
        {
            Prune(p, _time.GetUtcNow());
            if (p.Deaths.Count == 0 && p.Refused.Count == 0)
            {
                return null;
            }

            return JsonSerializer.Serialize(new LedgerSeed([.. p.Deaths.Select(d => d.UtcDateTime)], [.. p.Refused]), Json);
        }
    }

    /// <summary>The person's sessions are over (their worker was ended on purpose): everything about them goes.</summary>
    public void Forget(string key) => _people.TryRemove(key, out _);

    public int People => _people.Count;

    /// <summary>A worker's line for one engine death. Only the time, the reason and the fingerprint travel: never the
    /// file's name or path.</summary>
    public static string DeathLine(DateTime at, string reason, string? fingerprint)
        => DeathLinePrefix + JsonSerializer.Serialize(new DeathReport(at.ToUniversalTime(), reason, fingerprint), Json);

    /// <summary>Reads a worker's death line; null for any other line, or one that doesn't parse.</summary>
    public static DeathReport? ParseDeathLine(string line)
    {
        if (!line.StartsWith(DeathLinePrefix, StringComparison.Ordinal) || line.Length > 512)
        {
            return null;
        }

        try
        {
            return JsonSerializer.Deserialize<DeathReport>(line.AsSpan(DeathLinePrefix.Length), Json);
        }
        catch (JsonException)
        {
            return null;
        }
    }

    /// <summary>Reads a worker's seed; an empty seed for nothing or anything that doesn't parse.</summary>
    public static LedgerSeed ParseSeed(string? text)
    {
        if (string.IsNullOrWhiteSpace(text))
        {
            return LedgerSeed.Empty;
        }

        try
        {
            var seed = JsonSerializer.Deserialize<LedgerSeed>(text, Json);
            return seed is null ? LedgerSeed.Empty : seed with { Refused = [.. (seed.Refused ?? []).Where(IsFingerprint)], Deaths = seed.Deaths ?? [] };
        }
        catch (JsonException)
        {
            return LedgerSeed.Empty;
        }
    }

    /// <summary>SHA-256, lower-case hex, as <see cref="ChuvadiReader.Hosting.Engine.EngineLedger.Fingerprint"/> gives it.</summary>
    public static bool IsFingerprint(string? value)
        => value is { Length: 64 } && value.All(c => c is (>= '0' and <= '9') or (>= 'a' and <= 'f'));

    private Person For(string key) => _people.GetOrAdd(key, _ => new Person());

    private static void Prune(Person p, DateTimeOffset now)
    {
        p.Deaths.Sort();
        p.Deaths.RemoveAll(d => now - d > Window);
    }

    internal static readonly JsonSerializerOptions Json = new(JsonSerializerDefaults.Web) { DefaultIgnoreCondition = JsonIgnoreCondition.Never };

    public sealed record DeathReport(DateTime At, string Reason, string? Print);

    public sealed record LedgerSeed(DateTime[] Deaths, string[] Refused)
    {
        public static readonly LedgerSeed Empty = new([], []);
    }

    private sealed class Person
    {
        public List<DateTimeOffset> Deaths { get; } = [];
        public Dictionary<string, int> Stops { get; } = new(StringComparer.Ordinal);
        public HashSet<string> Refused { get; } = new(StringComparer.Ordinal);
        public int Stage { get; set; }
        public DateTimeOffset? RestedAfter { get; set; }
    }

    internal static string Seconds(TimeSpan wait) => Math.Max(1, (int)Math.Ceiling(wait.TotalSeconds)).ToString(CultureInfo.InvariantCulture);
}

/// <summary>
/// W-3, W-4, worker side: starts the kit's engine ledger from what the gateway kept for this person (so the back-off
/// carries on and refused files stay refused), and reports each engine death to the gateway as it happens, as one
/// line on standard output (the gateway reads it even if this worker dies a moment later). Only the time, the reason
/// and the file's fingerprint are reported, never its name.
/// </summary>
public sealed class WorkerLedgerBridge : IHostedService
{
    private readonly ChuvadiReader.Hosting.Engine.EngineLedger _ledger;
    private readonly PortalOptions _portal;
    private readonly TextWriter _out;

    public WorkerLedgerBridge(ChuvadiReader.Hosting.Engine.EngineLedger ledger, Microsoft.Extensions.Options.IOptions<PortalOptions> portal, TextWriter? output = null)
    {
        _ledger = ledger;
        _portal = portal.Value;
        _out = output ?? Console.Out;
    }

    public Task StartAsync(CancellationToken cancellationToken)
    {
        var seed = CrashLedger.ParseSeed(_portal.LedgerSeed);
        _ledger.Seed(seed.Deaths.Select(d => DateTime.SpecifyKind(d, DateTimeKind.Utc)), seed.Refused);
        _ledger.Died += Report;
        return Task.CompletedTask;
    }

    public Task StopAsync(CancellationToken cancellationToken)
    {
        _ledger.Died -= Report;
        return Task.CompletedTask;
    }

    private void Report(ChuvadiReader.Hosting.Engine.EngineDeath death)
    {
        var line = CrashLedger.DeathLine(death.At, death.Reason, death.Fingerprint);
        lock (_out)
        {
            _out.WriteLine(line);
            _out.Flush();
        }
    }
}
