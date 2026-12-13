# Patch 44: for Arun to open (complete)

Complete and proved. Based on Reader main 38c40fe (patch 43 merged, PR #37), so it opens against main as it is.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-44

**Title:**

    Patch 44: Windows CI and the NU1903 restore fix, D-247 (B-44, B-45, B-46, W-13, W-10), D-248 (M-30), Linux 34f and E-1, Web UI N-1

**Description:**

    The Windows CI fixes, a security bump every restore needs, D-247 and the other chats' shared-code items (13–14 Dec). Build log sections 106 to 119.

    - Windows CI (first): NewFileLock.Merge keys a job's "made here" entries by full path, as MadeHere looks them up (EngineJobTests failed on Windows only). The crash test checks the engine's "Stack overflow" line only where the runtime writes it; on the Windows runner it never reaches the error stream, and the notice ("stopped") and the reopen are checked everywhere.
    - Restore: Microsoft.AspNetCore.Components.Web 10.0.0 → 10.0.16. A new high-severity advisory on Microsoft.Extensions.Validation (GHSA-rqwp-67g9-2w53) failed every fresh restore (NU1903).
    - B-44 (D-247 A): a Word, Excel, text, Markdown or web-page tab whose file stopped the reader gets Try again and Close the file, as a PDF does. It says "This file stopped Chuvadi's reader." without the PDF's line about marks and changes.
    - B-45 (D-247 B): the app reads a Word, Excel or text file's bytes itself, with the tab's cancel and a 30 s limit, and the engine only parses them. A stuck drive or share holds only its own tab: other files open at once, and closing the stuck tab frees it at once. Size limits before anything is read whole: text 20 MB, Word the library's package limit, Excel what a workbook may unpack to.
    - B-46 (D-247 A): an exchange that failed (the engine died while a request was still being written: "Broken pipe") is an engine stop, with the usual message and back-off, never the raw error.
    - W-13 (D-247 a): each host registers its engine's limits and start time (EngineProfile, on IParseEngineHost, the desktop's by default). EngineProfile.Portal: 768 MB heap under a 1 GB cap, started with the first document.
    - W-10 (D-247 b): IAppearanceStorage, a host seam. The portal can keep appearance settings (theme, interface size, motion, reading and Arrange layout, the Tamil greeting) only in the person's browser; everything else stays where it was. Web UI's Settings footer: "Saved in this browser" on the portal.
    - M-30 and M-31 (D-248 a): on the macOS 15 Intel VM one physical click arrived as a touch pointer plus a twin mouse pointer and could deliver two clicks, so a toggle (Show hidden rows, columns and sheets) went on and straight back off (Mac Test's event log, run 49157078211). A second click on the same control within 400 ms from a different pointer is now dropped; a real double-click (one pointer) and keyboard clicks are untouched. A touch hover no longer opens or closes the rail; it closes when a mouse leaves it or on a press outside.
    - CI: two tests that judged the runner rather than the code are fixed (the 36b test now measures the next file against the sheet's own draw time; the portal-profile test looks for its own engine on Linux only).
    - Linux 34f (WT-10): a Word or Excel file read in the engine keeps the system's own text under Details (Linux's diff).
    - Linux E-1 (D-240 1): on Linux the engine caps itself at D-219's 1.5 GB (RLIMIT_DATA), native memory included, as Windows' job object does (Linux's diff; measured peak 823 MB on the heaviest UI steps).
    - Web UI N-1: on the phone, Excel's Grid / As printed switch (nothing to switch yet) is hidden, so the footer fits beside a held-feature note (Web UI's diff).

    Proof (Linux bench, on this branch): both solutions 0 warnings; 815 tests pass, 10 skipped, full runs clean twice. New: tools/PixelProof/m30-rail-twin-click.mjs replays Mac Test's three event logs against the real shell.js (the 15-Intel miss toggled twice before, once after; 9 of 9 checks, 3 fail without the change); EngineFaultedExchangeTests, EngineProfileTests 4, AppearanceStorageTests 4, ViewerTryAgainTests 7, EngineStuckReadTests 5, the E-1 and 34f tests; the B-46 and E-1 tests fail without their fixes. Trimmed probe 62 of 62, the same 17 trim notes.

**For the other chats:**
- Web: register `new ProcessParseEngineHost { Profile = EngineProfile.Portal }` and an `IAppearanceStorage` (a small browser-storage bridge, `KeepsAppearance => true`, null before the page's scripts are reachable).
- Linux Test: B-44 and B-45 are ready for `t_patch38.py vkill`, `vstall` and the stuck-read probe; B-46 for `job` ×7.
- Windows: the next CI run is the real check of the two Windows test fixes.
- Mac Test: M-30 and M-31 are ready for P26 and the m30 variants on 15-Intel and 26.
- Android Test: a finger on the tablet's rail no longer opens it; the tablet already kept its look under a finger, so nothing should look different.
