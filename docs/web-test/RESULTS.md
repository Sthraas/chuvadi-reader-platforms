# Web portal — test results (Web Test chat)

**Session 1: 8 Nov 2026, 19:15–20:30 IST.** Tested `platform/web` @ **31b063e** (Foundation 4819d66), Release publish, gateway mode unless stated. Environment and IDs: `TEST-PLAN.md`. Bugs: `BUGS.md` (WT-xx). Screenshots: `screenshots/` (a curated set; the full 446-shot run is reproducible with `tests/web-test/shots.py`).

Summary: **build, tests, isolation, uploads, hostile files, expiry, drag-and-drop, print path and legal pages pass.** Found 13 bugs: 3 High (gateway CSP, print prints the next page, no phone shell), 3 Medium (wording and footer per D-97/D-98, two already fixed on the Web portal UI branch), 7 Low. Two library items for Arun. Not yet run: real-Sangam end-to-end, production rehearsal (TLS/HSTS/`__Host-` cookie), Mark/forms/redact/split/password flows by hand — next session.

Legend: ✅ pass · ❌ fail (bug linked) · ⚠️ pass with a note · ⏳ not run yet · 👤 needs a person / real device · 🖥 needs the staging VM.

## 1. Build from clean
| ID | Result | Evidence |
|---|---|---|
| X-B1 | ✅ | Empty `NUGET_PACKAGES`; `dotnet restore ChuvadiReader.Platforms.slnx --configfile ci/nuget.config` (5.1 s), then `dotnet build … -c Release -warnaserror --no-restore`: **0 warnings, 0 errors** (27.5 s). Without the restore step the plan's command fails with NU1301 → ⚠️ WT-12 |
| X-B2 | ✅ | `ChuvadiReader.Web` and `.Web.Tests` with `-warnaserror`: 0 warnings each (they aren't in Platforms.slnx → WT-12) |
| X-B3 | ✅ | Reader **171/171**, Hosting **48/48**, Mobile UI **15/15**, Web UI **31/31**, Web **142/142** (27 s) |
| X-B4 | ✅ | Publish (16 MB): 35 assemblies, all ours (`Chuvadi.*` 3.31.2, Docs 1.1.0, Sheets 1.1.2, Fonts 1.0.0, `ChuvadiReader.*`, `LiPicons.Blazor` 1.1.0); the rest is the shared ASP.NET Core framework. No third-party assembly. Static: Blazor's own `blazor.web.js`/`blazor.server.js`, our JS/CSS, LiPi Sans and the handout's OFL fonts (Fraunces, Instrument Serif, IBM Plex Mono) served locally — no remote URL in any CSS/JS except Microsoft doc links inside `blazor.*.js` comments/messages. Extra files that shouldn't ship → WT-11 |
| X-B5 | ✅ | 34/34 chuvadi-pdf 3.31.2 `.nupkg` SHA-256 match `PACKAGES-3.31.2.md` |

## 2. Flows (Web chat plan §1)
| ID | Result | Evidence |
|---|---|---|
| F-1 | ✅ | 12a at `/signin` (Sangam mode): "Continue with Sangam", "Download the desktop app", "Terms of use"; no ID/password field (D-63). Light/dark × 3 engines × 5 widths in `screenshots/` |
| F-2 | ⏳ | Needs the real local Sangam (next session). Authorize redirect checked: X-S2 |
| F-3 | ✅ | `flows.py` Chrome/Chromium/Firefox/WebKit: open via chooser |
| F-4 | ✅ | Paging and jump timed in `perf.py` (§6); find ⏳ by hand |
| F-5 | ⏳ | Mark → save download by hand, next session |
| F-6 | ✅ | `flows.py` 4 engines: chooser allows several files; `merged.pdf` 26,139 bytes |
| F-7, F-8 | ⏳ | Split/Bench/press, redact, password protect/remove: next session |
| F-9 | ⚠️ | Print reaches the browser in 4 engines (Chrome: dialog call; Firefox: "print dialog" message; Chromium/WebKit: link → own tab). Print PDF is **vector** (41 text operators, 0 images, `pdffonts` shows text fonts). **But "Current" prints the next page → ❌ WT-02** |
| F-10 | ⚠️ | No-print PDF (qpdf `--print=none`): Print button disabled, reason only as tooltip → WT-09. Server refusal: unit `WebPrintTests` ✅ |
| F-11, F-12, F-19 | 👤 | Clipboard per browser, external links, ⌘ on a real Mac |
| F-13, F-14, F-16 | ⏳ | Real-Sangam run, next session |
| F-15 | ✅ | `/terms`, `/privacy`, `/licence?part=cookies` 200 before sign-in, DRAFT line present; `?part=<script>…` → 200, nothing echoed |
| F-17 | ✅ | X-I1, X-I6 (separate workers; B can't fetch A's print) |
| F-18 | ❌ | Phone → WT-03. Tablet 820×1180 renders the rails (screens in `screenshots/`); to re-check against 72/72/60 px after the rebase |
| F-20 | ⏳ | Unit tests ✅ (`MaintenanceTests`, `GatewayMaintenanceTests`); browser run next session |
| F-21 | ✅ | `flows.py` 4 engines: stray drop cancelled (`dropEffect none`; Firefox reports `copy` but the drop is cancelled) |
| F-22 | ✅ | `flows.py` 4 engines: a fake PDF refused with "fake.pdf isn't a valid PDF file."; a real PDF opens. Real desktop drag 👤 |
| F-23 | ⏳ | Privacy link beside Terms exists on `platform/web-ui` ce057c9, not in this build |

## 3. Security (Web chat plan §2 and X-I)
| ID | Result | Evidence |
|---|---|---|
| S-1 | ✅ | Unit `EndpointAuthTests`; probes: `/_worker/health`, `/_worker/end` → 404 from the browser side |
| S-2 | ⏳ | `__Host-chvd` Secure needs https: production rehearsal next session |
| S-3…S-5 | ✅ unit | `SangamSignInTests` (refusals), open redirect, back-channel |
| S-6 | ✅ | `/portal/activity`: no Origin → 403; `https://evil.example` → 403; own origin → 204 |
| S-7 | ⚠️ | X-I5/X-I6 below; bidi controls kept → WT-08 |
| S-8 | ✅ | X-I1: B fetching A's `/portal/print/<ticket>` → **404**; A → 200 |
| S-9 | ✅ | Folders `workers/<key>/{home,tmp,data}` all **0700**; browser `X-Chvd-Sub`/`X-Chvd-Worker` sent to the gateway are stripped (unit); `/_worker/*` 404 |
| S-10 | ✅ | `expiry.py` (3 engines): files gone at expiry. X-I8: after everyone left, workers 0 and data root empty within ~6 min |
| S-11 | ✅ | `expiry.py` Chrome, Firefox, WebKit **8/8 each**: warning at 15–17 s (40 s idle − 25 s), "I'm still here" clears it, the warning hands over `text-13.pdf` (same size), session ends 42 s after the last activity on `/signed-out`, files gone, no page errors |
| S-12 | ✅ unit / ⏳ rehearsal | `StorageCheckTests`; refusal on a disk data root by hand next session |
| S-13 | ❌ | **Gateway mode: the Reader page carries only `frame-ancestors 'self'` → WT-01.** Every gateway page, relayed static file, 404 and error carry the full policy, `nosniff`, `SAMEORIGIN`, `no-referrer`, Permissions-Policy, COOP, CORP; no `Server` header. TLS/HSTS: rehearsal next session |
| S-15 | ✅ | `/error` anonymous (500 page, no stack trace in the body) |
| S-17 | ✅ | `/licence?part=<script>alert(1)</script>` → nothing echoed |
| S-18 | ✅ | X-I6 |
| X-I3 | ⚠️ | Circuit negotiate accepts a foreign Origin → WT-07 |
| X-I5 | ✅ (one ⚠️) | Through the real chooser: `../../../../etc/passwd.pdf` → `passwd.pdf`; `..\..\windows\win.pdf` → `win.pdf`; `CON.pdf` → `_CON.pdf`; 250/1000 chars → 120-char stem; `ok<img src=x onerror=alert(1)>.pdf` → `okimg src=x onerror=alert(1).pdf`, no script ran; tab → removed; CJK kept; `.pdf` → refused "pdf: this kind of file can't be opened here."; no file outside the person's folder; U+202E kept → WT-08 |
| X-I6 | ✅ | Each refused cleanly with one message, no worker crash, the other person's next-page stayed **69–99 ms** throughout: `fake.pdf` "isn't a valid PDF file."; `pdf-as-docx.docx` "isn't a valid DOCX file."; `docx-as-pdf.pdf` refused; `empty.pdf` "is empty."; truncated / random / 200k-nested / page-loop / 1 GB Flate bomb → "Could not open this document…" (raw text → WT-10); 2 GB zip bombs (DOCX, XLSX) → refused, worker survived; `over-limit.pdf` (210 MB) → "larger than the 200 MB limit" in **0.1 s** (size checked before upload), others unaffected (73–120 ms). User-password PDF → "needs a password" (known gap, BUGS library section) |
| X-I7 | ✅ | `find / -xdev -newer <portal start>`: nothing written by the portal outside `/dev/shm/chvd-*`; no Data Protection key files anywhere |

## 4. Sangam failure cases (§3 and X-S)
| ID | Result | Evidence |
|---|---|---|
| X-S2 | ✅ | `/signin/sangam` → 302 to authorize with `response_type=code`, `client_id`, `redirect_uri …/signin-sangam`, `scope=openid profile email org.current`, `state`, `nonce`, `code_challenge` + `S256`; flow cookie `chvd.oidc.<state>`; no secret in the URL |
| G-1 | ⚠️ | Cold portal, Sangam down: **503 in 167 ms** with "Sangam can't be reached right now." ✅. Warm portal (discovery cached): 302 straight to the dead Sangam, so the browser shows its own "can't connect" page → option O-2 |
| G-4 | ✅ unit | filter covers it; stub `--bad-json`/`--wrong-issuer` by hand next session |
| G-9 | ⚠️ | Slow Sangam (200 s): the person waits **60.05 s**, then the 503 message ✅; `/terms` (56 ms) and `/signin` (30 ms) unaffected meanwhile ✅. 60 s is long → option O-1 |
| G-2, G-3, G-5…G-8, G-10, G-11 | ✅ unit / ⏳ | Real-Sangam session next |
| G-12 | 👤 | Needs a Sangam test person in two organisations |

## 5. Design fidelity
| ID | Result | Evidence |
|---|---|---|
| X-D1 12a | ✅ | Side by side with the handout at 1280×720: same split layout, brand, headline, card; ID/password fields and "Forgot?" gone (D-63); promises 1 and 3 per D-31. Pitch still "encrypted at rest" → WT-05 |
| X-D1 12b | ⚠️ | Account menu: name, Sangam ID line, "Get the desktop app", "Sign out" ✅; Storage / My files / Shared gone (scope) ✅; "Account settings" hidden (URL not configured) ✅; Terms · Privacy footer missing → WT-06. The handout frame shows the left bar collapsed; the build opens expanded with "Collapse" (shared Ui default — noted, not a Web bug) |
| X-D2 | ✅ | Desktop: Home + Read/Mark/Arrange/Protect in light, dark, palm, indigo, contrast — themes switch every surface, no unthemed panels seen; 3 engines (446 shots) |
| X-D3 | ❌ | Phone: no phone shell → WT-03 (Chromium, WebKit, Firefox) |
| X-D4 | ❌ | Status bar "encrypted at rest" → WT-04 |
| — | ⚠️ | Home on the portal shows a "Storage map" (Finance, Legal… "0 docs · 0 B") and "Your shelves are empty — open the Library". With no server storage (D-31 scope) these read as storage features. Question for the coordinator (Q-3) |

## 6. Load and speed (sandbox: 2 vCPU, 8 GB; server **and** all browsers on the same 2 cores)
`perf.py`, Chromium, `text-13.pdf`, gateway mode, each person a fresh worker. Medians (p90 / max) in **ms**.

| People | ttfb | first frame (FCP) | ready | first page | jump to p10 | next page | workers | per worker |
|---|---|---|---|---|---|---|---|---|
| 1 (cold, ×5) | 16–48 (one 1,456) | 292–352 | 375–439 | — | — | — | 1 each | ~135 MB idle |
| 1 | 778 | 1,316 | 1,736 | **375** | 832 | **267** | — | 179 MB |
| 10 | 4,800 (5,598) | 7,866 (9,212) | 8,298 (9,333) | 4,602 (6,127) | 2,852 (3,833) | 498 (1,575) | 10 | 161 MB |
| 20 | 10,426 (12,694) | 16,236 (20,116) | 16,578 (20,496) | 11,532 (16,060) | 5,410 (7,285) | 368 (2,067) | 20 | 162 MB |
| 1, 500-page text | 700 | 1,252 | 1,632 | **664** | 919 | 353 | — | 207 MB |
| 1, 91 MB 40-page scan | 23 | — | 360 | **1,247** | 826 | 231 | — | **497 MB** peak |

- **All 10 and 20 succeeded**, no errors. Gateway 185–204 MB under load; returns to ~210 MB idle; 299 open handles after this session (baseline for V-1).
- The 10/20-person times are dominated by this sandbox: 20 workers starting **and** 20 headless browser contexts on 2 cores (load average > 10). One person alone: first page 375 ms, next page 267 ms. These are not production numbers.
- **40 people:** not run here — 40 × ~165 MB workers (6.6 GB) plus 40 browser contexts exceed 8 GB. On the 16 GB VM the workers fit (≈ 6.8 GB with the gateway, leaving ~9 GB for documents and the OS). → 🖥 V-1.
- ReadyToRun publish (test only): ready 356–458 ms vs 375–439 ms JIT — no measurable gain, so not proposed.
- Memory per person: **~135 MB idle worker, ~165–180 MB after a typical 13-page session, ~500 MB with a 91 MB scan** (cap 1,536 MB).

## Still needs a person or the VM
- 👤 **M-1** Edge on Windows 11 · **M-2** Safari on a Mac (⌘ keys, print tab, image copy, 12a light/dark) · **M-3** Safari on iPhone and iPad · **M-4** Chrome on Android — the 12-step sequence in `docs/web/TEST-PLAN.md` §5a, after WT-03 is fixed.
- 👤 A real desktop drag of one and several files (F-21/F-22), clipboard image permission (F-11), G-12 (two-organisation Sangam person).
- 🖥 **V-1** 2-hour soak at 40 people · **V-2** real Let's Encrypt and forced renewal · **V-3** large documents at the limits with 20 others running · **V-4** fuzz corpus (this session's hostile set is a start: `tests/web-test/make_corpus.py`) · **V-5** log review · **V-6** restart with banner under load · **V-7** no DRAFT lines before go-live.

