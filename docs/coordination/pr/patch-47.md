# Patch 47: draft (in progress, not for opening yet)

Building on platform/foundation. The PR branch will be made from Reader main once patch 46 is merged (or from 172d177 if the coordinator wants 47 to go first). Pieces so far: build log 137 to 140, CI green on each (runs 49236286065, 49239708338, 49242774869).

**Title (draft):**

    Patch 47: engine memory counted as the app holds it, deep-work threads made when work waits, VoiceOver press on an open rail (M-34, macOS 26), an engine's last words its own (P-14)

**Description (draft):**

    Four pieces (14 Dec). Build log sections 137 to 140.

    - Linux finding 8 (36c): an engine document's close counts what it held in the app (the drawing's characters x 2 plus its pictures), as the app's own reader does, so a heavy close asks for memory relief. New EngineMemoryTests case.
    - Deep work: a thread is made whenever more work waits than threads are free (up to 2-4, 16 MB stack as before). Found by CI on macOS. The threads live in DeepWorkPool; the side-by-side test has a pool of its own.
    - M-34, the remaining macOS 26 path (Mac Test, run 49232918547): a VoiceOver press's stand-in mouse pointer (0,0, no movement, just after a touch on the same rail) no longer opens the rail, lets go of any pointer capture, and the rail is put away once the press has acted. Shared Ui, shell.js watchRails only. Proof: tools/PixelProof/m34-stand-in-pointer.mjs (fails before, 5 of 5 after); M-30 replays 9 of 9; WT-33 20 of 20. PENDING the coordinator's choice between (a) this, (b) release capture only, (c) leave to Apple.
    - Android P-14: an engine's last error line is cleared when a new engine starts, so a crash after a memory stop reads "stopped", not "memory". Android's exact patch and test.

    Proof (Linux bench, on platform/foundation 63722aad): Platforms solution 0 warnings; Core 546 (10 skipped), Hosting 208, WebUi 61, Mobile 16.

**Live checks still owed by other chats:**
- Mac Test: P26 control step on macOS 26, both variants, on cf4cfc2b or later (M-34).
- Linux: 36c on CI with piece 1.
- Android: drop its own copy of P-14 once 47 lands.
- Mobile UI and Web UI: shell.js watchRails changed (stand-in pointer only; touch and real mouse unchanged).
