# Web — decisions

Kept by the Web chat. "Decided" items record who decided and when; "Open" items carry options, pros and cons and a recommendation for the coordinator to finalise.

## Decided

| # | Decision | By, when |
|---|---|---|
| W-01 | **No server storage** this release. Files live only for the session; Save / Save as deliver a browser download. Dropped: My files, quota, "autosaved to your storage", storage in the account menu. | Arun, 6 Nov |
| W-03 | TLS: Pezhai can't issue browser-trusted certificates, so **our own C# ACME client for Let's Encrypt** (no externals), automatic renewal, hot reload in Kestrel (pluggable source already built). Storing the certificate in Pezhai as a secret: maybe later. | Arun, 6 Nov |
| — | Domain will likely be **chuvadi.in**; it stays a config value. | Arun, 6 Nov |
| — | Sangam client registration when Sangam goes to production; until then integrate and test against Sangam run locally from `arunshivab/sangam` (read-only) or its demo setup. Issuer, client id and redirect URLs are config. | Arun, 6 Nov |
| — | E2E deployment is the **last** step: build and test everything first; keep the runbook ready. | Arun, 6 Nov |
| W-04 / S-01 | Sangam sign-in with **our own OpenID Connect client code**; no Microsoft sign-in package; Sangam repo read-only. Protocol facts: `SANGAM-INTEGRATION.md`. | Arun, 6 Nov |
| W-06 | Packages come from the Reader's committed `ci/packages` feed (byte-identical to what Windows ships). | Coordinator, 6 Nov |
| W-07 | No sharing ("Shared with me", "Share a link") this release. | Arun, 6 Nov |
| — | File model: session-only **encrypted** working copies, deleted on sign-out, session end or expiry. | Coordinator (Foundation), 6 Nov |
| — | Web printing = the browser printing the PDF (built). | Coordinator, 6 Nov |
| — | Portal look (sign-in page, account menu, status bar, gating) moves to the Web portal UI chat; this chat integrates its components from `platform/web-ui`. | Coordinator, 6 Nov |
| — | Rebase on `platform/foundation` when its Group A lands. | Coordinator, 6 Nov |
| W-10 | **(b)** Appearance settings (theme, size, name) are kept in the person's own browser through Web's bridge, once the Foundation's settings seam (`IAppearanceStorage`, patch 44 piece 10) is on Reader main. | Arun, D-247, 13 Dec |
| W-10 (name) | The greeting name is kept in the browser too; the Foundation adds it to `AppearanceSettings.Keys` in patch 46, and Web's bridge already stores any key it is sent. | Arun, D-251, 14 Dec |
| W-11 | A session ends after **30 minutes idle or 8 hours in all**, and its files are deleted. Web builds it. | Arun, D-247, 13 Dec |
| W-12 | **(a)** Keep W-2's words (with Web UI's N-5 phrase, BUILD-LOG step 54). | Arun, D-247, 13 Dec |
| W-13 | **(a)** The Foundation adds per-host engine start and limits to the kit (patch 44 piece 9); then the portal registers its engine: start on the first document, 768 MB heap under a 1 GB cap. | Arun, D-247, 13 Dec |
| W-14 | **(a)** Desktop-only settings hidden on the portal (WT-35), shipped in patch 42. | Arun, D-239 |

## Open

### W-02 Isolation: per-person worker vs shared process
Full pros, cons and measurements: `ISOLATION-DECISION.md`. Recommendation: per-person workers.

### W-05 Existing-file hooks
The earlier H0–H9 proposal is withdrawn in favour of the Foundation's groups. Remaining gaps G1–G4: `WEB-GAPS-AFTER-FOUNDATION.md`.

### W-08 Signing certificates uploaded to the server
The Reader's "Sign with a certificate" asks for a `.pfx`/`.p12`, which contains the person's **private key**. On the portal that key would be uploaded to our server (kept only for the session). 12c lists signing as Sangam-gated.

| Option | Pros | Cons |
|---|---|---|
| (a) Off on the portal (built as the default: the picker returns nothing) | Private keys never reach the server | Signing with a certificate isn't available on the web |
| (b) Allow, session-only, deleted at session end | Feature parity with desktop | A private key on a shared server, however briefly; key handling and audit become our responsibility |
| (c) Later: Sangam's own e-signature ceremony (`/api/v1/signatures`) instead of a personal certificate | No private keys anywhere near us; Sangam already supports it | A different signing model from the desktop; needs a library/product decision |

Recommendation: (a) now, (c) as the web's signing path later.

### W-09 Encrypting the session working copies at rest
Decided above that working copies are encrypted at rest. The Reader opens files **by path**, so the host can't hand it an encrypted file without Foundation/Core changes. Options for this release:

| Option | Pros | Cons |
|---|---|---|
| (a) Data root on a LUKS-encrypted volume on the E2E VM (key unlocked at boot from a key file or Pezhai) | Transparent to the Reader; standard Linux (OS component) | Protects the disk at rest (stolen disk, snapshot, decommissioned volume), not against someone on the running server |
| (b) Data root on `tmpfs` (RAM only), with encrypted swap or no swap | Files never touch a disk; vanish on reboot; nothing to clean up after a crash | Big documents use RAM; size the VM for it |
| (c) App-level encryption with a per-session key (AES-GCM, BCL) | Each session's files unreadable without its key, even on the running server | Needs the Foundation's file model or Core to read through streams; the Reader's own temp files stay plain |