## Observations (not bugs yet)
- **OBS-1 Firefox automation:** in 2 of 15 Firefox page loads during the long screenshot run, Playwright's `load` event didn't fire within 30 s with **no pending request**; 9/9 isolated retries loaded in 151–1,181 ms. Looks like an automation quirk; check on real Firefox in a manual run.
- `/error` answers 500 when opened directly (by design: it is the error page).

## Re-verification log
| When | What | Result |
|---|---|---|
| 8 Nov 20:45 | Branch heads after the coordinator's 20:40 decisions | `platform/web` still 31b063e (not rebased; lacks Foundation 584bbf2) → nothing to re-test in a running build yet. Source check of Foundation **63f37b1**, which the rebase will bring: status bar "processed on the server · kept in memory only · only you can see it" (WT-04); 12a pitch "…kept in memory only…" (WT-05, D-103 in 9fbed93); `PortalLegalLinks` in `AccountMenu.razor` (WT-06); `PhoneShell` wired in `MainLayout.razor` (WT-03). WT-02 not yet changed (`Reader.razor` still passes 1-based `CurPage` to `PrintCard`) — expected, it goes into the combined patch. All four to be re-run in browsers (3 engines, phone/tablet/desktop) once the Web chat rebases |

## Session 2 — 9 Nov 2026, 01:30–02:20 IST
### Remaining cases from session 1 (build 31b063e, then regression on 1b32ad8)
| ID | Result | Evidence |
|---|---|---|
| F-2, F-13, F-14, F-16, S-5, G-2…G-8 (real Sangam) | ✅ | Local Sangam **v1.0.0-rc.16 (d43a5ff)**, exported with `git archive`, read-only, PostgreSQL 16, Development; portal gateway mode. `sangam_signin.py` **13/13 in Chrome, Firefox, WebKit** on 31b063e and again on **1b32ad8**: 12a → Continue with Sangam → Sangam sign-in → back signed in; Reader shows the Sangam name; account menu name + Sangam ID; cookie HttpOnly + SameSite=Lax; no flow cookie left; sign-out → `/signed-out`; the other open tab ended too; asked to sign in again; second sign-in; **back-channel logout from Sangam ends the open tab**. One WebKit run in five raced on sign-out (test script → WT-14) |
| X-S5 (8 h absolute) | ✅ | 1b32ad8, real Sangam, `Sangam__AbsoluteSessionLifetime=00:01:30`, warning 30 s, check 2 s; person kept active (12 page turns, one every ~5 s): warning "Your session is about to end — A session lasts at most 8 hours, so this one ends in less than a minute…" ~30 s before the end; ended on `/signed-out` ~95 s after sign-in (90 s + 5 s polling) despite activity (`screenshots/v2-absolute-warning.png`) |
| S-2, S-13 TLS (production rehearsal) | ✅ | `ASPNETCORE_ENVIRONMENT=Production`, gateway, tmpfs data root, self-signed PEM, real Sangam (second client `https://localhost:8443/`): starts; `sangam_signin.py --insecure` 13/14 — cookie **`__Host-chvd` + Secure** ✅; HSTS `max-age=31536000; includeSubDomains` ✅; full CSP ✅; `http://…:8080` → **307** to https ✅; **TLS 1.0/1.1 refused, 1.2/1.3 accepted** ✅; `X-Dev-User` ignored (302 to sign-in) ✅. Back-channel over https ✗ only because Sangam's own certificate check rejects a self-signed portal certificate (its callback, not the system store) → 🖥 V-2 with Let's Encrypt. Production accepted an `http://` Sangam address → **WT-15** |
| F-5 Mark | ✅ | Firefox: Rectangle drawn, "Save as new PDF" → `text-3-edited.pdf`; the shape is in the file (form XObject `/CvStamp0`, rendered and seen). Highlight, Note, Fill form are "Coming soon" — same as the desktop app (library-gated), not portal bugs. In Chromium with the Development header the download got 404: Playwright doesn't send the injected header on Chromium's download request; **with a real Sangam cookie Chromium downloads it (200)** — harness only |
| F-7 Split | ✅ | Document ▾ Split → "Use current" → "Split to folder": **13 files `text-13_p01…p13.pdf` in 0.6 s** as 13 separate downloads → option O-3 / WT-16 |
| F-8 Redact | ✅ | Protect → Redact box over "Line 1:" → "Save redacted copy" → `text-3-redacted.pdf`: "Line 1:" gone from `pdftotext` **and from the raw content stream** (true removal, not a cover-up); a line the box touched went too |
| F-8 Password | ✅ | Protect → Password → set → `text-3-protected.pdf`; `qpdf --requires-password` → needs a password |
| Forms | ⏳ | "Fill form" is "Coming soon" in the shared Ui (library-gated); nothing for the portal to test yet |
| — | ℹ️ | Protect shows "Sign with certificate — Waiting on the PDF library — certificate signing fails in chuvadi-pdf 3.30.1" (disabled; D-27 keeps it off on the portal anyway) |

### Re-verification on `platform/web` @ **1b32ad8** (Foundation 839d39d)
Clean cache, documented restore, `-warnaserror`: shared solution 0 warnings — Reader **187**, Hosting **59**, Mobile UI **16**, Web UI **33**; Web and Web.Tests 0 warnings, Web **154/154**; publish 0 non-own assemblies; `check-package.sh` PASS. Browser checks: `tests/web-test/verify_fixes.py` (Chromium, Firefox, WebKit).

