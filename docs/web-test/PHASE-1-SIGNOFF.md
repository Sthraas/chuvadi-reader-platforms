# Web — what remains for a Phase 1 sign-off (Web Test chat)

> **23 Dec 2026 — SIGNED OFF on `platform/web` d56ea67f (WT-41, W-16 (a), D-260).** WT-41 fixed (break page: "ready in N seconds; this page tries again by itself", no clock time); clean build with NuGet audit on; full regression clean in four engines after by-hand re-runs. No open Web bugs. Caveats: W-4 end to end (Foundation's W-17 (a)), W-6 for the real host.

> **22 Dec 2026 — SIGNED OFF on `platform/web` 2c8bd0d3 (patch 48, Reader main a14b137, D-259).** WT-40 fixed (Ctrl F after a search highlights the old words); clean build with NuGet audit on; full regression clean in four engines. Open: WT-41 (Low; with Arun as Web's W-16). Caveats as before: W-4 end to end (Foundation's W-17 options with Arun), W-6 for the real host.

> **21 Dec 2026 (evening) — SIGNED OFF on `platform/web` 1d946b87 (W-3, W-4, W-6 on patch 47).** Clean build; W-3 passes end to end (short-break page, others unaffected, back by itself); full regression clean in four engines. **Caveats:** W-4 (a file that stopped the reader twice is refused) is covered by Web's unit tests but not yet shown end to end on the portal — my way of stopping the engine didn't carry the file's fingerprint; asked Web for a way. W-6 (the worker's kernel cap) needs cgroup v2: the real host (W-5). Open: WT-40, WT-41 (Low; decision items 6 and 7).

> **21 Dec 2026 — SIGNED OFF on `platform/web` 0e7da2be (patch 47, Reader main 263d085).** N-8, M-36 (also with the CPU slowed 6x) and AT-53 pass in three browsers; clean build; full regression clean in four engines (resumed after the 15–21 Dec pause on the same build). Open: WT-40 (Low, older than patch 47; decision item 6). W-3/W-4 are next on Web's list.

> **14 Dec 2026 (night) — SIGNED OFF on `platform/web` 3025f37a (patch 46, D-253).** WT-36 closed in full: appearance and the greeting name kept in the browser, footer "Appearance is saved in this browser" (10/10 × 3 browsers). Clean build; targeted regression clean (full queue clean on 3f9b039a, the head before). No open WT bugs.

> **14 Dec 2026 (evening) — SIGNED OFF on `platform/web` 3f9b039a (W-1, memory groups).** Clean build; full regression clean in Chromium, Firefox, WebKit and WebKit 17.4. W-1's groups can't engage in this cgroup v1 sandbox: its fallback (logged, nothing placed, heap caps only) works as claimed; the groups themselves are for the real host (W-5, Phase 2). No open WT bugs. Next: patch 46 (D-253) on Web's next head.

