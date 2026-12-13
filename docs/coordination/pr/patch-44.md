# Patch 44: for Arun to open (in progress: M-30 to come)

Based on Reader main 38c40fe (patch 43 merged, PR #37). Pieces 1–12 are complete and proved. M-30 (D-248) will be added once Mac Test's event log arrives; this file will be marked complete then.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-44

**Title:**

    Patch 44: Windows CI and the NU1903 restore fix, D-247 (B-44, B-45, B-46, W-13, W-10), Linux 34f and E-1, Web UI N-1

**Description:**

    The Windows CI fixes, a security bump every restore needs, D-247 and the other chats' shared-code items (13–14 Dec). Build log sections 106 to 117.

    - Windows CI (first): NewFileLock.Merge keys a job's "made here" entries by full path, as MadeHere looks them up (EngineJobTests failed on Windows only). The crash test checks the engine's "Stack overflow" line only where the runtime writes it; on the Windows runner it never reaches the error stream, and the notice ("stopped") and the reopen are checked everywhere.
    - Restore: Microsoft.AspNetCore.Components.Web 10.0.0 → 10.0.16. A new high-severity advisory on Microsoft.Extensions.Validation (GHSA-rqwp-67g9-2w53) failed every fresh restore (NU1903).
    - B-44 (D-247 A): a Word, Excel, text, Markdown or web-page tab whose file stopped the reader gets Try again and Close the file, as a PDF does. It says "This file stopped Chuvadi's reader." without the PDF's line about marks and changes.
    - B-45 (D-247 B): the app reads a Word, Excel or text file's bytes itself, with the tab's cancel and a 30 s limit, and the engine only parses them. A stuck drive or share holds only its own tab: other files open at once, and closing the stuck tab frees it at once. Size limits before anything is read whole: text 20 MB, Word the library's package limit, Excel what a workbook may unpack to.
    - B-46 (D-247 A): an exchange that failed (the engine died while a request was still being written: "Broken pipe") is an engine stop, with the usual message and back-off, never the raw error.
    - W-13 (D-247 a): each host registers its engine's limits and start time (EngineProfile, on IParseEngineHost, the desktop's by default). EngineProfile.Portal: 768 MB heap under a 1 GB cap, started with the first document.
    - W-10 (D-247 b): IAppearanceStorage, a host seam. The portal can keep appearance settings (theme, interface size, motion, reading and Arrange layout, the Tamil greeting) only in the person's browser; everything else stays where it was. Web UI's Settings footer: "Saved in this browser" on the portal.
    - Linux 34f (WT-10): a Word or Excel file read in the engine keeps the system's own text under Details (Linux's diff).
    - Linux E-1 (D-240 1): on Linux the engine caps itself at D-219's 1.5 GB (RLIMIT_DATA), native memory included, as Windows' job object does (Linux's diff; measured peak 823 MB on the heaviest UI steps).
    - Web UI N-1: on the phone, Excel's Grid / As printed switch (nothing to switch yet) is hidden, so the footer fits beside a held-feature note (Web UI's diff).

    Proof (Linux bench, on this branch): both solutions 0 warnings; 815 tests pass, 10 skipped, full runs clean twice. New: EngineFaultedExchangeTests, EngineProfileTests 4, AppearanceStorageTests 4, ViewerTryAgainTests 7, EngineStuckReadTests 5, the E-1 and 34f tests; the B-46 and E-1 tests fail without their fixes. Trimmed probe 62 of 62, the same 17 trim notes.

**For the other chats:**
- Web: register `new ProcessParseEngineHost { Profile = EngineProfile.Portal }` and an `IAppearanceStorage` (a small browser-storage bridge, `KeepsAppearance => true`, null before the page's scripts are reachable).
- Linux Test: B-44 and B-45 are ready for `t_patch38.py vkill`, `vstall` and the stuck-read probe; B-46 for `job` ×7.
- Windows: the next CI run is the real check of the two Windows test fixes.
