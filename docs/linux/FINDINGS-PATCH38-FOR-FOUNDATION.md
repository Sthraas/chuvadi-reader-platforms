# Patch 38 on Linux: findings for Foundation (3 Dec)

> **Status, 24 Dec:** 10 (missing-engine bar on Linux): Foundation took lean A (build log 165); Linux adds the forward at the patch 50 merge. 9 (patch 49 crash-test flake): Foundation found no path from piece 3 to the test's reopen (their build log 162), agreed B; watched on CI after patch 49 merges. Earlier: 1 (36a), 2 (36b), 5 (36c relief), 3 and 6 (flaky tests) taken in patch 43; 7 (Windows tests)
> fixed in patch 44; 4 (B-43 on Windows) with Foundation; **8 closed: fixed by patch 48 (Reader main `a14b137`, D-259,
> option B2); on Linux 22 Dec the full UI pass's 36c runs its relief and keeps nothing (last section).**

Linux chat, `platform/linux` with Reader main `6ca4c94` merged. The Linux-only bug (the engine killed when its
starting pool thread retired) is fixed in the Linux host (`LinuxParseEngineHost`, build log §70). These four are
in shared code or on Windows.

## 1. The page just drawn is dropped after a jump (UI step 36a): exact diff
`PROPOSAL-engine-keep-near.md`: one line in `EngineSession` and a test. With it 36a passes 3 of 3.

## 2. The next file waits behind an abandoned render (UI step 36b)
Step 36b closes a CAD drawing's tab while sheet 1 is still drawing, then opens another file: the next file must draw
within 2 s. With the engine: 9.7 s, 0.3 s, 9.2 s in three runs alone, and 3.3 s in the full pass (it depends on whether
the sheet was still drawing at the close). Without the engine: 0.3 s every time.

Why: the engine answers one request at a time, and a render already sent can't be stopped (`EngineConnection`: "a
request already sent is answered and its answer dropped"). The closed tab's sheet keeps the engine busy for several
seconds, and the next file's open waits for its turn. In the app's own reader the closed document's render was
dropped and the next file went at once (fifteenth patch, D-152).

| Option | For | Against |
|---|---|---|
| A. A cancel on the wire: the engine reads requests on its own thread while one runs, and a Cancel (or Close) for that document stops its render through the reader's token | Same behaviour as before the engine; small for renders, which already take a token | The engine stops being strictly one-at-a-time; needs care with the session dictionary |
| B. On closing a tab whose render has run past ~1 s, end the engine and start a new one (other files reopen by themselves) | Uses what is there (restart and quiet reopen already work, 0.4 s here) | Costs a restart and the other tabs' reopen; crude |
| C. Accept for step 1; fix with step 2's per-job engines | No work now | A visible wait of several seconds after closing a heavy drawing |

Lean: A (B as a stop-gap if A is not for this round).

## 3. Windows CI: the crash test missed the dying line once
On push `61d2a524` (Linux only; shared code identical to `6ca4c94`), `shared (windows-latest)` failed one test:
`EngineClientTests.A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back`, `Assert.Contains`
"Stack overflow" in `""`. The engine's exit was seen before its stderr line was read (`LastDyingLine` still empty).
A race in the test or in `WatchErrors` versus `Exited`; it passed on the other runners. Worth a wait for the error
stream's end before reading `LastDyingLine`, or the test accepting an exit as the notice.

## 4. B-43 on Windows: an escaped link opens without asking
Linux Test's B-43: the first Markdown file after start misses its link handler, so a click becomes a navigation.
The Linux host now asks first (`EscapedLinkGuard`, same question as `ViewerBase.OnExternalLink`). The Windows host
leaves such a navigation to BlazorWebView's default (`UrlLoadingStrategy.OpenExternally`), which opens the browser at
once: the same escape, not yet seen there. Suggest the same question on Windows (handle `UrlLoading`, set
`OpenInWebView`/cancel, and ask), and the Markdown view's root fix (option B in Linux Test's B-43).