> **14 Dec 2026 — SIGNED OFF on `platform/web` 2d2205c3 (patches 44 and 45, Reader main 172d177).** WT-39 is fixed: a clean checkout restores and builds with nothing switched off (D-249's condition). Verified fixed on this head: WT-36 (settings kept in the browser, D-247), WT-38 (the phone browser's Back closes Find first, D-249), WT-37, WT-29, WT-33 (patch 45). New on this head and passing: W-13 (an engine per person on the portal; B-42's crafted file no longer takes the session down; engines stop when unused and at sign-out), D-205 (5) (sign-in limited to named accounts), W-11 (30 min / 8 h). Full regression clean in Chromium, Firefox and WebKit, M-27 in four engines incl. WebKit 17.4. **No open WT bugs.** Notes: one shared Reader test is flaky under load (reported to the Foundation by Web); for Phase 2, size the server for a crafted file's ~820 MB engine; D-205 (5)'s allowed-account case not yet run.

> **14 Dec 2026 — `platform/web` 80948c0a (patch 43, Reader main 38c40fe; holds 39–42 from 544264ec): everything it claims passes on the portal and the full regression is clean, but the sign-off is HELD on WT-39.** A clean build of this head (and of 6efdff68 today) fails: a NuGet advisory published after Web's build (GHSA-rqwp-67g9-2w53, High) on `Microsoft.Extensions.Validation` 10.0.0, which the shared Ui pulls in through `Microsoft.AspNetCore.Components.Web` 10.0.0, is an error under the repo's warnings-as-errors. The running portal is not changed by it (the DLL comes from the server's patched ASP.NET Core runtime), but nobody can build a release clean until the Foundation moves that reference. When that lands on `platform/web` and builds clean, the sign-off goes to that head with a short re-check. Whether WT-39 should hold the sign-off is in DECISIONS-FOR-ARUN.md (item 5; my lean is to hold). Verified on 80948c0a: WT-35 fixed; WT-34 still fixed (positive control added); B-41, AT-45, D-226, AT-47, M-30, AT-50. Open: WT-39 (High, Foundation); WT-29, WT-33, WT-38 (Low); WT-37 (Medium); WT-36 and W-11 decided in D-247, waiting for Web's build.

> **3 Dec 2026 (morning) — signed off on `platform/web` 6efdff68** (W-2's page with Web UI's words; one sentence changed from 1c00a328, re-checked in three engines).

> **3 Dec 2026 (later) — signed off on `platform/web` 1c00a328 (W-2).** WT-28 is fixed: a person whose worker dies is told "Your documents were closed" and can start again, in three engines; deliberate stops say nothing; the regression is clean. Open: WT-29, WT-33 (Low); WT-35, WT-36, WT-37 (Medium, decision 3).

> **3 Dec 2026 — signed off on `platform/web` 1492a5b1 (patch 38, engine step 1).** Nothing changes on the portal, as claimed: no engine process starts, and the full regression is clean in three engines (M-27 in four). WT-34 and WT-30 stay fixed. Open: WT-28, WT-29, WT-33 (Low); WT-35, WT-36, WT-37 (Medium, found overnight, older than the sign-off — whether they hold it is decision 3 in `DECISIONS-FOR-ARUN.md`; my lean: no).

> **3 Dec 2026 (overnight, on 4219487e):** the close card at phone width now checked (Chromium and WebKit 7/7, Firefox 6/7 — its one miss is a harness reload message); Firefox and WebKit desktop and phone re-shot (297 shots, no layout faults). Three older issues found while doing it, none a data or security risk: **WT-35** (desktop-only settings on the portal), **WT-36** (settings end at sign-out though the page says they save), **WT-37** (Find highlights the wrong line on a page turned for viewing). The sign-off stays on 4219487e; whether these should hold it is in `DECISIONS-FOR-ARUN.md` (my lean: no).

> **1 Dec 2026 — SIGNED OFF AGAIN, on `platform/web` 4219487e (patch 37).** WT-34 (the security hole that withdrew the sign-off) is verified fixed: a session file can no longer open another person's file or any server file, by path, by name, through `../`, or as an image page, and the answer is the same whether a path exists. WT-30 is verified fixed under D-230: the Sign out card is honest, the saved session file holds names only, and reopening it after uploading the PDF again gives back the same desks and pages; desktop in three engines and phone in three. Patch 36's claims hold on this head (31/31 × 3), and the full regression is clean. **Open, all Low, not blocking:** WT-28, WT-29, WT-33 (WT-32 is fixed). The limits below still apply, plus: my security checks now include paths inside session files, which they missed before 1 Dec.

> **1 Dec 2026 (later) — patch 36 head 6a2e6e7d tested: all its claims pass (B-38, B-39, B-40, AT-33, WT-32 fixed, D-225, D-227), regression clean; still withdrawn for WT-34, whose fix (with D-230 for WT-30) is patch 37.**

> **1 Dec 2026 — SIGN-OFF WITHDRAWN. Web has no Phase 1 sign-off on any head until WT-34 is fixed and re-verified.** **WT-34 (High, security):** Arrange's Session… › Open session… reopens every PDF (and image) its uploaded session file names by path, with no check that the path is the person's own. Person B opened person A's upload and got a copy through Bind, and opened a PDF outside every session folder (`session_path_probe.py`). Shown on 1e25475d, and on a70d6940 with the menu clicked from the person's own browser. The code (`BenchService.ImportSessionAsync`) is the same on 0e971fa3, so the head I signed off carries it. My earlier security checks covered uploads, page images, print tickets and downloads, but not paths inside a session file; that was a gap in my testing.
> On 1e25475d (D-206) **WT-30 is partly fixed**: the card is honest and its buttons work on desktop and phone, in three engines. But the saved session file brings back no pages from uploaded PDFs, even after the PDF is uploaded again; options (a)/(b)/(c) are with the coordinator, and I recommend (a), which also removes WT-34's paths. The sign-off can come back on the first head where WT-34 is fixed and re-verified, WT-30 is settled, and the regression is clean.

> **1 Dec 2026 — patch 35 head 0957a50e tested; the sign-off stays on 0e971fa3, again only for WT-30.** The D-206 card is not on this head (Web UI's 0365031e hasn't reached `platform/web`; the coordinator has asked Web to take it). Everything else holds: build, tests, the full regression in three engines, M-27 on four, and D-223 on the portal. Two new Low bugs, not blocking: **WT-32** (Merge asks its question before refusing locked files) and **WT-33** (keys typed at once after Ctrl K now and then land out of order). WT-28 and WT-29 still open (Low). When the D-206 card lands and passes, the sign-off moves to that head.

> **24 Nov 2026, 07:00 IST — a70d6940 tested: WT-31 verified fixed, regression clean.** The sign-off still stays on 0e971fa3 only for **WT-30**, decided as D-206 (option a); its card change (Web UI's diff) is not on `platform/web` yet. When it lands and passes, the sign-off moves to that head.

> **19 Nov 2026, 00:30 IST — patch 34 head 744be4f8 tested; the sign-off stays on 0e971fa3 for now.** Everything patch 34 claims holds except D-203 on the portal: **WT-30 (Medium)** — Save on the Sign out card promises to keep Arrange's desks and they are gone at the next sign-in. Also **WT-31 (Low)**, WebKit sign-out load still cut off now and then (the sign-out itself reaches the server every time). I move the sign-off to the patch 34 head once WT-30 is fixed or the coordinator rules on it (options in BUGS.md; I recommend (a)).

> **Updated 18 Nov 2026, 05:30 IST** — head **0e971fa3** (patches 32 and 33; signed before on 21665a3 and 95c44b01). The section below supersedes everything after it.

## Phase 1 sign-off for Web — signed off on 6efdff68 (3 Dec 2026), with the limits below
(History: 21665a3 → 95c44b01 → 0e971fa3; withdrawn 1 Dec for WT-34, which was in every head since Open session… reached the portal; restored on 4219487e; moved to 1492a5b1, 1c00a328 and 6efdff68 on 3 Dec.)
**Web Test's finding:** on `platform/web` 6efdff68 (earlier 21665a3, 95c44b01, 0e971fa3, 4219487e, 1492a5b1, 1c00a328) the Web portal does what Phase 1 asks, in Chrome, Firefox and WebKit, with marks also checked on WebKit 17.4. Every bug I raised is fixed and re-verified: **WT-01 to WT-27, M-27, LIB-1, LIB-2 — fixed and re-verified.** Open, both Low and not blocking: **WT-28** (a reload within a second of a worker crash needs a second reload; Web) and **WT-29** (wording on the page-operation card; Foundation). Results table: `RESULTS.md`, 17 Nov (and 16 Nov on 3f80768 for design and speed).

**What the sign-off rests on**
- Build from clean, 0 warnings, all tests pass, package holds only .NET / ASP.NET Core and the product's own assemblies.
- Sign-in against a real Sangam (rc.16), sessions, idle and 8-hour expiry, reload, come-back — including a worker killed or frozen while a session ends.
- One person can't reach another's files, page images or print tickets — nor, since patch 37, any file through a session file's paths or names (WT-34); hostile files are refused cleanly while others keep working.
- PDF, Word and Excel open and show the file's own content; marks land under the pointer at every zoom; save, print, close card (redaction verified at every zoom up to 21665a3, held on this head).

**What patch 33 holds back on this head (D-198, until Pdf 3.35.1):** redaction is off; signatures are shown without a verdict; every page operation asks first; Excel conditional colours are not drawn. These come back with the patched libraries in Phase 2 and must be re-tested then (Redact at a zoom included).

**Limits of this sign-off — what I did not prove**
1. **Design:** screenshots looked through for layout on 3f80768 and, for Firefox and WebKit, again on 4219487e (3 Dec); no frame-by-frame comparison with the handout. The close card is checked at phone width since 3 Dec.
2. **Touch details from patches 28 and 30:** checked on 3 Dec in Chromium's phone emulation (`touch_probe.py`): the × on a mark's card closes it and keeps the mark; a pinch in Mark zooms (raw touch events) and draws nothing. Find on a turned page: **WT-37** (wrong place, desktop too). Real devices remain Phase 2 (M-1…M-4).
3. **Old Safari:** marks, move and resize verified on WebKit 17.4 (Redact too, before the hold); lines, images, signature at a zoom are in the Phase 2 device script.
4. **Speed and load:** fine for 1 and 10 people on a 2-core sandbox; 20 people is not meaningful here.
5. **A frozen worker** delays other people's session end by up to 10 s (bounded, logged) — note in BUGS.md, not a bug.
6. **Library limits that stay** (six skipped tests, `docs/foundation/SKIPPED-TESTS.md`): header/footer and watermark on cropped or turned pages, a picture placed with a turn, Excel time-only values. These are visible to people and wait on library releases.

**Left to do**
| When | What |
|---|---|
| Phase 2, with the patched libraries | Lift the D-198 holds; re-test redaction (and Redact at a zoom on WebKit 17.4), the signature verdict, page operations without the card, Excel conditional colours |
| Web / Foundation | WT-29, WT-33 (Low); WT-35, WT-36, WT-37 (Medium, older than the sign-off; see DECISIONS-FOR-ARUN.md) |
| Phase 2, production server | 40-person load (sessions kept 30 min after a browser closes count against `MaxWorkers = 40`), V-1 to V-7, https back-channel, M-1 to M-4 incl. Safari 17/18 devices, G-12, speed at 20–40 people |
| Runbook | `dotnet workload update` once per build machine; `Workers:ControlTimeout` (10 s) is a new setting |

---

# 11 Nov 2026 text

Tested head: `platform/web` **04cdd21**. Full evidence: `RESULTS.md`; bugs: `BUGS.md`.

## 1. Where Web stands
- Build from clean, 0 warnings; 610 tests pass (3 skipped); no third-party code in the package.
- 17 of 22 bugs verified fixed (WT-01 to WT-17, WT-20); WT-21 fixed for the open tab. LIB-1 and LIB-2 fixed in the libraries.
- Passing on 04cdd21 in Chrome, Firefox and WebKit: everyday flows, real-Sangam sign-in / sign-out / back-channel / expiry (idle and 8-hour), isolation, uploads and hostile files, page-image security, Word and Excel fidelity, phone and tablet layouts, restart banner, production start-up refusals.

## 2. Must close before sign-off
| # | What | Owner | Note |
|---|---|---|---|
| WT-22 | Reload loses open tabs; their documents stay open in the worker and are not closed at session end | Web, after the coordinator picks (a) or (b) | Medium. Completes WT-21 |
| WT-19 | Excel close / cancelled open gives no memory back (690 MB and 1,378 MB held) | Foundation / library | Medium; matters for the 40-person budget in Phase 2 |
| WT-18 | Oversized Excel part / zip bomb called "damaged" instead of "too large" | Foundation / library | Low |
| WT-17 follow-ups | Decisions, not defects — see below | Coordinator / Arun | |
| Skipped tests | 3 skipped in the Reader tests (2 CropBox, 1 time-only Excel) — say why, or un-skip | Foundation | rule: every bug fixed |

**WT-17 follow-ups (D-161/D-162):**
1. **Whose number grouping?** The grid uses the server's culture, so everyone gets the server's grouping (here `1,234.50`); Indian grouping (`12,34,567.89`) needs the server set to en-IN. Options: (a) server set to en-IN in the runbook — one line, same for all; (b) follow each person's browser language — right per person, more work and a portal-only path. Recommendation: (a) for Phase 1.
2. **Stored value on touch:** the held value is hover text only; phones and tablets can't see it. Needs the Ui choice the Web chat flagged (show it when a cell is selected).
3. **General cells:** 3.14159265358979 shows as `3.141592654` (as Excel does), full value on hover — confirm this is what D-161 intends, since the build log says General keeps the full value.

## 3. Still to do by the Web Test chat in Phase 1 (on the sign-off head)
- Re-test WT-22, WT-18, WT-19 and the WT-17 follow-ups as they land.
- One final full pass on the sign-off head: clean build, all suites × 3 engines, hostile corpus, fidelity, and the design screenshots (five themes × three engines × desktop / tablet / phone) against the handout frames — the last full screenshot comparison was on 31b063e, before the phone shell.
- Confirm the tablet portrait frame (View rail hidden at 820×1180).
- Sandbox speed re-run (1 / 10 / 20 people) on the sign-off head, for a before/after against session 1.

## 4. Not Phase 1
- **Phase 2 (production server):** 40-person load, V-1 to V-7, back-channel over https with a trusted certificate, M-1 to M-4, G-12, real desktop drag, clipboard — `TEST-PLAN.md` "Phases", `STAGING-VM-ASK.md`, `MANUAL-SCRIPT.md`.
- **Waiting on the libraries (same on Windows):** Fill form, Highlight, Note, certificate signing, OCR, "As printed" (Chuvadi.Layout); Sheets built-in date format 14.
- **Legal:** Terms and Privacy still carry DRAFT lines until counsel's review (V-7 checks they are gone).