| Bug | Result |
|---|---|
| WT-01 CSP | ✅ Reader page in gateway mode: full policy + Blazor's `frame-ancestors` |
| WT-02 print page | ✅ Current on p1 → "Page 1 of 13" (1 page); on p5 → "Page 5 of 13" (Chromium, Firefox; WebKit hands print over as a link, so the server-side check is the same code); Measure card "page 5" on p5 |
| WT-03 phone shell | ✅ top bar with tab + page count, full-width page (366/390 px), bottom bar Read/Mark/Arrange/Protect, Home bottom bar Home/Library/Tabs/Settings — 3 engines (`screenshots/v2-phone-*.png`) |
| WT-04 status bar | ✅ "processed on the server · kept in memory only · only you can see it", 3 engines |
| WT-05 12a pitch | ✅ "kept in memory only", no "encrypted at rest"; Privacy link present (F-23 ✅), 3 engines |
| WT-06 account footer | ✅ "Terms of use · Privacy", 3 engines |
| WT-07 circuit Origin | ✅ foreign Origin → 403, own → 200 |
| WT-08 bidi names | ✅ U+202E removed, 3 engines |
| WT-09 no-print reason | ✅ "This file's permissions don't allow printing." in the card body, 3 engines |
| WT-10 wording | ⚠️ damaged file → "This PDF is damaged" ✅, "Upload" ✅; **Arrange still says "Fetch…"** (addendum) |
| WT-11 package | ✅ |
| WT-12 build/CI | ✅ |
| O-1 Sangam slow | ✅ 503 + message in **2.1 s** (the 2 s probe answers first; 10 s call limit behind it) |
| O-2 Sangam down, warm | ✅ 503 + message in 5 ms once the 30 s cached "up" result expires; back to 302 when Sangam returns. Within those 30 s a person can still be sent to a dead Sangam (as decided) |
| Q-3 Home wording | ⏳ unchanged (pending the Web portal UI's confirmation) |
| Regression | ✅ `flows.py` 9/9 × Chrome, Firefox, WebKit; `sangam_signin.py` 13/13 × 3; hostile-file suite: see below |

**Hostile-file regression on 1b32ad8** (`sec_browser.py`, Chrome): 19/21. All hostile names contained as before (`passwd.pdf`, `win.pdf`, `_CON.pdf`, 120-char stems, HTML stripped, U+202E removed, CJK kept); no script ran; every damaged/hostile document refused with one message, worker survived, the other person paged at 67–99 ms. Messages are now plain: damaged PDF → "…Chuvadi can try to rebuild it as a new copy." with "Try to repair (new copy)" and "Details"; zip bombs → "This Word document / Excel workbook is too large to open: its contents unpack to more than 2,048 MB. It may be damaged." The 2 fails are the known harness artefact (Playwright pushing 210 MB through the one shared browser); re-checked with separate browsers: refusal in 0.1 s, the other person 83–167 ms ✅.

**New in 1b32ad8 — password-protected PDFs open** (was a known gap): "This PDF is password-protected · Enter its password to view it here. The password stays in memory for this tab only." Wrong password → "That password doesn't open this file."; right password → page 1 drawn; the password never appears in the page HTML — ✅ Chromium, Firefox, WebKit.

## Re-verification on `platform/web` @ **d180f2e** (9 Nov 03:20–03:50 IST)
Rebased head: 3548bdd (= the 1b32ad8 fixes, rebased) + d180f2e (WT-14, WT-15).

- **Build from clean** (empty cache, documented restore, `-warnaserror`): shared solution 0 warnings — Reader **191**, Hosting **59**, Mobile UI **16**, Web UI **33**; Web + Web.Tests 0 warnings, Web **156/156**; publish: 0 third-party assemblies, `check-package.sh` PASS.
- **Browser checks** (`verify_fixes.py`, Chromium/Firefox/WebKit): WT-02 (print p1/p5 in Chromium and Firefox; Measure card "page 5" in all three), WT-03 (phone shell, all three), WT-04, WT-06, WT-08, WT-09, WT-10 failed-open screen — ✅. Arrange "Fetch…" (WT-10 addendum) and Q-3 still open, as expected (not in Web yet).
- **Curl checks:** WT-01 full CSP on the gateway Reader page ✅; WT-07 foreign Origin 403 / own 200 ✅.
- **WT-15:** Production + `http://` Sangam → refuses to start with "Sangam:Authority must be an https address outside Development." (the process exits on an unhandled options-validation exception, exit 134 — the message is clear; a tidier one-line refusal like the other start-up checks would be nicer, not a bug); Production + https → starts ✅.
- **WT-14:** `sangam_signin.py` (real Sangam rc.16) WebKit **13/13 × 5 runs**, Chrome 13/13, Firefox 13/13 (one Firefox run printed 12 lines; re-run 13/13).
- **WT-13:** `load.py` 5 people: output folder created, results in ms, no errors (print median 834 ms on this 2-vCPU sandbox), peak 179 MB per worker.
- **Regression:** `flows.py` 9/9 × Chrome, Firefox, WebKit.

## Re-verification on `platform/web` @ **c38bd80** (9 Nov 06:05–07:00 IST)
Rebased on Foundation's latest: WT-10 Arrange wording, Q-3 wording, Chuvadi.Docs **2.0.0**, Chuvadi.Sheets **2.0.2**, Chuvadi.Zip **1.0.0** (WT-16).

- **Build from clean:** shared solution 0 warnings — Reader **199**, Hosting **59**, Mobile UI **16**, Web UI **39**; Web + Web.Tests 0 warnings, Web **164/164**; `check-package.sh` PASS; no third-party assemblies. New packages' SHA-256 match `PACKAGES-DOCS-SHEETS-2.md` / `PACKAGES-ZIP-1.0.0.md`.
- **WT-10** ✅ no "Fetch" on the failed-open screen or in Arrange (3 engines). **Q-3** ✅ Home: "FILES IN THIS SESSION", "Nothing shelved this session — open the Library" (3 engines).
- **WT-14** ✅ WebKit 13/13 × 3, Chrome 13/13, Firefox 13/13 (real Sangam rc.16). **WT-15** ✅ refuses `http://` Sangam in Production.
- **WT-16** ✅ Split to folder (13 pages) → one `text-13.zip` in Chromium, Firefox and WebKit (Chromium/WebKit with a real Sangam cookie — see note), zip intact, 13 entries `text-13_p01…p13.pdf`, each the right single page; a one-file Mark save stays `text-3-edited.pdf`.
- **Regression:** `verify_fixes.py` — WT-02 (Chromium, Firefox), WT-03, WT-04, WT-06, WT-08, WT-09 ✅ in 3 engines.

### Word and Excel data fidelity (Docs 2.0.0, Sheets 2.0.2)
Corpus `tests/web-test/make_fidelity.py`: 14 text tokens built to catch normalisation (double/leading/trailing spaces, mIxEd case, misspellings kept as written, Tamil, Hindi, `<>&"'`, `00123`, a 20-digit string, accents, a tab) + 9 formatted numbers + a formula. Each file made by python-docx/openpyxl **and** re-saved by LibreOffice. Checked from the page DOM (`textContent`, which keeps every space) — Word runs render with `white-space: pre-wrap`, grid cells with `pre`.

| File | Result |
|---|---|
| fid.docx (python-docx) | ✅ **14/14 exact**, every space, case, misspelling and script as in the file |
| fid-lo.docx (LibreOffice) | ✅ 14/14 — LibreOffice stores the two leading spaces as their own run (`<w:t xml:space="preserve">  </w:t>`); the portal draws that run, nothing lost |
| fid.xlsx (openpyxl, absolute part paths) | ✅ opens (LIB-2 fixed in 2.0.2); text cells **14/14 exact**; General number 3.14159265358979 exact; formatted numbers ❌ **WT-17**; uncached formula blank (never recalculated — as designed) |
| fid-lo.xlsx (LibreOffice) | Same as above; the formula's cached result **2** shown |
| doc.docx, sheet.xlsx, sheet-libreoffice.xlsx (session-1 files) | ✅ open; sheet.xlsx no longer refused |
| zip-bomb.docx / .xlsx | ✅ refused: "…its contents unpack to more than 2,048 MB" |

"As printed" (xlsx) is disabled — waits on Chuvadi.Layout (D-08), as expected.

**Harness note:** with the Development header (`X-Dev-User`, injected by Playwright) Chromium and WebKit don't send the header on a download request, so the person's worker refuses the link (404). With a real Sangam cookie every engine downloads. Firefox carries the header. Not a portal bug; recorded so nobody re-reports it.

## 10 Nov 2026
- **LIB-1** ✅ on `platform/web` **002bf02** (chuvadi-pdf **3.32.0**, Firefox): AES-256 PDFs written by pypdf with an unsigned `/P` (4294965240, 4294967292) open; the user-password one after "open-me"; the no-print permission is read correctly from the unsigned value (Print card: "This file's permissions don't allow printing.").
- Wrote `STAGING-VM-ASK.md` (V-1…V-7, 40-person load) and `MANUAL-SCRIPT.md` (M-1…M-4, G-12).
- Waiting for the Web head with Web portal UI ce805d1 + Foundation f88f9ef for WT-17, WT-03…WT-06 and the regression (incl. large Excel uploads, limits, cancel).

### Large Excel uploads — baseline on 002bf02 (Sheets 2.0.2, `ForUntrustedInput`: 256 MB/part, 1 GB total, 500:1, 20,000 entries, 1,048,576 rows), Firefox
Files from `tests/web-test/make_large_xlsx.py`.

| File | Result |
|---|---|
| big-100k.xlsx (100,000 rows × 6) | grid in **2,576 ms** |
| rows-1048576.xlsx (Excel's maximum rows) | grid in **3,245 ms**, worker ~586 MB |
| rows-1048577.xlsx (one row over) | refused in 1.9 s: "This Excel workbook is too large to open: it goes beyond what Chuvadi allows. It may be damaged." ✅ |
| entries-20001.xlsx | refused in 0.6 s, same plain sentence ✅ |
| ratio-600.xlsx (300 MB part) | refused in 0.3 s — but with **raw library text**: "Couldn't open this workbook: Decompressed size limit of 268435456 bytes exceeded for package part 'xl/worksheets/sheet1.xml' (declared 314573011)." ⚠️ |
| zip-bomb.xlsx (2 GB part) | refused in 0.6 s, the same raw text ⚠️ (on c38bd80 the same file got the plain "unpacks to more than 2,048 MB" sentence) |
| cancel-1m-x12.xlsx (565 MB part) | refused, raw text ⚠️ (`screenshots/v4-xlsx-part-limit-raw-text.png`) |
| **Cancel**: cancel-4x1m.xlsx (89 MB, 4 × 139 MB parts, within limits) | "Stop" shown at 12.3 s; opening ended **187 ms** after the click; no grid; the person carries on ✅ |

To re-run on the f88f9ef head (Sheets 2.0.4); the raw part-limit text becomes a bug if it is still there.

## Re-verification on `platform/web` @ **d183ea8** (10 Nov, 07:30–08:40 IST)
Foundation **f88f9ef** + Web portal UI **ce805d1**: chuvadi-pdf 3.32.0, Sheets **2.0.4**, pages off the Ui thread, memory relief.

- **Build from clean:** shared solution 0 warnings — Reader **233**, Hosting **77**, Mobile UI **16**, Web UI **41**; Web + Web.Tests 0 warnings, Web **166/166**; `check-package.sh` PASS; no third-party assemblies; Sheets 2.0.4 SHA-256 matches `PACKAGES-SHEETS-2.0.4.md`.
- **WT-03, WT-04, WT-06** ✅ 3 engines (WT-05 unchanged since its verification). Regression in the same run ✅: WT-02 (Chromium, Firefox), WT-08, WT-09, WT-10, Q-3, 3 engines.
- **LIB-1** ✅ still (unsigned `/P` files open; no-print honoured).
- **WT-17** ❌ still open — formats not applied (`fid.xlsx`, `fid-lo.xlsx`: 17/23, the six formatted numbers wrong as before). Word fidelity unchanged ✅ (`fid.docx` 14/14 exact).
- **Regression:** `flows.py` **10/10** × Chrome, Firefox, WebKit; the Web chat's `office_limits.py` **6/6** × Chrome, WebKit.

### Large Excel uploads, limits and Cancel (Sheets 2.0.4, Firefox and Chromium)
| File | Firefox | Chromium |
|---|---|---|
| big-100k.xlsx | grid 2,798 ms | grid 2,913 ms |
| rows-1048576.xlsx (max rows) | grid 4,305 ms | grid 3,498 ms |
| rows-1048577.xlsx | refused 2.0 s "too large to open…" ✅ | refused 2.1 s ✅ |
| entries-20001.xlsx | refused 0.4 s "too large…" ✅ | refused 0.3 s ✅ |
| ratio-600.xlsx (300 MB part) | refused 0.3 s — "damaged or isn't an Excel workbook" → **WT-18** | same |
| zip-bomb.xlsx (2 GB part) | refused 0.3 s — same wording → WT-18 | same |
| **Cancel** cancel-4x1m.xlsx (89 MB, within limits) | Stop at 12.8 s (upload time on this sandbox), opening ended **181 ms** after the click ✅ | Stop at 0.9 s, ended **40 ms** after ✅ |
After Cancel the person carries on; the next large sheet opens in the same worker. Raw library text from 002bf02 is gone ✅.

### Memory given back after close → WT-19
PDF heavy close ✅ (1,468 → 359 MB within 2 s). Excel close and cancelled Excel open ✗ (memory kept; details in BUGS WT-19).

## Security pass — page images by address (D-158), `platform/web` @ **78f7628** (10 Nov, 15:30–17:30 IST)
Build from clean: shared solution 0 warnings — Reader **247**, Hosting **82**, Mobile UI **16**, Web UI **41**; Web + Web.Tests 0 warnings, Web **171/171**; `check-package.sh` PASS.

`tests/web-test/page_image_sec.py` (gateway, Development sign-in) — **19/19 in Chromium, Firefox and WebKit**:
| Check | Result |
|---|---|
| Pages drawn as images are `/_chvd/pages/<32 hex>.png`; no `data:` images left | ✅ |
| Owner: 200 `image/png`; `Cache-Control` = `no-store, private` (both directives; order differs from the code, same meaning); `nosniff`; `Cross-Origin-Resource-Policy: same-origin`; no `Access-Control-*` | ✅ |
| Referrer: image requests carry no `Referer`; the page sends `Referrer-Policy: no-referrer` | ✅ |
| Another signed-in person → 404; signed-out (Development) → 404 | ✅ (Sangam mode: ❌ 302 → **WT-20**) |
| Owner's token with `Sec-Fetch-Site: cross-site` / `same-site`, a foreign `Origin`, `Origin: null` → 404; same-origin marks → 200 | ✅ |
| CORS preflight (`OPTIONS`, foreign Origin) → 405, no `Access-Control-Allow-*` | ✅ |
| Malformed: upper-case hex, 31/33 chars, `.PNG`, `.png.png`, no extension, `.jpg`, `../`, `%2e%2e`, `%2f`, `%5c`, all-zero, non-hex → 404; `%00` → 400 (Kestrel); never 5xx. Note: `<token>.png/` and `<token>.png?x=1` reach the owner's own image (harmless — owner check still applies) | ✅ |
| Tokens: 16 sampled, 128-bit lower-case hex, all distinct, one-bits 50.4 %, no shared 3-character prefix | ✅ |
| Closed document → every token 404 right after the tab closes | ✅ |

With **real Sangam rc.16** (gateway, short idle): owner with cookie 200; **the first sign-in's token under the same person's second sign-in → 404** ✅; the second sign-in's token 200; fetching the image every 2 s **does not** keep the session alive (ended at 40 s) ✅; expired session with its old cookie → **302** (WT-20); after back-channel sign-out → 302 with the token in `returnUrl` (WT-20). After session end the image is still held in the worker's memory (WT-21).
**Logs:** at the shipped levels (`Microsoft.AspNetCore: Warning`) no token appears in the gateway or worker logs ✅. (At `Information`, which my test portals use, ASP.NET's request lines include the path — an operator choice; keep production at Warning.)
**Pixel identity** (`page_image_pixels.py`, old build d183ea8 inline `data:` images vs new endpoint): `large-6.pdf` (6 large-format pages, 2708×2708 px) — **PNG bytes identical** on every page, Chromium and Firefox ✅. (The 5000×5000-image PDF is drawn as a vector page in both builds, so it doesn't use the endpoint.)
**Regression:** the Web chat's `page_images.py` 6/6 × Chrome, Firefox, WebKit; `flows.py` 10/10 × 3; `office_limits.py` 6/6 × Chrome, WebKit; `sangam_signin.py` 13/13 × 3; `verify_fixes.py` all green (WT-02 … WT-10, Q-3).

## Re-verification on `platform/web` @ **6be3c17** and **04cdd21** (10 Nov, 20:40 – 11 Nov 00:10 IST)
04cdd21 = WT-20/WT-21 fixes + Foundation patch 24 (Excel number formats D-161/D-162, CropBox D-160).

- **Build from clean (04cdd21):** shared solution 0 warnings — Reader **292** (+3 skipped: two `CropBoxTests`, one `XlsxDisplayTests` time-only — reason to be confirmed), Hosting **89**, Mobile UI **16**, Web UI **41**; Web + Web.Tests 0 warnings, Web **172/172**; `check-package.sh` PASS; no third-party assemblies.
- **WT-20** ✅ (Sangam mode, real Sangam rc.16): no cookie → 404; bogus cookie → 404; expired session's old cookie → 404 (and again 5 s later); after back-channel sign-out → 404, no `Location`. `/` still redirects to sign-in. Fetching an image every 2 s still doesn't keep a session alive (ended at 38 s of a 40 s limit).
- **WT-21** ✅ for the open tab: expiry (Development) — tokens 200 → 404 at once, worker 396 → 245 MB (3 of 3 Firefox runs; Chromium and WebKit too); Sign out (real Sangam, Chromium and Firefox) — token 404, worker 387 → 140 MB within 3 s. ❌ after a page reload → **WT-22**.
- **WT-17** ✅: `fid.xlsx` / `fid-lo.xlsx` 22/23 as Excel shows them — `12.50%`, `1,234.50`, `₹1,234.50`, `09-11-2026`, `007`, `1.00E-07`; hover text holds the stored value (`0.125`, `1234.5`, `46335`, `7`, `1E-07`); Chromium, Firefox, WebKit (`screenshots/v5-xlsx-formats-applied.png`). The 23rd: a **General** cell holding 3.14159265358979 shows `3.141592654` (what Excel's General shows) with the full value in the hover — data intact, but the Web build log says General cells keep the full value; to confirm against D-161. Text cells still 14/14 exact; Word 14/14 (LibreOffice's leading-space run still drawn).
- **WT-18, WT-19** unchanged (with Foundation / the library).
- **Finished from session 1:** **F-20** restart banner ✅ 3 engines — shown 11–13 s after the notice file is written ("The portal restarts for an update at 00:26 (in about 44 minutes). Download anything you want to keep…"), a later arrival sees it, gone 11–12 s after the file is removed. **S-12** ✅ Production with a disk data root refuses: "The portal won't start: Portal:DataRoot (/tmp/diskroot) is on ext4 mounted at /; working copies must be in RAM (tmpfs) — D-28." **F-4 Find** ✅ 3 engines (a phrase on page 7 → page 7). **F-18 tablet** ✅ rails 72 / 72 / 60 px at 1180×820 (Chromium, WebKit), no sideways scroll; at 820×1180 the View rail is not shown (left 72, Tools 72) — to confirm against the tablet frame.
- **Regression (04cdd21):** `flows.py` 10/10, `page_images.py` 7/7, `sangam_signin.py` 13/13, `expiry.py` 10/10 — each in Chrome, Firefox, WebKit; `office_limits.py` 6/6 Chrome, WebKit; my `page_image_sec.py` 19/19 × 3; `verify_fixes.py` all green × 3.
- **Note (Development only):** with Development sign-in, the account menu's "Sign out" goes to `/signout`, which answers 404 (the route exists only with Sangam). Not a production path; sign-out tests need Sangam.

## 15–16 Nov 2026 — M-27, and `platform/web` @ **21ac80d** (patch 26) and **4803bfa** (D-181)
**M-27 (urgent, for the coordinator):** not reproducible in Chromium 153, Firefox 155, WebKit 26.6 (≤ 0.9 px on screen, ≤ 0.4 % of the page in the saved PDF, at Fit / 54 / 100 / 150 %, unrotated and /Rotate 90, Rectangle and Text). **Reproduced on WebKit 17.4** with the same portal; cause confirmed (CSS `zoom` + `getBoundingClientRect`, unzoomed on WebKit ≤ 18.4). Numbers and cause: `BUGS.md` "M-27 on Web"; raw rows: `evidence/m27/`.

**21ac80d — build from clean:** shared solution 0 warnings — Reader **374** (+6 skipped; names to list on the next head), Hosting **91**, Mobile UI **16**, Web UI **41**; Web + Web.Tests 0 warnings, Web **178/178**; `check-package.sh` PASS; no third-party assemblies.
- **WT-22** ✅ (`tests/web-test/reload_tabs.py`, **11/11 in Chromium, Firefox, WebKit**): reload → both tabs back and the document drawn; new page-image addresses, the old ones 404; a second browser tab of the same person shows the same tabs; another person sees none; closed tabs stay closed; after two reloads and expiry — images 404, memory back (741 → 248 MB; 1,080 → 248 MB), a new sign-in starts with no tabs. Unsaved marks are not kept across a reload (stated in the Web build log) → D-181.
- **WT-21** ✅ complete: real Sangam, reload then Sign out (Chromium, WebKit) — token 404 at 4 s, worker 374 → 145 MB within 24 s.
- **Regression (21ac80d):** `flows.py` 10/10, `page_images.py` 7/7, `reload.py` 11/11, `sangam_signin.py` **18/18** — each × Chrome, Firefox, WebKit.
- **Capacity note for Phase 2:** by design (D-174) a person who closes the browser without signing out keeps their worker and files until the session ends (30 min idle), no longer 2–3 min. With `MaxWorkers = 40` this counts against the 40; I hit the cap in my own runs (each test run is a new person). To size in Phase 2.

**4803bfa — "Leave site?" (D-181)** (`tests/web-test/leave_prompt.py` + the Web chat's `leave_guard.py`):
- No marks → reload asks nothing ✅; unsaved mark → the browser's question on reload ✅; Cancel keeps the mark ✅; Leave reloads and the tab is back ✅ — Chromium, Firefox, WebKit. `leave_guard.py` 7/7 Chrome, 6/6 Firefox, 7/7 WebKit; `comeback.py` 5/5 × 3 (with its short limits).
- **Save (Ctrl S)** ✅: "Saved to text-3.pdf", the file downloads, no question on reload, and the mark is in the document after the reload.
- After **Save as new PDF** the question still comes — stated limit (the marks are not in this document), noted.
- Unsaved marks on a tab that isn't showing → no question, mark lost → **WT-23**.

## 16 Nov 2026 — `platform/web` @ **eab426b** (Foundation patch 27: M-27 fix; pinned SDK and workload set)
- **Build from clean:** needs `dotnet workload update` once per machine now (`global.json` pins SDK and workload set 10.0.403, roll-forward off; without it MSB4242) — then 0 warnings; Reader **374** (+6 skipped — library items PDF-L1, PDF-L2, PDF-L6, PDF-L7, PDF-L8, SH-L1; Foundation is writing the reason for each), Hosting **97**, Mobile UI **16**, Web UI **41**; Web **181/181**; `check-package.sh` PASS; no third-party assemblies.
- **M-27** ✅ fixed — `mark_position.py`: Chromium 16/16, WebKit 26.6 16/16, Firefox 14/16 (two `goto` time-outs, OBS-1), **WebKit 17.4 16/16**; worst 0.9 px on screen, 0.4 % of the page in the saved PDF. `zoom_tools.py` (move, resize, Redact box at a zoom) 5/5 on all four. `mark_zoom.py` 4/4 × 3. Table in BUGS.md.
- **Leave site (D-181)** ✅ `leave_prompt.py` 4/4 real checks × Chromium, Firefox, WebKit (the question after Save as new PDF is the stated limit); `leave_guard.py` 7/7 Chrome, 6/6 Firefox, 7/7 WebKit.
- **WT-22 / WT-21** ✅ `reload_tabs.py` 11/11 × 3.
- **WT-19** ✅ fixed (first measured since 04cdd21; Chromium): rows-1048576.xlsx open 1,054 MB → 155 MB 2 s after close (flat to 30 s); cancelled open of cancel-4x1m.xlsx peak 1,556 MB → 147 MB.
- **WT-18** ✗ unchanged: ratio-600.xlsx and zip-bomb.xlsx refused in 0.3–0.8 s with "damaged or isn't an Excel workbook"; rows-1048577 and entries-20001 say "too large".
- **Regression:** `flows.py` 10/10, `page_images.py` 7/7, `reload.py` 11/11, `sangam_signin.py` 18/18, `expiry.py` 12/12 — each × Chrome, Firefox, WebKit; `office_limits.py` 6/6 Chrome, WebKit; `comeback.py` 5/5.
- **OBS-2:** once, one portal instance stopped ending sessions — reproduced and explained on a0a2f7c as **WT-24** (below).

## 16 Nov 2026 — `platform/web` @ **a0a2f7c** (Foundation patch 28)
- **Build from clean:** 0 warnings; Reader **382** (+6 skipped), Hosting **100**, Mobile UI **16**, Web UI **41**; Web **181/181**; `check-package.sh` PASS.
- **M-27** ✅ `mark_position.py`: Chromium 16/16, WebKit 26.6 16/16, **WebKit 17.4 16/16**, Firefox 15/16 (one `goto` time-out); worst 0.9 px on screen, 0.4 % of the page saved. `zoom_tools.py` (move, resize, Redact box) 5/5 on all four. Web's `mark_zoom.py` (now with Redact at a zoom and Sign with certificate) 9/9 × Chrome, Firefox, WebKit.
- **Patch 28 claims checked by hand (3 engines):** Ctrl F on an Excel file puts the cursor in "Find in Excel…" and typing goes there ✅; Ctrl F with no file open does no harm ✅; **Sign with certificate** is shown greyed (disabled, 38 % opacity) with "Certificate signing is in the desktop app. Your private key never leaves your computer." ✅ (D-187). Not checked here: the hidden-row Find line (D-188), Find on a turned page, the close control on a selected mark's card on touch — for the patch 29 pass.
- **Regression:** `flows.py` 10/10, `page_images.py` 7/7, `reload.py` 11/11, `leave_guard.py` 7/7 (Firefox 6/6), `office_limits.py` 6/6, `sangam_signin.py` 18/18, `expiry.py` 12/12 — each × Chrome, Firefox, WebKit; `leave_prompt.py` 5/5 × 3; `reload_tabs.py` 11/11 × 3; `comeback.py` 5/5 Chrome, WebKit; **Firefox 2 of 7 runs** → WT-25.
- **WT-18** ✗ unchanged (fix is in patch 29). **WT-23** not on this head (patch 29).
- **WT-24 (new, High):** the expiry pass hangs for good when a session ends just as its worker stops; 2 fresh-portal runs in 9. **WT-25 (new, Low):** files stay 60–80 s past the session's end after an unclean leave. Both in BUGS.md.

## 16 Nov 2026 — sign-off pass on `platform/web` @ **3f80768** (Foundation patch 29)
**Build from clean:** 0 warnings; Reader **434** (+6 skipped), Hosting **102**, Mobile UI **16**, Web UI **41**; Web **182/182**; `check-package.sh` PASS; no third-party assemblies.

| Area | Result |
|---|---|
| **WT-23 / close card** (D-186, D-190) | ✅ `close_card_probe.py` 10/10 × Chromium, Firefox, WebKit; Web's `close_card.py` 14/14 × 3. Details in BUGS.md |
| **WT-18** | ✅ ratio-600.xlsx, zip-bomb.xlsx → "too large to open" (0.3 s). big-100k.xlsx opens in 3.6 s, rows-1048576.xlsx in 5.8 s (peak worker 1,023 MB) |
| **M-27** | ✅ `mark_position.py`: Chromium 16/16, WebKit 26.6 16/16, **WebKit 17.4 16/16**, Firefox 14/16 (two `goto` time-outs); worst 0.9 px on screen, 0.4 % of the page saved (`evidence/p29/mp-*.txt`). `zoom_tools.py` 5/5 on all four. `mark_zoom.py` 9/9 × 3 |
| **Excel, patch 28/29** (`excel_p29.py`, 12/12 × 3) | ✅ title-bar arrows and number box change the sheet shown; a sheet tab moves the pager; column edge shows the resize cursor, a 90 px drag widens by 90 px, a 40 px row drag by 40 px; sizes kept across sheet changes; Find "needle" → "2 matches are in hidden cells: A5 (hidden row), C6 (hidden column)" and the visible match outlined. Sizes go on a page reload → note in BUGS.md |
| **Leave site** | ✅ `leave_prompt.py` 5/5 × 3 (after Save as new PDF no question now); `leave_guard.py` 7/7 Chrome, WebKit, 6/6 Firefox |
| **Reload / sessions** | ✅ `reload_tabs.py` 11/11 × 3; `reload.py` 11/11 × 3; `expiry.py` 12/12 × 3; `comeback.py` 5/5 × 3 |
| **Sign-in (real Sangam rc.16)** | ✅ `sangam_signin.py` 18/18 × Chrome, Firefox, WebKit |
| **Page images** | ✅ `page_images.py` 7/7 × 3; `page_image_sec.py` 19/19 × 3 |
| **Earlier fixes** | ✅ `verify_fixes.py` 12/12 Chromium, Firefox; WebKit 10/10 (the two print checks can't run in headless WebKit, as before) |
| **Isolation and hostile files** (`sec_browser.py`) | ✅ 20/20: print ticket not readable by another person; vector print; 11 hostile names, no path escape, no script; 13 hostile documents each refused with one message while a second person's next page stayed **69–146 ms** |
| **Word / Excel fidelity** (`fidelity_check.py`, updated for the new viewers) | ✅ fid.docx, fid-lo.docx 14/14; fid.xlsx, fid-lo.xlsx 23/23 — Chromium, Firefox, WebKit (Excel compared on shown text and stored value) |
| **Everyday flows** | ✅ `flows.py` 10/10, `office_limits.py` 6/6 — × Chrome, Firefox, WebKit |
| **Design** | Screenshots taken on this head: Chromium desktop (five themes × Home, Read, Mark, Arrange, Protect; 12a light/dark; account, Settings, Library), Chromium and WebKit tablet portrait and phone (same set). Looked through for layout: tablet portrait has the Tools rail only (View rail hidden) ✅, phone shell ✅. **Not done:** a frame-by-frame comparison with the handout, Firefox, WebKit desktop, the close card at phone width |
| **Speed** (`perf.py`, Chromium, 2-core sandbox; medians, ms) | 1 person: first page **430**, next page **66**. 10: first page 3,359, next 638. 20: first page 10,350, next 2,906 (p90 6,281); no errors; 159–162 MB per worker. Against session 1: equal or better at 1 and 10; at 20 next page is slower (was 368; p90 2,067) on a saturated sandbox — to settle on the Phase 2 server, not here |
| **WT-24** | ✗ open: 0 stalls in 20 fresh-portal runs on this head, 2 in 9 on a0a2f7c; the expiry code is unchanged |
| **WT-25** | Firefox tab close 42 s ✅; browser closed with the tab open 100–102 s ✗ |

Tooling fixed in this pass (stale selectors after the viewer changes, not product faults): `large_xlsx_check.py`, `fidelity_check.py`, `shots.py`, `verify_fixes.py` (Measure card), `sec_browser.py` (the watcher ran off the last page), `leave_prompt.py`.

## 17 Nov 2026 — `platform/web` @ **21665a3** (Foundation patch 30; Web's WT-24 and WT-25 fixes) — the Phase 1 sign-off head
**Build from clean:** 0 warnings; Reader **438** (+6 skipped, reasons in `docs/foundation/SKIPPED-TESTS.md`), Hosting **102**, Mobile UI **16**, Web UI **41**; Web **190/190**; `check-package.sh` PASS; no third-party assemblies.

| Area | Result |
|---|---|
| **WT-24** | ✅ 80 of 80 session ends over 10 rounds with the race met 22 times; 20 of 20 fresh-portal runs; worker killed mid-call 5/5 × 3; worker frozen: others end, logged, later people expire — others delayed to 45 s (note in BUGS.md) |
| **WT-25** | ✅ browser closed or killed with the tab open: 42 s (Chromium, Firefox); `gone_browser.py` 4/4 + 4/4 × 3 |
| **M-27** | ✅ Chromium 16/16, WebKit 26.6 16/16, WebKit 17.4 16/16, Firefox 13/16 (three `goto` time-outs, OBS-1); worst 0.9 px, 0.4 %. `zoom_tools.py` 5/5 × 4; `mark_zoom.py` 9/9 × 3 |
| **WT-23 / close card** | ✅ `close_card_probe.py` 10/10 × 3; `close_card.py` 14/14 × 3 |
| **WT-18, large Excel** | ✅ four over-limit files "too large to open" (0.3–1.6 s); 100k rows in 2.9 s, 1,048,576 rows in 4.7 s |
| **Excel pager, resize, hidden-cell Find** | ✅ `excel_p29.py` 11/11 × 3 |
| **Sessions, reload, Leave site** | ✅ `expiry.py` 12/12 × 3; `comeback.py` 5/5 Chrome, WebKit (Firefox: OBS-1); `reload.py` 11/11 × 3; `reload_tabs.py` 11/11 × 3; `leave_prompt.py` 5/5 × 3; `leave_guard.py` 7/7, 6/6 Firefox |
| **Sign-in (real Sangam rc.16)** | ✅ `sangam_signin.py` 18/18 × 3 |
| **Page images, isolation, hostile files** | ✅ `page_images.py` 7/7 × 3; `page_image_sec.py` 19/19 × 3; `sec_browser.py` 20/20, second person's next page 68–90 ms through 13 hostile files |
| **Earlier fixes, flows, fidelity** | ✅ `verify_fixes.py` 12/12 Chromium, Firefox, 10/10 WebKit (print checks can't run in headless WebKit); `flows.py` 10/10, `office_limits.py` 6/6 × 3; Word 14/14 and Excel 23/23 on four files × 3 engines |
| Not re-run on this head | design screenshots and speed (taken on 3f80768; no change to those paths since) |

## 17 Nov 2026 — `platform/web` @ **35a7add** (Foundation patch 31: encoding picker; close card keyboard; pager after tab change)
**Build from clean:** 0 warnings; Reader **438** (+6 skipped), Hosting **102**, Mobile UI **16**, Web UI **41**; Web **191/191**; `check-package.sh` PASS.

| Area | Result |
|---|---|
| **Encoding picker (D-185, D-191)** | ✅ Web's `encoding_picker.py` 12/12 × Chrome, Firefox, WebKit (choice applied, survives reload, not seen by a second person, gone after sign-out). Mine, `encoding_probe.py` 9/10 × 3: a Windows-1252 text file is read as Windows-1252 on Automatic, every character right; a second tab keeps its own reading; UTF-8 Markdown right; Windows-1252 HTML right and its script does not run. ✗ **UTF-16 files are refused at upload → WT-26** |
| **M-27** | ✅ Chromium, WebKit 26.6, WebKit 17.4 16/16; Firefox 15/16 (one `goto` time-out); worst 0.9 px, 0.4 %. `zoom_tools.py` 5/5 × 4; `mark_zoom.py` 9/9 × 3 |
| **WT-24 / WT-25** | ✅ still: `gone_browser.py` 4/4 + 4/4 × 3; `linger.py` 40–44 s in all six cases; `expiry.py` 12/12 × 3; `comeback.py` 5/5 × 3 |
| **Close card, WT-23** | ✅ `close_card_probe.py` 10/10 × 3; `close_card.py` 14/14 × 3 |
| **Excel** | ✅ `excel_p29.py` 11/11 × 3; large files and the four over-limit refusals as before |
| **Regression** | ✅ `page_images.py` 7/7, `reload.py` 11/11, `leave_guard.py`, `office_limits.py` 6/6, `sangam_signin.py` 18/18 — × 3; `reload_tabs.py` 11/11, `leave_prompt.py` 5/5, `page_image_sec.py` 19/19 — × 3; `verify_fixes.py` 12/12 (WebKit 10/10); `sec_browser.py` 20/20 (second person 67–86 ms); fidelity 14/14 and 23/23 × 3. `flows.py` 10/10 Chrome, WebKit; **Firefox 9/10 on a person's first visit → WT-27** |
| Not checked | B-33 (pager after going from one Excel tab to another), the close card's keyboard trap, finger sizes on tablet |

## 18 Nov 2026 — `platform/web` @ **95c44b01** (patch 31 + WT-26, WT-27 fixes, advisory note)
**Build from clean:** 0 warnings; Reader **438** (+6 skipped), Hosting **102**, Mobile UI **16**, Web UI **41**; Web **195/195**; `check-package.sh` PASS.

| Area | Result |
|---|---|
| **WT-26** | ✅ `encoding_probe.py` 19/19 × 3; `encoding_picker.py` 15/15 × 3 |
| **WT-27** | ✅ `early_drop.py` 5/5 × 4 (fresh portal each); `flows.py` Firefox first visit 7/8 fresh portals; probe 16/16 |
| **Advisory §3 — a worker killed mid-open** | ✅ `worker_crash.py` 11/11 × Chrome, Firefox, WebKit, fresh portal each; one "ended with code" line each |
| **WT-24 / WT-25** | ✅ `gone_browser.py` 4/4 + 4/4 × 3; `linger.py` 40–42 s in all six cases; `expiry.py` 12/12 × 3; `comeback.py` 5/5 × 3 (Firefox also 5/5, 5/5, one run cut by OBS-1) |
| **M-27** | ✅ Chromium, WebKit 26.6, WebKit 17.4 16/16; Firefox 13/16 (three `goto` time-outs, OBS-1); worst 0.9 px, 0.4 %. `zoom_tools.py` 5/5 × 4; `mark_zoom.py` 9/9 × 3 |
| **Close card, Excel, Leave site, reload** | ✅ `close_card.py` 14/14 × 3; `close_card_probe.py` 10/10 × 3; `excel_p29.py` 11/11 × 3; `leave_prompt.py` 5/5 × 3; `leave_guard.py` 7/7, 6/6 Firefox; `reload.py` 11/11 × 3; `reload_tabs.py` 11/11 × 3 (Firefox once cut by OBS-1, re-run 11/11) |
| **Sign-in, page images, isolation** | ✅ `sangam_signin.py` 18/18 × 3; `page_images.py` 7/7 × 3; `page_image_sec.py` 19/19 × 3; `sec_browser.py` 20/20, second person's next page 68–101 ms through 13 hostile files |
| **Excel limits, fidelity, earlier fixes** | ✅ four over-limit workbooks "too large to open" (0.3–1.1 s); 100k rows 4.5 s, 1,048,576 rows 5.8 s; Word 14/14 and Excel 23/23 on four files × 3; `verify_fixes.py` 12/12 Chromium, Firefox, 10/10 WebKit (print checks can't run headless); `flows.py` 10/10, `office_limits.py` 6/6 × 3 |

## 18 Nov 2026 — `platform/web` @ **0e971fa3** (patch 32: D-194 Save as only and the card on Sign out, Single mode refused, late clean-up fix; patch 33: D-198 library holds, D-200)
**Build from clean:** 0 warnings; Reader **448** (+6 skipped), Hosting **103**, Mobile UI **16**, Web UI **41**; Web **207/207**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **D-194 close card: Save as only** | ✅ `close_card.py` 19/19 × Chrome, Firefox, WebKit (Save as…, Discard, Cancel; no Save); `close_card_probe.py` 10/10 × 3 (Save as… delivers the file with the mark) |
| **D-194 card on Sign out** | ✅ `close_card.py` (Cancel keeps the person and the mark; Save as… delivers the whole PDF, then signs out with no browser question). Mine, `holds_probe.py`: nothing unsaved → no card, signed out; a mark → Discard → signed out, no download, no browser question, the person's files gone — × 3 |
| **D-198 Single mode refused** | ✅ Started the published build by hand: Production + Single, Staging + Single, Production with no mode → refused with "Portal:Mode must be Gateway outside Development…"; Production + Gateway starts (with an https public origin); Development + Single starts |
| **Late clean-up never touches the replacement** | ✅ `cleanup_race.py` (reload 1.5 s after the kill) 5/5 rounds × Chromium, Firefox, WebKit; `worker_crash.py` 11/11 × 3. With an immediate reload → **WT-28** (old behaviour, also on 95c44b01) |
| **D-198 redaction held** | ✅ `holds_probe.py` × 3: Protect shows one greyed "Redaction" ("Redaction comes back with the next update."), no Redact box; R does nothing; going straight to `/redact` shows only that message and "Back to the document" (which works); Web's `mark_zoom.py` 9/9 × 3. `zoom_tools.py` skips its Redact-at-zoom part while redaction is held |
| **D-198 signatures: no verdict** | ✅ a PDF signed with a self-made certificate: status bar "1 signature · not checked in this version"; the card names signer, reason, place and time and says "Not checked"; no "Valid", "Trusted" or "Not valid" anywhere — × 3 |
| **D-198 page operations ask first** | ✅ Merge of rich.pdf + layered.pdf: card names rich.pdf's bookmarks, page labels and language and has the layers line; Cancel writes nothing; Continue writes the 2-page file — × 3. Split of a plain file also asks (every operation, by design). Wording → **WT-29** |
| **D-200 Excel conditional colours** | ✅ rule fills not drawn, values shown, the cell's own fill kept, "Conditional colours return with the next update" on the sheet — × 3 |
| **WT-26 / WT-27** | ✅ `encoding_probe.py` 19/19 × 3, `encoding_picker.py` 15/15 × 3; `flows.py` Firefox first visit 6/6 fresh portals, `early_drop.py` 5/5 × 4 |
| **M-27** | ✅ Chromium, WebKit 26.6, WebKit 17.4 16/16; Firefox 14/16 (OBS-1); worst 0.9 px, 0.4 %. `zoom_tools.py` move and resize 4/4 × 4 |
| **Sessions** | ✅ `expiry.py` 12/12, `comeback.py` 5/5, `gone_browser.py` 4/4 + 4/4 — × 3; `linger.py` 40–42 s in all six cases |
| **Regression** | ✅ `flows.py` 12/12, `page_images.py` 7/7, `reload.py` 11/11, `leave_guard.py` 7/7 (Firefox 6/6), `office_limits.py` 6/6, `sangam_signin.py` 18/18 — × 3; `excel_p29.py` 11/11, `leave_prompt.py` 5/5, `reload_tabs.py` 11/11, `page_image_sec.py` 19/19 — × 3; `verify_fixes.py` 12/12, WebKit 10/10 (print checks can't run headless); fidelity 14/14 and 23/23 on four files × 3; large Excel and the four over-limit refusals as before; `sec_browser.py`: no failures, second person's next page 72–92 ms through the hostile files |

## 19 Nov 2026 — `platform/web` @ **744be4f8** (Foundation patch 34: D-203 Arrange desks kept, AT-24, AT-30/B-36, M-29, Web UI phone labels and encoding rows; Web step 46 sign-out order)
**Build from clean:** 0 warnings; Reader **449** (+6 skipped), Hosting **103**, Mobile UI **16**, Web UI **41**; Web **210/210**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **D-203 Arrange desks** | Sign out asks "Keep what you arranged?" (Save / Discard / Cancel); Cancel keeps the person and the desk ✅. **Save keeps nothing on the portal** — the same person signing in again finds Arrange empty → **WT-30** (Medium), × 3 engines |
| **Sign out after the card (step 46)** | Web's `close_card.py` 19/19 Chrome, Firefox; WebKit 18/19 in 3 of 7 runs → **WT-31** (Low). `signout_reach.py`: the sign-out reaches the server 14/14 (Save as…) + 5/5 (Discard) in WebKit, 4/4 in Chromium |
| **AT-30 greyed tools answer a tap (phone)** | ✅ phone shell, Protect: the held "Box" tool is greyed (aria-disabled) and a tap shows "Redact box: Redaction comes back with the next update." — × 3 (`p34_probe.py`) |
| **B-36 Save redacted copy greyed** | ✅ desktop Protect: greyed, its title and a click say "Redaction comes back with the next update."; no download, no move to /redact — × 3 |
| **AT-24 Find on a short screen** | ✅ phone 412 × 520, `find-page3-foot.pdf`: Find "zephyrine" lands on 3 / 12 with the match on screen and inside its own page, 5 of 5 — × 3 |
| **Web UI: finger-sized encoding rows** | ✅ phone: all five rows 44 px — × 3 |
| **M-29 Excel resize by mouse** | ✅ `excel_p29.py` 11/11 × 3 |
| **M-27** | ✅ Chromium, Firefox, WebKit 26.6, **WebKit 17.4** — 16/16 each this time; worst 0.9 px, 0.4 % |
| **Holds, encodings, close card** | ✅ `holds_probe.py` 17/17, `encoding_probe.py` 19/19, `encoding_picker.py` 15/15, `close_card_probe.py` 10/10 — × 3 |
| **Sessions, crashes** | ✅ `expiry.py` 12/12, `comeback.py` 5/5, `gone_browser.py` 4/4 + 4/4 — × 3; `linger.py` 38–42 s in six cases; `worker_crash.py` 11/11 Chrome, WebKit, Firefox 11/11 twice (once 10/11 — exit-code line missing while I ran other probes alongside); `cleanup_race.py` 5/5 × 3; first visit in Firefox 6/6 fresh portals; `early_drop.py` 5/5 × 4 |
| **Regression** | ✅ `flows.py` 12/12, `page_images.py` 7/7, `reload.py` 11/11, `leave_guard.py` 7/7 (Firefox 6/6), `office_limits.py` 6/6, `mark_zoom.py` 8/8, `sangam_signin.py` 18/18 — × 3; `leave_prompt.py` 5/5, `reload_tabs.py` 11/11, `page_image_sec.py` 19/19 — × 3; `verify_fixes.py` 12/12, WebKit 10/10 (print checks can't run headless); fidelity 14/14 and 23/23 on four files × 3; large Excel and the four over-limit refusals as before; `sec_browser.py` no failures, second person 67–87 ms |
| Not covered | the phone close card's labels on one line (needs a mark drawn by touch); Arrange's restore when some files are missing |

## 24 Nov 2026 — `platform/web` @ **a70d6940** (Web step 47: WT-31 fix; D-206 host side ready, the card itself not yet in)
**Build from clean:** 0 warnings; Reader **449** (+6 skipped), Hosting **103**, Mobile UI **16**, Web UI **41**; Web **211/211**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **WT-31** | ✅ `close_card.py` 19/19 × 8 runs in WebKit; `signout_reach.py` WebKit 8/8 (Save as…) + 6/6 (Discard), Chromium 3/3; no cut-off load |
| **WT-30 / D-206** | not on this head yet (the card's wording is Web UI's diff through the Foundation) — still open |
| **M-27** | ✅ Chromium, WebKit 26.6, WebKit 17.4 16/16; Firefox 14/16 (two `goto` time-outs, OBS-1); worst 0.9 px, 0.4 % |
| **Regression** | ✅ fresh-portal set (`flows.py` Firefox first visit 6/6, `early_drop.py` 5/5 × 4, `worker_crash.py` 11/11 × 3); Web's suites × Chrome, Firefox, WebKit all clean (`flows`, `page_images`, `reload`, `leave_guard`, `close_card` 19/19, `mark_zoom`, `office_limits`, `sangam_signin`, `expiry`, `comeback`, `gone_browser`, `encoding_picker`); `linger.py` 40–42 s × 6; mine × 3: `zoom_tools`, `close_card_probe`, `excel_p29`, `holds_probe` 17/17 (Firefox once 16/17 at the sign-out page load, OBS-1, then 17/17 three times), `encoding_probe`, `leave_prompt`, `reload_tabs`, `page_image_sec`, fidelity 14/14 + 23/23 on four files; `verify_fixes.py` 12/12, WebKit 10/12 (the two print checks can't run headless, as always); large Excel and the four over-limit refusals as before; `sec_browser.py` 21 pass, second person's next page 72–89 ms; `cleanup_race.py` 5/5 × 3 |

## 30 Nov – 1 Dec 2026 — `platform/web` @ **0957a50e** (patch 35, PR 29, Reader main 4ffd755, with the Foundation's D-223; Web step 48)
**Build from clean** (`/tmp/pub21`): 0 warnings; Reader **489** (+6 skipped by the Foundation), Hosting **103**, Mobile UI **16**, Web UI **41**; Web **211/211**; `check-package.sh` PASS.
**Run note:** the sandbox stopped background work twice while the session was idle (30 Nov 18:52 and 19:40 UTC); each run was picked up where it stopped, nothing was counted twice or skipped (SETUP.md §5 now has the queue runner for this).

| Claim / area | Result |
|---|---|
| **WT-30 / D-206** | **not on this head** — the Sign out card still says "Save keeps your desks for the next time the app starts." Web UI's diff (0365031e) is on `platform/web-ui` only (Web step 48 says the same). Still open |
| **D-223** (a new file from locked pages keeps the lock; asks which when locks differ) | ✅ new `d223_probe.py` (fixtures `p35/a.pdf` "a-pw", `b.pdf` "b-pw" no printing): both opened with their passwords, one per desk in Arrange, **Combine into one** → "Which lock should the new file have?" with one option per file saying what it allows; **Cancel** writes nothing; **The lock of b.pdf** → the new file needs a password, opens with b's and not a's, printing not allowed, holds all four pages (checked with qpdf / pdftotext). Same lock on both desks → kept without asking. 7/7 in Chromium, Firefox, WebKit (Firefox: one load time-out on its first try, then 7/7 four times) |
| **BUG-02 / BUG-10** (keys typed while a field opens) | ⚠️ new `typeahead_probe.py`: nothing is lost any more and Ctrl B + "Results" names the bookmark every time, but Ctrl K + "layer" sometimes lands out of order — no gap: Chromium 19/20, Firefox 20/20, WebKit 17/20; 30 ms between keys: Chromium 20/20, WebKit 18/20; 80 ms: 20/20 → **WT-33 (Low)** |
| **Merge with locked files** | asks the page-operation question first, then refuses after Continue → **WT-32 (Low)**; WT-29's wording unchanged |
| **M-27** | ✅ `mark_position.py` 16 cases each in Chromium, Firefox, WebKit 26.6 and WebKit 17.4; worst 0.9 px on screen, 0.5 % on the saved page; `zoom_tools.py` 4/4 × 4 (Redact part skipped while redaction is held) |
| **Regression — fresh portal** | ✅ `flows.py` Firefox first visit 12/12 × 6; `early_drop.py` 5/5 × 4; `worker_crash.py` 11/11 × 3 |
| **Regression — Web's suites** | ✅ × Chrome, Firefox, WebKit: `flows` 12, `page_images` 7, `reload` 11, `leave_guard` 7 (Firefox 6, as always), `close_card` 19, `mark_zoom` 8, `office_limits` 6, `sangam_signin` 18, `expiry` 12, `comeback` 5 (+ 3 more Firefox runs, 5/5 each), `gone_browser` 4, `gone_browser --kill` 4, `encoding_picker` 15 — no failures; `linger.py` 40–42 s × 6 |
| **Regression — mine** | ✅ × 3: `close_card_probe` 10 (WebKit once 9/10, then 10/10 three times), `excel_p29` 11, `holds_probe` 17, `encoding_probe` 19, `leave_prompt` 5, `reload_tabs` 11 (Firefox: 3 of 10 runs stopped at 4 by a `Page.goto` time-out — OBS-1 — the other 7 11/11), `page_image_sec` 19, fidelity 14/14 + 23/23 on four files; `verify_fixes.py` 12/12, WebKit 10/12 (the two print checks can't run headless, as always) |
| **Large Excel** | ✅ big-100k.xlsx grid in 3.5 s (worker 513 MB); rows-1048576.xlsx grid in 7.9 s (worker 1,100 MB — was 5.8 s / 1,023 MB on 3f80768; this run shared the 2-core sandbox, so not a measured slowdown); the four over-limit files refused "too large to open" in 0.3–1.4 s |
| **Security** | ✅ `sec_browser.py` 20/20 + the watcher still served after all hostile files; second person's next page 69–87 ms |
| **Clean-up race** | ✅ `cleanup_race.py` (reload after 1.5 s) 5/5 × 3; with no wait WT-28 still shows "Your session stopped" (open) |

**Not checked on the portal from patch 35:** BUG-20 (drawn pages kept near the view; Web's memory proof is on the desktop preview), UI30/UI31 (Press card, toasts), the Windows-only items. **Sign-off:** stays on **0e971fa3** — only WT-30 holds it; WT-28, WT-29, WT-32 and WT-33 are Low and don't block.

## 1 Dec 2026 — `platform/web` @ **1e25475d** (Web step 49: Web UI's D-206 card taken directly; Sign out waits for the whole download; an ended tab already leaving isn't sent away again)
**Build from clean** (`/tmp/pub22`): 0 warnings; Reader **489** (+6 skipped), Hosting **103**, Mobile UI **16**, Web UI **46**; Web **211/211**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **WT-30 / D-206** | ⚠️ **partly fixed** — new `d206_probe.py`: card honest ("Your desks go when you sign out. Save session… downloads them as a file you can open in Arrange again."), Save session… / Discard / Cancel; Cancel, Save session… (download, then sign out), no desks on the next sign-in, Discard — all ✅ in Chromium, Firefox, WebKit, and on a phone in all three (44 px buttons inside 412 px). ❌ The file opened again skips every page from an uploaded PDF ("Skipped 1 missing source(s) and 13 page(s)"), even after the PDF is uploaded again. Options with the coordinator |
| **WT-34 (new, High, security)** | ❌ new `session_path_probe.py`: Open session… opens another person's upload (and Bind gives a copy) and any PDF on the server by path; Chromium and WebKit on 1e25475d, Chromium on a70d6940 → **sign-off withdrawn** |
| **Web's `arrange_signout.py`** | ✅ 12/12 in Chrome, Chromium, Firefox, WebKit (it checks the desks come back, not the PDF pages) |
| **Sign out after the download** (step 49 fixes) | ✅ `signout_reach.py` WebKit 8/8 Save as…, 6/6 Discard; Chromium 3/3; `close_card.py` 19/19 × 3; `close_card_probe.py` 10/10 × 3 |
| **Regression** (what step 49 touches: the card, downloads, the leave) | ✅ Web's suites × Chrome, Firefox, WebKit — `flows` 12, `page_images` 7, `reload` 11, `leave_guard` 7 (Firefox 6), `close_card` 19, `mark_zoom` 8, `office_limits` 6, `sangam_signin` 18, `expiry` 12, `comeback` 5, `gone_browser` 4 + `--kill` 4, `encoding_picker` 15; mine × 3: `holds_probe` 17, `p34_probe` 7 (updated: "Read this file as…" for D-215's wording; its WT-30 step now checks the new card), `leave_prompt` 5, `reload_tabs` 11; `cleanup_race.py` 5/5 × 3; `linger.py` 40–42 s |
| **Carried from 0957a50e** (no change in viewers, uploads, Excel or marks between the two heads) | M-27 × 4, fidelity, large Excel, `sec_browser.py`, `page_image_sec.py`, `verify_fixes.py`, `excel_p29.py`, `encoding_probe.py`, `zoom_tools.py` |

**Sign-off:** withdrawn (WT-34). Open: WT-34 (High), WT-30 (Medium, partly fixed), WT-28, WT-29, WT-32, WT-33 (Low).

## 1 Dec 2026 — `platform/web` @ **6a2e6e7d** (patch 36, PR 30, Reader main 666d28f; Web step 50)
**Build from clean** (`/tmp/pub23`): 0 warnings; Reader **491** (+10 skipped), Hosting **103**, Mobile UI **16**, Web UI **51**; Web **211/211**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **Patch 36 on the portal** — new `p36_probe.py` (fixtures `p36/`, owner password "own-pw") | ✅ **31/31** in Chromium, Firefox and WebKit: **B-38** (Mark on a file that forbids changes: the permissions-password field keeps typing; wrong says so; right turns Mark on) · **B-39** (Save as with a mark selected: "Saved →", the new-permissions-password note on its own line at 12 px; the copy downloads, opens with no password and keeps the permissions) · **B-40** (tabs list only shown sheets; › and ‹ skip hidden sheets; the number box goes on past a hidden sheet the way it was going; a number that leads nowhere or a word leaves view and number; first sheet hidden → opens on the shown one) · **AT-33** (a stamp with Tamil and emoji refused before anything downloads, naming the letters; plain text saves) · **WT-32** (fixed) · **D-225** (Protect's stamp card and Arrange's greyed Footer say headers and footers come back with the next update; Merge and Arrange's Bind ask for the permissions password first, keyboard in the field; Cancel writes nothing; wrong asks again; right goes on and the new file still forbids assembling — qpdf) |
| **D-227** | ✅ the phone's More sheet in Arrange has Open session… — Chromium, Firefox, WebKit (it is also a second way into WT-34 until patch 37) |
| **AT-34 / P-11** | Android only; on the portal, saves into the opened file are covered by the regression (`flows`, `close_card`) ✅ |
| **WT-34** | ❌ still open as expected (`session_path_probe.py`: B opens A's upload and binds a copy; a server PDF opens) — patch 37 |
| **WT-30** | ❌ as on 1e25475d (`d206_probe.py` 7/11 × 3: the card, Save session…, Discard, Cancel ✅; PDF pages not restored, server paths in the file) — D-230 comes with patch 37; phone 7/7 × 3 |
| **WT-33** | still open: Ctrl K + "layer" with no gap, 20 tries — Chromium 19, Firefox 19, WebKit 16 |
| **M-27** | ✅ 16 cases each in Chromium, Firefox, WebKit 26.6 and WebKit 17.4; worst 0.9 px on screen, 0.5 % saved; `zoom_tools.py` 4/4 × 4 |
| **Fresh portal (run-a)** | ✅ `flows.py` Firefox first visit 12/12 × 6; `early_drop.py` 5/5 × 4; `worker_crash.py` 11/11 × 3 |
| **Web's suites** | ✅ × Chrome, Firefox, WebKit: `flows` 12, `page_images` 7, `reload` 11, `leave_guard` 7 (Firefox 6), `close_card` 19, `mark_zoom` 8, `office_limits` 6, `sangam_signin` 18, `expiry` 12, `comeback` 5, `gone_browser` 4 + `--kill` 4, `arrange_signout` 12, `encoding_picker` 15; `linger.py` 40–42 s × 6 |
| **Mine** | ✅ × 3: `close_card_probe` 10 (its 390 px step now waits for the phone layout's Upload — it had waited for the desktop left bar and caught it only when the page drew the desktop layout first; same on 1e25475d, not a product change), `excel_p29` 11, `holds_probe` 17, `encoding_probe` 19, `leave_prompt` 5, `reload_tabs` 11 (Firefox once cut at 4 by OBS-1), `page_image_sec` 19, `p34_probe` 7, `d223_probe` 7 (WebKit once 0/0 in the queue, then 7/7 twice), fidelity 14/14 + 23/23 on four files; `verify_fixes.py` 12/12, WebKit 10/12 (the two print checks can't run headless); Firefox `comeback` once cut at 2 in the queue, then 5/5 three times |
| **Large Excel** | ✅ big-100k grid 4.1 s (605 MB), rows-1048576 grid 5.9 s (1,164 MB); over-limit files refused |
| **Security** | ✅ `sec_browser.py` 20/20 + the watcher still served; second person's next page 71–103 ms |
| **Clean-up race** | ✅ 5/5 × 3 |

**Sign-off:** still withdrawn (WT-34). Waiting for patch 37 (WT-34 + D-230), merged on Reader main e2c5f7d; Web's build not yet pushed.

## 1 Dec 2026 — `platform/web` @ **4219487e** (patch 37, PR 31, Reader main e2c5f7d; Web step 51: `PortalSessionSources`) — **signed off**
**Build from clean** (`/tmp/pub24`): 0 warnings; Reader **497** (+10 skipped), Hosting **103**, Mobile UI **16**, Web UI **51**; Web **217/217**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **WT-34** (security) | ✅ **fixed** — `session_path_probe.py` (extended) 12/12 × Chromium, Firefox, WebKit: another person's upload by path or by name, a server PDF, `../` and full-path names, image pages naming another person's picture, a server picture or `/etc/passwd` — nothing opens; the same answer whether the path exists ("Upload *name* again to bring its pages back"); the person's own upload comes back by name |
| **WT-30 / D-230** | ✅ **fixed** — `d206_probe.py` 12/12 × 3 desktop, 7/7 × 3 phone: honest card; Save session… / Discard / Cancel; sources `#0/text-13.pdf` only; before re-upload "Upload text-13.pdf again to bring its pages back"; after it the same desks and pages |
| **Patch 36 on this head** | ✅ `p36_probe.py` 31/31 × 3 + phone 1/1 × 3 |
| **Web's suites** | ✅ × Chrome, Firefox, WebKit: `flows` 12, `page_images` 7, `reload` 11, `leave_guard` 7 (Firefox 6), `close_card` 19, `mark_zoom` 8, `office_limits` 6, `sangam_signin` 18, `expiry` 12, `comeback` 5, `gone_browser` 4 + `--kill` 4, `encoding_picker` 15; `arrange_signout` 15/16 — the one miss expects the message to name `sample.pdf`, Web's own file; with my `text-13.pdf` it rightly says "Upload text-13.pdf again" (test nit, told to Web); `linger.py` 40–42 s × 6 |
| **Fresh portal (run-a)** | ✅ `flows.py` Firefox first visit 12/12 × 6; `early_drop.py` 5/5 × 4; `worker_crash.py` 11/11 × 3 |
| **Mine** | ✅ × 3: `close_card_probe` 10, `excel_p29` 11, `holds_probe` 17, `encoding_probe` 19, `leave_prompt` 5, `reload_tabs` 11 (Firefox about 1 run in 3 stops at 4: traced to OBS-1 — the portal answers 200 but Firefox under Playwright never reports the second tab's navigation; see BUGS.md), `page_image_sec` 19, `p34_probe` 7, `d223_probe` 7, fidelity 14/14 + 23/23 on four files; `verify_fixes.py` 12/12, WebKit 10/12 (the two print checks can't run headless); Firefox `comeback` once cut at 2 in each batch, other runs 5/5 |
| **M-27** | ✅ 16 cases each in Chromium, Firefox, WebKit 26.6, WebKit 17.4; worst 0.9 px on screen, 0.4 % saved; `zoom_tools.py` 4/4 × 4 |
| **Large Excel** | ✅ big-100k grid 3.5 s (513 MB); rows-1048576 grid 7.4 s (1,095 MB); four over-limit files refused in 0.3–1.1 s |
| **Security** | ✅ `sec_browser.py` 20/20 + the watcher still served |
| **Clean-up race** | ✅ 5/5 × 3 |
| **WT-33** (Low) | still open: Ctrl K + "layer", 20 tries no gap — Chromium 19, Firefox 19 (and one Ctrl B bookmark named "sReults"), WebKit 18 |

**Sign-off:** moved to **4219487e**. Open, Low: WT-28, WT-29, WT-33.

## 3 Dec 2026 (overnight) — the sign-off's own gaps, on **4219487e**
| What | Result |
|---|---|
| Firefox and WebKit re-shot (desktop, frame, tablet, phone, 5 themes) | ✅ 297 shots, no layout faults seen on the sheets; Firefox has no phone-size 12a (no mobile emulation in Firefox) — `screenshots/n03-*-sheet.png` |
| Close card at phone width — new `phone_close_card.py` | ✅ Chromium and WebKit 7/7, Firefox 6/7 (its miss is "WebSocket is not in the OPEN state" from the probe's own reload): card fits (380 px wide), buttons 44 px; Cancel, Save as… (downloads), Discard. Closing is in the tabs sheet; the top arrow is Back and keeps the file open |
| Touch details — new `touch_probe.py` (Chromium phone) | ✅ the × on a mark's card closes it, mark kept; two-finger pinch in Mark zooms 388 → 1,359 px, draws nothing |
| Find on a turned page | ❌ **WT-37** — the highlight lands on lines 37–40 instead of line 5 (desktop and phone; also on a70d6940) |
| Settings on the portal | ❌ **WT-35** (desktop-only Kiosk, roles, sign-in method, audit trail, autosave, recent files), **WT-36** (settings lost at sign-out though "Changes save automatically") |
| RECENT on Home after closing a file | ✅ reopens it (the upload stays until sign-out) |

Sign-off unchanged (4219487e). Decisions for Arun: `DECISIONS-FOR-ARUN.md` (WT-35, WT-36 options; whether WT-35/36/37 hold the sign-off — my lean: no).

## 3 Dec 2026 — `platform/web` @ **1492a5b1** (patch 38, engine step 1, PR 32, Reader main 6ca4c94, D-238; Web step 52) — **signed off**
**Build from clean** (`/tmp/pub25`): 0 warnings; Reader **504** (+10 skipped), Hosting **111** (`SingleInstanceTests`, which Web saw fail 2 in 15 runs on a busy machine: 5/5 here, quiet), Mobile UI **16**, Web UI **51**; Web **218/218**; `check-package.sh` PASS.

| Claim / area | Result |
|---|---|
| **No change on the portal; no engine host registered** | ✅ opening PDFs starts no process: the count of Chuvadi processes is the same before and after two uploads (6 and 6), and no engine bar shows on the tab |
| **Patch 36 and 37 checks on this head** | ✅ `p36_probe.py` 31/31 × 3 + phone × 3; `session_path_probe.py` 12/12 × 3; `d206_probe.py` 11/11 × 3 (12 on desktop counted with the long line; 0 fail) + phone 7/7 × 3; `d223_probe.py` 7/7 × 3; `p34_probe.py` 7/7 × 3 |
| **Fresh portal (run-a)** | ✅ `flows.py` Firefox first visit 12/12 × 6; `early_drop.py` 5/5 × 4; `worker_crash.py` 11/11 × 3 |
| **Web's suites** | ✅ × Chrome, Firefox, WebKit: `flows` 12, `page_images` 7, `reload` 11, `leave_guard` 7 (Firefox 6), `close_card` 19, `mark_zoom` 8, `office_limits` 6, `sangam_signin` 18, `expiry` 12, `comeback` 5, `gone_browser` 4 + `--kill` 4, `encoding_picker` 15; `arrange_signout` 15/16 × 3 (the known `sample.pdf` name in Web's own test) |
| **Mine** | ✅ × 3: `close_card_probe` 10, `excel_p29` 11, `holds_probe` 17, `encoding_probe` 19, `leave_prompt` 5, `reload_tabs` 11, `page_image_sec` 19, fidelity exact on four files; `verify_fixes.py` 12/12, WebKit 10/12 (print checks can't run headless); Firefox `comeback` and `reload_tabs` each about 1 run in 3 cut by OBS-1 (`Page.goto` waiting for a load event that never comes — traced again on this head), the other runs full |
| **M-27** | ✅ 16 cases each in Chromium, Firefox, WebKit 26.6, WebKit 17.4; worst 0.9 px on screen, 0.4 % saved; `zoom_tools.py` 4/4 × 4 |
| **Large Excel** | ✅ big-100k grid 4.1 s (518 MB), rows-1048576 grid 5.5 s (1,229 MB); over-limit files refused |
| **Security** | ✅ `sec_browser.py` 20/20 + the watcher still served |
| **Clean-up race** | ✅ 5/5 × 3 |
| **WT-33** (Low) | still open: 20 tries no gap — Chromium 19, Firefox 18, WebKit 18 |

**Sign-off:** moved to **1492a5b1**. Open: WT-28, WT-29, WT-33 (Low); WT-35, WT-36, WT-37 (Medium, older than the sign-off; decision 3 in DECISIONS-FOR-ARUN.md, my lean: not blocking).

## 3 Dec 2026 — `platform/web` @ **1c00a328** (W-2, D-202: a person whose worker dies is told and can start again; WT-28; Web step 53) — **signed off**
**Build from clean** (`/tmp/pub26`): 0 warnings; Web **234/234** (16 new `WorkerLostTests`); `check-package.sh` PASS. Library unchanged from 1492a5b1.

| Claim / area | Result |
|---|---|
| **WT-28** | ✅ **fixed** — `cleanup_race.py` (reload with no wait after the kill; now follows the new page): 5/5 × Chromium, Firefox, WebKit, every round "Your documents were closed" → Start again → upload → reads on; never "Your session stopped"; no antiforgery or other failures in the gateway log |
| **W-2: told, and can start again** | ✅ Web's `worker_lost.py` 9/9 × 3; `worker_crash.py` 12/12 × 3 (and in run-a); new `w2_timing_probe.py`: waits of 0 to 6 s after the kill — the person is always told (from 0.7 s the page goes to it by itself, as Blazor's reconnect reloads); new `w2_words_probe.py` × 3: the page's words are true — the uploads are gone, Start again gives a working portal |
| **W-2: deliberate stops say nothing** | ✅ new `w2_quiet_probe.py` × 3: after Sign out and sign-in, and after an idle session ends, no "Your documents were closed" |
| **Regression** | ✅ the full queue (Web's suites × 3, mine × 3, patch 36/37 checks × 3, M-27 × 4 — worst 0.9 px, 0.4 %; large Excel 2.6 s / 4.4 s; `sec_browser.py` 20/20; clean-up race 5/5 × 3) and run-a (first visit 12/12 × 6, early drop 5/5 × 4, worker crash 12/12 × 3). Known: `arrange_signout` 15/16 (Web's `sample.pdf` name), WebKit print checks can't run headless, WT-33 (Firefox: Ctrl K 18/20, and a Ctrl B bookmark named "uReslts") |
| Note | the clean-up race with a 1.5 s wait now reports "told 0 of 5": the page had already gone to "Your documents were closed" on its own before the probe's reload, so the reload lands past it — not a miss (`w2_timing_probe.py`) |

**Sign-off:** moved to **1c00a328**. Open: WT-29, WT-33 (Low); WT-35, WT-36, WT-37 (Medium, decision 3).

## 3 Dec 2026 — `platform/web` @ **6efdff68** (W-2's page takes Web UI's words, N-5; Web step 54) — **signed off**
One sentence changed in `GatewayRelay.cs` ("Chuvadi's reader stopped for you." / "…stopped answering for you, so the portal ended it."). Build 0 warnings; Web 234/234; `check-package.sh` PASS. `w2_words_probe.py` × 3: the page shows the new words, they are true (uploads gone; Start again works); `worker_lost.py` 9/9 × 3; `worker_crash.py` 12/12 × 3; `cleanup_race.py` no wait 5/5 × 3, told every round; `flows.py` 12/12 × 3; `w2_quiet_probe.py` 2/2 × 3. The rest carries from 1c00a328 (nothing else changed). **Sign-off moved to 6efdff68.**

## 4 Dec — pre-check: platform/web 6efdff68 + platform/foundation-pr42 bd89b7c9 (local test merge, NOT Web's build)

Coordinator asked for Reader main c3d8452 (patches 39–42) to be taken in. `origin/main` in the platforms repo has unrelated history to the platform branches, so it cannot be merged into platform/web-test; Reader code reaches the portal through platform/foundation → platform/web. As a dry run I merged foundation-pr42 onto platform/web locally (no conflicts).

- Build 0 warnings; Web.Tests 234/234; check-package PASS.
- No engine process starts on the portal (count 0), even with "every file tool in an engine" (engine steps 2–3).
- flows × chromium/firefox/webkit: 11/12 each. The one miss is D-198: under AT-45 (pr42 piece 3) the question is asked only when the file would lose something, and the flows fixture loses nothing. That is a spec change; the probe needs updating.
- p36 chromium: 9/14. All 5 misses are B-40 pager checks that assume the counter numbers every sheet; B-41 now counts only shown sheets ("sheet / 2"), and Next is correctly disabled on the last shown sheet. Spec change; the probe needs updating.
- d223 7/7; session_path (WT-34) 12/12.

Not a sign-off. The full re-test runs on Web's own build of patches 39–42 when it lands. The sign-off stays on 6efdff68.

## 4 Dec — Web's build of patches 39–42 (544264ec): what was found before the container was lost
Run on 4 Dec; the container was replaced before the results were pushed, so the probes and logs are gone and these are re-run on 80948c0a. Recorded from the session: build 0 warnings; Web 235/235; Hosting 170 with one flaky failure in 6 runs (the shared-test family Web flagged); check-package PASS; no engine process on the portal. Web's flows 13/13 × Chrome, Firefox, WebKit. **WT-35 fixed** (12/12 × 3 browsers, desktop and phone). B-41 / D-232 needed probe updates (p36 32/32 × 3 after). D-226: Arrange thumbnails are 212×300 PNGs (~24.5 KB) instead of full vector pages. AT-47: shelf tools 18 → 44 px on tablet and phone. M-30: the rail opens as the pointer comes on and the first click acts (× 3). Found **WT-38**. Regression queue reached 97/115 with only known items (arrange_signout's `sample.pdf` test nit; a Firefox reload_tabs measurement that didn't load; an office_limits/WebKit miss and a Sangam stop caused by my own side portals running the sandbox out of memory, both clean on re-run).

## 13 Dec — platform/web 80948c0a (patch 43, Reader main 38c40fe), fresh container
- Clean build **fails: WT-39** (NU1903, GHSA-rqwp-67g9-2w53). With `-p:NuGetAudit=false` on the command line: 0 warnings; Reader 538 (+10 skipped), Hosting 178, WebUi 56, MobileUi 16, Web 235 — same as Web's step 57. Published `/tmp/pub29`; check-package PASS.
- WT-35 still fixed: `wt35_probe.py` 12/12 × Chromium, Firefox, WebKit, desktop and phone.
- WT-38 still open after H-36: `at44_browser_back.py` FAIL in Chromium and WebKit (browser Back goes Home with Find open).
- **Patch 43 / 39–42 claims on the portal:** p36 (B-38, B-39, B-40 with B-41's counter, D-232's "Saved → file") 32/32 × Chromium, Firefox, WebKit; Web's updated flows (AT-45: D-198 asked only when something is lost) clean × Chrome, Firefox, WebKit in the queue; **AT-50** `at50_desk_sheet.py` 14/14 × 3 (phone and tablet, both orientations: a bottom sheet, every item reachable and ≥ 44 px; desktop keeps its menu). D-226, AT-47 and M-30 were checked on 544264ec on 4 Dec (above); patch 43 changes none of their files.
- **Full regression queue** (115 items, `PUB=/tmp/pub29`): clean apart from known items. arrange_signout 15/16 × 3 (Web's test expects `sample.pdf`, known nit); WebKit verify_fixes 10/12 (the two WT-02 print checks headless WebKit can't run, known); typeahead Ctrl K + "layer" out of order 2/20 in WebKit (known, as on 1 Dec; Firefox clean on re-run). Two of my setup gaps, not product faults: Sangam's back-channel address missing on the fresh database (sangam 17/18 × 3 → 18/18 × 3 once set; `start-sangam.sh` now sets it), and the `/tmp/p35` fixtures for `session_path_probe.py` (0/0 → 11/11 × 3).
- **WT-34 positive control:** session_path decides "opened" by the words on the forbidden file, so the fixtures now carry them ("SECRET OF PERSON A", "SERVER-SIDE PDF"), and the same file uploaded legitimately does show the words; the probe also counts desk cards independently.
- **Sign-off: held on WT-39** (see PHASE-1-SIGNOFF.md).
- **14 Dec, WT-37 re-check on 80948c0a:** still open. New `wt37_probe.py` (turned page, Find "Line 5:"): the current hit is drawn level at the left (x 0.15 of the page, 64×14 px) instead of upright at the right, the same in Chromium, Firefox and WebKit. Patch 44 (Foundation, in progress) has nothing for it yet.
- **14 Dec, WT-29 and WT-33 on 80948c0a:** both still open. holds_probe's Merge card (rich.pdf + layered.pdf) still reads "layered.pdf: none of what is left out"; typeahead in WebKit lands "layer" out of order 2 in 20.
- **14 Dec, design pass on 80948c0a (Chromium):** `shots.py` desktop, tablet and phone × the six themes, 91 shots, no notes; contact sheets show no layout faults (`screenshots/d14-80948c0a-chromium-*-sheet.png`). Firefox and WebKit to follow.
- **14 Dec, design pass on 80948c0a (Firefox, WebKit):** 90 shots each, no notes, no layout faults. At tablet size Firefox gets the desktop layout (Playwright can't make Firefox a mobile device, so the portal sees a narrow desktop window, as before); in it the Settings theme cards wrap tightly and the page bar is crowded but nothing is hidden or overlaps. Contact sheets `screenshots/d14-80948c0a-{firefox,webkit}-*-sheet.png`.
- **14 Dec, speed on 80948c0a** (`perf.py`, Chromium, 2-core sandbox, fresh portal each run; medians, ms): 1 person first page **506**, next 109, jump 379; 10: first 5,234, next 564 (p90 1,072), jump 1,962; 20: first 9,266, next 2,432 (p90 6,352), jump 5,958. No errors; 161–173 MB per worker; gateway 349 MB at 20. Against the last recorded run (1: 430/66; 10: 3,359/638; 20: 10,350/2,906) it moves both ways — within this sandbox's noise; nothing to raise. Real numbers belong to the Phase 2 server.
- **14 Dec, D-247 probes ready** (for Web's build of patch 44):
  - `wt36_probe.py` (WT-36 / W-10 (b)): footer "Saved in this browser"; Night paper kept in the browser's storage; nothing on the server; kept after sign-out and sign-in in the same browser; the default in another browser. **On 80948c0a it reproduces WT-36** (footer "Changes save automatically", nothing in local storage, Light after sign-in again): 4/7, as expected before the change.
  - `w11_probe.py` (W-11): **already holds on 80948c0a.** Shipped settings 30 min idle and 8 h; on a portal with the cap set to 90 s and a 10 min idle limit, a busy session ends at the cap and is warned first ("Your session is about to end — A session lasts at most 8 hours…"). Note only: the warning's "8 hours" is fixed text, not read from the setting (correct as shipped; wrong only if an operator changes the cap).

## 14 Dec — dry run: platform/web 80948c0a + platform/foundation a831a596 (Reader main 5b1efb8, patch 44) — local merge, NOT Web's build
- **WT-39: a clean build passes** with nothing switched off (no `-p:NuGetAudit=false`): restore clean, no NU1903; 0 warnings, 0 errors. `Components.Web` is 10.0.16.
- Tests: Reader 546 (+10 skipped), Hosting 206, WebUi 61, MobileUi 16, Web 235; check-package PASS.
- `wt36_probe.py` × Chromium, Firefox, WebKit: 5/7 each. The footer says "Saved in this browser" and nothing is written on the server, **but nothing is kept in the browser yet** (local storage empty; Light again after sign-out and sign-in). Expected: the portal's `IAppearanceStorage` (browser storage) is Web's piece of D-247. **For Web:** if the portal's build takes patch 44 without that piece, the footer would promise something the portal doesn't do; keep them together.
- The real re-test (and the sign-off move under D-249) runs on Web's own head when it lands.

## 14 Dec — dry run with patch 45: platform/web 80948c0a + platform/foundation f90c4bb2 (Reader main 172d177) — local merge, NOT Web's build
- Clean build (no `-p:NuGetAudit=false`): 0 warnings, 0 errors; published `/tmp/pubdry45`.
- **WT-37 fixed here:** `wt37_probe.py` 3/3 × Chromium, Firefox, WebKit (the hit on a turned page is upright on "Line 5:" at the right).
- **WT-29 fixed here:** the Merge card now reads "layered.pdf: nothing is left out" (was "none of what is left out").
- **WT-33 fixed here:** `typeahead_probe.py` (20 tries, no gap) 22/22 × Chromium, Firefox, WebKit (WebKit was 18/20).
- To confirm on Web's own head with WT-36 (browser storage is Web's piece), WT-38 and the full regression.

## 14 Dec — platform/web 2d2205c3 (patches 44 and 45; Reader main 172d177)
- **WT-39 fixed:** clean restore (no NU1903) and `dotnet build -warnaserror` with nothing switched off: 0 warnings, 0 errors. Tests: Reader 546 (+10 skipped; one test failed once in 4 runs, passed 3 times alone — the flaky one Web reported to the Foundation), Hosting 206, WebUi 61, MobileUi 16, Web 254. Published `/tmp/pub30`; check-package PASS.
- **WT-36 fixed (W-10, D-247):** `wt36_probe.py` 7/7 × Chromium, Firefox, WebKit — footer "Saved in this browser"; Night paper kept in localStorage under `chvd.appearance.<account hash>.theme`; nothing on the server; still Night paper after sign-out and sign-in; the same person in another browser gets the default. (Probe fixed to compare case-insensitively: the value is "Dark".)
- **WT-38 fixed (D-249 (a)):** `at44_browser_back.py` passes in Chromium and WebKit.
- **WT-37, WT-29, WT-33 fixed (patch 45):** wt37 3/3 × 3; Merge card "layered.pdf: nothing is left out"; typeahead 22/22 × 3.
- **W-13 (the engine on the portal) passes:** `w13_engine_probe.py` 8/8 — the first document starts an engine for its person; another person gets their own; **B-42's crafted file (form-field tree 25,000 levels) no longer takes the session down**: it opens and draws, and Protect's signature check on it runs in the engine (on 3 Dec, before the engine, the same file ended the person's worker with a stack overflow); A is untouched; engines stop when unused (~20 s for a light one, ~95 s for the crafted file's 820 MB one) and start again on demand; all go at sign-out. **For Phase 2:** one crafted file holds ~820 MB in its engine for ~1½ min — size the 40-person server for it.
- **D-205 (5) (sign-in limited to named accounts) passes:** 5600 portal restarted with `Sangam__AllowedSubjects__0=nobody-allowed-here`; `sangam_signin.py` registers a new Sangam account, Sangam signs it in and returns to the portal, and the portal refuses at the callback: "This portal isn't open to your account yet." on the sign-in page (`sangam-2-final.png`), no worker folder created, one "Sign-in refused" log line. Not covered: an allowed account getting in (Web's script makes a new account each run); the open default is covered by the regression's Sangam runs.
- **W-11 passes** on this head too: `w11_probe.py` 4/4 (shipped 30 min / 8 h; a busy session ends at a 90 s cap with a warning first).
- **Full regression queue (115 items, `/tmp/pub30`) — clean.** Only known items: arrange_signout 15/16 × 3 (Web's test expects `sample.pdf`), WebKit verify_fixes 10/12 (the two WT-02 print checks headless WebKit can't run). Plus the items that ran nothing in the queue, run by hand:
  - `mark_position` (M-27): Chromium 16/16 worst 0.0 px / 0.4 %; WebKit 26.6 16/16, 0.9 px / 0.4 %; **old WebKit 17.4** 16/16, 0.9 px / 0.4 % (reinstalled today); Firefox 15/16, 0.9 px / 0.5 %, its one unfinished case is OBS-1. `zoom_tools` in WebKit 17.4: 4/4. (New `mpsum.py` in the repo.)
  - `reload_tabs` 12/12 × Chromium, Firefox, WebKit after two probe fixes (not product faults): its second-tab wait was inside a comment (the tabs now arrive ~1.4 s after the page, with the engine), and its memory check now waits for the worker, which stops ~6 s after the signed-out page (with the engine, documents' memory is in the engine, not the worker). On 80948c0a the old script passed 11/11.
- **Correction to 13 Dec (80948c0a):** that queue's `mark_position` and `reload_tabs` ran nothing (missing summariser and fixture after the container replacement) and old WebKit wasn't installed, so "regression clean" that day was overstated for those items. Both run clean on 2d2205c3 above.
- **Sign-off moved to 2d2205c3** (PHASE-1-SIGNOFF.md).

## 14 Dec — platform/web 3f9b039a (W-1: memory groups for the gateway, each worker and each engine)
- Clean build (nothing switched off): 0 warnings, 0 errors; tests Reader 546 (+10 skipped), Hosting 206, WebUi 61, MobileUi 16, Web 263; `/tmp/pub31`; check-package PASS.
- **This sandbox is cgroup v1** (no v2 tree, nothing delegated), so only W-1's fallback can be tested here; the groups themselves (limits enforced, an engine ended alone) are for the real host (W-5, Phase 2). **Fallback as claimed:** the gateway logs once "Memory groups: off (no cgroup v2 tree); processes run under their heap caps only", each worker once "this process isn't in a worker's group"; nothing fails. `w13_engine_probe.py` 8/8 (engines, B-42 contained, unused engines freed, all gone at sign-out). Note only: one warning per worker start (up to 40 on a busy host without the setup) — the runbook's W-1 check after install catches it.
- **Full regression (115 items, `/tmp/pub31`) clean.** Known only: arrange_signout 15/16 × 3 (Web's test expects `sample.pdf`), WebKit verify_fixes 10/12 (print checks headless WebKit can't run). By hand: `mark_position` Chromium 16/16 (0.0 px, 0.4 %), WebKit 26.6 16/16 (0.9 px, 0.4 %), WebKit 17.4 16/16 (0.9 px, 0.4 %), Firefox 13/16 with 3 unfinished cases (OBS-1, top of its usual 1–3); `reload_tabs` 11/11 × 3; `zoom_tools` WebKit 17.4 4/4. Every other line had checks.
- **Sign-off moved to 3f9b039a.**
- Next: patch 46 (Reader main 52ad1de, D-253) when Web pushes it — WT-36 again with the greeting name kept in the browser and the footer "Appearance is saved in this browser" (`wt36_probe.py` now accepts either wording).

## 14 Dec — platform/web 3025f37a (patch 46, Reader main 52ad1de, D-253)
- Clean build: 0 warnings, 0 errors; tests Reader 546 (+10 skipped), Hosting 206, WebUi 61, MobileUi 16, Web 264; `/tmp/pub32`; check-package PASS.
- **WT-36 closed on this head:** `wt36_probe.py` (now with the greeting name) 10/10 × Chromium, Firefox, WebKit — footer "Appearance is saved in this browser"; Night paper and a Tamil greeting name ("அருண் Tester", set in Settings › Language) kept in the browser's storage; both still there after sign-out and sign-in; the same person in another browser gets neither (nothing on the server).
- **Targeted regression** (patch 46 changes only which settings go to the browser and the footer's words; Web ran its whole browser set on this head): flows 13/13 × Chrome, Firefox, WebKit; sangam_signin 18/18; wt35 12/12 (Chromium desktop, WebKit phone); p36 32/32; at50 14/14; session_path 11/11; wt37 3/3 — all clean. The full queue ran clean on 3f9b039a a few hours earlier.
- **Sign-off moved to 3025f37a.** No open WT bugs.

## 15 Dec — platform/web 0e7da2be (patch 47, Reader main 263d085, D-255)
- Clean build: 0 warnings, 0 errors; tests Reader 546 (+10 skipped), Hosting 220, WebUi 61, MobileUi 16, Web 264; `/tmp/pub33`; check-package PASS.
- New `find_probe.py`: **N-8 passes** (selected words come into Find highlighted; typing replaces them) × Chromium, Firefox, WebKit — on 3025f37a the same check fails, so it's patch 47's change; **AT-53 passes** (the count shows within 2 s) × 3; **M-36 passes**: "page" typed straight after Ctrl F (no gap and 80 ms) lands whole in the box, nothing to the page, 10/10 × 3, and 10/10 in Chromium with the CPU slowed 6x.
- **New: WT-40 (Low)** — Ctrl F after a search reopens with the old words and the cursor at the end, so typing adds to them; older than patch 47 (also 3025f37a). Decision item 6, lean (a) highlight them.
- W-3/W-4 not on this head yet (Web builds them next).
- **Full regression (115 items, `/tmp/pub33`) clean** — run 15 Dec 00:35 to 01:17 IST up to item 63, stopped by the usage pause, resumed 21 Dec 15:45 IST from item 64 on the same build and environment. Known only: arrange_signout 15/16 × 3, WebKit verify_fixes 10/12 (print). By hand: `mark_position` Chromium, WebKit 26.6 and WebKit 17.4 16/16 (worst 0.9 px, 0.4 %), Firefox 15/16 (one OBS-1 case); `reload_tabs` 11/11 × 3 (Firefox's queue run stopped early, OBS-1; 11/11 twice by hand); `d223` Firefox missed "picking a lock combines the desks" once in the queue (the combined file was written; the status line wasn't read in time), then 7/7 three times — a one-off.
- **Sign-off moved to 0e7da2be.** Open: WT-40 (Low; decision item 6, lean (a)).

## 21 Dec — platform/web 1d946b87 (W-3, W-4, W-6 on patch 47)
- Clean build (nothing switched off): 0 warnings, 0 errors; Reader 546 (+10 skipped), Hosting 220, WebUi 61, MobileUi 16, Web 293 (`CrashLedgerTests` 17, `CrashLedgerGatewayTests` 4); `/tmp/pub34`; check-package PASS.
- **W-3 passes end to end** (new `w34_probe.py`, Chromium; the person's worker ended with SIGKILL from outside): after each death W-2's "Your documents were closed" still comes first; with four deaths in a minute, "Start again" gives **"The reader is taking a short break"** with the seconds left (503, Retry-After); another person opens a document meanwhile; the page brings the person back by itself ~20 s after the last death, no click. (With three, the 5 s wait has usually passed by the time Start again is pressed, so the page is rarely seen — by design.)
- **New: WT-41 (Low)** — the break page gives the time in UTC. DECISIONS item 7, lean (a) drop the clock time.
- **W-4 not shown end to end yet.** Ending the engine twice while it read B-42's deep file (mid-read, memory past 300 MB) was logged twice as "Engine stopped (stopped)" but not counted against the file: a renamed copy opened, with no "stopped the portal's reader twice". The ledger only links a death to a file's fingerprint when the request names the file's path; the memory-heavy part of that file probably runs in a job engine (bytes, no path), so my kill carried no fingerprint. W-4 is covered by Web's unit tests with real workers; asked Web (through the coordinator) for a way to make a fingerprinted engine stop on the portal. W-6 (the worker's kernel cap) needs cgroup v2: real host (W-5).
- **Full regression (115 items, `/tmp/pub34`) clean** (resumed once after the session idled). Known only: arrange_signout 15/16 × 3, WebKit verify_fixes 10/12 (print). By hand: `mark_position` Chromium, WebKit 26.6, WebKit 17.4 16/16 (worst 0.9 px, 0.4 %), Firefox 15/16 (one OBS-1 case); `reload_tabs` 11/11 × 3. `d223` Firefox missed "picking a lock combines the desks" in this queue and in the 0e7da2be one (the combined file was written both times; the status line wasn't on screen yet when read) — **a probe timing fault, fixed**: it now watches for the line up to 5 s; 7/7 three times.
- **Sign-off moved to 1d946b87**, with W-4 not yet shown end to end (covered by Web's unit tests with real workers; question with Web) and W-6 for the real host. Open: WT-40, WT-41 (Low).

## 22 Dec — dry run: platform/web 1d946b87 + platform/foundation 5f150601 (Reader main a14b137, patch 48, D-259) — local merge, NOT Web's build
- Clean build (NuGet audit on): 0 warnings, 0 errors.
- **WT-40 passes here:** `find_probe.py` (its WT-40 line is now a check) × Chromium, Firefox, WebKit — Ctrl F after a search brings the old words back highlighted, and typing replaces them; N-8, M-36, AT-53 still pass.
- To confirm on Web's own patch 48 head, with the regression. WT-41 is with Arun as Web's W-16.

## 22 Dec — platform/web 2c8bd0d3 (patch 48, Reader main a14b137, D-259)
- Clean build (NuGet audit on): 0 warnings, 0 errors; Reader 547 (+10 skipped), Hosting 224, WebUi 61, MobileUi 16, Web 293; `/tmp/pub35`; check-package PASS.
- **WT-40 fixed:** `find_probe.py` × Chromium, Firefox, WebKit, all checks pass (Ctrl F after a search brings the old words back highlighted; typing replaces them; N-8, M-36 at full speed and with the CPU slowed 6x in Chromium, AT-53 still pass).
- Branch `platform/web-test` shared files refreshed to this head (everything outside docs/web-test and tests/web-test).
- **Full regression (115 items, `/tmp/pub35`) clean** — the cleanest run yet: only arrange_signout 15/16 × 3 (Web's test expects `sample.pdf`) and WebKit verify_fixes 10/12 (print checks). `mark_position` 16/16 in all four engines, Firefox included (worst 0.9 px, 0.5 %); `reload_tabs` 11/11 × 3; d223 Firefox 7/7 with the fixed probe. CI on `platform/web-test` green after the refresh.
- **Sign-off moved to 2c8bd0d3.**

## 23 Dec — platform/web d56ea67f (WT-41, W-16 (a), D-260)

- One-line change in `GatewayRelay` (break page drops "(at HH:mm:ss UTC)") plus a Web test that it says no "UTC".
- **Clean build with NuGet audit on:** 0 warnings, 0 errors. Tests: Reader 547 (+10 skipped), Hosting 224, WebUi 61, MobileUi 16, Web 293. Published `/tmp/pub36`; check-package PASS.
- **WT-41 fixed:** `w34_probe.py` (new check) — four worker deaths in a minute → "The reader is taking a short break … It will be ready in 18 seconds; this page tries again by itself." No clock time, no "UTC"; 503 with Retry-After; another person unaffected; back by itself ~20 s after. W-4 end to end still not shown (as before; awaits the Foundation's W-17 (a)).
- Branch shared files refreshed to d56ea67f.
- **Full regression (115 items, `/tmp/pub36`) clean** after by-hand re-runs:
  - Known only: arrange_signout 15/16 × 3 (Web's test expects `sample.pdf`); WebKit verify_fixes 10/12 (print checks).
  - WebKit zoom_tools 3/4 in the queue (resize measured [0, 0]); by hand 4/4 three times in a row → one-off. Today's change touches only the break-page text.
  - Firefox (OBS-1): mark_position 15/16 in the queue (one unfinished case), 16/16 by hand. reload_tabs stopped after 4 checks in the queue and in two by-hand runs, then 11/11 on the third by-hand run. Chromium and WebKit 11/11 in the queue. Same pattern as before (Firefox load events under Playwright), but flagged: 3 short of 4 runs is more often than on earlier heads; I'll watch it on the next head.
  - mark_position 16/16 in Chromium, WebKit 26.6 and WebKit 17.4.
- CI on `platform/web-test` 7204422d: every job that ran passed; both macOS jobs never got a runner (GitHub capacity — Web's own run on d56ea67f hit the same and passed on re-run). After six re-runs (macOS runners busy overnight) **the whole run is green** (23 Dec 04:54Z).
- **WT-41 closed. Sign-off moved to d56ea67f.**

## 25 Dec — dry run: patch 49 (Reader main b3edb68, D-261) merged locally onto platform/web d56ea67f

- Local merge of b3edb687 into d56ea67f (`/home/claude/wt-dry`, b1f25277): clean, 17 files (W-17 engine ledger, AT-55 shell switch, N-9 viewer selection/Find).
- Clean build with NuGet audit on: 0 warnings, 0 errors. Tests: Reader 547 (+10 skipped), **Hosting 237** (+13 for W-17), WebUi 61, MobileUi 16, Web 293. check-package PASS (`/tmp/pubdry49`).
- `w34_probe.py` on a side portal (6097): W-2, W-3 and WT-41 all pass as on d56ea67f.
- **W-4, Foundation half now works:** after two SIGKILLs of the engine while the deep file (B-42, 25 000 levels) opened, the page says "This file stops the reader each time. It may be damaged or made to attack the reader." (W-17: the death now carries the file's fingerprint.)
- **W-4, gateway half not yet:** the same file uploaded again under another name is not refused with Web's "This file stopped the portal's reader twice, so it isn't opened again in this sign-in." Expected: Foundation's build log says "For Web: a job's death now reaches `Died` with a fingerprint … so the gateway can keep job refusals as it keeps viewing ones" — Web's wiring, due in Web's patch 49 head. Re-test there.
