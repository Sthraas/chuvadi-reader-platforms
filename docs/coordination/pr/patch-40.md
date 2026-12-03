# Patch 40: for Arun to open (after patch 39)

Stacked on patch 39. Until #39 merges, compare it against patch 39's branch; once 39 is merged, open it against main.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-40

**Patch 40 on its own (review):**
https://github.com/arunshivab/chuvadi-reader/compare/platform-foundation-39...platform-foundation-40

**Title:**

    Patch 40: engine step 2 (D-202): Word, Excel (by range for large workbooks), text, Markdown and HTML read in the engine

**Description:**

    Engine step 2 (D-202, with D-207's addition). Build log sections 81 to 84.

    - Word: documents are read in the engine (IViewEngine seam in Core, EngineViews in the host kit, the same viewing engine as the PDFs). The model is identical to the app's own; refusals and damage read the same.
    - Excel: workbooks are read in the engine in the app's culture. Normal workbooks cross whole (1–3 ms); a workbook whose model is over 32 MB stays in the engine and the viewer asks for the rows it shows (D-202 B1), with Find, column fit and Copy all text answered there. After an engine restart it reopens by itself.
    - Text, Markdown and HTML: decoded, rendered and sanitised in the engine.
    - Found and fixed: the engine was culture-blind (InvariantGlobalization), which would have shown Excel numbers and dates wrongly; start time unchanged, +4 MB idle.
    - Found and fixed: "Copy all text" on a workbook with a far cell (XFD1048576) ran out of memory in the app; each row now stops at its own last cell, every value kept.
    - Hosts: nothing new. Windows and Linux use the engine they already have; Android, Mac and the portal read in the app as before until their engine steps.

    Proof (Linux bench): both solutions 0 warnings; 738 tests pass, 10 skipped; trimmed probe 60 of 60; Word, workbooks (whole and by range), text: pixel-identical with the engine on; Excel grid proof 26 of 26 in the app, through the engine whole, and by range.
