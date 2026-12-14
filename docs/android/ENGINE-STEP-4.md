# D-202 step 4 on Android: the parse engine in its own process

Started 14 Dec on Arun's word (D-249, choosing option (a) of FOR-ARUN-MORNING item 6). Built on Foundation's patch 44
(`platform/foundation-pr44`, PR #38), which has the host seam this needs (`IParseEngineHost.Profile`, W-13).

## What is built (host only; no shared file changed)

| Piece | Where | What it does |
|---|---|---|
| Engine services | `Platform/Engine/EngineServices.cs` | `ViewEngine` in `:engine`, `ToolEngine1`/`ToolEngine2` in `:tool1`/`:tool2`, none exported. One Binder call hands over three pipes; then `EngineServer.Serve` runs on them on a 16 MB thread, exactly as the desktop engine program does. One engine per process life: when it ends, the process ends itself. |
| Host | `Platform/Engine/AndroidParseEngineHost.cs` | The kit's `IParseEngineHost`: binds a fresh engine per start, returns the pipes as the kit's streams; Binder's death notice is `Exited`; `Kill` unbinds then ends the pid. The kit does the rest (limits, death, restart, back-off, reopening, the bar). |
| Start time | `Profile.Starts = FirstDocument` | E2: no engine until the first document. |
| Memory | csproj + host | D-221: a 512 MB managed-heap cap (`MONO_GC_PARAMS=max-heap-size=512m`), and the app ends an engine whose whole resident size passes 768 MB (512 MB on a low-memory phone: 3 GB or less, or Android's low-RAM flag), read from `/proc/<pid>/status` every 100 ms. The kit is told in the runtime's words ("Out of memory"), so the bar says "it needed too much memory". |
| Stacks | csproj | `System.Threading.DefaultStackSize` 16 MB for the runtime's own threads (the reader draws on a pool thread), as the desktop engine. Whether Mono honours it is proof 2 below. |
| Engine processes run no Reader | `MainApplication` | In `:engine`/`:tool*` it builds a bare MAUI app (as the probe measured: 45–48 MB PSS idle). |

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

## Questions for Arun (options and lean; I carry on with the lean)

**E-A. The heap cap on low-memory phones (D-221 said 384 MB there).** Mono reads its heap cap once per app, from a
file built into the package, so it can't differ by phone, and it applies to the Reader's own process too.

| Option | For | Against |
|---|---|---|
| **(a) 512 MB heap everywhere; the per-phone whole-process stop (768 / 512 MB) does the low-memory job** | Big pages still open on mid-range phones; low-memory phones are still guarded by the stop | On a low-memory phone the heap can reach 512 MB before the stop ends it, not 384 |
| (b) 384 MB heap everywhere | The tightest guard | Large drawings fail on phones that could open them; the Reader's own process gets 384 MB too |
| (c) No heap cap; the stop alone | The Reader's own process is never capped | A fast allocation can overshoot between two readings; the probe saw a runaway take 43–54 other apps down without a cap |

**Lean (a)**, and I'll measure the Reader's own heap in the full suite, since it is capped too.

**E-B. Files by path, not as open handles (D-202 said "files passed as open handles").** The engine runs as the app's
own user (D-198 note: an isolated process can't run .NET on Android today), and every document is already a working copy
in the app's own storage. So it opens the same path the desktop engine does.

| Option | For | Against |
|---|---|---|
| **(a) Paths, as the desktop** | No change to the shared contract; same code path as Windows and Linux | Only matters if Android ever gets an isolated engine |
| (b) Open handles | Ready for an isolated engine | A contract change in Foundation's kit for no gain now |

**Lean (a).**

**E-C (for Foundation; found in run 103). Pool threads keep Android's default stack.** Mono on Android doesn't apply
`System.Threading.DefaultStackSize` to thread-pool threads: 8 MB of recursion on one ended the engine (SIGSEGV on ".NET TP
Worker"). It is contained (the app lived; the next request had a new engine in 0.6 s), but the deep files that 16 MB
makes safe on the desktop would stop the engine on Android. The proofs now measure how deep a pool thread goes.

| Option | For | Against |
|---|---|---|
| **(a) Foundation: the engine does its library work on its own 16 MB threads, not the pool** (a small worker in `EngineServer`) | Same depth on every host, Mono or CoreCLR; doesn't rely on a runtime setting | A shared change in Foundation's engine |
| (b) Accept it on Android | Nothing to change | Deep but legitimate files stop the engine on Android only |
| (c) Wait for CoreCLR on Android (.NET 11 makes it MAUI's default) | No work now | Months away; Android ships on .NET 10 |

**Lean (a)**, as an ask to Foundation with the measured depths once run 104 has them.

## Not in this step

- **D-221's tiles and size check** for pages bigger than about A2: shared rendering in the Ui and Core, Foundation's
  with Mobile UI; the measurements on a real mid-range and a low-memory phone need the real devices (FOR-ARUN item 4).
- **AT-14 (C)**, binding the engine as soon as an Open with arrives (before the Ui), next, with the cold-open timeline
  extended by the engine's stages.
- **Option (iii) of the D-198 note** (binding the engine at low priority) is not needed with a cap and a stop; I'll
  measure it only if the low-memory killer shows up in Android Test's rounds.
