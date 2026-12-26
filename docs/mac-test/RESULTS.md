# Mac Test — results

Subject: `platform/mac` **7a65178** → c6d7705 → 00a5975 → 83207af → b790370 → dd67166 → 812079f → 0ea9f09 → a7be951 → 3bc7f68 → e2a1cc8 → … → 57400e56 → 3c5d0012 (signed off 30 Nov) → 40e92a94 → **a8dcea36** (M-30 open) → … → d8447986 (signed off 22 Dec) → cbdfa614 → **75c5f853** (signed off 26 Dec). Harness: `tests/mac/` + `.github/workflows/mac-test.yml` on `platform/mac-test`.
Runs (one each, read before the next — no retries):

| Round | Run | What changed in the harness |
|---|---|---|
| 0 | 42486517764 | first try — T1 passed up to the assembly-id step (my tool's NuGet config), probes skipped |
| 1 | 42487095203 | full plan; drove the app through the native menu bar and `open -a` |
| 2 | 42490785792 | menu bar and `open -a` found broken (M-01, M-02) → drive through ⌘O / ⌘K instead; quit-crash capture |
| 3 | 42494662734 | ⌘O found not to open a panel → the Open button; app stdout per launch; diagnostic exception build |
| 4 | 42517758923 | panel path set through Accessibility (typing into the Go-to field was lossy) → documents open; timing sets skipped |

## platform/mac 4a42528a (patch 43, Reader main 38c40fe, D-246; includes 39–42) — testing

platform/mac has been rebased onto main 38c40fe, which brings the NEW-1 hand-over, AT-46, the AT-50 desk menu, H-34/35/36, B-42 and HO33. The Mac chat's build 47211594644 is running.
The m30 run for a7ce881a was cancelled before it started, and m30 now runs on 4a42528a (47212055410). Then shared, all, p42 and rails run on 4a42528a. The sign-off will be for 4a42528a.
The rails run on a7ce881a (47201577364) was already going and is allowed to finish. It is the first look at Foundation's M-30 fix. Patch 43 doesn't change the rails' shell.js or shell.css.

### a7ce881a (patches 39–42, Reader main c3d8452, D-241 to D-244), including Foundation's M-30 fix

**rails 47201577364 (a7ce881a): Foundation's M-30 fix works on all three runners.**
- **rails, passes a to e:** 250 of 250 items acted on the first click on macOS 26, 15 and 15-Intel.
- **P29:** passes on all three runners.
- **P26:** passes on all three runners. **On 15-Intel the eye button now lists the hidden sheet on the first click**, and first_click_only_opened_rail no longer appears. Before the fix, it missed in 5 of 5 runs.
- The job is marked failed only because of the known Windows startup probe (global.json pin).
- The Mac chat's build 47211594644 on 4a42528a (patch 43) is green on all four of its runners. 412049fa is docs only.
- Runs on 4a42528a: m30 (47212055410) is running, then shared (47221544781), all, p42 and rails.

**m30 47212055410 (4a42528a, patch 43, with the fix):**
- **15-Intel:** all 12 variants act on the first click, **v7 and v9 included** (both missed before the fix). The M-30 trigger no longer bites there.
- **macOS 15:** all 12 act.
- **macOS 26:** 11 of 12 act. **v7 missed on both clicks.** This is new, so it is logged as **M-31 (to confirm)**: the rail was open and the item hovered, and a native help tag sat at the click point.
  It was seen once. rails pass e (the same trigger) passed on 26 on a7ce881a. m30 ×2 is queued after the planned runs to confirm or clear it.

**shared 47221544781 and all 47226030821 (4a42528a), read on 13 Dec after the pause:**
- **all:** macOS 26 has only the known T4.6/T4.9, and macOS 15 and 15-Intel pass everything. **No regression from patches 39–43.**
- **shared:** everything passes on 26 and 15. On **15-Intel, P26 fails: M-30 is back, with the fix in.** The first click on the eye button only opened the rail, and the second didn't act either (`screenshots/M-30-4a42528a-P26-15intel-after-fix.png`).
  The screenshot looks exactly like M-31 on 26: the rail is open, the item shows as hovered, and the click does nothing.
- **So the fix is not complete.** With it, P26 on 15-Intel passed once (a7ce881a) and failed once (4a42528a), and m30 v7 failed once on 26. **M-31 and M-30 are the same bug.**
- **My hypothesis, for Foundation (not yet proven):** on these VMs the click arrives as a *touch-type* pointer (M-29 showed mouse and touch twins). For a touch tap, WebKit dispatches mouseover first. If that hover makes visible content change, WebKit holds the click back and treats the tap as "hover only". That is iOS WebKit's content-change rule.
  The fix opens the rail on `pointerover`, which is a visible change, so the tap is swallowed. It also closes the rail on `pointerout`, which a touch pointer fires after every lift. So each tap reopens the rail, and each tap is swallowed again. That matches both clicks failing.
- **Run 49141913411** tests this, running m30 and P26 with a test-side event log on the rails (`tests/mac/patches/m31-rail-event-log.patch`, never shipped). It will show the pointer type, and whether `click` arrives after `pointerup`.
- **49141913411 never got to test: the build failed on restore (M-32).** A new NuGet advisory on Microsoft.Extensions.Validation 10.0.0 (NU1903, an error in Hosting and Mac) stops every build from 13 Dec, the Mac chat's too (49142085522 on 7b08ed84).
  The diagnostic runs again with NuGetAudit=false (test-side, diagnostic only) as **49145409734**.
- **49145409734:**
  - **macOS 26:** no miss. All 12 m30 variants act, and P26 passes.
    The log of a working click is all `pointerType=mouse`: pointerover → mouseover → pointerdown → mousedown → pointerup → mouseup → click, with the rail open (w=210).
  - **macOS 15:** the runner cancelled the job after 15 minutes, with no failed step.
  - **15-Intel:** the job never reached the app. Its test-tools step spent 1.5 h on `brew install poppler` and then failed.
    Homebrew dropped Intel bottles in Sept 2026, so it builds poppler from source, and the gobject-introspection build fails because python@3.15 has no pip.
    That is a harness problem, not an app result.
  - **Fix (9db1f6c1):** on x86_64, the harness installs qpdf alone and stands in for poppler's five commands with `tests/mac/pdfshim.py` (pypdf), test-side only.
  - **Re-run:** 49157078211.
- **49157078211 (event log): CAUSE FOUND.**
  - **15-Intel:** P26 missed again. The log shows **one physical click delivering two `click` events**: one from the twin mouse pointer (id 1) and one from the touch pointer. The eye toggle goes on and straight back off.
  - A working click on the same VM delivers exactly one `click`.
  - **macOS 26 and 15:** mouse only, one click each, no miss.
  - The Tools step on Intel took 39 min (qpdf built from source). Now replaced by qpdfshim (c28e0084).
  - Full write-up and fix suggestions: `evidence/M-30-event-log-49157078211.md`.
- **14 Dec: Foundation's patch 44 answers it.** It is on the foundation PR branch and not merged yet. The Mac chat put a runner-only copy in `docs/mac/trial-patch-44.patch`. It carries the NU1903 fix (M-32), and in shell.js `watchRails` it adds two things:
  - A touch hover makes no visible change.
  - A second click on the same control within 400 ms from a *different* pointer is dropped as the twin. A real double-click comes from one pointer and is left alone.
  That is exactly the suggested fix.
- **Early check (49180217328):** rails (passes a to e, then P29, then P26) on platform/mac 6a4337fb with trial-patch-44 applied test-side, normal NuGet audit. m30 and an event-log run follow. This is an early look, not the sign-off; the sign-off waits for patch 44 to be merged and built on platform/mac.
- platform/mac moved to **7b08ed84**: Mac D-202 C1, engine step 4 groundwork, which is off unless CHVD_MAC_ENGINE=1. It won't build until M-32 is fixed. Re-test once a green build of it exists.

platform/mac has been rebased onto main c3d8452. Its build, 47201227874, was still running at 21:00 UTC.
The patches bring M-30 option 2 (6741ddb: the rails open on `pointerover` and get the `open` class, so the first click acts), engine steps 2 and 3, NEW-4, D-226, the AT-40/44 Back fixes, the touch sizes and D-239.

Plan, one run pending at a time:
1. **rails** (47201577364): passes a to e, P29, and P26, which must now act on the first click on 15-Intel.
2. **m30** (47201688182): v7 and v9 must act on the first click on 15-Intel.
3. **shared**, then **all**.
4. **p42** (f4ed8354): NEW-4 (⌘O and ⌘P from the Find field), a p36 re-run (B-39 changed), and right-click.

The sign-off follows if everything passes on all three runners.

## D-255 (15 Dec, 00:14 IST) — patch 47 merged (Reader main 263d085)

- Coordinator: run the sign-off on Mac's patch 47 head; list **M-30** (intermittent, 15-Intel VM) and **M-34's macOS 26 remainder** as open items; run the M-30 event log with patch 47. Overnight rule applies.
- M-30 event log with patch 47: run 49364050922 (only=m31 = bisect + P26, trial 47 + rail event log on c622892b) — started while platform/mac takes patch 47.
- **Sign-off target: platform/mac d8447986** (patches 46 + 47 = Reader main 263d085, rebased; the trial patch dropped). Mac build 49364038235 on it queued at 00:15 IST.
- Sign-off series on d8447986, no test patches: only=p47 → p45 → shared → all → m30 → p42. only=p47: run 49368456053 — **cancelled before it started** (00:38 IST stop instruction to save usage).
- M-30 event log with patch 47, run 49364050922 (finished during the pause): **no miss** — bisect 12/12 and P26 pass on macOS 26 and 15-Intel; the macOS 15 leg left no results (no runner). 15-Intel P26 since patch 44: 10 pass, 2 fail.
- Sign-off on d8447986, so far:
  - only=p47 50777668448: **macOS 15 and 15-Intel all pass** (M-36 6/6, M-34 3/3, rails 250/250, P29, P26 — Intel P26 pass; P26's control step draws on both). macOS 26 leg never got a runner → p47 re-dispatched once (now also starting with the ten-files case).
  - only=p45 50788075780: **macOS 26 and macOS 15 all pass** (ten files 6/6, M-34 3/3, P26; macOS 26 P26 control step = the known M-34 remainder). **15-Intel: ten files round 0 (cold launch) saw 9 tabs**: the tab on screen was drawn only after 18.7 s (other rounds 4–5 s) and `many10.pdf` was not yet in the tab list; rounds 1–5 had all ten. The case stopped counting the moment the page was drawn, so a late tenth tab would not have been seen; harness 91e60acb now waits for both (up to 40 s) and records when each arrived. If the tenth file still goes missing, it becomes M-37. M-34 and P26 pass on Intel. No crash reports.
  - only=p47 re-run 50798564342 (harness 2b4aca26, now with ten files first): **macOS 26 and macOS 15 all pass**; **15-Intel all pass except P26 = M-30 once more** (Intel P26 since patch 44: 11 pass, 3 fail). **Ten files: all ten tabs and the drawn page in every round on all three, nothing missing** (cold launches 6.0–8.3 s for round 0, the rest 2.8–4.2 s). So the 9-tab reading in 50788075780 was the old case counting before a slow tenth tab arrived; not a bug. macOS 26 P26 control step = the known M-34 remainder. No crash reports.
  - only=shared 50809244793: **macOS 15 and 15-Intel all pass** (10 cases each, P26 included on Intel). macOS 26 leg never got a runner → shared re-dispatched once later.
  - only=all 50820596920: **clean on all three, same as the c622892b baseline** — macOS 15 and 15-Intel 17/17; macOS 26 32 cases with only the known T4.6/T4.9 harness items; its two WebKit crash reports are both the known M-18 path (Accessibility press in Settings, `_synthesizeMouseClick:`), recovered as designed (M-18 case passes). No app crash report (M-33 not seen).
  - only=shared re-dispatched for macOS 26: 50832739052 — **macOS 15 and 15-Intel 10/10 again**; the **macOS 26 leg was not acquired a second time** (GitHub). The shared cases on macOS 26 not covered elsewhere on d8447986 (M-27, stall, P25, T4.0d, M-08/09/10, M-14) passed on c622892b (49238110754), but patch 47 also changes engine and document code (EngineLedger, EngineConnection, DeepWork, UserProfileService, AppearanceSettings), not only the rail and Find handlers, so they need a macOS 26 run on d8447986. Plan: shared again after m30 and p42; the sign-off waits for a macOS 26 shared leg.
  - only=m30 50845186471: macOS 15 bisect 12/12; **15-Intel 11/12 — v7 (a drag in the app's previous launch) missed the first click and acted on the second**: M-30 again, the first bisect miss on Intel since patch 44 (P26 tally unchanged at 12 pass / 3 fail). macOS 26 leg not acquired (third macOS 26 leg in a row tonight; the Mac chat's own runs at 21:45 IST did get macOS 26). No crash reports.
  - only=p42 50857432399: **15-Intel 4/4 pass** (M-36 6/6, NEW-4 with the typing landing, P36, right-click). **Both Apple Silicon legs (macOS 26 and 15) not acquired** (GitHub).
  - only=shared 50891909171 (dispatched 01:58 IST 22 Dec, quieter hour): **all three legs ran. macOS 26: 10 cases, 9 pass + M-27 as info, the same as macOS 15 and 15-Intel and the c622892b baseline** (stall, P25, T4.0d, M-08/09/10, M-14, P26 all pass). macOS 15 and 15-Intel 10/10 again (Intel P26 pass: tally 13 pass / 3 fail). No crash reports. Windows startup red = known. Next: m30, then p42.
  - only=m30 50903644078 (~03:00 IST): **macOS 26 bisect 12/12**, no crash reports. **15-Intel 11/12 — v7 (drag in an earlier launch) missed the first click again**: second v7 miss on d8447986, the same M-30 pattern (open item per D-255). The macOS 15 leg got no runner (no steps, ended after 15 min); not needed, macOS 15 m30 was already 12/12 in 50845186471. Next: p42 (macOS 26 and 15 still missing).
  - only=p42 50915296780 (~04:02 IST): **4/4 on all three** (M-36 6/6, NEW-4, P36, right-click), no crash reports. **Every case has now run on all three runners on d8447986 → SIGN-OFF below.**
- **21 Dec 15:38 IST: RESUME** (coordinator, Arun's instruction). Mac build 49364038235 on d8447986 finished **green** (download link for the sign-off). Sign-off series restarts from only=p47.
- **00:38 IST, Arun via the coordinator: STOP.** Only the M-30 event-log run already in progress (49364050922) finishes; no new runs or work until told to resume. Check-ins every 60 min, look only. The sign-off series on d8447986 resumes from p47 when told.

## D-259 (22 Dec) — patch 48 + engine on by default (platform/mac cbdfa614)

Reader coordinator, 12:42 IST: patch 48 merged into Reader main as a14b137 (PR #42); the Mac takes it together with the engine on by default (Arun's (b)). platform/mac was rebased: src head **cbdfa61441ec8d32eaec5c324dbe190b6ab3b4bf**, docs on top (feeb4dd1, no src/ci change). **Mac build 50998177473 on cbdfa614: green on all four runners** (new download link). Patch 48: deep-work scheduling, two load-fair tests, Find re-open highlight (WT-40 (a)), an engine document's close weighed by heap growth. Engine on: PDFs are read in an engine process (the same program with `--chvd-engine … view`).

- **Harness for the engine (7dd401fd):** the app's processes and its engines are now told apart (`pids()` leaves out `--chvd-engine`), otherwise an engine starting or ending would read as a second app (P25) or as the app ending (rails `app_ended`). Quit also checks that no engine outlives the app. New suite **p48** = engine on + ten files + M-36 + WT-40 (a) + M-34 + rails + P29 + P26.
- **Harness trial 50998357376** (d8447986 + Mac's trial patch 48 + engine-on patch, runner-only): **macOS 15 and 15-Intel all pass** — one engine (`--chvd-engine 3 6 view`, already up at Home), one app process, page drawn, no engine after Quit; WT-40 (a) 2/2 (`page` shown on reopen, typing gives `five`); ten files 6/6; M-36 6/6; M-34 3/3; rails 250/250 (engines did not upset the counts); P29; P26 (Intel P26 pass: tally 14 pass / 3 fail). macOS 26 leg not acquired. No crash reports.
- Sign-off series on cbdfa614: p48, shared, all, m30, p42.
  - only=p48 51027541488: **macOS 26 and 15-Intel all pass** (engine: one engine `--chvd-engine 3 6 view`, one app process, page drawn, none after Quit; WT-40 (a) 2/2; ten files 6/6; M-36 6/6; M-34 3/3; rails 250/250; P29; P26). macOS 26 P26 control step: `0 shapes` = the known M-34 remainder, unchanged with the engine on. Intel P26 pass: tally 15 pass / 3 fail. No crash reports (engine included). macOS 15 leg not acquired → p48 again at the end.
  - only=shared 51048673160: **macOS 15 and 15-Intel 10 cases, 9 pass + M-27 info = the d8447986 baseline** (P26 on Intel pass: tally 16 pass / 3 fail). No crash reports. macOS 26 leg not acquired → shared again at the end.
  - only=all 51060736114: **macOS 15 and 15-Intel 17 cases, 14 pass + 3 info (env, T4.12b, T2 startup) = the d8447986 baseline**; T2: no launch without a first frame, the page shown in every launch with a PDF (engine on). No crash reports. macOS 26 leg not acquired → all again at the end. T3.4 Chromium reference and Windows startup red = known.
  - only=m30 51073361802: **15-Intel bisect 12/12** (v7 acted on the first click this time). No crash reports. **Both Apple Silicon legs not acquired** → m30 again at the end.
  - only=p42 51083395271 (20:03 IST): **nothing ran** — the build job (xcode-27, Apple Silicon) never got a runner, so all three test legs were skipped. GitHub arm64 capacity again this evening, as last night.
  - **Still missing on cbdfa614:** p42 on all three; macOS 26 for shared, all, m30; macOS 15 for p48, m30. Plan (lean, asked at the coordinator): retry at ~02:00 IST, when runners came back last night — p42 first, then shared, all, m30, p48.
  - **Coordinator 23:38 IST: (a)** — retry at ~02:00 IST, one more try ~08:00 IST if nothing is acquired; no sign-off on the d8447986 Apple Silicon runs (cbdfa614 needs its own, the engine is on).
  - only=p42 51162414812 (02:00 IST 23 Dec): **nothing ran again** — the xcode-27 build job got no runner (cancelled after 15 min), so every test leg was skipped. Per the coordinator: one more try at ~08:00 IST.
  - only=p42 51228712221 (08:01 IST): **macOS 15 and 15-Intel 4/4** (M-36 6/6, NEW-4, P36, right-click), no crash reports. macOS 26 leg not acquired. (The Mac chat's own build got every Apple Silicon runner at ~05:30 IST.)
  - **Still missing on cbdfa614:** macOS 26 for p42, shared, all, m30; macOS 15 for p48, m30.
  - only=p48 51238459016 (09:02 IST): **both Apple Silicon legs not acquired again** (macOS 15 p48 now missed twice, macOS 26 p42 twice); Intel repeat running. Asked the coordinator (10:04 IST): daily try at ~05:30 IST (lean) / Arun's Mac as a self-hosted runner / decide without (not recommended).
    - Its Intel leg: all 8 pass again (engine, ten files, M-36, WT-40, M-34, rails 250/250, P29, P26). Intel P26 tally 17 pass / 3 fail. No crash reports.
  - only=m30 51257668237 (11:06 IST): 15-Intel bisect 12/12 again, no crash reports; **both Apple Silicon legs not acquired again**. Stopping the Apple Silicon chase for today; next try ~05:30 IST 24 Dec (when the Mac chat's build got every Apple Silicon runner on 23 Dec), unless the coordinator says otherwise.
  - only=p42 51468852546 (05:30 IST 24 Dec): **Apple Silicon not acquired again** (macOS 15 and 26 both); 15-Intel 4/4 again. Next try ~05:30 IST 25 Dec; question to the coordinator re-raised.
  - Foundation's run 51601384839 got macOS Apple Silicon runners at 19:48 IST 24 Dec (label `macos-latest`), so p42 51612393839 went out at 20:44 IST: **macos-15 and macos-26 still not acquired** (auto-cancelled after 15 min); Intel 4/4 again. The `macos-latest` pool is getting runners while `macos-15` is not → new optional input `runner15` (default `macos-15`) lets the macOS 15 Apple Silicon leg ask for `macos-latest`; the env case records the actual macOS version, so a leg counts as macOS 15 only if it says 15.x. Trying p48 with runner15=macos-latest.
  - only=p48 51622941502 (21:46 IST, runner15=macos-latest): **nothing ran** — this time the xcode-27 build job itself got no runner. Back to the ~05:30 IST 25 Dec try (with runner15=macos-latest as well).

## SIGN-OFF — platform/mac 75c5f853 (26 Dec 2026, patches 44–49 + engine on = Reader main b3edb68, D-261)

**Verdict: ready, with two open items listed below (D-255)**, on the three GitHub runners I can reach (macOS 26 Apple Silicon, macOS 15 Apple Silicon, macOS 15 Intel). Built on `xcode-27` (macOS 27 SDK) with the normal NuGet audit, minimum macOS 14 (Mac Catalyst 17.0), Mono heap cap 1536 MB baked in (D-249), **PDF engine on by default** (D-259: PDFs are read in a separate engine process, the same app run with `--chvd-engine`). Nothing here ran on a real Mac, on macOS 14, on a Retina display or with a trackpad; those are Arun's checks below. **Intel: verified on GitHub's macOS 15 Intel VM only, not on real Intel hardware (D-248)** — this applies to M-25, M-29, M-30 and M-36.

This one sign-off covers patches 44–49 (D-263) and supersedes the d8447986 sign-off below.

Target: `75c5f8531ed7f58bfa79a1368875d99e91059d6b`. Later platform/mac commits (up to a6faee88) are docs and the Mac chat's patch 50 trial notes only, with no change under src, ci or .github. **macOS 26 legs ran on GitHub's `macos-latest` label** (image macos-26-arm64, ProductVersion 26.7.3; the `macos-26` label got no runners), macOS 15 on `macos-15`, Intel on `macos-15-intel`.

Runs on 75c5f853, no test patches: p49 **51690498528**, **51898221809** (macOS 26 + 15); shared **51728201736**, **51843848300**, **51889329813**; all **51735957668**, **51752291467**, **51893244114**; m30 **51744154416**, **51851145092**; p42 **51760284293**, **51884276979**. The cbdfa614 runs (patch 48 + engine on) carry as background. Several dispatches got no GitHub runner (25–26 Dec; listed in the D-261 section); every case has now run on all three.

| Area | Result on 75c5f853 |
|---|---|
| Build, universal bundle, ad-hoc signature, minimum macOS 14, third-party audit, NuGet audit on | ✅ (Mac build 51652554842, green on all four) |
| PDF engine on by default: one engine process and one app process with a PDF open, page drawn, no engine left after Quit (D-259) | ✅ all three |
| Ten files at once: all ten tabs, the tab on screen drawn | ✅ 6/6 rounds on all three |
| VoiceOver-style press on a collapsed rail button (M-34, patch 45) | ✅ 3/3 on all three |
| Typing straight after ⌘F lands in the Find field (M-36) | ✅ 6/6 on all three, in every p49 and p42 run |
| Find again after closing and reopening a file (WT-40) | ✅ 2/2 on all three |
| A word in a text or Markdown file can be selected by double-click and fills Find (N-9 (b), patch 49) | ✅ notes.txt 'Plain' and notes.md 'Notes' on all three |
| Reading place kept by page (AT-55, patch 49): page 500 of a 500-page PDF, Home, back through the tab → page 500 | ✅ all three |
| Rail items act on the first click (M-30) | ✅ rails 250/250 on all three; bisect 12/12 on all three, **Intel included** (d8447986: Intel 11/12) |
| Shared suite (⌘O states, tab keys, Immersive, Details, marks kept, ask before closing, Finder opens, stall, P26) | ✅ all three (M-27 is a measurement, recorded as info, as on every earlier build) |
| Full suite (17 cases on 15 and 15-Intel, 32 on 26) | ✅ apart from the two known harness items |
| p42: ⌘O/⌘P from the Find field, P36, right-click | ✅ 4/4 on all three |
| M-33 (Apple text-input crash) | not seen in any run on 75c5f853 |

**Open items (D-255):**
- **M-30, Intel VM only, intermittent:** a rail click after a mouse drag in the app's previous launch sometimes only opens the rail. Intel P26 since patch 44: 21 pass / 3 fail. On 75c5f853 the bisect acted on the first click in all 12 variants on all three, Intel included, and no Intel P26 miss was seen. macOS 26 and 15: never. Verified on GitHub's macOS 15 Intel VM only, not on real Intel hardware.
- **M-34 remainder, macOS 26 only, VoiceOver:** after an Accessibility press on a rail tool, WebKit keeps its stand-in mouse pointer pressed, so the next real drag on the page is lost (P26's control step, '0 shapes'). Collapsed-rail presses are fixed. Cause and ideas in BUGS.md; the WebKit part goes to Apple (FB-1 family).

**Known, not app bugs:**
- **M-33:** known Apple issue (D-249); seen once on an earlier build, not since.
- T4.6 and T4.9 on macOS 26 (harness); Windows startup and the Chromium reference job (global.json pin); WebKit crash reports from the M-18 and M-34 accessibility probes are the known Apple path, and the app recovers (in 51893244114 the M-18 case recorded "recovered").
- The Intel T4.0 miss in 51735957668 was the harness's old 2.5 s wait; with a 10 s wait the Open panel came after 2.3 s (no M-37).

The Mac's own right-click menu stays (D-248).

### For Arun: getting the app
1. Open the Mac workflow run for this build: https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/51652554842 → Artifacts → **Chuvadi-mac-universal-unsigned** (about 50 MB, kept until 24 Mar 2027). It built 75c5f853 itself.
2. Unzip until you see `Chuvadi.app` (GitHub wraps it in a second zip) and drag it into **Applications**.
3. Double-click it. macOS will refuse the first time. Open **System Settings → Privacy & Security**, find the line about Chuvadi, click **Open Anyway**, then **Open**. (Terminal alternative: `xattr -dr com.apple.quarantine /Applications/Chuvadi.app`.) Only the first launch needs this.
4. Note the Mac model, chip and macOS version (it needs macOS 14 Sonoma or later).

### Things to try first
1. **First launch:** no white flash, traffic lights on the left, and how long until the Home screen shows (M-06; `~/Library/Logs/Chuvadi/startup.log` has the exact numbers).
2. **Sharpness on Retina:** text, icons, and a PDF page at 100 % and 400 %.
3. **Open three ways:** ⌘O, drag a PDF onto the window, and Open With → Chuvadi while it runs (new tab, no second Dock icon). Then ten PDFs at once: ten tabs in Finder's name order, and the tab on screen drawn.
4. **Trackpad:** two-finger scroll, pinch to zoom the page.
5. **Tabs and keys:** ⌃Tab, ⌃⇧Tab, ⌘1…⌘9, ⌘K, ⌃⌘F into Immersive and Esc out. Press ⌘F and type a word straight away: every letter should land in the Find field, in order (M-36; most important on an Intel Mac).
6. **Rails:** click each item in the right-hand rails once; each should act on that one click (M-30; most important on an Intel Mac).
7. **Mark and save:** highlight, add a note, a rectangle, sign; Save, then Save as; reopen the saved file in Preview.
8. **Print to a real printer:** the macOS panel, the local-network question on first use, and the paper — sharp text, marks included, landscape page on a landscape sheet. A no-print-permission PDF must be refused.
9. **Excel column resize (M-29)** with a mouse and the trackpad; Word files, your real CAD PDF (M-20), a password-protected PDF and a damaged file.
10. **VoiceOver (⌘F5) on macOS 26:** Settings → Appearance with VO-Space (M-18: a reload with "Part of Chuvadi stopped unexpectedly…" is the app recovering), and in a PDF in Mark mode, VO-Space on Rectangle, then draw with the mouse (M-34).
11. **New in patch 49:** in a Word, Markdown or text file, double-click a word, then ⌘F — the word should be in the Find field (N-9 (b)). In a long PDF, go near the end, open Home, then come back through the tab: the same page (AT-55).
12. **Engine:** with a PDF open, Activity Monitor shows two Chuvadi processes (the app and its PDF engine); after ⌘Q, none.

Real-Mac checks left for Arun: **M-06**, **M-25, M-29, M-30 and M-36 on a real Intel Mac**, **macOS 14**, **trackpad**, **Retina**, **a real printer**, **VoiceOver / M-18 / M-34**.

## D-261 — patch 49 (platform/mac 75c5f853)

Target **75c5f8531ed7f58bfa79a1368875d99e91059d6b** (Mac's patch 49 head, engine on; Mac build 51652554842 green on all four). macOS 26 legs on the `macos-latest` label (= macos-26-arm64, 26.7.3) via `runner26`; macOS 15 on `macos-15`.
- only=p49 51670935193 (03:28 IST 25 Dec, runner26=macos-latest): **nothing ran** — the xcode-27 build job got no runner. Next try ~05:30 IST.
- only=p49 51690498528 (05:31 IST, runner26=macos-latest): **macOS 26 (macos-latest = macos-26-arm64, 26.7.3) and 15-Intel all 10 pass** — engine on (one engine, one app process, page drawn, none after Quit); **N-9 (b)** notes.txt 'Plain' and notes.md 'Notes' fill Find after a double-click; **AT-55** page 500 before Home (Home's card 'Page 500 of 500'), page 500 again after coming back through the tab; ten files 6/6; M-36 6/6; WT-40 2/2; M-34 3/3; rails 250/250; P29; P26. macOS 26 P26 control step '0 shapes' = the known M-34 remainder, unchanged. Intel P26 pass (tally 19 pass / 3 fail). No crash reports. macos-15 not acquired.
- only=shared 51705157989 (07:24 IST): **nothing ran** — the xcode-27 build job got no runner. Next tries at quiet hours (~02:00 / ~05:30 IST), or sooner if macOS jobs are visibly getting runners.
- only=shared 51728201736 (10:28 IST): **15-Intel 10 cases, 9 pass + M-27 info = baseline**, no crash reports (Intel P26 pass: tally 20 pass / 3 fail). macos-latest (26) and macos-15 not acquired.
- only=all 51735957668 (11:30 IST): **macOS 15 (macos-15 acquired) 17 cases, 14 pass + 3 info (env, T4.12b, T2 startup) = baseline**; T2: no launch without a first frame, the page shown in every launch with a PDF. **15-Intel 13 pass + 3 info + 1 fail: T4.0 — ⌘K worked before and after a click, but ⌘O showed no Open panel within the 2.5 s wait** (the File menu title is highlighted in the shot, so the key reached the menu). It passed on macOS 15 in this run and on Intel on every earlier build. Not yet called an app bug: the case now polls up to 10 s and records when the panel comes (harness 97a07891); the next `all` run (needed anyway for macOS 26) will show whether it's a slow panel or none — if none, it becomes M-37. No crash reports. macos-latest (26) not acquired.
- only=m30 51744154416 (12:33 IST): **15-Intel bisect 12/12**, no crash reports. macOS 26 and 15 not acquired. Next: `all` again (macOS 26 + the Intel T4.0 re-check with the 10 s wait).
- only=all 51752291467 (13:35 IST): **15-Intel 14 pass + 3 info = baseline — T4.0's Open panel came after 2.3 s** (macOS 15: 1.4 s), so the earlier Intel miss was the old 2.5 s wait being too tight on the Intel VM with the engine on, not an app bug; question closed, no M-37. macOS 15 14 pass + 3 info again. No crash reports. macOS 26 not acquired (T3.4 Chromium reference red = known).
- only=p42 51760284293 (14:37 IST): **15-Intel 4/4** (M-36, NEW-4, P36, right-click), no crash reports. macOS 26 and 15 not acquired.
- **Intel now complete on 75c5f853** (p49, shared, all, m30, p42). **Still missing — Apple Silicon only:** macOS 26 for shared, all, m30, p42; macOS 15 for p49, shared, m30, p42. Next tries at quiet hours (~02:00 / ~05:30 IST) or when macOS jobs elsewhere get runners.
- only=shared 51843848300 (26 Dec, 02:00 IST): **macOS 15 9 pass + M-27 info** (first Apple Silicon macOS 15 leg on 75c5f853 besides `all`); 15-Intel 9 pass + M-27 info again. No crash reports. macOS 26 (macos-latest) not acquired (auto-cancelled after 15 min).
- only=m30 51851145092 (03:03 IST): **all three legs ran — macOS 26 (macos-latest) 12/12, macOS 15 12/12, 15-Intel 12/12** (first click acts in every variant). No crash reports.
- only=p42 51858251785 (04:05 IST): nothing ran — the T1 build job got no runner and was auto-cancelled after 15 min.
- only=p42 51867842836 (05:31 IST): nothing ran again — no build runner, auto-cancelled after 15 min.
- only=p42 51884276979 (08:01 IST): **all three legs ran — macOS 26 (macos-latest) 4/4, macOS 15 4/4, 15-Intel 4/4** (M-36 6/6, NEW-4, P36, right-click). No crash reports.
- only=shared 51889329813 (08:48 IST): **all three legs ran — macOS 26 (macos-latest) 9 pass + M-27 info, macOS 15 the same, 15-Intel the same.** No crash reports.
- only=all 51893244114 (09:25 IST): **macOS 26 (macos-latest) = baseline** — 32 cases, 21 pass + 9 info, failing only the known T4.6/T4.9 harness items; its two WebKit crash reports (04:18:49, 04:19:00 UTC) are both the known M-18 path (Accessibility press in Settings, Apple's `_synthesizeMouseClick:` empty-array assert), and the M-18 case passes (ax-appearance-reader: recovered). No app crash report. **15-Intel 14 pass + 3 info** (baseline). macOS 15 not acquired this time (already covered twice).
- only=p49 51898221809 (10:12 IST): **macOS 15 all 10 pass** — engine on (1 engine, 1 app process, page drawn, 0 after Quit), N-9 (b) txt+md, AT-55 page 500→500, ten files 6/6, M-36 6/6, WT-40 2/2, M-34 3/3, rails 249/249 first click, P29, P26. **macOS 26 all 10 pass again** (rails 250/250). No crash reports. Rails on macOS 15 counted 249, not 250: in pass d Apple's Open panel was still up with formats.xlsx selected when the scene began (`shots/railpx-rails-d4-start2.png`), so that scene's items were clicked in the next text scene instead and the xlsx-only 'Show hidden rows, columns and sheets' was not clicked in pass d (it was in a, b, c and e). A harness timing miss on the Open panel, not an app miss; the harness now closes the panel and opens the scene again once (`RAIL_REOPENS`, noted in the case). 
- 51898221809 Intel leg (finished after the sign-off): **all 10 pass** — rails 250/250, P26 pass (Intel P26 tally since patch 44: 21 pass / 3 fail), engine, N-9 (b), AT-55, ten files 6/6, M-36 6/6, WT-40 2/2, M-34 3/3, P29. No crash reports.
- **Every case has now run on all three on 75c5f853 → sign-off above.**

### D-261 (25 Dec, 00:56 IST) — patch 49 merged (Reader main b3edb68)

The Mac takes patch 49; its new head becomes the target once its Mac build is green on all four, carrying the cbdfa614 results. Patch 49 for the Mac: words of Word/Markdown/text files selectable and filling Find (N-9 (b)), the reading place stored and restored by page (AT-55; on the Mac a regression check, the layout doesn't switch), W-17 (a file whose reads stop the engine is refused afterwards, `EngineLedger`), engine scroll/dispose changes.
- **Harness:** suite **p49** = p48 + `n9b_text_select` (double-click a word in notes.txt / notes.md, ⌘F → Find holds that word) + `at55_place` (500-page PDF, move to the end, Home, ⌘1 → same page). `tests/mac/patches/trial-patch-49.patch` = the Mac chat's trial diff; applies cleanly on cbdfa614. Harness trial: p49 on cbdfa614 + that patch, to check the new cases before the head lands (Intel at least; Apple Silicon if acquired).
- **Target moved (coordinator 03:05 IST 25 Dec):** Mac's patch 49 head — src **75c5f8531ed7f58bfa79a1368875d99e91059d6b** (platform/mac head 2dc9dfe4 = docs only on top), Mac build **51652554842 green on all four** = download link. One sign-off will cover patches 44–49 with the engine on; the cbdfa614 results carry. **D-263:** no self-hosted runner (Arun has no Mac) — Apple Silicon legs from GitHub's runners at quiet hours.
- **Harness trial 51652752459** (cbdfa614 + trial patch 49, runner15=macos-latest): the `macos-latest` leg ran on image **macos-26-arm64, ProductVersion 26.7.3** — so `macos-latest` is macOS 26, not 15. It and 15-Intel: engine on, ten files 6/6, M-36 6/6, WT-40 2/2, M-34 3/3, rails 250/250, P29, P26 all pass; no crash reports; notes.txt double-click 'Plain' filled Find. Two **harness** misses, fixed: (1) the Markdown title is an `AXHeading` (desc="Notes"), not static text, so the case never found it; (2) ⌘1 does nothing on Home, so AT-55 never got back to the document (Home's card did show 'Page 500 of 500'); now it clicks the tab, and only the Reader's lower-case 'page N of 500' counts. macos-26 and macos-15 labels not acquired.
- **New input `runner26`** (default macos-26): the macOS 26 leg can ask for `macos-latest` (= macOS 26.7.3 arm64), which is getting runners when `macos-26` isn't. `runner15` stays macos-15 (macos-latest can't stand in for 15).

## SIGN-OFF — platform/mac d8447986 (22 Dec 2026, patches 44–47 = Reader main 263d085, D-255) — superseded by 75c5f853 (above)

**Verdict: ready, with two open items listed below (D-255)**, on the three GitHub runners I can reach (macOS 26 Apple Silicon, macOS 15 Apple Silicon, macOS 15 Intel). Built on `xcode-27` (macOS 27 SDK) with the normal NuGet audit, minimum macOS 14 (Mac Catalyst 17.0), Mono heap cap 1536 MB baked in (D-249). Nothing here ran on a real Mac, on macOS 14, on a Retina display or with a trackpad; those are Arun's checks below. **Intel: verified on GitHub's macOS 15 Intel VM only, not on real Intel hardware (D-248)** — this applies to M-25, M-29 and M-30.

Target: `d84479868f6741e95fdafaf414b1a37d2e04ad55`. Later platform/mac commits (up to 03ffdbef) are docs and the Mac chat's patch 48 trials only, with no change under src, ci or .github.

Runs on d8447986, no test patches: p47 **50777668448**, **50798564342**; p45 **50788075780**; shared **50809244793**, **50832739052**, **50891909171**; all **50820596920**; m30 **50845186471**, **50903644078**; p42 **50857432399**, **50915296780**. Diagnostic: M-30 event log with patch 47, **49364050922**. Some legs got no GitHub runner on the first try (21 Dec evening); every case has now run on all three.

| Area | Result on d8447986 |
|---|---|
| Build, universal bundle, ad-hoc signature, minimum macOS 14, third-party audit, NuGet audit on (M-32 fixed) | ✅ (Mac build 49364038235) |
| Ten files at once: all ten tabs, the tab on screen drawn (D-252) | ✅ 6/6 rounds on all three, in each p45/p47 run |
| VoiceOver-style press on a collapsed rail button (M-34, patch 45) | ✅ 3/3 on all three |
| Typing straight after ⌘F lands in the Find field (M-36, patch 47) | ✅ 6/6 on all three, in every p47 and p42 run (Intel included) |
| Rail items act on the first click (M-30) | ✅ rails 250/250 on all three; bisect 12/12 on macOS 26 and 15; Intel 11/12 twice (v7, see open items) |
| Shared suite (⌘O states, tab keys, Immersive, Details, marks kept, ask before closing, Finder opens, stall, P26) | ✅ all three (M-27 is a measurement, recorded as info, as on every earlier build); one Intel P26 miss in p47 (M-30) |
| Full suite (17 cases on 15 and 15-Intel, 32 on 26) | ✅ apart from the two known harness items |
| p42: ⌘O/⌘P from the Find field, P36, right-click | ✅ 4/4 on all three |
| M-33 (Apple text-input crash) | not seen in any run on d8447986 |

**Open items (D-255):**
- **M-30, Intel VM only, intermittent:** a rail click after a mouse drag in the app's previous launch sometimes only opens the rail. Intel P26 since patch 44: 13 pass, 3 fail; bisect v7 missed in both m30 runs on d8447986 (acted on the second click). macOS 26 and 15: never. Verified on GitHub's macOS 15 Intel VM only, not on real Intel hardware.
- **M-34 remainder, macOS 26 only, VoiceOver:** after an Accessibility press on a rail tool, WebKit keeps its stand-in mouse pointer pressed, so the next real drag on the page is lost. Collapsed-rail presses are fixed. Cause and ideas in BUGS.md; the WebKit part goes to Apple (FB-1 family).

**Known, not app bugs:**
- **M-33:** known Apple issue (D-249); seen once on an earlier build, not since.
- T4.6 and T4.9 on macOS 26 (harness); Windows startup and the Chromium reference job (global.json pin); WebKit crash reports from the M-18 and M-34 accessibility probes are the known Apple path, and the app recovers.

**Fixed and closed in this sign-off:** M-31 (same bug as M-30), M-32 (NuGet audit), M-36 (patch 47). The Mac's own right-click menu stays (D-248).

### (superseded) For Arun: getting the app — use the 75c5f853 sign-off
1. Open the Mac workflow run for this build: https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/49364038235 → Artifacts → **Chuvadi-mac-universal-unsigned** (about 50 MB, kept until 14 Mar 2027). It built d8447986 itself.
2. Unzip until you see `Chuvadi.app` (GitHub wraps it in a second zip) and drag it into **Applications**.
3. Double-click it. macOS will refuse the first time. Open **System Settings → Privacy & Security**, find the line about Chuvadi, click **Open Anyway**, then **Open**. (Terminal alternative: `xattr -dr com.apple.quarantine /Applications/Chuvadi.app`.) Only the first launch needs this.
4. Note the Mac model, chip and macOS version (it needs macOS 14 Sonoma or later).

### (superseded) Ten things to try first
1. **First launch:** no white flash, traffic lights on the left, and how long until the Home screen shows (M-06; `~/Library/Logs/Chuvadi/startup.log` has the exact numbers).
2. **Sharpness on Retina:** text, icons, and a PDF page at 100 % and 400 %.
3. **Open three ways:** ⌘O, drag a PDF onto the window, and Open With → Chuvadi while it runs (new tab, no second Dock icon). Then ten PDFs at once: ten tabs in Finder's name order, and the tab on screen drawn.
4. **Trackpad:** two-finger scroll, pinch to zoom the page.
5. **Tabs and keys:** ⌃Tab, ⌃⇧Tab, ⌘1…⌘9, ⌘K, ⌃⌘F into Immersive and Esc out. Press ⌘F and type a word straight away: every letter should land in the Find field, in order (M-36; most important on an Intel Mac).
6. **Rails:** click each item in the right-hand rails once; each should act on that one click (M-30; most important on an Intel Mac).
7. **Mark and save:** highlight, add a note, a rectangle, sign; Save, then Save as; reopen the saved file in Preview.
8. **Print to a real printer:** the macOS panel, the local-network question on first use, and the paper — sharp text, marks included, landscape page on a landscape sheet. A no-print-permission PDF must be refused.
9. **Excel column resize (M-29)** with a mouse and the trackpad; Word files, your real CAD PDF (M-20), a password-protected PDF and a damaged file.
10. **VoiceOver (⌘F5) on macOS 26:** Settings → Appearance with VO-Space (M-18: a reload with "Part of Chuvadi stopped unexpectedly…" is the app recovering), and in a PDF in Mark mode, VO-Space on Rectangle, then draw with the mouse (M-34).

Real-Mac checks left for Arun: **M-06**, **M-25, M-29, M-30 and M-36 on a real Intel Mac**, **macOS 14**, **trackpad**, **Retina**, **a real printer**, **VoiceOver / M-18 / M-34**.

## platform/mac c622892b (patch 45 = Reader main 172d177, D-252; includes patch 44, D-249 heap cap, M-35 fix) — sign-off re-test in progress

platform/mac was rebased twice today: onto Reader main 5b1efb8 (patch 44, D-250; head was 3771b4df, now 2902fb7f) and then onto 172d177 (patch 45, D-252). The sign-off target is **c622892b** (ad8dd5af on top is docs only). Mac chat's builds on it were queued at 11:50 IST.

- Superseded, not app results: 49219799654 (61453331, no patch 44: stopped at restore on NU1903, M-32 as expected); 49222875083 (only=shared on 3771b4df, cancelled when patch 45 landed).
- New suite **p45** (harness b5fec8ce): *D-252 ten files at once* (six rounds, cold and warm: ten tabs, the tab on screen drawn and fitted within 25 s; patch 45 piece 12, the Mac chat's never-drawn tab) and *M-34* as a judged case (three fresh launches: Accessibility press on the collapsed Rectangle button, then a real drag must draw; the button's frame must be its icon; no WebKit crash report), then P26.
- Plan, no app_patch and no nuget_audit_off: only=p45 → only=shared → only=all → only=p42 → only=rails → only=m30, then the SIGN-OFF section.
- only=p45: run 49226361196 — **macOS 26 and 15-Intel: all pass** (macOS 15 still waiting for a runner at 12:40 IST):
  - **D-252 ten files at once: 6 of 6 rounds on both** — ten tabs, the tab on screen drawn and fitted to 54 % in 2.9–6.9 s. The never-drawn tab did not appear.
  - **M-34 (judged case): 3 of 3 on both** — the collapsed Rectangle button now reports its icon (47×38, was 179×38), the Accessibility press selects it, the next drag draws, no WebKit crash report.
  - P26 pass on both.
  - **But one M-34 path is still open on macOS 26:** P26's control step (the old probe) still draws nothing after the Accessibility press, in both its variants. There the Tools rail is already *open* when the press comes (its frame is the expanded 211×38; the screenshot shows the rail out with Rectangle highlighted), and the next real drag on the page is not received: the rail stays out, nothing is drawn, the page itself keeps updating. On 15-Intel the same step draws. So: collapsed rail + VoiceOver press = fixed; rail already open (pointer resting on it) + VoiceOver press + mouse drag = still lost on macOS 26. Diagnostic run 49232918547 found the cause (details and a fix suggestion in BUGS.md M-34): the press's stand-in mouse pointer opens the rail and takes pointer capture; macOS 15 releases it with a pointerout, macOS 26 never does, and the next real drag is lost.
  - **macOS 15 (49226361196): all pass** — ten files 6/6, M-34 judged case 3/3, P26 including its control step. No crash reports on any runner.
- **Mac build 49225979258 on c622892b: green** (the sign-off download link).
- only=shared 49238110754: **macOS 26 and macOS 15 all pass**; **15-Intel: P26 fails — M-30 again** (the View rail opens, 'Show hidden' highlighted, neither of two real clicks acts). Everything else passes on Intel. No crash reports.
- only=all 49247895352: **clean on all three, same as the patch 43 baseline** — macOS 15 and 15-Intel all pass (17 cases each, P26 included); macOS 26: 32 cases, only the known T4.6/T4.9 harness items; its one WebKit crash report is the known M-18 path (Accessibility press on Settings › Appearance, recovered as designed; M-18 case passes). No app crash report (M-33 not seen). Nothing points to a heap-cap regression: T5.5 low memory passes on macOS 26; T2 startup drew every first frame and showed the page in every launch on all three; T5.3 large files ran on stand-ins as before (recorded, not judged).
- M-30 diagnostic 49253385084 (only=m31 with the rail event log): **no miss** — bisect 12/12 and P26 pass on all three; no crash reports. P26 on 15-Intel today: 7 passes, 1 fail. Details and a fix suggestion in BUGS.md M-30.
- only=p42: 49259068007 never started (GitHub could not give it a macOS runner: "The job was not acquired by Runner of type hosted even after multiple attempts"); dispatched once more as 49264851389 — **macOS 15 and 15-Intel pass** NEW-4, P36 and right-click. But on 15-Intel the NEW-4 evidence shows **M-36 (new, S3)**: the Find field held `ge` after typing `page` straight after ⌘F (both tries); macOS 15 held `page`. macOS 26 never ran (GitHub: "not acquired … capacity constraints"); p42 dispatched once more (now with the M-36 case first).
- only=p42 49276291612: **macOS 26 and macOS 15 pass all four** (M-36 6/6, NEW-4, P36, right-click); **15-Intel: M-36 fails again (6/6 lost letters), NEW-4, P36 and right-click pass.** No crash reports. p42 is done.
- only=rails 49281682209: **all pass on all three** — rails 250/250 first click everywhere (passes a–e, no `app_ended`), P29 pass, P26 pass (15-Intel P26 today: 8 pass, 1 fail). P26's control step on macOS 26 still draws nothing (the known M-34 remainder). No crash reports.
- only=m30 49287389959: **bisect 12/12 on macOS 26 and 15-Intel**; the macOS 15 leg never got a runner (GitHub capacity), and macOS 15 had 12/12 in every earlier run today. No crash reports. **The c622892b series is complete.**
- **Patch 47 early check (runner-only):** the Mac chat's `docs/mac/trial-patch-47.patch` (foundation-pr47 36acc76e over pr45, carries 46) applies on c622892b; copied to `tests/mac/patches/trial-patch-47.patch`. New suite p47 = M-36 typing, M-34 probe, rails, P29, P26.
  - Run 49305706544: build + audit pass with patch 47. **15-Intel: M-36 fixed — 6 of 6, `page` every time** (was 0 of 6 on c622892b); M-34 judged case 3/3; rails 250/250 first click, no `app_ended`; P29 pass; **P26 fails — M-30 once more** (the View rail opens, 'Show hidden' highlighted, neither real click acts; `screenshots/M-30-p47trial-15intel-P26-miss.png`), although patch 47 carries the capture release suggested for it. No crash reports. The macOS 26 and 15 legs never got a runner (GitHub capacity); re-dispatched once as 49330291846.
  - 49330291846 (the re-dispatch for macOS 26/15) never started either: GitHub could not get even the build runner ("not acquired"). Instead of a second re-dispatch, the next planned run covers both: only=p47 with `p47-rail-event-log.patch` on all three, run 49337234712. (The Mac chat's own patch 47 run is green on all four runners, 21:46 IST.)
  - **Run 49337234712 (p47 suite, trial 47 + rail event log, all three): every judged case passes on all three** — M-36 6/6 (Intel included), M-34 judged case 3/3, rails 250/250 first click with no `app_ended`, P29, P26 (15-Intel P26 passed this time; since patch 44: 9 pass, 2 fail). No crash reports.
  - **M-34's remaining macOS 26 case is not fixed by patch 47:** P26's control step still draws nothing on macOS 26 (both variants; macOS 15 and 15-Intel draw). The event log shows patch 47 working as written — the stand-in pointer no longer gives the rail its `open` class (`open=false` throughout) — but the rail is still drawn expanded (CSS hover) and the next real drag never reaches the page. WebKit on macOS 26 keeps the stand-in mouse pointer pressed: `pointerdown … bs=1` and `gotpointercapture pt=mouse id=1`, then no mouse `pointerup` (`screenshots/M-34-p47trial-macos26-eventlog-rail-hover-stuck.png`).
  - Earlier plan line kept for reference: `tests/mac/patches/p47-rail-event-log.patch` (trial 47 + the rail event log; applies on c622892b) with only=m31 on Intel, to see the events of a miss with patch 47 in place.

- Ahead (from the Mac build log, 18:15 IST): patch 46 is merged (Reader main 52ad1de, D-253, portal-only) and will be taken together with **patch 47 (M-30/M-36 for Intel)** in one Mac run. If so, the sign-off moves to that head (likely 15 Dec): the c622892b runs here become its baseline, and on the new head I re-run p45, m36, rails and m30 (the cases patch 47 touches), then shared and all.
- only=m36 49270689812: **macOS 26 and macOS 15 pass 6/6; 15-Intel fails 6/6** (`ge`, `ge`, `e`, `ge`, `eg`, `ge`) — M-36 raised to S2.
- M-30 is therefore still intermittent on 15-Intel with patch 44 merged (1 fail in about 5 P26 runs today). Diagnostic 49253385084: only=m31 with the rail event log on c622892b.
- Next: only=p42 → only=rails → only=m30.

## Patch 44 early check (14 Dec) — runner-only trial, NOT a sign-off

Foundation's patch 44 (NU1903 fix + twin-click guard in `watchRails`) applied on the runner on top of platform/mac 6a4337fb (`tests/mac/patches/trial-patch-44.patch`), normal NuGet audit.

- Run 49180217328 (only=rails): **T1 build + audit passed with the normal NuGet audit**, so the Components.Web 10.0.16 bump clears M-32's restore failure. macOS 26 and macOS 15 legs still running at 00:13 UTC. The 15-Intel leg stopped in the harness's Tools step (pip tried to build pikepdf from source on the runner's newer Homebrew Python) — a test-side problem, not an app result.
- Harness fix ad463ef4: on x86_64 the workflow now sets up Python 3.13, where pikepdf has a ready-made macOS x86_64 wheel.
- Run 49180217328 results — **macOS 26 and macOS 15: all pass.** Rails: 250 of 250 items acted on the first click on each (passes a–e). P29 pass. P26 pass.
- Run 49183539292: the same rails check again, carrying the Intel fix. The Intel 'Python', 'Tools' (9 s) and 'Fixtures' steps passed this time.
  - **macOS 15: all pass** (rails 250/250 first click, P29, P26).
  - **macOS 26: two new bugs, neither from patch 44's rail change.** **M-33 (S1):** the app crashed once in Apple's text-input code after the Excel Find field (rails pass c); the rails case missed it and counted the later items as acting (harness now flags `app_ended`). **M-34 (S2):** an Accessibility press on the collapsed Rectangle button lands on the View rail (the button reports its expanded frame), so the next real drag draws nothing; this failed P29 and P26 here and explains the P26 control side finding. The judged steps now use a real click on the rail icon; the control keeps the Accessibility press as the M-34 probe.
  - **15-Intel: all pass** — rails 250/250 first click (passes a–e), P29 pass, **P26 pass with the eye acting on the first click** (the case that reopened M-30). No crash reports.
- Run 49196185010 (only=m30, trial-patch-44): **every bisect variant v0–v9 acts on the first click on all three runners** (12 of 12 each), including v7 (drag in an earlier launch, M-31) and v9 (the whole P26 flow before the click).
- Run 49199617054 (only=m31, `p44-rail-event-log.patch`, harness 25a8b402 with real clicks on rail icons): **bisect 12/12 act on all three; P26 passes on all three, now including macOS 26.** On 15-Intel the eye press shows the twin pointers (mouse id 1 and a touch pointer) and exactly one `click` + `click-passed`; the hidden sheet is listed (`screenshots/M-30-p44-eventlog-15intel-eye-one-click.png`). M-34 probe on macOS 26: the Accessibility press on Rectangle arrives as a synthesized touch over the View rail plus a pointerless click on Rectangle, and the next drag draws nothing; WebKit's content process crashed in Apple's `_synthesizeMouseClick:` (crash report kept). Details in BUGS.md M-34.
- Run 49203312676 (only=rails, trial-patch-44, harness 25a8b402): **macOS 26 and macOS 15 all pass** — rails 250/250 first click with no `app_ended`, P29 pass, P26 pass. **M-33 did not recur.** The one WebKit crash report on macOS 26 is the M-34 probe (Accessibility press on Rectangle in P26's control step; `_synthesizeMouseClick:` again, kept as evidence). **15-Intel: all pass too** (rails 250/250, no `app_ended`, P29, P26; no crash reports).
- **Verdict of the early check: patch 44 fixes M-30 and M-32 on all three runners.** Foundation can merge it; the sign-off re-test follows on the platform/mac head that carries it. M-33 and M-34 are separate and open.
- **Side finding, not from patch 44 (now M-34, see below):** in P26's *control* step on macOS 26 (a Rectangle drag on an unrotated page, which the case records but does not judge), no rectangle is drawn: the View rail's flyout is open when the drag starts, the status stays at "0 shapes", and the following accessibility press on Save ends WebKit's content process (the app recovers with "Part of Chuvadi stopped unexpectedly…", the known M-18 path for accessibility presses on macOS 26). The same happened in runs 47201577364 (3 Dec) and 49157078211, so it predates patch 44. On macOS 15 the same step draws and saves the rectangle. Harness ee3c636c now records the rails before the drag and adds a parked-pointer variant, so the next run with P26 shows whether a real user's drag is eaten while a rail flyout is open. If it is, I'll file it as a new bug.


## D-249 (14 Dec, Arun) — M-33 and M-34

- **M-33:** option (b). Sign off with M-33 listed as a known Apple issue, provided it does not come back in the re-run (49203312676: not seen on macOS 26) and in the sign-off runs. If it recurs, the Mac chat files FB-2.
- **M-34:** Foundation's fix (collapsed rail button's box = the icon) is the first piece of patch 45; I re-verify it when it lands (the P26 control step's Accessibility press is the probe: it should draw the rectangle and no WebKit crash report should appear).
- Patch 44 is Reader PR #38.

## D-248 (14 Dec, Arun) — decisions on the open items

- **Item 1 → (A).** The sign-off will say: "verified on GitHub's macOS 15 Intel VM only, not on real Intel hardware" (for M-25, M-29 and M-30).
- **Item 4 → (a).** The Mac's own right-click menu stays. Mac Test's right-click case stays in suite p42 as a regression check.
- **Item 5 → (a).** Foundation refines the rail fix once the event-log run confirms the cause, and Mac Test sends Foundation the exact events.
- **Item 6 (M-32)** is still open with the coordinator.

## For Arun (morning, 3 Dec) — decisions and status from the Mac Test chat overnight

1. **Sign-off wording for Intel (needs a yes or no).** With no Intel Mac (D-236), M-25, M-29 and M-30 can only be checked on GitHub's macOS 15 Intel VM.
   - Option A: the sign-off says "verified on the 15-Intel VM only, not on real Intel hardware".
   - Option B: Intel Macs are left out of the sign-off.
   - Option C: the sign-off waits until someone lends an Intel Mac.
   - Lean: **A**. The VM is where both bugs showed, and both have their own checks there, so A is honest without blocking the release.
2. **Patch 38 (engine step 1): the regression is clean on all three Macs, with no change.** shared, all, p36 and rails were all run. Nothing to decide here.
4. **Mac chat's item 0, the right-click menu:** Mac Test checked it independently on all three Macs, and it is harmless.
   - Option a: leave it.
   - Option b: suppress it on desktop.
   - Option c: a Chuvadi right-click menu of our own.
   - Mac Test leans **a**, the same as the Mac chat. It is the Mac's own menu, Copy and Speech work on selected text, and the Find field gets the normal text-field menu people expect. Option c is a design question for later, not a fix.
3. **M-30:** still open, waiting for Foundation's rail fix (option 2).
   - Overnight I ruled out several triggers. On a freshly opened sheet every rail item acts on one click on 15-Intel, and it still does after Find is used. Only P26's full flow shows the miss, in 5 of 5 runs.
   - **Trigger found (run 47008403198):** a mouse drag in the app's *previous* launch. In the next launch, the first click on a rail item on 15-Intel only opens the rail. A drag in the same launch doesn't trigger it, and it never happens on 26 or 15.
     It fits M-29's mouse + touch twin pointers on that VM.
   - **The final check for Foundation's fix:** P26, plus the bisect's v7 and v9, which reproduce M-30 every time. The rails passes a to e then cover every item in every mode.
     Pass e (a drag in an earlier launch, then rail clicks) didn't reproduce M-30 in the rails flow in three variants, so I stopped hunting there. P26, v7 and v9 reproduce it every time and are the real test.
   - This matters for the fix: Foundation's change must make the rail act on a click whatever the pointer's history. Option 2 (open on pointerenter, and act on a click or tap at once) does that.

6. **(13 Dec) M-32: every build fails on a new NuGet advisory** (Microsoft.Extensions.Validation 10.0.0, high severity). Options: (a) update the package to its patched version; (b) suppress the advisory. Lean **a**. It's a Foundation/Mac code change, and nothing ships or signs off until it's done.
5. **(13 Dec) M-30 is back with the fix, so the Mac sign-off is held. How should we go on?**
   - Option a: Foundation refines the rail fix. Close the rail on `pointerout` only for a mouse, and don't make the open a visible change for touch taps (or act on `pointerup` for touch). Pro: a small change in one place, and it keeps option 2. Con: one more patch round.
   - Option b: sign off now, with M-30 listed as a known issue on the 15-Intel VM. Pro: no wait. Con: it is a real miss on our only Intel runner, and we can't check a real Intel Mac (D-236).
   - Option c: adopt the Info.plist key from D-234. Pro: already tried, and the key fixed the eye click on the VM. Con: it changes how all input reaches the app, and a full-suite run with it was never done.
   - Lean: **a**, decided once the event-log run (49141913411) confirms the cause. I'll send Foundation the exact events.

## platform/mac a990a3d8 → a76ebbcd (patch 38 = engine step 1, Reader main 6ca4c94, D-238) — regression in progress

platform/mac was rebased onto main: the patch 37 commits are now in its history under new hashes, and patch 38 sits on top.
The Mac chat's build 46975258781 passed on all four runners.
a76ebbcd adds only smoke-mode reporting (MacSmoke.cs, used only when the smoke script runs) and docs, so shared and all on a990a3d8 count for a76ebbcd. p36, rails and m30 run on a76ebbcd.

- **shared** (46975610895, a990a3d8): every case passes on macOS 26, 15 and 15-Intel, with one exception: P26 on 15-Intel fails, and that is M-30 (known, open).
  P29, the stall check, P25, T4.0, T4.0d, the M-08/M-09/M-10 shared patch, M-14 and T3.5 all pass, and M-27 is info.
  **No change from patch 37, as expected.**
- **all** (46985118796, a990a3d8): macOS 26 had 21 passes, 9 info and 2 fails. The 2 fails are T4.6 and T4.9, both known harness items on 26. macOS 15 and 15-Intel each had 14 passes and 3 info, with no fails.
  T2 startup: every launch drew its first frame, and the page showed in every launch. T5.10 quit cleanly on all three. **No change.**
- **p36** (46989674518, a76ebbcd): **passes on all three runners**. B-38, B-39, B-40, D-225 (1) and (2), and WT-32 behave as they did on 40e92a94 and a8dcea36.
- **rails** (46994775467, a76ebbcd): the rails case acted on the first click 200 of 200 times on all three runners, and P29 passed on all three. P26 fails on 15-Intel only, which is M-30 (known, open).
- **Right-click** (new case, 47003979771): it confirms the Mac chat's finding. On the PDF page, left bar, tab strip, rails, status line and an Excel cell, a right-click shows WebKit's menu: Cut, Copy and Paste (greyed out when nothing is selected) and Speech. In the Find field it shows the usual Mac text-field menu: Cut/Copy/Paste, Share…, Spelling and Grammar, Substitutions, Speech, and AutoFill (Contact…, Passwords…, Credit Card…). Nothing on any surface can lose work (no Reload, Back, Inspect or Open Link). Esc closes the menu, and ⌘K works afterwards on all three runners.
- **Verdict for patch 38: the regression is clean on macOS 26, 15 and 15-Intel, with no change from patch 37.** The only failure is the known M-30, which is waiting for Foundation's rail fix (D-236).
- 786c58b6 (Mac build log) is docs only and needs no re-test.
- a441034c and 94ff48e6 (Mac: right-click menu evidence, a decision item, the M-25 smoke phase) change only docs and .github, so they need no re-test.
- 233b5cb6 (Mac smoke: a screenshot for the right-click menu) changes only .github, so it needs no re-test.

## D-236 (3 Dec) — M-30 goes to Foundation (option 2); new suite `rails`

Arun has no Intel Mac, so M-30 gets no real-Intel check. Foundation will make the View rail open on pointerenter, and a click or tap will act at once. That lands in the patch after engine step 1. The `UIApplicationSupportsIndirectInputEvents` key is not adopted, and 2038fcaa stays the reference.

How it will be checked: the new suite `rails` (82e40686) opens each mode: Read, Mark, Arrange and Protect on five-pages.pdf, plus the viewer on formats.xlsx, notes.txt and notes.md. It gives every enabled rail item one real mouse click: the pointer moves onto the icon, waits 0.5 s, then clicks. The item passes only if the app's state changes after that first click. The state is compared as AX text with positions stripped, plus the clipboard and any new window, with the pointer parked on the status line before and after, so the rail's hover slide never counts as a change. When an item misses, a second click is tried, so 'first click only opens the rail' is recorded separately. P29 follows in the same run, for Tab actions. Pass: every item acts on the first click on macOS 26, 15 and 15-Intel, and P29 passes.

Baseline on 7a08a105 (run 46952571802): 50 items were clicked on each runner, and 43 acted on the first click on all three. The 7 misses (Hand, Loupe, and Mark's Rectangle, Ellipse, Line, Arrow, Draw) were the same on every runner and are the harness. Those tools do switch on, but the AX tree doesn't show it. Fixed in 54463269 by also comparing the rails' pixels. On 15-Intel, M-30 did **not** show with a 0.5 s rest before the click: every other item, the eye button included, acted on one click. P29 passed on all three. P26 rests 1.5 s and showed M-30 on 15-Intel in 2 of 2 runs, so the suite now also runs a 1.5 s pass, with P26 in the same job. Re-run on the same head, 46960146394: rails passes a and b got **100 of 100 first-click acts on all three runners**, so the pixel check works. On 15-Intel, P26 in the same job again had the first click only open the rail (3 of 3 P26 runs so far), and the second click acted. So M-30 is real but needs something P26 does that the rails case doesn't. Resting the pointer 1.5 s isn't it. The candidates are typing just before the move, or the AX read between the move and the click. Passes c and d tested those (422b7a67, run 46970427604). The rails case got 200 of 200 first-click acts on all three runners, so **neither is the trigger**. P26 on 15-Intel missed again (4 of 4), and this time even the second click didn't act. M-30 therefore depends on what P26 did on that sheet first: three Finds, each typed into the field with Return and then Escape. The new suite `m30` narrows that down variant by variant. It is queued after the patch 38 regression. P29 failed on 26 in that run only because P26 left the pointer on the View rail; it now runs before P26. Details: `evidence/M-30-rails-baseline-7a08a105.md`.

## D-234 trial (1 Dec) — `UIApplicationSupportsIndirectInputEvents`, runner-only, diagnostic; nothing adopted

On app ref 7a08a105 (same app as a8dcea36) with `tests/mac/patches/m30-indirect-input-trial.patch` (f8a2689d): shared **46706210359**,
m29 ×3 **46706297311**. Details: `evidence/M-30-indirect-input-trial.md`.

- **M-30: the key fixes the click on 15-Intel.** One click on the View rail's eye button switches "Show hidden" on (the hidden sheet
  is listed and opens). The mouse move still doesn't hover the rail there, so the labels only slide out on the click.
- **M-29: no change.** The column drag on 15-Intel still arrives as a `mouse` pointerdown plus a `touch` pointerdown at the same spot,
  with every move on the touch pointer; it resizes only because of patch 35's fix. m29 ×3: 45 of 45 drags resized on all three.
- **One new miss with the key, 15-Intel:** P29's "Close inactive tabs" found the Tab actions menu not open. Cause unknown (one run).
- **macOS 26 and 15:** shared suite all pass with the key.
- **WT-34, D-230:** no Mac runs needed (D-234: desktop trusts its own paths and is unchanged).

## platform/mac a8dcea36 (1 Dec, patch 37 = Reader main e2c5f7d, on top of patch 36) — NOT signed off: M-30 (15-Intel)

Built on `xcode-27`, minimum macOS 14; the Mac chat's own run 46586936437 on a8dcea36 is green. 7a08a105 after it adds only the
Mac smoke script (d7af1e03) and a build-log line. No Mac or Ui file changed from 40e92a94 (patch 36) to a8dcea36.
Runs, one each, macOS 26 / 15 / 15-Intel: shared **46587670179**, full **46587717223**, P36 **46594655598**, shared **46598339247**.

- **Patch 36 items hold on patch 37** (P36 46594655598, all three runners): B-38, B-39, B-40, D-225 (1), D-225 (2), WT-32 — see the 40e92a94 section.
- **Full suite clean** (46587717223) apart from the two known macOS 26 harness items (T4.6, T4.9). Windows startup and the Chromium
  reference job fail on the global.json pin (harness).
- **New: M-30 (15-Intel).** A mouse click on the View rail's "Show hidden rows, columns and sheets" doesn't switch it on. The rail widens
  only on CSS `:hover`; on 15-Intel a mouse move doesn't hover it, the click opens the rail instead, and neither that click nor a second one on
  the opened item acts. macOS 26 and 15: one click works, the hidden sheet is listed and opens. Seen in 2 of 2 runs. Likely the same root as
  M-29 (the VM's mouse arrives as a touch-type pointer; WebKit drops a tap whose `:hover` changes the layout). Other rail items not yet tried
  with a real click (earlier cases press rail buttons through Accessibility, which this doesn't affect).
- **Options for M-30** (for the coordinator):
  1. *Runner-only trial of `UIApplicationSupportsIndirectInputEvents` in the Mac Info.plist* (the key D-213 parked). Pros: one test-side
     run; if the mouse arrives as a mouse, it settles the root of both M-29 and M-30. Cons: D-213 said "only if patch 35 fails"; it changes
     how Catalyst delivers pointer input app-wide, so the full suite must pass with it before anyone adopts it.
  2. *Foundation: widen the rail on `pointerenter` from a mouse or pen (a class), not on `:hover`; a tap acts at once.* Pros: fixes the rail
     whatever the pointer type; shared code, helps tablets too. Cons: Ui change across every platform; needs Windows/Linux/Android re-tests.
  3. *Foundation: keep `:hover` but only under `@media (hover: hover) and (pointer: fine)`.* Pros: CSS only. Cons: depends on what Catalyst
     reports for those media features on Intel — unknown until tried; if it reports none, the labels never show on that Mac.
  - **Recommendation: 1 first** (cheap, test-side, tells us whether real Intel Macs are likely affected at all), then 2 if the key isn't
    adopted. In every case a real Intel Mac check is needed: if a real mouse there acts on the first click, M-30 is a VM artefact (S3).
- **Not run on Mac:** AT-33 (coordinator: skip), AT-34 / P-11 (Android only), D-227 (phone shell), WT-34 / D-230 (portal session files;
  asked the coordinator, no answer yet).

## platform/mac 40e92a94 (1 Dec, patch 36 = Reader main 666d28f) — all patch 36 items pass; superseded by a8dcea36

App 9b64a480 (40e92a94 adds a build-log line); Mac chat's run 46564736355 green. Runs: shared **46565123023**, P36 **46565175164**,
P36 **46571725164**, shared **46571777363**, full **46574977988**, P36 **46581496022**, shared **46581551336**.

- **P36 (new case for patch 36) passes on all three runners** (46581496022); details in `evidence/P36-40e92a94.md`:
  B-38 (the permissions-password field keeps typing; right password turns Mark on), B-39 (after Save as with a mark still selected,
  the note "…its permissions password is new, and no one holds it." shows on its own line; the copy keeps the same permissions),
  B-40 (pager and number box skip the hidden sheet), D-225 (1) (Footer greyed, pressing it gives the reason; Stamp card says so),
  D-225 (2) (Split's Extract range asks the permissions password first; wrong asks again; Cancel stops; right goes on), WT-32 (Merge
  with a still-locked file stops at once, before D-198's question).
- **Full suite clean** apart from T4.6 and T4.9 on macOS 26 (harness).
- **P26 follows D-214/B-40:** the hidden sheet is no longer listed by default (intended); with Show hidden it is listed and opens
  (macOS 26 and 15). 15-Intel: see M-30 above.
- **Harness changes (test-side only):** a89c0cee P36 case and `noassemble.pdf`; e55156ae B-39 and `allowed-locked.pdf`; 8be27c41 P26
  expects the hidden sheet unlisted by default; f7156e51 Split/Merge through the Document menu (⌘K matched Document properties);
  f4f3e51c D-198 wording and the Save panel's folder/name; ee8e2a23 → f1a14a17 → 4196f4ba the rail click (and M-30's evidence).

## SIGN-OFF — platform/mac 3c5d0012 (30 Nov 2026, patch 35 = Reader main 4ffd755 with D-223)

**Verdict: ready**, on the three GitHub runners I can reach (macOS 26 Apple Silicon, macOS 15 Apple Silicon, macOS 15
Intel). The app was built on `xcode-27` (macOS 27 SDK) from the repo's global.json as pushed, minimum macOS 14
(Mac Catalyst 17.0). Nothing here ran on a real Mac, on macOS 14, on a Retina display or with a trackpad; those are
Arun's checks below.

Runs on 3c5d0012, one each, all three runners: **46448827468** (shared suite), **46448894085** (P29 with pointer
logging), **46457462156** (m29 suite ×3 with logging), **46457565828** (full suite).

| Area | Result on 3c5d0012 |
|---|---|
| Build, universal bundle, ad-hoc signature, Info.plist, minimum macOS 14 / minos 17.0, legal files, third-party audit | ✅ |
| **M-29 Excel column resize** — P29 every run; m29 45 of 45 drags; 15-Intel included | ✅ |
| Shared suite: ⌘O in five states, tab keys ⌃Tab ⌃⇧Tab ⌘1–⌘9, Immersive, labels, Details, marks kept with the tab, ask before closing, sheet pager | ✅ |
| Full suite (17 cases on 15 and 15-Intel, 32 on 26): open, passwords, print (vector), clipboard, settings, themes, sizes, damaged/large files, locale, startup | ✅ apart from the two known harness items below |
| M-25 (⌘O after Esc, Intel) | not seen this round |

- **M-29 note:** on 15-Intel the P29 drag came wholly on the `touch` pointer and committed. The exact 18 Nov order (mouse
  press, then a touch press, moves on touch) did not recur in this round; the fix covers it in code (a no-touch host
  follows whichever pointer moves and ends on either release). It was intermittent before, so check it on a real
  Intel Mac (below). D-213's Info.plist trial is not needed. Evidence: `evidence/M-29-p29-log-3c5d0012-*.txt`,
  `evidence/M-29-m29-3c5d0012.md`.
- **Not app bugs:** T4.6 (password typing in the long full run) and T4.9 (xlsx marker on sheet 2) on macOS 26 are my
  known harness items; Windows startup and the Chromium reference job fail on the global.json pin (harness).

**Open, not blocking**

| Item | State |
|---|---|
| M-06 startup time | waiting on a real Mac |
| M-25 ⌘O straight after Esc, Intel only | intermittent on the VM; needs a real Intel Mac |
| M-20 heavy vector page never draws | library, with B-27; needs Arun's real CAD PDF |
| M-18 | app recovers; root cause is Apple's accessibility layer on macOS 26; Apple Feedback still to file (D-154) |

### For Arun: getting the app
1. Open the Mac workflow run for this build: https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/46442821579
   → Artifacts → **Chuvadi-mac-universal-unsigned** (48 MB, kept until 28 Feb 2027). That run built 47391f2a;
   3c5d0012 after it adds only a build-log line, so it is the same app.
2. Unzip until you see `Chuvadi.app` (GitHub wraps it in a second zip) and drag it into **Applications**.
3. Double-click it. macOS will refuse the first time. Open **System Settings → Privacy & Security**, find the line
   about Chuvadi, click **Open Anyway**, then **Open**. (Terminal alternative:
   `xattr -dr com.apple.quarantine /Applications/Chuvadi.app`.) Only the first launch needs this.
4. Note the Mac model, chip and macOS version (it needs macOS 14 Sonoma or later).

### Ten things to try first
1. **First launch:** no white flash, traffic lights on the left, and how long until the Home screen shows (M-06; a
   stopwatch guess is fine; `~/Library/Logs/Chuvadi/startup.log` has the exact numbers).
2. **Sharpness on Retina:** text, icons, and a PDF page at 100 % and 400 %. CI has no Retina display.
3. **Open three ways:** ⌘O, drag a PDF from Finder onto the window, and right-click a PDF → Open With → Chuvadi while
   it is running (new tab, no second Dock icon). Then several PDFs at once: they should open in Finder's name order.
4. **Trackpad:** two-finger scroll, pinch to zoom the page. CI has no trackpad.
5. **Tabs and keys:** ⌃Tab, ⌃⇧Tab, ⌘1…⌘9, ⌘K, ⌘F, ⌃⌘F into Immersive and Esc out; on an Intel Mac also ⌘K, Esc,
   then ⌘O straight away (M-25).
6. **Mark and save:** highlight, add a note, sign; Save, then Save as; reopen the saved file in Preview.
7. **Print to a real printer:** the macOS panel, the local-network question on first use, and the paper — text
   sharp (vector), marks included, a landscape page on a landscape sheet. A no-print-permission PDF must be refused.
8. **Excel column resize (M-29):** open an .xlsx and drag the edge between two column letters with a mouse and with
   the trackpad — the column should follow. Most important on an Intel Mac.
9. **Word files, your real CAD PDF (M-20), a password-protected PDF and one damaged file** (plain message, no crash).
10. **VoiceOver (⌘F5) on macOS 26:** Settings → Appearance and About → Licences with VO-Space. If the screen
    reloads with "Part of Chuvadi stopped unexpectedly…", that is M-18 recovering as designed; note it.

The full list is `docs/mac/REAL-MAC-CHECKS.md` on platform/mac. Real-Mac checks left for Arun: **M-06**, **M-25 and
M-29 on a real Intel Mac**, **macOS 14**, **trackpad**, **Retina**, **a real printer**, **VoiceOver / M-18**.

## platform/mac 57400e56 (18 Nov, patch 34 = Reader main 5e632029, with Foundation's M-29 fix 5a500ec2) — NOT signed off: M-29

Built on `xcode-27` (macOS 27 SDK, pin as pushed, minimum macOS 14). Shared 44341351542, P29 with logging 44341567745, full 44351669752; macOS 26, 15, 15-Intel. (5663d2c6 after it is docs only.)

- **M-29: fix 5a500ec2 is not enough — still fails on 15-Intel** (shared and P29-with-log); passes on macOS 15 and 26. The log shows why: on 15-Intel one mouse press produces a `mouse` pointerdown (which takes the drag) and a `touch` pointerdown at the same spot; every move comes on the touch pointer, which `gridResize` ignores (different pointer id), so the drag ends with `moved=false`. Details and options: `evidence/M-29-pointer-log.md` (addendum).
- **M-25 not seen** (T4.0 passed on all three). **Tab keys** pass on all three.
- Full suite clean apart from the two known macOS 26 harness items (T4.6, T4.9). Windows startup and the Chromium reference job fail on the global.json pin (harness).

## platform/mac 51c64ffc (18 Nov, D-198 probe and smoke changes only) — NOT signed off: M-29

Built on `xcode-27` (macOS 27 SDK, pin as pushed, minimum macOS 14). Shared run 44273948760, full run 44279740214; macOS 26, 15, 15-Intel.

- **M-29 failed on 15-Intel** in the shared run; passed on macOS 15 and 26. Tally on xcode-27 builds: 15-Intel 7 of 8, macOS 15 1 of 8, macOS 26 1 of 8.
- **M-29 cause found on the runner** (P29 with a test-side logging patch, run 44274053905): on 15-Intel the mouse drag reaches the page as `pointerType touch`, so the patch 33 finger rule (rest 350 ms first) applies and the drag never takes the edge; on macOS 15 and 26 it arrives as `mouse` and resizes. The aim is right. Evidence and options: `evidence/M-29-pointer-log.md`. Likely cause: no `UIApplicationSupportsIndirectInputEvents` in the Mac Info.plist.
- **M-25 not seen** (T4.0 passed on all three). **Tab keys** pass on all three.
- Full suite clean apart from the two known macOS 26 harness items (T4.6, T4.9); Windows startup and the Chromium reference job fail on the global.json pin (harness).

## platform/mac 0383c44d (18 Nov, D-198 engine probe; Program.Main checks its first argument before UIKit) — NOT signed off: M-29

Built on `xcode-27` (macOS 27 SDK, pin as pushed, minimum macOS 14). Shared run 44253384909, full run 44253497143; macOS 26, 15, 15-Intel.

- **Launch normal** on all three runners: the new check in `Program.Main` (probe switch) changes nothing for an ordinary start, Open With or several files at launch.
- **M-29 Excel column resize: failed on 15-Intel** (moved 0 px, no "File's own sizes"); passed on macOS 15 and 26. No app change for it in this head. Tally on xcode-27 builds: **15-Intel 6 of 7 fail, macOS 15 1 of 7, macOS 26 1 of 7.**
- **M-25 not seen** (T4.0 passed on all three in the full run; not seen in the shared run).
- **Tab keys** pass on all three.
- Full suite clean apart from the two known macOS 26 harness items (T4.6, T4.9). Windows startup and the Chromium reference job fail on the global.json pin (harness).

## platform/mac c5b681a5 (17 Nov, patch 33 = Reader main b193ab0) — NOT signed off: M-29

Built on `xcode-27` (macOS 27 SDK, pin 10.0.403 as pushed, minimum macOS 14). Shared run 44173284605, full run 44182323548; macOS 26, 15, 15-Intel.

- **M-29 Excel column resize: failed on 15-Intel and, for the first time, on macOS 26** (moved 0 px, no "File's own sizes"; screenshot `p29-xlsx-resized` shows column A unchanged); passed on macOS 15. Tally on xcode-27 builds: **15-Intel 5 of 6 fail, macOS 15 1 of 6, macOS 26 1 of 6.**
- **Patch 33 carries no app-side fix for M-29.** The commit that names M-29 (45ce8c4) changes only Foundation's PixelProof proof script (reading rectangles under CSS zoom on older WebKit). In the app, `viewers.js` `gridResize` changed only for fingers (D-193: rest 350 ms before a finger takes an edge); the mouse path is as before.
- **M-25 seen** on 15-Intel in the shared run (T4.0 ⌘O after Esc; first sighting in a shared run). The full run's T4.0 passed on all three. 6 sightings, all Intel.
- **Tab keys** (⌃Tab, ⌃⇧Tab, ⌘1, ⌘2, two focus states): pass on all three.
- Full suite clean on all three runners apart from the two known macOS 26 harness items (T4.6, T4.9). Minimum-OS audit (T1.5/T1.9) now passes. Windows startup and the Chromium reference job fail on the global.json pin (harness).
- Everything else passes: M-27 marks at four zooms, stall, several files in order, rotated page prints whole and vector, Excel formats/Find, ⌘O five states, the save question on close and quit, Immersive/Esc.

## platform/mac 2ef3ade1 (17 Nov, rewritten branch: M-08 ⌃Tab change for macOS 15, D-195, patch 32) — all pass; superseded by c5b681a5 (patch 33)

Built on `xcode-27` (macOS 27 SDK, pin 10.0.403 as pushed). Shared run 44165468256, full run 44165632545; macOS 26, 15, 15-Intel.

- **M-29 Excel column resize: passed on all three runners** in the shared run, first attempt (60 px and back with "File's own sizes"). This build does not carry patch 33's resize change, so this is one good run after 15-Intel failed 4 of 4 — not closed. Tally on xcode-27 builds now: 15-Intel 4 of 5 fail, macOS 15 1 of 5, macOS 26 0 of 5.
- **Tab keys** (⌃Tab, ⌃⇧Tab, ⌘1, ⌘2, two focus states): pass on all three with a20970ea's new ⌃Tab path on macOS 15.
- **M-25 not seen**: T4.0 on 15-Intel opened the panel with ⌘O after Esc in the full run.
- Everything else in the shared and full suites passes (M-27 marks at four zooms, stall, several files in order, rotated page prints whole and vector, Excel formats and Find, ⌘O five states, the save question on close and quit, Immersive/Esc).
- Not app bugs: T1.5/T1.9 still expected minimum macOS 12 — the app correctly says 14.0 / minos 17.0 (D-195); audit fixed in 193881f. T4.6 and T4.9 on macOS 26 are the two known harness items. Windows startup and the Chromium reference job fail on the global.json pin (harness).

## platform/mac dc92616 (16 Nov, patches 30–31, built on xcode-27 with the macOS 27 SDK) — NOT signed off: M-29

**The question asked: does an app built with the macOS 27 SDK on the xcode-27 runner still launch and pass on macOS
26, 15 and 15-Intel? It launches on all three and passes everything except one new failure on macOS 15 (M-29).**

- **Minimum macOS is now 14** (D-195): set 10.0.403's Mac Catalyst SDK refuses a floor below 17.0. As pushed with 15.0
  the head did not build on xcode-27 (runs 43898330078, 43898682703); from 48609f1 the project says 17.0 and builds
  with `global.json` as pushed, no swap. My audit's T1.9 line now reads `minos 17.0`. No macOS 14 runner exists, so the
  new minimum itself is untested.
- Runs: **43899642846** (shared, c36919b + the Mac chat's trial patch), **43910573253** (full, same), **43911857655**
  (patch-29 case, same), **43922954973** (shared, dc92616 as pushed). App built on `xcode-27` (macOS 27.0.1, Xcode 27.1),
  run on the three usual runners. The Windows comparison job cannot build this pin, so no Windows numbers.

| Check | macOS 26 | macOS 15 | 15 Intel | Note |
|---|---|---|---|---|
| Launches; first frame in every timed launch (40 each) | ✅ (log) | ✅ | ✅ | |
| M-27 at four zooms, M-26 vector print, M-28, M-24, tab keys, stall | ✅ | ✅ | ✅ | |
| Patch 29: marks kept, question in five places, Cancel / Discard / Save, sheet pager | ✅ | ✅ | ✅ | |
| **Excel column resize by dragging** | ✅ 3/3 | ❌ 1 of 3 | ❌ 3 of 3 | **M-29** |
| Full regression (43910573253) | ✅ | ✅ | ✅ except M-25 once | 26: runner shut down after the last case, so results are from its log and it has no T2 numbers |

T2 on the xcode-27 build (probe, ms, median (worst) of 10): macOS 15 cold 7 653 (11 759), warm first render 3 003
(3 512); 15-Intel cold 9 425 (10 420), warm 3 066 (3 348). Open panel → page 310 / 885. In line with earlier builds.

**Update, head 9631897 (5ccb12c + docs; M-08 on macOS 15 — ⌃Tab taken where AppKit hands over events):** shared run
43933644211 — everything passes on macOS 26 and 15, including the tab keys in both focus states and the column resize;
15-Intel fails the column resize again (M-29, now 4 of 4 on Intel). Full run 43924148080 on dc92616: clean except
M-25 on Intel. Still not signed off.

**What blocks the sign-off:** M-29. Also open: M-25 (Intel, ⌘O after Esc, seen again once in the full run).
Not tested for patches 30–31: the encoding picker, and the pager after switching between Excel/Word/text tabs.

## platform/mac 684c479 (16 Nov, Foundation patch 29) — every test passes; sign-off waits only for a head that builds as pushed

**Where it stands.** On 684c479 nothing I test fails on any runner, and every bug M-01 to M-28 is closed except the
ones listed below. What I cannot yet do is point Arun at an app to download: as pushed, the head's `global.json` names
workload set 10.0.403 (needs Xcode 27.1; the runner has 26.6), so my runs build it with set 10.0.401 and the Mac
workflow's runs upload no app. Arun has chosen 10.0.401 for everyone; when Foundation changes the file I run the suites
once more on that head and the sign-off moves there with the download link. **Until then the last signed-off build
(e2a1cc8) stays withdrawn for macOS 15 (M-27).**

Runs: **43837485467** (shared, 03c05d5), **43839483442** (full, 03c05d5), **43848385969** (shared incl. patch-29 case,
f53dd82), **43852567799** (full, 684c479 = f53dd82 + docs). All three runners each. fbf8263 did not compile
(`MacCloseGuard.cs` CS4004); f53dd82 fixed it.

| Check | macOS 26 | macOS 15 | 15 Intel | Note |
|---|---|---|---|---|
| M-26 rotated page prints whole, **vector** (0 images, embedded fonts, text selectable) | ✅ | ✅ | ✅ | |
| M-28 ⌘F right after opening a file | ✅ | ✅ | ✅ | |
| M-27 mark under the pointer at 54, 79, 104, 154 % | ✅ | ✅ | ✅ | |
| **Patch 29** — marks kept with their tab (switch away and back) | ✅ | ✅ | ✅ | |
| Patch 29 — "Save the marks on …?" asked on: close tab, Close inactive tabs, Close all tabs, the window's close button, ⌘Q | ✅ ×5 | ✅ ×5 | ✅ ×5 | text: "It has 1 mark that is not saved…"; buttons Save · Save as… · Discard · Cancel |
| Patch 29 — Cancel keeps both tabs and the app; Discard on Quit quits, file untouched; Save on Quit quits, file changed | ✅ | ✅ | ✅ | |
| Patch 29 — Excel: drag a column edge (+60 px exactly), "File's own sizes" puts it back | ✅ | ✅ | ✅ | row resize not driven |
| Patch 29 — Excel: Next sheet shows sheet 2 (number and content) | ✅ | ✅ | ✅ | |
| M-24 several files at once, name order; M-08 / M-23 tab keys; stall check | ✅ | ✅ | ✅ | |
| Rotated page on screen, Excel grid / hidden sheet / Find, pinch (synthetic) | ✅ (pinch –) | ✅ | ✅ | |
| Full regression | ✅ | ✅ | ✅ | only my two test-side items on 26; no crash report |

**Open, not blocking** (unchanged): M-06 startup (real Mac), M-20 heavy vector page (library, B-27), M-18 Apple
Feedback, M-25 Intel-only intermittent ⌘O (not seen since e2a1cc8; real Intel Mac), recovery-message style, licence
text marked DRAFT. Not tested here: multi-file question ("File 1 of 2"), Save as… from the question, row resize,
a real trackpad, a real printer, Retina, macOS 12–14.

## Re-test on platform/mac 0e7c70d (16 Nov, Foundation patch 27) — NOT signed off: M-26, M-28 and the build

Runs **43754035832** (shared), **43756197743** (marking, four zooms), **43756373634** (full). All three runners.

**How this head was built — read first.** As pushed, 0e7c70d does not build on the `macos-26` runner: its `global.json`
names workload set 10.0.403, whose Mac Catalyst pack needs Xcode 27.1, and the runner's newest is 26.6. My workflow
changes that one line to 10.0.401 before building (the same change as the Mac chat's
`docs/mac/foundation/global-json-mac-workload-10.0.401.patch`). Everything below is for the app built that way. The
Windows comparison and the Chromium reference jobs fail on the same file, so there are no Windows numbers for this head.

| Check | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| **M-27** mark under the pointer at 54, 79, 104, 154 % | ✅ | ✅ | ✅ | fixed; showed on 15 and 15-Intel before, never on 26 |
| Mark on the /Rotate 90 page under the pointer; saved where shown | ✅ | ✅ | ✅ | |
| Stall after clicks on a PDF page | not seen | not seen | not seen | Ui answers, quits by itself in 0.2–0.8 s (two heads) |
| Tab keys, both focus states (M-08, M-23) | ✅ | ✅ | ✅ | |
| Several files at once: no crash, name order (M-24) | ✅ | ✅ | ✅ | |
| **M-26** rotated page prints whole | ❌ | ❌ | ❌ | landscape sheet, upright drawing area — still clipped |
| **M-28** ⌘F right after opening an Excel file | ❌ | ❌ | ❌ | |
| Excel grid, hidden sheet, Find on value and shown text | ✅ | ✅ | ✅ | |
| Synthetic pinch (now through the kit's `chuvadiPinch`) | – | ✅ 54→87→51 % | ✅ 54→84→62 % | no result on 26 |
| ⌘O in five states, Immersive/Esc, labels, Details, cold opens, Word | ✅ | ✅ | ✅ | |
| Full regression | ✅ | ✅ | ✅ | only my two test-side items on 26; no crash report |

**What blocks the sign-off:** M-26 (S2), M-28 (S3), and a head that builds as pushed (the `global.json` decision).
M-25 (Intel, intermittent ⌘O) was not seen on this head; it stays open for a real Intel Mac.

## Re-test on platform/mac df535ce and c969613 (16 Nov) — NOT signed off; earlier sign-offs withdrawn for macOS 15

**No build is signed off for macOS 15 at the moment.** The marking test, run back on 3bc7f68 and e2a1cc8, shows M-27
there too on macOS 15 and 15-Intel (never on macOS 26). The sign-off moves when Foundation PR 18 is on platform/mac and
M-27 passes at three zooms on every runner, and M-26 and M-28 are closed.

Runs: **43743104866** (marking on e2a1cc8), **43743245619** (marking on 3bc7f68), **43744319751** (shared, df535ce),
**43745397401** (full, df535ce), **43749197719** (shared, c969613). All three runners each.

| Check | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| M-27 mark under the pointer, 54 % and 104 % | ✅ | ❌ | ❌ | same on 3bc7f68, e2a1cc8, cf17eff, df535ce, c969613 |
| M-24 several files at once: no crash, name order | ✅ | ✅ (order once in two parts) | ✅ | fixed |
| Tab keys, no first responder and after a page click | ✅ | ✅ | ✅ | M-08 / M-23 fixed again |
| Stall after clicks on a PDF page (Mac chat, 16 Nov) | not seen | not seen | not seen | after three clicks: ⌘K opens, Next page works, quits by itself in 0.3–0.4 s (c969613, one run) |
| M-26 rotated page prints whole | ❌ | ❌ | ❌ | sheet now landscape, drawing area still upright → still clipped |
| M-28 ⌘F right after opening an Excel file | ❌ | ❌ | ❌ | |
| Excel Find on a value / on shown text ("50" in ₹1,234.50) / absent | ✅ 1 / 1 / 0 found | ✅ | ✅ | patch 26 item complete |
| Synthetic pinch zooms | – | ✅ | ✅ | no result on 26 (my gesture doesn't arrive) |
| Full regression (df535ce) | ✅ | ✅ | ✅ | only my two test-side items on 26 |

## Re-test on platform/mac cf17eff (11 Nov, Foundation patch 26) — NOT signed off

**The sign-off stays on e2a1cc8.** cf17eff has two S1s and a regression. Runs **42937512173**, **42939932567**,
**42946887069** (shared suite + patch-26 case, all runners) and **42937653368** (full suite, all runners).

| Check | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| M-24 several files at once, in name order | ❌ crash | ❌ crash | ❌ crash | the sort throws (HybridGlobalization) and the app ends — S1 |
| Tab keys ⌃Tab, ⌃⇧Tab, ⌘1, ⌘2 with no first responder | ✅ | ✅ | ✅ | |
| Tab keys after a click on the page | ❌ 3/3 | ❌ 1/3 | ❌ 2/2 | M-08 / M-23 regressed |
| Rotated page on screen (/Rotate 90) | ✅ | ✅ | ✅ | landscape, every mark follows (`screenshots/P26-cf17eff-rotated-view-macos15.png`) |
| Rotated page: mark saved where it is shown | ✅ | ✅ | ✅ | file and screen agree |
| Mark lands under the pointer (rotated and unrotated) | ❌ | ❌ | ❌ | **M-27**, S1 |
| Rotated page: print | ❌ clipped | ❌ | ❌ | **M-26**; still vector |
| Excel grid as the file holds it (₹1,234.50, date, merged title, 3.14159) | ✅ | ✅ | ✅ | |
| Excel hidden sheet dimmed, marked "hidden", opens | ✅ | ✅ | ✅ | `screenshots/P26-cf17eff-xlsx-hidden-sheet-macos15.png` |
| Excel Find on a value ("1234" → 1 found; "7777" → 0 found) | ✅ | ✅ | ✅ | |
| Excel Find on shown text | ⏳ | ⏳ | ⏳ | my search word was wrong; corrected for the next run |
| ⌘F opens Find straight after opening a file | ❌ | ❌ | ❌ | **M-28**; the Find button works |
| Pinch: synthetic trackpad gesture zooms the page | – | ✅ 54→87→52 % | ✅ 54→87→54 % | on 26 my synthetic gesture doesn't arrive, so no result there; a real trackpad is still Arun's check |
| Cold start with one PDF, Word on a cold start | ✅ | ✅ | ✅ | |
| ⌘O in five states, Immersive/Esc, labels, Details | ✅ | ✅ | ✅ | |
| Full regression | T4.14 ❌ (the M-24 crash) | same | same | otherwise as e2a1cc8 |

## SIGN-OFF moved to platform/mac e2a1cc8 (11 Nov 2026, Foundation patch 25) — WITHDRAWN for macOS 15 on 16 Nov (M-27)

**Verdict: still ready for Arun's check**, now on e2a1cc8. Runs **42903578048** and **42906361892** (shared suite plus
the new patch-25 case, all three runners) and **42903751170** (full suite, all three runners).

| Patch-25 check | macOS 26 | macOS 15 | 15 Intel |
|---|---|---|---|
| Cold start with one PDF (Open With): straight into the Reader, tab and page shown, Home never showing | ✅ | ✅ | ✅ |
| Four files at launch (three PDFs + a Word file): four tabs, one process, no error | ✅ | ✅ | ✅ |
| Six more at once while running: ten tabs, one process, no error | ✅ | ✅ | ✅ |
| ⌘n with ten tabs lands on the right tab | ✅ | ✅ | ✅ |
| Word file on a cold start shows its text | ✅ | ✅ | ✅ |
| M-08 / M-23 tab keys, both focus states | ✅ | ✅ | ✅ |
| Full regression | ✅ | ✅ | ✅ |

The full suite's only failures are my two test-side items on macOS 26 (password typing in the long run, xlsx marker).
My Word fixture has no parts that Docs would skip, so "skipped parts named" (Docs 2.1.0) is **not exercised here**.

**Two small bugs filed on this round, not blocking Arun's check:** **M-24** (tabs from several files don't follow the
order given; the "several files at once" open item itself is closed — all files open) and **M-25** (Intel runner only,
intermittent: first ⌘O straight after Esc opens no panel; it replaces the "one-off" line in the table below).

Getting the app: use the Mac workflow run for e2a1cc8 — https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42899731526
→ Artifacts → **Chuvadi-mac-universal-unsigned**. Install steps and the ten things to try are unchanged, below; in
item 3, "several PDFs at once" now works — please look at the tab order instead (M-24).

## SIGN-OFF — platform/mac 3bc7f68 (11 Nov 2026) — WITHDRAWN for macOS 15 on 16 Nov (M-27)

**Verdict: ready**, on the three GitHub runners I can reach (macOS 26.x Apple Silicon, macOS 15 Apple Silicon, macOS 15
Intel). Every bug M-01 to M-23 is closed except the ones listed under "Open, not blocking". Nothing here was run on
a real Mac, on macOS 12–14, or on a Retina display. Those are Arun's checks below.

Runs on 3bc7f68: **42862906806** and **42872524734** (shared suite: ⌘O in five states, tab keys, Immersive, labels,
Details), **42863094262** (full suite), **42872804427** (passwords + M-18 recovery). All three runners each.

| Area | Result on 3bc7f68 |
|---|---|
| Build, universal bundle, ad-hoc signature, Info.plist, legal files, third-party audit | ✅ |
| Menu bar (File, Edit, View, Document, Window, Help), ⌘ labels, Settings… ⌘, | ✅ |
| Open (button, ⌘O in five states, launch with a PDF, single instance with tabs) | ✅ |
| Tab keys ⌃Tab, ⌃⇧Tab, ⌘1/⌘2 — with and without the page focused (M-08, M-23) | ✅ |
| Immersive ⌃⌘F, Esc leaves; green light is Zoom; no F11 / Ctrl labels | ✅ |
| Passwords: AES-256, AES-128, RC4, wrong then right, owner-only | ✅ |
| Print through the macOS panel: vector (fonts embedded, 0 images, text selectable), marks drawn; no-print file refused | ✅ |
| Clipboard text + PNG snapshot, Copy file path, Show in Finder | ✅ |
| Settings, Licences (5 tabs, .NET runtime notices), 5 themes, interface sizes | ✅ |
| Damaged / unreadable files (plain message, Details shows the .NET text), many tabs, no network, fresh / corrupt / read-only settings, low memory | ✅ |
| Quit (⌘Q and terminate): no crash report | ✅ |
| Web-process crash (M-18): app reopens the same screen with a message and a log line | ✅ |

**Open, not blocking**

| Item | State |
|---|---|
| M-06 startup time | waiting on a real Mac. On the VMs: warm first render ~2.5–3 s (Windows ~1.7 s), cold 6–9 s |
| M-20 heavy vector page never draws | library, with B-27; needs Arun's real CAD PDF |
| M-18 root cause | Apple's accessibility layer on macOS 26 (a press landing on plain text). App recovers; Apple Feedback to file (D-154) |
| Several files opened at once from Finder | TabsService overlapping-opens patch is with Foundation (coordinator, 10 Nov) |
| Two one-off results on the Intel runner | (1) a7be951, once in 5 runs: Immersive came up with the page left as its "page 1" placeholder and no exit button; (2) a7be951 and 3bc7f68, full suite only: ⌘O straight after Esc opened no panel. The dedicated ⌘O test passes in all five states on Intel. Not reproducible, so not filed — please watch both on a real Intel Mac |
| Recovery message style | uses the green success tick; asked whether it should be the plain info style |
| Licence text | opens with "DRAFT, to be reviewed by counsel" |
| My harness | password typing on macOS 26 in the long full run, and the xlsx marker on sheet 2 — test-side only; the dedicated runs pass |

### For Arun: getting the app
1. Open the Mac workflow run for 3bc7f68: https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42839767989
   → Artifacts → **Chuvadi-mac-universal-unsigned** (48 MB, kept until 8 Feb 2027).
2. Unzip until you see `Chuvadi.app` (GitHub wraps it in a second zip) and drag it into **Applications**.
3. Double-click it. macOS will refuse the first time. Open **System Settings → Privacy & Security**, find the line
   about Chuvadi, click **Open Anyway**, then **Open**. (Terminal alternative:
   `xattr -dr com.apple.quarantine /Applications/Chuvadi.app`.) Only the first launch needs this.
4. Note the Mac model, chip and macOS version, since no real Mac has run this build yet.

### Ten things to try first
1. **First launch:** no white flash, traffic lights on the left, and how long until the Home screen shows (M-06 — a
   stopwatch guess is fine; `~/Library/Logs/Chuvadi/startup.log` has the exact numbers).
2. **Sharpness on Retina:** text, icons, and a PDF page at 100 % and 400 %. CI has no Retina display.
3. **Open three ways:** ⌘O, drag a PDF from Finder onto the window, and right-click a PDF → Open With → Chuvadi while
   it is running (should be a new tab, no second Dock icon). Then several PDFs at once — a known open item.
4. **Trackpad:** two-finger scroll, pinch to zoom the page. CI has no trackpad.
5. **Tabs and keys:** ⌃Tab, ⌃⇧Tab, ⌘1…⌘9, ⌘K, ⌘F, ⌃⌘F into Immersive and Esc out.
6. **Mark and save:** highlight, add a note, sign; Save, then Save as; reopen the saved file in Preview.
7. **Print to a real printer:** the macOS panel, the local-network question on first use, and the paper — text
   should be sharp (vector), marks included. Then try a no-print-permission PDF: it must be refused.
8. **Your real CAD PDF (M-20 / B-27):** does the heavy page draw, and how long does it take next to Windows?
9. **Word and Excel files,** a password-protected PDF, and one damaged file (plain message, no crash).
10. **VoiceOver (⌘F5) on macOS 26:** Settings → Appearance and About → Licences with VO-Space. If the screen
    reloads with "Part of Chuvadi stopped unexpectedly…", that is M-18 recovering as designed — note it.

The full list is `docs/mac/REAL-MAC-CHECKS.md` on platform/mac. If an Intel Mac or a Mac on macOS 12–14 is at hand,
items 1, 3 and 5 there matter most: CI has neither.

## Re-test on platform/mac 0ea9f09 (10 Nov) — not signed off

Runs **42747197649** (full suite, all runners) and **42747105294**, **42749295189**, **42754603463** (shared suite, all runners).
**Regression is clean**. The only failures in the full suite are my two known test-side items (T4.6 typing on macOS 26
in the long run, T4.9 xlsx marker on sheet 2). M-03, M-09, M-10, M-14, M-15, M-18 recovery, M-21, T1.10, print and
robustness all pass. **M-08 and M-23 are not confirmed**: on every runner the tab strip doesn't change after ⌃Tab, ⌃⇧Tab
or ⌘1 (screenshots per key). The Mac smoke reports the opposite on the same code, so the two set-ups differ somewhere;
details in BUGS. Sign-off waits for that.

## Re-test on platform/mac 812079f (10 Nov, Foundation fc6286a) — current state

Runs **42729787491** (full suite, all runners), **42729700046**, **42736222709**, **42737825523** (new "shared" suite:
T4.0, M-08/09/10, M-14, T3.5 — all runners).

| Case | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| M-08 Shortcuts labels | ✅ | ✅ | ✅ | "⌃Tab · ⌃⇧Tab" |
| M-08 ⌃Tab / ⌃⇧Tab switch tabs | ❌ | ❌ | ❌ | the active tab doesn't change, even after a click on the page |
| M-23 ⌘1 Go to tab 1 | ❌ | ❌ | ❌ | new; likely the same cause |
| M-09 no F11, Immersive label | ✅ | ✅ | ✅ | |
| M-10 green light "Zoom" | ✅ | ✅ | ✅ | |
| M-14 Details shows .NET text | ✅ | ✅ | ✅ | "Access to the path … is denied." |
| M-15 ⌘O opens the panel | ✅ | ✅ | ✅ | my earlier ❌ were a harness error (panel is layer 8) |
| M-21 Esc leaves Immersive | ✅ | ✅ | ✅ | |
| M-03 quit | ✅ | ✅ | ✅ | |
| M-18 recovery / T1.10 Licences | ✅ / ✅ | ✅ | ✅ | |
| T4.7 print vector, T4.8 no-print | ✅ | ✅ | ✅ | |
| T3.7 menus, T3.7c no Ctrl/F11/⌘Tab labels | ✅ | ✅ | ✅ | |
| T4.12–T4.14, T5.4, T5.5, T5.7, T5.9 | ✅ | ✅ | ✅ | |
| T4.6 passwords | ⚠️ harness (full suite) | ✅ | ✅ | still my typing on 26 in the long run; not Secure Event Input (checked: none held). Dedicated runs pass |
| T4.9 xlsx | ⚠️ | | | harness artefact (marker on sheet 2), as before |
| T5.3 heavy vector | ❌ | | | M-20 |

## Re-test on platform/mac dd67166 (10 Nov) — current state

Run **42718754219** (full suite, 10-run timing sets, all three runners).

| Case | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| T3.5 Esc leaves Immersive | ✅ | ✅ | ✅ | **M-21 fixed** |
| T5.10 quit | ✅ | ✅ | ✅ | M-03 still fixed: 0 crash reports in 63 macOS 26 launches |
| T1.10 Licences | ✅ | | | tabs incl. .NET runtime; Mono notices shown — **T1.10 passes** |
| M-18 recovery | ✅ | ✅ | ✅ | as on b790370 |
| T3.7 menus | ✅ | ✅ | ✅ | |
| T4.0 ⌘O | ❌ | ❌ | ❌ | M-15 (in progress) |
| T4.7 print vector | ✅ | ✅ | ✅ | |
| T4.6 passwords | ⚠️ harness | ✅ | ✅ | on 26 the full suite's keystrokes still don't land after the print cases; the case now reports any leftover Secure Event Input holder (next run) |

T2 on dd67166 (probe, ms, median of 10): cold first render 26 **7 989**, 15 **6 185**, Intel **8 981**; warm first
render 2 958 / 2 517 / 3 009; Open panel → page **349** / 461 / 674. Windows same run: first render 1 689.
**The macOS 26 rise I flagged on b790370 did not continue**: Open panel → page fell from 985 to 349 ms and cold from
11.3 to 8.0 s on the same code path. That is runner noise, not a trend. What stays true across builds: cold starts on
these VMs are 6–9 s and warm first render ~2.5–3 s against Windows' ~1.7 s (M-06).

## Re-test on platform/mac b790370 (10 Nov, D-154) — current state

Runs **42697565346** and **42699530423** (passwords + M-18 recovery, all runners), **42697607808** (full suite, 10-run
timing sets, all runners).

| Case | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| M-18 Accessibility press → recovery | ✅ recovered | ✅ (no crash) | ✅ (no crash) | same screen, tab kept, plain message, log line, no error bar |
| T1.10 Licences screen | ✅ opens | ✅ | ✅ | Licence agreement · Licence · Privacy · Third-party notices · .NET runtime (`screenshots/T1.10-b790370-licences-screen-macos15.png`); the Mono-notices check runs in the next full suite |
| T3.7 menus incl. Settings… ⌘, | ✅ | ✅ | ✅ | M-11 fixed; File has Open a file… ⌘O |
| T4.0 ⌘O opens the panel | ❌ | ❌ | ❌ | M-15 |
| T3.5 Esc leaves Immersive | ❌ | ❌ | ❌ | M-21 |
| T5.10 quit | ✅ | ✅ | ✅ | M-03 fixed (0 crash reports) |
| T4.7 / T4.8 print | ✅ / ✅ | ✅ / ✅ | ✅ / ✅ | |
| T4.6 passwords | ✅ (pw runs) | ✅ | ✅ | the full-suite failure on 26 is my typing, see harness note |
| T5.4, T5.5, T5.7, T5.9 | ✅ | | | |

T2 on b790370 (probe, ms, median (worst) of 10):

| Runner | Cold first render | Warm window / first render | PDF first page warm | Open panel → page |
|---|---|---|---|---|
| macos-26 | 11 290 (12 488) | 1 080 / 2 713 (3 069) | 3 044 | 985 (1 069) |
| macos-15 | 6 019 (7 711) | 651 / 2 600 (3 350) | 2 949 | 394 (492) |
| macos-15-intel | 6 127 (6 690) | 1 307 / 2 314 (2 387) | 2 171 | 713 (819) |
| Windows, same run | — | 622 / 1 683 (6 737) | — | — |

**Watch:** on macOS 26, Open panel → page has risen three builds running (00a5975 154 → 83207af 586 → b790370 985 ms), and
so has the cold first render (4.6 → 7.6 → 11.3 s). The other runners moved both ways. It starts with the
off-Ui-thread page rendering (b41f25c), but one run per build can't separate that from runner noise; see the status.

## Re-test on platform/mac 83207af (10 Nov) — current state

Rebased onto Foundation b41f25c (pages render off the Ui thread); Mac fixes for M-17, M-18, M-19, M-21, M-22 and M-03's
second form. Runs: **42673993820** (passwords + Settings, all runners), **42674315117** (full suite, 10-run timing sets,
all runners — the Intel job ran to the end, but GitHub failed to upload its evidence (`ENOTFOUND`), so Intel results come
from the job log only and it has no T2 numbers), **42676250705** (M-18 with WebKit log capture).

| Case | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| T4.6 passwords | ✅ (pw run) | ✅ | ✅ | M-17 holds. In the full suite on 26 my keystrokes didn't land in the field (value read back empty) — test-side, the dedicated run passed |
| Settings › Appearance | ✅ mouse / ❌ AXPress | ✅ | ✅ | **M-18 re-scoped**: a mouse click works on 26; an Accessibility press crashes WebKit's web process inside Apple's accessibility layer and the Ui doesn't recover (run 42686357055) |
| Error log | ⚠️ | — | — | M-19: `chuvadi.log` now written, but with the follow-on dispose error, not the cause |
| T5.10 quit | ✅ | ✅ | ✅ | **M-03 fixed**: 0 crash reports in 64 macOS 26 launches |
| T3.5 Esc leaves Immersive | ❌ | ❌ | ❌ | M-21 not fixed |
| T4.7 print vector / M-22 | ✅ / ✅ | ✅ | ✅ | the local-network alert now explains itself |
| T4.8 no-print refused | ✅ | ✅ | ✅ | |
| T3.7 menus | ✅ | ✅ | ✅ | File 6 · View 33 · Document 11; no ⌘, (M-11), no ⌘O (M-15), Help empty |
| T4.12b snapshot → PNG | ✅ | ✅ | ✅ | the macOS 26 miss on 00a5975 was the test |
| T4.12, T4.13, T4.14 | ✅ | ✅ | ✅ | |
| T5.3 heavy vector | ❌ | | | never draws (M-20); many pages: first page 1.6 s (0.9 s on c6d7705) |
| T5.5 low memory | ✅ | | | now opens under pressure |
| T5.4, T5.7, T5.9 | ✅ | | | |
| T1.10 Licences | ⏳ | | | run 42689473198: every Settings section clicked with the mouse is fine on 26; the Licences button was still pressed through Accessibility and hit M-18 — harness now clicks it, next build |

**Page rendering — no hang seen.** All 40 timed launches on each runner drew their first frame; launch-with-PDF showed
the page 2/2; Open panel → page 10/10 on every runner. Open panel → first page (median / worst): macOS 26 **586 / 829 ms**
(00a5975: 154), macOS 15 **121 / 141 ms** (295). So it is faster on 15 but slower on 26.

T2 on 83207af (probe, ms, median (worst) of 10):

| Runner | Cold first render | Warm window / first render | PDF first page cold / warm |
|---|---|---|---|
| macos-26 | 7 641 (9 569) | 895 / 2 345 (2 415) | 9 907 / 2 830 |
| macos-15 | 3 315 (4 022) | 420 / 2 114 (2 171) | 3 629 / 2 323 |
| Windows, same run | — | 622 / 1 611 (1 852) | — |

## Re-test on platform/mac 00a5975 (9 Nov, D-148) — current state

Trimmed Catalyst Release launch (AT-03). Runs 42646315081 (full suite, all runners), 42656778614, 42658809276 and
42661249171 (password and M-18 cases, all runners). Anything not listed here is as on c6d7705 below.

| Case | macOS 26 | macOS 15 | 15 Intel | Note / bug |
|---|---|---|---|---|
| T1 build + audit | ✅ | — | — | trimmed bundle builds and launches |
| T3.7 menu bar | ✅ menus full | ✅ | ✅ | File 4 · View 26 · Document 10 everywhere, macOS 26 included (M-01 menus fixed); still no ⌘O (M-15), ⌘, (M-11), Help empty |
| T4.6 passwords | ✅ | ✅ | ✅ | AES-256/128, RC4, wrong → message → right, empty submit, owner-only — **M-17 verified fixed** |
| T4.7 print vector / T4.8 no-print refused | ✅ / ✅ | ✅ / ✅ | ✅ / ✅ | as on c6d7705 |
| T4.12 copy path / T4.13 Show in Finder / T4.14 single instance | ✅ | ✅ | ✅ | |
| T4.12b snapshot → PNG | ⚠️ | ✅ | ✅ | on 26 the drag didn't draw a region (Snapshot mode on, no selection) so only the earlier text was on the pasteboard; passed on 26 on c6d7705 — harness timing, re-run with the next build |
| Settings › Appearance | ❌ | ✅ | ✅ | **M-18 narrowed**: Appearance kills the Ui on macOS 26 from Home or Reader; Settings itself is fine. T1.10 Licences and T3.2 Settings shots unverified on 26 until fixed |
| T3.5 Esc leaves Immersive | ❌ | ❌ | ❌ | M-21 (D-148) |
| T5.10 quit | ❌ | ✅ | ✅ | M-03, 8 crash reports on 26 |
| Error log (D-132) | ❌ | ❌ | ❌ | M-19: 86 log folders, only `startup.log` |
| T5.4 many tabs, T5.7 network, T5.9 fresh/corrupt/read-only | ✅ | | | |
| T5.3 heavy vector, T5.5 low memory | ❌ | | | M-20 (D-148: on Arun's list with B-27) |

T2 on 00a5975 (probe, ms, median of 10): warm first render macOS 26 **2 106**, 15 **2 781**, Intel **3 997**; cold first
render 4 559 / 5 702 / 10 521. Open panel → first page 154 / 295 / 2 054. Windows in the same run: window 596, first
render **1 564** (client-area probe, D-127). Trimming did not change the Mac startup; Intel is slower than on c6d7705
(2 396) — same VM type, so most likely runner variance; I'll watch it on the next build before calling it.

## Re-verification on platform/mac c6d7705 (9 Nov) — current state

Runs 42534074875 (full + 10-run timing sets), 42538220489 (function cases) and 42548656656 (print), all three runners.
Bug statuses live in BUGS.md. The panel's Save-as-PDF sheet could not be driven reliably from outside (the M-22 alert
and the sheet's default name got in the way), so the vector check reads the job macOS hands to CUPS instead — the same
PDF Save as PDF writes.

| Case | macOS 26 | macOS 15 | 15 Intel | Evidence / bug |
|---|---|---|---|---|
| T1 build, tests, restore, bundle audit | ✅ | — | — | 0 warnings; Core 194/194, Hosting 59/59; 279 assemblies all Microsoft or Arun's; icon now in the bundle; legal files 0644; zip 47.7 MB, 495 files identical |
| T1.6 Launch Services | ✅ | ✅ | ✅ | |
| T2.3 launch with a PDF → page | ✅ 22/22 | ✅ 22/22 | ✅ 22/22 | M-02 fixed |
| T3.5 window | ✅ | ✅ | ✅ | 1100×720 centred, page at the top edge, minimise ✅ (M-04, M-07 fixed) |
| T3.6 Immersive ⌃⌘F | ✅ enters / ❌ Esc | ✅ / ❌ | ✅ / ❌ | M-21 |
| T3.7 menu bar | ⚠️ intermittent | ✅ except ⌘O, ⌘, | ✅ except ⌘O, ⌘, | M-01 (26), M-11, M-15 |
| T4.0 ⌘K at launch / ⌘O | ✅ / ❌ | ✅ / ❌ | ✅ / ❌ | M-15 (shared patch) |
| T4.1 Open panel → Reader | ✅ | ✅ | ✅ | M-16 fixed |
| T4.6 passwords | ❌ | ⏳ | ⏳ | prompt ✅; any submit kills the Ui — M-17 |
| T4.8 no-print permission | ✅ | ✅ | ✅ | Windows message shown, no panel, no CUPS job |
| T4.7 print → macOS panel, vector | ✅ | ✅ | ✅ | run 42548656656: "Print 2 pages" → native panel (preview) → Print to the paused test queue → the spooled job is a 2-page PDF made by macOS (Quartz PDFContext): fonts embedded as subset TrueType, **no images**, all text extractable incl. the free-text comment, **0 live annotations, 0 form fields** (flattened), marks drawn as vector (`evidence/T4.7-printed-annotated-macos15.pdf`, `screenshots/T4.7-printed-page1-rendered.png`). Page size follows the panel's paper (Letter on the en-US runner). macOS 26 also asks for local-network access (M-22) |
| T4.9 formats | ✅ | | | PDF, docx, xlsx (2 sheets, merged row), md, txt, html, Tamil name; Excel shows raw values (shared Sheets display text not released) |
| T4.12 clipboard text / PNG | ✅ / ✅ | ✅ / ✅ | ✅ / ✅ | File › Copy file path → path; View › Snapshot a region → Copy → `public.png` |
| T4.13 Show in Finder | ✅ | ✅ | ✅ | Finder selection = the file |
| T4.14 single instance | ✅ | ✅ | ✅ | 3 tabs in order, one process |
| T5.1 damaged / hostile | ✅ | | | truncated, bad xref, garbage, empty → "This PDF is damaged… rebuild as a new copy"; missing docx part → clear message; bomb.docx and far-cell.xlsx don't block the next open |
| T5.3 large | ✅ 500 pages / ❌ heavy vector | | | many-pages: first page 0.93 s, RSS 240 MB; heavy vector: M-20 |
| T5.4 many tabs | ✅ | | | 15 opened, RSS 207 → 232 MB, 15/15 restored |
| T5.5 low memory | ⚠️ | | | alive; the heavy file stays "Opening…" (M-20) |
| T5.7 network | ✅ | | | no sockets |
| T5.8 locale | ✅ | | | Ui unaffected by en-IN/de-DE/ta-IN; clock 24 h |
| T5.9 fresh / upgrade / corrupt / read-only | ✅ | | | no sample data on a fresh install now |
| T5.10 quit | ❌ | ✅ | ✅ | M-03 second form on 26 |
| Settings after the Reader | ❌ | — | — | M-18 |
| Error log (D-132) | ❌ | | | M-19 |

### T2 on c6d7705 (ms, median (worst), 10 launches each)

| Runner | Cold window / first render (probe) | Warm window / first render (probe) | Warm first render (app) | PDF first page — cold / warm (probe) | Open panel → first page |
|---|---|---|---|---|---|
| macos-26 arm64 | 2 422 / 4 014 (5 633) | 461 / 2 039 (2 151) | 2 008 | 4 838 (5 224) / 2 689 (2 901) | 161 (651) |
| macos-15 arm64 | 4 005 / 6 693 (9 088) | 870 / 2 916 (3 726) | 2 792 | 9 695 (11 801) / 4 840 (5 456) | 662 (912) |
| macos-15-intel | 4 864 / 6 541 (7 771) | 1 374 / 2 396 (2 782) | 2 431 | 7 436 (11 346) / 4 245 (7 107) | 793 (969) |
| Windows, same run (client-area probe, D-127) | — | 646 / 1 635 (1 890) | — | — | — |

Method as below (same probe, same rule). PDF first page = launch with the file (Finder double-click) → first frame
with the white page and its text. Open panel → first page = from pressing Open in the panel to the page on screen.
Reading: warm first render is 1.25–1.8× Windows' in the same run; window → first render takes 1.0–2.0 s on the Mac
runners against 1.0 s on Windows. Cold Mac launches remain 4–7 s on these VMs (M-06 open; real-Mac numbers will decide).

Runners: `macos-26` = macOS 26.7.2, Apple M1 (virtual), 1920×1080 · `macos-15` = macOS 15.7, Apple Silicon (virtual),
1920×1080 · `macos-15-intel` = macOS 15.7.9, Intel i7-8700B, 1920×1080. **No HiDPI mode on any runner** (every
display mode has pixel size = point size), so Retina could not be tested (real-Mac item). **macOS 12, 13, 14: no runner
images** — not testable here.

Legend: ✅ pass · ❌ fail (bug filed) · ⏳ not yet testable (blocked by a bug, re-run after the fix) · ℹ️ measured ·
🖥 real-Mac only.

## Summary

| Case | macOS 26 | macOS 15 | 15 Intel | Evidence / bug |
|---|---|---|---|---|
| T1.1 clean build, 0 warnings, warnings-as-errors | ✅ | — | — | run 42487095203 T1 job: "Build succeeded. 0 Warning(s) 0 Error(s)" |
| T1.2 Core + Hosting tests on macOS | ✅ 178/178, 48/48 | — | — | `t1-2-*.txt` |
| T1.3 restore audit | ✅ | — | — | 69 packages; every Chuvadi/LiPicons .nupkg SHA-512 = `ci/packages`; rest Microsoft |
| T1.4 universal | ✅ | — | — | the one Mach-O (`ChuvadiReader.Mac`) is x86_64 + arm64 |
| T1.5 Info.plist | ✅ | — | — | id `in.sthraas.chuvadi.reader`, copyright exact, PDF Editor + DOCX/XLSX/md/txt/log/html Viewer, all Alternate, `LSMinimumSystemVersion` 12.0, `UIDeviceFamily` [6], 1.0 (1) |
| T1.5 app icon | ❌ | ❌ | ❌ | **M-05** — no icon in the bundle; Dock shows the blank generic icon (`screen-with-dock`) |
| T1.6 Launch Services | ✅ | ✅ | ✅ | candidate for pdf/docx/xlsx/md/txt/html; default only for .xlsx, where no other app on the runner opens it |
| T1.7 ad-hoc signing | ✅ | — | — | `codesign --verify --deep --strict` ok; entitlements = `app-sandbox false` only; `spctl` rejected (expected unsigned → 🖥 Gatekeeper flow) |
| T1.8 zip round trip | ✅ | — | — | 46.6 MB zip; 484 files identical after `ditto -x` |
| T1.9 minimum OS | ✅ | — | — | `LC_BUILD_VERSION` platform 6 (Mac Catalyst) minos 15.0 = macOS 12 |
| T1.10 legal files | ✅ | — | — | five files in `Contents/Resources/legal`, repo texts byte-identical, DRAFT lines kept; mode bits **M-12** |
| T1.10 Licences tabs in the app | ⏳ | ⏳ | ⏳ | Settings opens cleanly on a fresh launch (T4.0b ✅ all runners); the Licences check waits for the harness's section names and for M-16 not to have fired |
| T1.11 no third-party code | ✅ | — | — | 277 assemblies: 214 Microsoft/.NET/MAUI (by key token or MAUI name), 63 Arun's (Chuvadi.*, ChuvadiReader.*, LiPicons); 0 unclassified; native links only `/System`, `/System/iOSSupport`, `/usr/lib`; 31 font files, all five families in THIRD-PARTY-NOTICES |
| T1.12 no test/dev code | ✅ | — | — | no .pdb, no DevTools, no Test/Preview assemblies |
| T2 startup | ℹ️ | ℹ️ | ℹ️ | below; **M-06** |
| T2.3 first page of a PDF | ❌ | ❌ | ❌ | launching with a PDF never shows it (**M-02**); through the Open panel the tab opens but no page is ever drawn (**M-16**) |
| T3.1 screens | ⏳ partial | | | Home (5 themes), Open panel, error states captured; Reader blocked by **M-16** |
| T3.2 five themes | ✅ Home | | | light, dark, palm, indigo, contrast seeded and shown on Home; kept on relaunch |
| T3.3 interface size 125/150 % | ⏳ | | | Home only; Reader blocked |
| T3.3 Retina | 🖥 | 🖥 | 🖥 | no HiDPI display mode on any runner |
| T3.5 traffic lights left, 15 px, gap 9 | ✅ | ✅ | ✅ | AX: Close @12, Minimize @36, Zoom @60, each 15×15 (pitch 24 = 15 + 9) |
| T3.5 minimise / zoom / close | ✅ | ✅ | ✅ | minimise → AXMinimized; zoom 1024×768 → 1920×971 and back; close quits the app (as Windows) |
| T3.5 zoom label | ❌ | | | **M-10** |
| T3.5 title-bar band | ❌ | ❌ | ❌ | **M-04** |
| T3.5 opening size | ❌ | ❌ | | **M-07** |
| T3.6 Immersive ⌃⌘F / F11 | ⏳ | ⏳ | ⏳ | needs an open document (M-02/M-15); no menu item for ⌃⌘F (M-01) |
| T3.7 menu bar | ❌ | ❌ | ❌ | **M-01**, **M-11** |
| T3.7 ⌘ labels in the Ui | ✅ Home | ✅ | ✅ | left bar "Open ⌘O", "Find ⌘F", top bar chip "⌘K"; Settings › Shortcuts not yet captured — code shows "⌘Tab" and "F11" there (**M-08**, **M-09**) |
| T4.0 keyboard reaches the app | ✅ ⌘K / ❌ ⌘O | ✅ / ❌ | ✅ / ❌ | ⌘K opens the bar right after launch, no click needed; ⌘O does nothing (**M-15**) |
| T4.1 Open panel | ✅ panel / ❌ view | ✅ / ❌ | ✅ / ❌ | Open button → native "Open a document" panel (Documents, sidebar, Cancel/Open); chosen file becomes a tab + recent; Reader never renders (**M-16**) |
| T4.12 clipboard, T4.13 Show in Finder, T4.7/T4.8 print, T4.6 passwords, T4.9 formats, T4.2–T4.5 | ⏳ | ⏳ | ⏳ | each needs a working Reader; after M-16 the Ui ignores every command, so these show nothing yet (no false fails filed) |
| T4.14 single instance | ❌ | ❌ | ❌ | one process (✅); files sent by `open -a` never arrive (**M-02**) — only the panel-opened tab exists |
| T4.15 folders | ✅ | | | state in `~/Library/Application Support/Chuvadi`, logs in `~/Library/Logs/Chuvadi`, WebKit data under the bundle id; nothing in `~/.config` |
| T5.5 low memory | ✅ | | | alive under `memory_pressure -l critical` (WebKit logged the pressure and cleared caches) |
| T5.7 network | ✅ | | | no socket from the app or its WebKit processes during the run, incl. an HTML page with a remote `<img>` (not opened — re-check after M-15) |
| T5.8 locale en-IN / de-DE / ta-IN | ⏳ | | | clock `HH:MM:SS` unchanged by locale; number formats need an open .xlsx |
| T5.9 corrupt settings | ✅ | | | `{ not json` → app starts with defaults, file left as is (not overwritten until a setting changes) |
| T5.9 read-only state folder | ✅ | | | app starts and runs |
| T5.9 upgrade (dark, 125 %) | ✅ | | | both kept |
| T5.9 fresh install | ❌ known | ❌ | ❌ | sample Home data (D-94 H-12, not re-filed) |
| T5.10 quit | ❌ | ✅ | ✅ | **M-03** on macOS 26 (⌘Q and terminate) |
| T5.1, T5.3, T5.4 | ⏳ | | | need a working Reader (M-16) |

## T2 — startup (ms)

Two clocks. **Probe** = my `macdrive firstframe`: from the `NSWorkspace` launch call to (window on screen) and (first
captured frame with painted Ui, ≥ 40 colours — Home). **App** = the app's own `startup.log`, from process start.
Cold = `sudo purge` before each launch; warm = back-to-back. 10 launches each; median (worst).

| Runner | Round | Cold — probe | Cold — app | Warm — probe | Warm — app | Warm: main → WebView ready → first render (app) |
|---|---|---|---|---|---|---|
| macos-26 arm64 | 1 | 3 607 (7 369) | 4 466 (5 567) | 2 381 (3 201) | 2 200 (2 446) | 93 → 360 → 2 200 |
| macos-26 arm64 | 2 | 9 700 (10 614) | 8 475 (9 474) | 3 542 (4 993) | 3 496 (4 059) | 168 → 650 → 3 496 |
| macos-15 arm64 | 1 | 4 656 (5 669) | 4 181 (5 225) | 2 647 (2 858) | 2 431 (2 657) | 126 → 458 → 2 431 |
| macos-15 arm64 | 2 | 3 260 (3 553) | 2 991 (3 357) | 2 080 (2 090) | 1 918 (1 945) | 64 → 239 → 1 918 |
| macos-15-intel x64 | 1 | 8 216 (9 681) | 7 678 (8 431) | 2 403 (5 537) | 2 442 (5 081) | 158 → 1 041 → 2 442 |
| macos-15-intel x64 | 2 | 10 874 (13 805) | 10 464 (12 889) | 4 133 (7 136) | 4 134 (7 048) | 210 → 1 426 → 4 134 |

First launch after install (LaunchServices registration, WebKit first run), probe first render: 6.3 s (26), 6.2 s (15),
15.4 s (Intel).

**Windows, same CI class** (`windows-latest`, `scripts/measure-startup.ps1 -ReadyToRun`, "window shown", 10 runs):
median 618 / 508 / 597 ms in three runs, worst (the first, cold) 3.7–5.3 s. That metric stops at the window, before
WebView2 paints; the Mac "window" mark (warm 385–945 ms probe) is the comparable figure. **Windows first render, same rule as the Mac (D-127, test side only — no app change).** `tests/mac/win_firstframe.ps1`
on `windows-latest`, run 42521735970, ReadyToRun publish, 10 back-to-back launches:

| | Window shown | First painted frame of the Ui |
|---|---|---|
| Windows (WPF + WebView2), warm | median **436** ms (worst 491) | median **1 141** ms (worst 1 301) |
| Mac, macos-15 arm64, warm (round 2 / round 1) | 385 / 573 ms | 2 080 / 2 647 ms |
| Mac, macos-26 arm64, warm (round 1 / round 2) | 545 / 944 ms | 2 381 / 3 542 ms |

**Method, so the comparison is fair.**
- **Same clock start.** Both probes start timing at the launch call: `Start-Process` on Windows, `NSWorkspace` on Mac.
- **Same rule.** Both count the first captured frame of the app's own content showing ≥ 40 distinct colours. On Windows
  that is the client area only, below the WPF title bar. The Mac has no native title bar.
- **Same scope.** Both measure Home on an empty state with the light theme.
- **Different capture rate.** Windows captures with `PrintWindow(PW_RENDERFULLCONTENT)`, which takes 150–250 ms per
  frame on the runner, so the Windows figure can be up to about 0.2 s late. The Mac captures every 10–30 ms.
- **Fixes along the way.** An earlier screen-copy version counted a window still covered by the console as painted.
  The version before that counted the WPF title bar's own colours. Both are corrected; those numbers are discarded.
- **Runners differ.** The Windows and Mac runners are different VMs, so treat the ratio, not the absolute numbers, as
  the finding.

**Reading:** Windows paints Home about 0.7 s after its window appears. The Mac takes 1.5–2.6 s from window to first
paint (2–3× Windows) on every Apple Silicon runner and round. That is the Blazor-in-WKWebView start-up gap behind M-06.

**Linux:** Linux Test reports Blazor first render ≈ 1.25 s on its 2-core sandbox (B-12).

**Reading.** Hosted macOS runners are virtual machines without a GPU and vary 2× between runs (same build, round 1 vs
2), so absolute numbers belong to the friend's Mac (🖥). What is stable in every run on every runner: **WebView is ready
at 0.24–1.4 s and Blazor's first render comes 1.7–2.9 s later** — that gap is the startup cost, not the Mac host's own
work (main 64–210 ms warm). It matches the Mac chat's own §26 finding ("~1.5 s between WebView ready and Blazor's first
render"). Options are in M-06.

## Notes kept for the real Mac (added to the list in REAL-MAC-CHECKS terms)
- Retina sharpness, Gatekeeper first-open flow, a real printer, trackpad gestures — unchanged 🖥 items.
- Startup on real hardware: the runners can't give a meaningful absolute number (see above).

## Decided
- **O-3 → A (D-127, 9 Nov):** Windows first render measured on the test side only; results and method above.
