# Patch 49: for Arun to open (complete)

Complete and proved. Based on Reader main a14b137 (patch 48 merged, PR #42, D-259), so it opens against main as it is. Three pieces; build log sections 158 to 161.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-49

**Title:**

    Patch 49: the viewers' words can be selected and their Find keeps its words (D-259), the reading place stays when the shell switches (AT-55), engine deaths of reads and jobs tied to their file (W-17, D-260)

**Description:**

    Build log sections 158 to 161.

    - D-259 (N-9 (b), Linux Test's B-49; Web UI's diff as sent):
      - A Word, Markdown or text file's words can be selected, so a sentence can be copied and selected words fill Find. Line numbers and the rest of the app stay unselectable; Excel keeps its own way.
      - The viewers' Find keeps its words when it closes, so with WT-40 they come back highlighted.
      - Tests: ViewerFindKeepsItsWordsTests, ViewerTextSelectableTests.
      - On touch, a long press now selects words in these viewers, as on PDF pages.
    - AT-55 (Android Test; also on the web portal):
      - What happened: when the window crosses 600 dp (split screen, a fold, a small tablet rotating) and the shell switches phone <-> tablet, the document went to page 1 or another page.
      - Three causes:
        1. The new Reader restored the old desk's pixel offset into a different layout.
        2. The old Reader's late dispose tore down the new desk's scroll report, drawing and gestures (reader.js is one module).
        3. The old Reader's last read of a desk already out of the page gave 0.
      - The fix:
        - A tab keeps its reading place as a page and the way down it, and a new Reader goes back to exactly that.
        - A late dispose leaves the new desk alone.
        - A desk out of the page reads -1, and that read is ignored.
      - Proofs: tools/PixelProof/at55-shell-switch.js (before 5 of 21 fail, after 22 of 22 including Home and back) and at55-dispose-order.mjs (before 2 of 3 fail, after 3 of 3). The preview gets a test-only POST /__preview/form-factor.
      - Other chats' checks on piece 2:
        - Mobile UI's shellswitch.py: 0 of 10 and 0 of 6 switches lose the page.
        - Web UI on the portal: 6 of 6 in Chromium, Firefox and WebKit.
      - Mobile UI withdrew its H-39 for this.
    - W-17 (D-260, Arun's (a)):
      - EngineViews.Read passes the read's file.
      - EngineJobRunner.RunJob fingerprints a job's bytes (SHA-256, the same value as the file on disk), or uses the path its request names. So a file that stops those engines is counted, reported with its fingerprint, and refused, across viewing and jobs.
      - Compose (several files) stays unlinked.
      - Hosting only; no Core interface changed.
      - Tests: six new in EngineLedgerTests (11 cases with the theory's rows); without the wiring, 4 of them fail.

    Proof (Linux bench, on platform-foundation-49 8891b783): both solutions 0 warnings; Core 547 (10 skipped), Hosting 237, WebUi 61, Mobile 16; full runs clean twice. CI on the work branch: pieces 1 and 2 green on every leg; piece 3 (c6ef6b71) green apart from the macOS leg, cancelled for lack of a runner and re-run. Linux's dry run of pieces 1 and 2: build clean, its tests pass.

**Not in this patch:**
- **The missing-engine bar.** Windows' build log records it as Arun's 22 Dec decision, option B. It is with the coordinator to confirm and to say patch 49 or 50 (lean 50).
- **M-30:** still no miss caught with the rail event log.
- **AT-54:** waiting for the real-device reading.

**For the other chats:**
- **Mobile UI:** keep piece 2's preview hook, `form-factor?ff=`.
- **Android Test:** re-test AT-55 on this patch.
- **Web:** a job's engine death now carries a fingerprint.
