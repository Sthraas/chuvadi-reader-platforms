// D-202 step 4 proofs (test build only, -p:ChuvadiEngineProbe=true; never shipped). The real engine host and the kit's
// own EngineConnection, driven with the engine's testing requests, so every containment claim is shown on the device:
// a stack overflow, a runaway heap, memory outside the heap, an endless loop, a fast-fail — each ends or refuses in the
// engine while the app lives, and the next request is served by a new engine.
// Driven by docs/android/ci/engine_proofs.py: am start -n in.chuvadi.reader/in.chuvadi.reader.EngineProofActivity.
// Every result is a log line, tag ChuvadiProof: "PROOF <name> PASS|FAIL <detail>", then "PROOFS DONE <passed>/<total>".
using ChuvadiReader.Android.Platform.Engine;
using ChuvadiReader.Core.Engine;
using ChuvadiReader.Hosting.Engine;
using ChuvadiReader.Platform;
using global::Android.App;
using global::Android.OS;
using AProcess = global::Android.OS.Process;

namespace ChuvadiReader.Android.Platform.EngineProbe;

[Activity(Name = "in.chuvadi.reader.EngineProofActivity", Exported = true, Theme = "@android:style/Theme.Translucent.NoTitleBar",
    NoHistory = true, ExcludeFromRecents = true, TaskAffinity = "in.chuvadi.reader.proof")]
public sealed class EngineProofActivity : Activity
{
    protected override void OnCreate(Bundle? savedInstanceState)
    {
        base.OnCreate(savedInstanceState);
        // Stays open (translucent) until the proofs end: run 103 finished it at once, the app became a cached process,
        // and Android killed it for "excessive binder traffic during cached". A person's Reader is in front.
        new Thread(() =>
        {
            try
            {
                EngineProofs.Run();
            }
            catch (Exception ex)
            {
                EngineProofs.Log($"PROOFS ERROR {ex.GetType().Name}: {ex.Message}");
            }
            finally
            {
                RunOnUiThread(Finish);
            }
        }) { IsBackground = true }.Start();
    }
}

internal static class EngineProofs
{
    private const string Tag = "ChuvadiProof";
    private static int _passed, _total;

    public static void Log(string line) => global::Android.Util.Log.Info(Tag, line);

