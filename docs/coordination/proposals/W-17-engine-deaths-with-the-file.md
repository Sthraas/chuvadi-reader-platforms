# W-17: engine deaths linked to the file, for EngineViews.Read and EngineJobRunner.RunJob (Foundation's options, 22 Dec)

**The gap (build log 143):** `EngineLedger.Died` carries a death's file path and SHA-256 fingerprint only when the request named the file. The viewing engine's opens and pages do; two paths don't:
- `EngineViews.Read` (folder search, signatures and other reads) knows the file. Its path is the key of `request.Passwords`, but it passes only the file name to `SendAsync`, not the path.
- `EngineJobRunner.RunJob` (writing jobs: export, flatten, redact, stamp, compose…) gets only a file name. `IJobEngine.RunJob(request, data, fileName, ct)` has no path, and the 21 callers in Core (through `EngineJobs.Ask`/`AskWithData` and `PdfToolsService`) pass `Path.GetFileName(...)` of the path they hold.

So for those deaths the ledger can't count stops per file, can't fingerprint, and a file that kills a job engine twice isn't refused.

**Options:**
- **(a) Both, in one patch.** `Read` passes its path (one line). `IJobEngine.RunJob` and `EngineJobs.Ask`/`AskWithData` get an optional `string? sourcePath = null`; the 21 callers pass the path they already have; `EngineJobRunner` hands it to `SendAsync`. Pro: every engine death is tied to its file, and the refusals hold across views and jobs. Con: touches a Core interface (optional parameter, source-compatible) and 21 call sites; Mobile UI and the hosts don't call these.
- **(b) `Read` now, jobs later.** One line and a test. Pro: tiny. Con: writing jobs, where a hostile file is most likely to be opened by a tool, stay unlinked.
- **(c) Leave it.** Web keeps the file name it has. Con: no refusal for files that kill job engines.

**Foundation's lean: (a).** It's mechanical: each caller already holds the path and only drops it. Tests: one death per path in `EngineLedgerTests` (a Read and a job), checking path, fingerprint and the second-stop refusal. About half a day, in the next patch.
