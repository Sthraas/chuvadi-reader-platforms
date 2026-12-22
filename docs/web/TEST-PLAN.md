# Web portal — test plan

For the Web Test chat. It covers every flow, the security checks, Sangam failure cases, expiry, load and concurrency, and the browser matrix. Each check has an ID, what to do, what must happen, and where it is already automated. Run the automated parts first; the manual parts are what automation can't reach.

**Coverage key**
- **U**: `tests/ChuvadiReader.Web.Tests` (xUnit). Runs in CI (`web.yml`) and with `dotnet test`.
- **E**: `tests/web-e2e/*.py` (Playwright, real browsers, against a running portal). See `tests/web-e2e/README.md`.
- **M**: manual.
- **P**: pending something not yet available (named in the row).

Test tooling (Playwright, its browsers, PostgreSQL for the local Sangam) is used for testing only and never shipped (rule 3).

## 0. Environments

| Name | How | Used for |
|---|---|---|
| Unit | `dotnet test tests/ChuvadiReader.Web.Tests -c Release` | U (gateway tests start real worker processes) |
| Local single | `ASPNETCORE_ENVIRONMENT=Development dotnet run` in `src/ChuvadiReader.Web` | Quick checks with the Development sign-in (`X-Dev-User` picks the person) |
| Local gateway | as above with `Portal__Mode=Gateway` | As in production: a worker per person |
| Local Sangam | `docs/web/README.md` § "Testing against a real Sangam run locally" | Sign-in, sign-out, back-channel |
| Production rehearsal | `ASPNETCORE_ENVIRONMENT=Production`, gateway mode, data root on tmpfs (`/dev/shm/...`), TLS from a test PEM on 8443, `ASPNETCORE_HTTPS_PORT`, `--insecure` in the e2e | Start-up checks, redirects, headers, cookies as in production |
| Staging VM | Same size as production (runbook §2), before go-live | Load at real size, real Let's Encrypt staging, real Sangam |

The repo's `global.json` pins the SDK (10.0.403) and the workload set, with roll-forward off (D-178, D-186). Once per machine, in the repo folder, run `dotnet workload update`, or nothing builds, not even Core ("Workload version 10.0.403 … was not found"). Both workflows do it.