Recommendation: (b) for working copies (RAM-only, size-limited) plus (a) for anything that must touch disk, until the Foundation's file model allows (c). Waiting for the Foundation's Group A to see what it provides.

### W-10 Settings across sessions
**Decided:** see the table above (D-247, 13 Dec).
With no server storage, each visit starts with default settings (theme, interface size, preferred name).

| Option | Pros | Cons |
|---|---|---|
| (a) Defaults every visit (built) | Nothing kept anywhere | People redo their settings each time |
| (b) Keep settings (not recents or paths) in the person's own browser storage | Remembered per browser; nothing on the server | Settings live on a shared computer's browser too; one more JS bridge |

Recommendation: (b) for appearance settings only, if the coordinator agrees.

**3 Dec:** Web Test's WT-36 ("Changes save automatically", but settings end at sign-out) is this decision; it leans (b) too, in `docs/web-test/DECISIONS-FOR-ARUN.md` item 2 on `platform/web-test`. Whichever Arun picks, the Settings footer's "Changes save automatically" must change on the portal ("Saved in this browser" for (b), "Settings last until you sign out" for (a)), which is Web UI's text. Building (b): the Foundation's settings store needs a host seam, and Web stores the settings through a small browser-storage bridge.

### W-14 Desktop-only settings on the portal (WT-35, 3 Dec; options and Web Test's lean in `docs/web-test/DECISIONS-FOR-ARUN.md` item 1)
**Decided:** see the table above (D-239).
Kiosk, Account & roles, autosave and crash recovery, recent files and folder wording show on the portal and can't work there. Web agrees with Web Test's lean, **(a) hide them on the portal**: the shared Settings leaves them out where the host is server-side. **Update 3 Dec, 05:25 IST:** Web UI's diff for (a) is ready on `platform/web-ui` (`9c3de784`, OPTIONS-FOR-COORDINATOR N-4) and keys on `Capabilities.ServerSide`, which the portal already reports (tested in `DroppedFilesTests`), so the portal needs no change: it arrives with the Foundation's patch. Greyed "On the desktop app" (b) would fill a page with switches that do nothing.

### W-11 Session expiry
**Decided:** see the table above (D-247, 13 Dec).
Proposed: 30 minutes idle, 8 hours absolute, then the session's files are deleted and sign-in is required again. Values needed from Arun/coordinator.

### W-12 The words on W-2's page (opened 3 Dec, overnight; for the coordinator, Web UI if it wants)
**Decided:** see the table above (D-247, 13 Dec).
W-2 is built (BUILD-LOG step 53). The design (section 6) asks that the gateway's page "names what happened in plain words and offers Start again" but gives no words, so Web wrote them: **"Your documents were closed"** / "The portal's reader for you stopped. Your open documents were closed, and changes you hadn't saved or downloaded are lost. You are still signed in; upload your files again to go on." / **Start again**. (Ended for not answering: "…stopped answering, so the portal ended it.") Same plain page as the gateway's other messages.

| Option | Pros | Cons |
|---|---|---|
| (a) Keep these words | Plain and true; tested in three engines | Web UI hasn't seen them |
| (b) Web UI rewrites the words or the look | One voice across the portal | A round trip; it is gateway-served HTML, so Web UI sends text and Web places it |

Recommendation: (a) now; Web UI free to send other words (a one-line change and a test update).

**Update 3 Dec, 07:00 IST:** Web Test checked the words against what happens and leans (a) (`platform/web-test` decision 4); Web UI (`OPTIONS-FOR-COORDINATOR.md` N-5) agrees except one phrase, and Web took its words: "Chuvadi's reader stopped for you." (and "…stopped answering for you, so the portal ended it."), matching the engine bar's "This file stopped Chuvadi's reader" (D-238). The rest is unchanged. Nothing left to decide unless the coordinator wants other words.

### W-13 When the portal's engine starts, and its limits (opened 3 Dec, overnight; for the Foundation, Arun only if a ruling is wanted)
**Decided:** see the table above (D-247, 13 Dec).
Patch 38's `EnginePdfReader` always starts its engine about a second after the first screen (E1), with the desktop limits (1 GB heap, 1.5 GB hard cap). The portal needs 768 MB heap under a 1 GB cgroup cap (W-1) and, Web recommends, start on the first document (E2): 40 signed-in people who opened nothing would otherwise hold about 27 MB each.

| Option | Pros | Cons |
|---|---|---|
| (a) A per-host setting in the kit: limits and start time come with the host's registration | No portal-only code in Core; Android needs the same (D-221) | A Foundation change first |
| (b) The portal's engine host overrides the limits it is handed | No wait | The portal quietly differs from what `EnginePdfReader` asked for; E2 still needs the kit |

