# Web — build log

Branch `platform/web` in `Sthraas/chuvadi-reader-platforms`. Newest entries at the bottom.

## 2026-11-06 — kickoff, baseline and feasibility spike

### 1. Read the inputs
- Kickoff (Web job + programme rulebook), package report `docs/coordination/chuvadi-reader-platform-and-packages.md`, `docs/coordination/DESIGN-NOTE.md`.
- Design spec for Web: `docs/design-handoff/Portal & Android.dc.html` frames 12a (Sangam sign-in), 12b (portal Reader), 12c (Sangam gating).
- `platform/foundation` does not exist yet, so `docs/foundation/PLATFORM-INTERFACE.md` is not available. Will re-check each session.

### 2. Toolchain
- Sandbox: Ubuntu 24.04, 2 cores, 7 GB RAM.
- Installed .NET SDK 10.0.403 (runtime 10.0.14, same as Arun's) with the official `dotnet-install.sh --channel 10.0` into `/home/claude/.dotnet` (sandbox only).

### 3. Baseline: the Reader builds and tests clean on Linux
Upstream `arunshivab/chuvadi-reader` at `c7b9e44` (chuvadi-pdf 3.31.1 + Chuvadi.Fonts 1.0.0).
```
dotnet restore <Core|Ui|Tests csproj> --configfile ci/nuget.config
dotnet build tests/ChuvadiReader.Tests/ChuvadiReader.Tests.csproj -c Release --no-restore   # 0 warnings, 0 errors
dotnet build src/ChuvadiReader.Ui/ChuvadiReader.Ui.csproj -c Release --no-restore           # 0 warnings, 0 errors
dotnet test  tests/ChuvadiReader.Tests/ChuvadiReader.Tests.csproj -c Release --no-build      # 161 passed, 0 failed
```
The committed feed `ci/packages` already holds every package Core uses, so no `dotnet pack` of chuvadi-pdf was needed for the baseline.

### 4. Branch and import
- Created `platform/web` from `main` (`1d5ff21`).
- Imported the upstream tree at `c7b9e44` byte-for-byte (`git archive c7b9e44 | tar -x`). Checked with `diff -r` against the upstream clone: identical apart from build output. The root `README.md` is now the upstream one (the working repo's two-line README was replaced) so the import stays exact.
- Every later Web commit adds new files only; `git diff <import commit>..HEAD --diff-filter=M` must stay empty unless Arun approves an existing-file change.

### 5. Feasibility spike (scratch only, not committed)
A throwaway Blazor Server project referencing the unchanged `ChuvadiReader.Ui` and `ChuvadiReader.Core`:
- `AddRazorComponents().AddInteractiveServerComponents()`, host page rendering `ChuvadiReader.Ui.App` with `InteractiveServer`, `blazor.web.js`, the Ui stylesheets, and the Windows host's `theme.js` copied.
- Every Core service registered **scoped** (per user circuit) instead of singleton; stub picker, clipboard, print, window controls.
- `dotnet publish -c Release`: 0 warnings, 0 errors. Run from the publish folder (running the build output directly fails on static assets — the development static-asset handler looks for files under the project's `wwwroot`; publish output is the production path anyway).
- Headless Chrome (testing tool only) on `/`, `/library`, `/settings`: the unchanged Ui renders and is styled correctly, prerender and interactive circuit both work, 0 server errors.
- Memory of the host process: 93.5 MB idle, 116.7 MB after the first page, 134.1 MB after five page loads (untuned).

Findings that need Arun (see `DECISIONS-PENDING.md`):
- The dashboard greets "Good evening, Root." — `UserProfileService` reads the server's OS account name.
- Window buttons, "offline · on this device" and "nothing leaves this device" all show on the web.
- Core writes to the system temp folder, `%AppData%` and `Documents`, which a shared server process would share between users.
- The kickoff (no file stays after the session) and the design (persistent, encrypted per-user storage with a quota) disagree.

### 6. Blockers recorded
See `README.md` § Blockers.

### 7. Sangam integration read (read-only)
Cloned `arunshivab/sangam` at `v1.0.0-rc.16` (`d43a5ff`), read the client README, ADR-0003/0007/0017, the pilot guide and the sample. Answers in `SANGAM-INTEGRATION.md`. Nothing in that repo was changed.

### 8. Existing-file hooks drafted (not applied)
Drafted `IHostChrome` and hooks H0–H8 in a scratch copy, saved as `proposals/H0-H6-host-chrome.diff` and `proposals/H7-H8-save-folder-and-samples.diff` with `proposals/HOST-CHROME-PROPOSAL.md`.
- Core, Ui, tests: 0 warnings, 0 errors; 161/161 tests pass; WPF host compiles (`EnableWindowsTargeting=true`).
- Desktop rendering unchanged: rendered HTML of `/`, `/settings`, `/library` identical apart from flex-container whitespace and one HTML entity; headless-Chrome screenshots differ only in the clock and a blinking caret — the same as two runs of the unchanged build.

### 9. Decisions received (6 Nov)
No server storage; Sangam via our own code; TLS source pluggable (Pezhai being asked); no sharing; packages from `ci/packages`; session-only encrypted working copies; browser printing of the PDF; portal look moves to the Web portal UI chat. Recorded in `DECISIONS-PENDING.md`.

### 10. Server host built (`src/ChuvadiReader.Web`, commit `869e569`)
- Blazor Server host page rendering the unchanged `ChuvadiReader.Ui.App` (Interactive Server, no prerender), the Ui's stylesheets and fonts as the Windows `index.html` loads them, `theme.js` copied from the Windows host.
- All Reader services registered **scoped** (one set per browser session).
- `SessionSpace`: `{DataRoot}/users/{hash of Sangam sub}/sessions/{random id}/` with `uploads`, `outbox`, `print`; folders 0700; deleted when the circuit closes (`SessionLifetime`) and swept at start-up.
- Open: `WebFilePicker` opens the browser's chooser (directly while the click's user activation lasts, else a one-click prompt), uploads in 4 MB chunks to `/portal/upload/...` (same-origin check, owner check, strict order, size limits, extension allow-list identical to the desktop dialogs, first-bytes content check). Returns server paths, so the Reader opens them unchanged.
- Save / Save as / choose a folder: a path in the session outbox; `OutboxDelivery` polls (no inotify), and when a file is finished (size stable, no writer holding it) hands it to the browser as a single-use download link. `SessionAppStorage` points the Reader's default save folder at the session's own "Chuvadi Documents" folder.
- Print: the browser prints the PDF; a page range or a protected file gets a chuvadi-pdf print copy (`PageOperations.Assemble`); Safari opens the PDF in a new tab.
- Clipboard (Clipboard API) and external links (new tab, no opener).
- TLS: `ICertificateSource` with `PemFileCertificateSource` (reloads a renewed PEM pair without restart; keeps the old one if the new one is broken). Kestrel: no Server header, 64 KB default body limit raised per upload chunk.
- Security headers: CSP (self only; inline styles for the Ui; `data:` fonts for chuvadi-pdf's SVG pages), nosniff, SAMEORIGIN framing, no referrer, permissions policy, COOP/CORP, HSTS outside Development.
- Sign-in: Development/Testing only (`X-Dev-User` header picks the test person); any other environment refuses to start until the Sangam client exists.
- CI: `.github/workflows/web.yml` builds with warnings as errors, runs both test suites, publishes.

Results:
```
dotnet build src/ChuvadiReader.Web -c Release            # 0 warnings, 0 errors (TreatWarningsAsErrors)
dotnet test tests/ChuvadiReader.Web.Tests -c Release      # 47 passed, 3 consecutive runs
```
Browser flows (Playwright driving the machine's Chrome, test tool only), `tests/web-e2e/flows.py`:
- open a PDF through the left-bar Open (chooser opened directly, upload, Reader shows the page) — pass, 3.3 s;
- print the current page (one-page print copy served as `application/pdf`, `print()` called once) — pass;
- Merge two PDFs → `merged.pdf` downloaded, starts with `%PDF-`, 1.39 MB — pass;
- no console errors — pass (after adding `favicon.ico` and allowing `data:` fonts).
- Session files deleted ~180 s after the browser left (the 3-minute reconnect window).

Measurements: cold start 0.66–0.72 s; idle 100 MB; 172 MB after one full session (`ISOLATION-DECISION.md`).

Findings for the Reader chat / coordinator (in the proposal): Phase 0 sample recents/pins/watched folder on every empty start (H8); "Reset to default" save folder points at the server account's Documents (H7); server paths and folder choosers visible on the portal (H9); desktop clipboard reports "Copied" even when the clipboard was locked (the portal reports the failure instead).

### 11. Rebased on the Foundation (6 Nov)
- `git rebase --onto origin/platform/foundation <import> platform/web`: the three Web commits (new files only) moved onto `platform/foundation` @ `bb0e17a` (Group A applied). My own import commit was dropped; the Foundation carries the Reader tree.
- Withdrew the `IHostChrome` proposal (H0–H9): Foundation Group A (window buttons, status text) and the proposed Groups B/C (write-back, `IAppPaths`, `IAccount`, folder gating) cover it. Remaining gaps G1–G4 in `WEB-GAPS-AFTER-FOUNDATION.md`.
- Web host now uses the kit: `AddChuvadiReader(AppStateLifetime.PerConnection)`, then `WebPlatformInfo` (form factor from the browser width via `portal.js`, ⌘ on Mac browsers, no window buttons, account menu, server-side, saves as downloads), `SessionAppPaths` (app data and scratch inside the session folder), `WebAccount` (signed-in person), `WebFileWriteBack` (download on commit, files or whole folders), `WebClipboard` (`IClipboard` + `IImageClipboard`). `theme.js` now comes from the Ui (Group A12); the host copy was removed.
- Delivery: `OutboxDelivery.DeliverAsync` (write-back) and the outbox watch share one record of delivered file versions (path, size, time), so a save is downloaded once whichever path reports it, and a later re-save of the same file is delivered again.
- Checks: build 0 warnings/0 errors; 47/47 tests; browser flows all pass (open, print → PDF + `print()`, merge → download, no console errors); with Group A the portal shows no window buttons and the server status text; a 390 px touch viewport switches `<html data-form-factor>` to `phone`, back to `desktop` at 1440 px.
- Decisions received: own ACME client for Let's Encrypt; domain likely chuvadi.in (config); Sangam tested locally until it goes to production; E2E deployment last.

### 12. Decisions D-24 to D-54 read; branch pushed (6 Nov, afternoon)
- Read `docs/coordination/DECISIONS.md` on main. For Web: per-person workers (D-24), own ACME client (D-25), hooks into the Foundation's combined patch (D-26), certificate signing off (D-27), tmpfs + LUKS (D-28), appearance settings in browser storage (D-29), 30 min idle / 8 h absolute with a 5-minute warning (D-30), portal UI items D-31 to D-39, chuvadi-pdf 3.31.2 everywhere (D-54).
- Pushed the Foundation-based branch with `--force-with-lease` (approved), rebased again onto `platform/foundation` @ `60dca85` (Groups B and C applied): build 0/0, 47/47 tests, browser flows pass, Merge downloaded once (write-back and outbox watch agree).
- chuvadi-pdf 3.31.2 is not yet in `ci/packages` on `platform/foundation`; rebase when it is.

### 13. ACME client for Let's Encrypt (`src/ChuvadiReader.Web/Hosting/Acme/`)
Our own RFC 8555 client, BCL only:
- `AcmeJws`: base64url, P-256 JWK, RFC 7638 thumbprint, flattened JWS with ES256 (`jwk` on newAccount, `kid` after), POST-as-GET.
- `AcmeClient`: directory, nonces (Replay-Nonce kept; `badNonce` retried 3 times), account (terms must be agreed), order, http-01 per authorization, polling with Retry-After, finalize with a CSR for a fresh P-256 key naming every domain, PEM chain download; challenge tokens removed afterwards whatever happens.
- `Http01ChallengeStore` + `UseHttp01Challenges()`: answers only published tokens, GET only, ahead of HTTPS redirection and sign-in.
- `AcmeCertificateManager` (the `ICertificateSource` when ACME is on): loads the stored certificate at start, else serves a 2-day self-signed one so HTTPS comes up; installs a new certificate at once (Kestrel's certificate selector reads it per handshake) and writes key and chain atomically, owner-only. Renewal window = `RenewBeforeDays`, capped at a third of the lifetime.
- `AcmeRenewalService`: checks every 12 h; on failure keeps the current certificate, logs, retries after 10 min doubling up to 12 h.
- Startup fails fast if ACME is on without certificate paths, domains or account folder. Default directory is Let's Encrypt staging.

Tests (`AcmeTests.cs`, 16 new): a strict fake ACME server in the test project (our code) checks every signature, single-use nonces, the `url` header, jwk/kid use, POST-as-GET, CSR names, and validates http-01 by fetching from the portal. Covered: real portal first start orders, installs and **serves the new certificate on the same listener without restart** (TLS handshake checked); restart reuses certificate and account; renewal inside the window; 6-day/90-day windows; bad-nonce retry and give-up; failed validation; terms not agreed; same key → same account; challenge endpoint answers only published tokens; incomplete settings stop startup.
```
dotnet test tests/ChuvadiReader.Web.Tests -c Release   # 63 passed, 3 consecutive runs
```
Not done here: a run against Let's Encrypt **staging** needs the real domain pointing at the server (deployment step). Pebble (Let's Encrypt's own test server) would be an extra conformance check, but building it from source here was refused by my sandbox's safety check (external code); it can be run on the test VM if the coordinator wants it, test-only.

### 14. Sangam sign-in (`src/ChuvadiReader.Web/Auth/`)
Our own OpenID Connect client, BCL and ASP.NET Core only:
- `Jwt`, `JsonWebKey`: compact JWS parsing (no JWE, no `none`, size limit), RSA ≥ 2048 and EC P-256/384/521 keys, RS/PS/ES signature checks.
- `SangamMetadata`: discovery and JWKS, cached; unknown `kid` refreshes the keys (rate-limited).
- `JwtVerifier`: ID tokens (signature, algorithm allow-list, `crit` refused, `iss`, `aud`, `azp`, `exp`/`nbf`/`iat` with 2 min skew, `nonce`) and logout tokens (`typ` `logout+jwt`, back-channel event, no `nonce`, `jti`, `sid` or `sub`).
- `SangamSignIn`: `/signin` (Auth Code + PKCE S256, state, nonce; flow kept in a Data Protection cookie for 10 min), `/signin-sangam` (state and RFC 9207 `iss` check, code exchange with `private_key_jwt` or `client_secret_basic`, cookie sign-in, safe local return address only), `/signout` → Sangam end-session with `id_token_hint` → `/signout-sangam` → `/signed-out`, `POST /backchannel-logout`.
- `PortalSessions`: revoked sign-ins (cookie refused on the next request) and the open tabs of each sign-in; ending a tab deletes its files and sends the browser to `/signed-out` through `chvdPortal.leave` (our one-way call; `NavigationManager` from a request thread faulted the circuit).
- Cookie: `__Host-chvd` on https (`chvd.session` on local http), HttpOnly, SameSite=Lax, 8 h absolute, no sliding. `/portal/*` and `/_blazor` answer 401 instead of redirecting.
- Fixes found on the way: a re-entrant lock in key refresh (deadlock), tabs ended mid-redirect at `/signout` (now ended on the way back), the e2e wait loops (the Playwright sync API only sees navigations while it is called, so `time.sleep` made the back-channel check look flaky).
```
dotnet test tests/ChuvadiReader.Web.Tests -c Release   # 93 passed, 0 warnings, 3 runs
python3 tests/web-e2e/sangam_signin.py …               # real local Sangam: all checks pass, 4 runs in a row
```
Findings for Sangam's team are in `SANGAM-INTEGRATION.md` (`login_hint` unsupported, back-channel address set only from the operator console, Development logout-token issuer).

### 15. Rebased onto chuvadi-pdf 3.31.2 and the combined hooks (6 Nov, evening)
- `platform/foundation` @ `63af90f` has chuvadi-pdf 3.31.2 in `ci/packages` (D-54) and the combined hook patch (D-26). Rebased the seven Web commits (new files only, no conflicts); Core resolves `Chuvadi.Pdf.*` 3.31.2. Pdf A/B are no longer blockers (D-55).
- The patch's `AccountMenu` (12b) injects `PortalLinks`, so the host now registers it from `Portal:DesktopAppUrl` (default `https://chuvadi.in/download`, D-35), `Portal:AccountSettingsUrl` and `Portal:ForgotPasswordUrl` (empty hides them).
- `IAccount.Unit` (D-35): the name in Sangam's `sangam_org` claim (sent with the `org.current` scope), kept in the portal cookie; malformed claims give no unit.
- Browser flows updated for the portal's "Upload" label; the Sangam e2e now signs out from the account menu and checks it shows the person's name and Sangam ID.
- Checks: build 0/0; 100/100 tests; browser flows all pass; real local Sangam e2e passes 3 runs in a row.

### 16. Coordinator decisions of 6 Nov night
- Sign-in page: (a) — visitors go straight to Sangam until the Web portal UI chat's "Continue with Sangam"-only 12a lands (its U-9 (a)); then the host renders it. `login_hint` goes to Arun as a Sangam ask.
- `org.current` is now in the default scope, so the unit shows after the Sangam ID; people in several organisations see Sangam's chooser (intended). Real local Sangam e2e passes with it.
- F-3 (one pending path in `OpenDocumentService`): nothing to change in the host. Opening on the web goes through `PickDocumentAsync` (one file, `multiple: false`); the host never calls `OpenDocumentService.Request`; `PickDocumentsAsync` (Merge, Bench) returns a list that those pages use themselves. Any future multi-file open in the host must open one file at a time until the Foundation's queue lands.

### 17. Per-person workers behind our own gateway (D-24) — 7 Nov
- `Portal:Mode`: `Single` (one process; development, tests), `Gateway` (production), `Worker` (started by the gateway only). Same program and publish for all three.
- Gateway: TLS and ACME, Sangam sign-in, the session clock, static files, `/healthz`. Every other signed-in request goes to the person's worker through `GatewayRelay` (our own code): HTTP streamed both ways (upload chunks get the chunk limit, everything else the 64 KB default), and the circuit's WebSocket frame by frame. Browser `X-Chvd-*` headers, `X-Dev-User` and the gateway's own cookies never reach a worker; `/_worker/*` answers 404 to browsers.
- `WorkerPool`: one worker per person (start races give exactly one). Each has `{DataRoot}/workers/<key>/{home,tmp,data}` (0700), HOME/TMPDIR/XDG there, `DOTNET_GCHeapHardLimit`, no crash dumps, and none of the gateway's `Sangam__`/`Portal__`/URL settings. The shared secret goes on standard input, never the environment. The socket lives in a 0700 folder. It is started the way the gateway was (`dotnet` or the app host), with `DOTNET_ROOT` passed on. A worker is stopped (folder deleted) when it has had no circuit and no request for `IdleStop`, or stops answering three checks; it is replaced if it crashes. Supervision runs in parallel. `MaxWorkers` reached → "The portal is busy" page.
- Worker: listens only on its Unix socket. `GatewayIdentityHandler` accepts a request only with the secret and only for its own person. Control endpoints `/_worker/{health,end,notice}`. `GatewayLifeline`: end of standard input (gateway gone) stops it.
- `ITabControl` splits "which sign-ins count" (`PortalSessions`, where the cookie lives) from "the open tabs" (`OpenTabs`, where the circuits live). Back-channel logout and sign-out now reach tabs in workers.
- Data Protection keys are kept in memory (`InMemoryKeyRepository`): nothing written to disk, and no start-up warning. A restart ends every session anyway.
- Fixes on the way: workers didn't start through the app host where .NET isn't in a standard place (now started like the gateway, with `DOTNET_ROOT`); `HasExited` after a stop.
- Tests: 10 gateway tests with real worker processes (one per person, private env and folders, a worker refuses anyone but its gateway and its person, header spoofing, end and idle stop with the files removed, crash and replace, busy page, start race, health check, static files without a worker). Browser flows, real-Sangam e2e and expiry e2e all pass through the gateway.

### 18. Session expiry (D-30) — 7 Nov
- `SessionClock` (gateway or single process): per sign-in, idle 30 min, at most 8 h (`chvd_signin` claim), warning 5 min before. When the time is up the sign-in is revoked and its tabs ended.
- Activity is page loads, file transfers, and `POST /portal/activity` from the page's input (pointer, key, wheel, touch). Reports go out at most once per 1/30 of the idle limit (a minute). The request needs the portal's Origin and `X-Chvd-Activity`. Not counted: the circuit's WebSocket (its keep-alive pings would keep an abandoned tab alive) and static files.
- `ExpiryWarning` in every open tab, including tabs opened during the warning:
  - "I'm still here" (idle only);
  - "Download the open document(s)": a copy, or a ZIP of every open document the session may hand out;
  - "Download with your marks", which runs the Reader's own `m.saveas` when marks aren't saved.
- Fix found by the e2e: the portal's own components had no `_Imports.razor`, so `@onclick` was written into the HTML as text and the buttons did nothing. Added; the e2e now checks each button's effect.
- Tests: 8 clock and activity tests (manual clock) and `tests/web-e2e/expiry.py`.

### 19. Working copies in RAM (D-28) — 7 Nov
- `StorageCheck` at start-up outside Development refuses to start in two cases, with a message naming the problem:
  - `DataRoot` is not on tmpfs/ramfs (read from `/proc/self/mountinfo`);
  - an active swap isn't on dm-crypt (`/sys/block/dm-N/dm/uuid` starts with `CRYPT-`) or zram. Swap files are refused.
- Both checks can be turned off one by one (`Portal:Storage`). LUKS for the rest of the disk, log storage, core dumps and the systemd hardening are in the runbook.
- 5 tests with fake `/proc` and `/sys`, plus a refused production start.

### 20. Load test, health check, runbook — 7 Nov
- `tests/web-e2e/load.py` (Playwright, async): N people at once through the gateway, each with their own worker.
  - All succeeded at 3, 10 and 15 people.
  - 15 people (2-core sandbox shared with 15 headless browsers): ready 4.8 s median, upload+render 8.6 s, print 4.1 s.
  - Peak 15 workers, ~173 MB each; gateway ~110 MB. After everyone left, every worker stopped and its files were removed (reconnect window + idle stop).
- ReadyToRun publish measured: no gain in worker start (0.55–0.7 s either way), so not used for the web.
- `/healthz` (anonymous, `ok` only, starts no worker).
- `DEPLOYMENT-RUNBOOK.md`, rehearsed locally in the production configuration:
  - set-up: Production environment, gateway mode, app host, tmpfs data root, TLS on 8443 with `ASPNETCORE_HTTPS_PORT`;
  - passed: the D-28 refusal on a disk data root; the 307 to HTTPS; HSTS and CSP headers; real Sangam sign-in; the `__Host-chvd` Secure cookie; sign-out of every tab; workers and socket folder removed on stop;
  - not run: back-channel, because the local Sangam can't trust a self-signed certificate.
```
dotnet test tests/ChuvadiReader.Web.Tests -c Release   # 123 passed, 0 warnings
```

### 21. Second and third combined patches, the 12a sign-in page, L-8, restart banner — 7 Nov
- Rebased the Web commits onto `platform/foundation` @ `2fafb60` (second combined patch, `COMBINED-HOOKS-2.md`) without conflicts.
- History of the 12a integration:
  - I first took the Web portal UI chat's portal files straight from `0c99e19`. That broke the shared CI: the Foundation's Mobile UI preview and Web UI test copies still used the old types. I held it back, and the coordinator decided (a): the Foundation carries the files.
  - It did, in `5aaa271` (third combined patch, part 1). `platform/web` is rebuilt on `a4acc56` with the Web commits only; my take-and-hold commits are gone.
  - From now on, every push builds the whole shared solution with `-warnaserror` and runs all its tests first.
- **PortalLinks:** already registered by the host. It now takes two arguments (`DesktopAppUrl`, `AccountSettingsUrl`) from the Web portal UI chat's `0c99e19`. `Portal:ForgotPasswordUrl` is removed (no password field, D-34), and the desktop-app default is the Ui's own `PlaceholderDesktopAppUrl`. `PortalLinks` is registered in every mode, because the gateway renders the sign-in page.
- **12a sign-in page** (U-9 a; the portal files as the Foundation carries them in `5aaa271`):
  - `GET /signin` renders `PortalSignIn` to plain HTML on the server with its own tiny service set. No circuit is needed, so there's no worker before sign-in.
  - `js/signin.js` sends "Continue with Sangam" to `GET /signin/sangam` (the old redirect), with a safe return address. Sign-in failures show their reason on the same page.
  - The Sangam ID field stays off until Sangam pre-fills `login_hint`.
- **Fix:** `UseExceptionHandler("/error")` had no `/error` endpoint. Outside Development, an unexpected failure was sent to sign-in and looped until the address was too long. `/error` is now an anonymous page (test added). Found when the first version of the sign-in page threw in single mode, because Blazor's circuit navigation manager can't run outside a circuit; fixed by the page's own service set.
- **L-8:** `WebPrintService` refuses a file whose permissions forbid printing, with `PrintPermission.Refused`, before anything reaches the browser. Without this check the whole file would be handed over, and a range or password print copy would carry no protection at all. Tests: refused for whole and range prints, with no copy made; a protected file that allows printing still prints.
- **Multi-file open (F-3 queue):** nothing for the host to do. The Ui's open paths call the one-file picker, and the Ui has no drop handler yet (see the report).
- **Restart banner** (updates at quiet hours, announced in advance):
  - `MaintenanceAnnouncer` reads `Portal:MaintenanceNoticeFile` every 15 s. A time without its zone is refused with a log line.
  - `ITabControl.AnnounceAsync`; the gateway passes the notice to every worker, and to workers started later.
  - `MaintenanceBanner` shows bottom-left in every tab until the time passes or the file is removed.
  - 6 tests, plus a browser check.
- Checks: the whole shared solution builds with `-warnaserror`; its tests pass (Reader 171, Hosting 33, Mobile UI 11, Web UI 16); Web 136/136; the real-Sangam e2e through the gateway, now starting at 12a, passes.
- **Sangam unreachable:** "Continue with Sangam" and the callback show "Sangam can't be reached right now…" on the sign-in page (503), instead of an error page. Signing out still ends on the signed-out page, since the portal session is already over. 2 tests. Found when the local Sangam stopped during the e2e.
- Still to come from the Foundation, and needing no Web code: the optional `PortalLinks.TermsUrl`, with a "Terms of use" line under the sign-in card, is on the Web portal UI branch. The EULA's About page is coming too (coordinator: terms via About, through the Foundation). The portal drop zone is now a Foundation item.

### 22. Licences page, four-browser runs, Safari printing, test plan — 7 Nov
- Rebased onto `platform/foundation` @ `615afde` (third combined patch, part 2).
- **Licences page:** `PortalLinks` gets `TermsUrl` = `Portal:TermsUrl` (default `/licence`, also passed to workers), and the sign-in page shows "Terms of use".
  - `/licence` is the Foundation's `LicencesSection`, rendered to plain HTML (`StaticPages`, shared with the sign-in page), so it is readable before sign-in with no worker. `js/legal.js` turns its three-way switch into links (`?part=eula|licence|notices`; anything else shows the agreement).
  - In single mode it takes precedence over the Ui's own `/licence` only on full page loads.
- **S-1, sign-in on every endpoint:** `EndpointAuthTests` lists every route in single and gateway mode and fails on any anonymous route outside a fixed list. It also checks that the known protected routes really are protected.
- **Browser matrix:** `flows.py`, `sangam_signin.py` and `expiry.py` take `--browser chrome|chromium|firefox|webkit` (Playwright's own engines, test only). Fixes found by it:
  - **Safari printing:** Safari blocks a tab that the page opens after a server round trip, and can't print a PDF in a frame. The portal now shows "Open the PDF to print", a link the person clicks (their click is the gesture Safari needs).
  - **No PDF viewer in the page** (the person set PDFs to download): the hidden frame never loads. After 20 s the same link is offered, instead of failing after 60 s.
  - The browser now says which happened (`dialog`, `tab`, `failed`), and the Reader's message is true for both: "Sent 1 page to the browser's print dialog" or "Ready: open the PDF (1 page) from the link, then print it from its tab".
  - Test witnesses: the print check counts only its own request in the server log (it used to read the last line, which an earlier run could satisfy). Firefox's own messages on leaving a page aren't counted as portal errors.
- **`TEST-PLAN.md`** for the Web Test chat: 20 flows, 18 security checks, 12 Sangam failure cases, 8 load checks, the browser matrix, deployment checks, a run log and known gaps.
- Checks: the whole shared solution `-warnaserror` (0/0) and its tests; Web 140/140; flows in 4 engines; real-Sangam e2e and expiry e2e in Chrome, Firefox and WebKit; `load.py` 10/10.

### 23. Fourth combined patch, legal pages (D-86), drop refused (D-89) — 7 Nov, morning
- Rebased onto `platform/foundation` @ `e5802e6`: the third patch's part 3 (legal drafts and legal pages), single instance, and the fourth patch. Nothing in them needs Web host code except the legal pages:
  - single instance is desktop;
  - host notices: the Web host has none (kit default);
  - the portal wording W-1 to W-4 is Ui text.
- **D-86 (a), legal pages:** `/terms`, `/privacy` and `/licence` render the Foundation's `LicencesSection` to plain HTML before sign-in.
  - The renderer gives the page the Web platform info, so it shows the portal's documents: terms of use, privacy, cookies, third-party notices.
  - `js/legal.js` turns the switch into the four addresses.
  - `Portal:TermsUrl` now defaults to `/terms`, so the sign-in page's "Terms of use" opens it.
  - The texts are shown as shipped, DRAFT line included.
  - Tests: every page answers before sign-in with no worker; DRAFT and copyright present; the apps' EULA isn't shown on the portal; unknown parts open the terms. `/terms` and `/privacy` added to the route list.
- **D-86 (b):** the sign-in page has been live since the third patch; `web-12a-ready` is no longer needed.
- **D-86 (c):** `TEST-PLAN.md` now has the manual runs (M-1 Edge, M-2 Safari on Mac, M-3 Safari on iPhone and iPad, M-4 Android Chrome) as one 12-step sequence plus per-browser checks. It also has the staging runs: V-1 two-hour soak, V-2 real Let's Encrypt with a forced renewal, V-3 large documents, V-4 hostile documents, V-5 logs, V-6 restart with the banner, V-7 no DRAFT before go-live.
- **D-89, now:**
  - `WebCapabilities.DropFiles = false`. Nothing in the Ui reads the flag yet (option B's wording hasn't landed), so the flag alone didn't stop the trap: a browser opens a file dropped on a page that doesn't take it.
  - `portal.js` now cancels any file drop nothing in the page handled, with the "not allowed" cursor while dragging. The Reader's own image drops run first and are left alone.
  - `flows.py` checks the drop is cancelled in all four engines, and a control check confirms a page without the script doesn't cancel it.
- **D-89, next:** the host side of `IDroppedFiles` when the Foundation publishes it.
- For counsel (not changed; the drafts are the Foundation's): the terms say documents are processed "in an encrypted working area". Under D-28 the working copies are in RAM (tmpfs), never on disk, with swap encrypted; RAM itself isn't encrypted.
- Checks (local only; no CI runs until Actions billing is confirmed):
  - shared solution `-warnaserror` 0/0, its tests (Reader 171, Hosting 48, Mobile UI 15, Web UI 31), Web 140/140;
  - flows in 4 engines, 7/7 each;
  - legal pages in Chrome;
  - real-Sangam e2e through the gateway.

### 24. Drag and drop on the portal (D-89 A) — 7 Nov, mid-morning
- Rebased onto `platform/foundation` @ `4819d66`: the `IDroppedFiles` seam and the Ui's `PortalDropCatcher` (a full-window file input switched on while documents are dragged), and the CI changes (D-90).
- **`WebDroppedFiles`** (scoped, per session), as COMBINED-HOOKS-5 asks:
  - each dropped file is read once, inside the call, and streamed into the session's uploads folder through the same `UploadTicket` the upload endpoint uses. So drops get exactly the upload's checks and messages: allowed document types, `MaxUploadBytes`, content matching the extension, unique names, owner-only files;
  - each refusal is one short message ("fake.pdf isn't a valid PDF", "short.pdf didn't arrive completely", "… couldn't be uploaded" for a broken stream); half-written files are removed;
  - accepted files go to `IncomingFiles.Receive`, so they open one tab each, or land on the Bench shelf when it's open;
  - `MaxFileBytes` is `MaxUploadBytes`, so the browser stream stops at the same limit.
- `WebCapabilities.DropFiles = true`.
- `portal.js`: the stray-drop guard from step 23 stays (a drop before the catcher loads, or one that misses it, is still cancelled), but now leaves drops onto a file input alone, since that is the browser delivering the file to the catcher.
- Tests: `DroppedFilesTests` (two PDFs with the same name stored apart, owner-only, opened; an .exe, a fake PDF, an oversize file, an empty file and a short stream each refused with nothing left behind; folders stripped from a name). `flows.py`: a stray drop is cancelled, a fake PDF given to the catcher is refused with its message, a real PDF opens in the Reader.
- Checks: shared solution `-warnaserror` 0/0 and its tests (Reader 171, Hosting 48, Mobile UI 15, Web UI 31); Web 142/142; flows in 4 engines through workers, 9/9 each.

### 25. Web Test chat's first bugs (Q-4) — 8 Nov, evening
- Rebased onto `platform/foundation` @ `63f37b1` (seventh and eighth patches). That brings the phone shell (WT-03), the D-98 status text (WT-04) and the account menu's "Terms of use · Privacy" footer (WT-06); the Web Test chat re-checks them. `PortalLinks` now takes `PrivacyUrl`: `Portal:PrivacyUrl`, default `/privacy`, also passed to workers.
- **WT-01 (High):** the relay copied a worker's headers by replacing, so Blazor's `frame-ancestors 'self'` replaced the gateway's full policy on the Reader page. `Content-Security-Policy` is now appended; the browser enforces both, which leaves the stricter one. Test: a relayed `/` carries the full policy.
- **WT-07:** `/_blazor` refuses a foreign `Origin` in both modes. Opening the circuit (the negotiate POST, the WebSocket upgrade) must carry the portal's own origin. The closing page's beacon (`/_blazor/disconnect`) may carry none, since Safari sends it without one, and it can only end a circuit whose secret id it holds. Found by running WebKit, not by the unit tests. Tests in both modes.
- **WT-08:** names lose bidi controls (U+061C, U+200E, U+200F, U+202A–U+202E, U+2066–U+2069). Joiners stay, because Malayalam and Tamil need them. Tests: the name cleaner and a drop.
- **WT-11:** the package has no `web.config`, `appsettings.Development.json`, `.pdb` or `.xml`. Builds keep symbols for tests. `tests/web-e2e/check-package.sh` checks it in CI.
- **WT-12:** `web.yml` builds and publishes with `-warnaserror`, a newer push cancels the older run, and the package is checked. TEST-PLAN §0 gives the clean-clone restore. Web stays out of `ChuvadiReader.Platforms.slnx` (its tests need Linux; that solution runs on every runner), and §0 says so.
- **WT-13:** `load.py` creates its output folder. Page turns are timed until the next page is drawn and in view (no fixed waits). Each person gets their own browser process (`--browsers N` to share). Times are in ms.
- **O-1:** every call to Sangam (discovery, keys, token) has `Sangam:CallTimeout`, 10 s; a hang gives the "can't be reached" message.
- **O-2:** "Continue with Sangam" first probes Sangam (`Sangam:ProbeTimeout` 2 s, answer reused `Sangam:ProbeCacheFor` 30 s), so a Sangam that went down after discovery was cached shows our message instead of a dead page.
- Not for Web: WT-02, WT-09, WT-10 (shared Ui, to the Foundation); WT-05 (decided D-103, in the Foundation's patch).

### 26. WT-14 to WT-16 (D-129) — 9 Nov, early
- Rebased onto `platform/foundation` @ `f1e4126` (ninth patch: opening password-protected PDFs through the library).
- **WT-14:** `sangam_signin.py` now waits for the portal's signed-out page after sign-out, instead of network idle (WebKit could be idle on Sangam's end-session page before the redirect). WebKit 5 runs, 13/13 each.
- **WT-15:** outside Development and the test suite, start-up is refused unless `Sangam:Authority` is https. It is checked when the options are built, so a misconfigured portal never serves a page. Tests: http refused, https starts (Production, data root on tmpfs).
- **WT-16 / O-3 (one .zip for multi-file saves):** not built yet; it needs Chuvadi.Zip in `ci/packages`, which isn't there. The host side is ready to build: the Ui already commits a whole folder through `IFileWriteBack` after "Split to folder" and the like, so the host can zip the folder at that moment (two or more files → one `.zip`, one file → that file) and stop the outbox watcher delivering folder files one by one.

### 27. One .zip for multi-file saves (WT-16, D-129) and the Word limits (D-137) — 9 Nov, morning
- Rebased onto `platform/foundation` @ `1016987`: Chuvadi.Zip 1.0.0 in `ci/packages` (Arun's `zip-v1.0.0` asset, unchanged, SHA-256 recorded), Chuvadi.Docs 2.0.0 and Chuvadi.Sheets 2.0.2 with their limits and cancellation, the portal's "Upload" and "this session" wording.
- The portal references **Chuvadi.Zip 1.0.0** (Arun's library; no .NET compression in shipped code).
- **WT-16 / O-3:**
  - a folder from the folder picker is no longer watched file by file; its files wait for the Reader's write-back of the whole folder (Split to folder, Scatter, Bench and Reader exports all make that call);
  - on that call, two or more new files go out as **one .zip** (`ZipBundle`: streamed from each file with Chuvadi.Zip, owner-only, folder paths kept, named after what the files share, e.g. "report.zip", else "Chuvadi files.zip"); a single new file goes as itself; committing again sends nothing new; a failed hand-over can be retried;
  - Save and Save as folders (one file each) and the session's save folder still download each finished file as before.
- **D-137:** the portal keeps the shared Core's Word limits (20 MB per part, 64 MB in total) and Excel's untrusted-input limits; nothing on the host loosens them. Checked through the portal: a normal .docx opens with its double spaces as in the file; a .docx showing a 25 MB picture and a 100 KB zip bomb unpacking to 100 MB both say "too large to open"; the portal keeps answering.
- Tests: `ZipSaveTests` (one zip holding every file exactly, read back with .NET's reader as a test-only interoperability check; one file as itself; picked folders not sent file by file; save folders unchanged; names). `flows.py` step 4 (split → one .zip of every page). New `office_limits.py`.
- A Blazor "navigation cancelled" log line and Firefox's "WebSocket is not in the OPEN state" appeared only when a test left a page mid-update; the scripts now let the page settle, and neither appears in normal use.

### 28. chuvadi-pdf 3.32.0 on the portal (LIB-1, WT-17) — 9 Nov, morning
- Rebased onto `platform/foundation` @ `022b7c0`: chuvadi-pdf 3.32.0 (`EncryptionInfo.OpenedWith` / `EffectiveFlags`, the unsigned /P fix), the twelfth combined patch and the AT-03 typed registrations (D-146; same services, order and lifetimes). No host change needed.
- The published portal carries `Chuvadi.Pdf/3.32.0` (checked in `deps.json`).
- D-137 kept: the portal reports `ServerSide`, so Word files get the strict 20 MB per part and 64 MB in total (the desktop gets 100/400). New test `PortalLimitsTests` pins it. Layout's `ForUntrustedInput` is for when Layout arrives.
- Checks: shared solution 0 warnings and its tests (Reader 212, Hosting 64, Mobile UI 16, Web UI 39); Web 165/165; package check; `flows.py` 10/10 and `office_limits.py` 6/6 in Chrome and WebKit.

### 29. Patches 13 to 19 and the Web portal UI's latest — 10 Nov, morning
- Rebased onto `platform/foundation` @ `f88f9ef` (PR #12): Linux B-24 and B-25, owner-password printing, pages drawn off the Ui thread with no render backlog, memory given back after a heavy close, Chuvadi.Sheets 2.0.4. Merged Web portal UI `ce805d1` (its docs and preview tool; no shared Ui source beyond what the Foundation carries). No host change needed.
- **D-155:** the host never reads Excel files itself; every workbook goes through the shared `XlsxViewService`, which uses `XlsxReaderOptions.ForUntrustedInput()` with the open's cancellation (a closed tab, "Stop opening"). New test pins it from the portal side. **D-137** stays: Word files on the portal get 20 MB per part and 64 MB in total.
- **Memory relief on a shared server (MinGap):** the relief is per process. On the portal each person has their own worker, so a heavy close collects only that person's worker; the gateway and other people are never paused, and each worker runs it at most once per 30 s (plus the 65 s follow-up). Measured through the gateway with a PDF showing a 5000×5000-pixel image:
  - 1 person: worker 1021 MB → 224 MB within 10 s of closing the tab; at most 0.54 core busy; gateway 0.07 core.
  - 4 people closing at the same moment: workers 3572 MB → 867 MB within 10 s; at most 0.71 core busy across all of them; gateway 0.1 core; nothing slowed for anyone else.
  - So MinGap still protects the server: closes by different people run in parallel processes at small cost, and one person can't trigger collections back to back.
- **Capacity note (not a relief issue):** one such page costs about 1 GB in its worker while it's open. Five open at once filled this 8 GB test machine before anyone closed. On the 16 GB launch VM that's roughly a dozen people with very heavy pages at the same moment. Recorded for the staging run (TEST-PLAN L-9).
- Checks: shared solution 0 warnings and its tests; Web 166/166; package check; `flows.py` 10/10 in all four engines; `office_limits.py` 6/6 in Chrome and WebKit.

### 30. Page images by address on the portal (D-158) — 10 Nov, mid-morning
- Merged `platform/foundation` @ `c7712d0` (twentieth patch: each relief pass waits for the finalizer thread; twenty-first: page images by address). Merged rather than rebased, so the Web portal UI merge stays intact.
- **Endpoint** `GET /_chvd/pages/{file}` (in single and worker mode; the gateway relays it to the person's worker):
  - signed-in only; the owner is the person's key plus their Sangam sign-in id (`sid`), worked out from the server's own sign-in on both sides (`PortalPageImageOwner`: the circuit's authentication state when drawing, the request's cookie when fetching), never from anything the browser sends;
  - unknown, freed, malformed or someone else's address, and requests the browser marks as from another site (`Sec-Fetch-Site` cross-site or same-site, or a foreign `Origin`): the same 404;
  - `Cache-Control: private, no-store`, `Cross-Origin-Resource-Policy: same-origin`, `X-Content-Type-Options: nosniff`; no CORS;
  - page-image fetches don't count as activity for the session clock.
- In gateway mode each person's images live in their own worker process, so another person's request can't reach them at all; the owner check is a second wall.
- Tests: `PageImageEndpointTests` (5) and `tests/web-e2e/page_images.py` (a large-format page drawn from its address through the gateway; another person 404; after the tab closes, 404), 6/6 in four engines.
- **For Web Test's security pass before it ships** (TEST-PLAN S-19).
- **WT-17, WT-18, WT-19** are shared Core, not host; options sent to the coordinator (WT-17 changes what every platform shows; WT-18 needs the library to report the per-part limit as its limit exception; WT-19 needs a relief request from Excel and Word closes).

### 31. WT-17 (D-161, D-162) as an exact diff for the Foundation — 10 Nov, afternoon
- Arun's decision: option (b). Built and tested on `platform/foundation` @ `741930b` in a separate worktree; **not** applied to Core on this branch. The diff is `docs/web/proposal/D-161-excel-number-formats.patch` (applies with `git apply` on `741930b`):
  - `XlsxViewService.MapCell`: a cell whose style has a number format (a code other than General, or a built-in id above 0) shows `Cell.DisplayText` (the library's NumberFormatter); a General cell keeps the full value it holds. `SheetCell` gains `Stored`, the value as held, set only when it differs from what the grid shows.
  - `XlsxViewService.ReadOptions`: `DisplayCulture = CultureInfo.CurrentCulture`, so en-IN gives Indian grouping.
  - `XlsxView.razor`: the cell's `title` is `Stored` (hover); Find also matches the held value. Showing it on selection (touch) needs a Ui choice; left to the Foundation and the Web portal UI.
  - `OfficeViewTests`: the "as the file holds it" tests compare the held value (`Stored ?? Text`); new theory with a built workbook (en-IN and en-US): `#,##0.00` → 12,34,567.89 / 1,234,567.89, `0.0%`, a ₹ currency code, `yyyy-mm-dd hh:mm`, a three-section custom code ("zero"), and General 0.30000000000000004 and 1234567890123 shown in full with no hover text.
  - Checks on `741930b` with the diff: shared solution 0 warnings; Core tests 249/249 three runs in a row.
- **For the Sheets list:** the dates in `values.xlsx` and `dates1904.xlsx` use built-in format 14 (the system short date). Sheets 2.0.4 renders it as `mm-dd-yy` ("11-05-24" for 2024-11-05, "01-01-04" for 1904-01-01): a format-14 issue in both date systems, not a 1904 one. Excel shows "11/5/2024" in en-US and "05-11-2024" in en-IN.
- **WT-18 for the Sheets list:** the per-part cap (`MaxPartBytes`) throws `InvalidDataException`; it should throw `XlsxLimitExceededException` (limit "MaxPartBytes"), as the total and ratio limits already do. Then the Core's existing catch says "too large to open".

### 32. WT-20 and WT-21: page images when nobody is signed in, and at session end — 10 Nov, evening
- **WT-20 (security):** `UsePageImageGuard`, right after authentication in every mode (gateway, worker, single): any request under `/_chvd` from someone not signed in (signed out, expired, never signed in) is answered **404** with no body and nothing redirected. It never reaches the sign-in challenge, so an image's token is never copied into a `returnUrl`, an address or history, and the gateway starts no worker for it. Tests: single mode (404, no `Location`, empty body), the real cookie sign-in (three addresses under `/_chvd`), the gateway; `page_images.py` asks from a context with no sign-in.
- **WT-21:** confirmed. At session end the tab was sent to the signed-out page, but its documents stayed open in the worker until the connection was cleaned up (up to 3 minutes after the browser leaves; the closing page's "disconnect" call can't get through once the cookie is dead). Now `PortalRoot` closes the tab's documents first (`TabsService.CloseAllAsync`, the same call the Ui uses), which frees their page images and memory at once, then deletes the files and sends the browser away. Check: `expiry.py` opens a large-format PDF, lets the session expire, and the same person's request for its image is 404 straight away (Development sign-in signs them back in, so only freeing the image makes that a 404). Before the fix Web Test measured 200 three minutes later.
- **Left, and honest about it:** page images drawn by other pages' own previews (Bench, Split and the like) are freed when the connection is cleaned up, at most 3 minutes after the browser leaves. They are unreachable in that time (WT-20, and a new sign-in has a new owner). Freeing them at once needs one small addition to the Foundation's store: `PageImages.RemoveOwner(owner)`; the host would call it at session end. Proposed to the coordinator.
- **Also:** the expiry warning's "Download open documents" built its zip with .NET's compression (it predates D-129). It now uses Chuvadi.Zip through `ZipBundle.WriteEntriesAsync`, like every other zip the portal makes; no `System.IO.Compression` is left in shipped Web code. `expiry.py` now opens two documents and checks the zip holds both byte for byte.
- Small test tooling: `tests/web-e2e/pdfs.py` (the large-format PDF both scripts use).

### 33. Patch 24 on the portal (PR 14) — 10 Nov, night
- Merged `platform/foundation-pr` @ `dd59362` (Excel number formats D-161, the CropBox everywhere D-160, the fidelity audit, the Linux fresh-open fix). That branch's history was rewritten for the PR, so shared files conflicted with the Foundation commits merged earlier; every conflict was resolved to the Foundation's side, and the result was checked: outside the Web paths the tree matches `dd59362` except for docs (the Web portal UI's docs and preview tool, and `docs/design-handoff`, which the PR branch leaves out). No host change.
- The WT-17 diff in `docs/web/proposal/` is now history: the Foundation's patch carries the change.
- Checks: shared solution 0 warnings and its tests (Reader 292 with 3 skipped by the Foundation, Hosting 89, Mobile UI 16, Web UI 41); Web 172/172; package check; `flows.py` 10/10 and `page_images.py` 7/7 in four engines; `office_limits.py` 6/6 in Chrome and WebKit; `expiry.py` 10/10 in Chrome, Firefox and WebKit.

### 34. Open tabs belong to the signed-in session (D-174, WT-22); RemoveOwner at session end — 11 Nov, early
- Merged `platform/foundation-pr` @ `742a5da` (patch 25: `PageImages.RemoveOwner`, Docs 2.1.0, tab saves one at a time). Same check as step 33: outside the Web paths the code matches it.
- **What was wrong:** the host treated a browser connection as the session. Each connection had its own folder and its own in-memory settings, so a reload started empty, and the shared Core's own "reopen what was open" (the saved tab list, `TabsService.RestoreAsync`, which the desktop uses at start-up) had nothing to read. And a connection that ended never closed its documents, so their page images stayed.
- **Design (the cheaper correct one):** the session owns the files and the settings; each connection reads them. No tab state is moved or shared live.
  - `SessionStates` (one per process; per person's worker in gateway mode) holds a `SessionState` per person and sign-in (the user key plus Sangam's `sid`, the same value page images are owned by): the working folder and the settings values, the saved tab list among them.
  - `SessionSpace` and `SessionAppStorage` (per connection) are views onto it. A new connection of the same sign-in therefore restores the tabs through the Core's own restore, from the same working copies. Upload, download and print tickets stay per connection (`ConnectionId`). The save folder stays per connection too (`outbox/<connection>/Chuvadi Documents`), so a save downloads once, in the browser tab that made it.
  - A connection that closes (`SessionLifetime.OnCircuitClosedAsync`) closes the documents it had open, without touching the saved list (closing through the tab strip would save "no tabs").
  - The session ends through `OpenTabs.EndAsync` (sign-out, expiry, a Sangam sign-out) whether a connection is open or not: `SessionStates.End` frees every page image of that sign-in (`PageImages.RemoveOwner`), deletes the folder and drops the settings. A safety net in `PortalHousekeeping` ends a session nobody has been connected to for the idle limit plus 5 minutes.
  - Gateway: a worker reports how many sessions it holds; the pool keeps a worker with no connection while it still holds a signed-in session, and stops it once the session has ended (`IdleStop` as before).
- **What a reload does not keep** (same as closing and reopening the desktop app): marks not yet saved into the file (they live in the page, not in a service), and a typed password (asked again).
- **Two browser tabs of one sign-in:** both start with the same tabs, then each works on its own; the saved list is the last one written. They do not mirror each other live.
- **The cost:** a person who closes the browser tab without signing out keeps their worker and files until the session ends (30 minutes idle), not 2 to 3 minutes as before.
- **Development sign-in:** also takes the person from the `chvd-dev-user` cookie. Found while testing: a closing page's "disconnect" call is a beacon and carries cookies but not a test tool's extra headers, so with `X-Dev-User` alone it went to another person's worker and the old connection lingered. With the real cookie it reaches the right worker; `sangam_signin.py` now proves the reload with the real sign-in.
- Tests: `SessionKeepsTabsTests` (5: restore through the Core's `TabsService`, isolation by person and sign-in, settings shared and save folder per connection, a session with no connection, an ended session keeps nothing), the dev cookie; `reload.py`, `comeback.py`, reload steps in `expiry.py` and `sangam_signin.py`.

### 35. Patch 26 on the portal (PR 17) — 11 Nov, morning
- Merged `platform/foundation-pr` @ `07ed3ca` (the shared-Core part of WT-22: `TabsService` closes its documents when its owner goes; /Rotate on screen; the Excel grid as the file holds it; the value bar; Word note margins). Outside the Web paths the code matches it. 
- The host's own close of a connection's documents (step 34) is removed: the Core now does it when the connection's services are disposed, and leaves the saved tab list alone. One place does it. `SessionKeepsTabsTests` and `reload.py` still pass with the Core's close.
- **Test tooling:** every browser script now signs in as a person of its own for each run, by cookie (`sign_in_as` in `tests/web-e2e/pdfs.py`). With D-174 a fixed test name kept its tabs from run to run; the first re-run showed three one-off failures and 21 lingering worker processes from that. `flows.py` also lets the Reader settle before leaving it and treats Firefox's two "socket already closing" messages as the browser leaving.
- Checks: as the run log in TEST-PLAN §7 (all green).

### 36. The browser's "Leave site?" while marks are unsaved (D-181) — 15 Nov, night
- A reload brings the tabs back (D-174) but not marks that were never saved, since they live in the page. So while the open document has unsaved marks, the browser asks before a reload, a close or a move to another site. The wording and look are the browser's own.
- `LeaveGuard` (per connection) follows the Ui's commands and tells the page only when the answer changes. "Unsaved" is the Ui's own signal: its "Save as new PDF" command (`m.saveas`) is enabled exactly while the Reader shows "unsaved". `portal.js` cancels `beforeunload` while the flag is on, and turns it off when the portal itself sends the tab away at session end.
- Limits, stated plainly: only the document that is showing counts (marks on another tab's document aren't known to the host); after "Save as new PDF" the question still comes, because those marks are still not in this document; Firefox and Safari show the dialog only after the person has interacted with the page, which drawing a mark always is.
- Tests: `LeaveGuardTests` (told only on change, nothing before the page can run script, a gone page is not an error, stops following on dispose); `tests/web-e2e/leave_guard.py`.
- Not merged in this step: `platform/foundation-pr` has moved on to `89ac6b2`; nobody has asked for it on the portal yet.

### 37. Patch 27 on the portal (PR 18) — 16 Nov, early
- Merged `platform/foundation-pr` @ `57a63c5` (shared pinch entry, engine-independent mark placement M-27, the strict `global.json`). Outside the Web paths the code matches it. No host change.
- **The pinned SDK and workload set:** `web.yml` now takes the SDK from `global.json` (it asked for "10.0.x", which would break at the next SDK release with roll-forward off) and runs `dotnet workload update` before building, as the Foundation's note says. `platforms.yml` is the Foundation's current copy (from `platform/foundation`, where that file lives). Locally: `dotnet workload update` once in the repo folder; TEST-PLAN §0 says so.
- **M-27 check:** new `tests/web-e2e/mark_zoom.py` draws a rectangle by mouse at three zooms and compares the mark's box on screen with the drag. Within 1 px in WebKit, Firefox, Chrome and Chromium. Honest limit: the test tool's WebKit is current, so this proves the new placement is right in today's engines and didn't regress; the older-WebKit fault itself can only be seen on a real older Safari (TEST-PLAN F-29, manual).
- Checks: as the run log in TEST-PLAN §7.
- **A number for the "no tab open" question (D-181 part 2):** the first re-run of the browser set never signed anyone out. With D-174 each test person's session, and so their worker, stayed for the 30-minute idle limit: 40 workers alive (the pool's cap, `MaxWorkers`), 6.5 GB on this 8 GB machine, about 162 MB per idle worker with its documents closed; one load person's page turn then timed out. That is the cost of people who close the tab without signing out, measured.
- **Development sign-out:** `/signout` now works without Sangam too (`DevelopmentSignOut`): it ends the person's session through the same path as expiry and shows the signed-out page; a cross-site call is refused. Before, a Development session could only end by expiry, and the account menu's "Sign out" led nowhere. Every browser script signs out when it finishes (`sign_out`); the same run then kept 4 to 7 workers alive. Test: `EndpointTests.Development_sign_out_ends_the_persons_session_and_shows_the_signed_out_page`.
- **CI on the first push (`d0a7dd7`):** `web.yml` passed; in `platforms.yml` the jobs defined in `platform-build.yml` failed ("A compatible .NET SDK was not found"; "Workload version 10.0.403 … was not found"). That file also lives only on `platform/foundation`, not on the PR branch, and this branch still had its old form. It is now the Foundation's current copy too. Rule for these merges from now on: after merging `platform/foundation-pr`, take every file under `.github/workflows` except `web.yml` from `platform/foundation`.

### 38. Patch 28 on the portal (PR 19) — 16 Nov, before dawn
- Merged `platform/foundation-pr` @ `87f95c0` (Sign with certificate greyed out on the portal with its reason, D-187; the Find box in Excel and Word taking the cursor; hidden Find matches named above the sheet; Find and Fit on turned pages). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies. No host change.
- **For the record:** patch 27 (M-27) has been on `platform/web` since `eab426b` (step 37). Web Test's Phase 1 list was written against the heads before it (`21ac80d`, `4803bfa`).
- **`mark_zoom.py` now also draws a redact box:** after the three rectangles in Mark it goes to Protect, checks that "Sign with certificate" is greyed out and its tooltip gives the reason, opens "Redact box" and draws a redaction box by mouse at three zooms (100 %, 120 %, 90 %), comparing the box on screen with the drag. Mark and redact box both within 1 px in WebKit, Firefox, Chrome and Chromium. The same honest limit as step 37: the test tool's WebKit is current; the older-WebKit fault needs a real older Safari (Web Test's WebKit 17.4).
- **Test tooling:** `reload.py`'s second-browser-tab step failed twice in Firefox with "Page.goto: Timeout" although the tab was loaded and showed both documents (screenshot taken at the timeout): the test tool's Firefox sometimes doesn't report the load of a page opened in a second tab. The step now judges by what the tab shows. Six runs in a row pass, two of them through that path. Not a portal fault.
- Checks: as the run log in TEST-PLAN §7.

### 39. Patch 29 on the portal (PR 20): the question before closing — 16 Nov, afternoon
- Merged `platform/foundation-pr` @ `71754e1` (marks kept with the tab, the ask-before-closing card D-190, Excel column and row resize, the sheet pager fix, WT-18, P-09, M-24). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies.
- **Closing a tab, the inactive tabs, all tabs:** these go through the Core's `TabsService`, whose guard the shared Ui sets, so the card (Save / Save as / Discard / Cancel) comes up on the portal with no host code. Checked in four engines (`close_card.py`).
- **The one close that cannot ask: the end of the sign-in.** `PortalRoot` closes a connection's documents when the session expires or is signed out elsewhere. With D-190 that close would have raised the card and, unanswered, left the documents open and their memory held. It now goes through `SessionEndClose.CloseDocumentsAsync`, which takes the guard off first: the sign-in is already over, the files are about to be deleted, and the expiry warning has offered the downloads. Test: `Session_end_closes_documents_with_unsaved_marks_without_the_question_a_tab_close_asks`.
- **The browser's "Leave site?" (D-181) stays for the browser tab itself** (reload, close, another address, Sign out), and now reads the kit's own answer, `IUnsavedWork.HasUnsavedWork`, instead of the "Save as new PDF" command. That removes both limits stated in step 36: marks on a tab that is not showing count, and marks written by "Save as new PDF" no longer raise the question. It follows the tab list as well as the commands, so a tab closed with Discard disarms it.
- **Stated plainly, for a decision:** on the portal the card's "Save" writes the marks into the session's copy of the file on the server (measured: the copy grew from 1,674 to 3,353 bytes; nothing was downloaded). The person can open it again from Home in the same sign-in, but it is removed at sign-out. Only "Save as…" puts the PDF on their computer. The card decides whether to offer "Save" from whether the file can be written, which on the portal it always can. That is shared Ui, so it is with the coordinator, not changed here.
- **Not wired, on purpose:** "Sign out" with unsaved marks raises the browser's question, not the card. The contract (`IUnsavedWork.ConfirmCloseAsync` before the host closes) would fit, but with "Save" as it is above, Save then sign-out would lose the marks while looking saved.
- Tests: Web 182; `tests/web-e2e/close_card.py` (new, 14 checks). Checks: as the run log in TEST-PLAN §7.

### 40. Patch 30, WT-24 (the expiry pass that could stop for good) and WT-25 — 16 Nov, night
- Merged `platform/foundation-pr` @ `4b704c8` (patch 30). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies. No host change needed for it.
- **WT-24, the cause, confirmed in the code.** Web Test read it as an await that never returns. What actually happened is one step further on: when the supervisor stopped a worker while the session clock's `/end` call to it was on its way, stopping closed the worker's connection under the call, which surfaces as a **cancellation** (`TaskCanceledException`). The pool's calls caught only connection errors, so the cancellation went up to the expiry loop, whose "the host is stopping" handler took it for the host's own and **ended the loop quietly**. From then on nothing expired, and nothing was logged, exactly as reported. The same shape was in the worker supervision loop (which had no handler for a failed pass at all) and in housekeeping.
- **The fix, in four layers, so that no one of them is the only defence:**
  1. **Every gateway-to-worker call has a time limit and a log line** (`WorkerPool.ControlAsync`, `Workers:ControlTimeout`, 10 s): end a session, show or take down a warning, announce a restart, health. It never throws. No answer in time: warning "Worker … didn't answer /end within 10 s; given up". Worker stopping or stopped under the call: information "Worker … wasn't reached for /end …". A non-success answer is a warning too.
  2. **One session cannot hold the others** (`SessionClock.TickAsync`): every session due is handled by itself and all at once, each with its own limit (1.5 × the call's) and its own error line. The sign-in is revoked before anything is awaited, so the cookie stops working whatever the worker does. A `sid`-only end asks all workers at once instead of one after another.
  3. **The loops end only with the host** (`TimedPasses`, used by session expiry, worker supervision and housekeeping): a pass that throws or is cancelled is logged ("… pass failed; the next one runs as usual") and the next runs. A pass longer than 5 s is logged ("… pass took N s").
  4. **A session's end no longer waits for a browser.** The worker used to hold the gateway's `/end` call while it waited up to 10 s per tab for the browser to go to the signed-out page, one tab after another; that wait is what kept the call in flight long enough to meet the supervisor. Tabs are now ended together and the browser is sent away without waiting (files are deleted and the cookie revoked first).
- **The safety net** (`EndAbandoned`) was already on its own timer in the process that holds the files (the worker), so the gateway could not hold it up; it now runs in the same guarded loop.
- **Tests (8 new):** `ExpiryPassResilienceTests`: a session whose worker never answers, one whose worker stops mid-call (cancellation) and one that fails do not keep two others from ending in the same pass, all five cookies stop working, three error lines, and a later session still expires; the same for warnings; the loop survives cancelled and throwing passes and ends only with the host; a slow pass is logged. `WorkerCallLimitTests`, against a real worker process: a frozen worker (SIGSTOP) is given up after the limit for every kind of call while another worker is served; **a worker killed while `/end` is in flight**, and **a worker stopped by the gateway while `/end` is in flight** (the race itself), come back as "not reached" with nothing thrown.
- **Web Test's own repro** (`expiry_stall.py`, short limits, fresh portal each time): see the run log.
- **WT-25, what set the time.** Not the session clock: the files always went when the session ended. It was the **worker and its folder**. A browser closed or killed with the tab open leaves a connection the framework keeps for a browser that may reconnect (3 minutes here), and the pool did not stop a worker while any such connection existed. What ended it after about 60 s was an accident: closing the documents made the Ui navigate, the navigation's call to the missing browser timed out after the framework's 1-minute script-call limit, and that fault closed the connection. That minute is a fixed framework time, so production would have shown the same 60 s (or the full 3 minutes where nothing navigated), not something longer.
- **WT-25, the fix.** The worker now reports how many browsers are attached right now (`connected`), separately from connections kept for a reconnect. The pool stops a worker when no browser is attached and no signed-in session is left (`WorkerPool.NobodyLeft`). While a session lives it still keeps its worker (D-174: reload, come back). Once it has ended nobody can pick the kept connection up again (the cookie is revoked), so it no longer holds the worker. Measured with Web Test's `linger.py` (idle 40 s, worker idle 5 s): browser closed with the tab open 102 s → 42 s; killed 42 s; Firefox 40 s. In production the worker goes within `IdleStop` of its last request plus one check (30 s); after an idle expiry the last request is half an hour old, so that is the next check.
- **Decided, stated (not built):** Excel column and row sizes set by dragging are lost on a page reload on the portal; accepted for Phase 1 (display only, D-190). In TEST-PLAN §8.
- New browser check `tests/web-e2e/gone_browser.py`; `comeback.py` now allows 65 s instead of 90 s, so the old minute would fail it.

### 41. Patch 31 on the portal (PR 22): the encoding picker — 16 Nov, late night
- Merged `platform/foundation-pr` @ `b895750` (the sheet pager after moving between tabs, the first key in a new text box, the close card keeping the keyboard, and the encoding picker for text, Markdown and HTML: status-bar button and Document menu entry, D-191). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies. No host change.
- **Where the remembered choice lives on the portal.** The Core keeps it with the file's Recents entry, and Recents goes through `IAppStorage`, which on the portal is `SessionAppStorage`: values held per signed-in session (person and Sangam `sid`), in the person's own worker's memory, dropped when the session ends. It is keyed by the file's path, which on the portal is the session's own copy of the upload. So: a reload keeps the choice (D-174); another person never sees it, nor the file's name; the same person's other sign-in doesn't either; signing out forgets it. The card's line "remembered while the file is in Recents" is true on the portal with "Recents" being this sign-in's.
- Test: `A_remembered_text_encoding_stays_inside_the_persons_session` (reload keeps it; another person and the same person's other sign-in see neither the choice nor the file and cannot set one for it; the end of the session forgets it). Browser: `tests/web-e2e/encoding_picker.py`, two people with a file of the same name and content.
- **Found while checking, not changed (a question for the coordinator):** the portal's upload check refuses a UTF-16 text file ("u16.txt isn't a valid TXT file."), with or without a byte-order mark. Its rule for text types is "no NUL byte in the first kilobyte", which is what keeps a binary file from coming in under a text name, and UTF-16 text is full of NUL bytes. The picker offers UTF-16 LE and BE, so on the portal those two choices can only ever be applied to a file that isn't UTF-16. This is older than patch 31 (the rule dates from the first upload check).- **Test tooling:** `load.py` hung twice at its very end, after every person had finished and signed out and the workers were gone. Since step 40 the portal sends a signed-out browser to the signed-out page without waiting for it, and the test tool's own "close this browser context" sometimes never returns when it meets that navigation (2 of 4 further runs). The script's closing steps now have a 30 s limit and note when they hit it. The people's results and the clean-up on the server were right every time; a real browser landing on the signed-out page is what `expiry.py` checks in three engines.

### 42. WT-26 (UTF-16 text), WT-27 (the first-moment drop) and the security advisory note — 17 Nov
- **WT-26, decided D-197.** The upload check for the text types the viewers open (.txt, .log, .md, .markdown, .html, .htm) now also takes **UTF-16 text that starts with its byte-order mark** (little- or big-endian). The rule's purpose stands: a binary under a text name is refused. After the mark, the first kilobyte must be whole 16-bit units, none of them U+0000, with surrogates only in proper pairs; so a binary that happens to start with FF FE fails, and so does the UTF-32 mark (FF FE 00 00), which the viewers don't offer. **UTF-16 without the mark stays refused**, and the message no longer calls a text file invalid: "notes.txt can't be opened here. It is either not text, or UTF-16 text saved without a byte-order mark. Save it as UTF-8, or as UTF-16 with a byte-order mark, and upload it again." A saved Bench session (.json) keeps the old rule. `FileKinds.IsUtf16TextWithMark`, `FileKinds.Refusal`. Tests: four in `UploadTests`; browser: `encoding_picker.py` (LE and BE open and the status bar names them; no mark is refused with the message).
- **WT-27, what it was.** A person cannot put a file into the drop catcher before it is live (it takes no pointer until its script has attached), so the silent loss Web Test saw came from the test script putting a file straight into the catcher's input before Blazor had set that input up. But a person's own first-moment drop was not much better: it fell to the page's fallback, which cancelled it (so the browser doesn't open the file) with the "not allowed" cursor and no word. **Fix:** the fallback in `portal.js` now keeps a document drop it had to cancel and hands the files to the catcher's own input as soon as that is live, so the drop goes through exactly the checks and messages of any other. Image-only drops are not kept (the catcher doesn't take images). `flows.py` now waits for the catcher to be live (`chvdPortal.dropCatcherLive()`) before it puts files into the input. New browser check `early_drop.py`: a drop made as soon as the page's content is parsed, before the portal's connection exists.
  - This reads two things of the shared Ui's that Web doesn't own: the catcher's class name (`.pdrop`) and the mark Blazor's `InputFile` leaves on its element. If the mark ever goes, an input that has been there for a second is taken as live.
- **Security advisory (libraries, 17 Nov):** `docs/web/SECURITY-ADVISORY-WEB.md`. Nothing in the product changed for it. New script `tests/web-e2e/worker_crash.py` (a worker killed while it takes in and opens a file: the gateway and the other person are untouched, the files go, the person carries on in a fresh worker).
- **Not merged:** `platform/foundation-pr` has moved on to patch 32 (`149f4fc`); I was not told to take it, so this head is still on patch 31.

### 43. Patch 32, D-194 (Save as only, and the card on Sign out), D-198 gap 3 — 18 Nov
- Merged `platform/foundation-pr` @ `149f4fc` (patch 32: the card switch for hosts that cannot save in place, `IUnsavedWork.ConfirmCloseAsync` for window close and Sign out, Arrange / Bookmarks / Protect asked on close, Find clear of the Find bar). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies.
- **D-194, the card offers only "Save as…" on the portal.** The switch is the portal's `PlatformCapabilities.SaveInPlace = false`, which the portal already reported; the Ui now reads it. No host code was needed. `close_card.py` now checks for exactly Save as…, Discard and Cancel.
- **D-194, the card on Sign out** (`WebAccount.SignOutAsync`): with unsaved work (marks on any tab, or Arrange's desks) it awaits `IUnsavedWork.ConfirmCloseAsync()`, and Cancel keeps the person signed in. After "Save as…" it waits, at most 10 s, until the browser has asked for the download (`TransferRegistry.WaitForDownloadsAsync`), because signing out deletes the session's files and the download link and the sign-out are separate requests. Only links handed over in the last 10 s count, so a blocked download never holds a sign-out. It then takes the browser's "Leave site?" down (the person has answered) and goes to `/signout`. Tests: `SignOutTests` (four); browser: `close_card.py` (Cancel keeps the mark; Save as delivers the whole PDF and then signs out, with no browser question; nothing open on coming back).
- **The leave guard** now also follows `IUnsavedWork.Changed`, so desks arranged and not saved arm the browser's question too. Test: `Unsaved_work_that_no_reader_command_shows_arms_the_browser_too`.
- **D-198 gap 3, built:** the portal won't start in `Portal:Mode=Single` outside Development and the test suite: "Portal:Mode must be Gateway outside Development. In Single mode everyone's documents are opened in one process, so one bad file would stop the portal for everybody; in Gateway mode each person has their own worker process. Set Portal__Mode=Gateway (see docs/web/DEPLOYMENT-RUNBOOK.md)." The shipped `appsettings.json` still says Single (for development), so a production start without the runbook's environment file now fails loudly instead of running unisolated. Test: `Single_mode_is_refused_outside_development` (Production with no mode, Production Single, Staging Single refused; Production Gateway, Development Single, Testing allowed).
- **D-198 gaps 1, 2 and 4: not built.** They wait for the Foundation's design. What Web would do is in `docs/web/PARSE-PROCESS-NOTES-FOR-FOUNDATION.md`, with measurements made for it on this machine (cgroup v1, no systemd): a per-worker memory group ends only that worker; a service-wide group ends the largest worker, not the gateway; an address-space limit is unusable for .NET. systemd's `OOMPolicy` could not be tested here; the notes give the test for the real host.
- **Bug found while measuring, fixed (WorkerPool):** a dead worker's exit handler, arriving after the person's replacement worker had started in the same folder, could delete the live worker's files and socket, and the new start could fail on the half-deleted folder (an error page for that request; seen once in the log as `DirectoryNotFoundException`). Both clean-ups now take a per-person lock, and a late clean-up leaves a newer worker's files alone. Test: `A_dead_workers_late_clean_up_leaves_its_replacements_files_and_socket_alone`. This is the "harmless warning" mentioned in the advisory note; it was not harmless.
- **WT-27, narrowed (found by `flows.py` in Chromium):** the fallback kept every document drop it cancelled, so a drop the live catcher didn't take was opened all the same. It now keeps a drop only when the catcher was not yet live at that moment; once it is live, a drop that reaches the fallback is one the Ui didn't want, and it stays cancelled as before. `flows.py` waits for the live catcher before its "drop that misses the catcher" step and checks that the missed drop is not opened later.
- **Test tooling:** `close_card.py` filters Firefox's "WebSocket is not in the OPEN state" as the page leaves for `/signout` (as `flows.py` does).
- Checks before this push: shared solution 0 warnings and its tests (Reader 446 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 207/207; package check. The whole browser set ran green on this build except the two above. After their fixes, `early_drop.py` 5/5, `flows.py` 11/11 and `close_card.py` 19/19 in Chrome, Firefox, WebKit and Chromium. `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.

### 44. Patch 33 on the portal (PR 25) — 18 Nov
- Merged `platform/foundation-pr` @ `9e00fdf` (patch 33, D-198 library holds until Pdf 3.35.1: redaction hidden, signatures shown with no verdict, every page operation asks first, Excel conditional colours not drawn, D-200; Mobile UI H-27 to H-29). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies. No host change.
- **Sign out (D-194) was already wired** in step 43, pushed at `aae1d69e`: `WebAccount.SignOutAsync` awaits `IUnsavedWork.ConfirmCloseAsync`, then waits (at most 10 s) until the browser has asked for a download "Save as…" just handed over, then goes to `/signout`. The wait sits there rather than in the `/signout` endpoint because, in gateway mode, that endpoint runs in the gateway, which cannot see the worker's downloads without another call; the effect is the same (the session isn't ended before the download is under way). All three Sign out buttons (account menu, phone sheet, Settings) go through it. The Web portal UI chat's finding (no question on Sign out) was made before that push.
- **Browser scripts for patch 33:**
  - `mark_zoom.py` checks the greyed "Redaction" button with "Redaction comes back with the next update.", no "Redact box", and that R does nothing. Its redact-box measurement runs again by itself when redaction is back.
  - `flows.py` answers the new page-operation card (Continue) on Merge and Split and checks that it asked.
- **A limit (not changed):** if a download is very large and slow, the person's worker can be stopped about 2 minutes after a sign-out with nothing else open, which would cut the download off.
- Checks: shared solution 0 warnings and its tests (Reader 448 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 207/207; package check; the whole browser set green in four engines (with `flows.py` 12/12 after its update), and `sangam_signin.py` 18/18 in three.

### 45. D-202 (the parse-process design) — 18 Nov, midday
- Arun approved the Foundation's design: each person's worker gets an engine of its own; a crash kills only the engine and the person keeps their session and work; engine 1 GB cgroup cap plus heap cap; the worker's cap comes down once parsing leaves it; a file that stops an engine twice is refused at upload for that person for the session; 3 deaths a minute back off. The Foundation builds the worker-engine contract in the kit; Web builds the gateway parts.
- `docs/web/PARSE-PROCESS-NOTES-FOR-FOUNDATION.md` rewritten to follow it: what Web builds (W-1 memory groups per worker and engine, W-2 the page after a worker death and WT-28 with it, W-3 a per-person crash ledger, W-4 refusing a twice-stopping file at upload, W-5 the real-host OOMPolicy test and the prototype bench, W-6 lowering the worker's cap), and six things Web needs from the kit's contract. Nothing built.
- Sign out (D-194) needed no more work: it was pushed in step 43 (`aae1d69e`) and Web Test signed it off on `0e971fa3`.

### 46. Patch 34 on the portal (PR 27); Sign out after the card waits for the Ui — 18 Nov, night
- Merged `platform/foundation-pr` @ `5e63202` (patch 34: Arrange's desks kept for the next start, D-203; redaction's greyed tools answer with their reason; Web UI's phone close-card labels and encoding rows; AT-24, M-29). Outside the Web paths the code matches it; the workflows other than `web.yml` are the Foundation's current copies.
- **D-203 on the portal needed no host code:** the Core keeps the desks in the platform's app-data folder, which on the portal is the signed-in session's own folder (`SessionAppPaths.AppDataFolder`). So they survive a reload, nobody else (nor the same person's other sign-in) sees them, and they end with the session. Test: `Arranges_kept_desks_survive_a_reload_stay_with_the_session_and_end_with_it`.
- **Bug found by `close_card.py` (Chrome and WebKit), fixed:** after "Save as…" or Discard on the Sign out card, the Ui closes the documents and goes Home. That move began after the browser had been sent to `/signout` and interrupted the sign-out's page load ("Frame load interrupted", `ERR_ABORTED`). A sign-out cut off in the browser may never reach the server, which would leave the person signed in. Sign out now waits for the Ui's own move (at most 1 s when it makes none) before it goes. Tests: `After_the_card_sign_out_goes_only_once_the_uis_own_move_home_is_done`, `When_the_ui_does_not_move_sign_out_waits_no_longer_than_a_moment`. Then `close_card.py` 19/19 three times running in each of the four engines.
- **Test tooling:** `encoding_picker.py` filters Firefox's leaving-page socket messages, as the other scripts do.
- Checks: shared solution 0 warnings and its tests (Reader 449 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 210/210; package check; the whole browser set in four engines green apart from the two found above (fixed and re-run); `sangam_signin.py` 18/18 in three engines; `load.py` 3/3.

### 47. WT-31 (the move to sign out, in a fixed order); D-206 prepared — 24 Nov
- **WT-31, the fix.** Step 46 made Sign out wait for the Ui's own move Home, but in WebKit the full page load to `/signout` was still now and then cancelled ("Frame load interrupted", "Navigation canceled by policy check"): something in the page (Blazor's history change after the move, or the download link just clicked) still moved after the load had started. The order is now fixed, in the page itself (`chvdPortal.leaveWhenSettled`): it waits until the page has made no move (a history change or a download link) for 400 ms, at most 3 s; then it stops all in-page moves for good and starts the load. Nothing can cancel it after that. `WebAccount.SignOutAsync` calls it after the card and the download wait, and falls back to the plain full load only when the page can't be asked. Test: `With_a_page_to_ask_sign_out_lets_the_page_go_once_it_has_settled_and_navigates_nothing_itself`. Browser: `close_card.py` 19/19 ten times running in WebKit (Web Test saw 3 cuts in 7). Web Test's `signout_reach.py` in WebKit: 8 of 8 sign-outs reached the server after Save as, and 8 of 8 after Discard.
- **D-206 (WT-30), prepared; the card is waiting for Web UI's diff.** On the portal the Arrange line of the Sign out card will say the desks go at sign out, and offer Save session… / Discard / Cancel. The wording and the card are shared Ui (Web UI writes the diff, through the Foundation). On the host side nothing more is needed if the card's "Save session…" saves the way Arrange's own Save session does: `PickSaveSessionAsync` gives an outbox path, and `IFileWriteBack.DeliverOrThrowAsync` hands it to the browser at once, before the card returns. Sign out then waits (at most 10 s) until the browser has asked for that download (step 43), and only then lets the page leave. I'll check it in the browser when the diff lands.

### 48. Patch 35 (PR 29, with D-223) on the portal — 30 Nov
- Merged the Foundation's `platform/foundation` @ `de1322f`. `platform/foundation-pr` had not moved past patch 34, so I took the Foundation branch, after checking it against Reader main `4ffd755` (PR 29 merged, read only, nothing pushed there): `src` and `tests` are identical. Outside the Web paths the result matches the Foundation branch (the only difference is `docs/web-ui`, from the Web portal UI merge in step 32); the workflows other than `web.yml` are the Foundation's copies. No host change.
- **D-206 (WT-30) is not in patch 35.** The Sign out card's Arrange line still reads "Save keeps your desks for the next time the app starts." Web UI's diff has not reached the Foundation yet. The host side has been ready since step 47; Web Test cannot re-test WT-30 on this head.
- Checks: shared solution 0 warnings and its tests (Reader 489 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 211/211; package check; the whole browser set green in Chrome, Firefox, WebKit and Chromium (52 runs); `sangam_signin.py` 18/18 in three engines; `load.py` 3/3.

### 49. D-206 (WT-30): Web UI's card taken directly — 1 Dec
- At the coordinator's word, took Web UI's `platform/web-ui` @ `0365031` straight onto `platform/web` (cherry-picked, the author kept), without waiting for the Foundation: the D-206 card (on the portal, Arrange's line at Sign out says the desks go at sign out and offers **Save session…** / Discard / Cancel; desktop and Android keep D-203) and the one-line fix that makes Arrange's Session… menu clickable. The shared code is now exactly Web UI's commit; the Foundation folds the same diffs into its next patch. Conflicts were only in Web UI's own files (`docs/web-ui`, the preview tool), taken whole from Web UI.
- **The host side needed nothing more:** the card saves through `PickSaveSessionAsync` and `IFileWriteBack.DeliverOrThrowAsync`, so the browser has the download link before the card returns, and Sign out waits for the browser to ask for it (step 43) before the page leaves in its fixed order (step 47).
- New browser check `tests/web-e2e/arrange_signout.py`: the card's words and buttons; Cancel keeps the person signed in with the desks; Save session… downloads `bench-session.json` and only then signs out; a new sign-in has no desks; the file opens in Arrange again through Session… › Open session…; Discard signs out with nothing downloaded.
- **Two Web fixes the new check found** (WebKit "Navigation canceled by policy check", Chromium `ERR_ABORTED`, about 1 run in 10):
  1. **Sign out now waits until the whole download has gone, not only until the browser asked for it.** `TransferRegistry` keeps a taken download as "sending" until the download endpoint's `Response.OnCompleted` calls `DownloadSent` (also on the not-found answer), and `WaitForDownloadsAsync` waits for those too. Test: `After_save_as_sign_out_waits_until_the_browser_has_asked_for_the_download` now also holds the sign-out after the ticket is taken, until it is sent.
  2. **An ended tab that is already leaving is no longer sent away a second time.** `/signout` ends the person's tabs (Development in `/signout` itself, Sangam on the way back), and each ended tab is sent to the signed-out page; for the tab that pressed Sign out that move cut off its own sign-out load. `chvdPortal.leave` now lets a tab that is already departing finish (it ends on the signed-out page anyway) and sends it only if it is somehow still there 10 s later. Test: `arrange_signout.py` now checks that no page load is cut off during either sign-out (it failed on the old build, `/signed-out net::ERR_ABORTED`; after the fix 8 of 8 runs clean across the four engines, four of them WebKit).
- **Two things found, not changed (with the coordinator):**
  1. **The round trip brings back the desks but not the pages taken from uploaded files.** Sign out deletes the session's files, so on the next sign-in Arrange says "Skipped 1 missing source(s) … Source not found — skipped: sample.pdf". Blank and image pages come back; pages from a PDF the person uploaded do not, unless they upload that file again and rebuild. The card's "a file you can open in Arrange again" is true only in that narrow sense.
  2. **The session file carries the server's own folder paths** ("Path": "…/workers/<person key>/data/users/<person key>/sessions/<session id>/uploads/…/sample.pdf"). It is the person's own download, and the key and id are not credentials, but the server's layout should not leave the server.

### 50. Patch 36 (PR 30) on the portal; WT-34 prepared with the Foundation — 1 Dec
- Took `platform/foundation-pr36` @ `13c25c3` (Reader main `666d28f`, PR #30): `git merge --no-ff -X theirs`, then the shared code checked equal to the Foundation's. One file needed it by hand: `src/ChuvadiReader.Ui/Pages/Reader.razor`, where both sides had added the same `catch (LockNeedsPasswordException)` and the merge kept it twice; the Foundation's file was taken whole. Web UI's D-206 diffs (step 49) are in the patch as they were, so nothing of ours is left over in the shared code.
- Whole solution 0 warnings; all tests pass (Reader 491 + 10 skipped, Hosting 103, WebUi 51, MobileUi 16, Web 211). The whole browser set and the Sangam sign-in: see TEST-PLAN's run log for 1 Dec (patch 36).
- **WT-34 (High, security) and D-230, prepared on `platform/web-wt34` for the Foundation** (shared code, so not on this branch): an Arrange session file the person keeps carried the server's folders, and opening one opened any path it named — another person's file on the same server, or `/etc/passwd` as an image page. The proposal: a Core hook `ISessionFiles` used only by `SessionService`'s save and open of a person's session file (kept desks stay on the host and keep their paths); the portal's `PortalSessionFiles` writes names only and opens a name only as this session's latest upload of that name (D-230). Desktop is unchanged. Tests: Core `SessionFilesHookTests` (3), Web `SessionFilePathsTests` (7), browser `arrange_signout.py` (no folders in the download; D-230 round trip; a crafted session opens nothing).

### 51. Patch 37 (PR 31): WT-34 and D-230 on the portal — 1 Dec
- Took `platform/foundation-pr37` @ `5266b15` (Reader main `e2c5f7d`, PR #31): `git merge --no-ff -X theirs`; the shared code is the Foundation's to the byte, and the merge touched no Web file.
- **The portal's side (`ISessionSources`, the Foundation's shape of the hook proposed on `platform/web-wt34`):** `src/ChuvadiReader.Web/Files/PortalSessionSources.cs`, registered scoped in `Program.AddReader` after `AddChuvadiReader`, so it replaces the app hosts' `OwnSessionSources`. `TrustsPaths` is false; `PersonsFiles()` is this session's uploads and nothing else, newest first, without following links (attributes `ReparsePoint` skipped, and each file checked inside the uploads). Arrange (patch 37) then writes `#<place>/<name>` and picture names only into a session file, and opens a name only as one of those files, saying "Upload <name> again to bring its pages back." when it isn't there. The proposal's own `PortalSessionFiles` and its Core hook are not used.
- Tests: Web `SessionSourcesPortalTests` (6: never trusts paths; uploads newest first; nothing of another person's, of this session's server files or of the server; a link in the uploads isn't followed; nothing before uploads or set-up; the portal's rule is the one registered). Browser `arrange_signout.py` 16/16 in each engine: no folders in the download, D-230's "Upload sample.pdf again", the pages back after uploading it again, and a session naming `/etc/hostname` and `/etc/passwd` opening neither. The step-49 known gap "D-206 round trip" is closed.
- **`sangam_signin.py`, the Firefox time-outs of step 50, found:** with requests traced, the second tab never sent one and stayed on `about:blank`; Firefox (Playwright) had not started the navigation, so the portal never saw it. A new tab's first navigation is now asked for once more in exactly that case (`goto_new_tab`), and a page that was asked for and is slow still fails. 10 runs after it: all 18/18 (8 Firefox).

### 52. Patch 38 (PR 32, D-238): engine step 1, no change on the portal — 3 Dec
- Took `platform/foundation-pr38` @ `e5aa4cdb` (Reader main `6ca4c94`, PR #32): `git merge --no-ff -X theirs`; `src` and `tests` are Reader main's to the byte, and the merge touched no Web file. `platform/foundation-pr39` is pushed but not on Reader main yet, so it is not taken.
- **Nothing changes on the portal, and a test now says so.** `IPdfReader` is now `EnginePdfReader`, which reads in a separate engine process only where the host registers an `IParseEngineHost` with an engine. The portal registers none, so the default `NoParseEngineHost` stands and every PDF is read in the worker as before. Test: Web `PortalEngineTests` (the portal's registration is `NoParseEngineHost`, and the reader then has no engine connection).
- Whole solution 0 warnings. Tests: Reader 504 + 10 skipped, WebUi 51, MobileUi 16, Web 218; Hosting 111, but `SingleInstanceTests.Second_launch_hands_its_files_to_the_running_copy` failed in 2 of 15 runs, both while the machine was busy (the first full solution run, and alongside the browser set), and passed in all 13 quiet runs. Desktop code, not the portal's: reported to the coordinator for the Foundation, not changed.
- The whole browser set and the Sangam sign-in green (TEST-PLAN run log, 3 Dec).
- **D-202 after patch 38:** the kit's contract is in (`IParseEngineHost`, `IEngineProcess`, `EngineStart`), so the portal's engine host (W-1) can be built. Still needed from the kit before the portal registers it (notes section 4): the death event with reason and file (item 1, for W-3 and W-4), seeding the back-off and refused files at worker start (item 2), and per-host limits and start time (item 3: `EnginePdfReader` uses `EngineLimits.Desktop` and always warms up). This machine has cgroup v1 only, so W-1's groups can be tried only on the real host (W-5); here only its "no delegation, heap caps only" fallback can be.

### 53. W-2 (D-202): when a person's worker dies, they are told and can start again; WT-28 fixed — 3 Dec
- **Seen first, in a browser:** after a worker is killed, the page shows "Rejoining the server…" for about half a second; Blazor reconnects to a fresh worker, is turned away and reloads the page, and the person lands on an empty Home with no word of why (their documents gone). A reload in the moment before the gateway heard of the death got "Your session stopped. Please reload the page to start again." (2 of 3 tries at 50 ms: WT-28), and the new worker logged "The antiforgery token could not be decrypted" (`fail`).
- **The pool** (`WorkerPool`) notes a person's worker as lost when it ends while still their current worker (nobody ended it on purpose), or when the supervisor ends it for not answering. Deliberate stops (idle, sign-in ended, shutdown) never note it, signing out drops a note, and a note is kept 15 minutes. `NoticeEndAsync` lets the relay wait up to 2 s for a worker that didn't answer to be reported ended, and handles it at once. `GetAsync` finding the worker already dead now goes through the same exit handling (before, a death seen there first was never noted).
- **The relay** (`GatewayRelay`): the person's next page visit (`Sec-Fetch-Mode: navigate`, or a GET asking for HTML; never the circuit, scripts or fetches) gets the gateway's page instead: **"Your documents were closed"**, the reader stopped (or stopped answering and was ended), open documents closed and unsaved changes lost, still signed in, upload again, **Start again** back to the same address on the portal (never off it). It is checked before and after getting the worker, and after a worker that didn't answer is found ended (WT-28), so the person never sees "Your session stopped" for a death. The page expires the dead worker's antiforgery cookie, so the new worker has nothing it cannot decrypt. Wording: decision W-12.
- Tests: Web `WorkerLostTests` (16, against a real gateway and workers: the page once and Start again on a fresh worker; the circuit, scripts and fetches don't use up the message; deliberate stops and sign-out say nothing; a death noticed on a failed request; a live worker not called lost; a worker ended for not answering, frozen with SIGSTOP; what counts as a page visit; Start again never leaves the portal). Browser: new `worker_lost.py` (reload at once after the kill, 3 runs a browser): 18 runs clean after the fix, 12 of them Firefox, no antiforgery errors; `worker_crash.py` now checks the page says what happened by itself and goes on through Start again.
- Found while testing it: Firefox could still slip one reload past the first check (the death not yet noted), reach the fresh worker and log one antiforgery error (1 run in 7 sets); hence the check after getting the worker, and `GetAsync`'s exit handling. And Playwright's Chrome once hung closing a context in `worker_lost.py` after its checks had passed; the script now uses a browser per run.
- Also overnight: Web Test's WT-35 and WT-36 (portal Settings) answered in `DECISIONS-PENDING.md` (W-14, and W-10 linked); W-12 and W-13 opened; the Foundation asks for D-202 updated (notes section 4, items 7 and 8: the engine's process id or a placing moment, and limits and start time from the host).

### 54. W-2's words: Web UI's phrase (N-5); W-14 needs nothing from the portal — 3 Dec
- Web Test re-tested W-2 on `1c00a328`: WT-28 verified fixed, and its `w2_words_probe.py` found the page's words true to what happens; it leans keep (its decision 4). Web UI agreed except "The portal's reader for you stopped.", and proposed "Chuvadi's reader stopped for you." to match the engine bar's "This file stopped Chuvadi's reader" (D-238; its N-5). W-12 left the words to Web UI, so they are taken: "Chuvadi's reader stopped for you." and "Chuvadi's reader stopped answering for you, so the portal ended it." One string in `GatewayRelay`; `WorkerLostTests` and `worker_crash.py` follow.
- W-14 (WT-35): Web UI's diff hides the desktop-only settings where `Capabilities.ServerSide` is set, which the portal already reports, so the portal needs no change; it comes with the Foundation's patch.
- Reader main still `6ca4c94` at both overnight check-ins (05:23 and 06:55 IST): no patch to take.
- CI on `6efdff68`: the platforms workflow failed first in two shared desktop tests this push does not touch, and passed when the failed jobs were run again: Windows `EngineClientTests.A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back` (`Assert.Contains` sub-string not found; Web UI saw the same test flaky on patch 38) and macOS `SingleInstanceTests.The_background_claim_gives_the_same_answer` (the family noted in step 52). For the Foundation; Web changed neither.

### 55. B-42 on the portal, measured (no engine there yet) — 3 Dec, evening
Patch 43 (not on Reader main yet; build log 101 there) proves Linux Test's B-42, a form-field tree tens of thousands of levels deep, contained by the engine, and says it stays open for hosts without one, the portal among them, with a library ask to bound `SignatureReader`'s field-tree walk. Measured on the portal as it is (`6efdff68`, dev gateway, Chromium), with the file shaped as the Foundation's `EngineMemoryTests.DeepFieldTree` builds it, uploaded by one person while another has a document open:
- **10,000 levels:** the uploader's worker goes to about 720 MB and keeps it.
- **25,000 and 100,000 levels:** it goes to about 1.67 GB (its 1,536 MB heap cap plus the runtime's own) and keeps it; the tab opens, and another file still opens in 0.1 s.
- **Then, with 25,000, the worker died with code 134: a stack overflow** in `Chuvadi.Pdf.Signatures.SignatureReader.WalkFieldArray`, one frame per level (4,216 frames in the trace), under `SignatureCheckService.Check`. A stack overflow can't be caught, so on a host without an engine the walk's depth ends the process, not only its memory. On the portal that is the person's own worker: their documents close and W-2's page says so; the other person's worker and page were untouched in every run.
- For the library ask (through the coordinator): the walk needs a bound on depth as well as on memory. Nothing in Web to change: the worker's heap cap held, and W-2 covers the death. With the portal's engine (D-202 step 5) the same file would end only the engine.

### 56. Patches 39 to 42 (PRs 33 to 36, D-241 to D-244) on the portal — 4 Dec
- Took `platform/foundation-pr42` @ `bd89b7c9` (Reader main `c3d8452`): `git merge --no-ff -X theirs`; `src` and `tests` are Reader main's to the byte, and the merge touched no Web file. Patch 43 is not on main yet, so it is not taken.
- In it for the portal: WT-35 (Web UI's diff, piece 42.1), the desktop-only Settings hidden where `Capabilities.ServerSide` is set, which the portal reports; D-239; the rail, Back and touch-size fixes; D-226 thumbnails; and engine steps 2 and 3, every file tool in a short-lived engine where the host has one.
- **Still no engine on the portal, and a test now covers the tools too:** with `NoParseEngineHost`, `EngineJobRunner.RunJob` answers "no engine" and runs no job, so each tool does its work in the worker as before. Test: `PortalEngineTests.With_no_engine_the_file_tools_run_in_the_portals_own_process_as_before`.
- Whole solution 0 warnings; all tests pass (Reader 537 + 10 skipped, Hosting 170, WebUi 56, MobileUi 16, Web 235). The browser set and Sangam: TEST-PLAN's run log, 4 Dec.
- **`flows.py` follows AT-45** (patch 42, piece 3): page operations ask D-198's question only when a file would lose something. The old check expected it for the plain sample every time; it now checks both sides, plain files with no question and a bookmarked file (`pdfs.bookmarked_pdf`, new) asked about by name, Continue going on. The helper keeps the whole question now, not its first 160 characters, which cut off the file's name.
- **CI on `544264ec`:** the Web workflow passed. The platforms workflow failed on Windows only, twice (once re-run), in two shared tests; Linux, Linux ARM and macOS passed. For the Foundation, Web changed neither:
  - `EngineJobTests.The_apps_state_crosses_to_a_job_and_what_it_adds_comes_back` (line 111, `Assert.True` on `NewFileLock.MadeHere("/x/copy.pdf", …)`), failing in 1 ms both times: likely a Windows path difference, a Unix-style `/x/…` path taken as `C:\x\…` on one side and not the other, so not a timing flake.
  - `SingleInstanceTests.A_launch_while_the_running_copy_is_still_starting_waits_for_it` (`Standalone`, expected `HandedOver`): the hand-over timing family that patch 43's piece 5 lengthens.

### 57. Patch 43 (PR 37, D-246) on the portal — 4 Dec
- Took `platform/foundation-pr43` @ `3286c0fe` (Reader main `38c40fe`, which holds 39 to 42 as well): `git merge --no-ff -X theirs`; `src` and `tests` are Reader main's to the byte, and the merge touched no Web file.
- In it: NEW-1's hand-over waits 5 to 6 s (desktop single instance), AT-46 (files opened with Chuvadi open as documents), AT-50 (Arrange's desk menu a bottom sheet on the phone), Mobile UI's H-34 to H-36, Linux's engine findings, B-42 (contained where there is an engine; a library ask for hosts without one, the portal among them: step 55) and HO33.
- Whole solution 0 warnings; all tests pass (Reader 538 + 10 skipped, Hosting 178, WebUi 56, MobileUi 16, Web 235). The browser set and Sangam: TEST-PLAN's run log, 4 Dec (patch 43).
- Patch 43 doesn't touch `EngineJobTests`, so the Windows CI failure noted in step 56 (a Unix-style path in a shared test) is expected to stay until the Foundation changes it.
