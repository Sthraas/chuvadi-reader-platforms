# Patch 48: for Arun to open (complete on the leans; see "Calls taken on leans")

Complete and proved. Based on Reader main 263d085 (patch 47 merged, PR #41, D-255), so it opens against main as it is. Four pieces (piece 4 in two steps); build log sections 150 to 155.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-48

**Title:**

    Patch 48: deep work's thread race, tests steady on busy runners, Find again highlights the last search (WT-40), memory relief after a heavy engine document (Linux finding 8)

**Description:**

    The coordinator's list of 15 Dec 00:14 (piece 13 held from 47, M-34's macOS 26 remainder, M-30 when Mac Test's log says more), with what came up since. Build log sections 150 to 155.

    - Deep work looks again once a thread has counted itself busy: work that arrived while a thread had taken its own but still counted free waited for the first piece instead of getting a thread (two documents drew one after the other). Found from Mobile UI's 2-core flake. DeepWorkTests holds a thread in that gap: fails without the fix, passes with it.
    - Two tests judge against what they measure under the same load: the sheet-stop test (Mac's Intel VM) compares sheet 2's wait to start with its own drawing time, and still fails when the sheet isn't stopped (proved by disabling the cancel); the engine time-limit test (a Windows runner) allows 15 s against its 60 s spin.
    - WT-40 (Web Test's lean (a)): Find opened again comes with the last search's words highlighted, so typing replaces them and Enter searches again, in the PDF's Find and the viewers'. FindAgainHighlightsTests.
    - Linux finding 8: an engine document's close asks for the memory relief when its pages counted 16 MB or more (option B2; 36c's drawing counts 30 MB every run, a light file 0) or the heap grew 64 MB while it was open (A2). 36c's drawing used to leave 80 MB behind; Linux's dry run of this patch: the relief runs and nothing is kept. EngineMemoryTests (the 16 MB rule fails with the old one; a light file asks for nothing).

    Proof (Linux bench, on platform-foundation-48 c12b865b): both solutions 0 warnings; Core 547 (10 skipped), Hosting 224, WebUi 61, Mobile 16; full runs clean twice. CI on the work branch green on every leg (571395d0). Linux's dry run of the pieces: build clean, its 119 tests and UI steps 32, 36b, 36c pass, 36c's relief runs.

**Calls taken on leans (for the coordinator and Arun to confirm):**
- WT-40 (a), piece 3: keep (Web Test's lean too). To undo: revert piece 3's two Ui lines.
- M-34's macOS 26 remainder: a known VoiceOver limitation for this release, the WebKit part for Apple. No code (the Mac host can't send the pointer-up cleanly; rails expanding only on `open` would hide the look but not the lost drag).
- M-30: not in this patch. Intel P26 since patch 44 is 11 pass, 3 fail; no miss has been caught with the rail event log on patch 47 yet.
- Not in this patch, waiting for readings: AT-54 (Android, the first letter doubled in a just-opened Find box; Mobile UI's lean is the box's `oninput` write-back while Android's input method composes). Android Test's round 31c is recording the input events.

**For the other chats:**
- Linux: 36c's relief count with this patch.
- Mac Test: P26 on Intel with the rail event log, to catch an M-30 miss.
- Web Test and Web UI: Find opened again (WT-40).
- Android Test: AT-54's input-event readings.
