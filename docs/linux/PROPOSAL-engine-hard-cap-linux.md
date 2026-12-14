# Proposal to Foundation: E-1, the engine's hard memory cap on Linux (D-240 1)

> **Status, 14 Dec:** Taken: in patch 44 (Reader main 5b1efb8, build log §78); the engine shows `Max data size 1610612736`. Kept as a record; not to be applied.

Linux chat, 3 Dec, on `platform/linux` with Reader main `6ca4c94` (patch 38). Arun's decision D-240 1: option B now.
The engine sets the kernel's data limit (`RLIMIT_DATA`) on itself, at D-219's hard cap, after a measurement; a
cgroup cap (C) comes later. Shared engine and host-kit code, so here as an exact diff.

## Why
On Windows each engine sits in a job object capped at `EnginePdfReader.Desktop.HardLimitBytes` (1.5 GiB), native
memory included. On Linux only the managed heap was capped (`DOTNET_GCHeapHardLimit`, 1 GiB): memory a library takes
outside .NET wasn't capped at all.

## The change
- `ProcessParseEngineHost`: off Windows, passes `HardLimitBytes` to the engine as `CHVD_ENGINE_HARD_LIMIT` (the same
  number the Windows job uses; no second copy of 1.5 GiB).
- `ChuvadiReader.Engine/Program.cs`, Linux branch beside `PR_SET_PDEATHSIG`: `setrlimit(RLIMIT_DATA, limit, limit)`.
  A request past the cap fails as "memory" and the engine stays up, as the heap cap's refusal already does.
- Test hook `EngineWire.TestNativeAllocate` (64 MB `malloc` blocks, test engines only, like `TestAllocate`), and a test:
  the engine's `/proc/<pid>/limits` shows 1610612736, and 2 GB outside the heap is refused as "memory" by the same
  engine. With the limit switched off the test fails ("Max data size unlimited").

## The measurement (this machine, 2 vCPU, 8 GB; UI-test build)
`RLIMIT_DATA` counts what the engine *reserves* (private writable mappings), not what it touches, so the runtime's own
reservations count. The engine's peak `VmData` through the heaviest UI steps (36: 12 open files; 36a: a 400-page PDF
paged fast; 36c: a 5-sheet CAD drawing drawn in full; 36d):

| | Engine VmData peak | VmRSS peak | Steps |
|---|---|---|---|
| No limit | 786 MB | 640 MB | 36c, 36d pass (36a, 36b: the known engine findings) |
| `RLIMIT_DATA` 1.5 GiB | 823 MB | 679 MB | the same, every step the same way |

About half the cap at the heaviest, so ample room; the 512 MB that broke the runtime in the D-198 helper tests was a
cap below the GC's own reservation, not this one. Host kit 112/112 and Linux 111/111 with the cap on; the solution
builds with no warnings. The change is Linux-only: as far as I know macOS doesn't enforce `RLIMIT_DATA` on memory mapped the way .NET
and `malloc` map it, so Mac keeps the heap cap until the Mac chat measures its own option.

