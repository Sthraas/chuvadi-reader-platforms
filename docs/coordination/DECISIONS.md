# Programme decision log

Arun handed the calls to the coordinator on 6 Nov 2026 (05:21 IST). Every decision below was taken only after the chat laid out the options with pros and cons. Items marked **Arun** need his own answer (ownership facts, money, accounts).

## 6 Nov 2026 — Arun
- Web: no per-user server storage this release; users managed by Sangam; never change Sangam (it handles auth); sharing not in this release; TLS — ask the Vault chat whether Pezhai can issue certificates.
- Everything else follows the design handout.
- Separate chats for the mobile app UI and the web portal UI.
- Coordinator takes the calls, always after pros and cons.

## 6 Nov 2026 — coordinator
| # | Decision | Chosen | Reason (short) |
|---|---|---|---|
| D-01 | Package source | Reader's committed `ci/packages` feed; re-packing only as a check | Byte-identical to what Windows ships |
| D-02 | File model (F-1 / A-02) | Working path + write-back (option C) | Core untouched; zero Windows change; one hook for Android, Web, sandboxed Mac |
| D-03 | Web files | Session-only encrypted working copies, deleted on sign-out/session end/expiry; Save = browser download | Follows "no storage" |
| D-04 | Contracts project (F-2) | New `ChuvadiReader.Platform` | Clean, one csproj line |
| D-05 | Service registration (F-3, A-05) | Shared `AddChuvadiReader` kit; Windows switches; set-equality test kept | One list for five hosts |
| D-06 | Printing (F-4, A-04, Mac) | **Vector only** (Arun's rule). Windows: keep WpfPrintService for now. Mac: OS print panel fed the PDF itself. Linux: PDF as-is to CUPS, raster only as fallback. Android: PrintManager with the PDF. Web: browser print | OS components allowed; no rasterised printing |
| D-07 | Web form factor & keys (F-5) | Follow the browser | Same design on small screens; ⌘ on Mac browsers |
| D-08 | `IClipboard` vs `IImageClipboard` (F-6) | Keep both | No extra Windows edit |
| D-09 | Preview host for UI chats (F-7) | Yes, dev-only, never shipped | UI chats can test before hosts exist |
| D-10 | Foundation Group A existing-file edits | Approved (incl. A9 label, A10/A11 bug fixes) | Windows output identical except listed items; Arun's six Windows checks kept for final review |
| D-11 | Bug fixes from Mac chat (F1 drop types, F2 state folder, F3 atomic settings write) | Approved, applied centrally by Foundation | Bug fixes benefiting every platform |
| D-12 | Pdf packages in Core (F4 / P-01) | Individual 3.31.1 packages instead of the umbrella | ~6.7 MB smaller; deprecated packages out |
| D-13 | Sheets 2.0.1 | Pending — ask the Reader chat first | Avoid diverging from the Reader's Core |
| D-14 | Docs | Stay 1.1.0 until docs-v2.0.0 | Package report |
| D-15 | Mac host | Separate `ChuvadiReader.Mac`; direct download, signed + notarised, not sandboxed; App Store later; Immersive = ⌃⌘F host-side; Xcode workload pin kept | Path model works; native conventions |
| D-16 | Android host | Separate `ChuvadiReader.Android`; no host CSS on Ui class names (look built in Ui by Mobile UI chat) | No silent drift |
| D-17 | Android icon | Android chat builds a draft SVG master from Brand Assets, flagged for Arun | Unblocks Play assets |


## 6 Nov 2026 05:39 — Arun's answers
- Domain: probably chuvadi.in. Bundle ID / app ID decided before release, on the final domain; placeholders until then.
- Publisher: Sthraas Intelligence Pvt Ltd. Google Play and Apple Developer accounts are created after the company is registered; until then unsigned/test builds only.
- E2E server: at the very end. Sangam client registration: when Sangam goes to production (test against a local Sangam meanwhile).
- App icon: coordinator approves the draft if it matches Brand Assets; Arun may change it before the final release.
- Mac test on a friend's Mac: once everything is ready.
- TLS: our own C# ACME client for Let's Encrypt (Pezhai has a private CA only, not production-proven yet).
- Merge plan (a): Foundation edits land in arunshivab/chuvadi-reader first (PR, Arun merges after Windows checks). **Concentrate on speed** — move fast, and startup performance is a priority in every code change.
- Sheets 2.0.1: the Reader chat does the move.
- Library: release order fonts 1.1.0 → markup 1.1.0 → docs 2.0.0 → layout tags; re-pin Layout.Pdf off 3.30.2; the package report's leans on items 3–16 accepted; log PDF-09 as open.

## 6 Nov 2026 — coordinator (cont.)
| # | Decision | Chosen |
|---|---|---|
| D-18 | Foundation Group B (write-back) | Approved |
| D-19 | Foundation Group C; gating | Approved; HIDE what a platform can never do; LOCK only library-gated items |
| D-20 | Web wording for device-only lines | "Processed on the Chuvadi server · encrypted · only you can see it. Your files are removed when you sign out." Status bar as the handout |
| D-21 | "Show in folder" on desktop | Wire it (it's in the handout's Document menu) |
| D-22 | Windows raster printing | Known existing gap; move to Chuvadi.Print vector XPS (rc.3) when released |
| D-23 | Mac menu bar command source | Foundation kit fills IAppCommands from ShellService |


## 6 Nov 2026 06:00 check-in — coordinator (from the options files on each branch)
Each decided on the chat's own pros and cons. Delivered to the chats at the next check-in.

### Web (`docs/web/DECISIONS-PENDING.md`)
| # | Item | Decision |
|---|---|---|
| D-24 | W-02 isolation | Per-person worker process behind our own Kestrel gateway (contains Pdf A/B to one person, no Core edits) |
| D-25 | W-03 TLS (doc outdated) | Our own C# ACME client for Let's Encrypt, auto-renew, hot reload — Arun agreed 05:39 |
| D-26 | W-05 hooks H0–H9 | Not applied separately: Foundation merges every MainLayout/existing-file hook (Web H0–H9, Web-UI, Mobile-UI) into ONE combined patch, checks desktop pixel-identical, then applies |
| D-27 | W-08 certificate signing on the portal | (a) off now; (c) Sangam's e-signature ceremony later |
| D-28 | W-09 working copies at rest | (b) tmpfs (RAM, size-limited) for working copies + (a) LUKS volume for anything that touches disk; (c) per-session app encryption later |
| D-29 | W-10 settings across sessions | (b) appearance settings only in the person's browser storage |
| D-30 | W-11 session expiry | 30 min idle, 8 h absolute; a warning 5 min before idle expiry offering to download open work |

### Web portal UI (`docs/web-ui/OPTIONS-FOR-COORDINATOR.md`)
| # | Item | Decision |
|---|---|---|
| D-31 | U-1 texts made untrue by no storage | Keep pitch and status "encrypted at rest" (true with D-28); change only promise 1 → "Files live only for your session, then are wiped" and promise 3 → "Sign out and your files are gone from the server" |
| D-32 | U-2 portal on narrow browsers | (a) reuse the Mobile UI phone/tablet components; chrome = form factor + portal additions when Kind == Web |
| D-33 | U-3 Sangam gate | (a) desktop component; hook deferred until a desktop Sangam client exists; keep the gating list as the handout |
| D-34 | U-4 sign-in form | (a) the Sangam ID is a login hint, no password field on our page (if Sangam supports login_hint; else report) |
| D-35 | U-5 account menu | Account settings → Sangam's own page; desktop-app URL is config (placeholder https://chuvadi.in/download); add `Unit` to IAccount (Foundation) for "· Records" |
| D-36 | U-6 theme toggle and version on the portal | (a) keep both |
| D-37 | U-7 server status dot | Yes, blue `server` class on the dot when ServerSide |
| D-38 | U-8 account card position | (a) one position |
| D-39 | F-1 WebKit 0.5 px dividers vanish | Bug fix approved in direction; Foundation proposes the exact CSS with a Windows pixel check, in the combined patch |

### Mobile app UI (`docs/mobile-ui/OPTIONS.md`)
| # | Item | Decision |
|---|---|---|
| D-40 | MU-1 phone shell hook | (a) `@if (Shell == Phone)` in MainLayout — via the combined patch (D-26) |
| D-41 | MU-2 / MU-3 / MU-4 | (a) CSS on data-shell; actions by Ctrl K command id; touch via mobile.js — real-device check on the Android emulator |
| D-42 | MU-5 pen draws, finger pans | (a) reader.js hook on pointerType — in the combined patch |
| D-43 | MU-6 tabs on phone | (a) tap the title → Tabs sheet |
| D-44 | MU-7 phone landscape | (b) icon-only 56 px bottom bar, 48 px app bar |
| D-45 | MU-8 phone Home/Library/Settings | Not designed: Mobile UI chat brings two layout options per screen with mock screenshots and pros/cons before building |
| D-46 | MU-9 | Protect FAB = Save redacted copy; add the small Bench desk-counter hook (combined patch) so the tablet counter shows desks |
| D-47 | MU-10 phone title | File name |
| D-48 | TabsService.RestoreAsync duplicate tabs | Bug fix approved — skip a saved path already open (combined patch) |
| D-49 | Android host fixes from Mobile UI | Android chat: link the scoped styles CSS, link mobile.css, remove host tablet CSS/traffic rule/safe-area padding/data-form-factor writer, register IAppLifecycle with BackRequested |

### Foundation (`docs/foundation/STARTUP.md`)
| # | Item | Decision |
|---|---|---|
| D-50 | S1 ReadyToRun publish for Windows | Yes (−80 ms, no code change). Same for every desktop host where supported |
| D-51 | S3 profile first render | Yes, on Arun's machine via measure-startup.ps1 -ReadyToRun at his Windows check |
| D-52 | S4 clock re-renders whole shell every second | Fix: render only the clock span (combined patch) |
| D-53 | S2 composite R2R / PGO | Measure after S1; decide on numbers |

## Blocked on Arun
- **PR to arunshivab/chuvadi-reader:** the Foundation branch `platform/foundation-pr` (PR text in `docs/foundation/PR-DESCRIPTION.md`) is ready in the private repo, but neither the chat nor the coordinator can push to your public repo (access blocked). You push it and open the PR, then merge after the six Windows checks.


## 6 Nov 2026 15:40 — coordinator (delivered to all seven chats)
| # | Item | Decision |
|---|---|---|
| D-54 | chuvadi-pdf 3.31.2 released (fixes Pdf A and Pdf B, signing, named-destination links, non-zero MediaBox rendering) | Every platform moves to 3.31.2. Foundation packs it from the unchanged tag v3.31.2 into ci/packages with SHA-256s, until Arun's own copies are in chuvadi-reader. Fonts stays 1.0.0 unless pros/cons say otherwise |
| D-55 | Pdf A / Pdf B web blockers | Cleared once Web runs on 3.31.2 |
| D-56 | Combined hook patch (D-26) scope | Also includes Mac Catalyst fixes (CertificateSignService.cs:117, PasswordService.cs:185 check IsMacCatalyst) and adding the Mobile UI / Web UI test projects to Platforms.slnx |
| D-57 | Mac print fidelity | Flatten forms/annotations before handing the PDF to the OS print panel (still vector); font-embedding library ask via coordinator |
| D-58 | Mac bundle size (519 MB) | Size breakdown + options with pros and cons first |
| D-59 | Android A-10 home greeting showing the Android user id | Show no name until the person sets one (prefer IAccount on Android, no Core edit) |
| D-60 | Web branch rebase push | --force-with-lease on platform/web approved (own branch) |

## Waiting for Arun's final check
- Mac bundle ID (provisional `in.sthraas.chuvadi.reader`) and Android application ID (placeholder `in.chuvadi.reader`): both permanent once released; depend on the domain and Play/Apple accounts Arun owns.
- Which Play developer account publishes (Sthraas or imagiQa).
- App icon master (draft to be reviewed).
- Six Windows checks after Foundation Group A (in `docs/foundation/HANDOFF.md`).
- Pdf 3.31.2 released 6 Nov: the server fixes A and B are in; Web clears that blocker once on 3.31.2.
- Library coordinator asks (Arun's files): the 8 MB CAD PDF for PDF-09; any file still showing corrupted uncropped pages after Scrub on 3.31.2.

## 6 Nov 2026 23:55 — coordinator (delivered to all chats)
| # | Item | Decision |
|---|---|---|
| D-61 | MU-8 phone screens | Off-document bar = 4a (Home · Library · Tabs · Settings); Home B; Library both views, opens per Default view; Settings A (section list) |
| D-62 | Android-found Mobile UI bugs | Fix swipe pointercancel, phone Fit page width, long-press pan; switch H-1/TouchSupport to IPlatformInfo (F-4) |
| D-63 | U-9 sign-in page | Only "Continue with Sangam" + desktop-app line (Sangam ignores login_hint); Sangam pre-fill = ask for Arun |
| D-64 | U-10 / U-11 | Account block at the foot; Web wording for Home lines in Foundation's second patch |
| D-65 | Web account unit | Request org.current scope |
| D-66 | Bug fixes F-2 (greeting full stop), F-3 (OpenDocumentService queue), L-8 (respect "no printing" everywhere) | Approved; Foundation second patch |
| D-67 | Linux L-5/L-6/L-7 | PDF as-is to CUPS; GTK dialog then Chuvadi.Print.Ipp; no single instance now (programme item for Arun) |
| D-68 | Kit fallback save folder; Chuvadi.Print/.Ipp rc.2 in ci/packages | Foundation adopts centrally |

## For Arun (new)
- Library asks to pass on: Mac L-1 (embed missing fonts, subset, ToUnicode) and L-2 (flatten using each annotation's Print flag) in `docs/mac/LIBRARY-ASKS.md`; Linux: release Chuvadi.Print.Pdf.Raster, a font inspector for the print router, IppJobTicket "printer default".
- Sangam ask (your call, Sangam rule): pre-fill the sign-in Identifier from login_hint.
- Single-instance app (open file as a new tab in the running app) — programme-wide behaviour change incl. Windows.
- Licence for the Linux package metadata (repo has no licence file).
- Delete branch `platform/linux-probe` (finished temporary branch; deletion blocked for the coordinator).

## 7 Nov 2026 00:55 — Arun
- GitHub access option A: Claude GitHub app on Arun's personal account for chuvadi-reader; chats push branches and open PRs, Arun merges.
- Sangam login_hint pre-fill: Arun takes a write-up to the Sangam chat himself.
- Single instance (tabbed) approved programme-wide.
- Licence: proprietary, final. Free for everyone, never open source.
- Check-ins every 30 minutes.

## 7 Nov 2026 01:00 — coordinator
| # | Item | Decision |
|---|---|---|
| D-69 | Single-instance design | Foundation designs an IAppInstance kit contract with per-host options (Windows pipe, Linux D-Bus/socket, Mac native, Android singleTask/OnNewIntent); must not slow first launch |
| D-70 | LICENSE + EULA | Foundation adds proprietary LICENSE and EULA draft (marked for Arun's legal review); all package metadata uses it |
| D-71 | Owner-password printing gap | Wait for chuvadi-pdf 3.32.0 PDF-16 |
| D-72 | Web worker isolation / VM size | (a) same service account for launch; 16 GB / 8 vCPU for ~40 concurrent; restarts at quiet hours with a banner |
| D-73 | Mac size option 2 (−111 MB, +0.3 s startup) | Rejected — startup priority; do option 1 now, option 3 when libraries are trim-annotated |
| D-74 | Phone Redact fit-width hook; Shelf landscape peek | Approved; keep |
| D-75 | Web UI phone account block; Portal status-bar spans; PortalLinks 2 args; CI Node 24 actions | Approved; Foundation's next combined patch / Web host |

## 7 Nov 2026 01:35 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-76 | Web sign-in page + 2-arg PortalLinks route | (a) Foundation carries them in its next combined patch (updating its preview/test copies); Web applies web-12a-ready after |
| D-77 | EULA in the app | Foundation adds the EULA as a Ui page; About › Licences row links it |
| D-78 | Home drop zone does nothing on portal/mobile | Foundation brings options (Ui drop → upload via platform layer vs hide/reword) |
| D-79 | U-13 portal terms wording | (a) plain "Terms of use" link; click-through/tick-box are Arun's legal call; /terms readable before sign-in |
| D-80 | Mobile UI H-8 (Reader re-render) | Into Foundation's combined patch, reusing the Reader's re-render helper |
| D-81 | Android host failures seen by Mobile UI | Android chat checks/fixes: .docx/.xlsx open (library-blocked if Layout), Share, Save as PDF, back on API 35 tablet, keyboard over Find, garbled typing |

## For Arun — legal (from the Foundation's LICENSE/EULA draft)
1. Copyright holder: packaging lists Dr. Arun Shiva B; for Sthraas to license Chuvadi it should own the code (an assignment from you to Sthraas).
2. LiPicons icons are © imagiQa with no licence: Sthraas needs written permission from imagiQa to ship them.
3. Governing-law city and legal contact for the EULA.
4. Keep the "not a medical device" clause in the EULA?
5. Web portal needs its own Terms of Use and a privacy notice (DPDP Act) — and whether sign-in implies acceptance (click-through/tick-box) or just a link.

## 7 Nov 2026 02:05 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-82 | Arun's legal answers relayed | Copyright Sthraas Intelligence Pvt Ltd everywhere (incl. LiPicons, via Arun's later assignment); Ahmedabad jurisdiction; keep medical-device clause; Foundation drafts EULA, portal Terms, DPDP Privacy Notice, cookie/storage notice, third-party/font notices, Play data-safety — all "DRAFT, counsel review" |
| D-83 | Single instance | W-A + L-A + F-1 (Foundation's recommendation); multi-file drop opens each in a tab |
| D-84 | .NET runtime notices | (a) host supplies one extra notices text shown on the Licences page |
| D-85 | Android Back closes card (P-06) | Into Foundation's combined patch |
| D-86 | Web next steps | /terms and /privacy before sign-in; apply web-12a-ready after Foundation; write TEST-PLAN.md |

## 7 Nov 2026 04:30 — Sheets 2.0.2 (relayed by Arun from the library coordinator)
Released: tag sheets-v2.0.2. Fixes: relationship targets with ./ or .. now open (as Excel does); a missing workbook or sheet part throws XlsxFormatException (was FileNotFoundException); a text cell with a missing or out-of-range shared-string index marks the file damaged (XlsxFormatException) instead of showing the index as text. Supersedes 2.0.1 as the Reader's target (package report section 3B); the 1.1.2 → 2.0.x breaking changes in that report still apply. Package list and SHA-256 are in the Sheets chat's project.

Options considered:
- (a) Platforms stay on what chuvadi-reader main pins (1.1.2 today) and pick up 2.0.2 when the Reader chat moves main and the Foundation rebases. Pros: no edit to an existing file (Core.csproj is Reader-owned); no second copy of the namespace and API migration; no merge clash with the Reader chat. Cons: platform Excel viewing keeps the 1.1.2 behaviour until then.
- (b) Foundation bumps Chuvadi.Sheets in Core.csproj inside its combined patch. Pros: platforms get the fixes now. Cons: edits a Reader-owned existing file; the 2.0 namespace change (Chuvadi.Sheets.Excel → Model) and Zip obsoletion need code changes in Core the Reader chat is also making; certain merge conflict.

| # | Item | Decision |
|---|---|---|
| D-87 | Sheets 2.0.2 | (a). The Reader chat should target **2.0.2, not 2.0.1** (Arun relays). Platforms follow chuvadi-reader main; the Foundation adds the 2.0.2 .nupkg and its SHA-256 to ci/packages when it rebases on that change. Linux, Mac and Web carry Core's pin today; Android has no separate pin. |

## 7 Nov 2026 04:55 check-in — coordinator (browser back; all seven chats read)
| # | Item | Decision |
|---|---|---|
| D-88 | Mobile UI: Home search box position; Settings one-line summaries | Yes to both (handout 4a / Settings mock is final). Pros: screens follow the handout. Cons: two small phone-only hooks into existing files (Dashboard, Settings). Exact diffs to Foundation's combined patch with desktop pixel-identical proof |
| D-89 | Home drop zone on portal and mobile (DROP-ZONE-OPTIONS.md) | **C**: A (InputFile overlay + IDroppedFiles seam) on the portal only, B wording where DropFiles is false (Android). Web host sets DropFiles=false until A lands. Pros: the portal gets the designed drag-and-drop and loses the "browser opens the PDF and leaves the app" trap; Android stops promising a drop. Cons: most work of the four (still small). A and D rejected: A alone leaves Android promising a drop; D leaves the trap |
| D-90 | Actions cost (Arun: about $18 in a day; repo made public 04:46 IST) | Recommended to Arun: make the repo private again, because ci/packages publishes the Chuvadi library DLLs (Chuvadi is proprietary). Awaiting his A/B. Either way: Foundation proposes a workflow patch — docs-only pushes run nothing, per-push matrix Linux only, Mac/Windows/Android-emulator jobs manual only, cancel-in-progress per branch. No Mac/Windows/Android runs until the coordinator confirms |
| D-91 | Foundation PR | Coordinator add_repo for arunshivab/chuvadi-reader with push now succeeds; Foundation retries the push of platform/foundation-pr and opens the PR (never merges) |
| D-92 | Linux | Build accepted as complete (107/107 UI steps x64 locally; ARM64 last green on 833cea3). Linux Test chat opened; platform/linux takes only fixes the Test chat reports. ARM64 rerun when CI is confirmed |

## 7 Nov 2026 05:15 — Arun on the public repo
| # | Item | Decision |
|---|---|---|
| D-93 | Repo visibility and CI (replaces the hold in D-90) | Arun: the Chuvadi library and Reader repos are already public; the working repo stays public until the work is complete, then goes private; ci/packages stays as is. CI runs on public-repo minutes again (confirmed: 23:36 UTC runs started on all runners). Hold lifted: Android round 3, Mac verification run, Linux ARM64 rerun may go. Foundation's workflow patch keeps only (a) docs-only pushes run nothing and (d) cancel-in-progress per branch, because they save time; (b) and (c) dropped. Pros: free minutes, no history rewrite. Cons: costs return when it goes private — revisit D-90 (b)/(c) then |

## 7 Nov 2026 05:50 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-94 | Mobile UI hooks H-5 to H-12 and the PhoneShell slot (1a27cd6) | All into Foundation's next combined patch. Pros: phone/tablet follow the handout; H8/H9/H-12 are bug fixes (H-12: no sample recent files or watched folder on a fresh platform install, so the first-run box shows). Cons: several existing-file edits in one patch, covered by desktop pixel-identical proof, 0 warnings and all tests. Full removal of the sample data stays with the Reader chat (Arun to relay) |
| D-95 | PR #11 | Green on a12b14e; Foundation updates it after the next patch is green; coordinator tells Arun when it's ready for his checks |
| D-96 | Tablet/phone first-run tip "Ctrl K finds any file" | Touch wording on Tablet and Phone, keyed on form factor (the Android host always reports a keyboard); Foundation proposes the exact text |
| D-97 | Web UI U-15: Terms and Privacy in the account menu | (a) a small footer line, kept in About › Licences too. Pros: least change to the designed menu. Cons: small text. (b) two menu rows add rows the handout doesn't have; (c) is hard to find |
| — | Linux | Bug: on GNOME's close-only button layout, minimise and maximise still show; Linux chat fixing (the button layout must be followed exactly) |
| — | Web | The 04:55 message didn't arrive; resent at 05:50 with D-86, D-89 and D-93 |

## 8 Nov 2026 18:40 check-in — coordinator (restart after the 7–8 Nov stoppage)
| # | Item | Decision |
|---|---|---|
| D-98 | Wording "encrypted at rest" (portal status bar) and "encrypted working area" (draft terms) | Change both to accurate wording. Under D-28 documents live in memory only (tmpfs), are never written to disk, and swap is encrypted, but memory itself isn't encrypted. Status bar: "processed on the server · kept in memory only · only you can see it" (Web portal UI). Draft Terms and Privacy: "kept in memory only, never written to disk" (Foundation's legal drafts; still DRAFT for counsel). Pros: truthful, safer under DPDP, matches what the build does. Cons: differs from the handout's text, which predates D-28 (the kickoff allowed a wording change with pros and cons) |
| D-99 | Mac Test chat | Opened. Tests on GitHub macOS runners (public repo, free); real-Mac items stay in REAL-MAC-CHECKS.md for the friend's Mac |
| D-100 | Web Test chat | Opened. The Web plan is built (D-86, D-89 done; 142/142, CI green on 31b063e); starts from docs/web/TEST-PLAN.md. B5/B6 (domain, E2E) stay last |
| — | Stoppage | 7 Nov ~06:00 to 8 Nov 18:12 IST: usage limit, then subscription paused; Arun paid. Restart staggered to avoid hitting the limit again; check-ins now every 15 minutes (Arun) |

## 8 Nov 2026 19:00 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-101 | Linux: live change of the desktop's button layout | B: a "chrome changed" contract event so the top bar redraws immediately; diff to Foundation's next combined patch. Pros: the layout is followed exactly the whole time the app is open. Cons: one more contract member. A (applied only at start) leaves wrong buttons until restart |
| D-102 | Printing a file opened with its owner password | Still refused on every platform; the Linux chat's library ask (allow owners to print) goes to Arun, because the library is his |
| — | Linux Test | BUGS.md pushed (bd3a3a6): B-01 to B-13 sent to the Linux chat to fix, each with a test |
| — | Android | Round 4 done (e34d237); round 5 started (Back closes cards, double-tap on API 35, WebView version) |
| — | PR #11 | Green at 03406f0 on Windows, Ubuntu and macOS; waiting for Arun's Windows checks |

## 8 Nov 2026 19:15 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-103 | Web UI U-16: 12a sign-in pitch says "encrypted at rest" | (a) "…processed on our server, kept in memory only, and visible only to you." Same untrue claim D-98 fixed. (b) drop the clause loses the privacy promise; (c) keep it is false |
| D-104 | Portal drop overlay | (b) show the handout's "Drop to open" state on the portal during a file drag, without the file-name line (browsers don't expose it during the drag). The handout is final. (a) invisible leaves the designed state out; (c) desktop belongs to the Reader chat's Windows host — noted for Arun |
| — | Seventh combined patch | Foundation takes Mobile UI H-13 (fit/zoom jump, API 35 sizing), Web UI H7 (D-98 status text), the D-104 overlay diff and the Linux D-101 event |
| — | Web Test chat | Opened 19:13 IST (db2f7f00) |

## 8 Nov 2026 19:30 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-105 | Android API 35 ships WebView 124; CSS zoom measured differently before 128 (blank area when zoomed) | (a) require WebView 128+: startup check plus a message to update Android System WebView. Pros: host-only, about 20 lines; real Android 15 devices update WebView through Play; no Windows pixel risk. Cons: an API 35 emulator stuck at 124 only shows the message. Try a Play system image first; otherwise API 36 covers phone and tablet. (b) explicit sizing: big shared-UI change with Windows risk. (c) two code paths kept for old WebViews |
| D-106 | Android P-07: Back steps through duplicate history entries | Bug fix: MainLayout navigates to the Reader only when it isn't already showing; into Foundation's combined patch |
| D-107 | Portal privacy line in PlatformText ("encrypted", D-20) | Changed to "kept in memory only" — D-98 supersedes D-20 because D-28 made it inaccurate |
| — | PR #11 | Foundation moves it once, when part 2 of the seventh patch lands, so Arun checks one head |
| — | Mac Test | Two likely Mac bugs under confirmation: next/previous tab bound to ⌘Tab (macOS app switcher), and Immersive labelled F11 while the Mac binding is ⌃⌘F |

## 8 Nov 2026 19:50 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-108 | PR #11 timing | Move PR #11 now to 9fbed93 (seventh patch part 2a, green on all 6) so Arun can start his Windows checks; D-101 (Linux live button layout) follows as part 2b in a later small update. Pros: Arun isn't kept waiting on a Linux-only change. Cons: one more small PR update. Windows stays pixel-identical, so his checks remain valid |
| D-109 | Web UI U-17: Home drop zone shows through the "Drop to open" wash | (b) while a drag is on, Home's zone hides its contents and keeps its frame. Handout panel unchanged, desktop untouched. (a) doubled text where most drops happen; (c) no overlay on Home is inconsistent with where the drop is caught |

## 8 Nov 2026 20:05 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-110 | Linux Test recommendations | Approved: B-12 GPU compositing off only when no GPU (first launch 2.9 s → 1.1 s); B-15 clear message and clean exit when WebKit's sandbox namespaces are blocked (never disable the sandbox); B-17 remove UseSystemResourceKeys; B-19 top-bar left cell aligned with the left bar, wordmark slides when buttons are on the left. Also bugs for Linux: B-14 (landscape printed at half size on portrait paper) and lintian 21 errors / 373 warnings |
| — | Linux Test results | Printing is vector (original PDF byte-for-byte to CUPS, zero images, even a 120,000-stroke A3); no-print files refused before CUPS; redaction removes text from extracted text and raw bytes; startup warm 1,255 ms / cold 1,538 ms median to real content |
| — | Routing | Shared Ui/Core bugs (among B-07..B-11, B-16, B-18) → Foundation combined patch; library bugs → compiled for Arun to send to the library coordinator |
| — | PR #11 | Moved to b1caddc (D-108), green on Windows, Ubuntu and macOS |
| — | Android | Round 6: API 36 phone and tablet fully green; D-105 update screen works on API 35; round 7 (API 35 only) started |

## 8 Nov 2026 20:22 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-111 | Rail heading: handout "TOOLS" vs the app's mode name (READ/MARK/ARRANGE) on every platform incl. Windows | Keep the mode name on all platforms for now (Windows is the reference; one shared design). Flagged to Arun so the Reader chat can switch Windows to "TOOLS"; every platform then follows automatically |
| D-112 | Save at the foot of the tablet Mark rail (12e) | Add on Tablet and Phone form factors only, as drawn; touch users need a visible Save (no Ctrl S). Desktop unchanged; desktop alignment flagged to Arun |
| D-113 | "More view options" on the tablet View rail (not in 12d) | Keep — the only route to text size and colour on a tablet |
| D-114 | Desk toolbar in tablet portrait (not in 12f) | Move the actions into each desk's ··· menu on touch devices: 12f as drawn, labels kept. Keeping the toolbar breaks 12f; icons only lose the labels |
| D-115 | Web UI branch push after a remote change | (b) merge and push normally, no force (nothing rewritten). No re-authoring or signing — commits are Arun's alone |
| D-116 | D-101 contract member | Foundation writes it itself (Linux is busy with bugs); Linux wires its GTK settings watcher to it |
| — | PR #11 description | A "Generated by Claude Code" footer was added by the tooling; every edit from a session puts it back. Arun deletes the last two lines by hand on GitHub |

## 8 Nov 2026 20:40 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-117 | Web Test O-1: Sangam slow (60 s wait) | (b) 10 s timeout for discovery and the token call; a clear answer within 10 s. Cons: a Sangam that is slow but working (10–60 s) fails sign-in |
| D-118 | Web Test O-2: Sangam down with discovery cached | (b) probe Sangam before redirecting (2 s, cached 30 s) so people see our message instead of the browser's error |
| D-119 | Web Test Q-3: Home "Storage map" / "Your shelves" on the portal (no storage) | (c) keep them with the "this session" wording if no layout change is needed, else (b) hide on Web. Keeps one Home design and stays honest |
| D-120 | Routing of shared Ui/Core bugs | WT-02 (Current page prints the next page — changes Windows output, correctly), WT-09, WT-10/B-11b, B-07, B-08b, B-10, B-16 → Foundation's combined patch with tests; Windows behaviour changes stated in PR #11 for Arun |
| D-121 | B-18 left bar at rest (208 px list vs the handout's 62 px icon rail) | A Windows design difference, like D-111: flagged to Arun for the Reader chat; platforms keep matching Windows meanwhile |
| — | Library list for Arun | B-08a Docs has no input limits (zip-bomb .docx → 4.5 GB, 10 min+); B-09a Sheets materialises to the sheet's extent (cell at XFD1048576 → 1.7 GB, never opens); B-11a chuvadi-pdf doesn't rebuild a broken xref (bad startxref); LIB-1 chuvadi-pdf rejects /P written as unsigned 32-bit (pypdf writes it); LIB-2 Sheets 1.1.2 can't open absolute relationship targets (openpyxl) — check 2.0.2; D-102 owner-password printing; the password API (open-password prompt) |

## 8 Nov 2026 20:58 check-in — coordinator
| # | Item | Decision |
|---|---|---|
| D-122 | Android Test chat | Opened (b4b95b1d). All four emulators green (API 36 phone 10/10 + 25/25, tablet 9/9 + 23/23; API 35 phone and tablet: the WebView update screen 4/4) |
| — | PR #11 | Eighth patch part 1 (H-14, U-17) joins part 2 (Mobile UI D-112/D-114 diffs plus D-120 shared bugs) before the PR moves — one head for Arun |
| — | Android open items for release | Final app ID on chuvadi.in; Play upload key; Docs 2.0 / Sheets 2.0.x / Layout updates; save-in-place (waits on shared write-back) |

## 9 Nov 2026 00:50 — coordinator (second usage-limit stop, ~20:45 IST 8 Nov)
| # | Item | Decision |
|---|---|---|
| D-123 | Linux B-22 keyboard focus style | A: one keyboard-only :focus-visible outline using the theme's accent token from tokens.css (no new colour; follows all five themes). Accessibility need the handout doesn't forbid. Changes Windows, so it goes through Foundation and PR #11 for Arun. B (engine defaults) looks different per platform and clashes with Palm and Indigo |
| D-124 | Running eleven chats at once hit the account's usage limit twice | Finish one platform at a time. Now: Foundation + Linux Test only (Linux is closest: build complete, most bugs fixed). Then Android + Android Test, then Web + Web Test (+ Web portal UI), then Mac + Mac Test. Pros: steady progress without stops; earliest first release (Linux). Cons: the other platforms wait |
| — | Library list addition | Chuvadi.Print's printer list ignores a remote CUPS server (prints through one show "No printers"); also print orientation automatic, cancel a long open |

## 9 Nov 2026 01:30 — Arun
| # | Item | Decision |
|---|---|---|
| D-125 | Run all chats in parallel (Arun, 01:26 IST) | Replaces D-124. All eleven chats resumed at 01:30 IST; the Mac chat was given Mac Test's M-01..M-12 (S1 M-03 crash on quit; S2 M-01 empty menu bar, M-02 files from macOS never open). If the usage limit stops chats again, the coordinator tells Arun at once and resumes as soon as it clears |

## 9 Nov 2026 01:55 — library coordinator's answers (relayed by Arun)
| # | Item | Decision |
|---|---|---|
| D-126 | Use the library features that already exist | Foundation (ninth patch): B-07 open-password prompt via PdfDocument.RequiresPassword / PdfOpenOptions.Password / PdfPasswordRequiredException.PasswordSupplied; "Try to repair" via PdfRepairer.Repair; Sheets open cancel via XlsxReaderOptions.CancellationToken (if Core's Sheets version has it). Linux: print orientation via PrintSettings.AutoRotate (unless the person chose one); remote CUPS via CupsQueues.List(serverUri) from client.conf ServerName / CUPS_SERVER, plus local browsing as now |
| — | Answers back to the library | Print: the app calls CupsQueues.List(cancellationToken) (localhost only). Desktops use local CUPS with network browsing, and offices may point at a separate server via client.conf / CUPS_SERVER; ask: List() honours client.conf and CUPS_SERVER by default, as lpstat does. Sheets extent: Core uses Workbook.Load with its own grid (not SheetsLayout); test files committed by Linux Test under docs/linux-test/fixtures/ |
| — | Pending Arun | Who moves Docs (1.1.0 → 1.2.0/2.0.0, for zip-bomb limits and cancel) and Sheets (1.1.2 → 2.0.2): Foundation inside PR #11, or the Reader chat (D-87). Layout.Pdf pin PR [3.31.2, 4.0) is in Arun's queue to merge |

| D-127 | Mac Test: how to time first render for the Windows comparison | A: measure on the test side (no app change, no existing file touched); the method is noted next to the numbers. B (a first-render mark in the Windows startup log) would change a Reader-owned file |

| D-128 | Foundation: RequiresPassword and PdfOpenOptions.Password | Keep RequiresPassword off the open path (measured: it doubles every PDF open; use it later for a Library lock badge). Keep OpenAsync(path, password, ct): it passes the password through the library without reading the whole file into memory. PR #11 moves to the ninth patch once it is green; the Docs/Sheets move comes as a later update |
| — | Linux Test re-verify | Shared fixes verified on e468d1a: password prompt (wrong vs right), zip-bomb .docx refused at once (287 MB steady, was 4.5 GB), a stuck open no longer blocks others, damaged-PDF message, read-only home, top bar with buttons on the left, accent focus ring, Tab order. B-08b Cancel to be tested with far-cell.xlsx. Remaining: B-18 (Arun), library B-08a/B-09a, CAD PDF and Windows timings (Arun), six real-machine checks |

| D-129 | Web Test O-3: a save that produces several files ("Split to folder") | A single .zip built with Chuvadi.Zip (Arun's library; processing goes through Chuvadi), not .NET's compression. Pros: one download; no browser multi-download prompt or Safari block. Cons: the person unzips |
| — | Mac | M-16 first (it blocks most Mac Test function and robustness cases), then M-02 (files from Finder) |
| — | Web portal UI | Q-3 (D-119 (c)) "this session" wording on Home's Storage map and shelves, now |

| D-130 | Linux Test B-24 (S2): a PDF that never delivers data blanks the Reader and blocks every later open | Shared open path, so into Foundation's next combined patch (a Linux-only patch would split the code). The fix keeps "Opening…" and Cancel visible during a stall, Cancel frees the slot, and later opens are never blocked; the test uses a stalled stream. B-08b accepted on the code for now; Cancel is re-verified together with B-24 |

| D-131 | Linux print orientation (AutoRotate) | A: keep the Linux step that fixed B-14. Chuvadi.Print's AutoRotate affects raster mode only; in document mode the ticket still says portrait, which caused B-14. B (raster mode) is rejected: it prints images, and Arun's rule is vector everywhere. Library ask: in document mode, honour AutoRotate by leaving orientation-requested out of the ticket |
| — | Foundation next patch | B-24 stall fix; Chuvadi.Zip into ci/packages from its latest released tag (for D-129); Web portal UI's Upload wording and Q-3 "this session" diffs |

| D-132 | Mac: keep a warnings-and-errors log in ~/Library/Logs/Chuvadi | Yes: about 1 MB, rotated, local only, never sent anywhere; no document contents or passwords; file names as extension plus a short hash. Pros: a failure on Arun's or a user's Mac can be diagnosed. Cons: a small local file. Mentioned in the privacy notice draft |

## 9 Nov 2026 03:40 — Arun
| # | Item | Decision |
|---|---|---|
| D-133 | B-18 / D-121 left bar | Arun: documents are mostly portrait, so there is always room; keep the Reader's wide labelled left rail with a collapse button (Arun has asked the Reader chat for it). Platforms follow the Reader's version through the shared Ui; B-18 closed as "by design" |
| D-134 | D-111 rail heading | Arun (confirmed 03:40): the tool rail heading says "TOOLS" as in the handout, on every platform. The Reader chat changes Windows (Arun relays); platforms inherit through the shared Ui |
| D-135 | D-112 Save on the Mark rail, desktop | Arun: yes. Save at the foot of the Mark rail on desktop too, as in the handout. The Reader chat adds it on Windows; Mobile UI's touch-only version merges into the shared one |

| D-136 | Who moves Docs and Sheets (item 2) | Arun: (a). Foundation moves Chuvadi.Docs 1.1.0 → 2.0.0 and Chuvadi.Sheets 1.1.2 → 2.0.2 inside PR #11, including the Core code changes (namespace rename, old zip API retired), packs both from their release tags into ci/packages with SHA-256s, and wires Docs limits (MaxPartBytes ~20 MB, MaxTotalUncompressedBytes ~64 MB, timed token also passed to Paragraphs etc.) and the Sheets XlsxReaderOptions.CancellationToken into open/Cancel. The Reader chat must not make the same change (Arun relays); it picks this up when PR #11 merges. Replaces D-87 |

| — | Mobile UI: touch tap areas on the shelf | Yes: every touch control gets at least a 44 px hit area (D-37), visible size unchanged; desktop unchanged |
| — | Mac | M fixes done (c6d7705); Mac Test told to re-verify and run the blocked cases |

| — | D-136 landed | Foundation 1016987 (green on 6): Docs 2.0.0 + Sheets 2.0.2 + Chuvadi.Zip 1.0.0 from release tags; library limits and Cancel (60 s, Stop, close tab); Core's own zip-bomb check retired; independent data check (XML/openpyxl ground truth): old libraries 18 values wrong, new 0 wrong (all 1,153 cells of a 200-row sheet); whitespace preserved on screen. PR #11 at 063659e (patches 1–11), green; footer re-added by the tooling |
| D-137 | Word part limits | Desktop and mobile: 100 MB per part, 400 MB total (people open their own files; a scanned/medical Word file with one big picture is realistic). Web portal: keep 20 MB / 64 MB (shared server). Keyed on IPlatformInfo.ServerSide; both pinned in tests |
| D-138 | Word list markers from paragraph styles | Fix now with Docs 2.0's GetListLabels() — missing bullets are a fidelity bug |

## 9 Nov 2026 05:45 — library releases (relayed by Arun)
| # | Item | Decision |
|---|---|---|
| D-139 | Libraries released and verified: chuvadi-pdf 3.32.0 (signed tag v3.32.0, 34 packages + SHA256SUMS), Markup 1.1.0, Docs 2.0.0 + Docs.Conversion 2.0.0 (docs-v2.0.0), Layout 0.1.0 + Layout.Fonts/.Docs/.Sheets/.Markup/.Documents/.Pdf (Layout.Pdf → Pdf [3.31.2, 4.0)), Sheets 2.0.2 | Foundation takes them all from the GitHub releases, verified against SHA256SUMS; wires Word/Excel page view, print and Save as PDF through Layout; owner-password printing via EncryptionInfo.OpenedWith/EffectiveFlags (closes D-102); LIB-1 (unsigned /P) test. Layout limits: portal LayoutLimits.ForUntrustedInput() (50 MB source, 256 MB layout); desktop/mobile untrusted preset with 100 MB source and 512 MB layout (keyed on ServerSide). Item 3 (Layout.Pdf pin) closed — released |
| — | Known gaps / coming | 18 KB .docx with 2 million empty paragraphs (1.1 GB) passes byte limits → Docs 2.1.0 element cap; Pdf 3.32.1 RepairIfDamaged; Layout builds sheet pages only when asked (huge extents); Print rc.4 auto-rotate in document mode (D-131 ask); Sheets 2.0.3 DataTable header fix |

| D-140 | Android Test AT-03 (S1): Release build crashes at every launch (trimming strips seam-default constructors registered via untyped tables) | (a) annotate the tables in Hosting and turn on the trim analyser for Hosting/Platform; CI builds and launches trimmed Release (Android, Linux; Mac to check). (b) drop IsTrimmable bloats the app; (c) rooting in the Android host only hides it per platform |
| — | Android Test routing | AT-02, AT-07, AT-08 → Android; AT-04, AT-05, AT-06, AT-09 → Mobile UI; AT-01 (MAUI ships AndroidX, Material, Kotlin, Tink, Glide, Gson — not in the notices; Play data-safety draft says Chuvadi + Microsoft only) → Arun (no-externals rule) |

## 9 Nov 2026 06:10 — Arun
| # | Item | Decision |
|---|---|---|
| D-141 | PR #11 | Arun checked Windows and said "merge this". Merged by the coordinator into arunshivab/chuvadi-reader main at 2b8899d (merge commit, no attribution lines). The tooling re-adds the "Generated by Claude Code" footer to the PR description on every edit, so it remains on the closed PR's description only (not in any commit) |
| D-142 | Windows bugs from Arun's checks (logged for later, retest with Foundation) | W-01: title-bar drag and double-click (maximise) work only on the Chuvadi logo area, not the empty centre of the top bar. W-02: dragging a file into the app window does nothing. Both go to Foundation's list; the next update to main comes as a new PR |
| D-143 | Android AT-01: libraries MAUI bundles (AndroidX, Material, Kotlin, Tink, Glide, Gson) | Arun: accept what MAUI must bundle. List each with its licence and holder in the third-party notices, and correct the Play data-safety draft |

| D-144 | PR authorship / "with Claude" badge on PRs opened via the Claude app | Arun (06:23 IST): continue as now for the time being; revisit later. The badge on PR #11 is GitHub metadata and can't be removed; the merge commit is authored by Arun with no attribution |

| D-145 | Next PR and Layout | Open the next PR now without Layout (chuvadi-pdf 3.32.0, AT-03 Android Release crash fix + trimmed-launch CI, W-01 title-bar drag fix, W-02 WebView2 file-drop fix, D-143 notices, Mobile UI H-17..H-19). Layout: A — wait for a published Layout.Pdf release and SHA256SUMS for the docs/markup/layout releases (Foundation found Layout.Pdf has no release and the monorepo releases publish no checksums), rather than checking against tags ourselves |
| — | Mobile UI | Document ▾ in Arrange stays touch-only (Windows layout is the Reader chat's call); three touch-only size changes approved (Settings On/Off ≥44 px, tablet pager +12 px, docked Shelf icons on their own line) |

| D-146 | Android AT-07 / P-08: tabs and recents labelled with the app's private cache path | (a) a shared IPathLabels seam: desktops keep the real path and tooltip, Android shows the file name and its source. (b) file name only everywhere loses Windows' tooltip and leaves Android's Library paths wrong; (c) readable private paths still mean nothing to TalkBack. The AT-03 trimming fix must cover this default too |

| D-147 | Linux B-26: Excel cells show raw values (D-136) vs Excel's display text | B now: raw value as the file holds it (Arun's data-integrity rule; D-136 tests). A (display text, exact value on hover) proposed to Arun once Sheets formats dates in the culture's order (format 14 shows 03-15-23 in en-IN; Excel shows 15-03-2023) |
| — | Library list additions | Sheets: built-in date format 14 and other locale-dependent dates use month-first in en-IN; B-27: the 7.9 MB CAD PDF takes 3–4 s to open and memory grows to 1.6 GB over 5 pages (profile in docs/linux-test, numbers only) |
| — | Android Test | API 35 = update-screen test only, API 36 = Reader checks (c); "same file opened twice" to be compared with Windows' shared router |

## D-148 — Mac Test priorities and M-20 to M-22 (9 Nov 2026, coordinator)
M-17 and M-18 (S1) are fixed first, then M-19. M-22: add a printer-only local-network usage description plus a line in the privacy notice (Mac Test's recommendation; asking with generic wording, or hiding network printers, are both worse). M-21: Esc leaves Immersive on every platform; if Windows doesn't do it either, it's a shared Foundation bug. M-20 (heavy vector page) needs a Windows comparison and joins B-27 on Arun's list.

## D-149 — Android Test routing (9 Nov 2026, coordinator)
AT-10 (Find box loses typed characters) and AT-13 (heavy image page sometimes never paints) go to Foundation as shared Ui; AT-13 moves to the library list if the cause is the renderer. AT-11 (tabs lost on the phone after a background kill) goes to Android first, as host process-death restore, and to Foundation only if a Ui session-restore hook is needed.

## D-150 — Tablet Save pin: option C (9 Nov 2026, coordinator)
Both Save buttons are pinned together at the foot of the Mark rail, on touch only; desktop is untouched. A (remove the pin) hides both buttons on a landscape tablet, where there is no Ctrl+S. B (current pin) still hides plain Save. C costs a band of about two buttons' height and is easy to remove later.

## D-151 — H-20: TOOLS heading on every rail, with an accessible mode label (9 Nov 2026, coordinator)
Every tools rail shows the heading TOOLS, as D-134 says. The rail component takes a separate accessible label, so screen readers still announce READ, MARK, PROTECT and so on; otherwise the change would make accessibility worse.

## D-152 — AT-13 heavy image page: render off the UI thread (9 Nov 2026, coordinator)
The fix for pages left blank after a reopen is in the thirteenth patch. The remaining 4 s UI freeze on a 6000×6000 image is fixed properly with A: render off the UI thread, one render at a time per document, with a proof and a guard test (as B-24 did for opens), in the fourteenth patch. B (wait for the Release retest) leaves the freeze in place. C (the library decodes big images at display resolution) goes on Arun's library list as well.

## D-153 — M-21 is Mac-only (9 Nov 2026, coordinator)
On the Reader's main branch, `Reader.razor` `OnEscape` closes Measure, the card, the pages drawer, Find and the drawer, then leaves Immersive (`_reading = false; SetImmersive(false)`); `reader.js` sends Escape to it. So Esc leaves Immersive on Windows, and M-21 goes to the Mac chat (Esc probably not reaching the WebView on Catalyst). Linux re-verifies on the fourteenth patch before Arun's push, since rendering moved off the Ui thread (D-152).

## D-154 — M-18 re-scoped: recover from a WebContent crash (10 Nov 2026, coordinator)
Mac Test found that a real mouse click on Settings › Appearance works on macOS 26. The crash comes from a press through Accessibility, as VoiceOver and Voice Control users would make it, which kills Apple's WebContent process. M-18 drops from S1 to S2 and stays a bug. The Mac app handles WebContent termination by reloading back to the same screen, with a plain message and a chuvadi.log entry; it avoids the trigger if it can; and Apple gets a Feedback report.

## D-155 — Chuvadi.Sheets 2.0.4 and Layout (10 Nov 2026, coordinator; library news via Arun)
Foundation takes Sheets 2.0.4 directly, skipping 2.0.3: tag sheets-v2.0.4 on 9b8110b, asset Chuvadi.Sheets.2.0.4.nupkg, SHA-256 9B777E9518494A0531E25742C1F3FB7F8633DD9DABF44FA083CC44D0DD345D90. It names DataTable columns as Excel does and keeps the 2.0.1 API. The portal uses XlsxReaderOptions.ForUntrustedInput() plus a CancellationToken. Breaking changes from 1.1.2 are in the library's package list (namespace Chuvadi.Sheets.Model, XlsxFormatException, streams left open, spin-count cap, formula and 1904 fixes). Pictures, charts, macros, pivots and some extended styles are lost on load and save, so wherever the app writes an xlsx back it warns before overwriting. Exact-data tests stay. Layout: the library says Layout 0.1.0 and its companions (incl. Layout.Sheets, Layout.Pdf → Pdf [3.31.2, 4.0)) are released. Foundation checks each for a release asset with a checksum (D-145) before starting page view, print and Save as PDF through Layout (D-139 limits); any missing checksum goes to Arun.

## D-156 — Memory relief: a second heavy close waits instead of being dropped (10 Nov 2026, coordinator)
Linux's proposal (docs/linux/PROPOSAL-memory-relief-defer-10nov.md), option A: a heavy close inside the 30 s gap waits for the relief, so every heavy close gives memory back, at most 30 s late, and the spacing that protects a shared server stays. B (drop, as now) keeps the second drawing's memory until the app closes; C (no gap on desktop) adds a host-specific rule. With it: Foundation's eighteenth patch also takes Linux Test B-30 (real CAD: managed heap still 680 MB after a forced collection, so a reference is kept after close) and B-29 (cancel a closed tab's raster pass mid-sheet). Linux fixes its UI test B-28 (the loading icon counted as a drawn page). B-27 draw time stays a library item (PaintStrokeOp: 6–13 s per CAD sheet against ~1 s in Poppler). Linux is not final-ready until these are re-verified.

## D-157 — All chats restarted (10 Nov 2026, Arun, 07:23 IST)
Arun: "Please restart all of them... We need to finish all of them." The partial hold from 9 Nov 21:00 IST ends. Android, Android Test, Web and Mobile UI were restarted with fresh messages (their last turns had been stopped by the usage limit), and Web Test and Web portal UI were given their next steps. Foundation, Linux, Linux Test, Mac and Mac Test kept going. Check-ins: Arun now works from the Claude in Chrome side panel, so the browser can be used only in turns he starts. Scheduled check-ins follow the repos and CI; a full round of every chat happens on each message from Arun.

## D-158 — Page images: serve them from memory (B), after the finalizer-wait fix (10 Nov 2026, coordinator)
Foundation's table (10 Nov). A, keeping the page images as strings, is low risk, but every heavy page stays a huge string, and on the portal each one is a 39 MB SignalR message per user. B serves each page image from memory under an unguessable token that is freed at close. On WPF, Mac, Linux and Android this is one shared in-process file provider using each host's file-provider hook, with no localhost server and no new dependency. On the portal it is a same-origin endpoint tied to the signed-in user's session (private, no-store, 404 for anyone else or an expired token). B gives smaller memory, faster heavy raster pages and no huge strings; vector pages don't change. Decision: the three-line finalizer-wait fix first (twentieth patch, so Linux can turn on the 36c memory assertion), then B (twenty-first patch), with PixelProof showing raster pages pixel-identical and a Web Test security pass on the portal endpoint before it ships.

## D-159 — PR #12 merged; Windows retests later; the Windows Reader chat joins the programme (10 Nov 2026, Arun, 08:33 IST)
Arun: "W-01 and 02 can be tested later... Merge PR 12... Startup timings also be tested later... Keep them open." PR #12 was merged at 255aee2 (merge commit, clean message), bringing Foundation patches 12 to 21 to the Reader's main. W-01, W-02 and the Windows startup timings stay open for Arun to test later. Arun also asked that the coordinator coordinate the Windows Reader chat (7f7ff1ed…), because every app must look the same and have the same features. So Windows is now a programme platform: its design and features changes are kept in step with the shared Ui and the other hosts, and Windows bugs from the platform Test chats go to it. The programme has 5 apps: Windows, Mac, Linux, Android (mobile; there is no iOS app) and Web, with 12 chats.

## D-160 — CropBox default from chuvadi-pdf 3.32.0 (10 Nov 2026, coordinator)
The Windows Reader chat raised it: 3.32.0 shows the CropBox by default, where the Reader showed the MediaBox, so pages with bleed or scans look trimmed. That matches Acrobat and is more correct. Decision: accept the new default on every platform with one shared setting, but first send Arun before-and-after screenshots of a few files where the boxes differ. The Reader chat's 3.32.0 un-grey work (certificate signing, password permissions, owner remove-password, outline and link jumps, layers, viewports) is one PR on main, and Arun sees the visible-signature design before it is built.

## D-161 — Show what the file holds: Excel number formats 100% (10 Nov 2026, Arun, 09:26 IST; replaces D-147)
Arun: "data integrity rule is simple... show what the file holds... the format is also in the file... All cells should follow the format... 100%... definitely." D-147 read the data-integrity rule as "raw value only". That was wrong, because the number format is part of the file. Every Excel cell is now shown as its format says (currency, separators, decimals, percentages, dates, times, custom and conditional sections) through Chuvadi.Sheets' Cell.GetDisplayText, on all five apps. The stored value is never changed: copy, export and search work on it, and it shows on hover or selection. Locale-dependent built-ins (format 14) use the system culture, as Excel does. If the library gets them wrong, that is a library bug pushed as urgent, with no app-side workaround. The same rule revises D-160: the CropBox is in the file, so the apps follow it straight away, with no screenshots step. Foundation audits every other place where an app shows something other than what the file holds.

## D-162 — Excel General cells keep every digit; formatted cells follow their format (10 Nov 2026, Arun, 15:38 IST)
Web found that Excel's text for cells with no number format (General) shortens numbers (0.333333333333333 → 0.333333333, 1234567890123 → 1.23457E+12). Arun chose the coordinator's lean (b): every cell that has a number format is shown exactly as its format says (D-161: currency, separators, decimals, percentages, dates, times, custom sections), and General cells show the full value they hold, so nothing the file holds is hidden. The stored value is always on hover or selection. 1904-system dates showing 01-01-04 are a Sheets library bug (Sheets 2.0.5 brings a 1900-dates fix; the 1904 case goes on the library list). WT-17 is closed with this; WT-18 goes to the library list and WT-19 (Excel/Word memory relief) to Foundation.

## D-163 — Page-tile actions on touch: desk menu (B), hidden row now (A as stopgap)
10 Nov 2026. On phone and tablet the six page-tile buttons (Peek, Duplicate, Rotate, Split here, Crop, Margins) are invisible but still take taps, so a tap near a tile's foot duplicates a page. Options from Mobile UI: A hide the row on touch (stops accidents, actions unreachable); B put them in the desk ··· menu acting on the selected pages (labelled, 44px, small Bench diff, as H-17); C a new 44px action bar under the desk (new layout). **Decision: B, with A applied at once** until the Bench diff lands. Same features as desktop, no accidental actions, no new layout.

## D-164 — AT-14 Android cold open: don't park the incoming file (A) and fix the tablet wait (C); no AOT change (D)
10 Nov 2026. Android Test's timeline: the library opens and draws in about 0.25 s; the time goes in the shared code holding the incoming file until "ready" (Home painted first, theme/profile/storage loads in a chain), and on the tablet a 2 s gap before the first render request. Full AOT and Chuvadi-only AOT leave the median unchanged (+49 % / +9 % size). **Decision: (A) start the open as soon as Blazor is up and go straight to the Reader, with (B) parallel loads folded in rather than done as an interim step; (C) remove the tablet wait; (D) build settings as shipped.** Foundation builds, Android Test measures the same way. Helps Open-with on every platform.

## D-165 — HTML files stay sanitised (Arun)
10 Nov 2026. Arun: stays. Scripts, forms and embedded content removed; remote images blocked until "Load images".

## D-166 — PR #13 merged on Arun's word
10 Nov 2026. Reader main 35e3853 (patches 22–23).

## D-167 — Phases (Arun)
10 Nov 2026. Phase 1 = development; Phase 2 = on the production server; Phase 3 = fixes found in production testing.

## D-168 — Docs 2.1.0 released; Reader moves to it
10 Nov 2026. Library coordinator: docs-v2.1.0, tag on f87ea0a; release record with package hashes in the Chuvadi Exports project, `claude/docs-2.1.0-release-record.md`. For the Reader: (1) open files with the Docs `ForUntrustedInput()` reader options; (2) open DocxReader with a CancellationToken that lives as long as the reader itself, not a short per-call token. Layout 0.2.0 (with Docs 2.1.0 wiring) and Layout.Pdf follow. **Decision:** Foundation takes Docs 2.1.0 in its next patch after the Excel-format work, checking each package against the release record's hashes; Windows Reader does the same on its side.

## D-169 — PR #14 merged on Arun's word
10 Nov 2026. Reader main f8971af (patch 24: Excel number formats, CropBox everywhere, fidelity audit, Linux fresh-open fix).

## D-170 — Page images freed at session end (PageImages.RemoveOwner)
10 Nov 2026. Web asked for a shared-Core call so a session's end frees every page image it drew. Pro: one simple promise to test and to state in the privacy notice. Con: one more small shared change for images already unreachable and gone within 3 minutes. **Decision: yes**, in Foundation's next patch.

## D-171 — Excel Find searches the value and the shown text (Arun)
10 Nov 2026. Arun agreed. A cell is found by its stored value or by the text it shows ("12,34,567", "March"). What you see is findable.

## D-172 — Hidden sheets are shown, dimmed and marked "hidden" (Arun)
10 Nov 2026. Arun agreed. Nothing the file holds is kept from view; differs from Excel, which leaves them out.

## D-173 — Patch 25 goes as two PRs
10 Nov 2026. Foundation asked: one PR (parts 1–5) or two (parts 1–4 first: Android cold open, AT-16/17, H-22, Mac tab lock, RemoveOwner, Docs 2.1.0; then part 5, the large Excel work). **Decision: two.** Android, Mac and Web get their fixes sooner and the Excel work is reviewed on its own; cost is one more merge word from Arun.

## Note — usage limit, 10 Nov 2026 ~21:00 IST
The account's weekly usage limit was reached ("Resets Nov 16 at 12:30 PM"). All 12 chats stopped mid-work. Left in flight: Linux merge 29a2386 (local, not pushed), Mobile UI and Web portal UI merging dd59362, Web Test re-testing WT-20/21 on 6be3c17, Mac workflow on 3bc7f68, Mac Test re-verifying M-08/M-23, Android Test round 9 on 8f173c9, Foundation patch 25 not started.

## D-174 — Web: open tabs belong to the session, not the connection (WT-22)
11 Nov 2026. Web Test: a page reload drops every open tab and the documents stay open in the worker, unreachable and not closed at session end. **Decision:** tabs belong to the signed-in session; after a reload the person gets their open documents back, and everything a session holds is closed when it ends. Web builds it (may propose a cheaper correct design with pros and cons first).

## D-175 — PR #16 merged on Arun's word
11 Nov 2026. Reader main 4b724b0 (patch 25 parts 1-4: AT-16, AT-17, D-164 cold open, H-22, Mac tab lock, RemoveOwner, Docs 2.1.0, memory tests settle as shipped - the intermittent Windows MemoryAfterClose failure was test timing, not a leak). Routed: AT-18 (S1, Android save pickers off) to Android; B-32 (/Rotate ignored on screen) and B-31 (Excel time-only cells) to Foundation / Sheets list; H-23 + Web UI value-bar diff to Foundation part 5.

## D-176 — Part 5 goes as two PRs; PR #15 merged by Arun
11 Nov 2026. Foundation asked whether B-32 (/Rotate ignored on screen) and two small fixes go ahead of the Excel work. A: two PRs (rotated pages fixed sooner, PDF and Excel changes reviewed apart; one more merge for Arun). B: one PR (one merge; /Rotate waits for the largest piece). **Decision: A**, as D-173. Also: Arun merged his Windows PR #15 (3.32.0 un-grey) himself; Reader main dd7138a, all five checks green on main.

## D-177 — Part 5 is one large PR (Arun; replaces D-176's option A)
11 Nov 2026. Arun: "let's have one large PR". B-32 (/Rotate on screen), the two small fixes, the Word note margins and the whole Excel work (audit fixes, D-171, D-172, H-23 + Web UI value-bar diff, text encoding) go in a single PR, as separate commits, on current main.

## D-178 — Android pins the workload version as well as the SDK
11 Nov 2026. Every build uses the same runtime; Android and Foundation agree the exact global.json lines.

## D-179 — PR #17 merged on Arun's word; desk-menu entries show on every app
11 Nov 2026. Reader main 0cd4915 (patch 26: /Rotate on screen B-32, Excel grid as the file holds it with D-171/D-172, H-23, text encoding T-01, Word note margins, tabs close with their owner WT-22). Windows Reader asked whether the Arrange desk-menu entries (Duplicate, Rotate, Split, Crop, Margins) are meant on Windows too: yes, same labelled actions on every app (D-163). Arun's real-machine Linux check (Ubuntu 26.04.1, .deb 90895ef): install clean; start 1.57 s cold / ~1.35 s warm with the window blank ~1.3 s; trackpad pinch-zoom does nothing - both routed to Linux and Foundation. A later Bus error was the live USB failing, not the app.

## D-180 — Library releases: chuvadi-pdf 3.33.0, Print.Pdf.Raster 0.2.0, Sheets 2.0.5
11 Nov 2026. Library coordinator: (1) chuvadi-pdf v3.33.0 - PDF-17 fixed (OutlineEntry from the source OutlineItem writes an untouched bookmark back exactly; OutlineEntry from a PdfDestination for new or moved ones), damaged pages show what decoded with a StreamDamaged warning, Indic text in form fields/comments/signatures copies correctly. (2) Chuvadi.Print.Pdf.Raster 0.2.0, SHA-256 1df9993bb08fad002ee65ab39ec8118cc5b7eb79ed10731145f82a52357df5dd - move to it with chuvadi-pdf 3.32.0 or later; never pair Pdf.Raster 0.1.0 with 3.32.0+ (crop-box pages print wrong). (3) Sheets 2.0.5 is current; 2.1.0 (memory-only saving, display fixes) follows; Layout 0.2.0 plus Layout.Pdf come right after the Layout round. **Decision:** one library patch (pdf 3.33.0, Pdf.Raster 0.2.0, Sheets 2.0.5), hashes checked; Foundation and Windows Reader first report whether any app prints with the bad pairing today, and agree who builds the bookmark write-back so it is done once.

## D-181 — Web: unsaved-marks prompt yes; session length for tab-less files stays
11 Nov 2026. (1) Show the browser's "Changes not saved" prompt when a document has unsaved marks (small host change; unstyled dialog, also on tab close). (2) Files with no tab open keep the full session; decide from Phase 2 numbers. Mobile UI: 44px for the tablet Home recent rows.

## D-182 — Library patch (pdf 3.33.0, Sheets 2.0.5) held for Arun; Print.Pdf.Raster not taken
11 Nov 2026. Foundation: no host references Chuvadi.Print.Pdf.Raster in any version (Windows draws pages with chuvadi-pdf's own rasteriser, Linux sends the PDF over IPP with Print.Ipp rc.2, Mac and Android use the system print, Web its own service), so the bad pairing cannot occur and the package is not added. chuvadi-pdf 3.33.0 will not restore without Chuvadi.Fonts 1.1.0 (e6f5ffa6061dbab3d472c100e1e91846b33af485d2d2cb7a956902834d1f742c) and a new Chuvadi.Fonts.Liberation 1.0.0 (6f4eb33e671dd8d9d5a2c2b4c238f333ac6b1216a8de3b8ad868a2a1d6540ba2): third-party Liberation fonts, OFL, 12 files, ~4.4 MB per install, needs a notices entry. Sheets 2.0.5 as downloaded: 338cfdafdcf79fb8247a73c6d2ef2732b01f17e06a6e38817a22dc39f7fd6ad2; it does not fix time-only cells (SH-L1). 3.33.0 nuspec names commit 0ff71bc, tag points at 98d825d. **Decision:** patch stays on a work branch (builds, 522 tests pass) until Arun gives his word on Fonts.Liberation and the library coordinator publishes hashes; Foundation does pinch-to-zoom first.

## Note — Anjal write-up
11 Nov 2026. Arun asked for a write-up for the Anjal chat on what exists and what can be done (images are Anjal's, DICOM is Siaara's). Written as a doc: "Chuvadi for Anjal: what exists and what can be done". Foundation asked for sizes (kit packaging, embedded layout, bytes in / file back) in docs/foundation/OPEN-QUESTIONS.md.

## D-183 — Anjal takes the libraries only (Arun, via the Anjal coordinator)
11 Nov 2026. An Anjal coordinator chat now exists; Anjal questions go to it, not to Arun. Arun decided option A: Anjal builds its own viewers and PDF editor from the Chuvadi packages; the Reader's Blazor screens are not embedded and no code is copied. Editor = editing PDF attachments, not the mail body. Types: PDF, Word (text view), Excel (2,000 rows per sheet); images are Anjal's, DICOM is Siaara's. Save makes a new PDF attached to a reply or forward, original kept byte for byte; previews run in a separate process. **Consequence:** no Core/Ui/Hosting kit is needed for Anjal; Foundation's sizing of it (asked 07:10) is withdrawn. Sent to the Anjal coordinator: a feature table of public chuvadi-pdf calls versus logic that lives only in ChuvadiReader.Core (in the doc "Chuvadi for Anjal"). Correction found while writing it: the Reader does NOT fill PDF forms (button is "Coming soon"); it only flattens. Font rule noted by the Anjal coordinator: third-party fonts may be packed only to display/render documents exactly as made, never in an app's own UI; Fonts.Liberation for the Reader remains Arun's call.

## D-184 — Bookmark saving moves to the exact write-back in the library patch (Foundation), Windows Reader reviews
15 Nov 2026. Foundation Q1, option A: lands with the move to chuvadi-pdf 3.33.0 so main never has 3.33.0 with the old saving; shared Core is the Foundation's. Cost: the author of the current code reviews instead of writing.

## D-185 — Encoding picker: declared charset honoured; Core by Foundation, shared Ui by Windows Reader
15 Nov 2026. A file's own declared charset is honoured automatically, the picker overrides. Foundation owns TextViewService (chosen encoding, the list, the bytes-don't-fit count); the Windows Reader chat builds the status-bar button, list, phone sheet and remembered choice with the Ctrl F fix. "More encodings" stays hand-written until Foundation says whether System.Text.Encoding.CodePages is acceptable in trimmed Mac/Linux/Android builds. No code until Arun has seen the design.

## Note — 15 Nov 2026 restart
All chats had been idle since 11 Nov. PR #18 (pinch-to-zoom) still open and green, HELD: Mac Test did not sign off cf17eff - M-27 (S1, mark by mouse lands away from the pointer, offset follows zoom; Mac-only or shared unknown), M-26 (S2, rotated page prints clipped), M-28, tab keys; the several-files crash is fixed in df535ce. Bisect sent to Web Test, Linux Test, Mac Test, Windows Reader, Foundation, Mac, Linux. Routed: AT-20/AT-21 to Android, AT-22 to Mobile UI, F-1/F-2 to Foundation, D-181 answers to Web. With Arun: Q2 strictness, Q3 marks across reload, Q4 Fonts.Liberation and when the Reader takes 3.33.0, form filling, diag branches.

## D-186 — Arun's decisions of 15 Nov 2026 ("agree to all your leans")
1. PR #18 (pinch-to-zoom) waits for the M-27 fix; then merges on his word. 2. Chuvadi.Fonts.Liberation accepted (third-party fonts used only to draw documents; his font rule). 3. The Reader does NOT move to pdf 3.33.0 / Sheets 2.0.5 now; the library patch stays on platform/foundation-lib33 and the Reader takes library changes at the libraries' next release, in one move. 4. global.json strict: SDK 10.0.403, workloadVersion 10.0.403, rollForward disable (Arun's PC needs exactly 10.0.403). 5. Unsaved marks are kept with the tab, in memory (Foundation Q3 option B). 6. PDF form filling is built before Phase 2; first step is what Chuvadi.Pdf.Forms can do. 7. Delete platform/diag-a/b/c - the coordinator's tooling cannot delete branches (403), so Arun deletes them on GitHub. 8. Web load test and live checks run on the production server in Phase 2; no staging server.

M-27 cause (Foundation, 15 Nov): not patch 26 and not PR 18. Shared code since June turns a pointer into a page position from the mark layer's rectangle; under CSS zoom older WebKit reports that rectangle unzoomed, giving "pointer x zoom". Chromium and current WebKit are right. Fix (engine-independent mapping for marks and redact boxes, with a guard test) goes into PR #18.

## D-187 — Portal: "Sign with certificate" stays, greyed out, with its reason (U-18 option b)
15 Nov 2026. Since Windows PR 15 the action is live on the portal against D-27. (a) hide it: off means off, but nobody learns the desktop app can do it. (b) keep it greyed with "Certificate signing is in the desktop app. Your private key never leaves your computer.", the card showing that sentence in place of the fields on touch: rails as designed, reason readable everywhere. (c) open the Sangam gate: leads nowhere today. **Decision: (b).** Web portal UI writes the diff for Foundation, plus the Find-focus diff for Excel and Word.

## D-188 — PR #18 merged on Arun's word; Find hits in hidden rows/columns: option (a)
16 Nov 2026. Reader main 04d97d7 (patch 27: pinch-to-zoom on every host; M-27 fix - engine-independent pointer mapping for Reader marks and Redact boxes; repo global.json SDK 10.0.403 / workload set 10.0.403 / roll-forward disabled). Every machine and workflow now needs `dotnet workload update` once in the repo folder. M-27 confirmed independently by Mac Test (older WebKit on macOS 15), Web Test (older Safari-class WebKit) and the Windows Reader chat (Windows not affected: WebView2 is Chromium); Linux Test could not reproduce it on Linux and signed off 7cd960c. Arun deleted platform/diag-a/b/c. Web portal UI U-19 (Find hits inside hidden rows/columns can't be seen): option (a) now, (b) later when Office Find gets next/previous. Test chats now watch their build branch and re-test each new head without waiting for the coordinator. New from Mac: after a real mouse click on a PDF page the app stops answering and won't quit - Mac's first item.

## D-189 — PR #19 merged on Arun's word; Arun's Windows check of 16 Nov
16 Nov 2026. Reader main 814f755 (patch 28: Find/Fit on turned pages, hidden Find matches named, mark card close control, D-187, Find box focus, keys/M-28). Mac Test verified M-27 fixed at four zooms on all runners (0e7c70d); M-26, M-28 open there. Arun's PC is on the pin (SDK 10.0.403, workload set 10.0.403); his local feed needed Chuvadi.Docs 2.1.0 copied from ci\packages and a forced restore (it had Docs 2.2.0). His findings on main 04d97d7: a rectangle at zoom lands under the pointer; (1) closing the window with an unsaved mark gives no warning - no guard exists anywhere; (2) Excel columns/rows cannot be resized by dragging; (3) the title-bar sheet pager ("1 sheet / 4") did nothing - Foundation fixed it in 7354215 (the grid was not told to redraw; sheet tabs worked); (4) pinch on a Markdown file re-wraps text - by design, left as is. Foundation's options, awaiting Arun: close guard C (A ask-before-closing now: Save / Save as / Discard / Cancel on tab close, close others/all and window close, on top of marks-with-the-tab; B drafts on disk later), with Save writing into the file and Save as beside it; Excel resize A (drag and fit, display-only, kept with the tab in memory). Android P-09 (Bind all message shows the chosen folder, AT-21) approved for Foundation: docs/android/proposal/P-09-folder-messages.patch on platform/android.

## D-190 — Ask before closing with unsaved marks; Excel resize by dragging (Arun)
16 Nov 2026. Arun agreed to both recommendations. (1) Close guard, option C: A now - a card "This file has unsaved marks" with Save / Save as / Discard / Cancel on closing a tab, close others, close all and closing the window (stepping through tabs at app close), built on marks kept with the tab (D-186 item 5); each host wires its own close (Windows window close and Alt F4, Mac window close and Cmd Q, Linux close request, Android Back at top level, Web in-app tab close with the browser's Leave site prompt staying). Save in the card writes into the file as Ctrl S does, with Save as beside it; a file that cannot be written offers only Save as. B (drafts on disk, "Autosave drafts") later as its own decision. (2) Excel resize, option A: drag a column or row edge, double-click to fit, display-only, never written to the file, kept with the tab in memory, with a way back to the file's own sizes; touch too.

## D-191 — PR #20 merged on Arun's word; encoding picker answers; Mac workload pin
16 Nov 2026. Reader main cc8134b (patch 29: marks kept with the tab, ask-before-closing card, Excel resize by dragging, sheet pager fix, WT-18, P-09, M-24). Arun confirmed on real Windows: a rectangle at zoom lands under the pointer, pinch zoom works. Encoding picker (Windows chat builds the Ui after this): (1) the status-bar encoding name is the button AND a Document menu entry, shown for text-type files, on all apps per D-179; (2) the choice is remembered for that file while it is in Recents, on the machine only, never written to the file; Automatic resets it; (3) first version lists five: Automatic, UTF-8, Windows-1252, UTF-16 LE, UTF-16 BE; "More encodings..." stays out until Foundation's CodePages measurement. Mac workload pin: Arun chose A (global.json workloadVersion 10.0.401 for everyone; set 10.0.403 carries Mac Catalyst 27.0 needing Xcode 27.1, runner has 26.6) - to be applied by Foundation only after it confirms nothing on the other apps needs 10.0.403.

## D-192 — U-20: hidden-matches line moves under the sheet
16 Nov 2026. Coordinator decision on Web portal UI's options. Patch 28 put "N matches are in hidden cells" above the sheet (D-188); the floating Find box covers it (10% at 1280 px, 43-48% on a phone). (a) under the sheet above the sheet tabs: never covered, 8 lines, ready; away from the Find box. (b) keep on top and push below the Find box: sheet jumps 60 px. (c) inside the Find box: best place, most plumbing. Chosen (a); (c) stays a later idea with next/previous. Routed to Foundation for patch 30 with Mobile UI H-25, H-26 and F-3 (to weigh).

## D-193 — PR #21 merged on Arun's word; workload pin stays; Mac to the xcode-27 runner; small touch and portal choices
16 Nov 2026. Reader main fc54ece (patch 30: blank page at the worker's idle instant fixed, Find at a page's foot (H-26), pinch in Mark leaves no mark (H-25), D-192, encoding picker Core part). Workload pin: Android ran full CI on set 10.0.401 and regresses (MAUI 10.0.20: Back closes a card and also goes back a page; relaunch does not return to the screen), so option A of D-191 is off and global.json stays at 10.0.403. Arun pointed out GitHub's public-preview runner label xcode-27 (arm64, macOS 27.0.1, Xcode 27.1 default, SDK 10.0.403 - actions/runner-images xcode-27-arm64-Readme.md): Mac trials its build there with the pin as pushed; one pin (D-178) is kept. Open point: preview image, arm64 only - Mac to report the Intel build and that the app still runs on macOS 15. Coordinator choices: F-4 B - by finger a hold of about 350 ms on an Excel header edge starts a resize, a finger that moves at once scrolls (new feature of patch 29, touch only); on the portal Excel sizes set by dragging are lost on a page reload - accepted for Phase 1 (display-only, D-190). Awaiting Arun: what the close card's Save does on the portal; Foundation's A/B/C for other unsaved work (Protect, Bookmarks, Arrange); the 38-encoding table already in Core (0.7 MB).

## D-194 — Arun's decisions of 16 Nov, 21:47 IST
1. Portal close card: (b) - on the Web portal the ask-before-closing card offers only "Save as..." (a download), with Discard and Cancel; no "Save" into the session copy, because a person could press Save, sign out and lose the marks. The card is also shown on Sign out when marks are unsaved. Desktop and mobile cards unchanged.
2. Other unsaved work: (B) - Arrange asks at app close when desks changed since the last bind or session save: Save session / Discard / Cancel. Option A (Protect redaction areas and Bookmarks kept with the tab and asked on close) was NOT chosen in this answer; the coordinator is confirming with Arun whether A is wanted as well. Until he says so, Protect and Bookmarks stay as they are.
3. The 38-encoding table stays in Core (about 0.7 MB), ready for "More encodings...", which is still not offered.
4. Linux holds a sign-out or shutdown while marks are unsaved (asks first), built after the current head is signed off.

## D-195 — Arun's decisions of 16 Nov, 22:00 IST; PR #22 approved but not yet merged
Arun merged PR #23 himself (encoding picker Ui, Reader main f222811) and said "merge 22"; PR #22 then had merge conflicts with main, so it is NOT merged yet - Foundation brings it up to main, and it is merged when green again on the word already given. PR #22 is (patch 31: sheet pager after moving between Excel, Word or text tabs - B-33 second cause; first key in a new Mark text box - AT-10; close card keeps the keyboard; finger-sized card buttons and "File's own sizes" - AT-26, AT-25). Other unsaved work (corrects D-194 item 2): B AND A - Arrange asks at app close (Save session / Discard / Cancel); Protect redaction areas and Bookmarks are kept with the tab and asked on close (Bookmarks: Save bookmarks / Discard / Cancel; Protect: Discard / Cancel only, a redacted copy stays a deliberate act). Mac minimum: A - raised from macOS 12 (Mac Catalyst 15.0) to macOS 14 (Mac Catalyst 17.0), which workload set 10.0.403 demands; Mac builds on the xcode-27 runner from the repo pin, no swap; README and store text updated; people on macOS 12 and 13 can no longer run the Mac app. F-3: Foundation's recommendation - Find scrolls by the overlap so a match clears the Find bar; in page-at-a-time view the bar steps aside.

## D-196 — PR #22 merged
16 Nov 2026, 22:40 IST. Foundation brought PR #22 up to main (f222811, the encoding picker Ui merged by Arun as PR #23); all five checks green; merged on the word Arun gave at 22:00 IST. Reader main 24b2bac (patch 31). Mac trial: builds on xcode-27 from the repo pin, universal zip, runs on macOS 15 on both chips; smoke failures on the two macOS 15 runners not yet explained (Control-Tab in two states; on Intel M-07, M-23). Android has mapped the default save folder to Documents/Chuvadi Documents for AT-23 (Press, Export, Scatter, Lift); Android Test to verify.

## D-197 — Library security advisory received (library D-405, D-406); WT-26
17 Nov 2026, 20:44 IST. From the Chuvadi library coordinator, approved by Arun: until patch releases land (Pdf 3.35.1, Sheets 2.2.1, Docs 2.4.1, Layout 0.3.1, a Print patch, Zip 1.0.2), apps that open outside files should (1) parse in a separate worker process with a memory cap and time limit (crafted files can crash the process with an uncatchable stack overflow); (2) use the untrusted-input options and limits (Xlsx, Docx, Layout, Zip; ApplyConditionalFormats false; no AutoDetectLayout.Open on uploads; UseEmbeddedFonts false for SVG export; MaxCharactersPerBlock about 5,000; spool and printer rules; Pdf resource limits, XFA scripts off); (3) not ship Pdf redaction, signature verification with a trust store, or page operations on files with hidden layers until Pdf 3.35.1. Coordinator's first reading of Reader main 24b2bac: Xlsx and Docx already use ForUntrustedInput; about 39 PdfDocument.Open sites have no limits; Protect redaction, the signature check and Arrange page operations all ship; Reader is on Pdf 3.32.0 / Docs 2.1.0 / Sheets 2.0.4. Foundation writes docs/foundation/SECURITY-ADVISORY-ASSESSMENT.md and Web writes docs/web/SECURITY-ADVISORY-WEB.md (worker cap, time limit, gateway survival) - assessments only, nothing changed until Arun decides. Coordinator's recommendation to Arun: the patched libraries become a gate for Phase 2 (production). WT-26: (b) - the portal accepts text that starts with a UTF-16 byte-order mark; UTF-16 without the mark stays refused.

## D-198 — Arun's decisions on the security advisory; PR #24 merged
17 Nov 2026, 23:38 IST. PR #24 merged on Arun's word (patch 32). On the assessment (D-197, docs/foundation/SECURITY-ADVISORY-ASSESSMENT.md):
- A1: the patched libraries (Pdf 3.35.1, Sheets 2.2.1, Docs 2.4.1; Print and Zip on the hosts that use them) are a gate for Phase 2. The Reader takes them in the one library move (D-186), with one shared open helper that sets PdfLimits on every PDF open. No host goes to production on Pdf 3.32.0.
- B2: a separate parse process on every host, built now (Arun chose this over the coordinator's and Foundation's lean B1). Documents are parsed and drawn in a helper process with a memory cap and a time limit, so a crafted file ends the helper, not the app, and unsaved work survives. Foundation designs it once for all hosts (options with pros and cons for the boundary, startup and page-speed cost measured, Android's constraints stated) and brings the design to Arun before building; the portal worker is hardened as part of it (operating-system memory cap, time limit per operation, Single mode refused in production, a message when a worker dies, repeat-crash slowing).
- C2: warn, do not hide, until Pdf 3.35.1: Protect says the redacted copy must not be relied on for sensitive material until the next update; the signature check shows what the signature says without the "trusted" verdict; page operations ask first when the file has layers. Condition kept: if the library chat says redaction can leave the hidden text in the output, Protect is hidden instead.
Five questions for the library coordinator are with Arun (reproducer files; what fails in redaction / verification / layers; conditional formats on Sheets 2.0.4; PdfLimits on the SVG path in 3.35.1; scope of the embedded-font weakness).

## D-199 — The library coordinator's answers; Protect hidden; all chats on Opus 5.5
18 Nov 2026, 00:14 IST. Answers from the library chats (probes on shipped code): stack-overflow reproducers exist - Sheets 2.0.4 sec08 kills the process in EvaluateConditionalFormats (the Reader calls it on every sheet with conditional formats) and sec-s1 kills Workbook.Load; Docs hyperlinks-248 / ins-248 crash Document.Load on a 256 KB stack; Pdf 3.35.0 has three new crashers (c08, c09 SVG; c23 CFF subroutine, raster and SVG). Redaction LEAKS (RED-16/17/18: secret text survives, VerifyPatterns reports clean); signature verification gives a WRONG VERDICT (SIG-12); page operations make OFF layers visible (OPS-02) and silently drop bookmarks, form, named destinations, page labels, language and tags on every file (OPS-03). Sheets conditional-format evaluator itself is affected (SEC-10 runs past 60 s, cannot be cancelled). On 3.35.0 neither SVG, PNG, text extraction nor the write side honour PdfLimits; 3.35.1 adds work scopes. Library fix plan starts 23 Nov (library D-408).
Applied under Arun's condition on C2 (D-198): Protect is HIDDEN until Pdf 3.35.1, with a line saying it returns with the next update. Signature check shows what the signature says with no trusted/valid verdict. Page operations ask first on EVERY file, naming what will be lost (OPS-03), plus the layer warning where there are layers. Open for Arun: Excel conditional colours - skip for all files until the fix, or keep. The parse-process prototype (B2) must survive sec08, sec-s1, hyperlinks-248 and c23.
Arun asked that all chats use Opus 5.5: the coordinator switched all twelve chats' model to Opus 5.5 (effort Medium) on 18 Nov 00:25 IST.

## D-200 — Excel conditional colours skipped until the library fix
18 Nov 2026, 01:05 IST. Arun chose (a): for all files, the Reader does not evaluate conditional formats (no EvaluateConditionalFormats call) until the Sheets release that fixes SEC-08 / SEC-10 is taken in the library move. Cell values and their shown text are untouched; only the conditional colours are not drawn. A short line on a sheet that has conditional formats says its conditional colours return with the next update. All hosts (shared Core). In patch 33.

## D-201 — PR #25 merged; handover document
18 Nov 2026, 01:31 IST. PR #25 merged on Arun's word: Reader main b193ab0 (patch 33: Protect hidden, signatures without a verdict, page operations ask first, Excel conditional colours skipped). All twelve chats wrote their pending lists; the coordinator compiled them into "Chuvadi Reader - handover and pending work" (https://claude.ai/artifact/An8jNo2sKZpmr5yHfkB8yi), with 55 open items for Arun. Coordinator routed to Foundation for its next patch: Mobile UI hooks-14 (H-27, H-28, H-29) and Web portal UI's two diffs (phone card labels, encoding rows 44 px). Found: Android has not applied Mobile UI hooks since 9 Nov, so those fixes are not on device until Foundation lands them; Web's patch 32 work (Sign-out card) is unpushed.

## D-202 — Parse-process design approved
18 Nov 2026, 12:04 IST. Arun approved Foundation's docs/foundation/PARSE-PROCESS-DESIGN.md (platform/foundation 82fe982) with every recommended option: A2 one long-lived viewing engine plus a short-lived engine per writing job; B1 Excel sends layout once, then cells by visible range; C1 Mac runs the app's own program again in engine mode (XPC only if the App Store is ever chosen); D1 Android engine as a service in its own process (android:process=":engine"), files passed as open handles; E1 engine starts in the background about a second after the first screen on desktop, E2 on first document on Android and for tool engines; F1 the certificate goes to the tool engine for that one job. Limits as the design states (heap cap, OS cap where the host has one, per-request time limits, 16 MB parse-thread stacks); death handling, no-loop rule and repeat-crash back-off as in section 5; portal worker gets its own engine plus the gateway hardening (section 6). Build order as section 10: (1) contract, engine and PDF viewing on Windows and Linux; (2) Word and Excel by range; (3) writing jobs and the smaller readers; (4) Mac and Android with their chats; (5) the portal; (6) the library move with the shared PDF open helper lives in the engine. Each step is its own PR, merged only on Arun's word, with every existing proof pixel-identical and the probe files contained.

## D-203 — Arrange close: the question stays; Save keeps the desks in the background (amends D-195 B)
18 Nov 2026, 16:24 and 16:39 IST, Arun's decision after his PC checks on main dab96c1 (patch 33), as stated by the Windows chat. Arrange still asks on app close with Save / Discard / Cancel, but Save opens no file dialog: it keeps the desks in the background and restores them on the next start. The named "Save session..." stays inside Arrange as a deliberate export. Discard clears them; Cancel keeps the app open. Arun confirmed (18:15 IST): Reset inside Arrange is the way to clear desks at other times. Foundation's area (BenchService, the close card). Arun's other PC results on dab96c1: bookmark Alt F4 asks, redaction-area close asks, Windows sign-out held with the question, bookmark edits survive tab switch and Home, Find near the top clear of the bar - all pass. Trackpad pinch that once left half the page below the screen: not reproduced, parked. Find highlight too wide on CAD drawings: a chuvadi-pdf 3.32.0 DocumentSearch box bug (KDMC LINAC floor layout: "ADJACENT" 197.4 pt against 128.8 pt real, "RESIDENTIAL" 468.7 pt against 141.6 pt; exact on normal PDFs); also over-redacts in find-and-redact once Protect returns; for the library chat via Arun.

## D-204 — Wide Find boxes on CAD drawings: cause found in chuvadi-pdf (library item 76)
18 Nov 2026, 18:01 IST, from the library coordinator. Cause: AutoCAD writes the CID (Type0, Identity-H) font's width table as an indirect object (/W 23 0 R); chuvadi-pdf's display-list FontWidths.BuildCidWidths reads /W and /DW without resolving indirect references, so every letter gets the default width of one em (8 x 24.67 pt = 197.4 pt for ADJACENT; true 129.0 pt). Same on 3.35.0. One-line fix (resolve both lookups) goes into the 3.35.1 redaction work; it fixes the long Find highlights and pattern over-redaction together. Any PDF whose CID font has an indirect /W is affected. Nothing for the Reader to change; re-check on the KDMC file after the library move (the file stays out of every repo and fixture).

## D-205 — Five decisions; a private, Arun-only early deploy of the portal
18 Nov 2026, 19:12 IST. Arun agreed to all five leans: (1) Android Open with and Share also list text, Markdown and HTML; (2) Android Back while the close question shows acts as Cancel; (3) Mobile UI F-5 option B - the phone's ⋮ row shows the text encoding (red note when bytes don't fit), the tablet a chip only when there is a note; (4) Linux refuses a print server other than localhost until the Print patch, with a plain message; (5) a private early deploy of the web portal on the production server, sign-in limited to Arun only, for his own testing with his own trusted files in Edge, Safari and Firefox. This deploy runs on today's libraries, so it stays Arun-only and is not Phase 2 go-live: D-198 (patched libraries) and D-202 (parse engine) still gate production use by anyone else, and the Terms and Privacy stay DRAFT until counsel's review.

## D-206 — Portal Sign out card: Arrange line tells the truth (WT-30)
24 Nov 2026, 01:11 IST. Arun agreed to the coordinator's lean (a), which Web Test also recommended. On the portal only, the Arrange line of the Sign out card says the arranging ends with the session and offers a download / Discard / Cancel and never says Save keeps the desks. The download is Web UI's option (b), "Save session..." (the desks as a file that opens in Arrange again, as in patch 32), rather than only the arranged PDF; the coordinator put this to Arun at 01:45 IST (change it if he prefers the PDF). Desktop and Android keep D-203. The portal's "nothing stays after you sign out" stands. WT-31 (WebKit move to sign out cut off now and then) stays with Web as a fix: sign out only after the move Home has finished.

## D-207 — Windows Test Package (23 Nov): BUG-19 expected behaviour; marks on restricted and password PDFs (BUG-26, MK30)
24 Nov 2026, 01:11 IST. Arun's Windows test run on main c160070 (446 tests: 333 pass, 74 fail - 8 Critical, 21 High - 38 info, 1 not run) is the source; package kept by the coordinator. BUG-19, as Arun stated in the report: encryption is never a restriction - after a tab is unlocked, Find, Press, Protect, the Arrange shelf and every other tool reuse the password already entered in that tab, or ask for it, and carry on. BUG-26 / MK30, Arun chose lean (c): when a file's permissions forbid changes, Mark (and every other writing tool) asks for the owner password first; on save the Reader always keeps the source's encryption and permissions (same lock in, same lock out), never an unlocked copy. Silent saves are not allowed: any save that cannot write shows an error and offers Save as (BUG-23, BUG-24, MK30).

## D-208 — Font written into documents for Tamil, emoji and accents (BUG-11, BUG-18)
24 Nov 2026, 01:11 IST. Arun chose lean (b): the Reader ships one open-licence (OFL) font family used only to write text into documents (Text marks, stamps, watermarks, page numbers, footers) - Noto Sans with Noto Sans Tamil, and Noto Emoji (monochrome) - embedded as a subset with ToUnicode. It is never used in the app's own screens, so it fits the rule "third-party fonts only to render documents". Same output on all five apps. Needs chuvadi-pdf TrueType subset embedding with ToUnicode (same ask as Mac L-1); taken at the library's next release, in the one library move.

## D-209 — Markdown and text viewers join the parse engine (BUG-14, BUG-15)
24 Nov 2026, 01:11 IST. Arun agreed: D-202's separate parse engine also covers Markdown and plain text, so a hostile file ends the engine, not the app, and Stop opening really stops the work. Folded into the D-202 build order after Word/Excel.

## D-210 — Locked files on save; text the file can't hold yet
24 Nov 2026, 01:53 IST. Arun agreed to every lean. (1) When only the open password is known: library ask "save with the file's own lock" (same file key and the source's lock entries, so the owner password is never needed); until it lands, those saves are refused with an error that offers Save as, and when the user does know the owner password the Reader re-locks with it today. (2) RC4 sources: same passwords and permissions written as AES-128 count as the same lock. (3) Until the D-211 font work lands, Text marks, stamps, watermarks, page numbers and footers refuse to save letters the file can't hold, naming them ("These letters can't be saved into the file yet: ..."); the mark stays on screen, nothing garbled is written.

## D-211 — Font for marks: the library's LiPi set, before production (amends D-208)
24 Nov 2026, 01:53 IST. chuvadi-pdf already has subset embedding, ToUnicode, Tamil shaping (IndicShaper) and a bundled LiPi font set with Tamil; only the stamp, watermark and page-number writers don't use them. Arun chose: Latin and Tamil from the library's LiPi set, monochrome Noto Emoji only for emoji, routed through the existing shaping + subset-embed path. It lands before production, not later. The coordinator confirms the LiPi set's licence first.

## D-212 — Library release scope
24 Nov 2026, 01:53 IST. 3.35.1 stays the security set plus two additions: a graphics-state-depth cap (C20) and PdfWorkScope in the SVG renderer (C12, C13, C19, C21 via SVG). 3.36 follows right after with the D-211 font routing, the keep-the-lock save (D-210) and the Press fixes (keep-original guard, honest percentage). The Reader takes 3.35.1 and 3.36 together in one library move before production.

## D-213 — Mac M-29: no Info.plist trial yet
24 Nov 2026, 01:53 IST. Foundation's option 1 (patch 35) is tested first; the UIApplicationSupportsIndirectInputEvents trial only if it fails.

## D-214 — Windows: hidden rows, columns and sheets; narrow window; code signing (amends D-172)
24 Nov 2026, 01:53 IST. Hidden rows, columns and sheets are hidden by default, as in Excel; one "Show hidden rows, columns and sheets" switch reveals them greyed, for viewing only (nothing written to the file). Below about 760 px the side bar floats over the page and closes after a pick. Code signing: an OV certificate issued to Sthraas (about $150-300 a year), bought at Phase 2 before production; a Microsoft Store listing later.

## D-215 — Web UI wording
24 Nov 2026, 01:53 IST. "language" (not "the document's language"); "Read this file as..." (not "Text encoding...").

## D-216 — Portal server answers; Windows user manual
24 Nov 2026, 01:53 IST. Arun has no production server yet; he will host it today or tomorrow and then answer Web's questions. The Windows tester's 500-page manual is held until patch 35 and step 1 land, so its screenshots aren't redone.

## D-217 — PR #28 merged (Windows host fixes); Tamil page numbers now (font option a)
24 Nov 2026, 02:24 IST. Arun merged PR #28 himself (Reader main 0d3c639, all five checks green): BUG-21/25 browser keys off and a Reopen panel when the page's browser stops, BUG-16 printing (pages handed as drawings, still raster per D-22), BUG-22 app name, SC27, SC20, ST16 tooltips, and the tab strip (shared Ui shell.css/shell.js). Foundation's patch 35 builds on it. Font, Foundation's option (a), Arun agreed: paths that already go through PdfDocumentBuilder (Arrange page numbering) switch to UseLipiFonts() now and write Tamil today, refusing emoji; stamps, watermarks, headers/footers and Text marks refuse Tamil and emoji until 3.36 (D-210, D-211). Bench re-run (Windows, e2fb8c1): watch-off run complete (overflows still 5.9-7.0 s); watch-on run died with an unhandled EngineFailed OOM drawing cad-floor-layout.pdf - bench fix asked of Foundation, Arun re-runs after.

## D-218 — Arun's own files named in the public repos: reword going forward
24 Nov 2026, 21:15 IST. Arun chose (a). Where the public repos name or describe his own files (Linux Test's RESULTS.md and BUGS.md call the KDMC drawing "Arun's KDMC LINAC site layout"; Foundation's two bench reports name cad-floor-layout.pdf), the text is reworded to "a real A1 CAD drawing (not in repo)". Git history is not rewritten. New entries never name or describe Arun's own files. Bench re-run on Windows with the crash watch on (6da01e1, synthetic drawing): stack overflow noticed in 38 ms (was 6,980 ms), c08/c09/c23 in 126-162 ms, every table finished, app stayed up.

## D-219 — Engine memory limits: 1 GB heap, 1.5 GB hard cap (desktop)
24 Nov 2026, 21:22 IST. Arun chose (a). On Windows, Mac and Linux each parse engine gets a 1 GB .NET heap cap and a 1.5 GB hard cap (Windows job object; the matching limit on Mac and Linux). Reason: real A1 CAD sheets drawn at 150 dpi peak near 560 MB, so 512 MB failed them at random. Bad files are still stopped and the app stays up. Drawing big sheets in strips (512 MB) is not taken now; it becomes a library ask only if memory becomes a real complaint. Android gets its own lower limit, proposed by Foundation.

## D-220 — Windows ships both an MSIX package and a setup exe
24 Nov 2026, 21:30 IST. Arun checked PR 28 on his PC (all good) and chose both installers. The Windows chat brings the tools, .NET and WebView2 bundling, install scope, file associations, signing (OV certificate at Phase 2, D-214) and the CI job, with pros, cons and a lean, before building. Vector printing (D-22): the coordinator asked the Chuvadi.Print chat for its release date and vector entry point on Windows, Mac and Linux.

## D-221 — Big pages on Android: tiles plus a size check; no 100 dpi
24 Nov 2026, 22:17 IST. Arun rejected drawing big pages at 100 dpi ("nothing is visible"). Instead: (1) pages larger than about A2 are drawn only where they are on screen, in tiles, re-drawn sharper on zoom, using chuvadi-pdf 3.32.0's PageRasterizer.RenderRegion (and PaintDisplayList with a page display list read once), so no library wait; (2) a size check while opening estimates each page's memory (page size and drawing weight) and, only when even tiles can't fit, says plainly that the drawing is too large for this phone's memory and to open it on a computer. Engine limits on Android as Foundation proposed: 512 MB heap / 768 MB stop on most phones, 384 MB / 512 MB on low-memory phones (3 GB or less, or the low-RAM flag). Built in the engine's Android step, after patch 35; the Android chat measures on a real mid-range and a low-memory phone before the numbers are fixed. Tiles may later serve desktop too.

## D-222 — Windows installers: our own C# setup exe, built now, released after code signing
25 Nov 2026, 08:47 IST. Arun agreed to every lean of the Windows chat: our own C# setup exe (no Inno Setup or WiX, so no third-party code is shipped), MSIX via Microsoft's MakeAppx and SignTool, self-contained .NET for both, per-user with an all-users option, all seven types (.pdf .docx .xlsx .txt .md .html .htm) as Open with, and on uninstall ask with keep-settings as the default. The installer and the release workflow are made ready now, test-signed; real installers go out only after the OV code-signing certificate (Phase 2, D-214). Vector printing (D-22): Chuvadi.Print says Mac and Linux (CUPS/IPP) print vector today; Windows vector needs Pdf.Vector 0.1.0 (three questions with Arun in the Print chat, then 2-3 days). The Reader's vector set is Print rc.6 + Pdf.Raster 0.2.1 + Pdf.Vector 0.1.0, with no wait for 1.0.0.

## D-223 — New files from locked pages; Tamil page numbers wait for 3.36 (amends D-217); two page numbers
25 Nov 2026, 09:10 IST. Arun agreed to the coordinator's leans on Foundation's three questions. (1) Merge, split, desk Bind/Lift and flatten on a locked file's pages: the new file gets the same open password and permissions as the locked source; when sources have different locks, ask which one to use. (2) Page numbers refuse Tamil until 3.36, like the other writers (3.32.0 can't measure LiPi text for centred or right-aligned numbers); Text marks and page numbers switch together with 3.36. (3) AR18: when a desk has page numbering on and its footer also carries a page number, ask before Bind: keep both, numbering only, or footer only. Nothing is changed silently.

## D-224 — Patch 35 merged; Pdf.Vector questions settled via the library side
30 Nov 2026, 20:13 IST. Arun said merge: PR #29 (patch 35) merged into arunshivab/chuvadi-reader main at 4ffd755, head 41e5285 with Foundation's D-223 top-up (items 1 and 3), all five checks green, all commits authored by Arun Shiva B. All build chats were asked to take it (Windows also re-tests BUG-25 and AR51 and continues the D-222 installers; Mobile UI updates encnote.py and the feature list for D-214), and every test chat to re-test on its platform's patch 35 build (Mac Test M-29, Web Test WT-30). The three Pdf.Vector 0.1.0 questions were answered by Arun through the library coordinator (D-419, 26 Nov, all as the Print chat leaned); Print now moves to rc.7 under library coordination. Foundation's next step: engine step 1 with the D-219 limits, due 2 Dec.

## D-225 — Header/footer held until the library fix; ask for the permissions password before page operations
1 Dec 2026, 00:03 IST. Arun took the coordinator's leans. (1) Header/footer is held (greyed, "comes back with the next update"), as D-198 holds redaction, because the library's HeaderFooter.Apply deletes page text when a page keeps its font list in a separate object (/Font n 0 R). This covers Protect's header/footer and desk footers. It comes back when the library fix is released and taken. The bug and the /P bit-12 permissions read went to the library coordinator. (2) Page operations (merge, split and extract, Arrange, Bind) on a file whose permissions forbid assembling pages ask for the permissions password first, as Mark does for files that forbid changes (D-207). Nothing is written without it.

## D-226 — Thumbnails become small raster images (BUG-25)
1 Dec 2026, 00:03 IST. The Windows chat found the BUG-25 memory in the page renderer: every thumbnail is a full-page SVG with live text (Chromium: 141 MB to about 890 MB after dropping three files on Arrange, 2.5 GB peak; 268 MB with thumbnail text hidden). Arun chose (a): small raster thumbnails made with Chuvadi's own Pdf.Raster at thumbnail size, not (b) grey-bar SVGs. Foundation builds it in shared Ui. The Windows chat's webview2-memory.ps1 gives the real WebView2 numbers before and after.

## D-227 — Phone gets "Open session…" in Arrange; PRs opened by Arun from a compare link
1 Dec 2026, 00:03 IST. (1) Phone Arrange gets "Open session…", because the phone sign-out card can already save a session. (2) The tooling on the chats' side re-adds an attribution line whenever a PR description is saved from there. From engine step 1 on, Foundation pushes the branch and gives the coordinator a compare link plus the full description, and Arun opens the PR, so no attribution line ever appears. PR #29's old line is Arun's to delete on the PR page.

## D-228 — Visible signature box
1 Dec 2026, 01:23 IST. Arun took the coordinator's leans on the Windows chat's design. It applies to Protect > Sign with certificate and arrives when Protect returns with Pdf 3.35.1. (1) Placement: the box starts at the bottom-right of the last page, already showing, and can be dragged or resized before signing. (2) Wording: "Digitally signed by <name from the certificate>" and the local date and time (e.g. "1 Dec 2026, 01:20 IST"), with tickboxes to add the signature's Reason and Place lines. It never says "valid" or "verified". (3) Handwritten-signature picture: optional, a JPEG or PNG chosen each time and never kept by Chuvadi (no remembered copy, no drawing for now). (4) Visible box ticked by default, with "Don't show a box on the page" one click away. (5) A new signature on an already-signed file gets its own box; if it would cover an earlier signature's box, Chuvadi warns and suggests moving it, but doesn't block. Built in shared Ui so every app gets it.

## D-229 — Patch 36 merged; WT-34 first in patch 37
1 Dec 2026, 04:36 IST. On Arun's word "merge when green" (03:12 IST), PR #30 (patch 36) was merged into arunshivab/chuvadi-reader main at 666d28f, head 13c25c3. All five checks passed. The osx-arm64 launch check had to be re-run three times because GitHub had no Mac arm64 runner, not because of the code. Arun opened the PR himself from Foundation's compare link, so it carries no attribution line. Patch 36 covers B-38, B-39, B-40, AT-33, P-10, P-11, D-225 (header/footer held; permissions password before page operations), WT-32, and Web UI D-206, AR51 and D-227. Web Test found WT-34 (High, security, portal only): Arrange's Open session… reopens any file path a session file names. The code was already on main, no server is deployed, and the fix comes first in patch 37, before any portal deploy. The WT-30 reopen option ((a) match by name / (b) embed / (c) reword) is with Arun; the coordinator leans (a).

## D-230 — Reopening a portal session matches PDFs by name (WT-30, closes WT-34's paths)
1 Dec 2026, 08:22 IST. Arun chose (a). When a downloaded session file is opened again in Arrange, each missing source is matched by its file name to a PDF the person has uploaded in this session. It is never opened by a path from the file. The skip line says plainly which file to upload again to bring its pages back ("upload text-13.pdf again to bring its pages back"). The session file no longer carries server paths, so the files stay small and nothing extra is kept on the server. This is the same change as the WT-34 fix (High, security): on the portal, sources and image pages open only from the person's own session. Foundation (Core BenchService.ImportSessionAsync) and Web build it first in patch 37, before any portal deploy. Not chosen: (b) embedding the PDFs in the session file (big downloads, a format change on every platform) and (c) rewording only.

## D-231 — Order after patch 36
1 Dec 2026, 08:44 IST. Arun reordered the work. WT-34 + D-230 (portal security) go alone as patch 37, so it can merge soon. Then engine step 1 with the D-219 limits, proved on Windows by the Windows chat and Arun as soon as the Windows host part is pushed. Then AT-39, AT-37, AT-40, D-228 and D-226 as the next patch.

## D-232 — Android Test's three questions
1 Dec 2026, 11:18 IST. Arun took the coordinator's leans. (1) Share takes one file at a time in Phase 1; multi-file Share comes later. (2) Every save shows a short "Saved → <file>" message, so it's always clear where the file went. This is shared Ui (Foundation), in the patch after engine step 1. (3) AT-14 (C), where the first page waits for the Ready signal (0.5 s on the phone, 1.8 s on the tablet), is deferred to the Android engine step, which rebuilds how files open on Android. Fixing it now would be redone.

## D-233 — Patch 37 merged (WT-34 + D-230)
1 Dec 2026, 11:24 IST. Arun merged PR #31 (patch 37) into arunshivab/chuvadi-reader main at e2c5f7d (head 5266b15). All five checks passed on the first run. On the portal, a session file never opens a path: sources and pictures match the person's own files in this session by name, and the downloaded session file carries no server paths. Desktop and Android are unchanged. Build chats take it; Web Test re-tests WT-34 and WT-30 so the portal can win back its sign-off. Foundation goes on to engine step 1 (due 4 Dec).

## D-234 — AT-40 Back, B-41 sheet counter, M-30 diagnostic
1 Dec 2026, 23:09 IST. Arun took the coordinator's leans. (1) AT-40: on Android, Back from the Reader goes to Home, and Back on Home leaves the app, asking first if anything is unsaved, as on the phone and as usual on Android. The Android host stops walking the web view's history; Foundation adds the small hook. (2) B-41: with hidden sheets switched off, Excel's sheet counter counts only the shown sheets ("1 / 2"), matching what the arrows and number box can reach. (3) M-30: Mac Test runs a runner-only diagnostic of UIApplicationSupportsIndirectInputEvents on the macOS 15 Intel VM, and nothing is adopted in the app. If real Intel Macs turn out to be affected, Foundation makes the rail open on pointerenter for a mouse or pen, and a tap acts at once. (1) and (2) go in the patch after engine step 1.

## D-235 — Windows patch 36/37 re-test; patch 38 opened as PR #32
3 Dec 2026, 00:50 IST. Windows Test re-tested platform/windows c911526 (= 89a70bd, patch 36 + 37) on Arun's laptop with made-up files only; package "Chuvadi-Reader-Windows-Patch36-Retest-2026-12-02" kept by the coordinator. B-38, B-40, AT-33, WT-32, D-225 (1)(2) and AR51 pass. B-39 passes for Save as (the note stays on Windows) but Arrange Bind from an open-password file unlocked in its tab fails ("This PDF is encrypted…", no file written). B-39 with a permissions-password unlock keeps the same lock with no note: intended (D-207/D-210). Still failing: AR59/BUG-25 (Critical; shelf hangs, no recovery panel, nothing logged; D-226 plus a hang panel and logging), CR21 (closing the tab doesn't stop the work; 12.7 GB peak), BUG-19/AR19 (unlocked files refused on the shelf), VW19 (date shown as serial), B-41. New: NEW-1 second windowless process on a second launch (held for Arun; lean single instance), NEW-2/NEW-3 (Windows host: blank window and off-screen dialog after a monitor is unplugged), NEW-4 (Ctrl+Shift+S swallowed while a text box has focus). Sent to Foundation (shared Ui items, for the patch after 38) and Windows (NEW-2, NEW-3). Held for Arun: NEW-1, PS13, PR19, MK16, RD39. Release items stay with Arun: ST07 (counsel), SC28 (code signing). Arun opened PR #32 (patch 38, engine step 1) from Foundation's description; its CI did not start on its own and was started by workflow dispatch on platform-foundation-38.

## D-236 — Held items from the Windows re-test, AT-44 and M-30
3 Dec 2026, 00:46 IST. Arun took all the coordinator's leans. (1) NEW-1: single instance on Windows; a second launch hands its file to the running window and exits (Windows chat). (2) PS13: the "Name new files" setting governs every suffix the Reader writes (-marked, -edited, -pressed, (signed)) (Foundation, shared Ui). (3) PR19: signing with an expired certificate warns first and lets the person continue (Foundation). (4) MK16: drawn signatures are deferred until after Phase 1. (5) RD39: Find is prefilled with the selected word (Foundation). (6) AT-44: Android Back first closes whatever is open on top (Find bar, sheet, card); the next Back goes Home (Foundation, with P-12). (7) M-30: no real Intel Mac is available, so at 00:51 IST Arun chose option 2: Foundation makes the View rail open on pointerenter, and a click or tap acts at once without needing :hover first (shared Ui). The Info.plist key UIApplicationSupportsIndirectInputEvents is not adopted. Mac Test checks the rail on macOS 26, 15 and 15-Intel, and the other test chats check it on their platforms. (1)–(3), (5), (6) and (7) go in the patch after 38.

## D-237 — Foundation runs its whole list; the library release closes the rest
3 Dec 2026, 01:34 IST. Arun agreed with the coordinator. Foundation works through all of its shared code without waiting on other chats: the patch after 38 (CR21 real case, D-226 thumbnails, M-30 rail, AT-40/AT-44, B-41, PS13, PR19, RD39, VW19, D-228, NEW-4 done, the single-instance hand-over fix if it is in shared Hosting), then engine step 2 (Excel and Word in the engine). The other chats take each patch and test it. What Foundation can't close alone: the library items (HeaderFooter text loss and the /P bit-12 read (D-225), redaction (D-198), Excel conditional formats (D-200), the signature-box drawing bugs) come back when the library's next release has them, taken in one move; each platform's engine host side (Linux's two host lines, Android's engine step AT-14, and whether Mac and the portal use the engine); proof on each platform by its test chat; and Arun's merges. The coordinator asks the library coordinator which release will carry those fixes and when.

## D-238 — Patch 38 (engine step 1) merged
3 Dec 2026, 02:57 IST. On Arun's word "merge", PR #32 (patch 38, engine step 1, D-202/D-219) was merged into arunshivab/chuvadi-reader main at 6ca4c94, head e5aa4cd. The pull_request run (46949360183) passed all five checks after one re-run of the Mac jobs, which GitHub had cancelled for want of a runner. Arun opened the PR himself from Foundation's description, so it carries no attribution line. All build chats take main 6ca4c94: Windows already reads in the engine; Linux adds the same two host lines as Windows; Android, Mac and the portal are unchanged (no engine host registered). Every test chat re-tests on its platform's patch 38 build. Patch 39 is being built on platform/foundation-pr39.

## D-239 — Morning decisions: PS13 Ask, the save's lock read, API 35, WT-35, AT-45
3 Dec 2026, 07:38 IST. Arun took the leans. (1) PS13 "Ask" in "Name new files" (patch 39 note): (b) the save dialog suggests the original name, and choosing the source itself is refused with "Choose another name" (Foundation). (2) Patch 41's lock read before a tab's save: (b) ask the viewing engine, which has the tab's file open, for its lock; no bytes cross and nothing is parsed in the app (Foundation, the next patch after 41). (3) API 35 coverage: (d) Android Test runs one round per patch on the API 35 emulator with the WebView taken from the API 36 image already in CI (no outside source), plus (a) one check on a real Android 15 phone before release. (4) WT-35: the portal's Settings hide the desktop-only items; Web UI applies its proved diff (proposal/web-ui-wt35-portal-hides-desktop-settings.patch) through Foundation's shared Ui. (5) AT-45: Merge, Split and Bind ask the D-198 question only when at least one file would lose something; otherwise they go straight to the save picker (Foundation). Patches 39, 40 and 41 are ready for Arun to open in order; their bodies are on platforms main 1c06741.

## D-240 — Arun's answers on the evening list (1–11)
3 Dec 2026, 23:40 IST. (1) Library timing: (b), one Pdf 3.37.0 with JPEG 2000 as planned (not the coordinator's lean of an early cut); the Reader waits for it, and the header/footer, permissions read, rotated signature box and redaction fixes come with it in one move. (2) NEW-1 hand-over (Foundation, shared Hosting): (a) the running copy waits 5–6 s instead of 1–1.5 s, plus the fix for the listener that can stop for good, and one log line per launch. (3) NEW-1 fallback (Windows): (a) a fallback copy gets its own WebView2 cache folder, removed on exit; and yes, the start-up clean-up skips cache folders in use. (4) AT-46: (a) Foundation's router tells "opened" (Open with, Share, a second launch with files) from a drop; "opened" always opens as a document, a drop on Arrange still goes to the shelf; Android passes "opened". (5) Android versionCode: (a) the release build takes it from the CI run number. (6) Android working copies: (a) tidy at start-up, keeping copies that an open tab or Recent points at. (7) Linux E-1: the coordinator's lean, (b) the engine sets RLIMIT_DATA 1.5 GB on itself after a measurement, (c) a cgroup cap later. (8) Ubuntu 24.04 and 26.04. (9) The .deb is self-contained. (10) .deb only (no AppImage). (11) The splash setting on Linux stays as it is. At 23:42 IST: (12) the Linux package placeholders (app id in.chuvadi.Reader, maintainer Sthraas Intelligence Pvt Ltd <maintainer@chuvadi.in>, homepage chuvadi.in, licence) are OK for now, and the coordinator reminds Arun to recheck them before any public release; (13) B-37's second lock: agreed, once the secure printing design is done; (14) B-42 and HO33: agreed, Linux Test's leans (Foundation, patch 43); (15) sign-outs that can't be held are accepted as OS limits and said so in the help; (16) Mobile UI M-1: B, on Arrange the phone's ⋮ sheet shows the Arrange part first; (17) M-2: A, keep the name-only encoding chip on narrow tablets.

## D-241 — Patch 39 merged
4 Dec 2026, 01:20 IST. On Arun's word "merge", PR #33 (patch 39: Windows re-test fixes B-39 Bind, BUG-19, AR59, CR21, NEW-4, VW19; D-226 raster thumbnails; D-234/D-236 items; engine restart at once) was merged into Reader main, head fff471a. All five checks passed first time. Patch 40 is next.

## D-242 — Patch 40 merged
4 Dec 2026, 01:43 IST. On Arun's word "merge", PR #34 (patch 40, engine step 2: Word, Excel by range, text, Markdown and HTML read in the engine) was merged into Reader main, head 0283721. All five checks passed first time. Patch 41 is next.

## D-243 — Patch 41 merged
4 Dec 2026, 01:56 IST. On Arun's word "merge", PR #35 (patch 41, engine step 3: every tool that reads or writes a file runs in an engine, each writing job in a short-lived engine of its own) was merged into Reader main, head 6d18bce. All five checks passed. Patch 42 is next.

## D-244 — Patch 42 merged
4 Dec 2026, 02:21 IST. On Arun's word "merge", PR #36 (patch 42: D-239 PS13 Ask, the save's lock read in the engine, WT-35, AT-45; AT-47/AT-48 touch targets) was merged into Reader main, head bd89b7c. All five checks passed (Mac jobs re-run once after GitHub cancelled them for want of a runner). Patch 43 is next.

## D-245 — AT-50: the Arrange desk ⋯ menu as a bottom sheet on touch shells
4 Dec 2026, 02:22 IST. Arun chose (b): on the phone and tablet shells, Arrange's desk ⋯ menu opens as a bottom sheet (every item reachable, 44 px targets), as the phone's other menus already do; desktop keeps its normal menu. Foundation adds it to patch 43, proves it, and then writes the final PR text; patch 43 is opened only once it is complete.

## D-246 — Patch 43 merged
4 Dec 2026, 03:21 IST. On Arun's word "merge", PR #37 (patch 43: D-240 NEW-1 hand-over and AT-46 "opened", D-245 AT-50 desk menu sheet, Mobile UI H-35/H-34/H-36, Linux's engine findings, Linux Test's B-42 and HO33) was merged into Reader main, head 3286c0f. All five checks passed (the osx-arm64 launch re-run once). Every build chat takes the new main; test chats re-test.

## D-247 — Answers after the pause: B-44, B-45, B-46, W-10 to W-13
13 Dec 2026, 23:17 IST. (1) B-44: A, a Word, Excel or text tab whose engine stopped gets Try again as PDFs do, and loses the "marks and changes are kept" line (Foundation). (2) B-45: B now (not the coordinator's lean of A first): the app reads a viewer file's bytes itself, with a cancel, and sends them to the engine to parse, so a stuck disk never holds the engine; large text files get a size limit (Foundation, shared seam). (3) B-46: A, a faulted exchange is treated as an engine stop, with the usual message and back-off (Foundation). (4) W-13: (a) each host registers its engine's start time and limits in the kit; the portal starts its engine on the first document with 768 MB heap under its 1 GB cap (Foundation, then Web). (5) W-10: (b) the portal keeps appearance settings only (theme, size, name) in the person's own browser; nothing on the server; the footer reads "Saved in this browser" on the portal (Foundation's settings seam, Web's bridge, Web UI's text). (6) W-11: a portal session ends after 30 minutes idle or 8 hours in all, and its files are deleted (Web). (7) W-12: keep Web's words for the ended-session page (Web UI may still offer other words).

## D-248 — Windows push, Windows re-test, Mac M-30, Intel wording, right-click menu
14 Dec 2026, 00:19 IST. Arun took all the leans. (1) Windows: the patch 43 merge on Arun's PC (4ad6409f) stays unpushed until Foundation's one-line NewFileLock.Merge fix (Made[Path.GetFullPath(k)] = v) lands in patch 44; then both are pushed together. (2) Windows Test: test the pushed beb9ac4 build on Arun's laptop when he is next at it (option A), then repeat only the engine items on patch 43. (3) M-30 is back with the rail fix (and M-31 is the same bug): (a) Foundation refines the fix (close on pointerout only for a mouse; no visible change on a touch hover, or act on pointerup for touch), once Mac Test's event-log run confirms the cause. (4) Mac sign-off wording: (A) "verified on GitHub's macOS 15 Intel VM only, not on real Intel hardware". (5) The Mac's own right-click menu stays (a).

## D-249 — Overnight questions and the morning status asks (14 Dec)
14 Dec 2026, 09:53 IST. Arun took the coordinator's lean on every question 1 to 14. (1) Mac engine memory cap (Mac DECISIONS-FOR-ARUN item 1): (c) a generous cap baked into the app (about 1.5-2 GB) as a backstop, plus the watched limit for the engine; in line with the 24 Nov 1 GB heap / 1.5 GB hard cap. (2) M-34 (a collapsed rail button reports its expanded frame, so an accessibility press lands on the next rail; seen on macOS 26, the desktop portal and Windows): Foundation's option (a), a collapsed rail button holds only its icon; it is the FIRST piece of patch 45. Patch 44 stays exactly as tested. (3) M-33 (one app crash on macOS 26 inside Apple's text-input code): treated as Apple's bug; the Mac chat files FB-2 if it comes back; not a patch 44 blocker. (4) Commits authored "Claude" on test branches (platform/mac-test 30adbe3a..d2587878; platform/linux-test ec348f0c): left as they are, noted; every new commit is authored Arun Shiva B <arunshiva@gmail.com>. (5) Foundation A: inside the engine, page reading runs on its own 16 MB threads on every platform (one code path), in patch 45. (6) Foundation B: the portal places each engine in its own memory group through a hook on ProcessParseEngineHost that runs right after the engine starts; in patch 45. (7) Windows' finding: Foundation's TrySend still flushes with no time limit, which blocks proving the D-240 fallback copy; the fix goes in patch 45. (8) Windows Test (amends D-248 item 2): skip the separate beb9ac4 run and test once when Windows has patch 44. (9) Mac: the window keeps the Mac's own centring; the Help menu stays as macOS gives it until the Ui has help to open; D-148 the Foundation lands the privacy line for the Local Network prompt. (10) M-33 and release: sign off with M-33 listed as a known Apple issue, provided it does not come back in the re-run and sign-off runs. (11) Linux laptop checklist: items 5 and 7 (printing; sign-out with unsaved work, about 15 min) now, all 11 items before release. (12) Android's engine step (D-202 step 4) starts now; it closes B-42 on Android and unlocks the cold-open speed-up. (13) Android Play release needs Arun's inputs (final domain, upload key, store listing assets); open until he gives them. (14) Web Test: WT-39 holds the Web sign-off until a clean build passes (patch 44 has the fix); WT-38, on a phone the browser's Back closes Find first, as the Android app's Back does (Web wires it). Question 15 (when and what the library ships) is for the library coordinator, not the Reader coordinator; Reader-side suggestions go to the library coordinator. Patch 44 PR opened by Arun as #38 (head c48fed0).

## D-250 — Patch 44 merged; Web UI N-7 and N-2; real-device checks
14 Dec 2026, 11:19 IST. Arun said "merge": PR #38 (patch 44, head c48fed0, all CI green) merged into Reader main as 5b1efb8. Windows pushes its patch 43 merge plus patch 44; Mac, Android, Linux, Web, Web UI and Mobile UI take it; Linux Test, Web Test, Mac Test, Android Test and Windows Test re-test. Arun took the coordinator's leans: (1) Web UI N-7: the portal's Settings footer says "Appearance is saved in this browser" (true on every page). (2) Web UI N-2: one engine per signed-in person on the portal, with a session cap, after release (low priority). (3) Android Test real-device checks: (a) Arun runs a 20-minute checklist on his own Android phone (and any tablet at home); no outside device-farm service.

## D-251 — Greeting name in the browser; Android engine memory and file access
14 Dec 2026, 11:26 IST. Arun took the coordinator's leans. (1) Web: the greeting name is kept in the person's browser with the appearance settings, as D-247 said ("theme, size, name"); patch 44 still ends it at sign-out, so the Foundation makes the one-line change in its next patch (after patch 45, with Web UI's N-7 footer wording). (2) Android E-A (amends D-221): one heap cap of 512 MB for the engine on every phone, since Android sets it once per app; the per-phone memory stop (768 MB, 512 MB on low-memory phones) covers low-memory phones. (3) Android E-B: the engine opens the app's working copies by path, as on the desktop; no change to the shared contract for open handles.

## D-252 — Patch 45 merged
14 Dec 2026, 11:45 IST. Arun said "merge": PR #39 (patch 45, head f3b5917, all CI green) merged into Reader main as 172d177. It carries D-249's patch 45 (M-34, the engine's own 16 MB threads, ProcessParseEngineHost.AfterStart for the portal, the 6 s hand-over limit, D-148) and AT-37, AT-43, AT-49, WT-37, WT-29, WT-33 and Mac's never-drawn tab. Every platform takes main 172d177; the test chats re-test their items on it. Patch 46 (greeting name, D-251; Web UI's N-7 footer wording) follows.

## D-253 — Patch 46 merged
14 Dec 2026, 18:11 IST. Arun said "merge": PR #40 (patch 46, head 38ed5fa, all CI green) merged into Reader main. It carries D-251 (the greeting name kept in the person's browser with the appearance settings) and Web UI N-7 (b) (the portal's Settings footer reads "Appearance is saved in this browser"). Every platform takes the new main; Web Test re-tests WT-36 with the name. Patch 47 (Foundation) builds on it.

## D-254 — Web UI N-8: Ctrl F with words selected
14 Dec 2026, 18:12 IST. Arun chose (b), the lean of Web UI and the coordinator: when Ctrl F (Cmd F) fills the Find box from the page's selection, the filled-in words are highlighted, so typing replaces them; Enter still searches the selection. Shared Ui, every platform (it was the same on the portal, Windows and the other hosts). Web UI writes the exact diff with proofs on all profiles; the Foundation lands it in patch 47.

## D-255 — Patch 47 merged
15 Dec 2026, 00:13 IST. Arun corrected the PR text (M-30 not cured, M-36 fixed 6 of 6) and said "merge": PR #41 (patch 47, head 063d684, all CI green) merged into Reader main. It carries the portal's engine-death event and worker seeding (W-3, W-4), engine memory as the app holds it (Linux 36c), the deep-work pool, rail pointers on macOS (M-34 stand-in pointer, M-30 capture release), P-14, AT-49 on tablets, AT-53, M-36 and N-8 (D-254). Open after it: M-30 (intermittent on the 15-Intel VM) and M-34's macOS 26 remainder (WebKit keeps the stand-in pointer pressed). Every platform takes the new main; Mac Test signs off on Mac's patch 47 head.

## D-256 — Usage pause: finish current runs, then wait for Arun
15 Dec 2026, 00:35–00:37 IST. Arun, to save weekly usage ("72% in half a day"): every chat finishes only the run or task it is in the middle of, pushes it, then stops. No new work or new runs. Scheduled check-ins move to every 60 minutes and only look. Questions are written in each chat with options and a lean, and wait for Arun. This overrides the "never let a chat idle" rule until Arun or the coordinator says resume. The "Chuvadi monorepo audit" chat was moved from Fable 5.2 to Opus 5.5 and its running reply stopped; it stays stopped until Arun decides. The coordinator relayed this to all 13 platform chats at 00:38 IST.

## D-257 — Work resumed
21 Dec 2026, 15:37 IST. Arun: "Continue all chats... Start all work...". The usage pause (D-256) and the full stop of 15 Dec 01:17 IST (all chats' scheduled check-ins switched off, running replies stopped in Linux Test, Web, Web Test, Mac and Windows) are over. Nothing had moved in between: Reader main still 263d085, no PR open, every branch as on 15 Dec. The coordinator told all 13 platform chats at 15:38 IST to pick up where they stopped (checking first what a cut-off reply left behind) and to schedule their own check-ins again every 60 to 120 minutes. The "Chuvadi monorepo audit" chat had already been resumed by the library coordinator (D-598) and was not messaged.

## D-258 — Patch 48 opened; Arun's answers of 22 Dec 03:09
22 Dec 2026, 03:05–03:09 IST. Arun opened patch 48 as PR #42 (platform-foundation-48, c12b865b, on Reader main 263d085). He confirmed both calls Foundation took on leans: WT-40 (a) (Find opened again comes with the last search highlighted) stays, and M-34's macOS 26 remainder is a known VoiceOver limitation for this release, no code. Web: W-6 confirmed as built, W-15 option (a): a 1,792 MB kernel cap per worker, heap cap 1,536 MB. Windows Test user manual: Arun chose (b), expand towards about 500 pages with a step-by-step task chapter for every feature and a full illustrated reference of every card (about 150 more screenshots, about 3 more working days), against the chat's and the coordinator's lean (c). Merge of PR #42 waits for green CI and Arun's word.

## D-259 — Patch 48 merged; Mac engine on by default with 48; N-9 (b); viewers' Find keeps its words
22 Dec 2026, 12:39 IST. Arun said "merge": PR #42 (patch 48, head c12b865b, all 5 checks green) merged into Reader main as a14b137. Every platform takes the new main. Mac: engine on by default goes in together with patch 48 (option b): Mac applies docs/mac/engine-on-by-default.patch when it takes 48, CI on all four, then Mac Test re-checks. Web UI: N-9 (b) and the viewers' Find keeps its words (yes), on the coordinator's leans. Web's W-16 (WT-41, break page shows UTC time) and W-17 (engine death linked to its file for EngineViews.Read and EngineJobRunner.RunJob) fetched from the Web chat and put to Arun; web-wt41 waits for his answer.

## D-260 — W-16 (a), W-17 (a), Windows Test restarted in a fresh chat
22 Dec 2026, 23:35 IST. Arun took the coordinator's leans. W-16 (WT-41): (a) the portal's short-break page drops the UTC clock time and says "ready in N seconds; this page tries again by itself"; Web merges web-wt41 with a gate. W-17: (a) the Foundation passes the file's path in EngineViews.Read and fingerprints a job's bytes in EngineJobRunner.RunJob, so a file that stops those engines is refused too; patch 49 piece 3 if the Foundation has room before release. Windows Test's chat stopped answering after 22 Dec 03:12 IST (its page no longer loads); a fresh Windows Test chat takes over with a handover (manual doc, (b) scope, steps file, patches 46–48 on Windows 6defe5e4, checks A–D passed). New chat 054d202c-9d4d-3a2d-b5c8-6a70cd2005ca (project Chuvadi PDF editor), handover sent 23:45 IST.

## D-261 — Patch 49 merged
25 Dec 2026, 00:55 IST. PR #43 (patch 49, platform-foundation-49 8891b783: N-9 (b) and the viewers' Find keeping its words (D-259, B-49), AT-55 reading place kept on the phone/tablet shell switch, W-17 (D-260) engine deaths of reads and jobs tied to their file) merged into Reader main as b3edb68. On 23 Dec the trimmed osx-arm64 launch was twice cancelled for want of a runner; Arun chose (b), wait for it rather than merge without it, and it passed on 23 Dec at 10:50 IST, so all five checks were green. Linux finding 9 (3 of 32 early host-kit runs on 49, 0 of 24 on 48, not shown to be new) is watched, per Linux's and the Foundation's lean (b).

## D-262 — AT-56: empty files and non-PDFs say what they are
25 Dec 2026, 02:53 IST. Arun chose (a), the lean of Android Test, the Foundation and the coordinator: the shared damaged-file page tells three cases apart. An empty file gets "This file is empty", a file with no %PDF header gets "This isn't a PDF"; both show only Close this tab. Damaged PDFs keep today's page with Try to repair. The fix is already on platform/foundation d00c8ffc as patch 50 piece 2; Android Test re-tests with R-01a when Android pins it. AT-57 (recovery banner's × 17 px on touch) is fixed in Mobile UI 80352cff and closes when Android pins it.

## D-263 — Patch 49 held off the portal; Measure wording; one Windows run; no own Mac
25 Dec 2026, 03:00 IST. Arun took the coordinator's leans. (1) Web: patch 49 is held off the portal (b) until the Foundation fixes the reload crash Web found (an ordinary page reload sometimes ends the person's engine and is counted as a crash: 4 of 29 reload runs with 49, 0 of 15 before; with W-17 that can refuse a good file). The Foundation takes the fix (patch 50); the shared engine code refuses after two crashes in one process too, so every platform benefits. (2) Windows Test's Measure finding: (a) the card's words change to "Click two points on the page to measure." (Foundation, one line); dragging is not added. (3) Arun's single Windows run: (a) after Windows takes patch 49, one run covering 46–49. (4) Mac Test's self-hosted runner suggestion: Arun has no Mac, so Mac Test keeps using GitHub's runners at quiet hours.

## D-264 — Del removes a selected mark; Excel Copy all says hidden parts were copied; width buttons work in Word and Excel
25 Dec 2026, 03:57 IST. From Windows Test's manual writing; all shared Ui, for the Foundation (patch 50 or the next). (1) Mark: (a) Del and Backspace remove the selected mark, undoable with Ctrl+Z, and never while focus is in a text box or text field. (2) Excel Copy all: (a) it keeps copying everything, hidden rows and columns included, and its message says that hidden parts were copied. (3) The width buttons in the Word and Excel viewers: (b) make them work there (Arun chose this over the coordinator's lean of hiding them); the Foundation designs what "width" means for a reflowing Word page and for an Excel grid and brings any choice with options and a lean.

## D-265 — Patch 50 opened as PR #44; width in Word and Excel is W-A and X-A, in patch 51
25 Dec 2026, 05:13 IST. Arun opened PR #44 (platform-foundation-50, 9d20ee63; pieces 1-6: D-263 reload is no crash and the Measure words, the missing-engine bar, D-262 empty and non-PDF pages, D-264 (1) and (2)). Merge on Arun's word once all checks are green, including the osx-arm64 launch check (re-run of 51680810857, as with patch 49). D-264 (3), from Foundation's proposal docs/coordination/proposals/D-264-3-width-in-word-and-excel.md: **W-A** for Word (Narrow about 600 px, Normal the file's own page width as today, Wide the window less margins; the text reflows, width never zooms) and **X-A** for Excel (Narrow fits the sheet to the window with columns shrunk in proportion, never below about 40 px, and long text wrapped; Normal the file's own column widths; Wide every column as wide as its longest value, never narrower than the file's). View-only: the file is never changed, dragged columns keep their width, "File's own sizes" returns to Normal, D-214 hidden parts and frozen panes as today. In **patch 51**, with the tests in the proposal.

## D-266 — Watermark and numbering fixes, Crop warning, multi-page drag, R key; Web UI keeps patch 49
25 Dec 2026, 07:00 IST. From Windows Test's manual work (found in the source); shared Ui, for the Foundation (patch 51 or next), each with a test. (1) **(a)** A watermark set for "Selected" pages remembers the pages chosen when it is set; it no longer depends on the selection at Bind. (2) **(a)** Pictures and scattered-page saves carry the watermark and page numbers, so every way of saving gives the same page. (3) Fix: "Page X of Y" with a later start number makes the total follow the start (no "Page 14 of 10"); add a delete button for saved templates (the code exists). (4) Yes to Windows Test's three 04:29 items: a warning on the Crop card, dragging several selected pages together, and R acting when no pages are selected (Foundation to confirm exact behaviour with Windows Test). (5) N-10 **(a)**: Web UI's test branch keeps patch 49 (it is not what the portal serves; patch 50 lands on top). Also logged: Web's reload test on patch 50 code (foundation 5b977cdd): 0 engine deaths in 23 runs (was 4/29 with 49), so the D-263 hold lifts once patch 50 merges and Web takes it.

## Blocker for Arun
- GitHub Actions on Sthraas stopped ~20:10 UTC 6 Nov: "recent account payments have failed or your spending limit needs to be increased". Options: pay/raise limit, make the working repo public (free minutes), or move. **Update 04:46 IST:** Arun made it public; coordinator asked him to revert to private (library DLLs in ci/packages) and cut minutes (D-90).
