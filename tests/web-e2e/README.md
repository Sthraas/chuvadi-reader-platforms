# Web portal browser tests (test tool only)

These drive a running portal with Playwright and the machine's Chrome. They are test tooling only and never shipped. Install with `pip install playwright`; it uses the installed Google Chrome (channel "chrome").

Each script works against both modes:
- **single**: the default, one process;
- **gateway**: `Portal__Mode=Gateway`, with per-person worker processes (D-24), as in production.

Each exits 0 when every check passes. Every script takes `--browser chrome|chromium|firefox|webkit`. The default is the machine's Chrome. Firefox runs with its own PDF viewer on, as it ships. WebKit is Safari's engine. Playwright's Chromium has no PDF viewer, so it stands in for "PDFs set to download". Install the extra engines with `python3 -m playwright install firefox webkit`.

```
cd src/ChuvadiReader.Web
env ASPNETCORE_ENVIRONMENT=Development ASPNETCORE_URLS=http://127.0.0.1:5090 Portal__Mode=Gateway \
    "Logging__LogLevel__Microsoft.AspNetCore=Information" dotnet run > /tmp/portal.log 2>&1 &   # request log = print witness
```

| Script | Needs | Covers |
|---|---|---|
| `flows.py <base> <some.pdf> <out> <server log>` | Development sign-in | Open a PDF through the browser's file chooser. Split every page to a folder and receive one .zip (D-129). Print the current page (browser print of a PDF; `print()` is recorded, because headless Chrome has no print dialog). Merge two PDFs and receive the download. No console errors. |
| `sangam_signin.py <base> <sangam> <out> [--insecure]` | A Sangam run locally (see `docs/web/README.md`) | Register and sign in. The person's name and the account menu show. Cookie flags (`__Host-chvd` and Secure on https). Sign-out ends every tab. Sign in again. Signing out on Sangam ends the tab (back-channel). `--insecure` accepts a self-signed certificate, for rehearsing the production setup. |
| `expiry.py <base> <some.pdf> <out> [--data-root <dir>]` | Short limits: `Portal__IdleTimeout=00:00:40 Portal__ExpiryWarning=00:00:25 Portal__ExpiryCheckInterval=00:00:02` | D-30. The idle warning shows. "I'm still here" takes it down. The warning hands over both open documents as one zip. The ended session's page image is freed at once (WT-21). The session ends on the signed-out page, and the person's files are gone. |
| `load.py <base> <some.pdf> <out> <people> [--browsers N] [--server-dir <publish folder>]` | Development sign-in, gateway mode; a PDF of 8 pages or more | That many people at once, each with their own worker and (by default) their own browser process: open, upload, render, page, print. Each step timed in ms until the page is drawn, no fixed waits (WT-13). Reports step times, failures and the peak memory of the gateway and workers. |
| `check-package.sh <publish folder>` | A `dotnet publish` output | The package holds only what runs on the Linux server: no `web.config`, development settings, symbols or API docs (WT-11). CI runs it. |
| `office_limits.py <base> <out> [--browser …]` | Development sign-in | D-137: the portal keeps the strict Word limits. A normal .docx opens with its double spaces; one showing a 25 MB picture and a zip bomb (100 MB unpacked from 100 KB) are refused as "too large to open"; the portal still answers. |
| `page_images.py <base> <out> [--browser …]` | Development sign-in, gateway mode | D-158: a large-format page is drawn from `/_chvd/pages/<token>.png` (200, image/png, private, no-store); another signed-in person gets 404; someone not signed in gets 404 with no redirect (WT-20); after the tab closes the owner gets 404. |
| `reload.py <base> <some.pdf> <out> [--browser …]` | Development sign-in (by cookie), gateway mode | D-174: after a reload both tabs are back and the active one is drawn; the old connection's page image is freed; the portal's address again and a second browser tab show the same tabs; a tab closed before a reload stays closed; another person sees none. |
| `comeback.py <base> <some.pdf> <data root> [--browser …]` | Short limits (see the script) | D-174: with the browser tab closed and no sign-out, the session's worker and file stay; coming back shows the document; after expiry with no tab open, the worker and files are gone and a new session starts empty. |
| `gone_browser.py <base> <some.pdf> <data root> [--browser …] [--kill]` | Short limits (see the script) | WT-25: the browser is closed with the tab open (or killed). While the session lives its worker and file stay; the file goes when the session ends and the worker and its folder right after (within 20 s), not a minute later. |
| `worker_crash.py <base> <some.pdf> <data root> <gateway log> [--browser …] [--signal KILL]` | Gateway mode, Development sign-in | Security advisory: one person's worker is killed while it takes in and opens a file. The gateway and the other person are untouched, the files go, no dump is left, the person carries on in a fresh worker. |
| `leave_guard.py <base> <some.pdf> [--browser …]` | Development sign-in | D-181: no question with no marks; after drawing a rectangle a reload raises the browser's "Leave site?" and staying keeps the mark; after "Clear all marks" a reload goes straight through; the portal's own leave at session end is not questioned. |
| `close_card.py <base> <some.pdf> <out> [--browser …]` | Development sign-in | D-190, D-194: marks stay with their tab; closing a tab, the inactive tabs or all tabs, or signing out, with unsaved marks raises the card with Save as…, Discard and Cancel only; Cancel keeps everything (and the sign-in), Discard closes, "Save as…" downloads the PDF then closes or signs out; the browser's "Leave site?" is armed by any tab's marks and disarmed when they are saved or discarded. |
| `arrange_signout.py <base> <some.pdf> <out> [--browser …]` | Development sign-in | D-206 (WT-30): Sign out with Arrange's desks changed: the card's words and buttons (Save session…, Discard, Cancel); Cancel keeps the sign-in; Save session… downloads the session and then signs out, the sign-out load not cut off by another move; a new sign-in has no desks; the file opens in Arrange again (pages from uploaded files are skipped: known gap); Discard downloads nothing. |
| `encoding_picker.py <base> <out> [--browser …]` | Development sign-in | D-191: the encoding chosen for a text file is applied, survives a reload, and stays inside the person's session: a second person with the same file gets Automatic, and so does the same person after signing out and in. WT-26: UTF-16 LE and BE text with the byte-order mark opens; without it the refusal says what to do. |
| `early_drop.py <base> <some.pdf> [--browser …]` | Development sign-in; a fresh portal for each engine shows the slow first visit | WT-27: files dropped before the portal's connection and drop catcher exist are kept and go through the catcher once it is live (refusal message for a fake PDF, a real one opens); an image alone is not kept. |
| `mark_zoom.py <base> <some.pdf> [--browser …]` | Development sign-in | M-27: a rectangle drawn by mouse in Mark, and a redaction box drawn on the Redact page, at the opening zoom, zoomed in and zoomed out land under the drag, each edge within 4 px. D-187: "Sign with certificate" is greyed out on the portal and says why. |

Name the person with the `chvd-dev-user` cookie in new browser tests (`ctx.add_cookies`), not only the `X-Dev-User` header: a closing page's "disconnect" beacon carries cookies only.

Sign out when a script finishes (`sign_out(ctx, base)`): a signed-in session keeps its worker until it ends (D-174), so test people who never sign out pile up for 30 minutes and fill the worker pool.