Recommendation: (a). Also asked of the Foundation in `PARSE-PROCESS-NOTES-FOR-FOUNDATION.md` section 4 (items 7 and 8, 3 Dec).

### W-15 The worker's memory cap (build item W-6; opened 14 Dec; for the coordinator, the Foundation for option (c))
Measured on `3f9b039a` (W-1), Release publish, figures are each process's peak resident memory:
- 10 people at once, 10-page and 60-page PDFs: each worker at most 231 MB (mean about 200), each engine about 55 MB, gateway under 200 MB.
- One person, one file each: 60-page PDF, worker 159 MB; a workbook of 100,000 rows x 10 (48 MB unpacked), worker 167 MB but its **engine 777 MB** (within the 1 GB group); a Word file grows the **worker** by about 7.5 KB a paragraph: 15,000 paragraphs 272 MB, 40,000 474 MB, 150,000 (a 430 KB file, 18 MB unpacked, inside every server limit) **1.27 GB**, and the browser tab itself crashed.
- So PDFs and workbooks have left the worker as the design meant; a Word file's view has not: it is built in the engine and then held, whole, in the worker (and sent whole to the browser). The 512 MB / 384 MB heap guessed in W-1 would end the worker for any Word file past about 30,000 paragraphs, roughly a 1,000-page document.

| Option | Pros | Cons |
|---|---|---|
| (a) Keep the worker's heap at 1,536 MB for now; give its group `memory.max` = 1.75 GB as the kernel's backstop | Nothing that opens today stops opening; the group bounds a worker that slips past its heap cap | Per person the worst case stays about 1.75 GB (worker) + 1 GB (engine) + 1 GB (tool engine): the runbook's sizing must say so |
| (b) Lower to 512 MB / 384 MB heap now | Many more people per server | A long Word file ends the person's worker (W-2's "Your documents were closed"): a regression for a file that is not hostile |
| (c) Ask the Foundation for a Word view shown a part at a time (as PDF pages are), then lower to (b) | Worker stays small for every kind of file; also spares the browser tab, which crashed at 150,000 paragraphs on any cap | Shared change (Core and Ui); not before release unless the Foundation has room |
| (d) A lower Word limit on the portal only (for example 20,000 paragraphs, refused at open with the "too large" words) | Small, Web's own; lets the cap come down to about 512 MB | Refuses real long documents the desktop opens |

Recommendation: (a) now, with (c) asked of the Foundation for after release; revisit the cap (W-6) when (c) lands. (d) only if the server sizing for 40 people can't carry (a).

Decided: built as (a), Web's lean, on the coordinator's 15 Dec 00:17 message to build W-6 (overnight rule: Arun confirms or corrects). (c) stays an ask of the Foundation for after release. BUILD-LOG step 62.
Confirmed by Arun 22 Dec (D-258): (a) as built, a 1,792 MB kernel cap per worker, the heap cap staying 1,536 MB.

### W-16 WT-41: the "short break" page gives the time in UTC (opened 21 Dec; Web Test's DECISIONS item 7)
| Option | Pros | Cons |
|---|---|---|
| (a) Drop the clock time; keep "It will be ready in N seconds; this page tries again by itself." | Always right; the page refreshes itself, so the time adds nothing | None |
| (b) The person's local time, from a small script on the page | Keeps the time | A script on an error page, for little gain |
| (c) Leave it | Nothing to do | Reads 5½ hours off in Pune |

Recommendation: (a), as Web Test leans. Prepared locally (one line and its test), pushed once decided.

Decided by Arun 22 Dec (D-260): (a). Built (WT-41's fix merged into platform/web).

### W-17 W-4 can't link some engine deaths to their file (opened 21 Dec; for the Foundation)
Web Test (21 Dec, `w34_probe.py`) ended an engine twice while it read B-42's deep file: both deaths were logged, neither counted against the file, and a renamed copy opened. The kit links a death to a file only when the engine request names the file's path (`EngineConnection.SendAsync(..., path)`). Two calls don't: `EngineViews.Read` (RunReader: the path is known, `request.Passwords.Keys`, but not passed) and `EngineJobRunner.RunJob` (only the file's bytes reach it). Shared code, so it is the Foundation's to change.

| Option | Pros | Cons |
|---|---|---|
| (a) Foundation: pass the path in `EngineViews.Read`, and let the ledger take a fingerprint from bytes for `RunJob` (`EngineLedger.Fingerprint(ReadOnlySpan<byte>)`, same SHA-256) | W-4 then covers every way a file reaches an engine; the portal needs no change (it reports whatever fingerprint the kit gives) | A small shared patch; hashing a job's bytes once per job (cheap next to the job) |
| (b) Only the `Read` path | Smallest change | A file that only kills a tool engine (a job) is never refused: it can be retried forever, with W-3's waits as the only brake |
| (c) Leave it | Nothing to do | W-4 holds only for files opened for viewing |

Recommendation: (a), after release unless the Foundation has room before; W-3's waits already bound the cost of a hostile file meanwhile.

Decided by Arun 22 Dec (D-260): (a), the Foundation's to build (patch 49 piece 3 if they have room); the portal needs no change.