## 5. The app keeps ~100 MB after closing a drawing: its memory relief no longer runs (UI step 36c)
Step 36c opens a 5-sheet CAD drawing, draws every sheet, closes it, and wants the app back within 100 MB of before.
The UI tests now count the engine apart from WebKit (it is a child of the app and was being added to "web").
Alone, on this machine:

| | App before | With 5 sheets | After closing | Relief passes | Engine before / with / after |
|---|---|---|---|---|---|
| Engine on | 263 MB | 359 MB | 359 MB (30 s) · 378 MB (90 s, another run) | 0 | 27 / 508 / 60 MB |
| `CHVD_NO_ENGINE=1` | 260 MB | 1,353 MB | 275 MB | 1 | — |

The engine gives its memory back well. The app keeps what the engine session left behind (the drawn pages' text and
images that came back over the wire), because closing an `EngineSession` never asks for the memory relief that a
heavy close in the app's own reader asks for. The step sits on its line: 106 MB kept on CI x64 (failed), 96 MB here
(passed). Suggest `EngineSession.Dispose` request the same relief when its pages were heavy (as the app's reader
decides today), so the app's managed heap is collected and the Linux host's glibc trim runs after it.

### 3, again (push `a8fb5037`): another Windows engine test, timing
`shared (windows-latest)` failed a different test this time:
`EngineClientTests.A_request_past_its_time_ends_the_engine_and_the_next_one_works`, "7250 ms" against its 4 s
limit. The stopwatch starts before the engine does, so it also counts the engine's cold start, which is slow on the
Windows runner. Suggest starting the clock after a Ping (engine already up), or allowing for the start. The other
runners (Linux x64 and ARM64, macOS) passed both tests. Linux CI on the same push: 127/129 on both architectures,
only 36a and 36b; 36c passed, the engine 554 MB → 70 MB after closing the drawing.

## 6. The single-instance test now flakes on Linux CI (since patch 38)
`SingleInstanceTests.The_background_claim_gives_the_same_answer` failed on push `c0bff359` on both Linux runners
(x64 in the Linux workflow, ARM64 in `shared`): `(Primary, Standalone)` where `(Primary, HandedOver)` is expected. It
also failed once here when every test project ran at once, and passes 8 of 8 alone. The hand-over waits 1.5 s for the
first instance's answer (`DesktopSingleInstance.AckWait`); patch 38's engine tests run in parallel in their own
collection (`[Collection("Engine")]`) and start real engines, crash and memory-bomb cases included, which on a
2-core runner can push the answer past 1.5 s. Suggest putting `SingleInstanceTests` in the same collection as the
engine tests (so they don't run side by side), or giving the tests a longer wait than the app's. The app's own 1.5 s
is not in question: nothing else runs beside it at start.

### 6, update (D-240 2, 3 Dec)
Arun's D-240 (2) has the running copy wait 5–6 s instead of 1–1.5 s, with the fix for a listener that can stop for
good. That should also end this flake (it missed a 1.5 s answer beside the engine tests); I'll check it when that
patch reaches Linux. Finding 3 (the Windows crash test missing the dying line) recurred on push `4977b938`.

## 7. After patch 43: two engine tests fail on every Windows run (4 Dec)
On the platform repo's `shared (windows-latest)` job, both on push `677191f3` (c3d8452) and on `08950d89` (38c40fe,
with patch 43's 1 s wait for the dying line):
- `EngineClientTests.A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back`: `Assert.Contains`
  "Stack overflow" in `""`: no dying line at all, even after the wait. On the Windows runner the engine's stack
  overflow text doesn't seem to reach its error stream (the runtime may write it elsewhere, or the job object ends the
  process first); worth checking what Windows prints there, or accepting the exit code as the notice on Windows.
- `EngineJobTests.The_apps_state_crosses_to_a_job_and_what_it_adds_comes_back`: `Assert.True` false after 6 ms.
Both pass on Linux x64, Linux ARM64 and macOS. Not Linux code; for Foundation and the Windows chat.

