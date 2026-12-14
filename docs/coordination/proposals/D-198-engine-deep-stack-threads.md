# Deep page work on threads with a stated 16 MB stack (Mac's D-198 §0b item 2): research for patch 45

Foundation, 14 Dec ~10:00 IST. Waiting on Arun's choice between (a), (b) and (c) (the coordinator relayed them 09:35; lean (a)). Nothing is applied.

## The gap, checked in the code
- **Where the engine gets 16 MB stacks today:**
  - Desktop: `ChuvadiReader.Engine.csproj` sets `System.Threading.DefaultStackSize` = 16 MB. CoreCLR applies it to every thread, the pool's included.
  - Mac: C1 runs `EngineServer` on its own 16 MB thread. Mono ignores the runtime setting, so the pool keeps its default stack (512 KB on macOS secondary threads).
- **What runs off the engine's own thread** (`src/ChuvadiReader.Core/Reader/ChuvadiPdfReader.cs`):
  - Opening a PDF: `PdfDocument.OpenAsync`, whose continuations run on the pool (line ~51).
  - Every page drawing: `Task.Run(DrainAsync)` (line 491), then `RenderPage` (line 649) after an `await _gate`, so on a pool thread.
  - Every thumbnail: `Task.Run` (line 752), then `DrawThumbnail` (line 768).
  - Memory relief (line 1056): no library work, so it isn't affected.
- **What already stays on the engine's thread:** Word, Excel, text, markup and every writing job (`EngineJobs.Run`) are handled synchronously in `EngineServer.Handle`, so they keep the 16 MB thread on every runtime.
- **Without an engine** (Android today, Mac before C1 is on), the same three pool hops run inside the app. A deep page there can overflow a pool thread and take the whole app down.

## (a), as it would be built
- **A small Core helper, `DeepWork`:** one long-lived worker thread made with `new Thread(…, 16 MB)` (a stated stack works on CoreCLR and Mono alike), fed by a queue. It has `Task<T> RunAsync<T>(Func<T> work, CancellationToken)`.
- **The three library calls go through it:**
  - the open: `PdfDocument.Open` run synchronously on the deep thread, in place of `OpenAsync`;
  - `RenderPage` inside the drain;
  - `DrawThumbnail`.
- The gate, the queue order, keep-near (36a), Cancel (36b) and the generation checks stay where they are. Only the synchronous library calls move.
- One worker, not one per document. The reader already draws one page at a time behind `_gate`, so nothing waits that didn't already wait.
- The same in the app and in the engine, on every host. It also closes the no-engine gap above.
- **Tests:**
  - `TestDepth` becomes "deep work on the reader's deep thread". It recurses 8 MB through `DeepWork`, so it fails on a 512 KB pool thread and passes on Mono.
  - The existing render, thumbnail, Cancel and keep-near tests unchanged.
  - Engine off against on: 26 of 27 identical, as before.
  - The Mac smoke's `TestDepth`, run by Mac on its runners.
- **Size:** about 80 lines in Core, three call sites, the test.

## (b) and (c), for comparison
- **(b)** The same helper, used only when `RuntimeInformation.FrameworkDescription` says Mono. Two paths, and the Mono path is tested only on Mac CI and Android's runs.
- **(c)** Leave it. The Mac engine stays off (`CHVD_MAC_ENGINE`), and Android, without an engine, keeps the in-app risk.

**Lean: (a), in patch 45 after M-34.**
