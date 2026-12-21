# Mac Test — bugs

Build under test: `platform/mac` **7a65178**, built from clean by my workflow (run 42487095203, T1 job), installed from
`Chuvadi-mac-universal-unsigned.zip` into `/Applications` on each runner.
Runners: `macos-26` (26.7.2, Apple M1 virtual), `macos-15` (15.7.x, Apple Silicon virtual), `macos-15-intel` (15.7.9,
i7-8700B). All three are virtual machines with no GPU and a 1920×1080 (or 1024×768) non-Retina display.
Severity: **S1** crash / data loss / security · **S2** feature broken · **S3** wrong but usable · **S4** cosmetic.
Owner: **Mac** = Mac chat (host code) · **Shared** = existing Ui/Core/Hosting (Foundation / Reader chat, via Arun) ·
**Library** = Chuvadi library ask. Every bug gets fixed; I re-verify each fix on its commit and mark it here.

| ID | Sev | Owner | Title | Seen on | Status |
|---|---|---|---|---|---|
| M-16 | S1 | Mac | Opening any document through the Open panel adds the tab and the "Pick up where you left off" card, then the Ui dies: Blazor's "An error occurred" bar (hidden behind the status bar — only a red line shows) and the Reader never renders; every later click does nothing until relaunch | 15 (26, 15-intel in run 42517758923) | **verified fixed** — re-verified on c6d7705 (runs 42534074875, 42538220489): Open panel → Reader on all three runners; PDF, docx, xlsx, md, txt, html, Tamil file name; 15 tabs opened and restored |
| M-17 | S1 | Mac? | Submitting a PDF password killed the Ui ("An error occurred", blank page) | 26 on c6d7705 | **verified fixed on 00a5975**, and still fine on **83207af** (run 42673993820, all runners): right password first, wrong → message → right, owner-only. The c6d7705 repro most likely submitted an empty password (value set through Accessibility) |
| M-18 | S2 (accessibility) | Mac + Apple | **Re-scoped 10 Nov:** on macOS 26 an **Accessibility press** (AXPress — what VoiceOver's VO-Space and my harness use) on Settings › Appearance crashes WebKit's web process inside Apple's `AccessibilityPlatformTranslation` (`-[AXPMacPlatformElement _synthesizeMouseClick:]` → Swift array index on an empty array → SIGTRAP). The WebView then reloads the Ui and Blazor dies ("An error occurred"). **A mouse click on the same element works** | 26 only | **recovery verified on b790370** (runs 42697565346, 42699530423; D-154: S2). macOS 26, Accessibility press: the content process ends (WebContent crash report), and the app comes back **on the same Settings › Appearance screen**, the PDF tab still open, no "An error occurred", the message "Part of Chuvadi stopped unexpectedly and was reopened. Your open documents are as you left them.", and a `chuvadi.log` line. Narrower trigger: in both runs the element AXPressed was the **Appearance heading** (static), and earlier the **"Licences" row label** (static text). An Accessibility press on the real Licences **Open button** does not crash (26, 15, Intel). So Apple's layer crashes when a press lands on a non-button element. Kept open only for the Apple Feedback (D-154) and the toast icon question below |
| M-19 | S2 | Mac | The new error log (D-132) stays empty when the Ui fails: no `chuvadi.log` in 47 saved log folders, while M-17/M-18 fired | 26 | **verified for the path I can trigger** (b790370): the content-process end writes `Error ChuvadiReader.Mac.WebContent: WebKit's content process ended; the page was reopened at /settings` — the first error, not the follow-on. I have no way to raise a plain Ui exception from outside on this build, so that path stays covered by the Mac chat's own test |
| M-20 | S3 | Shared/Library? | The 8 MB one-page vector stand-in never draws in 20 s ("page 1" placeholder, RSS 409 MB); under memory pressure it stays on "Opening…" | 26 | open — 83207af: under memory pressure the heavy file now opens (T5.5 passes, RSS 437 MB), but the page still never draws in 20 s (RSS 420 MB). **D-148:** Windows comparison on Arun's list with B-27 (real CAD PDF) |
| M-22 | S2 | Mac | Opening the macOS print panel makes macOS ask "Allow 'Chuvadi' to find devices on local networks?" (generic text — no `NSLocalNetworkUsageDescription`) | 26 | **verified fixed** (83207af; b790370 prints to the test queue on all runners): the alert carries the app's printer-only text. Privacy-notice line not visible from here |
| M-21 | S3 | Mac | Esc doesn't leave Immersive on Mac (⌃⌘F enters; the "exit" button leaves) | 26, 15, 15-intel | **verified fixed on dd67166** (run 42718754219): ⌃⌘F enters Immersive and **Esc leaves** on macOS 26, 15 and 15-Intel |
| M-01 | S2 | Mac | macOS menu bar has no Chuvadi commands: File, Document and Help are empty; View has only ⌘K and the system's Enter Full Screen | 26, 15, 15-intel | **menus fixed** (00a5975, still on 83207af: File 6 · View 33 · Document 11 on all runners). Open for Open… ⌘O (M-15), Settings… ⌘, (M-11, Mac chat still investigating) and the empty Help menu |
| M-02 | S2 | Mac | Files handed over by macOS never open — at launch (Open With / double-click) and while running (`open -a`, Dock); single instance can't work | 26, 15, 15-intel | **verified fixed** — re-verified on c6d7705 (runs 42534074875, 42538220489): launch with a PDF shows page 1 (22/22 per runner); `open -a` two files into the running app → 3 tabs in order, one process, all runners |
| M-03 | S1 | Mac | Crash on quit on macOS 26: `ObjectDisposedException` (IServiceProvider) in MAUI's `PageViewController.TraitCollectionDidChange` while AppKit saves window state → SIGABRT, "quit unexpectedly" | 26 (intermittent: 25/41 quits in round 1, 2/2 in round 3's second session, 0/2 in its first) | **verified fixed** — 83207af, b790370 and again on **dd67166** (run 42718754219): clean quit both ways on all runners; macOS 26: 63 launches, no Chuvadi crash report, no "Terminating app" in any stdout |
| M-04 | S3 | Mac | An empty 28–32 pt band above the top bar: the hidden native title bar still takes its height, so the page loses height D-10 set out to win | 26, 15, 15-intel | **verified fixed** — re-verified on c6d7705 (runs 42534074875, 42538220489): web content at the window's top edge, traffic lights in the Ui bar, no band |
| M-05 | S3 | Mac | No app icon in the bundle (no `Assets.car`, no `.icns`, no `CFBundleIconName`) — Dock and Finder show the generic icon | bundle; Dock on 15 and 26 | **verified fixed** — bundle has `Assets.car`, `appicon.icns`, `CFBundleIconName`; the Dock shows the Chuvadi icon |
| M-06 | S3 (perf) | Mac + Shared | Startup: warm first render 2.2–2.6 s, cold 4.2–4.7 s on Apple Silicon runners (7.7 s Intel); ~2 s of every launch is between WebView ready and Blazor's first render | 26, 15, 15-intel | **waiting on a real Mac** — attributed by the Mac chat (host ~0.8 s, Apple WebKit content-process start ~1.4 s on the VM, Blazor ~0.7 s, library 0). VM numbers in RESULTS; nothing more to learn here |
| M-07 | S4 | Mac | Window opens at 1024×768 at the top-left corner, not 1100×720 as `App.CreateWindow` asks (and as Windows does) | 26, 15 | **verified fixed** — 1100×720 centred (410,91 on 1920×1080) |
| M-24 | S3 | Mac (+ Shared?) | Several files handed over at once don't become tabs in the order given. Four at launch given as five-pages, second, third, sample.docx → shown sample.docx, third, five-pages, second. Six more while running given as many-pages, annotated, sample.xlsx, notes.md, notes.txt, page.html → shown many-pages, sample.xlsx, notes.md, notes.txt, page.html, annotated. Same order on all three runners, so it is deterministic, not a race. All ten do open (one process, no error). REAL-MAC-CHECKS expects "in drag order" | 26, 15, 15-intel | **verified fixed on df535ce and c969613** (runs 43744319751, 43745397401, 43749197719; all three runners): four files at launch → 4 tabs, six more while running → 10 tabs, one process, no crash, T4.14 passes again; each batch in name order (five-pages, sample.docx, second, third · annotated, many-pages, notes.md, notes.txt, page.html, sample.xlsx). One sighting to know about: macOS 15, run 43749197719, the six came out as …notes.md, page.html, notes.txt, sample.xlsx — consistent with macOS handing that batch over in two parts, each sorted on its own. 8 of 9 runner-runs in exact order |
| M-25 | S3 | Mac? | Intermittent, Intel runner only: the first ⌘O of a session, pressed straight after closing ⌘K with Esc, opens no panel. 3 of 6 runs of T4.0 on 15-Intel (a7be951 full, 3bc7f68 full, e2a1cc8 shared 42906361892); never on Apple Silicon. In the same session type, ⌘O from Home, Library, after ⌘K+Esc with and without a pause, and while ⌘K is open all work (T4.0d, every run). The Ui is alive (clock advances). Not known whether a second press works | 15-intel | not seen on **3c5d0012** (shared 46448827468, full 46457565828; T4.0 passed on 15-Intel). — not seen on **0383c44d** (shared 44253384909, full 44253497143). — **seen again on c5b681a5** (shared 44173284605, 15-Intel; first in a shared run; full 44182323548 passed). 6 sightings, all Intel. — not seen on **2ef3ade1** (full 44165632545). — open — seen again in both full runs on the xcode-27 builds (43910573253, 43924148080), 15-Intel only: in T4.0, ⌘O straight after Esc opens no panel. The five-state ⌘O test (T4.0d) still passes on Intel every run. Now 5 sightings, all Intel, all in the full suite; needs a real Intel Mac to say whether it is the VM |
| M-26 | S2 | Shared? (print) | A /Rotate 90 page prints with part cut off. On screen it is right (landscape, marks follow). In the PDF macOS receives, the landscape page is scaled 0.94 (842 → 792, i.e. fitted to the sheet's long side) but placed on an upright Letter sheet, clipped to 576 pt: the right-hand 30 % is lost — the page's own text, the highlight, the note, half the red square. Still vector, 0 images | 26, 15, 15-intel | **verified fixed on 03c05d5 and f53dd82** (runs 43837485467, 43848385969; all three runners). Landscape sheet 792 × 612, page scaled 0.87 to 734 × 519 inside it, nothing cut: page text, highlight, note, all shapes. **Still vector (Arun's rule): 0 images, fonts embedded as subsets (Times-Bold, Helvetica), text selectable ("Annotated page", "…marker-1", the free-text comment), 0 live annotations.** Unrotated printing (T4.7) and the no-print refusal (T4.8) still pass. `screenshots/M-26-03c05d5-rotated-print-whole-macos15.png`, `evidence/M-26-03c05d5-rotated-printed-vector-macos15.pdf` |
| M-27 | S1 | Mac? (WebKit) or Shared | A mark drawn with the mouse does not land under the pointer. Mark › Rectangle, drag in the page: the shape appears, and is saved, somewhere else. Unrotated page at 54 %: drag window (450,200)→(570,300), shape at (380,108)→(466,162). Rotated page at 64 %: drag (480,300)→(600,400), shape at (305,190)→(382,254). In both, shape position ≈ pointer position in the window × the zoom factor (and it is pinned to the page edge when that falls outside). What is saved matches what is shown, so the fault is in turning the pointer position into a page position | 26, 15, 15-intel | **verified fixed on 0e7c70d** (Foundation patch 27; runs 43754035832, 43756197743; all three runners). Drag window (470,260)→(590,360) → shape (470,260)→(589,359) at **54 %, 79 %, 104 % and 154 %** on macOS 26, 15 and 15-Intel; on the /Rotate 90 page drag (480,300)→(600,400) → shape (480,300)→(599,399) on all three. **Before the fix it showed on macOS 15 and 15-Intel on every build tested (3bc7f68, e2a1cc8, cf17eff, df535ce, c969613) and never on macOS 26.** App built with workload set 10.0.401 (see RESULTS) |
| M-28 | S3 | Mac | ⌘F does nothing when a file has just been opened (no click on the page yet): no Find bar appears; the Find button opens it. Seen on an Excel file, all runners. Same family as M-08: a key only the page handles | 26, 15, 15-intel | **verified fixed on 03c05d5 and f53dd82** (all three runners): ⌘F right after opening an Excel file opens the Find bar |
| M-29 | S3 | Foundation + Mac (pointer type) | Excel: dragging a column letter's edge does not resize the column on macOS 15. Drag of 60 px on the edge between A and B: nothing moves and "File's own sizes" never appears; a second try after hovering the edge first does nothing either. macOS 26 moves exactly 60 px every time | 15-intel 3 of 3 runs, 15 1 of 3, 26 0 of 3 | **verified fixed on 3c5d0012 (30 Nov, patch 35 = Reader main 4ffd755, fix 1b569506)** — P29 resizes on macOS 26, 15 and 15-Intel in every run: shared 46448827468, P29-with-log 46448894085, m29 ×3 with log 46457462156 (45 of 45 drags resized, none `moved=false`), full 46457565828. On 15-Intel the P29 drag came wholly on the `touch` pointer and committed (`finish commit=true moved=true`); the exact 18 Nov order (mouse pointerdown, then touch, moves on touch) did not recur in this round, and the fix's code covers it (on a no-touch host the drag adopts the moving pointer; a release on either pointer ends it). Intermittent before, so the real Intel Mac check stays on Arun's list. D-213 Info.plist trial not needed. Logs: `evidence/M-29-p29-log-3c5d0012-*.txt`, `evidence/M-29-m29-3c5d0012.md`. — **24 Nov:** Foundation takes option 1 for patch 35 (PR due 27 Nov): on a no-touch host, once a mouse press starts a drag, gridResize follows moves and the release from whichever pointer they arrive on. Info.plist key trial: **D-213 (Arun): not now — only if patch 35's option 1 fails.** — **Fix 5a500ec2 (patch 34) not enough** — 57400e56: shared 44341351542 and P29-with-log 44341567745 fail on 15-Intel (15 and 26 pass). Log shows one mouse press gives two pointers on Intel: a `mouse` pointerdown (takes the drag) then a `touch` pointerdown at the same spot; all moves come on the touch pointer, which gridResize ignores (pointerId differs) → `finish commit=true moved=false`. Options in `evidence/M-29-pointer-log.md` (addendum). — **Cause found on the runner (18 Nov, run 44274053905, logging patch):** on 15-Intel the mouse drag reaches the page as `pointerType touch` (no mousedown), so since patch 33 the finger rule (rest 350 ms first) applies and the drag never takes the edge; on macOS 15/26 the same drag arrives as `mouse` and resizes. Aim is right (1 px inside the edge). Intermittent: in the m29 suite all 45 drags arrived as mouse. Likely cause: no `UIApplicationSupportsIndirectInputEvents` in the Mac Info.plist. Evidence and options: `evidence/M-29-pointer-log.md`. Also 51c64ffc shared 44273948760: failed on 15-Intel; tally 15-Intel 7 of 8. — **0383c44d** (shared 44253384909): failed on 15-Intel, passed on 15 and 26. Tally on xcode-27 builds: 15-Intel 6 of 7, macOS 15 1 of 7, macOS 26 1 of 7. — **c5b681a5** (patch 33, shared 44173284605): **failed on 15-Intel and on macOS 26** (first time on 26), passed on 15. Patch 33 has no app fix (45ce8c4 changes only Foundation's proof script). Tally on xcode-27 builds: 15-Intel 5 of 6, macOS 15 1 of 6, macOS 26 1 of 6. — **2ef3ade1** (shared 44165468256): **passed on all three runners**, 15-Intel included — one good run, no fix in that build, so still open; tally 15-Intel 4 of 5 fail. Owner Foundation (18 Nov). — open — still on 9631897 (run 43933644211): 15-Intel fails again, both attempts; macOS 15 and 26 pass this run. Tally on the xcode-27 builds: **15-Intel 4 of 4 runs fail, macOS 15 1 of 4, macOS 26 0 of 4.** New 16 Nov (c36919b + trial patch: runs 43899642846, 43911857655; dc92616: 43922954973). On f53dd82 (macOS 26 SDK build, patch 29) it passed on all three runners, one run — so it came with the macOS 27 SDK build or patches 30/31. Synthetic mouse. `screenshots/M-29-dc92616-excel-column-not-resized-macos15.png` |
| M-30 | S2 | Foundation (Ui rail, D-236) | macOS 15 Intel: a mouse click on a View rail item doesn't act. The rail widens only on CSS `:hover` (`.srail:hover`, `.srail-view:hover`, shell.css 308–309). On 15-Intel a mouse move over the rail does not hover it (frame unchanged after the move); the click itself opens the rail (labels slide out, `screenshots/M-30-a8dcea36-rail-first-click-macos15intel.png`) and "Show hidden rows, columns and sheets" is not switched on; a second click on the opened item (its icon, 1325,418) doesn't switch it on either. macOS 26 and 15: the move opens the rail and one click switches it on, the hidden sheet is listed and opens (`screenshots/M-30-a8dcea36-show-hidden-works-macos15.png`). Likely the same root as M-29 (the VM's mouse arrives as a touch-type pointer, and WebKit drops a tap whose :hover changed the layout) | 15-intel 2 of 2 runs (46587670179, 46598339247); 26 and 15 0 of 2 | **D-234 trial (1 Dec, runner-only, nothing adopted; shared 46706210359, m29 46706297311):** with `UIApplicationSupportsIndirectInputEvents` on 15-Intel one click on the eye button acts (hidden sheet listed and opens) although the mouse move still doesn't hover the rail; the column drag still arrives as mouse + touch twin pointers (M-29 symptom unchanged). One Tab-actions menu miss in P29 on 15-Intel with the key, cause unknown. `evidence/M-30-indirect-input-trial.md`. **D-236 (3 Dec, Arun):** no real Intel Mac, so no real-Intel check; option 2 — Foundation makes the View rail open on pointerenter and a click or tap act at once, in the patch after engine step 1; the Info.plist key is not adopted; 2038fcaa stays the reference. Narrowed overnight (runs 46960146394, 46970427604): on a freshly opened sheet every rail item acts on one click on 15-Intel, with four click methods and 200 of 200 acts. Patch 38 run 47003979771: Find on the sheet is **not** the trigger, since every variant acted on one click. P26's full flow misses in 5 of 5 runs. **Trigger (round 2, run 47008403198): a mouse drag in the app's previous launch.** Then the first rail click in the next launch only opens the rail on 15-Intel. A same-launch drag doesn't trigger it, and the effect clears a launch later. Fits M-29's twin pointers. The fix must make the rail act on a click or tap with no hover first, whatever the pointer type. The check is rails pass e (311b2295). Verification: suite `rails` (every enabled rail item in every mode, one real mouse click each, on 26, 15 and 15-Intel) plus P29 Tab actions. — **open — new 1 Dec on a8dcea36** (patch 37; the Ui rail is unchanged since before patch 36, so older builds likely have it too — P26 used AX presses until now). Other rail items not yet tried with a real click. Options and recommendation: RESULTS.md (a8dcea36 section). | **Fix 6741ddb (Foundation, D-236 option 2) verified on a7ce881a, run 47201577364:** rails a–e 250/250 first click, and P26 on 15-Intel acts on the first click on all three runners. The final check on 4a42528a is m30 v7/v9 plus rails. **13 Dec: NOT fixed.** On 4a42528a (shared 47221544781), P26 on 15-Intel failed again with the fix in: the rail was open and the item hovered, but neither click acted. The fix passed P26 on 15-Intel 1 time in 2. M-31 is the same bug on macOS 26. Hypothesis: WebKit's touch content-change rule, with the open-on-pointerover and close-on-pointerout logic (see RESULTS). Event-log run: 49141913411. — **open (reopened)** **D-248 (14 Dec): option (a). Foundation refines the fix once the event log confirms the cause, and Mac Test sends the events.** **13 Dec 21:30, cause confirmed (run 49157078211, rail event log):** on 15-Intel one physical click can deliver **two** `click` events (twin mouse pointer id 1 plus the touch pointer, M-29), so a toggle flips on and back off. The fix's open/close works, and the click does arrive. Fix for Foundation: de-duplicate clicks on the same button within ~400 ms (capture-phase), and close the rail only on a mouse pointerout. See `evidence/M-30-event-log-49157078211.md`. **Seen again on the merged head c622892b (patch 44 + 45, 14 Dec), shared run 49238110754, 15-Intel, P26:** the View rail opens with 'Show hidden rows, columns and sheets' highlighted, but neither the first nor the second real click acts (`screenshots/M-30-c622-15intel-P26-first-click.png`, `…-second-click.png`; 08:42:03 and 08:42:10). P26 on 15-Intel passed in the p45 run, the early-check runs and the all run 49247895352 on the same head, so it is intermittent, about 1 in 5. Possibly the same mechanism as M-34's remaining case (a stand-in mouse pointer keeping pointer capture, so the real clicks are lost). Diagnostic 49253385084: only=m31 with the rail event log on c622892b. **Diagnostic 49253385084 (rail event log, c622892b): no miss** — bisect 12/12 and P26 pass on all three. The working Intel press shows the VM's two pointers again: a mouse pointer id 1 arriving already pressed (`pointerover … bs=1`), a touch pointer that takes pointer capture at x=0, y=0 (`gotpointercapture pt=touch … x=0 y=0`), and one click (`pt=mouse id=<touch id>`) that passes the guard (`screenshots/M-30-c622-eventlog-15intel-eye-works.png`). Tally on 15-Intel today: P26 passed 7 times (49183539292, 49199617054, 49203312676, 49226361196, 49247895352, 49253385084, plus rails 250/250 ×2) and failed once (49238110754). **Suggestion for Foundation:** the miss and M-34's remaining case share a shape: a stand-in pointer at 0,0 takes pointer capture on a rail control, and the next real clicks are lost. Releasing a capture taken at clientX = clientY = 0 (`releasePointerCapture` in a `gotpointercapture` listener inside `watchRails`) is one change that targets both; I can test it as a runner-only trial patch before it is merged. **Patch 47 trial (run 49305706544, 15-Intel): P26 missed again** (both clicks, View rail open with 'Show hidden' highlighted), with patch 47's capture release in place; rails 250/250 in the same run. Intel P26 tally since patch 44: 8 pass, 2 fail. Next: event-log run with trial 47 to see the events of a miss. **Patch 47 trial run 49337234712:** P26 passed on 15-Intel (with the event log). Since patch 44: 9 pass, 2 fail. **Event log with patch 47 (run 49364050922): no miss** (bisect 12/12, P26 pass on 15-Intel). Tally since patch 44: 10 pass, 2 fail. Open item per D-255. **d8447986 (patch 47 merged), p47 run 50798564342: P26 missed again on 15-Intel**; shared 50809244793 passed. Tally since patch 44: 12 pass, 3 fail. Open item per D-255. **d8447986 m30 run 50845186471: bisect v7 (drag in the previous launch) missed the first click on 15-Intel** (acted on the second) — first bisect miss since patch 44. Still an open item per D-255.
| M-31 | S3 (seen once, to confirm) | Foundation (Ui rail) or harness | **macOS 26**, 4a42528a, which has the M-30 fix. Run 47212055410, m30 variant v7: a mouse drag on a PDF page in the previous launch, then formats.xlsx, then P26's click on the eye button. The rail opens, and the eye item shows as hovered, but neither the first nor the second click lists the hidden sheet (`screenshots/M-31-4a42528a-v7-macos26.png`). A native help tag (tooltip) stands exactly at the click point (AXHelpTag @1481,443). Every other variant on 26, and all variants on 15 and 15-Intel, act on the first click. Before the fix (a76ebbcd), v7 acted on 26. rails pass e (the same trigger) acted on all 50 items on 26 on a7ce881a. Being re-checked: m30 ×2 on 4a42528a after the planned runs. — **open, to confirm** | **13 Dec: same bug as M-30** (P26 on 15-Intel shows the identical picture on 4a42528a); tracked under M-30. — merged into M-30
| M-32 | S1 (blocks every build) | Foundation (package pin) + Mac (build) | **Restore fails from 13 Dec: NU1903 as an error.** `Microsoft.Extensions.Validation` 10.0.0 now has a high-severity advisory (GHSA-rqwp-67g9-2w53). ChuvadiReader.Hosting and ChuvadiReader.Mac treat NuGet audit warnings as errors, so `dotnet restore` stops. Seen in the Mac chat's own build 49142085522 (7b08ed84) and in Mac Test 49141913411 (4a42528a, which built green on 3 Dec; the code is the same, the advisory is new). No Mac build, and so no Mac test, can run until it is fixed. Options: (a) move to the patched 10.0.x version of the package, or whichever package brings it in (lean: **a**); (b) suppress this one advisory with NuGetAuditSuppress and a dated note (it hides a real high-severity issue, so not recommended). Mac Test diagnostic runs build with NuGetAudit=false (workflow input `nuget_audit_off`, test-side only); sign-off runs never do. — **open** | **13 Dec 19:13:** the Mac chat has found the cause and proposed a fix for Foundation (75b54623, `docs/mac/foundation/NU1903-components-web-10.0.16.patch`: Components.Web 10.0.16 clears the audit error). It is not applied in src yet. Mac Test re-tests the head that carries it.
| M-33 | S1 (app crash; seen once) | Mac + Apple (to investigate) | **macOS 26: the whole app crashed** (SIGSEGV) inside Apple's text-input code: `objc_msgSend` ← `-[RTITextStyling copyWithZone:]` ← `-[RTIDocumentState copyWithZone:]` ← `-[NSTextInputContext(…RemoteTextInput_UIKitOnMac) inputSessionDidBegin:]` on the main run loop. Run 49183539292 (6a4337fb + trial patch 44), rails pass c on formats.xlsx: Find (its text field takes focus) at 01:24:59, then Escape, then a real click on Copy all, crash at 01:25:22. Crash report `evidence/M-33-RemoteTextInput-crash-macos26-49183539292.ips`; the app's own log (D-132) recorded the native crash. Not seen in any earlier run, including 49180217328 on the same build. The rails case did not notice: it counted the items after the crash as acting, because the accessibility tree changed when the app went away (harness fixed, see Status) | 26 | **open.** Asks for the Mac chat: (1) whether anything in the Excel Find field (or the focus move when Escape closes it) sets text styling or a custom input context that could hand UIKit a freed `RTITextStyling`; (2) whether the Find field should be a plain input without custom autocorrect/IME attributes on Catalyst. I'll re-run rails on macOS 26 to see how often it happens. Harness (14 Dec): the rails case now marks an item `app_ended` if the app's process changed or vanished during the click  — **Mac chat (14 Dec):** (1) No. The host sets no text styling, no input context and no autocorrect/IME attributes anywhere. Every frame of the crashing thread is Apple's (AppKit's UIKit-on-Mac bridge copying the document state as a text-input session begins); our code shows only as `Program.Main`'s run loop. The host touches the keyboard in three places only: the WebView becomes first responder when the window becomes key, after a panel, and at first render; an AppKit key-down monitor takes ⌃Tab/⌃⇧Tab and nothing else; the Esc key command acts only while Immersive is on, so Esc after Find goes to the page untouched. Copy all writes plain text to `UIPasteboard` on the main thread, which is not text input. (2) The Excel Find field is already a plain `<input class="rfind-box">` with no autocorrect, IME or inputmode attributes (shared Ui, Reader.razor 409), so there is nothing to strip. Lean: Apple (RemoteTextInput on 26.7.3, a freed `RTITextStyling`; the report says possible pointer-authentication failure). If your re-runs see it again I file it with Apple (FB-2, `docs/mac/APPLE-FEEDBACK.md`) with your .ips | **D-249 (14 Dec):** sign off with M-33 as a known Apple issue if it does not recur in the re-run and the sign-off runs. Re-run 49203312676 on macOS 26: rails 250/250, no app crash — not recurred.
| M-34 | S2 (accessibility; VoiceOver on macOS 26) | Foundation (Ui rail) + Apple | **macOS 26: an Accessibility press (what VoiceOver's VO-Space does) on a collapsed Tools-rail button misfires.** A collapsed rail button reports the frame of its *expanded* layout (Rectangle: @1401,244 179×38, wider than the 46 pt rail and running past the window). On macOS 26 Apple turns the press into a synthesized mouse click at that frame's centre, which lands on the View rail next to it: the View flyout opens with Zoom out hovered (`screenshots/M-34-macos26-view-rail-open-after-AXPress-Rectangle.png`). WebKit then ignores the next real mouse drag on the page (no rectangle, status `0 shapes`, the flyout stays open), and sometimes the content process ends a second later ("Part of Chuvadi stopped unexpectedly…", the M-18 path). Seen in P26's control step since 3 Dec (47201577364, 49157078211, 49180217328) and in P26 and P29 in 49183539292, where it failed both. macOS 15 maps the press to a click on the button and is fine | 26 | **open.** Lean for Foundation: make a collapsed rail button's box the icon only (clip the label inside the button, or `width` equal to the rail when not `.open`), so its accessibility frame matches what is on screen and any synthesized click lands on it. M-18 itself is Apple's. Harness: the judged steps now use a real click on the icon (`rail_press`), as a mouse user does; P26's control step keeps the Accessibility press as the M-34 probe, with a parked-pointer variant. Possibly also behind M-31 (macOS 26, rail open and hovered, clicks ignored) | **Confirmed 14 Dec (run 49199617054, event log on patch 44):** the Accessibility press on Rectangle reaches the page as a synthesized *touch* (pointer id 1) at x=1081, y=169, over the View rail's Zoom out button, followed by a mouse click with no pointer at x=1014 on Rectangle (`screenshots/M-34-eventlog-macos26-AXPress-Rectangle-synth-touch-on-ViewRail.png`). Rectangle is then shown as selected, but a real drag on the page draws nothing, with the pointer parked first or not (control and parked variant: `0 shapes`). In the same run WebKit's content process crashed inside Apple's `-[AXPMacPlatformElement _synthesizeMouseClick:]` (Swift empty-array assertion, the M-18 signature): `evidence/M-34-WebContent-crash-synthesizeMouseClick-macos26-49199617054.ips`. With a real mouse click on the icon, P26 and P29 pass on macOS 26 (same run). macOS 15 and 15-Intel: the Accessibility press works **D-249 (14 Dec):** Foundation's fix is patch 45's first piece; re-verify when it lands. Seen again in 49203312676 (probe only; `evidence/M-34-WebContent-crash-synthesizeMouseClick-macos26-49203312676.ips`). **Re-test on c622892b (patch 45, 14 Dec, run 49226361196):** fixed for a collapsed rail — the button's frame is its icon (47×38), the press selects Rectangle and the next drag draws, 3 of 3 on macOS 26 and 15-Intel, no crash report. **Still open on macOS 26 when the Tools rail is already open** (pointer resting on it, frame 211×38): after the Accessibility press the next real drag on the page is not received and nothing is drawn (P26 control, both variants); 15-Intel draws. Diagnostic run 49232918547 with the rail event log. **Cause of the remaining case (diagnostic run 49232918547, rail event log on c622892b):** the rail is *not* open beforehand (pointer at 1295,651, off the rail; Rectangle frame 47 wide at the press). The Accessibility press arrives as a touch (id 1) on the icon at x=1015, y=169, plus a stand-in *mouse* pointer (pointerType mouse, id 1) at x=0, y=0: its `pointerover` opens the rail (watchRails only ignores touch hovers) and it takes pointer capture (`gotpointercapture pt=mouse id=1`). Then a pointerless mouse click on Rectangle at x=850 (the expanded rail) selects the tool. **macOS 15** then sends `pointerout pt=mouse id=1` and the rail closes; the next drag draws (`screenshots/M-34-c622-eventlog-macos15-rail-closes.png`). **macOS 26 never sends that pointerout** (nor a mouse pointerup): the rail stays open and the next real mouse drag on the page (the real mouse is also pointer id 1) never reaches the page, no event at all (`screenshots/M-34-c622-eventlog-macos26-rail-stays-open.png`). **Fix suggestion for Foundation:** treat the accessibility press's stand-in mouse pointer like a touch: in `watchRails`, don't open a rail on a `pointerover` at clientX = clientY = 0 with no movement (or within ~300 ms after a touch on the same control), release any pointer capture it takes (`releasePointerCapture` on `gotpointercapture` for that pointer), and close the rail after a pointerless click (pointerId -1, no pointerType) has acted. The lost drag itself looks like WebKit keeping the stand-in pointer 'down' on macOS 26 (Apple, the FB-1 family); releasing the capture is our part of the fix and worth trying first. **Patch 47 trial (run 49337234712, event log): the remaining macOS 26 case is not fixed.** The rail no longer gets `open` from the stand-in pointer (`open=false` throughout), but it is still drawn expanded through CSS hover, and the next real drag is still lost. WebKit keeps the stand-in mouse pointer pressed (`pointerdown … bs=1`, `gotpointercapture pt=mouse id=1`, no mouse `pointerup`), so the page never gets the real mouse's events. Looks like Apple's (the FB-1 family). Ideas: (1) Mac chat: after an Accessibility press, have the host send the WebView a mouse-up (or cancel) for the stand-in pointer; (2) Foundation: don't expand rails on CSS `:hover` alone, only on the `open` class (which would at least stop the visual part). Lean: keep as a known macOS 26 VoiceOver limitation for this release (question 1 to Arun, option (b)), file the WebKit part with Apple. **Mac chat (14 Dec, 23:50) on idea (1): not doable cleanly from the host.** The host never sees an Accessibility press: VoiceOver's press goes to WebKit's own accessibility in the web content process and comes out as the stand-in pointer, with no event the app can catch. Sending the WebView a mouse-up afterwards would need either a private WebKit call or posting a system mouse event (CGEvent), which needs the Accessibility permission for Chuvadi and would also release a real button the user is holding. It would be a workaround for Apple's bug in the app, and the rules keep those out. I agree with the lean: a known macOS 26 VoiceOver limitation for this release (question 1, option (b)), Foundation's (2) for the look, and the WebKit part goes to Apple with FB-1 once the developer account exists.
| M-35 | S1 (blocks every build) — **closed** | Mac (build) | **platform/mac 32b7d099 (D-249 heap cap) does not build: restore stops with MSB4025** "An XML comment cannot contain '--', and '-' cannot be the last character. Line 173, position 13" in `src/ChuvadiReader.Mac/ChuvadiReader.Mac.csproj`. The new comment above the `_BundlerEnvironmentVariables` item mentions the engine switch as `--chvd-engine`; XML forbids `--` inside a comment. Mac build 49212415149 (50 s, failed at Restore; tests and smoke skipped) | all | **open.** Fix: write the switch without the double hyphen in that comment (for example "the chvd-engine switch"), or move the note out of the XML comment. Then a green Mac build on the fixed head, and I re-test it — **Mac chat (14 Dec, 10:16): fixed on 61453331** (the comment now says "its engine switch"; every csproj is now parsed as XML before a push). Mac CI 49214444287 running (with trial patch 44) | **Fix landed 61453331** (the comment no longer has `--`; the csproj parses as XML here). Mac build 49214444287 on 61453331 in progress; I close M-35 when it is green. **Closed 14 Dec:** Mac build 49214444287 on 61453331 built the universal app (restore passes) and its tests and smoke are green on macos-26, macos-15 and xcode-27.
| M-36 | S2 (every time on the Intel VM; letters lost and reordered) | Foundation (Ui, Find field focus) or Mac | **15-Intel, c622892b: the first letters typed straight after ⌘F are lost.** NEW-4 (run 49264851389, p42) opens a PDF, presses ⌘F, waits 1.5 s, then types `page` as four real key presses 80 ms apart. On macOS 15 the Find field holds `page`; on 15-Intel it holds `ge` — both times (before ⌘O and before ⌘P) (`evidence/M-36-15intel-find-field-ge.txt`). The Find bar is already on screen when the typing starts, so the field takes focus later than it shows, or the first keys go to the page (single-key shortcuts) instead. NEW-4 itself passes (it judges ⌘O and ⌘P, not the typing). No Intel baseline: this is the first p42 run on 15-Intel. Close to WT-33 (patch 45 piece 11: keys typed while the command bar opens keep their order), but in the Find field | Intel | **open.** Ask: give the Find field focus when it is shown (not after its first render), or buffer keys typed while it opens, as WT-33 did for the command bar. I'll add a judged check (type right after ⌘F, expect the whole word) and run it on all three to see how often it happens on each — **Mac chat (14 Dec, 16:50): not the host.** ⌘F is not a menu command on the Mac: the host removes Edit › Find (`MacMenuBar.cs`) so ⌘F goes to the page as a plain key press, and the Ui opens the Find bar and focuses its field. The host does not move the keyboard when the bar opens (it only hands the keyboard to the page when the window becomes key or after a panel). So the focus timing is the Ui's: Foundation, as WT-33 did for the command bar | **Judged case on c622892b (run 49270689812): 15-Intel fails 6 of 6** — after 0.3 s: `ge`, `ge`; after 0.8 s: `e`, `ge`; after 1.5 s: `eg`, `ge`. So letters are lost at every wait and once even come in the wrong order (`eg`). macOS 26 and macOS 15: 6 of 6, the whole word every time. Intel VM only so far, every time there. **Patch 47 trial (run 49305706544): fixed on 15-Intel, 6 of 6** (`page` at 0.3, 0.8 and 1.5 s). Closes when patch 47 is merged and the sign-off runs confirm it on all three.
| M-23 | S3 | Mac (+ Shared?) | Go to tab 1–9 (⌘1…⌘9) doesn't switch tabs either: ⌘1 with the second tab active leaves it active (runs 42737825523, all runners). Probably the same cause as M-08 — tab keys handled only in the page don't arrive | 26, 15, 15-intel | **verified fixed again on df535ce and c969613** — with M-08 |
| M-08 | S3 | Shared (kit + reader.js) | Next/previous tab is ⌘Tab on Mac (reader.js `isPrimary` = ⌘ only) — macOS takes ⌘Tab for the app switcher, and ⌃Tab is explicitly rejected; Settings › Shortcuts shows "⌘Tab" | code; runtime in round 2 | **verified fixed again on df535ce and c969613** (runs 43744319751, 43749197719; all three runners): ⌃Tab, ⌃⇧Tab, ⌘1, ⌘2 land on the right tab with no first responder and after a click on the page. The cf17eff regression (keys dead after a click) is gone |
| M-09 | S3 | Shared (Ui) + Mac | Immersive is labelled "F11" in the Ui (View rail, Settings › Shortcuts, ⌘K) — on a Mac F11 is Show Desktop; the Mac binding is ⌃⌘F, but that lives only in the (empty, M-01) menu | code; runtime in round 2 | **verified fixed on 812079f** (runs 42729700046, 42736222709, all runners): the View rail button is `AXButton "Immersive"` (path: WebArea › main › "READ, complementary"); no "F11" anywhere in the Reader, on hover, or in Settings › Shortcuts, which says "Immersive / full screen ⌃⌘F". Its title tooltip is not exposed to Accessibility, so I can't read "(⌃⌘F)" itself |
| M-10 | S4 | Shared (WindowButtons) | Green traffic light is announced "Exit full screen" while the window is merely zoomed (macOS zoom is not full screen) | 26 | **verified fixed on 812079f** (all runners): the green light is "Zoom" before and while zoomed; no "full screen" label |
| M-11 | S4 | Mac | No Settings… ⌘, in the Chuvadi menu (macOS convention; the Ui has Settings) | 26, 15, 15-intel | **verified fixed on b790370** (run 42697607808, all three runners): Chuvadi menu has Settings… ⌘, (8 items) |
| M-12 | S4 | Mac | `DOTNET-*.txt` legal files ship with mode 0744 (executable bit from the NuGet cache) | bundle | **verified fixed** — all five `legal/*.txt` are 0644 |
| M-14 | S3 | Mac | .NET messages are resource keys, not text ("ObjectDisposed_Generic", "ObjectDisposed_ObjectName_Name") — the Release build strips system resource strings, so every `ex.Message` the Ui shows will be a key (same class as Linux Test B-17) | 26 | **verified fixed on 812079f** (all runners): chmod 000 PDF → "Chuvadi couldn't read this file…" → Details → "Access to the path '/private/tmp/fixtures/noaccess.pdf' is denied." — real .NET text, no resource keys |
| M-15 | S3 | Mac | ⌘O does nothing; the left bar's Open button (and the Home drop zone) do open the panel. ⌘K works, so the page gets keys — ⌘O alone is lost | 26, 15, 15-intel | **verified working on 812079f** (all runners, T4.0): ⌘O opens "Open a document". **Correction:** my T4.0 counted only layer-0 windows, and the Open panel is layer 8. The saved window lists show the panel was already opening on 00a5975, 83207af and b790370, so those "⌘O does nothing" results were my test's mistake. Round 1–3 on 7a65178 had empty menus (M-01), so that first report may have been real; I can't prove it either way now |

Known and already tracked (not re-filed): sample Home data on a fresh install — "Pinned aerb_submission.pdf", "IMCHRC /
PET-CT", Recent `patient_chart.pdf` …, "Watched folder ~/Documents/Chuvadi · 8 documents found" with an empty state folder
(D-94 H-12, Foundation combined patch, not in 7a65178).

---

## M-01 — The macOS menu bar has no Chuvadi commands (S2, Mac)
**Steps.** Install, launch, open a PDF (round 2: through ⌘O), wait, read the menu bar through Accessibility (each top menu
opened, so UIKit validates it): `macdrive menudump Chuvadi out.json --live`.
**Expected.** Handout › Platforms and `docs/mac/BUILD-LOG.md` §10/§12: File (Open…, Close, Save, Save as, Print, Show in
Finder, Copy file path, sessions), View (modes, view group, panels, Go to, ⌘K), Document (the Document ▾ items, Mark /
Protect / Arrange / Tools submenus), each with its ⌘ shortcut; no system Enter Full Screen (Immersive ⌃⌘F replaces it).
**Actual.** On all three runners, with a document open:
- **File: no items.** **Document: no items.** **Help: one separator.**
- **View:** "Find or do anything… ⌘K" and the system's **"Enter Full Screen"** — nothing else.
- Chuvadi / Edit / Window: the system items only.
So no command has a menu item or a menu shortcut (⌘O, ⌘P, ⌘S, ⇧⌘S, ⌘W, ⌘B, ⌘[ ⌘] …), the Document menu promised in the
handout is missing, and REAL-MAC-CHECKS §4 cannot pass.
Evidence: `evidence/M-01-menus-with-pdf-open-macos26.json`, `…-macos15.json` (the whole menu tree with titles,
shortcuts and enabled state).
**Notes for the fix.** Edit › Find and Format are gone, so `MacMenuBar.Build` did run — once, at launch, when
`IAppCommands` was still empty — and the rebuild never repopulated it (`Watch` → `SetNeedsRebuild`). The system re-adds
"Enter Full Screen" to a menu named View on its own (AppKit), so removing `UIMenuIdentifier.Fullscreen` is not enough.

## M-02 — Files handed over by macOS never open (S2, Mac)
**Steps.** (a) App not running: `open -a /Applications/Chuvadi.app five-pages.pdf` (= Finder Open With / double-click),
also through `NSWorkspace.open(_:withApplicationAt:)` in my probe. (b) App running: `open -a … second.pdf third.pdf`.
**Expected.** (a) The app starts and shows the PDF. (b) Both open as tabs in the running window (D-83, HANDOFF).
**Actual.** (a) The app starts on Home with no tab, every time (20 launches with a PDF on each runner; the page never appears in
40 s). (b) Still one process (good) but no new tab, no message. Same for `.docx`, `.xlsx`, `.md`, `.txt`, `.html`,
damaged and encrypted files (round 1 robustness set — those cases are re-run through the Open panel in round 2).
Screenshots: `screenshots/M-02-launched-with-pdf-shows-home-macos15.png`,
`screenshots/M-02-open-with-two-files-no-tabs-macos15.png`.
**Impact.** Open With, double-click on a file, drop on the Dock icon and the approved single-instance behaviour all
depend on this path. The Mac smoke run never opens a file, so CI could not see it.

## M-03 — Crash on quit on macOS 26 (S1, Mac)
**Steps.** macOS 26.7.2 runner: launch, wait for Home, quit (my harness uses `NSRunningApplication.terminate()`, the
same Apple Event as ⌘Q / Quit in the Dock).
**Expected.** Clean exit.
**Actual.** 25 crash reports `ChuvadiReader.Mac-2026-11-08-*.ips` in one run — one per quit. `EXC_CRASH (SIGABRT)`,
"abort() called"; the last-exception backtrace is a managed exception thrown (via `xamarin_process_managed_exception`)
inside **`-[Microsoft_Maui_Platform_PageViewController traitCollectionDidChange:]`**, reached from a CoreAnimation
commit run by **`-[NSPersistentUIManager _waitForPendingChangesToFinish]`** — i.e. while AppKit saves window state
during termination. A `UserNotificationCenter` window (the "quit unexpectedly" alert) was on screen afterwards.
Not seen on macOS 15 (arm64 or Intel): no crash reports there.
Round 3 confirmed it with **⌘Q** itself and captured the app's stderr: *Terminating app due to uncaught exception
'System.ObjectDisposedException' … IServiceProvider … at Microsoft.Maui.Platform.PageViewController.TraitCollectionDidChange*
— the MAUI service provider is already disposed when AppKit's state save triggers a trait-collection change. It is
intermittent (timing of the state save): 25 of 41 quits in round 1, 2 of 2 in one round-3 session, 0 of 2 in another.
Evidence: `evidence/M-03-crash-on-quit-macos26.txt` (crash-report backtrace), `evidence/M-03-quit-stdout-macos26.txt`
(the exception text). Suggested direction: stop the trait-change path touching services after termination starts (e.g.
handle `UIApplication.WillTerminate`/scene disconnect before MAUI disposes its provider) — the Mac chat to choose.
**Impact.** Every person on macOS 26 sees "Chuvadi quit unexpectedly" on every quit; anything saved on quit (tabs,
settings) is at risk.

## M-04 — Empty band above the top bar (S3, Mac)
**Steps.** Launch; capture the window; read the AX frames.
**Expected.** Handout / Mac decision: no native title bar, the Ui's 40 px top bar (traffic lights on the left) at the
window's top edge.
**Actual.** AX: window at y=31, web content starts at y=59 (macOS 26) / window y=25, content y=53 (macOS 15) — a
**28–32 pt strip** of plain background above the Ui top bar on every screen and theme. The title text and buttons are
hidden, but the title-bar area still reserves its height (content is laid out below it, not under it).
Screenshot: `screenshots/M-04-titlebar-band-dark-macos26.png` (dark theme makes the band obvious).
**Impact.** D-10's whole point is page height; this gives ~30 pt back to chrome, and the window looks unlike the handout's
Mac frame.

## M-05 — No app icon (S3, Mac)
**Steps.** Unzip the package; list `Contents/Resources`; read `Info.plist`.
**Expected.** The Chuvadi icon (Brand Assets) in the Dock, Finder, Launchpad, About and the "quit unexpectedly" alert.
**Seen:** the Dock shows a blank generic tile for Chuvadi (round 2/3 screen captures on macOS 15 and 26).
**Actual.** No `Assets.car`, no `.icns`, no `CFBundleIconName` / `CFBundleIconFile` in `Info.plist`. The csproj has
`<MauiIcon Include="Resources\AppIcon\appicon.png" />`, but for Mac Catalyst the icon is only compiled into the asset
catalogue when `Info.plist` names it (`XSAppIconAssets` = `Assets.xcassets/appicon.appiconset`), which this
`Info.plist` doesn't. Round 2 adds a Dock screenshot.

## M-06 — Startup (S3 perf, Mac + Shared)
Numbers and options in `RESULTS.md` › T2. In short: on Apple Silicon runners a warm launch reaches Blazor's first render
at **2.2–2.4 s** (app clock) / **2.4–2.6 s** (my external probe); WebView is ready at ~0.4 s, so **~1.9 s is Blazor
starting inside WKWebView**. Cold (`purge` before each launch): 4.2–4.7 s. Intel: 7.7 s cold, 2.4 s warm. For comparison
the same runner class shows the Windows app's window at 0.6 s (different metric — see RESULTS).

## M-07 — Opening window size and place (S4, Mac)
AX on every runner: `AXWindow @0,25 1024x768` (macOS 15) / `@0,31 1024x768` (26) on a 1920×1080 display.
`App.CreateWindow` sets Width 1100, Height 720 ("same opening size as the Windows host"). Catalyst ignores MAUI's
`Window.Width/Height`; the scene's size restrictions / the NSWindow frame need setting from the host.

## M-08 — Next/previous tab is ⌘Tab on a Mac (S3, Shared)
`src/ChuvadiReader.Ui/wwwroot/js/reader.js:9-12` `isPrimary()` on macOS = `metaKey && !ctrlKey`; line 117 cycles tabs on
primary + Tab. macOS consumes ⌘Tab (app switcher) before any app sees it, and ⌃Tab (the Mac convention — Safari, Finder,
Xcode) fails `isPrimary`. Settings › Shortcuts formats "Ctrl Tab" with `MacKeyLabels` → "⌘Tab". Result: no keyboard way
to switch tabs on a Mac. Suggested fix (Shared): on macOS accept ⌃Tab / ⌃⇧Tab for tab cycling and label it "⌃Tab".
Round 2 presses ⌃Tab with two tabs open to confirm on screen.

## M-09 — Immersive labelled F11 on a Mac (S3, Shared + Mac)
`Reader.razor:1149` `RailButton … Keys="F11"`, `ShortcutsSection.razor:77`, `Reader.Shell.cs:464` keys "F11" — shown
as-is on Mac. F11 on a Mac keyboard is Show Desktop (or a media key). The Mac menu was to give Immersive ⌃⌘F, but M-01
leaves no menu item. Suggested fix: `MacKeyLabels.Format("F11")` → "⌃⌘F" (kit) plus a working ⌃⌘F binding (M-01).
Round 2 presses ⌃⌘F and F11 with a document open.

## M-10 — "Exit full screen" on a zoomed window (S4, Shared)
`Components/Platform/WindowButtons.razor`: the green button's `aria-label` becomes "Exit full screen" (and its icon
"restore") when `IsMaximized` — on a Mac that is Zoom, not full screen. Seen in AX after pressing Zoom on macOS 26.
Suggested: "Zoom" in both states on macOS (the native green button's hover glyphs, not a restore icon).

## M-11 — No Settings… ⌘, (S4, Mac)
The Chuvadi menu has About, Services, Hide, Quit only. Every Mac app has Settings… ⌘, there; Chuvadi has a Settings
page. Natural to add with M-01.

## M-12 — Executable bit on two legal files (S4, Mac)
`Contents/Resources/legal/DOTNET-MACCATALYST-LICENSE.txt` and `DOTNET-RUNTIME-THIRD-PARTY-NOTICES.txt` are `-rwxr--r--`
(copied with the NuGet cache's mode); the other three are `-rw-r--r--`. Harmless, but untidy in a notarised bundle.

## M-14 — .NET messages are resource keys (S3, Mac)
Round 3 stderr at quit: *'System.ObjectDisposedException', reason: 'ObjectDisposed_Generic ObjectDisposed_ObjectName_Name,
IServiceProvider'* — resource keys instead of "Cannot access a disposed object…". The Release Mac Catalyst build strips
`System.Private.CoreLib` resource strings (`UseSystemResourceKeys`, on by default for trimmed Apple builds). The Ui
shows `ex.Message` in error banners and toasts, so on Mac a person sees keys like `IO_FileNotFound_FileName` instead of a
sentence. Linux Test filed the same class as B-17. Fix: `<UseSystemResourceKeys>false</UseSystemResourceKeys>` in the
Mac csproj (costs some bundle size) — or map known exceptions to Ui text (Shared). Re-verify once a document error can be
triggered (needs M-02/M-15 path working).

## M-15 — ⌘O does nothing (S3, Mac)
Launch, wait for Home, ⌘O: no panel in 10 tries on every runner (round 3 T4.0; window list shows no second window).
Pressing the left bar's "Open ⌘O" button opens "Open a document" at once (`screenshots/M-15-open-button-panel-macos26.png`).
⌘K at the same moment opens the command bar, so the page receives ⌘ keys — ⌘O specifically is swallowed, most likely by
the system's File › Open key equivalent that M-01's empty File menu leaves without an action. Likely fixed with M-01; to
be re-verified separately.

## M-16 — Opening a document kills the Ui (S1, Mac)
**Steps.** Launch (fresh state). Press the left bar's **Open ⌘O** → the "Open a document" panel → ⇧⌘G → `/tmp/fixtures/five-pages.pdf` → Open.
(Same with `annotated.pdf`, `noprint.pdf`, and in round 3 with docx/xlsx/md/txt/html.)
**Expected.** The Reader shows page 1 (Windows does).
**Actual.** The tab "five-pages…" appears in the top bar and Home gains "Pick up where you left off · five-p… Page 1 of 5 ·
Reading 1m" — so the document was opened and recorded — but the view stays on Home and a **red strip** appears at the
bottom edge: Blazor's `#blazor-error-ui` ("An error occurred. Reload"), mostly **covered by the status bar** (round 2
showed the full bar on a screen where the status bar was gone). From then on nothing responds (Settings, modes, ⌘K
commands do nothing) until the app is relaunched.
Screenshot: `screenshots/M-16-doc-opens-as-tab-reader-never-shows-macos15.png` (four separate opens).
**Not available from outside:** the exception text — the Release app has no logging provider and Blazor swallows the
detail; my diagnostic build (a module initializer printing first-chance exceptions) produced no output under Mono AOT.
The Mac chat can reproduce in two clicks on any Mac runner; a `ILoggerProvider` writing to `~/Library/Logs/Chuvadi`
would make the next such error visible (suggest keeping one in the product, for Arun's and the friend's Mac too).
**Impact.** Viewing — the core of the app — does not work on Mac. Every T4 function case waits on this.

Secondary, Shared: `#blazor-error-ui` sits under the status bar, so a fatal Ui error shows as a 3-px red line with no
text. Filed here as part of M-16 for the Foundation; not yet checked whether Windows stacks it the same way.

---

## Re-verification on c6d7705 (9 Nov) — what changed
Runs 42534074875 (full, with 10-run timing sets) and 42538220489 (function cases), both on all three runners.

### M-03 — quit crash, second form (S1, Mac)
The managed `ObjectDisposedException` is gone. What is left on macOS 26 is an Objective-C exception at quit:
`-[UIKeyboardSceneDelegate inputViews]` → `doesNotRecognizeSelector:`, thrown while a `UIInputWindowController`
deallocates in a CoreAnimation after-commit block, driven by `NSApplication terminate:` (NSPersistentUIManager
`discardAllPersistentStateAndClose`) or the quit Apple Event's `_shouldTerminate` loop. 17 reports over two runs, every
one at quit; none on macOS 15. Backtrace: `evidence/M-03-c6d7705-quit-crash-macos26.txt`. The keyboard scene delegate
UIKit expects is presumably the `SceneDelegate` added for M-02 (it doesn't answer `inputViews`) — the Mac chat to judge.

### M-17 — PDF password submit kills the Ui (S1)
Open `aes256.pdf` (user password `user1`) through the Open panel → the prompt "This PDF is password-protected" appears
(✅). Focus the Password field, enter `wrong` and Return → blank page + "An error occurred". Relaunch, reopen, enter
`user1` and Return → the same. Same for AES-128 and RC4. Screenshots: `screenshots/M-17-password-submit-ui-error-macos26.png`
(wrong left, right right). The value is set through Accessibility, then Return — the same events a person's typing ends
with. Not yet run on 15 (password cases are in the full suite only).

**Re-test on 00a5975 — verified fixed.** The harness now presses "show", types with real key codes and reads the value
back from the Accessibility tree before pressing Return (`value="user1"` confirmed on every runner). Run 42661249171:

| File | macOS 26 | 15 | 15-Intel |
|---|---|---|---|
| AES-256 / AES-128 / RC4, right password first | page 1 ✅ | page 1 ✅ | page 1 ✅ |
| AES-256, `wrong` then `user1` | message, then page 1 ✅ | ✅ | ✅ |
| Empty submit (run 42656778614) | "That password doesn't open this file." ✅ | ✅ | ✅ |
| Owner-password only | opens, no prompt ✅ | ✅ | ✅ |

No "An error occurred" anywhere. Honest correction: on c6d7705 I set the field through Accessibility, which WebKit does
not pass to Blazor as input, so what I submitted was most likely an empty password — the crash was real, but on the
empty-submit path rather than for every password. Screenshots: `screenshots/M-17-00a5975-wrong-password-macos26.png`,
`screenshots/M-17-00a5975-right-password-page-macos26.png`.

### M-18 — Settings › Appearance on macOS 26 (S1)
First seen on c6d7705 as "Settings after the Reader". **Narrowed on 00a5975** (run 42658809276, M-18 case: six paths,
each from a fresh launch, `ui_error()` after every step):

| Path | macOS 26 | 15 | 15-Intel |
|---|---|---|---|
| PDF → Mark → Read → Library → Settings | ok | ok | ok |
| PDF → Settings | ok | ok | ok |
| PDF → Settings → **Appearance** | **"An error occurred"** | ok | ok |
| PDF → Document ▾ → Settings | ok | ok | ok |
| PDF → ⌘K → Settings | ok | ok | ok |
| Home (no document) → Settings → **Appearance** | **"An error occurred"** | ok | ok |

So the trigger is the Appearance section on macOS 26, not the Reader. In the full run (42646315081) every theme's
Settings › Appearance shot is the blank page with the red bar, and so are all later sections (About, Licences,
Shortcuts …) because the Ui is already dead. Screenshots: `screenshots/M-18-00a5975-home-settings-appearance-macos26.png`,
`screenshots/M-18-00a5975-reader-settings-appearance-dark-macos26.png`. Guess for the Mac chat: something Appearance
reads that only macOS 26 answers differently (system appearance / accent colour / font list). No log line (M-19).
Consequence: T1.10 (Licences screen) and T3.2's Settings shots are unverified on macOS 26 until this is fixed.

**Re-scoped on 83207af (10 Nov).** Run 42676250705 kept the WebKit log and found two WebContent crash reports from the
moment Appearance was pressed (`evidence/M-18-83207af-WebContent-crash-AXPress-macos26.ips`): `EXC_BREAKPOINT` in
`libswiftCore` `_assertionFailure`. The array read is in `__SwiftNativeNSArrayWithContiguousStorage.objectAtSubscript`,
called by `-[AXPMacPlatformElement _synthesizeMouseClick:]` ← `accessibilityPerformPress` ← `NSAccessibilityPerformEntryPointBOOL`.
In other words, Apple's macOS 26 accessibility layer turns my AXPress into a synthetic click and indexes an empty
array. Run 42686357055 then added paths that press the same element with a **real mouse click**. Those paths are fine on
macOS 26, from Home and from the Reader (`screenshots/M-18-83207af-appearance-mouse-click-ok-macos26.png`), while the
AXPress paths crash again. macOS 15 / 15-Intel: no crash either way.

So this is not "Settings is broken for everyone" (my earlier S1). It is: on macOS 26, a VoiceOver or other
Accessibility press on that control kills the web process, and the app is left dead instead of recovering. I've
changed the harness to click Settings sections with the mouse, so the Settings, About and Licences screens can be
checked on macOS 26 again.

### M-19 — error log empty when it matters (S2)
My harness now keeps `~/Library/Logs/Chuvadi` before each case. Across 47 cases (M-17 and M-18 included) the folder
only ever held `startup.log` — never `chuvadi.log`. So the Blazor renderer's unhandled exceptions (what "An error
occurred" reports) don't reach the D-132 logger; those are exactly the errors Arun and the friend would need to send.

### M-20 — heavy vector page (S3)
`heavy-vector.pdf` (A1, ~8 MB uncompressed content stream of 200 k line segments — my stand-in for the 7.9 MB CAD PDF):
after 20 s the page is still the white "page 1" placeholder; RSS 409 MB. Under `memory_pressure -l critical` the tab
stays on "Opening heavy-vector.pdf…". Likely the shared renderer, not the Mac host — needs the same file on Windows.

### M-21 — Esc and Immersive (S3)
⌃⌘F enters Immersive on every runner (✅, chrome hidden, "exit" button). Esc does not leave it; the "exit" button does.
The plan expected Esc to leave (as F11 mode does on Windows?) — please confirm the Windows behaviour; if Windows leaves
on Esc this is a Mac/Shared bug, otherwise close it.

### Not bugs (recorded)
- Immersive is an in-app mode everywhere (no window full screen); the macOS green button zooms. Consistent with the
  6 Nov decision.
- Excel cells show raw values (`1234.5` for ₹1,234.50, `46334` for the date) — the shared Sheets display-text work
  (SHEETS-FMT) isn't released; same in every locale.

### M-22 — local-network permission prompt from the print panel (S2, Mac)
**Steps.** macOS 26 runner, fresh install. Open `annotated.pdf`, Print (rail or ⌘P) → "Print 2 pages" → the macOS print
panel opens (✅, with preview).
**Actual.** A system alert appears over the panel at once: **"Allow 'Chuvadi' to find devices on local networks? This
will allow the app to discover, connect to, and collect data from devices on your networks."** The text is macOS's
generic one because `Info.plist` has no `NSLocalNetworkUsageDescription`. It comes from the print panel browsing for
printers (Bonjour) inside the app's process. Screenshot: `screenshots/M-22-print-local-network-prompt-macos26.png`
(top: the alert over the Save-as-PDF sheet; bottom: still there a step later).
**Why it matters.** The status bar says "offline · on this device" and the promise is "nothing leaves this device"; a
person asked to let Chuvadi "collect data from devices on your networks" will reasonably refuse or distrust it — and if
they refuse, network printers may not appear in the panel.
**Options for the Mac chat / coordinator (my view, not a decision):**
| Option | Pros | Cons |
|---|---|---|
| A. Add `NSLocalNetworkUsageDescription` ("Chuvadi looks for printers on your network only when you print. Nothing is sent anywhere.") | Honest prompt, printers keep working, tiny change | The prompt still appears once |
| B. Same as A, plus a line in the privacy notice about printer discovery | Legal texts match what the person sees | Lawyer's text to update (DRAFT anyway) |
| C. Try to keep printing out of process so the app itself never browses | No prompt at all | Not under the app's control with UIKit printing; research needed |
**Recommendation: B** (A + the privacy-notice line), and add it to REAL-MAC-CHECKS: refuse the prompt on a real Mac and
confirm a USB / saved printer still prints.