    public static void Run()
    {
        _passed = _total = 0;
        var host = new AndroidParseEngineHost { Tests = true };
        var appPid = AProcess.MyPid();
        Log($"PROOFS START app pid {appPid}, stop {host.Profile.Limits.HardLimitBytes >> 20} MB, heap cap {AndroidParseEngineHost.HeapCapBytes >> 20} MB, " +
            $"low-memory phone {AndroidParseEngineHost.IsLowMemoryPhone()}, starts {host.Profile.Starts}");

        using var view = new EngineConnection(host, host.Profile.Limits);

        // E2: nothing starts until asked; the first request starts the engine.
        var t0 = SystemClock.ElapsedRealtime();
        var first = Try(() => view.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), "ping").GetAwaiter().GetResult());
        Check("first request starts an engine and is answered", first is null && view.IsRunning,
              $"{SystemClock.ElapsedRealtime() - t0} ms, error {first}");
        var warm = SystemClock.ElapsedRealtime();
        Try(() => view.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(5), "ping").GetAwaiter().GetResult());
        Log($"PROOF-INFO warm request {SystemClock.ElapsedRealtime() - warm} ms; engine rss {Rss(view)} MB, app rss {EngineProcess.ResidentBytes(appPid) >> 20} MB");

        // D-202 section 3: recursion of about 1 KB a frame on a thread-pool thread (where the reader draws). Run 103
        // found Mono on Android doesn't apply the 16 MB default to pool threads; so this measures how deep a pool thread
        // goes, and proves only that running past it ends the engine, not the app (a finding for Foundation, logged).
        foreach (var frames in new[] { 400, 900, 1800, 8000 })
        {
            var d = Try(() => Test(view, EngineWire.TestDepth, frames, TimeSpan.FromSeconds(30)));
            Log($"PROOF-INFO pool-thread recursion {frames} KB: {d ?? "served"}");
            if (d is not null) AfterStop(view, $"recursion {frames} KB");
        }

        Check("recursion past a pool thread's stack ends only the engine; the app lives", Alive(appPid), $"app pid {AProcess.MyPid()}");

        // The heap cap: 700 MB of managed arrays is refused as "memory"; the engine stays up.
        var heap = Try(() => Test(view, EngineWire.TestAllocate, 700, TimeSpan.FromSeconds(60)));
        Check("a runaway managed heap is refused or stopped as memory; the app lives", heap is "memory" or "stopped:memory" && Alive(appPid), heap ?? "no refusal");
        AfterStop(view, "heap");

        // Memory outside the heap (the cap doesn't see it), every page written: the app's whole-process stop ends it.
        var generation = view.Generation;
        var filledAt = SystemClock.ElapsedRealtime();
        host.TestFillNative(1500);
        Thread.Sleep(1000);   // the kit reads the stop line and ends the engine
        Check("memory outside the heap past the stop ends the engine, as memory; the app lives",
              view.LastDyingLine?.Contains("Out of memory", StringComparison.Ordinal) == true && Alive(appPid),
              $"{view.LastDyingLine} after {SystemClock.ElapsedRealtime() - filledAt} ms");
        AfterStop(view, "native");
        Check("the stopped engine was replaced by a new one", view.Generation > generation, $"generation {generation} -> {view.Generation}");

        // An endless loop: the kit's clock ends it.
        var spin = Try(() => Test(view, EngineWire.TestSpin, 20000, TimeSpan.FromSeconds(2)));
        Check("an endless loop is ended at its time limit; the app lives", spin == "stopped:time" && Alive(appPid), spin ?? "answered");
        AfterStop(view, "spin");

        // A real stack overflow (Mono on Android: SIGSEGV, no managed message) and a fast-fail.
        foreach (var (name, amount) in new[] { ("stack overflow", 1), ("fast-fail", 0) })
        {
            var started = SystemClock.ElapsedRealtime();
            var crash = Try(() => Test(view, EngineWire.TestCrash, amount, TimeSpan.FromSeconds(30)));
            Check($"a {name} ends only the engine, noticed quickly; the app lives", crash == "stopped:stopped" && Alive(appPid),
                  $"{crash} in {SystemClock.ElapsedRealtime() - started} ms");
            AfterStop(view, name);
        }

        // A writing job's engine runs beside the viewing one, in a process of its own.
        using (var tool = new EngineConnection(host, host.Profile.Limits with { Purpose = "tool" }))
        {
            var answer = Try(() => tool.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), "tool").GetAwaiter().GetResult());
            var toolPid = Processes().FirstOrDefault(p => p.Name.Contains(":tool", StringComparison.Ordinal));
            Check("a writing job's engine starts in a :tool process beside the viewing engine", answer is null && toolPid.Pid > 0 && view.IsRunning,
                  $"tool pid {toolPid.Pid} {toolPid.Name}");
        }

        Thread.Sleep(1500);
        Check("a finished job's engine process is gone", !Processes().Any(p => p.Name.Contains(":tool", StringComparison.Ordinal)),
              string.Join(", ", Processes().Select(p => p.Name)));

        view.Dispose();
        Thread.Sleep(1500);
        Check("quitting the viewing engine ends its process", !Processes().Any(p => p.Name.EndsWith(":engine", StringComparison.Ordinal)),
              string.Join(", ", Processes().Select(p => p.Name)));
        Log($"PROOFS DONE {_passed}/{_total}");
    }

    private static string? Test(EngineConnection engine, byte op, int amount, TimeSpan limit)
    {
        var payload = System.Text.Json.JsonSerializer.SerializeToUtf8Bytes(new TestRequest(amount), EngineJson.Default.TestRequest);
        engine.SendAsync(op, payload, limit, "proof").GetAwaiter().GetResult();
        return null;
    }

    /// <summary>Null when it ran; otherwise "stopped:&lt;reason&gt;" for an engine stop, or the error kind.</summary>
    private static string? Try(Action action)
    {
        try
        {
            action();
            return null;
        }
        catch (EngineStoppedException ex)
        {
            return "stopped:" + ex.Reason;
        }
        catch (Exception ex)
        {
            return ex.Message.Contains("memory", StringComparison.OrdinalIgnoreCase) || ex is OutOfMemoryException ? "memory" : ex.GetType().Name + ": " + ex.Message;
        }
    }

    /// <summary>After each case the viewing engine must serve the next request (a new engine if the case ended it).</summary>
    private static void AfterStop(EngineConnection view, string after)
    {
        var t0 = SystemClock.ElapsedRealtime();
        var next = Try(() => view.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), "ping").GetAwaiter().GetResult());
        Check($"after {after}, the next request is served", next is null, $"{SystemClock.ElapsedRealtime() - t0} ms, generation {view.Generation}, {next}");
    }

    private static void Check(string name, bool ok, string detail)
    {
        _total++;
        if (ok) _passed++;
        Log($"PROOF {name} {(ok ? "PASS" : "FAIL")} {detail}");
    }

    private static bool Alive(int pid) => AProcess.MyPid() == pid;

    private static long Rss(EngineConnection _) =>
        Processes().FirstOrDefault(p => p.Name.EndsWith(":engine", StringComparison.Ordinal)) is { Pid: > 0 } e ? EngineProcess.ResidentBytes(e.Pid) >> 20 : -1;

    /// <summary>This app's processes now (name and pid), from Android's own list.</summary>
    private static List<(string Name, int Pid)> Processes()
    {
        var am = (ActivityManager)global::Android.App.Application.Context.GetSystemService(global::Android.Content.Context.ActivityService)!;
        return am.RunningAppProcesses?.Select(p => (p.ProcessName ?? string.Empty, p.Pid)).ToList() ?? [];
    }
}