## 8. After patch 44/45: 36c sits on its line again; the engine close's relief seems to undercount (14 Dec)
CI x64 on `b32199e7` (patch 45): 36c failed, the app 337 → 446 → 439 MB 91 s after closing the 5-sheet drawing (102 MB
kept; the line is 100), **relief passes: 0**; the engine itself 83 → 535 → 84 MB. Locally the same build keeps 86 MB and
passes; ARM64 passed. So patch 43's relief-on-engine-close doesn't run for this drawing, and what the app keeps lands
right on the test's line, runner by runner.

Why, as far as I can tell (not measured inside the app): `EngineSession` asks for relief when the bytes it *received*
reach `MemoryRelief.HeavyBytes` (64 MB, `ReaderMemory.AfterClose(_received, 0)`). The app keeps those pages as .NET
strings (UTF-16, about twice the bytes received) plus the image copies, so a file received as somewhat under 64 MB can
hold about 100 MB in the app, and no relief runs.

| Option | For | Against |
|---|---|---|
| A. Count what the session holds in the app, as the app's reader does (SVG characters × 2 plus image bytes), not the bytes received | Same rule as the in-app reader; this drawing gets its relief | A small change in `EngineSession`; needs a check that light files still don't trigger it |
| B. A lower line for engine sessions (say 32 MB received) | One constant | A second number to keep in step with the first |
| C. Widen 36c's line to 150 MB | No product change | Hides ~100 MB kept after every heavy drawing on Linux |

**Lean: A.** Not Linux code; for Foundation. 36c passes on most runs meanwhile.

### 8, after patch 47 (21 Dec): option A is in, the relief still doesn't run

Measured on `9e998b0b`'s UI-test build (patches 46 and 47), steps 36b then 36c, twice, with the relief count and the
app's memory read at the close, at 30 s and at 70 s (past the 65 s follow-up), then one test-only aggressive collection:

| | Run 1 | Run 2 |
|---|---|---|
| App before / with 5 sheets drawn | 297 / 388 MB | 298 / 385 MB |
| App 30 s / 70 s after closing | 385 / 387 MB | 386 / 386 MB |
| Relief passes at close / 30 s / 70 s | 0 / 0 / 0 | 0 / 0 / 0 |
| .NET heap at 70 s → after one aggressive collection | — | 80 MB → 14 MB |
| App after that collection | — | 323 MB (25 MB above before) |
| Engine before / with / 30 s after | 55 / 517 / 68 MB | 55 / 523 / 68 MB |

So the drawing's pages leave **80 MB of .NET heap** after the tab closes. A relief pass would give back about 63 MB
(the app would keep ~25 MB instead of ~87 MB), but none is asked for: patch 47's count (`EnginePdfReader.TakeImages`,
SVG characters × 2 plus image bytes) still comes to under `MemoryRelief.HeavyBytes` (64 MB) for this drawing. The heap
holds more than the count, likely the copies made on the way to the page (`svg.Replace` per image) and the Ui's
transport buffers, which are what the relief's second pass is there for. 36c passes (87 MB kept, line 100), but sits
close to the line on CI runners, as it did on 14 Dec.

| Option | For | Against |
|---|---|---|
| A2. At an engine session's close, ask for relief when the .NET heap has grown by ≥ 64 MB since the document opened (`GC.GetGCMemoryInfo().HeapSizeBytes`, read at open and at close) | Measures what is actually held, whatever path the copies took; no counting to keep in step; cheap (no collection) | Growth from other tabs counts too: at worst one extra relief, still spaced by `MinGap` |
| B. Lower the engine session's line to 32 MB of counted bytes | One constant | A second number; the next heavier path undercounts again |
| C. Leave it: 87 MB is under the line | No change | ~87 MB kept after every heavy drawing on Linux; 36c stays near its line on CI |

**Lean: A2.** Shared code (`ChuvadiReader.Hosting/Engine/EnginePdfReader.cs`), so for Foundation. A test for it: a
session whose pages grow the heap past the line but whose counted bytes stay under it still asks for relief at close.
Linux side, 21 Dec: 36c now reads the relief count after its 30 s wait, not when its wait loop ends.

