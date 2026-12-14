# Patch 47: for Arun to open (complete)

Complete and proved. Based on Reader main 52ad1de (patch 46 merged, PR #40, D-253), so it opens against main as it is. Twelve pieces; build log sections 137 to 149.

**Compare link for the PR (against main):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-47

**Title:**

    Patch 47: the portal's engine-death event and worker seeding (W-3, W-4), engine memory as the app holds it, deep-work threads, rail pointers on macOS (M-34, M-30), an engine's last words its own (P-14), typing in the command bar and after Ctrl F (AT-49, M-36), Ctrl F replaces a selection (N-8)

**Description:**

    The coordinator's list of 14 Dec 15:22 with pieces 1–4, then what the test chats found today. Build log sections 137 to 149.

    - Linux finding 8 (36c): an engine document's close counts what its pages hold in the app (the drawing's characters x 2 plus its pictures), as the app's own reader does, so a heavy close asks for memory relief. EngineMemoryTests.
    - Deep work: a thread is made whenever more work waits than threads are free (2 to 4, 16 MB stack as before), in a DeepWorkPool. Found by CI on macOS. DeepWorkTests use a pool of their own.
    - M-34 (macOS 26, rail already open; Mac Test run 49232918547): a VoiceOver press's stand-in mouse pointer (0,0, no movement, just after a touch on the same rail) doesn't open the rail, lets go of its capture, and the rail is put away once the press has acted.
    - M-30 (15-Intel, intermittent; Mac Test run 49253385084): a pointer capture taken at 0,0 on a rail is let go whatever the pointer. Mac Test's suggestion: the miss shares M-34's shape. Not a cure: Mac Test's patch 47 trial (run 49305706544) still saw one P26 miss on Intel, so M-30 stays open; its event log with patch 47 in place comes next. Proof for both: tools/PixelProof/m34-stand-in-pointer.mjs, 7 of 7 (the macOS 26 and 15-Intel cases fail without them); the M-30 twin-click replays 9 of 9.
    - Android P-14: a crash after a memory stop reads "stopped", not "memory": each engine's reason comes from its own dying words, recorded before it is ended (pieces 4, 6 and 10; Android's test, 90 runs clean after the last fix).
    - AT-49 on tablets (Mobile UI's H-38, the same line): the command bar's box ("Find or do anything") doesn't capitalise or correct. FindBoxTypingTests.
    - Portal contract items 1 and 2 (Web's W-3, W-4): EngineLedger, one per process, shared by the viewing engine and every writing job's engine. Died tells each engine death (reason, purpose, file name and path, times, SHA-256 fingerprint); Seed takes the gateway's recent deaths and refused fingerprints at worker start, so the back-off carries on and a refused file never reaches an engine. A writing job's death has the file name but not yet its path or fingerprint. EngineLedgerTests (7).
    - M-36 (15-Intel): keys typed straight after Ctrl F are held until the Find box takes the focus, as for Ctrl K (WT-33); the box's focus no longer replaces letters typed while it reads the page's selection. tools/PixelProof/m36-find-typeahead.mjs (0 of 5 before, 5 of 5 after); FindFocusKeepsTypingTests. Mac Test's patch 47 trial on Intel (run 49305706544): M-36 fixed, 6 of 6 (was 0 of 6); M-34 3 of 3; rails 250 of 250.
    - AT-53 and AT-49's count that stayed "…" on the tablets: Find's count shows as soon as the search has its matches, not after the jump to the first one (which waits for the page to be drawn and the scroll to land, seconds on a slow device). The search itself takes 31–107 ms for 12 pages; Android showed the engine isn't the cause. FindCountShowsAtOnceTests.
    - N-8 (D-254): when Ctrl F fills the Find box from the selection, the words are highlighted, so typing replaces them; Enter still searches the selection; both the PDF's Find and the viewers' Find. Web UI's exact diff; FindFromSelectionHighlightsTests, and Web UI's find_selection.py 9 of 9 on the portal.

    Proof (Linux bench, on platform-foundation-47 063d6844): both solutions 0 warnings; Core 546 (10 skipped), Hosting 220, WebUi 61, Mobile 16; full runs clean twice. Browser proofs (Chromium): m34-stand-in-pointer 7 of 7, m36-find-typeahead 6 of 6, M-30 replays 9 of 9, WT-33 20 of 20. CI on the work branch green on all 9 legs through piece 11 (run 49297041230).

**For the other chats:**
- Mac Test: P26 control on macOS 26 (M-34), P26 on 15-Intel over several runs (M-30), the m36 suite on all three, and the Find-box event log for M-36.
- Android: drop its own copy of P-14.
- Web: register a Died listener and call Seed at worker start (W-3, W-4); say whether a job's death needs its path now.
- Mobile UI: its N-8 touch check is ready for this patch.
- Mobile UI and Web UI: shell.js's watchRails and Ctrl F hold changed (stand-in pointers and captures at 0,0 only; touch and real mouse unchanged).
- Android Test and Android: the tablet's real Find (rail) and the command bar's Find, separately; F-03's count after 2 s and AT-53's timing.
