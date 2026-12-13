using System.Diagnostics;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Hosting.Engine;

namespace ChuvadiReader.Mac.Platform;

/// <summary>
/// Smoke only (<c>CHUVADI_SMOKE_ENGINEHOST=1</c>): the kit's own crash proofs (the requests its EngineClientTests use)
/// against <see cref="MacParseEngineHost"/> on a real Mac: a ping, a deep stack on the thread pool, a stack overflow,
/// a request past its time limit, and memory past D-219's cap — each must end as the kit expects, and the engine must
/// answer again afterwards.
/// </summary>
internal static class MacEngineProbe
{
    public static void Run()
    {
        try
        {
            var host = new MacParseEngineHost();
            host.EngineEnvironment["CHVD_ENGINE_TESTS"] = "1";
            MacSmoke.Log("enginehost has-engine=" + (host.HasEngine ? 1 : 0));
            using var engine = new EngineConnection(host, EnginePdfReader.Desktop);
            Step(engine, "ping", EngineWire.Ping, null, 30_000);
            Step(engine, "ping-again", EngineWire.Ping, null, 30_000);
            Step(engine, "depth-4MB-pool", EngineWire.TestDepth, 4_000, 30_000);
            Step(engine, "depth-12MB-pool", EngineWire.TestDepth, 12_000, 30_000);
            Step(engine, "after-depth", EngineWire.Ping, null, 30_000);
            Step(engine, "overflow", EngineWire.TestCrash, 1, 30_000);
            Step(engine, "after-overflow", EngineWire.Ping, null, 30_000);
            Step(engine, "failfast", EngineWire.TestCrash, 0, 30_000);
            Step(engine, "after-failfast", EngineWire.Ping, null, 30_000);
            Step(engine, "spin-over-limit", EngineWire.TestSpin, 60_000, 800);
            Step(engine, "after-spin", EngineWire.Ping, null, 30_000);
            Step(engine, "allocate-1800MB", EngineWire.TestAllocate, 1800, 60_000);
            Step(engine, "after-allocate", EngineWire.Ping, null, 30_000);
            MacSmoke.Log($"enginehost engines-started={MacParseEngineHost.Started} stops={engine.Stops} last-dying=\"{engine.LastDyingLine}\"");
        }
        catch (Exception ex)
        {
            MacSmoke.Log("enginehost failed " + ex.GetType().Name + ": " + ex.Message);
        }

        MacSmoke.Log("enginehost done");
    }

    private static void Step(EngineConnection engine, string what, byte op, int? amount, int limitMs)
    {
        byte[] payload = amount is { } a
            ? System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new TestRequest(a), typeof(TestRequest), EngineJson.Default)
            : [];
        var clock = Stopwatch.StartNew();
        try
        {
            engine.SendAsync(op, payload, TimeSpan.FromMilliseconds(limitMs), what + ".pdf").GetAwaiter().GetResult();
            MacSmoke.Log($"enginehost {what}: answered in {clock.ElapsedMilliseconds} ms");
        }
        catch (EngineStoppedException e)
        {
            MacSmoke.Log($"enginehost {what}: stopped reason={e.Reason} after {clock.ElapsedMilliseconds} ms");
        }
        catch (Exception e)
        {
            MacSmoke.Log($"enginehost {what}: {e.GetType().Name}: {e.Message} after {clock.ElapsedMilliseconds} ms");
        }
    }
}