### 8, with patch 48 piece 4 (21 Dec 18:00): still no relief; a lower line for engine closes does it

Dry run of `platform/foundation` `92c0c56f` (patch 48 pieces 1-4) on Linux, scratch worktree, never pushed: build clean,
Reader 547 passed / 10 skipped, host kit 222, Web Ui 61, Mobile Ui 16, Linux 119; UI steps 32, 36b, 36c pass. But 36c's
relief still doesn't run (0 passes, app 299 → 391 → 391 MB). A temporary trace at the engine session's close (scratch
only) shows why, 36c's drawing, five runs:

| At close | Values | Against 64 MB |
|---|---|---|
| Patch 47's count (`_received`) | 30 MB every run | under |
| Piece 4's growth (`GC.GetTotalMemory(false)` now − at open) | 40, 42, 42, 45, 47 MB | under |
| Heap size growth (`GetGCMemoryInfo().HeapSizeBytes`, 6 MB at open) | 57, 74, 75, 79 MB | either side |
| five-pages.pdf (light) for comparison | count 0, growth 3 MB | — |

Background collections free much of the drawing's text while it is open, so `GetTotalMemory` sees less than the heap
keeps; heap size moves with collection timing. No measure sits safely over 64 MB for this drawing, but every one is far
above a light file. **Proof that the relief then fixes 36c** (scratch: relief asked for at ≥ 32 MB of piece 4's growth):
1 relief pass, the app 297 → 394 → **295 MB** and 305 → 386 → **296 MB** 30 s after closing: nothing kept.

| Option | For | Against |
|---|---|---|
| B2. Engine close asks for relief when its count (`_received`) is ≥ 16 MB (keep piece 4's growth as a second trigger) | The count is exact and the same every run (30 MB here, 0 for light files): no dependence on collection timing; ~2× margin | A second line to keep beside `HeavyBytes` |
| A3. Engine close: piece 4's growth against a 32 MB line | Keeps piece 4's single measure | Measured 40–47 MB: ~25% margin, moving with collection timing |
| C. Leave it | No change | ~90 MB kept after each heavy drawing on Linux; 36c near its line on CI |

**Lean: B2** (deterministic, wide margin; the relief costs one ~74 ms collection, spaced 30 s apart). For a test: a session
whose count is 16-64 MB asks for relief at close; a light one (under 16 MB, little growth) doesn't. Shared code,
`ChuvadiReader.Hosting/Engine/EnginePdfReader.cs`, for Foundation.

### 8, with piece 4 amended (B2, `571395d0`): fixed on Linux (21 Dec 20:00)

Fresh scratch dry run of `platform/foundation` `571395d0` (patch 48 pieces 1-4, piece 4 as B2), never pushed: build clean;
Reader 547 passed / 10 skipped, host kit 224, Web Ui 61, Mobile Ui 16, Linux 119. UI steps 32, 36b, 36c twice, 7/7 each:
36c now gets **1 relief pass** and the app ends below where it started: 313 → 394 → **301 MB** and 300 → 391 → **277 MB**
30 s after closing (before: ~90 MB kept, 0 passes). The engine as before (57-63 → 529 → 69-70 MB).

### 8 closed (22 Dec): patch 48 merged

`platform/linux` `a867c2be` (Reader main `a14b137` merged), full UI pass 132/132: 36c app 345 → 482 → **286 MB** 30 s
after closing, relief passes 3 (all of the run's heavy closes); the engine 84 → 544 → 85 MB.

## 9. Patch 49 (piece 3?): the engine crash test fails now and then when the whole host-kit suite runs (23 Dec)

Dry run of `platform/foundation` `c6ef6b71` (patch 49 pieces 1-3, PR text `f672256a`) on Linux x64, scratch, never
pushed. Build clean; Reader, Web Ui, Mobile Ui and Linux tests pass. In the host kit,
`EngineClientTests.A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back` fails now and then:

```
EngineStoppedException : The reader stopped while reading it.
  at EngineConnection.SendAsync(...) EngineConnection.cs:line 139
```

| Run | Patch 49 (`c6ef6b71`) | Patch 48 head (`668df24a`) |
|---|---|---|
| Whole host-kit suite (incl. once inside the whole solution's tests) | **3 failed of 20** | 0 failed of 12 |
| `EngineClientTests` alone | 0 of 12 | 0 of 12 |

The patch 48 runs alternated with the patch 49 runs on the same machine, so both saw the same load. It never fails on
its own, only alongside the other test classes; Foundation's ubuntu CI job passed on `c6ef6b71`. Piece 3 is the only
engine change in patch 49 (reads now pass their file, jobs fingerprint their bytes, `EngineLedger`/`EngineConnection`/
`EngineViews`/`EngineJobRunner`). **Not proven new:** at ~15 %, 12 clean runs on patch 48 happen by chance about 1 time
in 7. Which line of the test throws I couldn't catch with a full trace (6 more runs all passed).

| Option | For | Against |
|---|---|---|
| A. Foundation looks before patch 49 merges: run the host kit in a loop (or under load) on `c6ef6b71`, and check whether piece 3's file-passing on reads can turn the post-crash reopen of `b.pdf` into a second stop | Catches it before it reaches every platform's CI | Some delay to patch 49 |
| B. Merge and watch CI | No delay | A ~15 % flake on every platform's shared test job if it's real |
| C. Linux runs a longer comparison first (30 full runs each) | Settles new-or-old | ~1.5 h of runner time |

**Lean: A.** Linux can do C on request.

**Update, 23 Dec 06:40 IST: option C done, and it doesn't reproduce.** 12 more alternating whole-suite runs per head
(8 one after the other, then 3 with both suites running at once for load, plus 1 from an earlier loop): **all passed on
both.** Totals: patch 49 **3 failed of 32**, patch 48 **0 of 24**. All three failures came early: the first two runs right
after building patch 49 (one inside the whole solution's test run) and the first run of the next series; none in the
26 runs since. At that rate 24 clean runs on patch 48 happen by chance about 1 time in 10, so it is **still not shown to
be new**, and no trace of the failing line was caught.

**Lean now B: merge and watch.** Nothing more Linux can show here; Foundation's ubuntu CI passed; if CI ever shows it,
the failing line will be in its log. Foundation may still want a look at whether piece 3 can turn the reopen after a
crash into a second stop (A).

## 10. Patch 50 piece 1: the missing-engine bar never shows on Linux unless Linux's host passes it on (24 Dec)

Patch 50 piece 1 (`cdb86c3e`) adds `IParseEngineHost.EngineMissing` with a default of `false`; only
`ProcessParseEngineHost` reports the real value. Linux's `LinuxParseEngineHost` wraps that host (D-202: it starts the
engine from its own thread) and passes on `HasEngine` and `Profile` but, being written before the member existed, not
`EngineMissing`. Measured on a scratch build of `platform/foundation` (patches 49 + 50 piece 1), five-pages.pdf, the
engine (`ChuvadiReader.Engine`, `.dll`) deleted from the build:

| Build | Engine present | Engine deleted |
|---|---|---|
| Patch 50 piece 1 as is | no bar | **no bar** (the file is read in the app) |
| + `LinuxParseEngineHost.EngineMissing => _inner.EngineMissing` | no bar | **bar shown**: "Chuvadi's protected reader is missing, so a damaged file could close Chuvadi. Reinstall to fix this." |

The change is Linux's own file, but it can't compile until patch 50 is on Reader main.

| Option | For | Against |
|---|---|---|
| A. Linux adds the one line, a unit test (forwarded from the inner host) and a UI step (engine deleted → bar, present → none) when patch 50 merges | Linux's own file; ready now | A gap until Linux merges patch 50 |
| B. Also: Foundation drops the interface default (`bool EngineMissing { get; }`), so any host that wraps another fails to build until it passes it on | Catches the same miss in any other wrapping host at build time | Every host adds a line (`=> false` where there is no engine) |

**Lean: A** (Linux does it at the merge); B is Foundation's call and would make A's line required.
