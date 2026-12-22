using ChuvadiReader.Core.Engine;
using ChuvadiReader.Platform;

namespace ChuvadiReader.Hosting.Engine;

/// <summary>
/// Engine step 3, piece 2 (D-202 A2): each writing job gets a short-lived engine of its own, with the same limits as
/// the viewing engine (the host's profile, W-13), and the engine is ended when the job is done. So a hostile file stops only its job's engine,
/// and viewing never waits behind a job. With no engine (other hosts, or <c>CHVD_NO_ENGINE=1</c>) the job runs in the
/// app, as before.
/// </summary>
public sealed class EngineJobRunner(IParseEngineHost host, EngineLedger? ledger = null) : IJobEngine
{
    /// <summary>How long a job may take before its engine is ended ("it took too long").</summary>
    public static readonly TimeSpan JobLimit = TimeSpan.FromMinutes(10);

    /// <summary>How many jobs ran in an engine of their own, refused ones included (the proofs read it).</summary>
    public int Jobs { get; private set; }

    public byte[]? RunJob(JobRequest request, ReadOnlyMemory<byte> data, string? fileName, CancellationToken cancellationToken)
    {
        if (!host.HasEngine) return null;
        using var engine = new EngineConnection(host, host.Profile.Limits with { Purpose = "tool" }, ledger);   // deaths and back-off shared with the viewing engine   // the platform contract's name for a writing job's engine
        var payload = EngineJobs.Pack(System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(request, JobJson.Default.JobRequest), data.Span);
        Jobs++;   // refused or failed jobs ran there too
        // W-17 (D-260): a job's file is known, so one that stops job engines is counted and refused as a viewed one is.
        // A job that carries its file is known by its bytes' fingerprint (the same value its file on disk gives); one that
        // reads a file named in its request ("Path") by that path. A job over several files (Compose) names none.
        var bytes = data;
        Func<string>? print = data.IsEmpty ? null : () => EngineLedger.Fingerprint(bytes.Span);
        var path = data.IsEmpty ? EngineViews.PathIn(request.Args) : null;
        return engine.SendAsync(EngineWire.RunJob, payload, JobLimit, fileName, cancellationToken, path, print).GetAwaiter().GetResult();
    }
}