```diff
diff --git a/src/ChuvadiReader.Core/Engine/EngineServer.cs b/src/ChuvadiReader.Core/Engine/EngineServer.cs
index 4659cf8c..2b8b1a63 100644
--- a/src/ChuvadiReader.Core/Engine/EngineServer.cs
+++ b/src/ChuvadiReader.Core/Engine/EngineServer.cs
@@ -18,6 +18,7 @@ public sealed partial class EngineServer
     private readonly Dictionary<int, IPdfSession> _sessions = new();
     private readonly bool _tests;
     private readonly List<byte[]> _held = new();
+    private readonly List<IntPtr> _nativeHeld = new();   // TestNativeAllocate: memory taken outside .NET, as a library's native code would
     private int _nextId;
 
     /// <param name="tests">Honour the testing requests (deep recursion, allocation, spin, crash). Only the tests and
@@ -119,7 +120,7 @@ public sealed partial class EngineServer
                 return [];
             }
 
-            case >= EngineWire.TestDepth and <= EngineWire.TestCrash when _tests:
+            case >= EngineWire.TestDepth and <= EngineWire.TestNativeAllocate when _tests:
                 return Test(op, EngineWire.Read<TestRequest>(payload).Amount);
             default:
                 throw new InvalidDataException($"Unknown engine request {op}.");
@@ -163,11 +164,24 @@ public sealed partial class EngineServer
             case EngineWire.TestAllocate:
                 for (var i = 0; i < amount; i++) _held.Add(GC.AllocateUninitializedArray<byte>(1024 * 1024));
                 foreach (var b in _held) b[0] = 1;
+                return [];
+            case EngineWire.TestNativeAllocate:
+                // E-1 (D-240): memory outside the managed heap, in 64 MB blocks, which the heap cap doesn't see. Under
+                // the Linux engine's RLIMIT_DATA a block past the cap is refused (malloc returns null), which .NET
+                // reports as OutOfMemoryException: the "memory" answer, and the engine stays up.
+                for (var i = 0; i < (amount + 63) / 64; i++)
+                {
+                    var block = System.Runtime.InteropServices.Marshal.AllocHGlobal(64 * 1024 * 1024);   // malloc on Linux
+                    System.Runtime.InteropServices.Marshal.WriteByte(block, 1);
+                    _nativeHeld.Add(block);
+                }
+
                 return [];
             case EngineWire.TestSpin:
                 var until = Environment.TickCount64 + amount;
                 while (Environment.TickCount64 < until) { }
                 return [];
+            case EngineWire.TestCrash:
             default:
                 if (amount == 0) Environment.FailFast("Engine test crash.");
                 Recurse(int.MaxValue);   // a real stack overflow: can't be caught; the process ends
diff --git a/src/ChuvadiReader.Core/Engine/EngineWire.cs b/src/ChuvadiReader.Core/Engine/EngineWire.cs
index 3bd80d5b..cb3fcf1d 100644
--- a/src/ChuvadiReader.Core/Engine/EngineWire.cs
+++ b/src/ChuvadiReader.Core/Engine/EngineWire.cs
@@ -17,7 +17,7 @@ public static class EngineWire
 
     /// <summary>Testing only: recurse this deep on a thread-pool thread (proves the 16 MB stacks); allocate this
     /// many MB and hold it (proves the heap cap); spin this many ms (proves the time limit).</summary>
-    public const byte TestDepth = 60, TestAllocate = 61, TestSpin = 62, TestCrash = 63;
+    public const byte TestDepth = 60, TestAllocate = 61, TestSpin = 62, TestCrash = 63, TestNativeAllocate = 64;
 
     public const byte Ok = 0x80, Failed = 0x81;
 
diff --git a/src/ChuvadiReader.Engine/Program.cs b/src/ChuvadiReader.Engine/Program.cs
index 14fb5420..d715be7f 100644
--- a/src/ChuvadiReader.Engine/Program.cs
+++ b/src/ChuvadiReader.Engine/Program.cs
@@ -35,7 +35,8 @@ public static partial class Program
 
     /// <summary>Windows: no fault dialog and no error-reporting round (a dying process was held 5–7 s while it ran,
     /// section 12). Linux: the kernel ends the engine the moment the app dies (PR_SET_PDEATHSIG), and an engine whose
-    /// app has already gone ends at once.</summary>
+    /// app has already gone ends at once; and the whole process is capped (RLIMIT_DATA, E-1/D-240), as the Windows job
+    /// object caps it: memory a library takes outside .NET counts too.</summary>
     private static void Quieten()
     {
         try
@@ -55,6 +56,15 @@ public static partial class Program
                 {
                     Environment.Exit(3);   // the app died before the line above took effect
                 }
+
+                // E-1 (D-240): D-219's hard cap on everything the engine reserves (heap, native, stacks). A request
+                // past it fails as "memory" and the engine stays up. Measured: 786 MB at most on the heaviest UI steps.
+                if (ulong.TryParse(Environment.GetEnvironmentVariable("CHVD_ENGINE_HARD_LIMIT"), out var hard) && hard > 0)
+                {
+                    const int RLIMIT_DATA = 2;
+                    var limit = new RLimit { Current = hard, Max = hard };
+                    _ = setrlimit(RLIMIT_DATA, ref limit);
+                }
             }
         }
         catch (Exception ex) when (ex is DllNotFoundException or EntryPointNotFoundException)
@@ -74,4 +84,14 @@ public static partial class Program
 
     [LibraryImport("libc")]
     private static partial int getppid();
+
+    [StructLayout(LayoutKind.Sequential)]
+    private struct RLimit
+    {
+        public ulong Current;
+        public ulong Max;
+    }
+
+    [LibraryImport("libc", SetLastError = true)]
+    private static partial int setrlimit(int resource, ref RLimit limit);
 }
diff --git a/src/ChuvadiReader.Hosting/Engine/ProcessParseEngineHost.cs b/src/ChuvadiReader.Hosting/Engine/ProcessParseEngineHost.cs
index fa9bdb4f..ad3c559b 100644
--- a/src/ChuvadiReader.Hosting/Engine/ProcessParseEngineHost.cs
+++ b/src/ChuvadiReader.Hosting/Engine/ProcessParseEngineHost.cs
@@ -40,6 +40,12 @@ public sealed partial class ProcessParseEngineHost : IParseEngineHost
         };
         // The runtime reads its settings as hex without "0x".
         if (start.HeapLimitBytes > 0) info.Environment["DOTNET_GCHeapHardLimit"] = start.HeapLimitBytes.ToString("x");
+        // E-1 (D-240): on Linux the engine sets its own hard cap (RLIMIT_DATA) from this; Windows uses a job object.
+        if (start.HardLimitBytes > 0 && !OperatingSystem.IsWindows())
+        {
+            info.Environment["CHVD_ENGINE_HARD_LIMIT"] = start.HardLimitBytes.ToString(System.Globalization.CultureInfo.InvariantCulture);
+        }
+
         info.Environment["CHVD_ENGINE_PARENT"] = System.Environment.ProcessId.ToString(System.Globalization.CultureInfo.InvariantCulture);
         foreach (var (k, v) in Environment) info.Environment[k] = v;
 
diff --git a/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs b/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs
index fbb56ccf..1a3e7ad8 100644
--- a/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs
+++ b/tests/ChuvadiReader.Hosting.Tests/EngineClientTests.cs
@@ -146,6 +146,32 @@ public class EngineClientTests
         Assert.Equal(generation, engine.Generation);   // the same engine answered: refused, not ended
     }
 
+    [Fact]
+    public async Task On_Linux_memory_outside_the_heap_is_refused_under_the_hard_cap_and_the_engine_stays_up()
+    {
+        // E-1 (D-240): the heap cap doesn't see memory a library takes outside .NET; on Linux the engine's own
+        // RLIMIT_DATA (D-219's 1.5 GB) does, as the job object does on Windows.
+        if (!OperatingSystem.IsLinux()) return;
+        using var reader = new EnginePdfReader(Host(tests: true), new PageImages(), new Owner());
+        var engine = reader.Engine!;
+        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
+        var generation = engine.Generation;
+
+        var limits = File.ReadAllLines($"/proc/{EngineProcessId()}/limits").Single(l => l.StartsWith("Max data size"));
+        Assert.Contains((3L << 29).ToString(System.Globalization.CultureInfo.InvariantCulture), limits);
+
+        var stopped = await Assert.ThrowsAsync<EngineStoppedException>(() =>
+            engine.SendAsync(EngineWire.TestNativeAllocate, Json(new TestRequest(2048)), TimeSpan.FromSeconds(30), "big.pdf"));   // 2 GB against 1.5 GB
+        Assert.Equal("memory", stopped.Reason);
+        await engine.SendAsync(EngineWire.Ping, [], TimeSpan.FromSeconds(30), null);
+        Assert.Equal(generation, engine.Generation);   // the same engine answered: refused, not ended
+    }
+
+    private static int EngineProcessId() =>
+        System.Diagnostics.Process.GetProcessesByName("ChuvadiReader.Engine")
+            .Where(p => { try { return File.ReadAllText($"/proc/{p.Id}/stat").Split(')')[1].Split(' ')[2] == Environment.ProcessId.ToString(System.Globalization.CultureInfo.InvariantCulture); } catch { return false; } })
+            .OrderByDescending(p => p.StartTime).First().Id;
+
     [Fact]
     public async Task A_file_that_stops_the_engine_twice_says_it_does_so_each_time()
     {
```
