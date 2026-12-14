# Patch 45: for Arun to open (complete; open it after #38 merges)

Complete and proved. Based on patch 44's PR branch (platform-foundation-44, c48fed0, PR #38, not merged yet), so once #38 merges this shows only patch 45's changes against main. If #38 changes before it merges, I bring it in with a plain merge.

**Compare link for the PR (against main, after #38):**
https://github.com/arunshivab/chuvadi-reader/compare/main...platform-foundation-45

**Title:**

    Patch 45: D-249 (M-34, engine page reading on its own 16 MB threads, the portal's engine hook, hand-over time limit, D-148) and the test chats' items (AT-37, AT-43, AT-49, WT-37, WT-29, WT-33, Mac's never-drawn tab)

**Description:**

    D-249's patch 45, in its order, and the test chats' open items owned by the Foundation (14 Dec). Build log sections 120 to 132.

    - M-34 (D-249 2): a rail button whose label isn't shown (the rail collapsed, or narrow beside a card) holds only its icon. Its box, which accessibility reports, is what is on screen, so VoiceOver's press on macOS 26 lands on the button, not on the View rail beside it. CSS only; nothing moves on screen (Web UI: 63 screens, 0 differ; 20 of 20 buttons inside their rail in Chromium, Firefox and WebKit).
    - A (D-249 5): opening a PDF, drawing a page and drawing a thumbnail run on threads made with a stated 16 MB stack (Core.Reader.DeepWork), not the thread pool. Mono (Mac, Android) ignores the runtime stack setting, so a deep page could overflow a pool thread there, in the engine or in the app where there is no engine. One code path on every host.
    - B (D-249 6): ProcessParseEngineHost.AfterStart is called with each engine's process right after it starts and before its first request, so the portal can put it in its own memory group (W-1). If it throws, that engine is ended and its start fails.
    - Hand-over (D-249 7, Windows): a second launch's write, Flush and reply share the 6 s limit, so a frozen running copy can't hold it (unblocks proving D-240's fallback copy).
    - D-148 (D-249 9): the privacy notice's A2b, the Mac's Local Network prompt for the Print panel (Mac's text).
    - AT-49: the Find boxes don't capitalise, correct or spell-check (Mobile UI's H-37).
    - AT-43: Split's own Choose file with a file locked by an open password says "<file> is locked with a password. Open and unlock it first, then try again."; its status shows before a file is in.
    - AT-37: Find's jump lands on the match when its smooth scroll is cut short (tablet WebView); once the view is quiet, if the match isn't on screen, it goes there at once.
    - WT-37: Find's highlight turns with a page turned by the view (Rotate page).
    - WT-29: the page-operation card's list says "nothing is left out".
    - WT-33: keys typed while the command bar opens keep their order.
    - CI: a source test that read Windows' CRLF checkout wrongly is fixed.
    - Mac's "the last of ten files opened at once is never drawn": a page in the render zone still showing its stand-in is asked for again, every 1.5 s, at most 3 times. (The lost request couldn't be reproduced here; this recovers from it whatever its cause.)

    Proof (Linux bench, on this branch): both solutions 0 warnings; 829 tests pass, 10 skipped, full runs clean twice; Release build and tests also clean on the work branch. New: DeepWorkTests 4, EngineAfterStartTests 2, FindBoxTypingTests 2, SplitChooseLockedTests, SplitStatusTests, ViewTurnTests 3, PageOpCardWordingTests. Proofs in tools/PixelProof, each failing before its change: m34-rail-button-frame.mjs (content past the rail 961 vs 854, then 834), at37-find-lands.mjs (an interrupted jump off screen, then on), wt33-typeahead-order.mjs (16 of 20 in order, then 20 of 20), page-ask-again.mjs (a lost request: never drawn, then drawn). Trimmed probe 62 of 62, the same 17 trim notes.

**For the other chats:**
- Mac: the smoke's TestDepth now measures the reader's own deep-work threads (Mono's stack); the several-files phase re-checks the never-drawn tab; Mac Test: M-34's Accessibility-press probe on macOS 26.
- Web: register `new ProcessParseEngineHost { Profile = EngineProfile.Portal, AfterStart = p => … }` to place each engine in its group.
- Windows: the D-240 fallback copy can be proved now (TrySend can't hang).
- Android Test: AT-37, AT-43, AT-49. Web Test: WT-29, WT-33, WT-37.
