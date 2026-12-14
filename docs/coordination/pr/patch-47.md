# Patch 47: draft (in progress, not for opening yet)

Building on platform/foundation. The PR branch will be made from Reader main once patch 46 is merged (or from 172d177 if the coordinator wants 47 to go first). Pieces so far: build log 137 to 143 (coordinator's list 14 Dec 15:22: portal contract items 1 and 2, Linux finding 8, M-30 on 15-Intel, AT-49 on tablets, with pieces 1-4).

**Title (draft):**

    Patch 47: the portal's engine-death event and worker seeding (W-3, W-4), engine memory counted as the app holds it, deep-work threads, VoiceOver press on an open rail (M-34), an engine's last words its own (P-14), the command bar's box (AT-49)

**Description (draft):**

    Eight pieces so far (14 Dec). Build log sections 137 to 144.

    - Linux finding 8 (36c): an engine document's close counts what it held in the app (the drawing's characters x 2 plus its pictures), as the app's own reader does, so a heavy close asks for memory relief. New EngineMemoryTests case.
    - Deep work: a thread is made whenever more work waits than threads are free (up to 2-4, 16 MB stack as before). Found by CI on macOS. The threads live in DeepWorkPool; the side-by-side test has a pool of its own.
    - M-34, the remaining macOS 26 path (Mac Test, run 49232918547): a VoiceOver press's stand-in mouse pointer (0,0, no movement, just after a touch on the same rail) no longer opens the rail, lets go of any pointer capture, and the rail is put away once the press has acted. Shared Ui, shell.js watchRails only. Proof: tools/PixelProof/m34-stand-in-pointer.mjs (fails before, 5 of 5 after); M-30 replays 9 of 9; WT-33 20 of 20. PENDING the coordinator's choice between (a) this, (b) release capture only, (c) leave to Apple.
    - M-30 on 15-Intel (Mac Test, run 49253385084): a pointer capture taken at 0,0 on a rail is let go whatever the pointer, the shape the intermittent miss shares with M-34. Same proof, 7 of 7 (the 15-Intel case fails without it).
    - Android P-14: a crash after a memory stop reads "stopped", not "memory". The reason now comes from the dying engine's own words (Android's test; a first version that cleared the shared line raced the replacement engine on ARM CI and was replaced, build log 142).
    - AT-49 on tablets: the command bar's box ("Find or do anything") takes a word as typed (autocapitalize and autocorrect off), like every Find box. The same line as Mobile UI's H-38. FindBoxTypingTests covers it.
    - Portal contract items 1 and 2 (Web's W-3, W-4): EngineLedger, one per process, shared by the viewing engine and every writing job's engine. Died tells each engine death (reason, purpose, file name and path, times, SHA-256 fingerprint); Seed takes the gateway's recent deaths and refused fingerprints at worker start, so the back-off carries on and a refused file never reaches an engine. The back-off and stops per file now count across all engines. Gap: a writing job's death has the file name but not yet its path or fingerprint. EngineLedgerTests (7).

    Proof (Linux bench, on platform/foundation 645f0031; CI run 49267252105 green on every leg): Platforms solution 0 warnings; Core 546 (10 skipped), Hosting 216, WebUi 61, Mobile 16.

**Live checks still owed by other chats:**
- Mac Test: P26 control step on macOS 26, both variants, on cf4cfc2b or later (M-34).
- Linux: 36c on CI with piece 1.
- Android: drop its own copy of P-14 once 47 lands.
- Web: register a Died listener and call Seed at worker start (W-3, W-4); say whether a job's death needs its path now.
- Android Test 30b: which box the tablets typed into, and why the count stayed "…" (AT-49's second half).
- Mac Test: runner-only trial of pieces 3 and 8 (P26 on 15-Intel over several runs; the miss is about 1 in 5) and the M-34 probe on macOS 26.
- Mobile UI and Web UI: shell.js watchRails changed (stand-in pointer only; touch and real mouse unchanged).
