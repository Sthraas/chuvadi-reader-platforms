# D-202 step 4 on Android: the parse engine in its own process

Started 14 Dec on Arun's word (D-249, choosing option (a) of FOR-ARUN-MORNING item 6). Built on Foundation's patch 44
(`platform/foundation-pr44`, PR #38), which has the host seam this needs (`IParseEngineHost.Profile`, W-13).

## What is built (host only; no shared file changed)

| Piece | Where | What it does |
|---|---|---|
| Engine services | `Platform/Engine/EngineServices.cs` | `ViewEngine` in `:engine`, `ToolEngine1`/`ToolEngine2` in `:tool1`/`:tool2`, none exported. One Binder call hands over three pipes; then `EngineServer.Serve` runs on them on a 16 MB thread, exactly as the desktop engine program does. One engine per process life: when it ends, the process ends itself. |
| Host | `Platform/Engine/AndroidParseEngineHost.cs` | The kit's `IParseEngineHost`: binds a fresh engine per start, returns the pipes as the kit's streams; Binder's death notice is `Exited`; `Kill` unbinds then ends the pid. The kit does the rest (limits, death, restart, back-off, reopening, the bar). |
| Start time | `Profile.Starts = FirstDocument` | E2: no engine until the first document. |
| Memory | csproj + engine | D-221: a 512 MB managed-heap cap (`MONO_GC_PARAMS=max-heap-size=512m`), and an engine whose whole resident size passes 768 MB (512 MB on a low-memory phone: 3 GB or less, or Android's low-RAM flag) ends itself, reading its own `/proc/self/status` every 100 ms (Android doesn't let the app read another process's: run 104). It tells the kit in the runtime's words ("Out of memory"), so the bar says "it needed too much memory". |
| Stacks | csproj | `System.Threading.DefaultStackSize` 16 MB for the runtime's own threads (the reader draws on a pool thread), as the desktop engine. Whether Mono honours it is proof 2 below. |
| AT-14 (C) | `DocumentImport` + host | When an Open with or a Share arrives, the viewing engine starts at once (`Prestart`), beside the copy and the Ui; the kit's first start takes it. E2 holds: still nothing without a document. The cold-open timeline has `engine-bind` and `engine-ready`. |
| Engine processes run no Reader | `MainApplication` | In `:engine`/`:tool*` it builds a bare MAUI app (as the probe measured: 45–48 MB PSS idle). |

## Status, 14 Dec

All built pieces proven: engine proofs 18/18 and the full suite on all four emulators (runs 114 and 115, head
fba6e6c); AT-14 (C) measured (run 112: the engine is ready before the Ui). AT-51 (Android Test R29/R30, "Home after a cold restart") diagnosed in runs 116–118: their
step navigated before Blazor was up; the restored tab is always there, and the engine costs a cold start nothing
(Home rendered 7.3 s vs 6.9 s median without it on phone 36, 9.5 vs 9.7 s on tablet 36). AT-53 (Find's count slow on tablets) is not the engine: the same 12-page Find is as fast or
faster with it (run 119). Cold start with a restored tab, runs 118 and 119 (10 each way): phone 7.9 s with the engine
against 7.2 s without, tablet 9.6 s against 9.9 s, all within the emulators' 6–15 s spread. Android Test's engine round (R31/R31b on 9383869, main 263d085): no app or engine crash or ANR on
all four; AT-53 closed by patch 47. Left:
Foundation taking P-14 (applied in the composition meanwhile), and D-221's real-phone measurements.

## Proofs

- **Test build, engine suite** (`engine_proofs.py`, `Platform/EngineProbe/EngineProofs.cs`, never shipped): the real host
  and the kit's own `EngineConnection` with the engine's testing requests: (1) the first request starts the engine; (2)
  8 MB of recursion on a pool thread; (3) a runaway heap refused as memory; (4) memory outside the heap past the stop,
  ended as memory; (5) an endless loop ended at its limit; (6) a stack overflow and (7) a fast-fail ending only the
  engine; a job's engine in `:tool1` beside the viewing one; and every engine process gone when quit. After each case
  the next request must be served, and the app's process must be the same.
- **Shipped build, full suite:** smoke: no `:engine` process on a fresh install before any document (E2); platform
  check 10: with documents open the engine runs as `:engine`; killed from outside, the next PDF opens and draws on a
  new engine in the same app process. Every earlier check now runs with documents read in the engine.
- `manifest-check.sh`: the three services in their processes, not exported; the proof activity never ships.

## Questions for Arun — **E-A and E-B decided (D-251, 14 Dec 11:26 IST): both (a)**

**E-A. The heap cap on low-memory phones (D-221 said 384 MB there). Decided (a), amending D-221.** Mono reads its heap cap once per app, from a
file built into the package, so it can't differ by phone, and it applies to the Reader's own process too.

| Option | For | Against |
|---|---|---|
| **(a) 512 MB heap everywhere; the per-phone whole-process stop (768 / 512 MB) does the low-memory job** | Big pages still open on mid-range phones; low-memory phones are still guarded by the stop | On a low-memory phone the heap can reach 512 MB before the stop ends it, not 384 |
| (b) 384 MB heap everywhere | The tightest guard | Large drawings fail on phones that could open them; the Reader's own process gets 384 MB too |
| (c) No heap cap; the stop alone | The Reader's own process is never capped | A fast allocation can overshoot between two readings; the probe saw a runaway take 43–54 other apps down without a cap |

**Lean (a)**, and I'll measure the Reader's own heap in the full suite, since it is capped too.

**E-B. Files by path, not as open handles (D-202 said "files passed as open handles"). Decided (a).** The engine runs as the app's
own user (D-198 note: an isolated process can't run .NET on Android today), and every document is already a working copy
in the app's own storage. So it opens the same path the desktop engine does.

| Option | For | Against |
|---|---|---|
| **(a) Paths, as the desktop** | No change to the shared contract; same code path as Windows and Linux | Only matters if Android ever gets an isolated engine |
| (b) Open handles | Ready for an isolated engine | A contract change in Foundation's kit for no gain now |

**Lean (a).**

**E-C (for Foundation; found in run 103). Pool threads keep Android's default stack. — Done by Foundation in patch 45 (D-252, `DeepWork`: opening, drawing and thumbnails on threads with a stated 16 MB stack on every runtime).** Mono on Android doesn't apply
`System.Threading.DefaultStackSize` to thread-pool threads: 8 MB of recursion on one ended the engine (SIGSEGV on ".NET TP
Worker"). It is contained (the app lived; the next request had a new engine in 0.2–2.4 s). Run 104 measured a pool
thread: 1,800 KB of recursion served, 8,000 KB ended the engine. Docs 2.4.0's known crashers need more than 256 KB and
load with 1 MB, so they are fine on Android; files deeper than that still stop the engine on Android only.

| Option | For | Against |
|---|---|---|
| **(a) Foundation: the engine does its library work on its own 16 MB threads, not the pool** (a small worker in `EngineServer`) | Same depth on every host, Mono or CoreCLR; doesn't rely on a runtime setting | A shared change in Foundation's engine |
| (b) Accept it on Android | Nothing to change | Deep but legitimate files stop the engine on Android only |
| (c) Wait for CoreCLR on Android (.NET 11 makes it MAUI's default) | No work now | Months away; Android ships on .NET 10 |

**Lean (a)**, as a low-priority ask to Foundation with run 104's depths: Android is already safe for the known crashers.

## Not in this step

- **D-221's tiles and size check** for pages bigger than about A2: shared rendering in the Ui and Core, Foundation's
  with Mobile UI; the measurements on a real mid-range and a low-memory phone need the real devices (FOR-ARUN item 4).
- **Option (iii) of the D-198 note** (binding the engine at low priority) is not needed with a cap and a stop; I'll
  measure it only if the low-memory killer shows up in Android Test's rounds.