From a clean clone, restore from the committed feed first (WT-12; the root `nuget.config` points at a local folder that isn't in git):

```
dotnet restore ChuvadiReader.Platforms.slnx --configfile ci/nuget.config
dotnet restore tests/ChuvadiReader.Web.Tests/ChuvadiReader.Web.Tests.csproj --configfile ci/nuget.config
```

Before any push, both must pass:
- the whole shared solution: `dotnet build ChuvadiReader.Platforms.slnx -c Release -warnaserror` and `dotnet test ChuvadiReader.Platforms.slnx -c Release`;
- the Web portal: `dotnet build tests/ChuvadiReader.Web.Tests -c Release -warnaserror` (builds the portal too) and `dotnet test tests/ChuvadiReader.Web.Tests -c Release`.

The Web projects aren't in `ChuvadiReader.Platforms.slnx` on purpose: that solution runs on every runner the hosts use (Linux x64 and Arm, macOS, Windows), and the Web tests need Linux (Unix sockets, `/proc`, per-person worker processes). CI builds Web in `web.yml` with `-warnaserror`, and checks the published package (`tests/web-e2e/check-package.sh`, WT-11).

## 1. Flows

| ID | Flow | Must happen | Coverage |
|---|---|---|---|
| F-1 | Visitor opens `/` | 12a sign-in page: "Continue with Sangam", "Download the desktop app", "Terms of use"; no password or Sangam ID field (D-34, U-9 a) | U `The_sign_in_page_is_12a…`, E `sangam_signin.py` |
| F-2 | Continue with Sangam → sign in → back | The Reader opens; the status bar and account menu show the name and Sangam ID (and the unit when Sangam sends `sangam_org`) | U full sign-in ×2 (secret, private_key_jwt); E `sangam_signin.py` |
| F-3 | Upload a document (left bar Upload, Home "Upload a file…") | Browser file chooser, one file; it opens in the Reader | E `flows.py` |
| F-4 | Read: page, zoom, find | As on the desktop | E `load.py` (paging); M |
| F-5 | Mark: add marks, Save marks into this file (Ctrl S) / Save as new PDF | A download of the marked PDF; on the web, saving is always a download | M |
| F-6 | Arrange: merge two PDFs | Chooser allows several files; `merged.pdf` downloads | E `flows.py` |
| F-7 | Arrange: split, Bench, press | Results download | M |
| F-8 | Protect: redact, password protect, remove password | Results download; refusals as on the desktop | M |
| F-9 | Print the current page / a range / everything / a password-protected file | Chrome/Edge/Firefox: the browser's print dialog with a PDF of just those pages. Safari, or a browser set to download PDFs: "Open the PDF to print" link, which opens the PDF in its own tab | E `flows.py` (4 engines); M on real Safari/Edge |
| F-10 | Print a file whose permissions forbid printing | Print card locked with "This file's permissions don't allow printing."; the server refuses as well, nothing reaches the browser (L-8) | U `WebPrintTests`; M (card) |
| F-11 | Copy text / copy an image | Clipboard; the browser may ask permission for images | M (per browser) |
| F-12 | External links (desktop app, account settings) | Open in a new tab with no handle back to the portal | M |
| F-13 | Account menu → Sign out | Sangam end-session → signed-out page; every other tab of that sign-in also goes to the signed-out page | E `sangam_signin.py` |
| F-14 | Sign out on Sangam itself | Back-channel: the open portal tab goes to the signed-out page within seconds | E `sangam_signin.py` |
| F-15 | Legal pages (D-86) | `/terms`, `/privacy`, `/licence?part=cookies|notices` readable before sign-in, with no worker started. The portal's four documents (terms of use, privacy, cookies, third-party notices), not the apps' EULA. Each shows its DRAFT line and the copyright line. The switch moves between the four addresses. The 12a "Terms of use" opens `/terms` | U `GatewayTests` (legal pages), `LicencePageTests`, `EndpointAuthTests`; E browser check (switch, 4 addresses); M on each browser in §5 |
| F-16 | Two tabs, one person | Both work; signing out in one ends the other | E `sangam_signin.py` |
| F-17 | Two people at once | Separate workers; nothing of one visible to the other | U `GatewayTests`; E `load.py` |
| F-18 | Phone and tablet sizes | Form factor follows the browser (D-07); phone layout from the Mobile UI chat | M (Chrome device mode, real phone) |
| F-19 | Mac keyboard | ⌘ labels and shortcuts on macOS browsers (D-07) | M |
| F-20 | Planned restart banner | Operator file → banner in every tab, including later arrivals; gone when the time passes or the file is removed | U `MaintenanceTests`, `GatewayMaintenanceTests`; M (runbook §8.9) |
| F-21 | Drop a file anywhere on the portal (D-89) | The browser never opens the file or leaves Chuvadi: documents go to the drop catcher (F-22); a drop that misses it is cancelled. An image dropped onto a page in the Reader still adds it (the Reader's own drop) | E `flows.py` (a stray drop is cancelled); M with a real file from the desktop on each browser in §5 |
| F-22 | Drop documents on the portal (D-89 A) | Each dropped file streams to the session's working copy (tmpfs, D-28) through the upload's own checks (S-7: types, content matches the extension, size, owner-only folder) and opens in its own tab (or on the Bench shelf when it's open). A refused file gives one short message and leaves nothing behind. Several files at once, up to 64 | U `DroppedFilesTests`; E `flows.py` (a fake PDF refused with its message; a real PDF opens in the Reader, through a worker); M: drag one and several real files from the desktop, an image onto a Reader page, and a 300 MB file (refused) on each browser in §5 |
| F-23 | Privacy link on the sign-in page and account menu (D-86, D-97) | "Terms of use · Privacy" on 12a and in the account menu footer; `/privacy` opens before sign-in | U `SangamSignInTests`; E (Web Test) |
| F-24 | Save that writes several files (D-129, WT-16): "Split to folder", Scatter, export pages | One `.zip` download, named after what the files share ("report.zip"), holding every file byte for byte with its folder path; one file goes as itself; committing again sends nothing new; no multi-download prompt, nothing for Safari to block | U `ZipSaveTests`; E `flows.py` (split: one .zip of every page, 4 engines); M Safari on Mac and iPhone (§5a) |
| F-25 | Word and Excel limits (D-136, D-137: the portal keeps the strict Word limits) | A normal .docx opens as in the file; a .docx showing a picture over 20 MB, or unpacking to more than 64 MB (a zip bomb), says "too large to open"; the worker stays up | E `office_limits.py` (4 engines); Foundation `OfficeViewTests` pin the figures |
| F-26 | Open tabs belong to the signed-in session (D-174, WT-22) | A reload, the portal's address opened again, a dropped connection or a second browser tab of the same sign-in shows the same tabs (order, active tab, page); the active document is drawn again from the same working copy; settings and recents survive too. A tab closed before a reload stays closed. Closing the browser tab without signing out and coming back within the session shows the documents again. Another person, or the same person's other sign-in, sees none of it. Not kept across a reload: marks not yet saved into the file, and a typed password (asked again) | U `SessionKeepsTabsTests`; E `reload.py` (4 engines), `comeback.py`, `sangam_signin.py` (real cookie and sid, 3 engines); M on a phone: lock the screen for a minute, unlock |
| F-27 | What a connection and a session let go of (WT-22, WT-21) | A connection that ends (reload, tab closed) closes the documents it had open at once: their page images answer 404 within seconds and their memory is freed; the saved tab list is untouched. When the session ends (sign-out, expiry, a Sangam sign-out), with any number of connections or none: every page image of that sign-in is freed (`PageImages.RemoveOwner`), its folder is deleted, its settings dropped, and its worker stops | U `SessionKeepsTabsTests`; E `reload.py`, `expiry.py` (a reload, then expiry: both images 404, files gone), `comeback.py` (expiry with no tab open: worker and files gone) |
| F-28 | "Leave site?" while marks are unsaved (D-181) | With unsaved marks on any open document (since patch 29 the kit's own answer, every tab; marks written by "Save as new PDF" count as saved), a reload, closing the tab or going to another site raises the browser's own question; staying keeps the marks. With no marks, after "Save" into the file or "Clear all marks", nothing is asked. The portal's own leave at session end is never questioned. Since patch 29 marks on a tab that is not showing count too, and marks written by "Save as new PDF" no longer raise it | U `LeaveGuardTests`; E `leave_guard.py` and `close_card.py` (4 engines; Firefox shows the dialog only after a real person's input); M on each browser in §5a: draw a mark, press F5, choose Stay, then Leave |
| F-29 | A mark and a redact box drawn by mouse land where they were drawn, at any zoom (M-27, patches 27 and 28) | At the opening zoom, zoomed in and zoomed out, a rectangle dragged on the page in Mark, and a redaction box dragged on the Redact page, sit under the drag: each edge within 4 px, in every engine. In Protect, "Sign with certificate" is greyed out and says why (D-187). While redaction is held back (D-198, until Pdf 3.35.1): one greyed "Redaction" saying when it returns, no "Redact box", R does nothing; the redact-box measurement returns with it | E `mark_zoom.py` (4 engines; within 1 px). **M on a real, older Safari** (Mac and iPhone/iPad, §5a): the fault was in older WebKit, which reports a zoomed element's rectangle unzoomed; the test tool's WebKit is current and never had it |
| F-30 | The question before closing a tab, or signing out, with unsaved marks (D-190, D-194; patches 29 and 32) | Marks stay with their tab across a visit to another tab. The tab's close button, "Close inactive tabs", "Close all tabs" and **Sign out** raise the card naming the file, offering **Save as…, Discard and Cancel only** (the portal cannot save into the person's own file): Cancel keeps tab and marks (and the person signed in); Discard closes; "Save as…" delivers the PDF as a download, then closes or signs out, with no browser question after. The end of the sign-in by time closes without asking | U `SessionKeepsTabsTests`, `LeaveGuardTests`, `SignOutTests`; E `close_card.py` (4 engines) |
| F-34 | Sign out's page load is never cut off (WT-31) | After Save as… or Discard on the Sign out card the page waits until it has stopped moving, then goes to /signout with no in-page move after it: the page ends on /signed-out, the person's files are gone, coming back opens nothing; in WebKit every time | U `SignOutTests`; E `close_card.py` (10 runs in WebKit), Web Test's `signout_reach.py` |
| F-35 | Sign out with Arrange's desks changed (D-206, WT-30) | The card says the desks go at sign out and offers Save session…, Discard and Cancel (never D-203's "Save keeps your desks"); Cancel keeps the sign-in and the desks; Save session… downloads the session file and only then signs out, with no page load cut off on the way; a new sign-in has no desks; the file names no server folders (WT-34); it opens in Arrange again with its desks, saying which PDF to upload again, and once that PDF is uploaded again its pages come back too (D-230); a session file naming server files opens none of them (WT-34); Discard signs out with nothing downloaded | U `SessionSourcesPortalTests`; E `arrange_signout.py` (4 engines) |
| F-31 | The encoding chosen for a text file stays inside the person's session (D-191, patch 31) | The status bar names the encoding; choosing another in "Read this file as" reads the same bytes again; a reload keeps the choice; a second person with a file of the same name and content gets Automatic; the same person signed out and in again starts from Automatic | U `SessionKeepsTabsTests`; E `encoding_picker.py` (4 engines) |
| F-32 | UTF-16 text can be uploaded when it carries its byte-order mark (WT-26, D-197) | UTF-16 LE and BE text with the mark opens, read right, and the status bar names the encoding; without the mark it is refused with a message that says to save it as UTF-8 or as UTF-16 with a byte-order mark; binaries under a text name (a program, a zip, the UTF-32 mark, zero units, broken surrogate pairs) stay refused | U `UploadTests`; E `encoding_picker.py` (4 engines) |
| F-33 | A document dropped in the first moment after the page appears is not lost (WT-27) | A drop made before the portal's connection and drop catcher exist is cancelled (the browser stays on Chuvadi); once the page is ready the files go through the catcher: a file that isn't what it says is refused with the upload's message, a real PDF opens. An image alone is not kept | E `early_drop.py` (4 engines, each on a fresh portal), `flows.py` |

## 2. Security checks

| ID | Check | Must happen | Coverage |
|---|---|---|---|
| S-1 | Sign-in on every endpoint | Only these are anonymous: `/signin`, `/signin/sangam`, `/signin-sangam`, `/signout`, `/signout-sangam`, `/signed-out`, `/backchannel-logout`, `/terms`, `/privacy`, `/licence`, `/healthz`, `/error`, static files. Every other route (Reader pages, circuit, uploads, downloads, print, activity, the gateway relay) needs a signed-in person. Pages without sign-in redirect to `/signin`; `/portal/*` and `/_blazor` answer 401 | U `EndpointAuthTests` (lists every route in single and gateway mode), `Anonymous_pages_go_to_sign_in…` |
| S-2 | Cookie | `__Host-chvd` on https (Secure, HttpOnly, SameSite=Lax, path /), `chvd.session` on local http; 8 h absolute, not sliding; no sign-in flow cookie left behind | U; E (`--insecure` on the rehearsal) |
| S-3 | Sign-in protocol | PKCE S256, state, nonce, RFC 9207 `iss`; ID token signature, `alg` allow-list (no `none`, no HS*), `iss`, `aud`, `azp`, expiry, nonce, unknown `kid`; flow cookie bound to the browser, 10 min | U `SangamSignInTests` (refusal cases) |
| S-4 | Open redirect | `returnUrl` only local (`//evil`, `/\\evil`, absolute URLs, CR/LF refused) — on `/signin`, the page's link and the callback | U |
| S-5 | Back-channel logout | Only a valid `logout+jwt` (signature, `aud`, events, no nonce, `jti`, `sid` or `sub`) ends anything; replay does nothing; a copied cookie stops working at once | U |
| S-6 | Cross-site requests | Uploads, activity reports, sign-out and the circuit (`/_blazor` negotiate and WebSocket, WT-07) refuse other origins (`Origin` / `Sec-Fetch-Site`); custom header on activity | U `EndpointTests`, `GatewayTests.The_circuit_opens_only_from_the_portals_own_pages`, `ActivityEndpointTests` |
| S-7 | Upload validation | Allowed types per chooser (desktop dialog list), content must match the extension (magic bytes), size and count limits, chunk limit, chunks in order and within the announced size, names cleaned (no folders, control characters, reserved names), same names don't overwrite, incomplete files discarded, tickets owner-only and expiring | U `UploadTests`, `TicketTests`, `EndpointTests` |
| S-8 | Downloads and print links | Unguessable, single-use (downloads), owner-only, expiring; print serves the PDF inline only to its owner | U `TicketTests`, `EndpointTests` |
| S-9 | Isolation between people (D-24) | One worker process per person; a worker answers only its gateway (secret on stdin) and only its person; browser `X-Chvd-*` headers stripped; `/_worker/*` 404 to browsers; gateway cookies never reach a worker; socket and worker folders 0700; no `Sangam__`/TLS settings or secrets in a worker's environment; memory cap; no crash dumps | U `GatewayTests` |
| S-10 | File wiping | A person's files go when: the tab closes (after the 3-min reconnect window), they sign out, Sangam signs them out, the session expires, the worker is idle-stopped, the worker crashes, the gateway stops, or the portal starts after a crash (sweep) | U `GatewayTests` (end, crash, stop), `SpaceLayoutTests` (sweep); E `expiry.py --data-root`; E `load.py` + listing (all workers gone after everyone left) |
| S-11 | Expiry (D-30) | 30 min idle, 8 h absolute; warning 5 min before in every open tab; "I'm still here", any input or a page load takes the idle warning down; only real activity counts (not the circuit's keep-alive, not static files); at the end the cookie stops working and files go | U `SessionClockTests`; E `expiry.py` (short limits) |
| S-12 | Working copies at rest (D-28) | Outside Development, start-up refused unless `DataRoot` is on tmpfs and swap is off, dm-crypt or zram; Data Protection keys never on disk | U `StorageCheckTests`; M (rehearsal: refusal on a disk data root) |
| S-13 | Transport and headers | HTTPS redirect (307 to the public port), HSTS, CSP (in gateway mode too: a relayed Reader page carries the full policy, WT-01) (`script-src 'self'`, `frame-ancestors 'self'`), `nosniff`, frame and referrer policy, no `Server` header; TLS 1.2/1.3 only | U `Every_response_carries_the_security_headers`; M (rehearsal, `curl -vk`) |
| S-13a | Sangam address (WT-15) | Outside Development, start-up is refused unless `Sangam:Authority` is https (discovery, keys and the token call with the client secret never go over plain http) | U `StorageCheckTests.Production_refuses_a_sangam_address_that_isnt_https` |
| S-19 | Page images by address (D-158; **Web Test security pass before it ships**) | `/_chvd/pages/<32 hex>.png`: 200 only to the person **and** sign-in (Sangam `sid`) that drew it, computed from the server's own sign-in; another person, the same person's other sign-in, unknown, freed (page or tab closed), malformed or path-like addresses: the same 404; not signed in, signed out or expired: a plain 404 with nothing redirected, so the token never lands in a returnUrl, an address or history (WT-20); `Sec-Fetch-Site` cross-site or same-site, or a foreign `Origin`: 404; `Cache-Control: private, no-store`, `Cross-Origin-Resource-Policy: same-origin`, `nosniff`, no CORS; fetches don't count as activity; when a session ends (sign-out, expiry) its open documents are closed and their images freed at once (WT-21) | U `PageImageEndpointTests`; E `page_images.py` (gateway, 4 engines), `expiry.py` (image 404 right after expiry, 3 engines); Web Test: token guessing and timing, another user's and another session's cookie, after sign-out and expiry |
| S-14 | Certificates | Let's Encrypt via our ACME client: order, renew in window, keep working certificate on failure, hot swap without restart | U `Acme*Tests`, `CertificateSourceTests`; **V-2** on staging |
| S-15 | Error handling | Unexpected failures show `/error` (anonymous; never loops through sign-in); no stack traces outside Development | U `The_error_page_needs_no_sign_in…`; M |
| S-16 | Logs | No document content, tokens, passwords or cookies in logs; worker log lines carry a key hash, not the person's id | M (`journalctl` review during staging) |
| S-17 | Untrusted input on public pages | `/licence?part=` anything → the agreement, nothing echoed; sign-in error text encoded | U `GatewayTests` licences page |
| S-18 | Hostile documents | Malformed, huge, deeply nested or decompression-bomb PDFs/DOCX/XLSX only hang or exhaust their own worker (memory cap); others unaffected | M (fuzz corpus) during staging; U covers the cap's presence |

## 3. Sangam failure cases

| ID | Case | Must happen | Coverage |
|---|---|---|---|
| G-1 | Sangam down at "Continue with Sangam" | Sign-in page with "Sangam can't be reached right now…" (503) | U `SangamUnreachableTests` |
| G-2 | Sangam down at sign-out | Portal session ended anyway; signed-out page | U |
| G-3 | Sangam down at the callback (token endpoint) | Same message on the sign-in page | U `SangamTimeoutTests` (a token call that hangs gives up at 10 s, O-1); M (stop Sangam between authorize and callback) |
| G-3a | Sangam stops after discovery is cached (O-2) | "Continue with Sangam" probes Sangam (2 s limit, answer reused 30 s) and shows the same message instead of sending the browser to a dead Sangam | U `SangamTimeoutTests`; M (stop the local Sangam, wait 30 s, press "Continue with Sangam") |
| G-4 | Discovery document wrong (bad JSON, wrong issuer, missing endpoint) | Same message; reason in the log | U (filter covers it); M |
| G-5 | Key rotation (new `kid`) | Keys refreshed once (rate-limited), sign-in works | U (`kid` refusal when truly unknown); M (rotate keys on the local Sangam) |
| G-6 | Person denies consent (`access_denied`) | Signed-out page | U (callback path); M |
| G-7 | Answer without `iss` while Sangam promises it; wrong `iss` (mix-up) | Refused | U |
| G-8 | Clock skew | ±2 min accepted; beyond refused | U (`exp`); M (skew the VM clock on staging) |
| G-9 | Slow Sangam | Sign-in waits up to the HTTP timeout, then G-1's message; other people unaffected | M |
| G-10 | Back-channel token with `sid` only / `sub` only / neither | `sid`: that sign-in; `sub`: every sign-in of the person; neither: refused | U |
| G-11 | Sangam's development issuer unset (finding 3) | Logout tokens refused (by design) | Noted in SANGAM-INTEGRATION; M on local runs |
| G-12 | Person in several organisations | Sangam's chooser appears (intended); unit shows the chosen one | **P** a Sangam test person in two organisations |
| G-13 | The expiry pass cannot be held or ended by one session (WT-24) | A worker that never answers, one that is killed and one that the gateway stops while `/end` is in flight: the call is given up within `Workers:ControlTimeout` and logged; the other sessions end in the same pass; every cookie is revoked; the next pass runs; a later sign-in still expires | U `ExpiryPassResilienceTests`, `WorkerCallLimitTests` (real worker process); E Web Test's `expiry_stall.py` on fresh portals |
| G-14 | A browser that leaves without a clean close (WT-25) | Browser closed or killed with the tab open: worker and file stay while the session lives; the file goes when the session ends; the worker and its folder go within the worker's idle time and a check, not a minute later | U `SessionKeepsTabsTests`; E `gone_browser.py` (closed: Chrome, Firefox, WebKit; killed: Chromium, Firefox), `comeback.py` |
| G-15 | One person's worker dying hard mid-open touches nobody else (security advisory, 17 Nov) | The worker is killed while it takes in and opens a file: the gateway answers; the other person's next pages draw in the same worker; the dead worker's files are removed; no dump is left; the gateway logs the exit code; the person's page says what happened by itself (W-2), and after Start again they are signed in on a fresh worker with no open documents and can open a file again | U `GatewayTests` (crashed worker replaced); E `worker_crash.py` (Chrome, Firefox, WebKit) |
| G-16 | The portal refuses Single mode outside Development (D-198) | Production with no mode set, Production Single and Staging Single fail at start with the reason; Production Gateway, Development Single and the test suite start | U `StorageCheckTests` |
| G-17 | A dead worker's late clean-up never touches its replacement (found 18 Nov) | Worker killed, replacement started at once, then the old clean-up runs: the replacement's files and socket stay and it answers; its own stop still removes everything | U `GatewayTests` |
| G-18 | When a person's worker itself dies, they are told, once, and can start again (W-2, D-202; WT-28) | Their next page, whether they reload or Blazor reloads it, is the gateway's "Your documents were closed" page: the reader stopped (or stopped answering and was ended), open documents closed, unsaved changes lost, still signed in, upload again; Start again goes back to the same address on a fresh worker. A reload in the moment before the gateway hears of the death gets the same page, never "Your session stopped" and a second reload; the new worker logs no antiforgery token it cannot decrypt. Deliberate stops (idle, sign-out, shutdown) and signing out say nothing; the circuit, scripts and fetches never use up the message; Start again never leads off the portal | U `WorkerLostTests` (16); E `worker_lost.py` (3 runs × Chrome, Firefox, WebKit), `worker_crash.py` |
| G-19 | Appearance settings outlast the session, in the person's own browser (W-10, D-247) | Theme, size and the rest of patch 44's appearance keys are read back in a later session from the same browser; each key is scoped by a hash of the account, so two people on one browser keep their own; nothing kept when no one is signed in or a value is over 1,024 characters; a browser that is gone or refuses gives the defaults | U `AppearanceStorageTests` (10) |
| G-20 | The portal reads files in an engine (W-13, D-247) | The engine program ships with the portal; its host has the portal's profile (768 MB heap, 1 GB cap, start with the first document); no engine before a document, the document read in one | U `PortalEngineTests` (3); E the whole set on the engine build |
| G-21 | The phone browser's Back closes Find first (WT-38, D-249) | Find open on the phone layout: Back closes Find and the document and address stay; the next Back goes on; with nothing open Back isn't held | U `PortalLifecycleTests` (5); E `phone_back.py` (four engines) |
| G-22 | A private deploy signs in only the accounts it names (D-205 (5)) | With `Sangam:AllowedSubjects` set, anyone else is turned away at the callback with a plain line and no sign-in; the named account gets in; empty leaves the portal open | U `SangamSignInTests` (3) |

## 4. Load and concurrency

| ID | Check | Must happen | Coverage |
|---|---|---|---|
| L-1 | N people at once (3, 10, 15 here; up to `MaxWorkers` on staging) | All succeed; step times recorded; memory per worker ≈ 175 MB + documents | E `load.py` |
| L-2 | Same person, many requests at once | Exactly one worker starts | U `Many_requests_at_once…` |
| L-3 | `MaxWorkers` reached | Newcomers see "The portal is busy"; people already in are unaffected | U |
| L-4 | Worker crash under load | Only that person is affected; their next request gets a fresh worker; files cleaned | U (crash); M (kill a worker during `load.py`) |
| L-5 | Everyone leaves | All workers stop within `IdleStop` + check interval of the session's end or the last browser leaving (WT-25: a connection kept for a reconnect no longer holds a worker whose session is over); data root empty | E (`load.py` then watch `workers/`) |
| L-6 | Soak: 40 people for 2 hours | No memory growth in the gateway; worker memory returns when people leave; no file left behind | **V-1** on staging |
| L-7 | Large documents | Upload in chunks completes; rendering stays within the worker's cap; others unaffected | **V-3** on staging |
| L-8 | Restart under load (planned, with the banner) | Banner shown in advance; restart ends sessions cleanly; people sign in again | M (runbook §9) |
| L-9 | Memory back after heavy closes, many people (sixteenth to eighteenth patches, MinGap) | Each worker gives its memory back within about 10 s of a heavy close; the relief runs in that person's worker only, so the gateway and other people aren't paused; at most once per 30 s per worker | E (Web chat, 9-10 Nov: 4 people, a 5000x5000-pixel PDF, 3.5 GB → 0.87 GB in 10 s, at most 0.7 core busy, gateway 0.1 core); V (staging: 10 people on the 16 GB VM) |

## 5. Browser matrix

| Browser | Engine run here | Status | Browser-specific behaviour to check |
|---|---|---|---|
| Chrome (desktop) | Chrome stable | F-3, F-6, F-9, F-13, F-14, F-16, S-11 pass | Print dialog over a hidden frame |
| Edge (desktop) | Same engine as Chrome | **M** | As Chrome; check Edge's own PDF viewer prints |
| Firefox (desktop) | Playwright Firefox with its PDF viewer on (as shipped) | F-3, F-6, F-9, F-13, F-14, S-11 pass | Print through pdf.js; a person who set PDFs to "save" gets the link after 20 s |
| Safari (macOS) | Playwright WebKit | F-3, F-6, F-9 (link to own tab), F-13, F-14, S-11 pass | Popup rules (the link is the person's click); clipboard image permission; ⌘ labels; **M on a real Mac** |
| Safari (iPhone/iPad) | — | **M** | Upload from Files/Photos; print via the share sheet in the PDF tab; phone/tablet layout; touch |
| Chrome (Android) | — | **M** | Upload from device; print; phone layout |
| A browser with no PDF viewer | Playwright Chromium | F-9 passes (link after 20 s) | — |

Run the engines here: `python3 tests/web-e2e/flows.py <base> <pdf> <out> <log> --browser chrome|firefox|webkit|chromium` (same flag on `sangam_signin.py` and `expiry.py`).

### 5a. Manual browser runs (the Web Test chat, on real devices)

Every run uses the same sequence, against the local gateway with real Sangam (or staging once it exists). Note the browser and OS versions, and put a ✓, or a description of what went wrong, against each step.

| # | Step | Expect |
|---|---|---|
| 1 | Open the portal | 12a sign-in page; "Terms of use" opens `/terms` in a new tab and the switch reaches Privacy, Cookies, Third-party notices |
| 2 | Continue with Sangam, sign in | Back in the Reader; name and Sangam ID in the account menu |
| 3 | Drag a PDF from the desktop onto Home, then onto the Reader | "Not allowed" cursor; nothing opens; the browser stays on Chuvadi |
| 4 | Upload (left bar) one PDF, one DOCX, one XLSX | Each opens; a file renamed to the wrong extension is refused |
| 5 | Page, zoom, find a word | As on the desktop |
| 6 | Add a highlight and a note; Save as new PDF | A download; it opens in the OS viewer with the marks |
| 7 | Print the current page, then pages 2–3 | Chrome, Edge, Firefox: the browser's print dialog shows only those pages. Safari: "Open the PDF to print" → PDF tab → print from there |
| 8 | Print a no-print PDF | The print card refuses |
| 9 | Merge two PDFs | `merged.pdf` downloads |
| 10 | Copy text; copy a page image | The clipboard has them (image: the browser may ask permission) |
| 11 | Open a second tab of the portal; sign out from the first | Both tabs end on the signed-out page |
| 12 | Sign in, leave the tab untouched (with a short idle limit on the test server) | Warning, "I'm still here" works; later the session ends on the signed-out page |

Per browser, on top of the sequence:

| Run | Device | Also check |
|---|---|---|
| M-1 Edge | Windows 11, current Edge | Edge's own PDF viewer prints the right pages; Ctrl labels; the downloads bar |
| M-2 Safari on Mac | macOS 15 or later, current Safari | ⌘ labels and shortcuts (⌘P, ⌘F); the print link opens a PDF tab and ⌘P prints it; image copy asks permission; the 12a page in light and dark |
| M-3 Safari on iPhone and iPad | iOS/iPadOS 18 or later | Upload from Files and from Photos; phone layout on iPhone, tablet layout on iPad (both orientations); print via the PDF tab's share sheet; downloads land in Files; touch selection and marks; no page zoom on double-tap |
| M-4 Chrome on Android | Android 14 or later, current Chrome | Upload from the device and from Drive; phone layout; print via the PDF tab; downloads; the back button doesn't lose the session |

### 5b. Staging-VM runs (before go-live; the VM sized as production, runbook §2)

| ID | Run | How | Pass when |
|---|---|---|---|
| V-1 | **Two-hour soak** | From a separate machine with the Development sign-in **on the staging VM only**: `load.py` with 40 people, repeated back to back for 2 hours (`for i in $(seq 1 30); do python3 load.py … 40; done`). Every 5 min, sample: gateway RSS, number of workers, total worker RSS, `du -s /srv/chuvadi/data`, open file handles of the gateway (`ls /proc/<pid>/fd | wc -l`) | No failures; gateway RSS and handles flat (±10 %) after the first round; workers return to 0 and `data/workers` empties within ~6 min of each round; no errors in `journalctl` |
| V-2 | **Real Let's Encrypt** | Runbook §8.3: staging directory first, then production. Then force a renewal by setting `Portal__Tls__Acme__RenewBeforeDays=89` and restarting; watch `journalctl` | Staging certificate issued and served; production certificate trusted by the browsers in §5a; the forced renewal installs a new certificate with no restart and no dropped connections; a failed renewal (DNS pointed away briefly) keeps the old certificate and retries |
| V-3 | **Large documents** | Upload, read, mark, save, print and merge: a 300-page scanned PDF (~150 MB), a PDF at the 200 MB upload limit, one just over it, a 500-page text PDF, a 50 MB DOCX, an XLSX with 100,000 rows. Run two people at once doing this, and one person doing it while 20 others run `load.py` | Within-limit files work; over-limit refused with the size message; no worker exceeds its `MemoryLimitMB` without a clean refusal; the other people's timings stay within 2× of the V-1 medians |
| V-4 | Hostile documents (S-18) | A fuzz corpus of malformed PDFs, zip bombs as DOCX/XLSX, deeply nested objects | Only that person's worker is affected (refusal, or a worker restart); the gateway and others continue |
| V-5 | Logs (S-16) | After V-1 to V-4, read `journalctl -u chuvadi-portal` | No document text, tokens, passwords, cookies or Sangam ids in the logs |
| V-6 | Restart with the banner (L-8, F-20) | Runbook §9 during a V-1 round | Banner in every tab ahead of time; the restart ends sessions cleanly; people sign in again |
| V-7 | Drafts before go-live | `curl -s https://<domain>/terms /privacy` | **No "DRAFT" line**: the legal texts are the counsel-reviewed versions (the drafts say not to publish) |

## 6. Deployment checks

Runbook §8 on the VM, in order. They cover the start-up refusal, `/healthz`, Let's Encrypt staging and then production, the redirects and headers, a real sign-in and print, sign-out with the folder wiped, back-channel, expiry and the restart banner.

## 7. Run log

**7 Nov 2026, this sandbox: 2 cores, 8 GB, Ubuntu 24.04, .NET 10.0.14.**

| Run | Result |
|---|---|
| Shared solution build (`-warnaserror`) and tests | 0 warnings; Reader 171, Hosting 33, Mobile UI 11, Web UI 19 passed |
| Web tests | 140/140 |
| `flows.py` through the gateway | Chrome 6/6, Firefox 6/6, WebKit 6/6, Chromium (no PDF viewer) 6/6 |
| `sangam_signin.py` through the gateway, real local Sangam | Chrome, Firefox, WebKit: all checks pass (back-channel 0–4 s) |
| `expiry.py` (40 s idle, 25 s warning) | Chrome, Firefox, WebKit: 8/8 each, files gone |
| `load.py` 10 people | 10/10; ready 3.7 s, upload+render 6.1 s, print 4.0 s (medians); ~176 MB per worker |
| Production rehearsal (6–7 Nov) | D-28 refusal, 307 redirect, headers, `__Host-chvd` Secure, sign-in and sign-out pass; back-channel not testable (self-signed certificate) |

Found and fixed while running this plan:
- Print in Safari: a tab opened by the page was blocked, so the portal now offers a link.
- A browser that downloads PDFs waited 60 s and then failed; it now gets the link after 20 s.
- The print message now says which of the two happened.

**7 Nov, morning (on `platform/foundation` @ `e5802e6`, fourth combined patch):**
- Shared solution `-warnaserror`, 0 warnings; tests Reader 171, Hosting 48, Mobile UI 15, Web UI 31.
- Web 140/140.
- `flows.py` including the D-89 drop check: Chrome, Firefox, WebKit and Chromium 7/7. The control check confirms a page without the portal script doesn't cancel the drop.
- Legal pages in Chrome: `/terms`, `/privacy`, cookies and notices; the switch moves between the four addresses; DRAFT shown; no page errors.
- Real-Sangam e2e through the gateway: pass (back-channel 1.3 s).

**7 Nov, mid-morning (on `platform/foundation` @ `4819d66`, IDroppedFiles seam):**
- Shared solution `-warnaserror`, 0 warnings; tests Reader 171, Hosting 48, Mobile UI 15, Web UI 31.
- Web 142/142 (new: `DroppedFilesTests`).
- `flows.py` with the D-89 A drop checks, gateway mode: Chrome, Firefox, WebKit and Chromium 9/9.

**8 Nov, evening (on `platform/foundation` @ `63f37b1`; fixes for WT-01, 07, 08, 11, 12, 13 and O-1, O-2):**
- Shared solution `-warnaserror`, 0 warnings, and its tests; Web tests (new: relayed CSP, circuit origin, bidi names, Sangam timeouts and probe).
- `flows.py` in gateway mode: Chrome, Firefox, WebKit and Chromium 9/9, no 403s in the server log.
- `load.py` (3 people, own browser each): 3/3, times in ms from draws.
- `check-package.sh` on a fresh publish: pass (and fails on the old package).

**9 Nov, early (on `platform/foundation` @ `f1e4126`; WT-14, WT-15):**
- Web 156/156 (new: http Sangam refused in Production, https starts).
- `sangam_signin.py` in WebKit against a local Sangam: 5 runs, 13/13 each (WT-14 fix: waits for the signed-out page, not network idle).

**9 Nov, morning (on `platform/foundation` @ `1016987`; WT-16, D-137):**
- Shared solution `-warnaserror`, 0 warnings, and its tests; Web tests (new: `ZipSaveTests`).
- `flows.py` 10/10 in Chrome, Firefox, WebKit and Chromium: split to folder gives one `sample.zip` of all 33 pages.
- `office_limits.py` 6/6 in all four engines (Firefox 4 runs clean).
- `check-package.sh`: pass.

**10 Nov, morning (on `platform/foundation` @ `f88f9ef` plus Web portal UI `ce805d1`):**
- Shared solution 0 warnings and its tests (Reader 233, Hosting 77, Mobile UI 16, Web UI 41); Web 166/166.
- `flows.py` 10/10 in Chrome, Firefox, WebKit and Chromium; `office_limits.py` 6/6 in Chrome and WebKit.
- L-9 heavy closes: 1 person 1021 → 224 MB; 4 people 3572 → 867 MB within 10 s.

**10 Nov, mid-morning (Foundation `c7712d0` merged; D-158 endpoint):**
- Shared solution 0 warnings and its tests (Reader 247, Hosting 81, Mobile UI 16, Web UI 41); Web 171/171.
- `page_images.py` 6/6 and `flows.py` 10/10 in Chrome, Firefox, WebKit and Chromium, gateway mode.

**10 Nov, evening (WT-20, WT-21):**
- Web 172/172; shared solution 0 warnings and its tests.
- `page_images.py` 7/7 and `flows.py` 10/10 in Chrome, Firefox, WebKit and Chromium; `expiry.py` 10/10 in Chrome, Firefox and WebKit (short limits).

**11 Nov, early (Foundation `742a5da` merged; D-174, RemoveOwner):**
- Shared solution 0 warnings and its tests (Reader 305 with 3 skipped by the Foundation, Hosting 91, Mobile UI 16, Web UI 41); Web 178/178; package check.
- `reload.py` 11/11 in Chrome, Firefox, WebKit and Chromium; `expiry.py` 12/12 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.
- `flows.py` 10/10, `page_images.py` 7/7 and `office_limits.py` 6/6 in all four engines; `load.py` 3/3.

**11 Nov, morning (Foundation `07ed3ca`, patch 26, merged):**
- Shared solution 0 warnings and its tests (Reader 374 with 6 skipped by the Foundation, Hosting 91, Mobile UI 16, Web UI 41); Web 178/178; package check.
- `flows.py` 10/10, `page_images.py` 7/7, `reload.py` 11/11 and `office_limits.py` 6/6 in Chrome, Firefox, WebKit and Chromium; `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; `load.py` 3/3.

**15 Nov, night (D-181 leave guard, on `21ac80d`):**
- Shared solution 0 warnings and its tests; Web 180/180; package check.
- `leave_guard.py` 7/7 in Chrome, WebKit and Chromium, 6/6 in Firefox; `flows.py` 10/10, `reload.py` 11/11 and `page_images.py` 7/7 in all four engines; `expiry.py` 12/12 in Chrome, Firefox and WebKit.

**16 Nov, early (Foundation `57a63c5`, patch 27, merged; pinned SDK 10.0.403):**
- Shared solution 0 warnings and its tests (Reader 374 with 6 skipped by the Foundation, Hosting 97, Mobile UI 16, Web UI 41); Web 181/181; package check.
- `mark_zoom.py` 4/4 (within 1 px at three zooms), `flows.py` 10/10, `reload.py` 11/11, `page_images.py` 7/7, `office_limits.py` 6/6 and `leave_guard.py` (7/7; Firefox 6/6) in Chrome, Firefox, WebKit and Chromium.
- `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; `load.py` 3/3.

**16 Nov, before dawn (Foundation `87f95c0`, patch 28, merged):**
- Shared solution 0 warnings and its tests (Reader 382 with 6 skipped by the Foundation, Hosting 100, Mobile UI 16, Web UI 41); Web 181/181; package check.
- `mark_zoom.py` 9/9 (three rectangles and three redact boxes within 1 px; Sign with certificate greyed out with its reason), `flows.py` 10/10, `reload.py` 11/11, `page_images.py` 7/7, `office_limits.py` 6/6 and `leave_guard.py` (7/7; Firefox 6/6) in Chrome, Firefox, WebKit and Chromium. (`reload.py` in Firefox: see BUILD-LOG step 38.)
- `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; `load.py` 3/3.

**16 Nov, afternoon (Foundation `71754e1`, patch 29, merged; close card):**
- Shared solution 0 warnings and its tests (Reader 434 with 6 skipped by the Foundation, Hosting 102, Mobile UI 16, Web UI 41); Web 182/182; package check.
- `close_card.py` 14/14, `mark_zoom.py` 9/9, `flows.py` 10/10, `reload.py` 11/11, `page_images.py` 7/7, `office_limits.py` 6/6 and `leave_guard.py` (7/7; Firefox 6/6) in Chrome, Firefox, WebKit and Chromium.
- `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; `load.py` 3/3.
- Not run by a portal browser script: Excel resize, the sheet pager and the WT-18 wording for an oversized workbook (the Foundation's own tests and proofs cover them; Web Test's sign-off pass looks at WT-18).

**16 Nov, night (Foundation `4b704c8`, patch 30, merged; WT-24 and WT-25):**
- Shared solution 0 warnings and its tests (Reader 438 with 6 skipped by the Foundation, Hosting 102, Mobile UI 16, Web UI 41); Web 190/190; package check.
- WT-24: Web Test's `expiry_stall.py` on ten fresh short-limit portals (Chromium): the session ended at 38 s every time; no "pass failed", "didn't answer" or "took longer" line in the gateway log. It is a race (Web Test saw 2 in 9, then 0 in 20 without a fix), so ten clean runs are not the proof; the proof is the tests that force the race (G-13).
- WT-25: `gone_browser.py` 4/4: browser closed with the tab open in Chrome, Firefox and WebKit, killed in Chromium and Firefox: files gone 39–41 s after the browser left, worker and folder 41–43 s (before: about 100 s). `comeback.py` 5/5 in Chrome and WebKit with the tighter 65 s allowance.
- `close_card.py` 14/14, `mark_zoom.py` 9/9, `flows.py` 10/10, `reload.py` 11/11, `page_images.py` 7/7, `office_limits.py` 6/6 and `leave_guard.py` (7/7; Firefox 6/6) in Chrome, Firefox, WebKit and Chromium.
- `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `load.py` 3/3.

**16–17 Nov, night (Foundation `b895750`, patch 31, merged; the encoding picker):**
- Shared solution 0 warnings and its tests (Reader 438 with 6 skipped by the Foundation, Hosting 102, Mobile UI 16, Web UI 41); Web 191/191; package check.
- `encoding_picker.py` 12/12, `close_card.py` 14/14, `mark_zoom.py` 9/9, `flows.py` 10/10, `reload.py` 11/11, `page_images.py` 7/7, `office_limits.py` 6/6 and `leave_guard.py` (7/7; Firefox 6/6) in Chrome, Firefox, WebKit and Chromium.
- `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; `gone_browser.py` 4/4 (closed: Chrome, Firefox, WebKit; killed: Chromium, Firefox); Web Test's `expiry_stall.py` three times: ended at 38 s; `load.py` 3/3 (six runs; see BUILD-LOG step 41 on the tool's own close).

**17 Nov (still Foundation `b895750`, patch 31; WT-26, WT-27, the advisory's crash check):**
- Shared solution 0 warnings and its tests (Reader 438 with 6 skipped by the Foundation, Hosting 102, Mobile UI 16, Web UI 41); Web 195/195; package check.
- Each engine on a fresh portal: `early_drop.py` 5/5, `encoding_picker.py` 15/15 (with the UTF-16 uploads), `flows.py` 10/10, `close_card.py` 14/14, `mark_zoom.py` 9/9, `reload.py` 11/11, `page_images.py` 7/7, `office_limits.py` 6/6 and `leave_guard.py` (7/7; Firefox 6/6) in Chrome, Firefox, WebKit and Chromium.
- `worker_crash.py` 11/11 in Chrome, Firefox and WebKit; `gone_browser.py` 4/4 (closed: Chrome, Firefox, WebKit; killed: Chromium, Firefox); `expiry.py` 12/12 and `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit; `comeback.py` 5/5 in Chrome and WebKit; Web Test's `expiry_stall.py` three times: ended at 38 s; `load.py` 3/3.

**18 Nov (Foundation `149f4fc`, patch 32, merged; D-194 Save as only and the card on Sign out; Single mode refused):**
- Shared solution 0 warnings and its tests (Reader 446 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 207/207; package check.
- First run: all green in four engines except `close_card.py` in Firefox (a leaving-page message, now filtered) and `flows.py` in Chromium (a real fault in the WT-27 fallback, fixed: BUILD-LOG step 43). After the fixes: `early_drop.py` 5/5, `flows.py` 11/11, `close_card.py` 19/19 (with Sign out) in Chrome, Firefox, WebKit and Chromium.
- In the first run, green: `encoding_picker.py`, `mark_zoom.py`, `reload.py`, `page_images.py`, `office_limits.py`, `leave_guard.py` (4 engines); `worker_crash.py`, `expiry.py`, `sangam_signin.py` (3 engines); `gone_browser.py` 5 runs; `comeback.py` (2 engines); `expiry_stall.py` 3 runs; `load.py` 3/3.

**18 Nov, later (Foundation `9e00fdf`, patch 33, merged):**
- Shared solution 0 warnings and its tests (Reader 448 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 207/207; package check.
- The whole browser set green in Chrome, Firefox, WebKit and Chromium, with `flows.py` 12/12 once it answers the new page-operation card (D-198); `mark_zoom.py` checks redaction held back. `worker_crash.py`, `expiry.py`, `sangam_signin.py` 18/18 (3 engines); `gone_browser.py` 5 runs; `comeback.py` (2 engines); `expiry_stall.py` 3 runs; `load.py` 3/3.

**18 Nov, night (Foundation `5e63202`, patch 34, merged):**
- Shared solution 0 warnings and its tests (Reader 449 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 210/210; package check.
- First run: all green in four engines except `close_card.py` in Chrome and WebKit (Sign out after the card was interrupted by the Ui's move Home: a real fault, fixed, BUILD-LOG step 46) and `encoding_picker.py` in Firefox (leaving-page message, now filtered). After the fixes: `close_card.py` 19/19 three times in each of Chrome, Firefox, WebKit and Chromium; `encoding_picker.py` 15/15 in Firefox.
- `worker_crash.py`, `expiry.py`, `sangam_signin.py` 18/18 (3 engines); `gone_browser.py` 5 runs; `comeback.py` (2 engines); `expiry_stall.py` 3 runs; `load.py` 3/3.

**24 Nov (still Foundation `5e63202`, patch 34; WT-31):**
- Shared solution 0 warnings and its tests (Reader 449 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 211/211; package check.
- The whole browser set green in Chrome, Firefox, WebKit and Chromium; `close_card.py` 19/19 ten times running in WebKit; Web Test's `signout_reach.py` in WebKit 8/8 after Save as and 8/8 after Discard; `worker_crash.py`, `expiry.py`, `sangam_signin.py` 18/18 (3 engines); `gone_browser.py` 5 runs; `comeback.py` (2 engines); `expiry_stall.py` 3 runs; `load.py` 3/3.

**30 Nov (Foundation `de1322f`, patch 35 with D-223; Reader main `4ffd755`):**
- Shared solution 0 warnings and its tests (Reader 489 with 6 skipped by the Foundation, Hosting 103, Mobile UI 16, Web UI 41); Web 211/211; package check.
- The whole browser set green in Chrome, Firefox, WebKit and Chromium; `worker_crash.py`, `expiry.py`, `sangam_signin.py` 18/18 (3 engines); `gone_browser.py` 5 runs; `comeback.py` (2 engines); `expiry_stall.py` 3 runs; `load.py` 3/3. D-206's card is not in this patch (BUILD-LOG step 48).
- **1 Dec: D-206 (WT-30), Web UI's `0365031` taken directly, plus the two sign-out fixes (BUILD-LOG step 49).** Whole solution built with `-warnaserror` (0 warnings); all tests pass (Web 211, Reader 489 + 6 skipped, Hosting 103, WebUi 46, MobileUi 16). The whole browser set green in Chrome, Firefox, WebKit and Chromium, with the new `arrange_signout.py` 12/12 in each; `expiry.py`, `worker_crash.py` (3 engines), `comeback.py` (2), `gone_browser.py` 5 runs and `load.py` 3/3 green; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit. `arrange_signout.py` repeated after the fixes: 8 of 8 clean (four of them WebKit); before them about 1 run in 10 cut off the sign-out load.
- **1 Dec: patch 36 (PR 30, Reader main `666d28f`) on the portal (BUILD-LOG step 50).** Whole solution 0 warnings; all tests pass (Reader 491 + 10 skipped, Hosting 103, WebUi 51, MobileUi 16, Web 211). The whole browser set green in Chrome, Firefox, WebKit and Chromium (`arrange_signout.py` 12/12 in each); `expiry.py`, `worker_crash.py` (3 engines), `comeback.py` (2), `gone_browser.py` 5 runs, `load.py` 3/3. `sangam_signin.py` 18/18 in Chrome and WebKit; in Firefox 5 of 7 runs 18/18, and twice a page took longer than the script's 30 s to load (once the second tab's `/library`, once Sangam's end-session); no check failed, and the next four runs were clean. Seen in this build and in the one before step 49 alike: "Navigation failed when changing the location to /" when an ended tab's move Home is cut off as the tab leaves (log noise, about 2 per 3 runs).
- **1 Dec: patch 37 (PR 31, Reader main `e2c5f7d`), WT-34 and D-230 on the portal (BUILD-LOG step 51).** Whole solution 0 warnings; all tests pass (Reader 497 + 10 skipped, Hosting 103, WebUi 51, MobileUi 16, Web 217). The whole browser set green in Chrome, Firefox, WebKit and Chromium (`arrange_signout.py` 16/16 in each), `expiry.py`, `worker_crash.py`, `comeback.py`, `gone_browser.py`, `load.py` 3/3. `sangam_signin.py` 18/18 in Chrome and WebKit; Firefox stopped once at the second tab (the tab never started loading: step 51), then with `goto_new_tab` 8 of 8 Firefox runs 18/18, plus Chrome and WebKit again.
- **3 Dec: patch 38 (PR 32, Reader main `6ca4c94`, engine step 1) on the portal (BUILD-LOG step 52).** Whole solution 0 warnings; Reader 504 + 10 skipped, WebUi 51, MobileUi 16, Web 218 pass; Hosting 111 pass except one desktop single-instance test, which failed in 2 of 15 runs under load (step 52). The whole browser set green in Chrome, Firefox, WebKit and Chromium (`arrange_signout.py` 16/16 in each), `expiry.py`, `worker_crash.py`, `comeback.py`, `gone_browser.py`, `load.py` 3/3; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit (`goto_new_tab` not needed).
- **3 Dec: W-2 and WT-28 (BUILD-LOG step 53).** Whole solution 0 warnings; all tests pass (Reader 504 + 10 skipped, Hosting 111, WebUi 51, MobileUi 16, Web 234). The whole browser set green in Chrome, Firefox, WebKit and Chromium, with `worker_crash.py` 12/12 and the new `worker_lost.py` 7/7 in each of Chrome, Firefox and WebKit; `sangam_signin.py` 18/18 in all three. Before the full run, `worker_lost.py` 18 runs clean (12 Firefox) after the race fix.
- **3 Dec, 07:00–08:30 IST: W-2's words (BUILD-LOG step 54).** Whole solution 0 warnings; all tests pass (Reader 504 + 10 skipped, Hosting 111, WebUi 51, MobileUi 16, Web 234). Browser set: `worker_crash.py` 12/12 and `worker_lost.py` 7/7 in Chrome, Firefox and WebKit with the new words, `sangam_signin.py` 18/18 in all three. The set ran on a machine restarted 15 minutes before and four checks failed on time: `mark_zoom.py` WebKit (a drag cut short), `close_card.py` Firefox (one tab not yet closed), `reload.py` WebKit and Chrome (a page took over 60 s to draw). Each run again on its own: `mark_zoom.py` 8/8 twice, `close_card.py` 19/19 twice, `reload.py` 11/11 three times in each engine.
- **4 Dec: patches 39 to 42 (Reader main `c3d8452`, BUILD-LOG step 56).** Whole solution 0 warnings; all tests pass (Reader 537 + 10 skipped, Hosting 170, WebUi 56, MobileUi 16, Web 235). The whole browser set green in Chrome, Firefox, WebKit and Chromium except `flows.py`'s D-198 check, which expected the question for every page operation; AT-45 (patch 42) asks only when a file would lose something, and the sample is plain. The check now has two sides, plain files go straight on and a bookmarked file is asked about by name with Continue going on (`pdfs.bookmarked_pdf`): 13/13 in all four engines. `reload.py` WebKit timed out in the set (a page over 60 s to draw), as on 3 Dec; alone 11/11 twice (five times in all). To watch: it has now failed in the set twice running. `worker_crash.py` 12/12 and `worker_lost.py` 7/7 in Chrome, Firefox and WebKit; `sangam_signin.py` 18/18 in all three.
- **4 Dec: patch 43 (Reader main `38c40fe`, BUILD-LOG step 57).** Whole solution 0 warnings; all tests pass (Reader 538 + 10 skipped, Hosting 178, WebUi 56, MobileUi 16, Web 235). The whole browser set green in Chrome, Firefox, WebKit and Chromium, `reload.py` WebKit included this time (11/11 in the set); `worker_crash.py` 12/12 and `worker_lost.py` 7/7 in Chrome, Firefox and WebKit; `sangam_signin.py` 18/18 in all three.
- **14 Dec: patch 44 (Reader main `5b1efb8`, BUILD-LOG step 58).** Whole solution 0 warnings; all tests pass (Reader 538 + 10 skipped, Hosting 200, WebUi 61, MobileUi 16, Web 254). The whole browser set green in Chrome, Firefox, WebKit and Chromium (62/62 runs), `phone_back.py` (WT-38) 4/4 in all four, the load run 3/3 and the package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.
- **14 Dec: patches 44 and 45 (Reader main `172d177`, BUILD-LOG step 58).** Whole solution 0 warnings; all tests pass (Reader 545 + 10 skipped, Hosting 206, WebUi 61, MobileUi 16, Web 254); one shared test (`MemoryAfterCloseTests…next_page_starts`) failed once under the browser set's load and passed three times alone. The whole browser set green in all four engines except `reload.py` WebKit, which timed out at its first page in the set again and passed 11/11 twice alone: the third set run in which it has done so (3, 4 and 14 Dec), always in WebKit, always at the first page under load. Its first-page wait is now 120 s (was 60 s); a page that never comes still fails. The load run 3/3, the package check; `sangam_signin.py` 18/18 in all three.
- **14 Dec: W-1 (`3f9b039a`, BUILD-LOG step 59).** Whole solution 0 warnings; all tests pass (Reader 546 + 10 skipped, Hosting 206, WebUi 61, MobileUi 16, Web 263, `CgroupTreeTests` 8 among them). The whole browser set green in all four engines, `reload.py` WebKit 11/11 in the set; load 3/3, package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit. cgroup v1 here: the portal logged "Memory groups: off" and ran on heap caps, as designed; enforcement waits for W-5 on the real host.
- **14 Dec: patch 46 (Reader main `52ad1de`, BUILD-LOG step 60).** Whole solution 0 warnings; all tests pass (Reader 546 + 10 skipped, Hosting 206, WebUi 61, MobileUi 16, Web 264). The whole browser set green in all four engines, `reload.py` WebKit 11/11 in the set; load 3/3, package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.
- **15 Dec: patch 47 (Reader main `263d085`, BUILD-LOG step 61).** Whole solution 0 warnings; all tests pass (Reader 546 + 10 skipped, Hosting 220, WebUi 61, MobileUi 16, Web 264). The whole browser set green in all four engines; load, package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.
- **21 Dec: W-3, W-4, W-6 (BUILD-LOG step 62; on patch 47).** Whole solution 0 warnings; all tests pass (Reader 546 + 10 skipped, Hosting 220, WebUi 61, MobileUi 16, Web 293: `CrashLedgerTests` 17, `CrashLedgerGatewayTests` 4 with real workers, the cap's 8). The whole browser set green in all four engines; load, package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit. (The 15 Dec run of this gate was cut off by the usage stop and not counted.)
- **22 Dec: patch 48 (Reader main `a14b137`, BUILD-LOG step 63).** Whole solution 0 warnings; all tests pass (Reader 547 + 10 skipped, Hosting 224, WebUi 61, MobileUi 16, Web 293). The whole browser set green in all four engines; load, package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.
- **23 Dec: WT-41 (D-260, BUILD-LOG step 64; on patch 48).** Whole solution 0 warnings; all tests pass (Reader 547 + 10 skipped, Hosting 224, WebUi 61, MobileUi 16, Web 293). The whole browser set green in all four engines; load, package check; `sangam_signin.py` 18/18 in Chrome, Firefox and WebKit.

## 8. Known gaps
- **Held back until the patched libraries (D-198, patch 33):** redaction, signature verdicts, Excel conditional colours; page operations ask first. The portal shows the shared Ui's own wording. Phase 2 is gated on the patched libraries.
- **UTF-16 text without a byte-order mark cannot be uploaded** (decided, D-197). With the mark it can (WT-26). Without it the file cannot be told from a binary by rule, so it is refused with a message that says how to save it. Some programs write UTF-16 without the mark.
- **Security advisory, 17 Nov:** the gaps found (no time limit on PDF open and drawing; the worker memory cap is on the managed heap only; Single mode has no isolation; a crashed worker is silent for the person) are in `docs/web/SECURITY-ADVISORY-WEB.md`, with the coordinator.
- **Excel column and row sizes set by dragging are lost on a page reload on the portal** (accepted for Phase 1, coordinator 16 Nov). They are display only (D-190) and kept with the tab in memory: they survive sheet changes and tab switches, but a reload brings the tab back (D-174) at the file's own sizes. Nothing in the file is lost.
- **Browser tests must sign out when they finish** (`sign_out` in `tests/web-e2e/pdfs.py`; in Development `/signout` now ends the person's session). A session keeps its worker until it ends (D-174). On 16 Nov, twenty runs that never signed out left 40 workers alive, the pool's cap, holding 6.5 GB on an 8 GB machine (about 162 MB each), and a load run's page turn timed out. With sign-out, 4 to 7 workers stay.
- **Browser tests need a person of their own per run** (`sign_in_as` in `tests/web-e2e/pdfs.py`). A signed-in session now keeps its tabs (D-174), so a fixed test name starts each run with the last run's documents open, tabs pile up, and that person's worker stays for the whole session. The first re-run after patch 26 showed it as three one-off failures; with a person per run everything passed.
- **Browser tests and the Development sign-in:** name the person with the `chvd-dev-user` cookie, not only the `X-Dev-User` header. A closing page's "disconnect" call is a beacon: it carries cookies (as the real sign-in does) but not a test tool's extra headers, so with the header alone it reaches the default person's worker and the old connection lingers for 3 minutes. That made WT-22's leak look larger in Development than it is with the real cookie.
- The legal texts are drafts and say not to publish until counsel has reviewed them: V-7 blocks go-live until the DRAFT lines are gone.
- F-23 (a Privacy link on 12a) waits for a decision. A real drag from the desktop (F-21, F-22) can only be run by hand: browser automation can't carry an OS file drag.
- Manual runs M-1 to M-4 (§5a) need real devices; staging runs V-1 to V-7 (§5b) need the VM, which comes last by Arun's decision. G-12 needs a Sangam test person in two organisations.
