Engine step 1: PDF files are read in a separate engine process (ChuvadiReader.Engine), so a file that crashes, hangs or eats memory stops only the engine, never the app.

- Piece 1: the IParseEngineHost contract, the wire, the engine server and program (16 MB stack, Windows error-reporting off, Linux parent-death signal).
- Piece 2: EnginePdfReader and EngineConnection (time limits, crash watch on stderr, restart with open files coming back), ProcessParseEngineHost (1 GB heap cap; on Windows a job object with kill on close and a 1.5 GB process limit). The Windows host reads in the engine; CHVD_NO_ENGINE=1 turns it off for comparisons.
- Pieces 3 and 4: no loops (a file that stopped the engine is reopened only by Try again), back-off after 3 deaths in a minute, and the bar on the tab.
- Piece 5: proof switches for the preview and startup probe (testing tools only).

Proof (Linux bench): both solutions 0 warnings; 682 tests pass, 10 skipped; trimmed probe 59 of 59; all 27 desktop screens identical with the engine on except the Home clock; the behaviour proofs pass with the engine on; startup unchanged within noise.

Proof (Windows, Arun's PC, platform/windows 89a70bd): crash noticed in 490 to 562 ms; 592 pages, 0 different; engine 80 MB; startup unchanged.

Android, Mac and the portal are unchanged (no engine host registered). Linux needs the same two host lines as Windows.

AT-39 and D-228 are not in this PR; they come in the next patch.
