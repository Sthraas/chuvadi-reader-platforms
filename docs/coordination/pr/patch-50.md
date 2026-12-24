# Patch 50: for Arun to open (complete so far; D-264 (3) follows in patch 51)

Complete and proved for what is in it. Based on Reader main b3edb68 (patch 49 merged, PR #43, D-261). Six pieces;
build log sections 164 to 170.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-50

**Title:**

    Patch 50: a reload's engine is no crash (D-263, Web's finding), the missing-engine bar, empty files and non-PDFs say what they are (D-262), Del removes a selected mark and Copy all names hidden parts (D-264), Measure's words

**Description:**

    Build log sections 164 to 170.

    - D-263 (1), Web's reload finding (why the portal holds patch 49):
      - A page reload ends the old connection's engine, sometimes with a request still in it. That engine was ended on purpose, but it was counted as a crash against the open file (W-17 would refuse a good file after two; the kit refuses after two on every platform).
      - EngineConnection now treats an engine ended by its owner as no death: the request is cancelled, nothing is counted, no Died event, no back-off. Real crashes are unchanged.
      - Tests: EngineEndedOnPurposeTests (4, real engine program; 3 of 4 fail before the fix).
      - Web's own reload.py on a scratch Web + patch 49 build, under CPU load: 10 deaths in 24 runs before the fix, 0 in 40 after.
    - Arun's 22 Dec decision (option B), the missing-engine bar:
      - When Windows or Linux ships an engine and it is missing, Chuvadi reads in the app and says once: "Chuvadi's protected reader is missing, so a damaged file could close Chuvadi. Reinstall to fix this."
      - New default member IParseEngineHost.EngineMissing (false); Core EngineMissingNotice, one per app.
      - With the signature banner, the two stand in one column.
      - Tests: EngineMissingNoticeTests (7). Proof: engine-missing-bar.js.
      - Linux adds one forwarding line in LinuxParseEngineHost when it takes this (finding 10, lean A).
    - D-262 (AT-56): an empty file says "This file is empty", a file with no %PDF header says "This isn't a PDF", both with only Close. Damaged PDFs keep Try to repair.
      - Tests: DamagedPdfTabTests (10). Proof: at56-not-a-pdf.js.
    - D-264 (1): in Mark, Del or Backspace removes the selected mark (Ctrl+Z brings it back), never while typing in a text box or field.
      - Tests: MarkDeleteKeyTests. Proof: mark-delete-key.js.
    - D-264 (2): Excel's Copy all still copies everything, and says "Copied all text, hidden rows, columns and sheets included" when the workbook has hidden parts.
      - Tests: CopyAllHiddenTests.
    - D-263 (2): the Measure card says "Click two points on the page to measure."
      - Test: MeasureWordsTests.

    Both solutions build with 0 warnings. Tests, twice on the PR branch: Reader 557 (+10 skipped), Hosting 251, WebUi 61.
