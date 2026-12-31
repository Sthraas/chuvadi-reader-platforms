# Linux Test — bugs

Found on `platform/linux` **eb65770** (later items on db28319); **Linux fixes re-verified on f3d5978 (9 Nov)**. Original build: (725c1a9 differs only in `BUILD-LOG.md`).
Sandbox: Ubuntu 24.04 x64, 2 vCPU, no GPU, Xvfb + mutter; clean-install checks in Docker `ubuntu:24.04` / `ubuntu:26.04`.
Severity: **S1** crash/data loss/security · **S2** feature broken · **S3** wrong but usable · **S4** cosmetic.
Owner: **Linux** = Linux chat · **Shared** = existing Ui/Core/Hosting code (Reader chat / Foundation; affects every platform) · **Library** = Chuvadi library ask.
Every bug gets fixed; I re-verify on the fixing commit and mark it here.

| ID | Sev | Owner | Title | Status |
|---|---|---|---|---|
| B-01 | S3 | Linux | `.deb` fails lintian: 21 errors, 373 warnings | **verified fixed f3d5978** — lintian `--pedantic` 0 tags (SC + FD); modes 0644/0755; overrides only on Microsoft binaries (note: the `spelling-error-in-binary *` and `lib*.so` globs also cover our own files — narrow them) |
| B-02 | S2 (legal) | Linux + Shared | Copyright file claims third-party OFL fonts for Sthraas; OFL texts not shipped | **verified fixed** — Linux stanzas f3d5978; `OFL.txt` next to `fonts/google/` and `lipi-sans/` e468d1a |
| B-03 | S3 (security) | Shared | `nuget.config` has no package source mapping (dependency-confusion risk) | **verified fixed e468d1a** (Foundation 8th patch) — `packageSourceMapping`: Chuvadi.\*/LiPicons.\* → local only; restore from an empty cache OK |
| B-04 | S2 | Linux | Several files on the command line / `%F` open only the first | **verified fixed f3d5978** — 3 files on the CLI → 3 tabs |
| B-05 | S2 | Linux | Single instance missing: a second launch opens a second window (Foundation contract + router already on `platform/foundation`) | **verified fixed f3d5978** — X11: 2nd launch exits 0, files arrive as tabs, one window; Wayland (mutter): hand-over 0.1 s, launcher token used via `xdg_activation_v1.activate`, no 2nd window |
| B-06 | S2 | Linux | Window drop of several files opens only the first (**confirmed live** on db28319 with a real drag) | **verified fixed f3d5978** — real 2-file drag (GTK 4 file list) → 2 tabs |
| B-07 | S2 | **shared Ui/Core** | Password-protected PDF can't be opened: no password prompt | **verified fixed e468d1a** (Foundation 8th patch) — password card; wrong → "That password doesn't open this file."; right → page; password in memory only, nothing in `/tmp` |
| B-08a | S1 | **library** | Zip-bomb `.docx` → 4.5 GB RAM, 10 min+: Chuvadi.Docs has no input limits | open — library (Chuvadi.Docs limits); app-side guard now refuses at once: "too large to open: its contents unpack to more than 1,024 MB", RSS flat ~287 MB |
| B-08b | S2 | **shared Ui/Core** | "Opening…" has no cancel and no timeout (B-08a, B-09a) | **verified fixed 7595ef3** — stalled `.pdf`/`.xlsx`/`.docx`: Cancel at 10.0–10.1 s, closes the tab; next open works |
| B-09a | S1 | **library** | `.xlsx` with a cell at XFD1048576 → 1.7 GB, never opens: Chuvadi.Sheets materialises to the sheet's extent | open — library (layout of the full range); **app side fixed e468d1a**: far-cell opens as a grid in ~2 s, RSS ~370 MB |
| B-10 | S2 | **shared Ui/Core** | One stuck open silently blocks every later open (no tab, no message) | **verified fixed e468d1a** (Foundation 8th patch) — five-pages opens within ~10 s while far-cell loads |
| B-11a | S3 | **library** | Damaged PDF (bad `startxref` offset) not repaired — chuvadi-pdf needs xref rebuild | open — library (chuvadi-pdf) |
| B-11b | S3 | **shared Ui/Core** | Raw parser text shown to the user instead of the handout's damaged-file message | **verified fixed e468d1a** (Foundation 8th patch) — "This PDF is damaged · Chuvadi couldn't read this file…" |
| B-12 | S3 (perf) | Linux | First launch per user on a GPU-less machine: ~1.7 s of blank window (WebKit GL compositing) | **verified fixed f3d5978** — new user's first launch 2,934 → 1,089 ms median (worst 1,527); warm 1,255 → 1,016 ms |
| B-13 | S4 | Linux | Stray XML doc files shipped in `/usr/lib/chuvadi-reader` | **verified fixed f3d5978** — no XML doc files shipped |
| B-14 | S3 | Linux | Landscape pages print shrunk onto portrait paper (orientation forced to portrait) | **verified fixed f3d5978** — landscape page printed with `/Rotate 90`, ink 92 % × 89 % (was ~½ size); source still byte-identical to CUPS, 0 images |
| B-15 | S3 | Linux | No user namespaces → app aborts with a GLib ERROR, no message | **verified fixed f3d5978** — Docker without namespaces: "Chuvadi can't start on this computer" dialog with reason and fix; Close → exit code 2, no abort |
| B-16 | S2 | **shared Ui/Core** | Read-only home → unhandled exception at startup, no window | **verified fixed** — Linux wrapper f3d5978 + Core guards e468d1a: read-only home starts and opens the file |
| B-17 | S3 | Linux | **D-110: option A** — `UseSystemResourceKeys=true` → users see resource keys (`UnauthorizedAccess_IODenied_Path`, `EOCDNotFound`) instead of messages | **verified fixed f3d5978; WT-10 wording verified faffa10** — unreadable PDF: "Chuvadi couldn't read this file. It may be open in another app, or you may not have permission…" + collapsed Details (its .NET text is real since keys are gone; expanded by the Linux chat's test 34d) |
| B-18 | S3 (design) | **shared Ui/Core** | Left bar at rest is the expanded 208 px labelled list; handout: 62 px icon rail, labels on hover | **by design (D-133)** — wide labelled rail stays; collapse button coming from the Reader chat → check on Linux when it lands. (faffa10's existing "‹ Collapse" already works on Linux: 208 → 62 px, "Expand the side bar" → 208 px) |
| B-19 | S4 | Linux | **D-110: option A** — Buttons on the left: top-bar brand cell widens past the left bar; divider no longer lines up (f7d0034) | **verified fixed e468d1a** (Foundation 8th patch) — buttons left: top-left cell stays 210 px, in line with the left bar |
| B-20 | S4 | Linux | No printer / CUPS down: empty print dialog, no explanation | **verified fixed f3d5978** — CUPS stopped: no empty dialog; toast "Chuvadi can't reach this computer's printing service (CUPS)… Settings › Printers" |
| B-21 | S3 | Linux | Show in folder: 5 s D-Bus timeout → `xdg-open` fallback → two file-manager windows | **verified fixed f3d5978** — cold Nautilus: one window; `xdg-open` fallback never called (logging stub) |
| B-22 | S4 | shared Ui/Core | No designed keyboard-focus style: each engine draws its own (GTK blue on Linux) | **verified fixed e468d1a** (Foundation 8th patch) — focus ring 2 px solid in the theme accent (#8a3a1c in light) |
| B-23 | S4 | shared Ui/Core | Tab order starts with one "Send page N to a desk" button per page | **verified fixed e468d1a** (Foundation 8th patch) — Tab starts on the current page's strip (rotate, send, snapshot, bookmark), not one button per page |
| B-24 | S2 | **shared Ui/Core** | A stalled read (hung network share) shows a blank Reader with no "Opening…" or Cancel, and blocks every later open | **verified fixed 7595ef3** (13th patch) — stalled `.pdf`/`.xlsx`/`.docx`: "Opening…" at 0.3–0.9 s, Cancel at 10 s, Cancel closes the tab, later opens never blocked · re-verified 64c9c16 · 8dcf4d8 · d918161 · bf60da9 · 90895ef · 7cd960c |
| B-25 | S4 | **shared Ui/Core** | Excel viewer errors still use the old one-line wording (no WT-10 sentence + Details) | **verified fixed 7595ef3** — Excel "This file couldn't be read as an Excel workbook.", Word "…as a Word document.", damaged PDF "This PDF is damaged…", each with Details · re-verified 64c9c16 · 8dcf4d8 · d918161 · bf60da9 · 90895ef · 7cd960c |
| B-26 | S3 | **shared Ui/Core** | Excel number formats not applied: `"₹"#,##0.00` shows `1234.5`, `0.00%` shows `0.125` (values unaltered) — Sheets 2.0.2 now has `Cell.GetDisplayText` | **superseded by D-161, verified 90895ef** — cells now show their number format as the file holds it (₹1,234.50, 12.50%, dates); the stored value is on hover, in the value bar and in copy. Exception: time-only cells (B-31) |
| B-27 | S3 (perf) | **library + shared Ui/Core** | Large vector CAD PDF (5 × A1, ~1.44 M path ops): ~3–4 s to open + ~1 s to draw page 1; app memory 1.6 GB after viewing 5 pages | open (library) — 7cd960c: sheet 1 6.2 s, sheets 2–5 4.0–6.0 s; page answers ≤ 0.12 s |
| B-28 | S2 | Linux (UI test) | UI tests 36a–36c count the 24×24 loading icon as a drawn page, so their sheet times (0.1–0.2 s) and 36c memory don't measure the real drawing | **verified fixed 8dcf4d8** (4de79ed) — `rendered()` counts only a page-sized svg; Linux's 36c sheet times (4.9–5.6 s) now match mine on the real file |
| B-29 | S3 | **shared Ui/Core** (render queue) | Closing the CAD tab mid-render: the next file sometimes waits 3.7–4.6 s for its first page (2 of 6 closes) | **verified fixed 8dcf4d8; re-verified d918161, bf60da9, 90895ef** — 6 of 6 mid-render closes: next file drawn in 0.27–0.30 s |
| B-30 | S2 (perf) | **shared Ui/Core + Foundation** | Memory isn't given back after closing the CAD drawing: 1.43–1.77 GB stays for 60 s+, and 680 MB of managed heap is still live after a full collection | **verified fixed bf60da9; re-verified 90895ef, 7cd960c** — app 249 MB before, 937 MB with 5 sheets, 265 MB 2 s after closing. Recorded: WebKit 221 → ~587 MB and stays |
| B-31 | S2 | **library** (Chuvadi.Sheets, SH-L1) | Excel time-only cells (stored 0 to 1, e.g. 6:00 PM) show `########`, and the stored value on hover, in the value bar and in copy is wrong (0.75 reads as -0.25). On bf60da9 they showed `1899-12-30 18:00` | **open** — still on 7cd960c: `########`, stored value shown as -0.25 for 0.75 |
| B-32 | S2 | **library + shared Ui/Core** | A PDF page's `/Rotate` (90, 180, 270) is ignored on screen: the page shows unrotated. Same on bf60da9 | **verified fixed 7cd960c** (86996dd) — 90, 180 and 270 turned as the file says, on vector pages, on a cropped page and on heavy raster sheets (the sheets of a real A1 CAD drawing (not in repo) are `/Rotate 270` and now show landscape) |
| B-33 | S2 | **shared Ui/Core** (Foundation's B-33) | Excel: the title bar's sheet arrows do nothing, and typing a sheet number moves the number but not the sheet shown. Patch 29 says this is fixed; on Linux it is not | **verified fixed b08b0e5** (patch 31, 6c85f06) — Next, Previous and a typed number change the sheet from Home, after a PDF tab, on a second workbook and back on the first; the same test fails on fc20516 |
| B-34 | S3 | Linux | D-194, first part: after a sign-out is held and cancelled, the lock on the session stays when the work is later saved or discarded, so the desktop still lists Chuvadi as having unsaved work until the next sign-out notice | **verified fixed ca415af** (3406c868) — the lock is taken when the mark is drawn and given up on Discard, through the portal (`Request.Close`) and through the GNOME session manager (`Uninhibit`); a new mark takes it again |
| B-35 | S4 | Linux | D-194: when the desktop's portal accepts the `Inhibit` call but then refuses the lock (its request ends with Response 2), the app counts the lock as held and doesn't try the GNOME session manager | **verified fixed ca415af** (3406c868) — refused with no GNOME session manager: hold state 0; refused with one: the GNOME lock is taken at once (hold state 3) |
| B-36 | S4 | **shared Ui/Core** | Patch 33 (D-198): with redaction held, Protect's rail still has "Save redacted copy", enabled. A click writes nothing and only shows "Redaction comes back with the next update." | **verified fixed bda022c** (patch 34, b27e252f) — greyed with the same reason as Redaction ("Redaction comes back with the next update."), shown on hover and on a click; a click opens no save dialog and writes nothing |
| B-37 | S3 (security) | Linux | D-205: a print-server name the app can't read (such as `192.0.2.2:631x` in `CUPS_SERVER` or `client.conf`) is taken as "this computer", but GTK's print dialog (libcups) reads it as port 631 and lists the other machine's printers | **open** — found on 52e3482, still on bda022c (patch 34 doesn't touch print). No job reached the other machine |
| K-01 | — | Linux | GNOME close-only layout showed all three buttons (known, 7 Nov) | **verified fixed f7d0034, re-verified f3d5978** (6 layouts) |

Routing (coordinator, 8 Nov): **Linux** → the Linux chat. **shared Ui/Core** → Foundation's combined patch, as exact diffs from the Linux chat or Foundation. **library** → the coordinator compiles them for Arun (library coordinator).
| Route | Bugs |
|---|---|
| Linux chat | B-01, B-04, B-05, B-06, B-12, B-13, B-14, B-15, B-17, B-19, B-20, B-21, B-34, B-35 (both fixed), B-37 (open), and the Linux stanzas of B-02 |
| shared Ui/Core | B-03, B-07, B-08b, B-10, B-11b, B-16, B-18, B-22, B-23, B-24, B-25, B-26, B-36 (fixed), and the OFL texts next to the fonts in B-02 |
| library | B-27 (with shared: parse/render time and memory on the CAD drawing), B-08a (Chuvadi.Docs input limits), B-09a (Chuvadi.Sheets: don't materialise to the sheet's extent), B-11a (chuvadi-pdf: rebuild the xref on a bad `startxref`) |
B-09's "no cancel / no timeout" half is the same fix as B-08b.

Known and already tracked (not re-filed): sample recent files / watched folder on a fresh profile (D-94 H-12);
`.xlsx` shared-string index shown as a value — `bad-sst.xlsx` shows `99` (Sheets 2.0.2 move, D-87);
GNOME close-only button layout — now K-01, fixed and verified.

---

## B-01 — `.deb` fails lintian (S3, Linux)
**Steps.** `src/ChuvadiReader.Linux/packaging/deb/build-deb.sh out/` (and `--framework-dependent`); `lintian --pedantic --display-info out/*.deb`.
**Expected.** Clean (or each remaining tag overridden with a reason).
**Actual.** Self-contained: **21 E, 373 W**. Framework-dependent: 7 E, 13 W. Full output: `evidence/T1.6-lintian-sc.txt`, `-fd.txt`.
| Tag | Count | Cause / fix |
|---|---|---|
| E shared-library-is-executable | 14 | `.so` copied with NuGet's extracted mode `0744`; should be `0644` |
| W non-standard-executable-perm / executable-not-elf-or-script | 193 / 179 | every `.dll`, `.json`, wwwroot file is `0744` — `build-deb.sh` keeps NuGet-cache modes. Fix: `find … -type f -exec chmod 0644`, then `0755` only on the apphost (and `createdump`) |
| E executable-in-usr-share-doc | 4 | Microsoft `THIRD-PARTY-NOTICES*.txt` at `0744` |
| E unstripped-binary-or-object | 1 | `libchvdhost.so` not stripped (`strip --strip-unneeded` or `install -s`) |
| E embedded-library zlib | 1 | `libSystem.IO.Compression.Native.so` (Microsoft's) — add an override with a reason |
| E no-changelog | 1 | add `usr/share/doc/chuvadi-reader/changelog.Debian.gz` |
| W no-manual-page | 1 | add a short `chuvadi-reader.1.gz` |
The build log's "lintian: no copyright warnings" only checked copyright tags.
Functionally harmless (the apphost is `0755`; users can run it) — but rule: no warnings.

## B-02 — Copyright file misattributes fonts; OFL texts missing (S2 legal, Linux + Shared)
**Steps.** `dpkg-deb -x` the package; read `usr/share/doc/chuvadi-reader/copyright`; list `wwwroot/_content/ChuvadiReader.Ui/fonts/` and `lipi-sans/`.
**Expected.** Sthraas owns Sthraas code; third-party fonts listed with their own copyright holders and licence (SIL OFL 1.1), and the OFL text shipped with them (OFL condition).
**Actual.** `Files: *  Copyright: Sthraas Intelligence Pvt Ltd` covers everything, including `fonts/google/` (Instrument Serif, Fraunces, Tiro Tamil) and LiPi Sans (built from Inter + Noto per its own `LICENSE.txt`). No OFL text anywhere in the package. Sthraas is named correctly for its own work.
**Fix.** Linux: add `Files: usr/lib/chuvadi-reader/wwwroot/_content/ChuvadiReader.Ui/fonts/*` (etc.) stanzas with the real holders and `License: OFL-1.1` + full text. Shared: the Ui should ship the OFL texts next to the fonts (Windows/Mac/Android have the same gap — ties in with the font notices in D-82).

## B-03 — No package source mapping in `nuget.config` (S3 security, Shared)
**Actual.** `nuget.config` lists `localpackages` **and** nuget.org with no `<packageSourceMapping>`. If anyone publishes `Chuvadi.*` or `LiPicons.*` on nuget.org with a matching/higher version, restore can take theirs. Checked today: none of `chuvadi.pdf`, `chuvadi.print`, `chuvadi.sheets`, `chuvadi.fonts`, `lipicons.blazor` exists on nuget.org (404) — latent, not active.
**Fix.** Map `Chuvadi.*` and `LiPicons.*` to the local feed only; everything else to nuget.org. (Existing file → Foundation/Reader.)

## B-04 — Only the first of several files opens (S2, Linux)
**Steps.** `chuvadi-reader five-pages.pdf second.pdf sample.docx` (what the desktop entry's `%F` does for a multi-selection "Open with").
**Expected.** Three tabs (D-83: each file in its own tab).
**Actual.** One tab, `five-pages.pdf`; the other two silently ignored. `Program.cs:179` `OpenFromCommandLine` takes `args.FirstOrDefault(existing && supported)` — the first one only. Screenshot: `screenshots/B-04-cli-3-files-one-tab.png`.

## B-05 — No single instance (S2, Linux; needs the Foundation contract)
**Steps.** App running with `five-pages.pdf`; run `chuvadi-reader sample.xlsx` again.
**Expected.** The file opens as a new tab in the running window (D-83 approved); on Wayland the window is activated with the launcher's token.
**Actual.** A second process and a second window (2 windows named Chuvadi); the first window still has one tab. Screenshot: `screenshots/B-05-second-launch.png`. Foundation's contract and router (D-83) have been on `platform/foundation` since 6 Nov 19:41 (`docs/foundation/SINGLE-INSTANCE.md`, `Hosting/Desktop/DesktopSingleInstance.cs`, `InstanceChannel.cs`, `Platform/AppInstance.cs`); the Linux side builds against it. *(Correction: my first report said the doc was missing — my check listed the wrong ref.)*

## B-06 — Drop of several files opens only the first (S2, Linux)
**Evidence.** `Program.cs:174` drop handler: filters supported paths, then `Request(supported[0])` only. Same root cause as B-04. **Confirmed live on db28319:** a GTK 4 window offering two files as a `GdkFileList` (as a file manager does), dragged with xdotool onto the Reader — drop accepted, one tab (`five-pages.pdf`). Screenshot: `screenshots/B-06-drag-two-files-one-tab.png`. Tool: `tools/dragsrc.py`, `tools/t_drag.py`.
**Expected.** Each dropped file in its own tab.

## B-07 — Password-protected PDF can't be opened (S2, shared Ui/Core)
**Steps.** `qpdf --encrypt user1 own1 256 -- five-pages.pdf aes256.pdf` (also AES-128). Open it (CLI or Open).
**Expected.** A password prompt — the handout's first-run screen promises "PDF, Word, Excel or an image — even password-protected ones", and Protect › Password says "Opened a locked file? Remove its password".
**Actual.** "Could not open this document. This PDF is encrypted and needs a password to open." with only "Fetch…". No prompt. Word/Excel have `UnlockCard`; the PDF viewer path has none. Screenshot: `screenshots/B-07-aes256-no-prompt.png`. (Affects every platform — existing Ui.)

## B-08 — Zip-bomb `.docx` exhausts memory and never ends (B-08a S1 library · B-08b S2 shared Ui/Core)
**Steps.** A 1 MB `.docx` whose `word/document.xml` inflates to 1 GiB (generator in `RESULTS.md`). Open it.
**Expected.** Refused within a second or two with a clear "too large / damaged" message; memory bounded (Layout requirements §2 "bounded memory", Anjal A4 limits).
**Actual.** "Opening…" forever; app RSS **4.5 GB** and one core at ~94% after **10 min**; no cancel. Other tabs stayed usable. Screenshot: `screenshots/B-08-bomb-docx-opening-forever.png`.
**Fix.** Library: Chuvadi.Docs input limits (max part size / ratio, as chuvadi-pdf A4). App: cancel on the "Opening…" card and a timeout.

## B-09a — Huge-dimension `.xlsx` never opens (S1, library; cancel/timeout = B-08b)
**Steps.** `sample.xlsx` plus one cell at `XFD1048576`. Open it.
**Expected.** Opens (used range is two corners) or is refused with a message.
**Actual.** RSS jumps 305 MB → **1.72 GB** within 10 s and stays; "Opening…" for **185 s+** (stopped watching); CPU decays to ~3% (waiting, not working). Screenshot: `screenshots/B-09-far-cell-opening.png`.
**Fix.** Library: Sheets must not materialise the full grid to the sheet's extent. App: cancel + timeout as B-08.

## B-10 — A stuck open blocks every later open, silently (S2, shared Ui/Core)
**Steps.** Open `far-cell.xlsx` (B-09); 5 s later open `five-pages.pdf`.
**Expected.** `five-pages.pdf` opens in its own tab (or is queued with visible feedback).
**Actual.** Never opens in 185 s; no tab, no toast. In the batch run, 8 files opened after `far-cell.xlsx` were all dropped the same way. The open path is serial with no timeout, so one bad file takes the app's opening ability down until restart.

## B-11 — Damaged PDF not repaired; raw parser text shown (B-11a S3 library · B-11b S3 shared Ui/Core)
**Steps.** Copy of `five-pages.pdf` with only the `startxref` offset changed to `999999`. Also an empty `.pdf`.
**Expected.** Opens via xref reconstruction (poppler/qpdf do), or a plain-language "This file is damaged" state from the handout.
**Actual.** "Could not open this document. Expected object number integer, got EndOfStream at offset -1." Empty file: "Could not locate 'startxref' keyword in the last 1024 bytes of the file." Screenshot: `screenshots/B-11-badxref-raw-error.png`.
**Fix.** Library: xref rebuild on bad offset. App: map parser exceptions to the handout's damaged-file message (keep detail under "Details").

## B-12 — First launch per user: ~1.7 s blank window on GPU-less machines (S3 perf, Linux)
**Steps.** Fresh `HOME`, caches dropped, launch. 10 runs.
**Actual.** Blazor "first render" at ~1.25 s, but the window stays plain cream until **~2.9 s** (median). Cause, isolated: Mesa compiling shaders for WebKit's GL compositor in software (llvmpipe) into `~/.cache/mesa_shader_cache`. Fresh profile + warm shader cache → 1.47 s; fresh profile + `WEBKIT_DISABLE_COMPOSITING_MODE=1` → 1.1 s. Even warm, compositing costs ~250 ms here (1.26 s → 1.0 s). Hits VMs, remote desktops, thin clients — and again after every Mesa update. Timeline: `screenshots/B-12-fresh-profile-timeline.png`. Options in `RESULTS.md` › Options O-2.

## B-13 — Stray XML doc files shipped (S4, Linux)
`ChuvadiReader.Hosting.xml` and `ChuvadiReader.Platform.xml` (IntelliSense docs) in `/usr/lib/chuvadi-reader`. Fix: `-p:GenerateDocumentationFile=false` on publish, or exclude in `build-deb.sh`.

## B-14 — Landscape pages print shrunk onto portrait paper (S3, Linux)
**Steps.** Open `five-pages.pdf` (page 4 is landscape) or a 3-page A3-landscape vector drawing; Ctrl+P → Print → GTK dialog defaults (A4) → Print to the cups-pdf queue.
**Expected.** Each page fills the sheet in its own orientation, as Windows/Acrobat/browsers auto-rotate (or the job follows the document's orientation).
**Actual.** The app sends `orientation-requested=3` (portrait) with `print-scaling=fit` (CUPS debug log), which stops CUPS auto-rotating: page 4 and every A3-landscape sheet print at **about half size** in the middle of a portrait page. Portrait pages are fine.
Evidence: `screenshots/B-14-five-pages-page4-shrunk.png`, `screenshots/B-14-a3-landscape-printed-portrait.png`. (Vector itself passes — see RESULTS T4.7.)
**Fix.** Don't send `orientation-requested` unless the user changed it in the dialog (let CUPS auto-rotate per page), or derive it per page.

## B-15 — No user namespaces → hard abort, no message (S3, Linux)
**Steps.** Run where unprivileged user namespaces are unavailable (here: Docker default seccomp; in the field: hardened kernels with `user.max_user_namespaces=0`, some locked-down corporate images, or Ubuntu 24.04+ without the AppArmor profile — the README's dev-build note).
**Expected.** A plain message ("Chuvadi can't start its secure document view on this system — …") and a clean exit code, or a documented fallback.
**Actual.** `bwrap: No permissions to create new namespace…` then `** ERROR **: Connection: failed to receive credentials` → SIGABRT. No window, nothing for the user. Options in RESULTS › O-3.

## B-16 — Read-only home crashes at startup (S2, shared Ui/Core)
**Steps.** Non-root user, `chmod -R a-w ~`, launch `chuvadi-reader five-pages.pdf` (Docker `ubuntu:24.04`, installed `.deb`).
**Expected.** App starts with defaults in memory, opens the file, warns once that settings can't be saved (kiosk / locked-down / full-disk profiles do this).
**Actual.** `Chuvadi error: System.UnauthorizedAccessException: UnauthorizedAccess_IODenied_Path, /home/tester/.config` — process exits, no window. Settings/recents/category-folder creation all need to tolerate failure. Unguarded `Directory.CreateDirectory`: `Hosting/Desktop/FileAppStorage.cs:27` (the one that throws at startup), `Core/Documents/CategoryService.cs:42,45`, `Core/Documents/RecoveryService.cs:32`.

## B-17 — Users see .NET resource keys instead of messages (S3, Linux)
**Steps.** Non-root user; `chmod 000 locked.pdf`; `chuvadi-reader locked.pdf`.
**Expected.** "Could not open this document. Access to the path '/home/tester/locked.pdf' is denied." (what Windows shows).
**Actual.** "Could not open this document. **UnauthorizedAccess_IODenied_Path**, /home/tester/locked.pdf". Cause: `ChuvadiReader.Linux.csproj:19 <UseSystemResourceKeys>true</UseSystemResourceKeys>` strips the BCL's message strings; the shared Ui shows `ex.Message` in 65 places (disk full, access denied on save, etc. are all affected). Screenshot: `screenshots/B-17-resource-key-message.png`.
Second instance: a non-zip `.xlsx` shows "Couldn't open this workbook: **EOCDNotFound**".
**Fix.** Remove `UseSystemResourceKeys` (cost: a few hundred KB) — or map exceptions to own messages before display (bigger change, shared).

## B-18 — Left bar at rest is expanded, not the icon rail (S3 design, shared Ui/Core)
**Steps.** Fresh profile, open any PDF.
**Expected.** Handout README / `Reader Side Rails`: "Left bar (62 px, fixed): … icons … On hover it expands over the canvas to show labels and shortcuts."
**Actual.** 208 px labelled list at rest (`MainLayout.razor:648` — `leftbar.open` defaults to open); hover-expand over the canvas not used. DESIGN-NOTE already says the Ui implements D-10 partly — filing so it's tracked to done. Same on every desktop.

## B-19 — Left-side buttons push the brand cell out of line (S4, Linux) — on f7d0034
**Steps.** `~/.config/gtk-4.0/settings.ini`: `gtk-decoration-layout=close,minimize,maximize:` (or `close:`); launch.
**Expected.** Buttons on the left, and the top bar's left cell still lines up with the left bar's edge (the handout's column), or a stated alternative.
**Actual.** Buttons correct ✅, but the brand cell widens (≈ 210 → 245 px with one button, ≈ 292 px with three) while the left bar stays 210 px, so the top-bar divider sits 35–80 px right of the left-bar edge. Evidence: `screenshots/B-19-buttons-right.png` vs `screenshots/B-19-buttons-left.png`.
**Options.** A. buttons overlay the left bar's top cell and the wordmark shifts within it (cell keeps 210 px; wordmark may truncate with three buttons). B. Accept a wider cell but widen the left bar to match while buttons are left. C. Accept as is. Recommendation: **A** — keeps the handout's column, the only cost is the wordmark sliding right.

## B-20 — No printer: empty dialog with no explanation (S4, Linux)
**Steps.** Stop CUPS (or a machine with no queues); open a PDF; Ctrl+P → Print.
**Expected.** A plain message before or instead of the dialog ("No printers found — add one in Settings › Printers"), as the handout's "Blocked actions explain themselves".
**Actual.** GTK dialog opens with an empty printer list and a disabled Print button; the card shows "Cancel printing". No crash; Cancel works. ("Print to File" is absent too — fine if deliberate, since it would re-render rather than send the PDF as-is; worth a line in the README.) Screenshot: `screenshots/B-20-no-printer-empty-dialog.png`.

## B-21 — Show in folder opens two file-manager windows (S3, Linux) — db28319
**Steps.** Nautilus not yet showing a window (fresh session, or `nautilus --gapplication-service` only); open a PDF; Document ▾ › Show in folder.
**Expected.** One Nautilus window with the file selected.
**Actual.** Two windows on the folder. `chvd_reveal` (`native/chvdhost.c:924`) calls `FileManager1.ShowItems` with a **5000 ms** timeout; Nautilus here needs ~8 s for its first window, so the call is treated as failed and `LinuxDesktop.RevealAsync` runs `xdg-open <folder>` — then Nautilus's own reply arrives (successfully) and opens the selected-file window too. `dbus-monitor`: call at 0 s, fallback at 5.01 s, Nautilus reply at 7.99 s (`evidence/reveal/dbus-monitor.log`). A logging `xdg-open` stub confirmed the fallback fires. A single direct `ShowItems` never opens two windows (cold → 1 window; warm → reused in 6 ms).
**Fix.** Fall back only when there is no FileManager1 (`ServiceUnknown` / `NameHasNoOwner` / `UnknownMethod`); on a timeout, trust the call (or use an async call with no fallback). Screenshot: `screenshots/B-21-two-nautilus-windows.png`.

## B-22 — No designed keyboard-focus style (S4, shared Ui/Core) — suggestion
**Steps.** Open a PDF; press Tab.
**Expected.** A consistent, designed focus ring (the handout's only focus treatment is the 1 px `binding` ring on a focused desk).
**Actual.** Every stop shows WebKit's default ring, `outline: auto 5px rgba(53,132,228,.8)` (GTK blue); Windows shows Chromium's own default — so focus looks different per platform. Only `.tb-pg-box` and `.ph-pager-in` define focus styles. Suggest one rule: `:focus-visible { outline: 2px solid var(--chvd-binding); outline-offset: 2px; }`. Screenshot: `screenshots/B-22-focus-ring-gtk-blue.png`.

## B-23 — Tab order starts with a per-page button for every page (S4, shared Ui/Core)
**Steps.** Open `five-pages.pdf`; focus the window; Tab.
**Actual.** Tab 1–5 are `button.rpage-send` "Send page N to a desk" (hover-only controls), one per page, before the rails. A 300-page document = 300 Tab presses to reach anything else.
**Fix.** `tabindex="-1"` on the per-page hover buttons (reach them via the page strip / keyboard shortcut), or make only the current page's strip tabbable.

---

## Linux chat — fixes for re-verification (9 Nov: re-verify on `platform/linux` e242d92, CI green on x64 and ARM64)
Each fix has a test in `.github/workflows/linux.yml` / `tools/linux` (details: `docs/linux/BUILD-LOG.md` §37).
| Bug | Commit | Test |
|---|---|---|
| B-01, B-13 | 043e490 | `check-deb.py`: lintian --pedantic reports nothing un-overridden (both packages), file modes, no XML / unused precompressed files |
| B-02 (Linux) | 043e490 | `check-deb.py`: each font file in its own stanza naming the holder from the font's metadata; full OFL-1.1 text |
| B-04, B-06 | 606d01b | UI steps 34b (three files on the command line → three tabs, in order), 34c (two dropped → two tabs) |
| B-05 | 606d01b | UI step 34c2: a second launch hands over and exits 0 in ~0.1 s, one window, a new tab. Uses the kit's `DesktopSingleInstance` (L-A, F-1) |
| B-12 | e8ca522 | UI step 34b2 (no GPU → compositing off); `first-launch.py` records the time (here: 4.7 s → 1.0 s on a fresh profile) |
| B-14 | 4e9e244 | UI step 30: printed landscape page 4 has rotation 90 (fills the sheet) |
| B-15 | e8ca522 | `no-userns-test.sh` (seccomp rule refusing user namespaces): message window, exit 2 |
| B-16 | e8ca522; kit's `FileAppStorage` since 4144909 | `readonly-home-test.py` as an ordinary user: starts, opens the file, one notice |
| B-17 | 4e9e244; test faffa10 | `check-deb.py` (runtimeconfig); UI step 34d as a non-root user (chmod 000 file → the plain sentence, Details says "Access to the path … is denied") |
| B-20 | 606d01b (test in CI: ffb2823); separate CUPS server 1da278d | `no-printer-test.py` with CUPS stopped: plain message, no dialog ; `remote-cups-test.py`: a stand-in server named in CUPS_SERVER or client.conf gets the job |
| B-21 | c9f5500 (test: ffb2823) | `reveal-test.py`: a file manager answering after 8 s → one ShowItems, no xdg-open; none → one xdg-open |

| D-101 | 4144909 (+ Foundation 839d39d) | UI step 35: three live layout changes followed without a restart |
| B-02 (Ui), B-03, B-07, B-08b, B-09a, B-10, B-11b | Foundation 839d39d, merged in bad60d7 | Reader tests (`PdfPasswordTabTests`, `DamagedPdfTabTests`, `OfficeViewTests`); `aes256.pdf`, `badxref.pdf`, `bomb.docx`, `far-cell.xlsx` in the app. Since Foundation 1016987 (merged in 3297355) B-08/B-08b are the libraries' own limits (Word 20 MB part / 64 MB total, Excel `ForUntrustedInput`) with Cancel, and the app's package guard is retired |
| B-19 | Foundation 839d39d | UI step 35: divider within 1.5 px of the left bar in all 8 layouts |
| B-22 | Foundation 839d39d | UI step 34b4: Tab ring is the theme accent in all five themes; none on a mouse click |
| B-23 | Foundation 839d39d | UI step 34b3: no per-page buttons in the first Tab stops |

B-18 goes to the Reader chat's desktop revamp (it changes Windows too).

**9 Nov, Linux chat — `PROPOSAL-shared-fixes-9nov.md` (f84c9ed on `platform/linux`), exact diff for Foundation:**
| Bug | Fix (in the diff) | Test |
|---|---|---|
| B-24 (reopened) | The Reader no longer opens each new tab's file on the page's thread (`RefreshDocKind`, unused result) | UI step 34e: named-pipe `slow.pdf` and `slow.xlsx` → "Opening…" ≤ 1.2 s, "Stop opening" ~10 s, the next file opens meanwhile (fails on e242d92) |
| B-25 | Every viewer: plain sentence + system text under a collapsed Details (WT-10) | UI step 34f: `notzip.xlsx`, `notzip.docx` (fails on e242d92) |
| B-26 | D-147: B — raw values stay, as the file holds them (Arun's data-integrity rule, D-136's tests). Excel display text with the exact value on hover goes to Arun once Chuvadi.Sheets renders dates in the culture's order (format 14 shows en-IN `03-15-23`; library list) | D-136 corpus tests (unchanged) |
| B-27 | Library list (coordinator) | — |
Re-verify B-24/B-25 once Foundation's patch with this diff is merged into `platform/linux`.

**9 Nov evening, Linux chat — head for re-verification: `platform/linux` c373a3d** (Foundation's twelfth patch,
022b7c0 + c91a581: chuvadi-pdf 3.32.0, AT-03, W-01, W-02, P-08).
- **B-26 (D-147):** re-verify — raw values as the file holds them, unchanged.
- **B-08b Cancel:** re-verify (the library's Cancel, since 1016987).
- **B-24 is NOT fixed on c373a3d:** Foundation's patch doesn't yet carry the Linux chat's diff (the
  page-thread probe is still in `Reader.razor`), so `t_b24.py` will still reproduce it. Re-verify after
  Foundation applies `PROPOSAL-shared-fixes-9nov.md`.
- **Owner-password printing (D-139):** on c373a3d the Print card unlocks with the owner password, but printing
  fails ("This PDF is encrypted and needs a password to open"): the card doesn't get the tab's password. Fix S3 is
  in the same proposal; the Linux UI step 31b tests it (passes with the fix, 118/118).

**9 Nov night, Linux chat — re-verify everything on `platform/linux` 7595ef3** (CI green on x64 and ARM64).
Foundation's thirteenth patch, part 1 (7d1ac03) carries the Linux chat's B-24, B-25 and S3 fixes.
| Re-verify | What changed | Linux test |
|---|---|---|
| B-24 with B-08b Cancel | No file probe on the page's thread (`RefreshDocKind` removed) | UI 34e: pipe `slow.pdf` / `slow.xlsx` → "Opening…" 0.3 s, "Stop opening" 10 s, the next file opens meanwhile; `t_b24.py` should now pass |
| B-25 | Every viewer: plain sentence, the library's text under a collapsed Details | UI 34f: `notzip.xlsx`, `notzip.docx` |
| B-26 (D-147) | None: raw values as the file holds them | D-136 corpus tests |
| Print with the owner password (D-139) | The Print card gets the tab's password | UI 31b: user password → locked; owner password → CUPS writes 5 pages |

**10 Nov, Linux chat — quick re-verify on `platform/linux` ba94dfa** (Foundation's fourteenth patch, 21a222d +
b41f25c: pages render off the Ui thread, D-152/AT-13; CI green on x64 and ARM64; UI pass 121/121).
Please re-run your regression and these, since rendering changed:
- Paging fast through a big PDF (Linux UI 36a: 400 pages, 150 PageDowns — page answers ≤ 0.10 s).
  **Known, reported:** the page landed on draws 7.5–8.3 s after the last key (renders for pages paged past
  aren't cancelled, so it waits behind them). Expect that; note your own numbers.
- Closing a tab while it renders (36b): the next file draws at once; no errors.
- The CAD PDF (B-27): open, page through the 5 sheets, close; note time per sheet, memory before/after close,
  and any pause over 1 s. Linux's generated stand-in (36c): sheets 0.2–0.3 s, memory 600–700 MB that stays
  after closing, and a ~2.2 s pause once in four runs.
- B-24 / B-08b / B-25 / owner-password printing (31b, 34e, 34f) still pass on this head.

## B-24 — A stalled read gives a blank Reader, no Cancel, and blocks later opens (S2, shared Ui/Core) — e468d1a
**Steps.** `mkfifo /tmp/fifo/slow.pdf` (a source that never delivers data — the real-world case is a hung SMB/NFS/sshfs mount or an unplugged USB drive); `open /tmp/fifo/slow.pdf`; after 5 s open `five-pages.pdf`.
**Expected.** "Opening…" at once; after 10 s the `SlowOpenNote` with Cancel; Cancel closes the tab; the second file opens regardless (B-08b / B-10).
**Actual.** A `slow.pdf` tab and a **blank Reader** — no "Opening…", no rails, no Cancel — for 25 s+. The second open never happens (driver `open` doesn't return in 20 s; still one tab). Same stall as `.xlsx`: "Opening…" shows, no Cancel (the Excel view has no `SlowOpenNote` yet). The UI itself stays responsive (JS answers throughout).
**Likely cause.** The file is read before the viewer (and its `SlowOpenNote`) is mounted, inside the serial open path — so the 10 s timer never starts and the queue waits on the read. Fix: mount the viewer with "Opening…" + `SlowOpenNote` first, read the file off the open queue with the cancellation token, and let the next open proceed.
Screenshot: `screenshots/B-24-stalled-pdf-blank.png`. Tools: `tools/t_cancel_pdf.py`, `tools/t_cancel_fifo.py`.

## B-25 — Excel viewer errors don't follow WT-10 (S4, shared Ui/Core) — faffa10
**Steps.** Open `notzip.xlsx` (bytes that aren't a zip).
**Expected.** WT-10 wording as the PDF path now has: a plain sentence, with .NET's message under a collapsed **Details**.
**Actual.** "Couldn't open this workbook: End of Central Directory record could not be found." — the technical text inline, no Details. Readable (not a resource key), so cosmetic. Screenshot: `screenshots/B-25-xlsx-old-wording.png`.

## B-24 — reopened on 1016987: the Reader's tab-changed handler probes the file on the UI thread
**Build.** `platform/linux` faffa10 + `platform/foundation` 1016987 merged locally (test only, not pushed); d70590a (B-24's fix) included. Fixture: `fixtures/stalled-source.sh`.
**Actual.** Stalled `.pdf`: blank Reader (no "Opening…", no Cancel), later opens blocked — as before. Stalled `.xlsx`: "Opening…" at 0.4 s, then no Cancel in 16 s, later opens blocked.
**Root cause** (managed stacks, `dotnet-stack`, `evidence/b24/stacks-xlsx-stall.txt`):
```
Interop+Sys.Open ← FileStream..ctor ← Chuvadi.Pdf.Documents.PdfDocument.Open(string)
 ← ChuvadiReader.Core.Documents.FlattenService.Probe(string)
 ← ChuvadiReader.Ui.Pages.Reader.RefreshDocKind(string) ← Reader.SyncActive() ← Reader.OnTabsChanged()
 ← ChuvadiReader.Core.Reader.TabsService.OpenAsync(...)   [UI thread]
```
The tenth patch moved the load off-thread, but adding the tab raises `TabsChanged` synchronously and the Reader probes the file (as a PDF, even for `.xlsx`) on the UI thread. The library load itself (`XlsxViewService.Load` → `Workbook.Load`) correctly sits on a pool thread.
**Fix.** In `RefreshDocKind`, don't open the file on the UI thread: run `FlattenService.Probe` on a pool thread with the tab's cancellation token (or after the load completes), and only for PDFs. Add a Reader-level test (the page + `TabsService`), not only `TabsService`.

## B-26 — Excel number formats not applied (S3, shared Ui/Core) — 1016987
**Steps.** Open `fixtures/exact.xlsx`.
**Expected.** Displayed text as Excel shows it, value untouched: B23 `1234.5` with `"₹"#,##0.00` → `₹1,234.50`; B24 `0.125` with `0.00%` → `12.50%`; B22 `45000` with built-in 14 → the locale's short date (en-IN `15-03-2023`); B21 General → `1.23457E+19`.
**Actual.** `1234.5`, `0.125`, `2023-03-15`, `1.2345678901234567E+19`. `XlsxViewService.FormatValue` shows values as-is by design, waiting for "Chuvadi.Sheets [to expose] a formatted display string per cell" — Sheets 2.0.2 now has `Cell.GetDisplayText(NumberFormatOptions)` and `NumberFormatter.FormatDetailed(...)`. All text cells come through exactly (see RESULTS).

## B-27 — Large vector CAD PDF: slow to open, heavy on memory (S3 perf, library + shared Ui/Core) — e242d92
**File.** A real A1 CAD drawing (not in repo), 7.9 MB (5 × A1, ~1.44 M path operators). **Not committed (public repo)** — the library team should get it from Arun directly.
**Measured** (2 vCPU, no GPU; `tools/t_cadtime.py`, `tools/t_cad.py`): from process start, "Opening…" clears at 6.0 s warm / 6.6 s cold and page 1 is fully drawn at 6.9 s warm (worst 7.2) / 7.5 s cold (worst 11.9); the UI-test launch accounts for ~2.8 s, so **~3–4 s to open + ~1 s to draw**. Poppler draws page 1 in ~1 s on the same machine. App memory: 835 MB after page 1, **1,607 MB after paging through all 5** (not released while open), WebKit ~480 MB at 180 %.
**Expected.** Arun's bar is "loads in milliseconds"; at minimum a first page in ~1–2 s and memory that doesn't grow with every page viewed.
**Notes.** Rendering is correct (crisp vector at 180 %). Printing sends the file byte-identical (✅). Where the time and memory go (parse vs. render vs. page cache) needs a profile on the library side — I can run `dotnet-trace` here if wanted.


---
**10 Nov, Linux chat — the single head for re-verification and Arun's check: `platform/linux` 64c9c16**
(CI green on x64 and ARM64; full UI pass 121/121). It carries Foundation's patches 14 (pages render off the Ui
thread), 15 (render queue: pages that left the view are cancelled, the page in view goes first) and 16 (memory
after closing a heavy document). Please move the checklist for Arun from 7595ef3 to this head.

**Correction to my 9 Nov note:** the "render backlog" (landed page drawn 7.5–8.3 s after fast paging) was my
mistake. WebKitGTK plays each PageDown as a smooth-scroll step, so after 150 fast PageDowns the view keeps moving for
~12 s; the pages were already drawn. Measured from when the view settles, the landed page is drawn within 1 s
(UI 36a). Expect the long scroll after holding PageDown — a separate Linux finding, with the coordinator.

Re-verify on 64c9c16:
| What | Linux test | Linux result |
|---|---|---|
| Fast paging, big PDF | 36a | page answers ≤ 0.08 s; drawn within 1 s of the view settling |
| Closing a tab while it renders | 36b | next file drawn in 0.3 s, no errors |
| CAD PDF (B-27): time per sheet, memory before / open / after close | 36c | sheets 0.1–0.2 s; full pass 616 → 691 → 691 MB. On its own: 269 → 360 → ~520 MB after closing (rises at close; reported) |
| B-24 + B-08b Cancel, B-25, owner-password printing | 34e, 34f, 31b | pass |
| B-26 (D-147) | — | raw values, unchanged |

---
## Linux Test — 10 Nov, re-verification on `platform/linux` 64c9c16 (B-28 to B-30, and an update to B-27)
Built from source (`-p:UiTest=true`); 2 vCPU, no GPU, Xvfb + mutter. Tool: `tools/t_render.py`. A real A1 CAD drawing (not in repo) is
run locally only. **Nothing from it is committed** (no file, screenshot or text); numbers and stack frames only.

## B-28 — UI tests 36a–36c count the loading icon as a drawn page (S2, Linux UI test)
**Found.** `rendered(i)` in `tools/linux/uitest.py` checks for any `svg` inside `.rpage-wrap`. While a page is
drawing, that wrapper already holds the loading icon: an `svg` with `viewBox="0 0 24 24"` and 4 elements. The real
drawing arrives later as a page-sized `svg` (for example `viewBox="0 0 2384 1684"` holding one image).
**Effect.** 36c's "sheets 0.1–0.2 s" is the time until the icon appears. On the same build, the stand-in's sheet 1
actually draws at 53–55 s, and sheet 2 hadn't drawn after 4 min. 36c's memory "after closing" is taken after a
drawing that never finished, so it isn't the B-27 number. 36a and 36b pass either way, because big.pdf pages are
simple; but their timings carry the same flaw.
**Fix.** Treat a page as drawn only when its page-sized `svg` is present (viewBox width > 100), or when the Reader
sets an attribute on the page as the drawing lands. Then raise 36c's limits to what the drawing really takes, or
mark it as reported until B-27 lands.

## B-29 — Closing the CAD tab mid-render sometimes delays the next file (S3, shared Ui/Core)
**Steps.** Open a real A1 CAD drawing (not in repo) and close its tab after 0.3 s, while sheet 1 is still drawing. Then open `five-pages.pdf`.
**Result.** 6 closes, all mid-render, over two app runs. The next file's page 1 drew in 0.17, 0.53, 0.62 and 0.36 s
in four of them, and in **3.66 s and 4.62 s** in the other two. The page itself kept answering in ≤ 0.02 s
throughout. The stand-in: 3 of 3 closes drew the next file in 0.33–0.37 s.
**Likely cause.** The closed tab's raster pass isn't cancelled mid-sheet, so the next document waits behind it.
`platform/linux` 4f67a4c ("nothing keeps drawing for a closed tab", after 64c9c16) may fix this; I'll re-check it
on the next head.

## B-30 — Memory not given back after closing the CAD drawing (S2 perf, shared Ui/Core + Foundation)
**Steps.** Fresh app. Open a real A1 CAD drawing (not in repo), visit sheets 1–5 and back, close the tab, then wait 60 s.
**Result.** Three runs. Memory as app/WebKit, in MB:

| Point | Memory (app / WebKit, MB) |
|---|---|
| Before opening | 248–250 / 221–222 |
| Sheet 1 drawn | 875–880 / 287–300 |
| All 5 sheets | 1,433–1,773 / 568–677 |
| 60 s after closing | 1,425–1,773 / 536–712 |

The app's memory didn't move at all after closing. The test-only `gc` verb (an aggressive full collection) brought
the app to 456–472 MB. But **the managed heap is still 680–682 MB after that collection**, so something still
holds the closed document's memory (its page cache or rasters). Freeing memory won't help while that reference remains.
**Expected (16th patch).** Back to within ~100 MB of where it started.
Linux's 4f67a4c ("memory back after vector sheets too") and Foundation's 3759b6f (memory part 3) are after
64c9c16. I'll re-check this on the next head, with the corrected drawn-page check.

## B-27 — update on 64c9c16
- **UI.** The UI stays responsive while sheets draw: the page answers in ≤ 0.23 s, with one 1.22 s answer in three
  runs. This is the fourteenth patch working.
- **Draw times.** Each draw is no faster. From the `open` command:
  - Sheet 1 takes **6.0 / 7.1 / 8.4 s**. On e242d92 it was about 3–4 s to open plus ~1 s to draw.
  - Sheets 2–3 take **10.5–13.5 s each**.
  - Sheets 4–5 are already drawn by the time I reach them, because they draw in the background.
  - Poppler draws sheet 1 in 1.0 s.
- **The generated stand-in** (`make-heavy-pdfs.py` cad.pdf):
  - Sheet 1 takes **53–55 s**; sheet 2 hadn't drawn after **4 min**.
  - The app holds 1.0–2.7 GB the whole time, at 80–100 % CPU.
  - Poppler draws a sheet in 0.9 s.
- **Where the time goes.** The stacks taken during sheet 2 show the time is spent painting strokes:
  `ChuvadiPdfSession.DrainAsync → RenderInGate → RenderPageAsRasterSvg → PageRasterizer.Guard → RasterizeUpright →
  RasterizeInternal → PaintDisplayList → PaintStrokeOp`. This is a job for the library's rasteriser. It is not a hang.


---
**10 Nov, Linux chat — the single head: `platform/linux` 8dcf4d8** (Foundation's patches 17 and 18, fc6286a;
B-28 fixed). Please re-verify B-28, B-29, B-30, 36c's memory on the real CAD PDF, and a quick regression.
- **B-28:** a page counts as drawn only with its page-sized svg. 36c's stand-in is now 10,000 strokes a sheet, sized
  to the real file's memory (the 120,000-stroke one took ~49 s a sheet). Local and ARM64 CI: every sheet draws in
  3–6 s; memory 344–371 MB before → 2.1–2.5 GB with 5 sheets drawn → 394–817 MB after closing (ARM64 back near the
  start at ~65 s; locally not). 36c records memory; it isn't asserted yet.
- **Known on this head:** x64 CI failed 36c once — sheet 1 of a fresh open never drew in 30 s (screenshot in the
  `linux-x64` artifact). Likely the redraw race in `PROPOSAL-render-findings-10nov.md` (1); not yet proven.
- **For B-30, use the test-only `gc` verb** after closing: on the stand-in the .NET heap was still 678 MB 80 s after
  closing, and 5 MB after one aggressive collection — nothing holds the document, but the relief runs too early.
  Your real-CAD numbers will tell Foundation whether that's the same there.
- **Also found:** moving to a page while the view fits the first drawing can land two sheets on (finding 2).

---
## Linux Test — 10 Nov, re-verification on `platform/linux` 8dcf4d8 (B-28, B-29, B-30; B-27 update)
Built from source (`-p:UiTest=true`); 2 vCPU, no GPU. A real A1 CAD drawing (not in repo) is run locally only; numbers are committed, nothing from the file.
`tools/t_render.py` now waits for the page heights to hold before moving to a page (Linux finding 2).

- **B-28 ✅.** `tools/linux/uitest.py` `rendered()` counts a page only when its svg's viewBox is wider than 100.
- **B-29 ✅.**
  - Closing the CAD tab mid-render, then opening `five-pages.pdf`: the next file drew in **0.26–0.27 s**, 6 of 6
    times (64c9c16: twice 3.7–4.6 s).
  - Closing mid-render, then reopening the same drawing: sheet 1 drew in 4.3–5.9 s on the real file and 6.3–6.9 s on the
    stand-in, 6 of 6 times.
- **B-30: the release is fixed, and a gap is recorded.** Four runs on the real file:

  | Point | Memory (app / WebKit, MB) |
  |---|---|
  | Before opening | 248–250 / 216–220 |
  | 5 sheets | 1,403–1,488 / 655–665 |
  | +2 to +60 s after closing | 651–692 / ~600 |
  | +90 s after closing | 357–580 / ~600 |

  A full collection afterwards leaves **3–5 MB** of managed heap (64c9c16: 680 MB), so nothing holds the closed
  document any more. What's left:
  - The app stays ~400 MB above its start for a minute, and ~100–330 MB above it at 90 s.
  - WebKit keeps ~380 MB.

  This is Linux's finding 3: the relief runs before the drawing is garbage. It's with Foundation; I'm not blocking on it.
- **B-27 (update).**
  - The real file: sheet 1 takes **5.6–6.9 s**, and sheets 2–5 take **3.4–5.6 s** each. The page answers in ≤ 0.39 s.
  - Linux's new stand-in (10,000 strokes a sheet) behaves like the real file: sheets in 5.0–7.0 s, and 2.0–2.5 GB with 5 sheets.
  - Note: the build log (§50) puts the real file at "~1 s a sheet". On this machine it's 3.4–6.9 s.
- **Linux findings 1 and 2** (`docs/linux/PROPOSAL-render-findings-10nov.md`, with Foundation). I hit these on
  my own before taking the wait from Linux's test.
  - I typed 2 in the page box as soon as sheet 1's drawing arrived. At that moment sheet 1's slot shrinks from 3,680 px
    to 1,014 px, so the jump lands two sheets on.
  - Sheet 2, which was skipped, then **never drew in 240 s**. This happened in 2 of 3 runs.
  - A person typing a page number at that moment would see the wrong sheet, and the skipped one would stay blank.
    It's worth fixing before release.
- **CI.** The Linux run on 8dcf4d8 ([42723205272](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/42723205272))
  **failed on x64**.
  - The failing step is the full UI pass: `36c-cad-drawing` "timed out waiting for sheet 1 drawn". arm64 passed, and
    both packages were built.
  - I couldn't reproduce it here: 3 of 3 stand-in runs on their own were fine, and so were 6 of 6 close-then-reopen
    runs of the same file.
  - It may be finding 1 or the D-156 wait after 36b's close. It's for the Linux chat.


---
**10 Nov, Linux chat — the single head: `platform/linux` d918161** (Foundation's nineteenth patch, f88f9ef: a
cancelled page is asked for again, the page in view stays put when heights change, a closed document's pages are let
go; plus the Linux host now gives freed native memory back with glibc's `malloc_trim` after each memory relief).
Linux CI green on x64 and ARM64; local full pass 121/121. Please re-verify B-28, B-29, B-30, the real CAD PDF's
memory, and a quick regression.
- **x64 36c (sheet 1 of a fresh open never drawn):** didn't recur on this head's CI.
- **36c memory (stand-in):** 337 MB before → 2.0 GB with 5 sheets drawn → 519 MB 90 s after closing; 2–4 relief
  passes ran, yet 80 s after closing the .NET heap still held 681–807 MB that one more aggressive collection clears
  (to 3–5 MB, app within 100 MB of the start). With Foundation. Use the `gc` verb (it now also reports `reliefPasses`)
  on the real CAD file: before and after it, 60–90 s after closing.

---
## Linux Test — 10 Nov, last pass on `platform/linux` d918161 (Foundation's nineteenth patch + glibc trim)
These results are on a real A1 CAD drawing (not in repo). Nothing from the file is committed; `tools/t_render.py` modes are `jumps`, `solo` and `close`.

**Linux findings 1 and 2 ✅** (`jumps`, 3 runs).
- *Typing 2 as sheet 1 lands.* The page box reads 2 and sheet 2 is in view every time, drawn in 2.6–3.1 s.
  On 8dcf4d8 the jump went two sheets on, and the skipped sheet never drew.
- *2 then 5 at once, so sheet 2's render is cancelled.* Sheet 5 draws in 9.3–9.5 s. Then paging back to sheets 2, 3
  and 4: each draws, in 0.0–8.6 s. None stays blank.

**B-29 ✅.** 6 of 6 mid-render closes: the next file drew in 0.26–0.28 s.

**B-30: gap still open (recorded, not blocking).** Five runs, memory as app / WebKit, in MB:

| Point | Memory (app / WebKit, MB) |
|---|---|
| Before opening | 247–251 / 220 |
| 5 sheets | 1,828–1,963 / 647–666 |
| +2 to +60 s after closing | 564–679 / ~600 |
| +90 s after closing | 335–649 |
| +240 s after closing | 363 and 650 (two longer runs) |

The relief ran twice in every run (`reliefPasses: 2`). Even so, the managed heap still held **176–873 MB**
afterwards, and one aggressive collection clears it to 4–6 MB, leaving the app at 298–335 MB, within ~50–90 MB of
its start. So the closed drawing's garbage outlives both relief passes; the Linux build log (§51) found the same.
The trim works once the garbage is collected. WebKit keeps ~380 MB more than at the start.
**Target "back within 100 MB of the start": not met yet.**

**B-27.** Sheet 1 takes 4.7–4.9 s, and sheets 2–5 take 2.9–4.9 s each. The page answers in ≤ 0.22 s.


---
**10 Nov, Linux chat — head for a quick re-check: `platform/linux` bf60da9** (Foundation's twentieth and
twenty-first patches: each memory relief waits for the finalizer thread; drawn pages served by address). Linux CI
green on x64 and ARM64; local full pass 122/122. Please re-check 36c, page images and a quick regression.
- **36c (memory now asserted):** 259–333 MB before → 0.86–1.2 GB with 5 sheets drawn (was ~2 GB) → 247–293 MB at
  once after closing. Please measure the real CAD PDF the same way.
- **Page images (new UI step 36d):** a drawn A1 sheet comes from `_chvd/pages/<32 hex>.png`; its page markup is 964
  characters (was ~77 MB inline); the address serves a PNG with `Cache-Control: private, no-store`; an unknown
  token is 404. Worth a look on the real CAD PDF: zoom in and out and page through, and check that sheets stay
  sharp and nothing goes blank.
- **Known, intermittent:** once in two local full passes (and once on x64 CI earlier), a fresh open of the drawing
  kept the previous zoom, never fitted, and never drew sheet 1 in 30 s. Reported to Foundation. If you see a
  sheet stuck as a portrait "page 1" placeholder, note the steps before it.

---
## Linux Test — 10 Nov, quick re-check on `platform/linux` bf60da9 (Foundation's patches 20–21)
These results are on a real A1 CAD drawing (not in repo). Nothing from the file is committed: hashes, sizes and timings only.
Tools: `tools/t_render.py`, `t_pages.py`, `t_stall.py`.

**36c memory ✅ (B-30 fixed).** Three runs, app / WebKit, in MB:

| Point | Memory (app / WebKit, MB) |
|---|---|
| Before opening | 247–250 / 220 |
| Sheet 1 drawn | ~808 / 251–312 |
| 5 sheets | 862–985 / ~595 |
| +2 s after closing | 267–270 / ~586 |
| +60 s after closing | 267–270 / ~585 |

The app is back within ~20 MB of its start at once. One relief pass ran, and a full collection afterwards finds
nothing more (heap 6–8 MB). **Still recorded:** WebKit's web process keeps ~365 MB more than at the start.

**36d page images by address ✅, pixel-identical.** `t_pages.py` decodes each sheet's image in the page and hashes
every pixel (FNV-1a over RGBA). d918161 serves the image inline; bf60da9 serves it from `_chvd/pages/<token>.png`.

| Sheet | Image | Hash, d918161 = bf60da9 | Markup, d918161 → bf60da9 |
|---|---|---|---|
| 1 | 3508 × 4967 | `e8708796` | 2,749,014 → 964 characters |
| 2 | 3508 × 4967 | `10a11e78` | 3,812,450 → 964 |
| 3 | 3508 × 4967 | `2ecca41f` | 4,301,618 → 964 |
| 4 | 3508 × 4967 | `382e4cc0` | 2,784,042 → 964 |
| 5 | 3508 × 4967 | `7cd34c49` | 4,417,414 → 964 |

Zooming sheet 1 in three steps (30 → 55 → 80 → 106 %) and back keeps the same image (same hash) in both builds:
nothing goes blank or is redrawn smaller. The raster is 4,967 px on the long side; at 106 % the sheet is about
2,500 px wide on screen, so it stays sharp.

**Fast paging ✅.** After 150 PageDowns the page answers in ≤ 0.10 s, and the landed page is already drawn. 40
page-box jumps: the landed page draws in 0.05 s. Page 400 draws in 0.19 s.

**Close mid-render ✅.** 6 of 6: the next file draws in 0.25–0.28 s.

**Cancelled sheets ✅.** A jump to 2 as sheet 1 lands goes to sheet 2 (2 of 2). After 2 then 5 at once, sheets 2, 3
and 4 all draw when paged back to.

**Intermittent fresh-open stall: not reproduced, but its starting state was caught.**
`t_stall.py` starts a fresh app for every try and opens the real CAD file four ways:
1. Launched with the file on the command line.
2. `open` sent 0.5 s after the window appears.
3. After a zoomed-in tab was closed.
4. After the same drawing was closed mid-render.

- **Result.** 0 stalls in 32 tries: 20 unloaded (sheet 1 in 5.3–7.9 s) and 12 with three busy loops hogging both CPUs
  (11.8–15.8 s).
- **The clue.** A fresh open starts at zoom **115 %** (`--rpage-zoom: 1.152`), with sheet 1's slot a portrait
  **2587 × 3680** px. This is exactly the state in Linux's report. The view fits (30 %, slot 678 × 1014) when the
  page sizes arrive.
- **The race.** Usually the fit comes before sheet 1 is drawn. But in 4 of the 32 tries the 115 % state was still
  showing at the moment sheet 1 drew (label 115 %, and once the slot was still 2587 × 3680); it fitted just
  afterwards. Launch from the command line is the slowest to fit (2 of 8 tries).
- **For Foundation.** "Fit" and "first sheet drawn" arrive in either order. The stall looks like the case where the
  fit (page sizes) never arrives, so the sheet waits at 115 % as a portrait placeholder. I'd look at what happens
  when the first render request is made before the page sizes land, and whether the size notification can be dropped.
- **Harness note.** My first run showed 7 "failures". They were mine: the next try reused an X display before Xvfb
  had let go, and `app.log` says "no display was found". Each try now has its own display.

**Quick regression ✅.** B-24 + B-08b Cancel (`.pdf`, `.xlsx`, `.docx`); B-25; owner-password printing; single
instance (1 window, 4 tabs); drops; print byte-identical; B-26 raw values (D-147); no files left in `/tmp`.

---
**10 Nov night, Linux chat — head for a short re-check: `platform/linux` 90895ef** (Foundation's patches 22 to 24
from PR 14, dd59362: Excel number formats as the file holds them (D-161), the CropBox everywhere (D-160), and the
fix for the intermittent fresh-open stall). Local: all unit tests pass, full UI pass 122/122 on the first run;
CI was still running when this was written.
- **Fresh-open stall:** 10 of 10 opens of the stand-in drawing in one app (after a small PDF at a fixed zoom) drew
  sheet 1 in 5.8–7.6 s and fitted the view; 36c as the first step in a fresh app, 3 of 3. Please repeat fresh opens
  of the real CAD PDF a few times, after another document at a fixed zoom.
- **B-26 changes with this head (D-161):** Excel cells now show number formats as the file holds them, no longer the
  raw values. Please check `exact.xlsx` (currency, percent, dates) against what the file's formats say.
- **CropBox (D-160):** a PDF whose CropBox is smaller than its MediaBox should show, print and export the cropped page.
- **36c / 36d:** 338 MB before → 954 MB with 5 sheets drawn → 273 MB after closing; page images by address unchanged.
- A quick regression.


---
## Linux Test — 11 Nov, short re-check on `platform/linux` 90895ef (Foundation's patches 22–24)
Built from source; CI run 42862764236 is green. Real-CAD results are numbers only. New tools: `tools/t_formats.py`,
`t_crop.py`, `make_crop.py`, and `REPEAT=` in `t_stall.py`. New fixture: `fixtures/crop.pdf` (synthetic).

**Fresh-open stall ✅ fixed.**
- *Linux's recipe, real CAD file.* In one app: a small PDF zoomed to 136 %, then the drawing, 10 times, in two
  separate apps. 20 of 20: sheet 1 drew in 4.6–7.0 s and the view fitted (30 %).
- *Fresh app per try, four ways* (command line, early open, after a zoomed tab, after a mid-render close): 16 of 16
  drew in 5.2–7.7 s.
- *The 115 % starting state* I caught on bf60da9 (4 of 32 tries) didn't appear once in these 36 opens: every sheet
  was already fitted when it drew.

**Excel number formats (D-161).** `exact.xlsx`, against the formats in its own `styles.xml`:

| Cell | Stored | Format in the file | Shown | Verdict |
|---|---|---|---|---|
| B23 | 1234.5 | `"₹"#,##0.00` | ₹1,234.50 | ✅ |
| B24 | 0.125 | `0.00%` (id 10) | 12.50% | ✅ |
| B22 | 45000 | id 14 (short date) | 03-15-23 | ⚠️ the fixed code; Excel shows the system's short date (15-03-2023 on en-IN). Known, SH-L2 |
| B21 | 12345678901234567890 | General | 1.23457E+19 | ✅ as Excel |
| B26 | 3.14159265358979 | General | 3.141592654 | ✅ as Excel |
| B20, B25 | 0.1, -7 | General | 0.1, -7 | ✅ |
| A1–A9 | text | — | unchanged | ✅ double spaces, leading and trailing spaces, case, spelling, Tamil, tab, `00123` and the line break all exact |

- The stored value is the cell's hover text, and clicking B23 shows `B23 1234.5` in the value bar. ✅
- Foundation's `formats.xlsx` (53 cases), run under C, en-IN and en-US: currency, percent, separators (en-IN groups
  `12,34,567`), fractions, scientific, sections, `[Red]`/`[Blue]`/`[Color10]` colours, text formats and `dd/mm/yyyy`
  dates all match Excel.
- The differences are the ones Foundation lists as library items SH-L2 to SH-L6 (built-in ids 5–8, 14, 22 and
  41–44 don't follow the system culture; locale tags; DBNum; Buddhist and Hijri calendars).

## B-31 — Excel time-only cells show ######## and a wrong stored value (S2, library SH-L1)
**Steps.** Open `tests/ChuvadiReader.Tests/Fixtures/Office/formats.xlsx` (rows "h:mm AM/PM 18", "h:mm:ss 21",
"system time F400", "ss.000"), or any sheet with a time and no date.
**Result.** The cell holding 0.75 with format `h:mm AM/PM` shows `########`. Its hover text and value bar say
**-0.25**. 0.5104166 reads as -0.4895834…, and 0.0000123 as -0.9999877.
**Expected.** `6:00 PM`, stored 0.75.
**Why it matters.** Shift times, appointment times and durations are common in real sheets. This breaks "show what
the file holds" twice: the display is unreadable, and the value offered as the file's is not the file's.
**Compared with bf60da9.** There the same cell showed `1899-12-30 18:00`: wrong date, but the time was readable.
**Cause.** Known to Foundation as SH-L1: Chuvadi.Sheets 2.0.4 reads a time-only value one day early. Its test is
skipped, not failing.

**CropBox (D-160) ✅ on screen and in print.** `fixtures/crop.pdf` has four A4 pages with markers inside the crop
corners and a green block outside it.

| Page | File | Shown | Verdict |
|---|---|---|---|
| 1 | CropBox [50 200 450 700] | 400 × 500; red and blue markers in their corners; 0 green pixels | ✅ |
| 2 | Same + `/Rotate 90` | 400 × 500, cropped right, but **not rotated** | crop ✅, rotation ✗ (B-32) |
| 3 | No CropBox | 595 × 842, green block visible | ✅ |
| 4 | CropBox larger than MediaBox | 595 × 842 (the MediaBox) | ✅ |
| Foundation's `inherited-cropbox.pdf` | CropBox on the /Pages node | 400 × 500 | ✅ |

- *Print.* The file goes to CUPS byte-identical; the printed pages 1–2 carry only the inside text, and pages 3–4
  carry both.
- *Text outside the crop* is still in the page's text layer. Acrobat behaves the same; I'm only noting it.
- *Export as image* on a cropped page: not checked this round.

## B-32 — A page's /Rotate is ignored on screen (S2, library + shared Ui/Core)
**Steps.** Open a PDF whose page has `/Rotate 90` (or 180, 270). I made one with `qpdf --rotate=+90:1` from a
portrait A4 page with a red square bottom-left and a blue one top-right.
**Result.** The page shows portrait and upright, red still bottom-left, for 90, 180 and 270. Poppler shows it
landscape and turned.
**Expected.** The page turned as the file says. Scanned documents and landscape reports commonly rely on `/Rotate`.
**Scope.** The same on bf60da9, so it isn't new on this head. Checked on vector pages; I haven't checked heavy
(raster) sheets.

**Page images (36d) ✅.** All 5 real-CAD sheets hash the same as on d918161 and bf60da9, and zooming keeps the image.

**36c ✅.** Memory, app / WebKit, in MB: 251 / 222 before, 936 / 596 with 5 sheets, 267 / 586 from 2 s to 60 s
after closing. Sheet 1 took 6.3 s. **Close mid-render ✅** 6 of 6, next file in 0.27–0.30 s.

**Quick regression ✅.** B-24 + B-08b Cancel (`.pdf`, `.xlsx`, `.docx`); B-25; owner-password printing; single
instance (1 window, 4 tabs); drops; print byte-identical; no files left in `/tmp`.

---
**11 Nov, Linux chat — head for a short re-check: `platform/linux` f55e0ca** (Foundation's patch 25, parts 1 to 4, from
PR 16, 742a5da: cold open straight into the Reader, Chuvadi.Docs 2.1.0 with left-out parts named, tab saves one at a
time). Local: all unit tests pass, full UI pass 122/122; CI was still running when this was written.
- **Open with from the file manager:** launched with a file (a path with spaces, a `file://` address, a Word file),
  the app goes straight to the Reader; Home is never shown. A second launch hands its files to the running copy.
  Please try it from a real file manager's "Open with", with the app closed and with it open.
- **Word files:** sound files open with no notice; a file with a damaged part (I damaged `word/header1.xml` in a
  copy of `discharge.docx`) opens with its text and "Part of this document is damaged and is left out: a header."
  A damaged protected Word file should say damaged, not wrong password.
- **Tab saves one at a time:** save in two tabs quickly; both must save, neither overwritten.
- A quick regression. B-31 and B-32 are with Foundation and the library (coordinator), not in this head.

---
**11 Nov, Linux chat — head for a re-check: `platform/linux` 7cd960c5** (Foundation's patch 26 from PR 17, 07ed3ca,
plus two fixes from Arun's own laptop check). Local: all unit tests pass, full UI pass 124/124; CI was still running
when this was written.
- **B-32, a page's /Rotate on screen:** fixed by Foundation. Here a `qpdf --rotate` copy showed 90, 180 and 270
  turned as the file says. Please re-check with your red/blue page, and a heavy (raster) sheet if you can.
- **Excel grid as the file holds it:** column widths, row heights, merged cells, borders, fills; Find on a cell's
  value or its shown text; hidden sheets listed dimmed with "hidden". (B-31, time-only cells, is in this patch's
  area too: please re-check it.)
- **Text files:** a file that isn't Unicode reads as Windows-1252 (é, –, “ ”, €); UTF-8 files as before.
- **Start-up mark (new, Linux host):** from the moment the window appears until the app shows, a small progress
  bar on the theme's background, then the app; never a blank window, never left over the app. In dark theme there
  must be no light flash. Please time it on a real machine, cold and warm.
- **Pinch (new, Linux host):** a trackpad pinch on a page zooms the page about the fingers, both ways; the app
  itself (bars, tabs) never scales. On Home and Settings a pinch does nothing. Ctrl+scroll zooms the page as before.
  **I could not make a real pinch here (Xvfb): this one needs a real trackpad under GNOME Wayland**, and a touch
  screen if one is to hand.
- A quick regression.

---
**15 Nov, Linux chat — note for the re-check in hand.** `platform/linux` is now 9a38f62b: the app is the same as
7cd960c5 (one UI test step and a BUILD-LOG section added), so keep testing the build you have.
- **One more check, from Mac Test's M-27 (S1):** on Mac a mark drawn with the mouse lands away from the pointer,
  by an amount that follows the zoom. Here it does not (rectangle on the drag's corners at 54, 100, 150 and 300 %,
  before and after pinch steps; BUILD-LOG §56), but my pinch steps are not a real trackpad's. Please draw a
  rectangle with the mouse at about 54, 100 and 150 %, **before and after a real pinch**, and say where it lands.


---
## Linux Test — 16 Nov, re-check on `platform/linux` 7cd960c (Foundation's patch 26; start-up mark; pinch)
Built from source; CI run 42940105350 is green. Runner: Xvfb + mutter, 100 % scaling, 2 vCPU, no GPU.
New tools: `tools/t_mark.py`, `t_mark_saved.py`, `t_grid.py`, `t_startmark.py`. New fixtures: `fixtures/mark-rot.pdf`
(page 1 unrotated, page 2 `/Rotate 90`, 50-pt grid) and `fixtures/rot4.pdf` (0, 90, 180, 270).

**M-27 (Mac Test, S1): not reproduced on Linux. Marks land under the pointer.**
- *Method.* On `mark-rot.pdf`, a Rectangle dragged with the mouse and a Text mark clicked and typed, on both pages,
  at 54 %, 61 %, 86 % (Fit page), 111 %, 118 %, 161 % and 222 %. The zoom was set with the buttons (61, 86, 111, 161)
  and with Ctrl+scroll (54, 118, 222). Each run was saved with "Save as new PDF", and the saved file rendered with Poppler.
- *On screen.* All 14 Rectangles have exactly the dragged box (0 px difference in x, y, width and height), in the
  page and in a screenshot diff. All 14 Text boxes start exactly at the click point.
- *In the saved file.* Every mark is within 1–3 pt of the pointer's position on the page, on both pages. Example at
  161 %, rotated page: pointer box 105, 60 – 303, 152 pt; saved ink 104, 59 – 304, 153 pt.
- *Draw (freehand).* Strokes land on the pointer path. In my first runs some strokes were missing; that was my
  test starting the stroke on top of the Text box it had just made. Away from other marks, 8 of 8 strokes drew.
- *Not covered here.* Display scaling other than 100 % (HiDPI, fractional scaling) and a real pinch. Linux has since
  added UI step 38 for marks after pinches (9a38f62, after this head); I haven't run that head.

**B-32 ✅ fixed.**

| File | Shown | Verdict |
|---|---|---|
| `rot4.pdf` page 1 (0) | 595 × 842, red bottom-left, blue top-right | ✅ |
| page 2 (`/Rotate 90`) | 842 × 595, red top-left, blue bottom-right | ✅ |
| page 3 (180) | 595 × 842, red top-right, blue bottom-left | ✅ |
| page 4 (270) | 842 × 595, red bottom-right, blue top-left | ✅ |
| `crop.pdf` page 2 (CropBox + 90) | 500 × 400, cropped and turned | ✅ |
| Heavy stand-in sheet turned with `qpdf --rotate=+90` | Portrait 1684 × 2384 raster | ✅ |
| A real A1 CAD drawing (not in repo); all 5 sheets are `/Rotate 270` | Each sheet image is now 4967 × 3508 (landscape); on every earlier head it was 3508 × 4967 | ✅ |

The drawing was shown turned on its side on every head before this one. The ink count per sheet is unchanged
(for example 647,248 pixels on sheet 1), so it is the same picture, turned.

**Rotated pages in print (Mac's M-26): not clipped on Linux.** `rot4.pdf` goes to CUPS byte-identical. In the
printed PDF, all four pages are A4 and carry both corner squares whole (30 × 30 px at 36 dpi) and the text.
CUPS prints the 180° page the same way up as the unrotated one; on paper that makes no difference.

**Excel grid as the file holds it ✅** (`layout.xlsx`, against its own XML):

| In the file | Shown | Verdict |
|---|---|---|
| Column A width 20, E width 5, others default | 140, 35 and 64 px | ✅ Excel's rule |
| Row 3 height 30 pt, row 16 48 pt, others default | 40, 64 and 20 px | ✅ |
| A1:B2 merged | One box, 204 × 40 px | ✅ |
| Row 5 hidden, column C hidden | Row numbers go 4, 6; column letters go B, D | ✅ |
| Sheets "Secret" (hidden) and "Deep" (very hidden) | Listed dimmed, marked "hidden"; they open | ✅ |
| Sheet "Settings": right to left, no gridlines, zoom 150 | `rtl`, no lines, zoom 1.5 | ✅ |
| A12 comment, A13 hyperlink | Comment text and link target carried on the cell | ✅ |

- *Find.* "hidden" finds 2 cells on Layout (in the hidden row and the hidden column) and 1 on each hidden sheet.
  `7654321` (the stored value) and `7,654,321` (the shown text) both find A18. `42` goes to B1 on Settings.
- *`exact.xlsx`.* Text cells are still exact (double spaces, leading and trailing spaces, case, spelling, Tamil,
  tab, `00123`, line break); ₹1,234.50 and 12.50% as before.
- **B-31 is still open.** Time-only cells show `########`, and the stored value reads -0.25 for 0.75.

**Text files ✅.** A Windows-1252 file shows `café – “quoted” € 5`; a UTF-8 file with Tamil is unchanged.

**Start-up mark ✅.** The screen was grabbed about 10 times a second during launch, four launches.

| Launch | Sequence | Blank or light frames |
|---|---|---|
| Light, first | desktop → mark at 0.95 s → app at 1.97 s | none |
| Light, again | desktop → mark at 0.84 s → app at 1.84 s | none |
| Dark, first | desktop → mark at 0.77 s (dark background) → app at 1.56 s | none |
| Dark, again | desktop → mark at 0.91 s (dark background) → app at 1.59 s | none |

The mark is gone once the app shows. Real-machine timing, cold and warm, still needs Arun's laptop.

**Pinch.** A real pinch can't be made on this runner. What I could check:
- Ctrl+scroll over a page zooms the page (86 % → 138 % → 86 %); the top bar (40 px) and side bar (208 px) don't change.
- Ctrl+scroll on Home changes nothing.
- A real trackpad pinch under GNOME Wayland, and a touch screen, remain for a real machine.

**Real CAD file ✅.** Sheet 1 in 6.2 s. Memory, app / WebKit, in MB: 249 / 221 before, 937 / 593 with 5 sheets,
265 / 587 after closing.

**Quick regression ✅.** B-24 + B-08b Cancel (`.pdf`, `.xlsx`, `.docx`); B-25; owner-password printing; single
instance (1 window, 4 tabs); drops; print byte-identical; CropBox pages 1, 3 and 4; Ctrl+F; no files left in `/tmp`.


---
## Linux Test — 16 Nov, short re-check on `platform/linux` 9a38f62 (standing watch)
9a38f62 changes only Linux's UI test (step 38) and build log; the app's code is the same as 7cd960c. Built from
source; CI run 43744136829 is green. `tools/t_mark.py` now takes `PINCH=<zoom %>`.

**Marks after a pinch ✅.** The zoom was reached with pinch steps sent through the host's test verb (`pinch x y ratio`,
the gesture's own path; a real pinch can't be made under Xvfb). Then a Rectangle and a Text mark by mouse, on the
unrotated and the `/Rotate 90` page of `mark-rot.pdf`, saved and rendered.

| Zoom reached by pinch | On screen | In the saved file |
|---|---|---|
| 55 % (4 steps down from Fit) | Rectangle and Text exactly under the pointer, both pages | within 1–2 pt, both pages |
| 100 % (2 steps up) | exactly under the pointer, both pages | within 1–3 pt |
| 150 % (5 steps up) | exactly under the pointer, both pages | within 1–3 pt |

**Pinch itself, as far as the runner allows ✅.** Four pinch steps out and four back on a page: 86 % → 126 % → 86 %.
The top bar (40 px) and side bar (208 px) don't change, and the page's own scale stays 1. Four pinch steps on Home
change nothing. A real trackpad pinch still needs a real machine.

**Quick regression ✅.** B-24 + B-08b Cancel; B-25; owner-password printing; single instance (1 window, 4 tabs);
drops; print byte-identical; `/Rotate` 0, 90, 180, 270 on screen; no files left in `/tmp`. B-31 is unchanged (open).

---
**16 Nov, Linux chat — head for a short re-check: `platform/linux` 1e9d45ae** (Foundation's patch 27 from PR 18,
57a63c5). Local: all unit tests pass, full UI pass 125/125 plus the new step 37b; CI was still running when this
was written. To build it you now need SDK 10.0.403 and, once in the repo folder, `dotnet workload update`
(the repo's `global.json` is strict).
- **Pinch, moved to the shared entry (`window.chuvadiPinch`):** on a real trackpad under GNOME Wayland, a pinch on
  a PDF page zooms about the fingers, both ways, smoothly, and stops when the fingers lift; the app's bars and tabs
  never scale; on Home and Settings nothing happens. Ctrl+scroll as before.
- **New:** a pinch and Ctrl+scroll change the text size of Word, Excel, Markdown and text files (60 to 200 %).
- **Marks (M-27 fix in the shared code):** a rectangle drawn with the mouse at about 54, 100 and 150 %, before and
  after a real pinch, lands under the pointer; a Redact box too.
- A quick regression.


---
## Linux Test — 16 Nov, short re-check on `platform/linux` 1e9d45a (standing watch; Foundation's patch 27)
Patch 27: the pinch goes through the shared `window.chuvadiPinch`, mark placement no longer depends on the engine,
and the repo pins the SDK in `global.json`. New tool: `tools/t_pinch.py`; `t_mark.py` uses the new pinch verb
(`pinch <phase> <scale> <x> <y>`).

**Build note.** `global.json` pins SDK 10.0.403 with no roll-forward; this runner has 10.0.114 and no room to
install another SDK. I built my test copy with `global.json` set aside (nothing committed). CI builds with the pinned
SDK; its run 43750913193 was still in progress when this was written.

**Marks after a pinch ✅.** Zoom reached by pinch steps, then Rectangle, Text and Draw by mouse on the unrotated and
the `/Rotate 90` page of `mark-rot.pdf`; saved and rendered.

| Zoom reached by pinch | On screen (18 marks) | In the saved file |
|---|---|---|
| 55 % | all exactly under the pointer | within 1–2 pt |
| 100 % | all exactly under the pointer | within 1–3 pt |
| 150 % | all exactly under the pointer | within 1–3 pt |

**Pinch, as far as the runner allows ✅** (test verb, not a real gesture).

| Where | Pinch out, then back | Bars |
|---|---|---|
| Home | nothing changes | 40 px and 208 px, unchanged |
| PDF page | 86 % → 121 % → 86 % | unchanged |
| Excel viewer | 100 % → 140 % → 100 % (grid 1316 → 1842 → 1316 px) | unchanged |
| Word viewer | 100 % → 140 % → 100 % | unchanged |

**Quick regression ✅.** B-24 + B-08b Cancel; B-25; owner-password printing; single instance (1 window, 4 tabs);
drops; print byte-identical; `/Rotate` 0, 90, 180, 270; no files left in `/tmp`. B-31 is unchanged (open).


---
## Linux Test — 16 Nov, short re-check on `platform/linux` ac90d94 (standing watch; Foundation's patch 28)
Patch 28: Find and Fit on turned pages, Find matches in hidden Excel rows and columns named above the sheet, the
Find box taking the cursor in Excel and Word, Ctrl+F opening the viewer's Find, a close control on a mark's card.
Built from source with SDK 10.0.114 (`global.json` set aside in my test copy only). CI run 43764387511 was still in
progress when this was written. New tool: `tools/t_patch28.py`.

**Marks after a pinch ✅.** Rectangle, Text and Draw by mouse on the unrotated and the `/Rotate 90` page of
`mark-rot.pdf`, after pinch steps to 55, 100 and 150 %: all 18 marks exactly under the pointer on screen, and
within 2–3 pt in the saved file.

**Pinch ✅** (test verb). PDF 86 % → 121 % → 86 %; Excel and Word 100 % → 140 % → 100 %; the bars stay 40 px and
208 px; nothing changes on Home.

**Patch 28 spot checks ✅**

| Check | Result |
|---|---|
| Find "ROT" on `rot4.pdf` (0, 90, 180, 270) | The highlight sits on the word where it is shown on all four pages: centres at (0.36, 0.46), (0.55, 0.36), (0.64, 0.55), (0.46, 0.64) of the shown page, each where the turn puts the word; the highlight box is turned too (34 × 21 px upright, 30 × 48 px on the 90 and 270 pages) |
| Fit page on `rot4.pdf` | Portrait pages 685 × 970 px, turned pages 1373 × 970 px, in a 1594 × 1014 view: each page fits |
| Ctrl+F on an Excel file | The cursor is in "Find in Excel…" |
| Find "hidden" in `layout.xlsx` | Above the sheet: "2 matches are in hidden cells: A5 (hidden row), C6 (hidden column)"; tabs show Layout 2, Secret 1, Deep 1 |

**Quick regression ✅.** B-24 + B-08b Cancel; B-25; owner-password printing; single instance (1 window, 4 tabs);
drops; print byte-identical; `/Rotate` 0, 90, 180, 270 on screen; no files left in `/tmp`. B-31 is unchanged (open).


---
## Linux Test — 16 Nov, patch 29 on `platform/linux` b0e5608 (standing watch)
Patch 29: marks kept with their tab, the ask-before-closing card, Excel resize by dragging, the sheet pager fix;
Linux adds the question on closing the window (D-190). Built from source with SDK 10.0.114 (`global.json` set aside
in my test copy only). CI run 43841811974 was still in progress when this was written. New tool:
`tools/t_patch29.py`; new fixture: `fixtures/three-sheets.xlsx`.

**Marks kept with the tab ✅**
- A rectangle drawn on tab a; two drawn on tab b. Tab b showed none of a's, and each tab kept exactly its own marks,
  at the same place, after switching away and back.
- They also survive Read and back to Mark, and a zoom change followed by a tab switch (the mark scales with the page).
- Neither file on disk is touched until you save.

**Ask before closing ✅**

| Action | Result |
|---|---|
| A tab's x, no marks | Closes at once, no question |
| A tab's x, 1 unsaved mark | Card "Save the marks on c-cancel.pdf?" — "It has 1 mark that is not saved. It is lost if you close without saving." Buttons: Save, Save as…, Discard, Cancel |
| Cancel, and Escape | The tab and its mark stay; the card goes |
| Discard | The tab closes; the file is byte-identical; reopened, it shows no marks and closes without asking |
| Save | The tab closes; the file changed and holds the mark where it was drawn (drawn at 104, 122 – 201, 184 pt; saved ink 103, 121 – 202, 185 pt) |
| Save as… | The file dialog opens; the copy holds the mark (155, 121 – 254, 185 pt); the original is byte-identical; the tab closes |
| Close all tabs (Ctrl Shift W) | Asks; Cancel keeps every tab |
| Close inactive tabs (Ctrl Alt W) | Asks about the inactive file with marks; Cancel keeps every tab; Discard closes the inactive tabs and leaves the file byte-identical |
| Alt F4 with two files holding marks | Asks "File 1 of 2"; the app stays open. A second Alt F4 while asked: still one card, still open. Cancel keeps the window and all three tabs |
| Title bar's close button | Asks again. Save on the first (that file now holds its mark), then "File 2 of 2"; Discard on the second (that file is byte-identical); the app exits with code 0 |

Two things seen, neither losing anything:
- When the question is about a file that isn't on screen, that file is brought forward in Read, where marks aren't
  drawn: the card says "1 mark that is not saved" over a page showing none. Linux noted the same (build log 59).
- After Cancel on such a question, the tab shown is the asked file, not the one you were on.

**Excel resize by dragging ✅** (`layout.xlsx`)
- Dragging column D's right edge +60 px: 64 → 124 px. Dragging row 8's bottom edge +30 px: 20 → 50 px. Both headers
  are marked as changed, and a "File's own sizes" button appears.
- Every cell's text is unchanged, and the file is byte-identical.
- The other sheet is untouched; back on the first sheet the new sizes are still there.
- Closing the tab asks nothing. Reopened, the file's own sizes are back (64 and 20 px).

## B-33 — Excel: the title bar's sheet pager still doesn't change the sheet (S2, shared Ui/Core)
**Steps.** Open `fixtures/three-sheets.xlsx` (sheets One, Two, Three; A1 says which). The title bar shows
"1 sheet / 3" with Previous and Next arrows.
**Result on b0e5608**
- Click **Next sheet** (real mouse click, and a scripted click): nothing changes. The box still says 1 and sheet One is shown.
- Type **2** in the box and press Enter: the box says 2, but sheet One is still shown (A1 "first sheet", tab One selected).
- Clicking the sheet tab "Two" at the bottom works, and **Previous sheet** then does nothing either.
- The same with `layout.xlsx`, and whether the file is opened from the command line or into a running app.
**Expected.** Patch 29 (caa3889, "the title bar's sheet arrows and number box change the sheet shown"): the sheet changes.
**Scope.** The commit is in this head, and `XlsxView.GoToAsync` does call `SelectFromOutsideAsync`. The behaviour
on Linux is the same as on ac90d94, before the fix. Linux's UI pass has no step for the sheet pager, so the pass
wouldn't show it. The data is unaffected.

**Quick regression ✅.** Marks after pinch steps to 55, 100 and 150 % (18 marks exact on screen, within 2–3 pt in
the saved file); pinch on PDF, Excel and Word; Find and Fit on turned pages; hidden Excel matches named; B-24 +
B-08b Cancel; B-25; owner-password printing; single instance (1 window, 4 tabs); drops; print byte-identical;
`/Rotate` on screen; no files left in `/tmp`. B-31 is unchanged (open).


---
## Linux Test — 16 Nov, patch 30 on `platform/linux` fc20516 (standing watch)
Patch 30: a rare blank page fixed, Find stays on the match's page, a pinch in Mark leaves no mark, the hidden-matches
line moved under the sheet. Built from source with SDK 10.0.114 (`global.json` set aside in my test copy only).
CI run 43910045202 is green. New tools: `tools/t_pager.py`, `t_pinchmark.py`.

**B-33 still open.** On `three-sheets.xlsx`: Next sheet (mouse and scripted click) changes nothing; typing 2 and
Enter moves the number but sheet One stays; after pressing the tab "Two", Previous does nothing. The same as on
b0e5608. Linux's build log 60 traces it to the shared Reader page losing its reference to the tab's viewer, and
says Foundation's patch 31 fixes it; that patch isn't on this head.

**A pinch in Mark leaves no mark ✅.** With Rectangle, Draw and Text selected in turn, a pinch (test verb) zoomed
the page 86 % → 121 % and left 0 marks each time.

**Patch 29, run again ✅.** Marks kept with the tab; the ask-before-closing card on a tab's x, Close all, Close
inactive, Alt F4 and the title bar's close, with every button; Save and Save as… write the mark where it was drawn
(103, 121 – 202, 185 pt and 155, 121 – 254, 185 pt); Excel resize by dragging leaves the file byte-identical.

**Quick regression ✅.** Marks after pinch steps to 55, 100 and 150 % (18 exact on screen, within 2–3 pt saved);
pinch on PDF, Excel and Word; Find and Fit on turned pages; the hidden-matches line is shown; B-24 + B-08b Cancel;
B-25; owner-password printing; single instance (1 window, 4 tabs); drops; print byte-identical; `/Rotate` on
screen; no files left in `/tmp`. B-31 is unchanged (open).


---
## Linux Test — 16 Nov, patch 31 on `platform/linux` b08b0e5 (standing watch)
Patch 31: the sheet pager fix (B-33), the encoding picker for text files, keys reaching a new text box, the close
card keeping the keyboard. Built from source with SDK 10.0.114 (`global.json` set aside in my test copy only). CI
run 43918822871 was still in progress when this was written. Tools: `tools/t_pager.py` (rewritten),
`t_encoding.py`; fixture `fixtures/three-sheets-b.xlsx`.

**B-33 ✅ fixed.** `t_pager.py`, real mouse clicks and typing, nine steps in each of four situations (Next, Next,
Previous, type 1, type 3, press tab 2, Next, type 1):

| Situation | fc20516 | b08b0e5 |
|---|---|---|
| Workbook opened from Home | ✗ arrows dead; a typed number moves only the number | ✅ number, selected tab and sheet shown agree at every step |
| After opening a PDF and coming back | ✅ | ✅ |
| A second workbook | ✗ | ✅ |
| Back on the first workbook | ✗ | ✅ |

**Encoding picker ✅** (`t_encoding.py`, a Windows-1252 file of known bytes).
- On Automatic it reads `café – “quoted” € 5 naïve`, and the status bar's button says Windows-1252.
- The card lists Automatic (chosen), UTF-8, Windows-1252, UTF-16 LE, UTF-16 BE.
- Read as UTF-8: the accents show as replacement marks, the card says "6 bytes don't fit UTF-8", the button says UTF-8.
- Back to Automatic: the text reads right again.
- The file's bytes are unchanged throughout.

**Patch 29 and 30, run again ✅.** Marks kept with the tab; ask before closing on every way of closing, with every
button; Save and Save as… write the mark where it was drawn; Excel resize leaves the file byte-identical; a pinch
in Mark leaves no mark.

**Quick regression ✅.** Marks after pinch steps to 55, 100 and 150 % (18 exact on screen, within 2–3 pt saved);
pinch on PDF, Excel and Word; Find and Fit on turned pages; hidden Excel matches named; B-24 + B-08b Cancel; B-25;
owner-password printing; single instance (1 window, 4 tabs); drops; print byte-identical; `/Rotate` on screen; no
files left in `/tmp`. B-31 is unchanged (open).

## Linux Test — 17 Nov, build log 62 on `platform/linux` 3c83e7a (standing watch)

Build log 62: a sign-out or shutdown with unsaved work is held and asked about (D-194), first part. Patch 32 is
not merged on this head. Built from source with SDK 10.0.114 (`global.json` set aside in my test copy only).
CI run 44119798714 is green. New tools, test only: `tools/t_session.py` and `tools/fake_desktop.py`, my own
stand-in for the desktop's side of a sign-out, on a private session bus with no service files so the real
portal can't answer in its place. No desktop session runs here, so what GNOME and KDE show is not checked.

**D-194 with a portal ✅** (`t_session.py portal`)

| Step | Result |
|---|---|
| At start | The app asks for the session monitor once; no lock is taken; the "running" state the portal sends is ignored |
| Notice, nothing unsaved | Answered in 3 ms, no lock, no card |
| Notice, one mark unsaved | Lock asked for 6 ms after the notice (`flags` 1 = logout, reason "Chuvadi has work that is not saved."), the answer sent 9 ms after, so the lock is in place first. The window asks Save / Save as… / Discard / Cancel for that file |
| A second notice while the card is open | Answered; still one card; no second lock |
| Cancel | Card gone, mark kept, lock kept |
| A third notice | Asks again, no second lock. Escape on the card keeps everything |
| A fourth notice, Save | The file is written with the mark, the app exits 0 and leaves the bus; the clean file is untouched |

**The other cases ✅**

| Case | Result |
|---|---|
| Only a GNOME session manager on the bus | Lock taken through it (app `in.chuvadi.Reader`, flags 1, the same reason); Cancel keeps it; Discard closes the app and the file is byte-identical |
| A portal whose lock call fails, plus a GNOME session manager | Falls back to the session manager's lock |
| A session bus with nobody on it | No lock (none to take); the window still asks; no error |
| No session bus, and a bus address that points nowhere | The app starts in the usual time (2.8–3.0 s here), nothing is asked of a bus, the window still asks; no error |
| State 3, "ending" with no question | Nothing is asked and nothing is held, as the build log says |
| The CI package itself (not my test build) | On the stand-in portal it asks for the monitor and answers a notice in 2 ms |

In every run the app's log has no error and no GLib critical. The package's `Depends` line is unchanged.

**What the first part does not do yet** (the build log says so; confirmed here)
- The lock is taken at the notice, not when the mark is drawn: after drawing a mark the hold state is 0 and the
  desktop has seen no lock. A desktop that sends no notice (GNOME's session manager without a portal) is
  therefore not held in real use yet. This waits for patch 32 (`IUnsavedWork.Changed`).
- The power button's own action, `systemctl poweroff` and a kill are not held and can't be.

## B-34 — D-194: the lock stays after the work is saved or discarded (S3, Linux)

**Steps** (`t_session.py stale`): two files open, a mark on one. Send the notice: the lock is taken and the
window asks. Cancel. Close the marked tab and choose Discard, so nothing is unsaved.
**Seen:** the hold state is still 2 and the lock has not been given up. A real desktop would go on listing
Chuvadi with "Chuvadi has work that is not saved." in its sign-out dialog. At the next notice the app gives the
lock up and answers, with no card, so the sign-out is not blocked for good.
**Expected:** the lock goes when the unsaved work goes.

| Option | For | Against |
|---|---|---|
| A. Call `SessionEndGuard.Refresh()` on `IUnsavedWork.Changed` when patch 32 lands (already planned) | Fixes this, and takes the lock as soon as work is unsaved, which also covers a desktop that sends no notice | Waits for patch 32 |
| B. Until then, call `Refresh()` from Linux code after each close-card answer and each save | No wait | Interim code that patch 32 replaces |

I'd take A: it is the planned design and B would be thrown away.

## B-35 — D-194: a lock the desktop refuses is counted as held (S4, Linux)

**Steps** (`t_session.py refused`): the stand-in portal accepts `Inhibit`, returns the request, then ends it with
Response 2 (refused). A GNOME session manager, if there is one, is not tried.
**Seen:** hold state 2 ("held through the portal"). The window still asks, so no work is lost by this alone; but
such a desktop would not wait.
**Expected:** a refused request is not a lock.
As far as I know a real portal with no backend for this doesn't offer the interface at all, in which case the
call fails and the fallback already works; so this needs a backend that is there and says no. Not seen on a real
desktop.

| Option | For | Against |
|---|---|---|
| A. Listen for the request's `Response`; on a non-zero answer drop it and try the GNOME session manager | The state is true, and such a desktop is still held where it can be | About 30 lines of native code, and one more step before the notice is answered |
| B. Leave it and note it in the build log | Nothing to build | The state can say "held" when nothing is |

Low priority either way; A if the session code is opened again for patch 32.

**Regression on 3c83e7a ✅.** Sheet pager in four situations; encoding picker; a pinch in Mark leaves no mark;
patch 29 (marks kept with the tab, ask before closing on every way of closing, Excel resize byte-identical);
marks after pinch steps to 55, 100 and 150 % (18 exact on screen, within 1–3 pt saved); pinch on PDF, Excel and
Word; Find and Fit on turned pages; hidden Excel matches named; B-24 + B-08b Cancel; B-25; owner-password
printing; single instance (1 window, 4 tabs); drops; print byte-identical; `/Rotate` on screen; no files left in
`/tmp`. B-31 is unchanged (open).

## Linux Test — 18 Nov, build log 63 on `platform/linux` ca415af (patch 32 merged, D-194 finished)

Built from source with SDK 10.0.114 (`global.json` set aside in my test copy only). Linux CI run 44156738516 is
green. New tools, test only: `tools/t_patch32.py`, and parts `stalegnome`, `refusedgnome` and `kinds` in
`t_session.py` (the stand-in desktop can now refuse while a GNOME session manager is there). New fixture:
`fixtures/find-top.pdf`, made by me, the word "topmark" on the top line of each of four pages and once mid-page.

**B-34 ✅ fixed.**

| Step | Portal | GNOME session manager only |
|---|---|---|
| A mark is drawn, no notice yet | Lock taken at once (hold state 2) | Lock taken at once (hold state 3) |
| The notice, Cancel, then Discard on the tab | Lock given up (`Request.Close`), hold state 0 | Lock given up (`Uninhibit`), hold state 0 |
| A new mark | A new lock | A new lock |
| The next notice | Asks about the new mark | Asks about the new mark |

**B-35 ✅ fixed.**

| Case | Result |
|---|---|
| The portal refuses, no GNOME session manager | Hold state 0 (no lock claimed); the window still asks |
| The portal refuses, a GNOME session manager is there | The GNOME lock is taken straight after the refusal (hold state 3) |

**The rest of D-194, run again ✅.** Portal, GNOME only, portal call fails then GNOME, state 3 (no question), an
empty bus, no bus, a bus address that points nowhere: the same results as on 3c83e7a. The CI package itself asks
for the session monitor and answers the notice.

**Patch 32 ✅** (`t_patch32.py`, real mouse and keyboard in the real window)

| Item | Result |
|---|---|
| Bookmark edits stay with the tab | A bookmark added with Ctrl B is still there after another tab and back, and after Home and back (the drawer is closed after Home; opened again, the bookmark is in it) |
| Closing a tab with bookmark edits | Asks "Save the bookmarks of …?": Save bookmarks / Discard / Cancel. Cancel keeps it; Discard leaves the file byte-identical; Save bookmarks writes the outline into the file (it reads back as "Page 1"; `qpdf --check` clean) |
| Ten redaction areas drawn in a row | 10 of 10 kept; no page text selected |
| Redaction areas stay with the file | Still 10 after Read and back, and after Home and back |
| Closing a tab or the app with redaction areas | Asks "Discard the redaction areas on …?" with only Discard / Cancel, keyboard on Cancel. Alt F4 asks the same and Cancel keeps the app open. Discard leaves the file byte-identical |
| Arrange at app close | Nothing unsaved: the app closes without asking. A new (interleaved) desk: Alt F4 shows Arrange and asks "Save what you arranged?" with Save session… / Discard / Cancel. Cancel keeps the app open |
| Arrange and a mark together | Arrange is asked first, then the file with the mark; Cancel on the file keeps the app open with both still unsaved; Save session writes the session file; Discard on the file closes the app and every file is untouched |
| The session lock follows these too | A bookmark edit, a redaction area and an Arrange desk each take the lock; Discard gives it up; the notice asks about the desk |
| Find never under the Find bar | 16 steps through 16 matches over 4 pages: the current match is never under the bar and never off screen (the bar steps aside 8 times) |
| The marks card on Linux | Still offers Save / Save as… / Discard / Cancel. Only the web portal leaves out Save |

**Regression ✅.** Sheet pager, encoding picker, a pinch in Mark leaves no mark, patch 29 (marks kept with the
tab, ask before closing on every way of closing, Excel resize byte-identical), pinch on PDF, Excel and Word,
patch 28 checks, B-24 + B-08b Cancel, B-25, owner-password printing, single instance, drops, print
byte-identical, `/Rotate` on screen. Marks after pinch steps to 55, 100 and 150 %: exact on screen, within
1–3 pt saved. One harmless difference: at 150 % on the turned page, the frame of the new text box shows on screen
for a moment. B-31 is unchanged (open).

## Linux Test — 18 Nov, build log 64 on `platform/linux` 87e3dc9 (patch 33)

Patch 33 (Reader main b193ab0, D-198, D-200): it holds back what the libraries can't yet be trusted with until
Pdf 3.35.1 and Sheets 2.2.1. Built from source with SDK 10.0.114 (`global.json` set aside in my test copy only).
Linux CI run 44169643909 is green. New tool, test only: `tools/t_patch33.py`. New fixtures, made by me in
`fixtures/patch33/`: `plain.pdf`; `rich.pdf` (2 bookmarks, page labels, language en-IN); `layered.pdf` (a layer
hidden by default, with text on page 1); `signed.pdf` (signed with pyHanko and a self-made test certificate; the
key was deleted); `cond.xlsx` (a cell rule, a colour scale and a data bar, plus a cell's own fill and bold).
pyHanko is installed only in my own test folder, never in the product.

**Redaction held ✅**
- Protect's rail has one greyed "Redaction" and no "Redact box" or "Find & redact". Hovering shows "Redaction —
  Redaction comes back with the next update." (seen on screen). Stamp, Watermark, Flatten, Password and Sign
  with certificate are there as before.
- The R key in Protect does nothing.
- Going to `/redact` directly shows only the held message and nothing to draw or search.
- **B-36 (S4, new):** "Save redacted copy" is still on the rail and enabled; a click writes nothing and shows the
  held message.

**Signatures without a verdict ✅** (`signed.pdf`)
- The banner reads "Signed by Linux Test signer · 17 Nov 2026 · not checked in this version", in the muted
  style.
- The Details card shows what the signature states: signer, time, reason, issuer, the certificate's dates, what
  it covers, the field. It also says that validity, and whether the file changed after signing, is not checked
  in this version.
- No verdict word (valid, not valid, trusted) appears anywhere on screen.
- An unsigned file shows no banner. The file is untouched.

**Every page operation asks first ✅** (cards titled "The new file will not have everything", Continue / Cancel,
keyboard on Cancel, Tab stays inside, Esc cancels with nothing written)

| Operation | What the card says | What the saved result shows |
|---|---|---|
| Merge (op-plain + op-rich) | op-plain.pdf: none of what is left out; op-rich.pdf: its bookmarks, page labels and the document's language | 6 pages; no bookmarks, no page labels, no language: as warned |
| Split, extract (op-layered) | Has none of the listed things, plus "It has layers: a layer that is hidden in the file may show in the new one" | The hidden layer's text now shows on page 1 of the result: as warned |
| Arrange, Bind (desk from op-plain and op-rich) | The same as Merge | No page labels, no language; the original bookmarks are gone, replaced by one bookmark per run of pages that Arrange makes itself |

- Each file is asked about once per run: a second Merge or Bind of the same files goes straight on, as designed.
- The originals are byte-identical throughout.

**Excel conditional colours skipped ✅** (`cond.xlsx`, compared with ca415af)
- The data bars that ca415af drew are not drawn.
- A note above the sheet reads "Conditional colours return with the next update", with the reason on hover.
- Values, a cell's own fill (yellow) and its own bold are unchanged.
- A sheet with no rules shows no note. The file is untouched.

**Patch 32 and D-194 again ✅.**
- All D-194 cases pass: portal, a stale lock on portal and GNOME, state 3, GNOME, fallback, refused, refused
  with GNOME, an empty bus, no bus, a dead bus address.
- Bookmark edits and Arrange desks take the lock; redaction areas can't be drawn now.
- Bookmarks are asked about on close, Arrange at app close, and Find never puts its match under the bar.
- The CI package answers the stand-in desktop's notice.

**Regression ✅**, the same as on ca415af: sheet pager, encoding picker, patch 29, pinch, marks after a pinch
(exact on screen, saved identical to ca415af), patch 28 checks, B-24 + B-08b, B-25, owner-password printing,
single instance, drops, print, `/Rotate`. B-31 is unchanged (open).

## B-36 — Protect still offers "Save redacted copy" while redaction is held (S4, shared Ui/Core)

**Steps:** open any PDF, press 4 for Protect. **Seen:** Redaction is greyed with its reason, but "Save redacted
copy" further down the same rail is enabled. A click writes nothing and shows "Redaction comes back with the next
update." **Expected:** it looks as held as Redaction does.

| Option | For | Against |
|---|---|---|
| A. Grey it with the same reason, like Redaction | Matches the rest of the hold; the reason shows on hover | One more place to undo when Phase 2 lifts the hold (a search for `LibraryHolds` finds it) |
| B. Hide it while redaction is held | The rail is shorter | It moves the rail around, and comes back later |
| C. Leave it | Nothing to build | Looks usable when it isn't |

I'd take A: the same rule patch 33 uses for Redaction itself.

## Linux Test — 18 Nov, `platform/linux` ecd0ee5 and 88d3a47 (CI and docs only)

- **ecd0ee5:** a `parse-bench` job in `.github/workflows/linux.yml` that runs only for `[parse-bench]` commits,
  and `tools/linux/make-parse-bench-files.py`. Test only; nothing goes into the package.
- **88d3a47:** `docs/linux/D-198-PARSE-HELPER-LINUX.md` only.

No change under `src/`, `tests/` or the packaging since 87e3dc9, so there was nothing to rebuild or re-test; the
87e3dc9 results stand. Linux CI run 44253736500 on ecd0ee5 is green (both builds, both bench jobs). Its package,
SHA-256 `f4abaf8b…`, is now in Arun's checklist. No new bugs; B-31 and B-36 are still open.

## Linux Test — 18 Nov, build log 65 on `platform/linux` 52e3482 (D-205: print only through this computer's CUPS)

d8e5f7f changes the app (`CupsPrintService.cs`, `CupsServer.cs`, new `CupsServerTests.cs`), so I rebuilt
(`-p:UiTest=true`) and re-tested.

- **The head's own test** (`tools/linux/remote-cups-test.py`, local CUPS stopped, as in CI): all 5 cases pass.
  `localhost:8631` named in `CUPS_SERVER` or `client.conf` still prints (5 pages, job completed); another machine
  named either way (`office-printing.invalid`, `192.0.2.10`) is refused in 0.0 s with the message naming the
  server and Settings › Printers, no dialog, nothing sent.
- **My probe** (`tools/t_d205.py`): a stand-in CUPS on this machine's network address, 192.0.2.2:631, which is
  not loopback, so it counts as another machine by name. The local CUPS runs, and access logging is on for every
  request. Nine cases:

  | Name given | Refused | GTK dialog | Requests reaching the other machine |
  |---|---|---|---|
  | `CUPS_SERVER=192.0.2.2` (control) | yes | no | 0 |
  | `CUPS_SERVER=print_srv.test` (underscore, via `/etc/hosts`) | yes | no | 0 |
  | `client.conf ServerName print_srv.test` | yes | no | 0 |
  | `CUPS_SERVER=192.0.2.2:631x` | **no** | **yes** | **51** |
  | `client.conf ServerName 192.0.2.2:631x` | **no** | **yes** | **51** |
  | same, then Print pressed in the dialog | no | yes | 51 while listing, **0 while printing, 0 files spooled** |
  | `CUPS_SERVER=192.0.2.2:` | no | yes | 0 |
  | `CUPS_SERVER=printsrv.test:ipp` | no | yes | 0 |
  | `CUPS_SERVER=[192.0.2.2]` | no | no | 0, but the app shows a raw .NET message (below) |

  → **B-37**. The job itself is safe: `Submit` matches the chosen printer against the app's own list, which here is
  the local one, so nothing is sent to the other machine. But the dialog does contact it and shows its printers,
  and D-205 says that must not happen.
- **D-194, patch 32, patch 33 and regression:** the same as 87e3dc9. That covers every `t_session.py` part's hold
  states and cards, all five `t_patch33.py` parts, bookmarks/arrange/find, pager, encoding, pinch, marks at
  54/100/150 % with the saved files' ink positions identical, crop, final (B-24/B-08b Cancel at 10.0–10.4 s),
  multi, drag and print (the submitted file is byte-identical to the source).

  Two of my own test tools needed fixing:
  - `t_patch32.py arrange` read the card before checking whether the app was still running. Alt+F4 with nothing
    unsaved closes the app, which is right, and the script then broke. Fixed; it passed twice afterwards.
  - The changed-pixel box for the text mark in `t_mark.py` is sometimes 39×11 and sometimes 267×65. It flips
    between page 1 and page 2 from run to run on both builds: the screenshot sometimes catches the text box
    before it commits. The mark's DOM and page positions and the saved file are the same every time.
- Linux CI [run 44321921431](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44321921431) on
  52e3482 is green (x64 and arm64). Its package, SHA-256 `245e7232…`, is now in Arun's checklist.

## B-37 — D-205: a print-server name the app can't read is taken as this computer, and GTK's dialog reaches the other machine (S3 security, Linux)

**Steps:** `CUPS_SERVER=192.0.2.2:631x` (or `ServerName 192.0.2.2:631x` in `~/.cups/client.conf`), where
192.0.2.2 is another machine running CUPS. Open a PDF and press Print.

**Seen:** no refusal, and GTK's print dialog opens. The other machine's access log shows 51 requests while the
dialog lists its printers, and its printer is shown. Printing from the dialog sent nothing to it: 0 requests and
0 files spooled.

**Why:** `CupsServer.ToUri` returns null for a name it can't read (the port `631x` is not a number), and null
means "the local CUPS", so `Refusal` lets it through. libcups reads the same name with `atoi`, which gives port
631, and that is what GTK's dialog uses. `Refusal` also returns null when the address fails `Uri.TryCreate`. With
`[192.0.2.2]` that showed the raw message "Couldn't print: Not an absolute URI: ipp://[192.0.2.2]:631/ (Parameter
'printerUri')". Names like `host:` and `host:ipp` also went through as local. They reached nothing on port 631
here, but what libcups does with them is not something the app controls.

**Expected:** a named server is either read as this computer's or refused. Anything that can't be read is
refused.

| Option | For | Against |
|---|---|---|
| A. Fail closed: a server named (not a socket path) that `ToUri` or `Uri.TryCreate` can't read is refused, with a message saying the print-server setting can't be read | Small, in `CupsServer`; covers every reading the app and libcups don't share; also replaces the raw .NET message | Someone with a typo in `client.conf` gets a refusal, though a message naming the setting points them to it |
| B. Read the port the way libcups does (leading digits, 0 or none → 631) | The app and the dialog agree on these names | Copies libcups' parsing, which can drift with its versions; it doesn't cover the `Uri` failures |
| C. Also set `CUPS_SERVER` for the app's own process to the server it checked (the local socket or `localhost`) before GTK's dialog opens | libcups can then never reach another machine, whatever the setting says | Changes the process environment; on its own it hides a misread setting instead of saying so |

I'd take A, with C as well if the Linux chat is happy to set the variable: A gives the right message, and C makes
sure the dialog can't reach another machine through some reading nobody has thought of.

## Linux Test — 18 Nov, build log 66 on `platform/linux` bda022c (patch 34 merged)

Patch 34 (5e63202, PR 27) changes shared `src`, so I rebuilt (`-p:UiTest=true`) and re-tested everything.

- **B-36, verified fixed.** "Save redacted copy" in Protect is greyed with the same reason as Redaction, "Redaction
  comes back with the next update." It shows on hover and on a click. A click opens no save dialog and writes
  nothing. Both buttons are now "soft" greyed (`aria-disabled`, not `disabled`), which is why the build log calls
  the Redaction section "enabled again". The hold is unchanged: the R key draws nothing, and `/redact` shows only
  the held message.
- **D-203, Arrange keeps desks** (`t_patch32.py arrange`, extended across real restarts with the same profile).
  The steps, all as described:
  - Closing with a changed desk asks "Keep what you arranged?", with Save, Discard and Cancel, and focus on Save.
  - Save writes `~/.config/Chuvadi/arrange-kept.json` (3,432 bytes) with no file dialog and then asks about the
    unsaved mark. The source files are untouched.
  - The next start brings the 2 desks back. Closing with them unchanged doesn't ask.
  - After building another desk, close asks again; Discard deletes the kept file, and the next start has only
    the default desk.
  - With my stand-in desktop, the sign-out notice shows the same card (`t_session.py kinds`), and the lock is taken
    and given up as before.
- **AT-24** (new part `findfoot`, the head's `find-page3-foot.pdf`, now in `fixtures/`): Find "zephyrine" at the
  foot of page 3, at Fit width and in Single page, five times each. All 10 land on page 3, on screen and inside its
  own page. 52e3482 also gave 5 of 5 both ways at this window height: the bug was on short phone screens, and
  desktop still lands correctly.
- **Print (D-205):** unchanged. `remote-cups-test.py` passes 5/5, and B-37 is still there: the same 51 requests
  for `:631x`, nothing printed.
- **Regression:** the same as 52e3482. That covers the D-194 hold states and cards for every part, patch 33
  signature, page operations, Bind and Excel, bookmarks, find, pager, encoding, pinch, marks at 54/100/150 % with
  the saved files identical, patch 28 and 29, final, multi, drag, print and crop. In the full run the crop output
  stopped after page 3; run again on its own it gave all 4 pages, the same as before.
- My tools: `t_patch33.py` now reads the shell's messages (`.msgs .msg`) and finds "Save redacted copy"
  (case-insensitive). Before, it reported an empty notice even when one was shown.
- Linux CI [run 44345600360](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/44345600360) on
  bda022c is green (x64 and arm64). Its package, SHA-256 `f28467ca…`, is now in Arun's checklist.

No new bugs. Open: B-31 (library) and B-37 (Linux).

## Linux Test — 30 Nov, build log 67 on `platform/linux` aed5c65e (patch 35 merged, with D-223)

Patch 35 (41e5285, PR 29, Reader main 4ffd755) changes shared `src`, so I rebuilt (`-p:UiTest=true`, lx27) and
re-tested everything. New: `tools/t_patch35.py` (patch 35 by hand, real mouse and keyboard) and `tools/inspect35.py`
(reads saved files back with pikepdf, test only). Fixtures are made from `five-pages.pdf` with pikepdf: an open
password with AES-128 and AES-256, and a file that opens freely but forbids changes and printing (AES-128 and
AES-256). Outputs are `/home/claude/mk/out/27-*.txt`.

- **Save into a file opened with only its open password (D-207, D-210): passes**, AES-128 and AES-256. Save asks
  for the permissions password, offering Continue or Save as…. A wrong one gets "That isn't this file's permissions
  password." and the file is untouched. With the right one the mark is saved into the file and the lock is the same:
  same open password (opens as user), same permissions password (opens as owner), same cipher (R 4 / R 6) and the
  same permissions (P −1028).
- **Save as new PDF with only the open password: passes.** The copy opens with the same password, with the same
  cipher and permissions, and its permissions password is new (the old one no longer opens it as owner). The
  source is untouched. The note that says so isn't seen, though: B-39.
- **A file whose permissions forbid changes (D-207): fails, B-38.** Mark asks for the permissions password first,
  as designed, but nothing can be typed into the field, so the file can't be marked. Nothing is written.
- **No save without asking (D-210, BUG-23/24/26): passes.**
  - Marks then Close: asks Save / Save as… / Discard / Cancel; Discard leaves the file byte for byte.
  - Marks then closing the window: asks the same; Discard ends the app and the file is byte for byte.
  - The file changed on disk by another program after the marks began: Save stops with "This file was changed on
    disk after you opened it, so nothing was saved into it…" and offers Save as…. The file on disk is still the
    other program's version. Save as writes the version the marks began on, with the mark.
  - The file moved away after the marks began: Save stops with "This file isn't where it was opened from any
    more…". Nothing is written at the old place, and the moved file is untouched.
  - A password file unlocked, paged through and closed, and a restricted file opened and closed, are byte for
    byte with the same modified time.
- **D-223, a new file from locked pages (Arrange, Weave then Bind): passes.**
  - Locked with plain: no lock question (plain files add no lock, by design). The bound file has the locked file's
    lock (opens freely, R 6, the same permissions), with a new permissions password.
  - Two files with the same lock: no question, the same result.
  - Locked two ways (a restricted file with an open-password file): it asks "Which lock should the new file have?"
    and names each file's lock in words. The bound file has the lock picked.
  - The originals are untouched every time. After Bind, Arrange says only "Bound → name": see B-39.
- **Regression: the same as bda022c**, apart from what patch 35 changes on purpose:
  - Redaction's reason now shows as a message on a tap, on Save redacted copy and on the R key.
  - "the document's language" now reads "language" (D-215).
  - Excel Find skips hidden sheets (D-214), and the View card has "Show hidden rows, columns and sheets".
  - A file that couldn't be read now offers "Close this tab".
  - The Excel sheet pager walks into a hidden sheet: B-40.
- **AT-24 `findfoot`:** 10 of 10 on page 3, on screen.
- **D-205 print:** `remote-cups-test.py` passes. B-37 is unchanged: `:631x` reaches the other machine (50
  requests), and nothing is printed.
- **The first Alt F4 in `t_patch32.py arrange`** left the app up three times running. A probe shows the very first
  Alt F4 after opening two files is not acted on by uitest26 (bda022c) either, and the second one closes the app. So
  it's the harness, not patch 35.
- Linux CI [run 46452170070](https://github.com/Sthraas/chuvadi-reader-platforms/actions/runs/46452170070) on
  aed5c65e is green (x64 and arm64). Its package, SHA-256 `0c057009…`, is now in Arun's checklist.
- **Not checked yet** (build log 67's list): links out asking first, tabs held after a crash, messages fading
  (three at most), the side bar below 760 px, memory on a long scroll (BUG-20), Bind's two-page-numbers question,
  and locked files in the other tools (Merge, Split, Press, Stamp).

New: B-38 (S2), B-39 (S3), B-40 (S3), all in shared Ui, so not Linux only. Open: B-31 (library), B-37 (Linux).

## B-38 — Mark on a file whose permissions forbid changes: the password can't be typed, and the card won't go (S2, shared Ui)

**Steps:** open a PDF that opens without a password but whose permissions forbid changes (made with pikepdf:
owner password `o-35`, no modify or print, AES-256 or AES-128). Press Mark (or key 2).

**Seen:** the "Permissions password — keeps the file's lock" card asks for the password, as D-207 says. The field
takes focus, but each character typed is gone at once. Key events reach the field with nothing prevented, and the
field's value is the letter at its `input` event, but it reads empty a moment later. It's the same element each
time, so the value is being set back. Continue stays greyed, so the file can't be marked. Escape on the card and
Read mode don't remove it; only closing the tab does. The rail behind it is Read's. Nothing is written. Once, after
closing such a tab and opening the next restricted file, the app didn't answer the driver for 40 s. I saw that
once and didn't chase it. Asked from Save (a file with an open password), the same card works.

**Likely cause:** `BeginMarkWorkAsync` sets `_markup = false` and calls `AskLock`, but the shell's mode stays
Mark. The next render runs `ApplyShellMode`, sees Mark wanted and Read local, and calls `ToggleMarkup` again, which
starts `BeginMarkWorkAsync`, which calls `AskLock`, which sets `_lockPw` to null. Typing renders, so every key
starts the loop again. From Save, `_markup` stays true and the shell agrees, so nothing re-asks.

| Option | For | Against |
|---|---|---|
| A. When Mark stops for the password, set the shell back to Read (`Shell.SetMode`), and set Mark again after Continue | Ends the loop at its cause; the rail and the mode buttons say the truth while the card is up | Two mode changes for one Mark; check the mode buttons and the shortcut 2 still behave |
| B. Make `AskLock` keep the typed password and the card when the same need is already being asked | One line; a guard against any other re-ask | Leaves the loop running underneath (renders and `BeginMarkWork` calls on every key) |
| C. Keep Mark on with its tools greyed until the password is given | No mode flip at all | More UI work; every tool must check the state |

I'd take A, with B as well as a guard.

## B-39 — Save as's note about the new permissions password isn't seen (S3, shared Ui)

**Steps:** open a PDF with an open password, unlock it, Mark, place a text box (or a rectangle), Save as new PDF.

**Seen:** the copy is right (see above), but the line "Saved → name. The copy opens with the same password and
keeps the same permissions; its permissions password is new, and no one holds it." is never on screen. A mark
just placed is selected, and its card takes the place of the Marks card that carries the line. Escape doesn't
deselect, and a click on the page with the Text tool adds another text box. Leaving Mark clears the line. Arrange's
Bind from a locked file also gives the copy a new permissions password and says only "Bound → name".

**Why it matters:** D-210 tells the person that the copy's permissions password is new and no one holds it. As it
stands they can't know, and they'd find out only when they try to change the copy's permissions.

| Option | For | Against |
|---|---|---|
| A. On a successful save, clear the selection, as `ShowMarkSaveError` already does for errors (MK30) | One line; the Marks card and its Open it button show | The mark just placed is deselected after a save (which it is anyway after Save) |
| B. Say the result as a shell message as well | Seen in every mode and in Arrange too | Messages fade; the note should stay until read |
| C. Put the note in Arrange's status line after Bind, Merge and Split from a locked file | Covers D-223's new files | Arrange only |

I'd take A for the Reader and C for Arrange.

## B-40 — Excel: the sheet pager walks into a hidden sheet while hidden sheets are off (S3, shared Ui)

**Steps:** open `layout.xlsx` (the head's fixture: Layout, Settings, a hidden sheet and a very hidden one), with
"Show hidden rows, columns and sheets" off (the default). Press the title bar's Next twice.

**Seen:** the bottom tabs show only Layout and Settings, as D-214 says. The pager says "sheet / 4", and the second
Next goes to sheet 3 and shows the hidden sheet's cells ("in a hidden sheet" in A1) with no tab on. Find, by
contrast, skips hidden sheets. On bda022c the hidden tab was shown dimmed, so this didn't arise.

**Why:** `SelectAsync`/`GoToAsync` don't check `SheetShown`, and the counter reports `Sheets.Count`.

| Option | For | Against |
|---|---|---|
| A. With the switch off, the pager counts and steps through only the shown sheets | Matches the tabs and Find; what D-214 says | The sheet number no longer matches the file's index |
| B. When the pager lands on a hidden sheet, turn the switch on and show it greyed | Nothing is unreachable | Surprising; the switch changes by itself |
| C. Leave it and mark the pager's hidden stops | No logic change | Still shows what the switch says is hidden |

I'd take A.

## Linux Test — 1 Dec, build log 68 on `platform/linux` 5133b4b3 (patch 36 merged)

Patch 36 (13c25c3, PR 30, Reader main 666d28f) changes shared `src`, so I rebuilt (`-p:UiTest=true`, lx28) and
re-tested everything. New: `tools/t_patch36.py` (patch 36 by hand, real mouse and keyboard: `d225a`, `stampcard`,
`merge`, `split`, `bind`, `wt32`, `at33`, `b40`, `b39`). `t_patch35.py`'s Arrange parts now answer D-225 (2)'s
password card. Outputs are `/home/claude/mk/out/28-*.txt`.

- **B-38: fixed.** On a file that forbids changes, Mark's permissions-password field takes typing: each key stays
  in the same field (`nopea`, `nopeab`, `nopeabc`). A wrong password gets "That isn't this file's permissions
  password." With o-35 the card goes, the mark goes on, and Save writes it into the file with the same lock (no
  open password, same permissions password, R 6 and R 4, P −3088), with the mark's text on page 1.
- **B-39: fixed for shapes, still seen with a text box** (details below). After Save as with a rectangle just
  drawn, the Marks card shows "Saved → name" and the note on its own line. With a text box just typed, the note
  is seen in only 2 of 8 tries.
- **B-40: fixed.** With the switch off, Next from Settings stays on Settings, and Previous goes back to Layout. The
  sheet list shows only Layout and Settings. The number box puts back the sheet in view for 3, 4, 9 and `abc`, and
  goes to Settings for 2. One small thing is left: the counter still says "/ 4" (B-41).
- **AT-33: passes on Linux.** A text mark with Tamil and an emoji typed on the real keyboard: Save as new PDF
  shows "These letters can't be saved into the file yet: த மி ழ் 😀…". No save dialog opens and no file is
  written. Save into the file refuses the same way and leaves the file untouched. The stamp's Save as with a Tamil
  watermark (வரைவு) refuses before the picker in the same way.
- **AT-34 via P-11:** the Linux host adds nothing (its paths are the real files, as build log 68 says). The saves
  into the opened file behave as on aed5c65e: same lock in and out, and a file changed or moved after the marks
  began is refused with nothing written (`t_patch35.py userpw` and `silent`, unchanged).
- **WT-32: passes.** Merge with a plain file and an open-password file never unlocked stops at once with
  "wt-userpw.pdf is locked with a password. Open and unlock it first, then try again." No page-operation question,
  no password card and no save dialog. Nothing is written, and both files are untouched.
- **D-225 (1), headers and footers held: passes.**
  - Protect's stamp card has no header or footer fields. In their place it says "Headers and footers come back with
    the next update. Until then adding one could remove a page's own text, so they are switched off. Watermarks and
    page numbers work as before."
  - Arrange's Footer button is greyed (`aria-disabled`, opacity 0.38) with that reason as its tip. Pressing it shows
    the reason as a message and opens nothing.
  - A watermark still previews and saves through the stamp's Save as, and the source is untouched.
- **D-225 (2), the permissions password before page operations: passes.** I checked Merge, Split (extract page 1)
  and Arrange's Bind, each with a file that forbids assembling pages and a plain one.
  - The first question is "Permissions password", with the reason. The field has the keyboard, and Continue is
    greyed until something is typed.
  - A wrong password asks again with "That isn't this file's permissions password."
  - Escape and Cancel each stop the operation with nothing written.
  - With o-35 comes the page-operation question, then the save dialog. The new file keeps the source's lock (R 6,
    P −3088, the same permissions password), with 10, 5 and 10 pages. The originals are untouched.
  - With two locked files each asks in turn. With an open-password file and a restricted one, Arrange then asks
    which lock to keep (D-223), and the bound file has the lock picked.
  - Plain with plain asks no password (`d223c`).
- **D-227 (the phone's Arrange ⋮ → Open session…): not applicable.** The Linux host is always desktop form factor
  (`Defaults.FormFactor => Desktop`), so the phone shell never shows.
- **Regression: the same as aed5c65e**, apart from patch 36's intended changes and dictionary order in the logs:
  - The Excel pager (B-40 above).
  - In `t_patch32.py arrange`, Alt F4 with nothing unsaved now closes the app at once (on aed5c65e and bda022c the
    first Alt F4 was ignored), which is what the step expects.
- **AT-24 `findfoot`:** 5 of 5 at both zooms. **D-205 print:** unchanged, and B-37 is unchanged (51 requests reach
  the other machine; nothing prints).
- **Not checked yet**, from build log 67's list:
  - links out asking first
  - tabs held after a crash
  - messages fading (three at most)
  - the side bar below 760 px
  - memory on a long scroll (BUG-20)
  - Bind's two-page-numbers question
  - locked files in Press and Stamp (Merge, Split and Arrange are covered above)

New: B-41 (S4). B-39 is partly fixed (S3, text box only). Fixed: B-38 and B-40. Open: B-31 (library), B-37
(Linux), B-39 and B-41.

## B-39 (re-test on 5133b4b3) — with a text box, the note is still lost when the window gets its focus back (S3, shared Ui)

**Steps:** open `userpw-aes128.pdf` with its open password, then Mark → Text. Type a few letters and press Escape.
The text box stays selected, with its `textarea` focused. Press Save as new PDF and save in GTK's dialog.

**Seen:** it varies (`28-p35-note*.txt`, `28-p35-userpw.txt`, `28-p36-b39*.txt`). In 2 of 8 tries the Marks card shows "Saved →
b39-as.pdf" and the note. In the others the Text box card is back, and "Saved…" and the note are gone. A page
watcher shows the order: the window gets its focus back as the dialog closes, the Marks card appears (the patch 36
fix works), and 15 ms later the Text box card replaces it. With a rectangle the note stays every time.

**Why:** the text box's `textarea` keeps the keyboard focus through the dialog. When the window gets focus back,
the browser fires `focus` on it again. Its `@onfocus="() => SelectText(n, tb)"` selects the box again, and
`SelectText` also clears `_mkStatus`, `_mkNote` and `_mkSavedPath`. So the save's result and D-210's note are wiped,
not just hidden. Whether the save's render or the focus comes first decides the run. The same can happen on any
desktop where a native dialog gives focus back.

| Option | For | Against |
|---|---|---|
| A. Before opening the picker, take the keyboard focus off the text box (blur it, focus the desk) | Removes the cause; a small change | Every save path with a picker needs it (Mark's Save as, the stamp's) |
| B. In `SelectText`, don't clear the save result when the box is already selected, or when focus came back without a pointer | The note survives even if the box is selected again | The Text box card can still cover the Marks card |
| C. Also show the save result and the note as a message | Seen whatever card is up | Messages fade, and the note should stay until read |

I'd take A with B.

## B-41 — Excel: the sheet counter still counts hidden sheets (S4, shared Ui)

**Steps:** `layout.xlsx` with "Show hidden rows, columns and sheets" off, as for B-40.

**Seen:** the tabs, the outline and the arrows know only Layout and Settings, but the title bar says "1 / 4" and
"2 / 4". You can't reach 3 or 4, and typing them puts back the sheet in view.

| Option | For | Against |
|---|---|---|
| A. With the switch off, count only the shown sheets ("2 / 2") | Matches what can be reached | The number no longer matches the sheet's place in the file |
| B. Keep "/ 4" but add "(2 hidden)" | Honest about the file | Longer label in a small box |
| C. Leave it | No change | A count you can't reach looks like a fault |

I'd take B, or A if Excel's own numbering doesn't matter here.

## Linux Test — 1 Dec, build log 69 on `platform/linux` b39de149 (patch 37 merged)

Patch 37 (5266b15, PR 31, Reader main e2c5f7d: WT-34 and D-230) changes shared `src`: `BenchService`, a new
`ISessionSources` seam and its registration. On the portal, a session file's paths are no longer trusted. Every app
host gets `OwnSessionSources`, so the desktop should be unchanged.

Disk here is under 200 MB, so I didn't make a second full build or run the full regression. Instead I moved my
scratch worktree `/home/claude/lx28` to b39de149 and built `-p:UiTest=true` into `/home/claude/uitest29`, which is
incremental and about 30 MB. Then I checked what the patch touches. Outputs are `/home/claude/mk/out/29-*.txt`.

- **Arrange's Save session… and Open session… on the desktop: unchanged, passes** (new `tools/t_patch37.py
  session`).
  - I wove two PDFs onto a desk. Session… → Save session… → GTK's dialog gave "Session saved to s37-session.json."
    The file names both sources by their full paths, as before (`Version`, `SavedAtUtc`, `Sources`, `Desks`).
  - On a fresh profile, Open session… with that file gives "Session opened — 2 source(s) restored." and the desks
    come back.
  - With one source moved away, it opens the rest and says "Skipped 1 missing source(s) and 5 page(s): Source not
    found — skipped: s37-b.pdf". The sources are untouched.
- **Arrange regression:** `t_patch32.py arrange` (desks kept across a real restart, the close questions),
  `t_patch33.py bind` and `t_patch36.py bind` (D-225 (2)) give the same results as 5133b4b3.
- **Not re-run on this head:** the rest of the regression. Patch 37 changes nothing outside Arrange's sessions, and
  the Linux chat's UI pass is 129/129. I'll do a full run when disk allows.

No new bugs. Open: B-31 (library), B-37 (Linux), B-39 (text box), B-41.

## Linux Test — 1 Dec, `platform/linux` d42208bc (the test harness only)

d42208bc changes only `tools/linux/uitest.py` and the build log. Nothing under `src/`, `tests/` or packaging
changed, so the app is the same as b39de149 and the sign-off carries. The commit fixes the Linux chat's own UI test
step 15, which waited a fixed 0.5 s for the Document menu. On b39de149's CI the ARM64 job failed at 128/129 because
the menu wasn't open yet on the slower runner; x64 passed. That's a timing fault in the harness, not the app. The
checklist package moves once a Linux CI run on d42208bc is green on both x64 and ARM64.

**B-41 decision (D-234, platforms main 210f602, Arun via the coordinator, 1 Dec 23:10 IST):** option A. With
hidden sheets off, the counter counts only the shown sheets ("1 / 2"). It comes in the patch after engine step 1,
together with the rest of B-39. I'll check both on that build: the counter with the switch off and on, and the
note after Save as with a text box.

**Disk clean-out (Arun, via the coordinator, 2 Dec 01:15 IST):** I removed my old scratch worktrees (`lx`, `lx2`–`lx14`
and `lx22`–`lx27`), old UI-test builds (`uitest*`, except `uitest29`), old test profiles (`/tmp/chvd-*`) and old
package downloads (`/tmp/art*`). Before removing them I checked that none of the worktrees had uncommitted changes.
I kept the current build (`/home/claude/lx28` at b39de149, which is the app of d42208bc, and
`/home/claude/uitest29`), all results (`/home/claude/mk/out`) and the evidence (`/home/claude/evidence`). Free
space went from about 160 MB to about 4.6 GB. With the room back, the full regression is now running on the
d42208bc app (outputs `29-*.txt`), so the gap noted for b39de149 above will close.

**Full regression on d42208bc's app (b39de149), 1 Dec 21:20 UTC: same as 5133b4b3.** I ran it in the foreground
in chunks; a background run was stopped when the sandbox restarted. Outputs are `/home/claude/mk/out/29-*.txt`,
compared with `28-*`. That covers the session-end checks, patches 29, 32, 33, 35 and 36, the pager, encoding,
pinch, marks, crop, multi, drag, print, D-205 and B-37, AT-24 `findfoot` (5 of 5) and `t_patch37.py session`.
The differences are all timings, dictionary order, CUPS job numbers, or one of these three:
- **`t_final.py` (B-24/B-08b):** the stalling test files in `/tmp/chvd-stall` went with the `/tmp/chvd-*` clean-out.
  I made them again as named pipes (`mkfifo slow.pdf slow.xlsx slow.docx`), and the result is as before: "Opening…"
  shows at once, Cancel at about 10 s closes the tab, and the next file opens.
- **`t_patch32.py arrange`:** the very first Alt F4 with nothing unsaved left the app up again, as on aed5c65e and
  bda022c, in both runs. Only 5133b4b3's run closed at once. Nothing in patch 37 touches this; it's the known
  harness item.
- **`t_patch36.py at33`:** in the first run xdotool typed the Tamil watermark wrongly (வைைவு). It was still refused
  before any dialog, with nothing written. A re-run typed வரைவு and gave the same result as on 5133b4b3.

I also fixed two slips in my own runner scripts. `run29.sh` had renamed the `t_patch28.py` step to `t_patch29.py`,
so I re-ran it under its right name: same as 5133b4b3. And `t_patch37.py`'s second start timed out once, then
passed on a re-run.

## Linux Test — 3 Dec, overnight: getting ready for patch 38 (engine step 1) on the d42208bc app

Patch 38 is merged into Reader main at 6ca4c94 (D-238). `platform/linux` is still at d42208bc, so there's no Linux
engine build yet. While I wait for it, I've prepared the crash checks and run them on the current build first, so the
engine run has a "before" to compare with.

- **Crash files.** Foundation's c08/c09/c23 aren't on this machine. Instead, `tools/mkcrash.py` makes synthetic files:
  nested arrays, nested dictionaries, a 20,000-long Form chain, a Form that draws itself, a page-tree loop, a
  60000×60000 image, a deflate bomb to 1.2 GB, and trees 100,000–150,000 deep for outlines, the page tree, a stitching
  function and form fields. It also makes a plain file.
- **Crash, time-out and other-tab checks.** `tools/t_patch38.py` makes the engine stop on purpose, so no hostile file
  is needed:
  - SIGKILL while a file opens or a page draws: the bar or the banner, Try again, and the "each time" text;
  - SIGSTOP for the 30 s limit;
  - three deaths in a minute for the back-off;
  - killing the app, to check its engine goes too;
  - RSS sampled on a long scroll, for the caps and BUG-20.
- **The library (Pdf 3.32.0), opened and drawn in a test program as the app's reader does.** It contains every
  synthetic file: depth limits, loop checks, and "Page tree depth exceeds maximum (1024)". The exception is the
  deflate bomb, which fails with OutOfMemory at about 2.6 GB.
- **In the app today:**
  - The bomb takes the app to 4.85 GB RSS. The tab then says "Some pages of this file couldn't be read. Try recovery",
    and the app stays up.
  - One file kills the app: **B-42** below.

## B-42 — A PDF with a deep form-field tree takes the app to 4–5 GB and can crash it, outside the engine (S2, shared Core)

**Steps:** open `k11-field-deep.pdf`, made by `tools/mkcrash.py`: one page, with an AcroForm field tree 100,000
levels deep (each field's /Kids holds the next) and a text widget at the bottom. Nothing else is needed: the app
checks signatures by itself when the tab becomes active.

**Seen (d42208bc app):**
- **Alone, three runs:** within 15 s the app reached 4.3 GB and died of SIGSEGV (exit -11, nothing on stderr). The
  other two runs reached 4.9 GB and stayed up.
- **In a row after other files:** the app died once at 2.6 GB.
- **What does it:** `SignatureReader.Read`, called through `SignatureCheckService.Check` from
  `Reader.Shell.CheckSignaturesAsync`. The open and the drawing are fine: 120 MB in the test program. The signature
  check alone, under a 3 GB heap cap, uses:

| Field-tree depth | File size | Signature check |
|---|---|---|
| 2,000 | 0.2 MB | 56 ms, 61 MB |
| 10,000 | 0.9 MB | 0.7 s, 610 MB |
| 25,000 | 2.3 MB | OutOfMemory at 3.1 GB, 3.2 s |
| 100,000 | 9.3 MB | OutOfMemory at 3.1 GB, 4.1 s |

**Why it matters for patch 38:** step 1 moves the reader's open and drawing into the engine, but this check opens the
file again in the app's own process (`PdfDocument.Open` in `SignatureCheckService`). So the engine won't contain this
file. I'll check that on Linux's patch 38 build.

| Option | For | Against |
|---|---|---|
| A. Run the signature check in the engine (a new request) | A blow-up ends the engine, not the app; fits D-202 | More work; belongs with step 2 |
| B. Guard in the app now: run the check only if a bounded walk (depth ≤ 1,024, fields ≤ 100,000) finds a /Sig field or /SigFlags | Cheap, closes this file today | Other library faults in the check stay in-process |
| C. Library fix: bound the depth in `SignatureReader` and remove the growth with depth | Fixes it for every caller | Waits for a library release |

I'd take B now, with C asked of the library chat, and A when step 2 moves the other reads.

## B-43 — The first Markdown file after start opens web links without asking (S2, shared Ui + Linux host)

**Steps:**
1. Start the app.
2. As the first viewer file, open a Markdown file with a web link (`[the test page](https://example.org/…)`).
3. Click the link.

**Seen (d42208bc app, `tools/t_linkorder.py`, twice):**
- The link goes straight to `xdg-open https://example.org/chvd-link-test`, with no question (I used a fake `xdg-open`
  that only records what it's given).
- In the same run, a Word file's link asks "Open example.org/… in your browser?" with Open, and nothing opens until
  Open is pressed.
- So does the same Markdown file opened again after the Word file.
- If Word is opened first, Markdown asks too.
- The HTML viewer's link (in its frame) neither asked nor opened.

**Why:** the Markdown view's click handler (viewers.js `attach`, which sends web links to `OnExternalLink`, the
question) isn't on the first Markdown view after start. A test click shows `defaultPrevented` false. Calling `attach`
by hand on `.mdv-scroll` makes the same click ask. Without the handler, the link becomes a WebKit navigation. The Linux
host turns every user-made outside navigation into `ExternalLinkRequested`, and `Program.cs` (line 236) hands it
straight to `xdg-open`, with no question. So the host's own safety net opens the link instead of asking.

**Also seen:** the question fades after 15.0 s (UI31, right). With a failing `xdg-open` (exit 1), pressing Open shows
nothing: `LinuxExternalLinks.OpenAsync` counts a started process as success, so "Couldn't open …" never shows.

| Option | For | Against |
|---|---|---|
| A. Linux host: send `ExternalLinkRequested` to the same question as the viewers (`ShellService.Notify("Open … in your browser?", "Open")`) instead of opening it | One line in `Program.cs`. Every link that escapes any viewer asks, so BUG-01 holds whatever the viewer does | Doesn't fix the Markdown view's own outline and § counter, which use the same `attach` |
| B. Fix the Markdown view so `attach` always runs once its scroll box exists, and again if the first call found nothing | Fixes the root, and the counter with it | Shared Ui; other viewers could still miss it some other way |
| C. Both, and wait for `xdg-open`'s exit code before calling the open a success | Defence in depth; an honest message when the desktop can't open it | Two small changes |

I'd take C. A is the safety net on Linux, and should be on every host that has such a fallback.

## Linux Test — 3 Dec, overnight: build log 67's unchecked items, on the d42208bc app

New `tools/t_bl67.py` (msgs, narrow, links, press, held), with `t_linkorder.py`, `t_linkfade.py` and the scroll part
of `t_patch38.py`. Outputs are `/home/claude/mk/out/29-bl67-*.txt` and `29-p38pre-*.txt`.

- **Memory on a long scroll (BUG-20): passes.**
  - big.pdf (400 pages) scrolled end to end: 24 drawn pages are kept, the other 376 are stand-ins, and it's still
    24 back at the top.
  - App RSS goes 294 MB → about 500 MB by the middle, then flat (460–525 MB) to the end.
- **Messages (UI30/UI31): passes.**
  - Copy file path five times: three show at once.
  - The successes are all gone 7.1 s after the first (6 s after the last).
  - A question with an action ("Open … in your browser?") is still there at 9 s and goes at 15.0 s.
- **Links out ask first (BUG-01): passes for Word and for Markdown opened later, fails for the first Markdown after
  start (B-43).** The HTML viewer's frame link did nothing on click (no question, nothing opened).
- **Narrow window (D-214): passes.**
  - At 1172 px the open side bar docks (the page starts at 208 px).
  - At 672 px it starts closed. Opened, it floats over the page with a shadow, and the page stays at 48 px. Picking
    Library closes it.
  - Small thing: widened again, the bar stays closed until it's opened, although the saved choice is "open". It
    comes back open at the next start. I'm noting this, not filing it.
- **Tabs held after a crash (HO33): passes for viewer tabs, misses PDF tabs.**
  - A Word file still opening (the stalling pipe `slow.docx`) when the app was killed comes back at the next start as
    a tab that says "Chuvadi closed while opening this file last time, so it isn't opened again by itself", with
    Open it anyway and Close this tab. It isn't opened by itself.
  - A PDF still opening isn't offered. Its tab is simply gone at the next start. `TabsService.OpenAsync` adds the
    tab and marks it as opening (`tabs-opening`), but saves the tab list only after the open finishes. So the held
    mark finds no tab, and `tabs-opening` is then cleared. The saved settings show `tabs-opening` = the PDF and
    `tabs` without it.
  - It matters less once patch 38 reads PDFs in the engine, since a PDF stop then gives the bar. But a PDF can still
    take the app down outside the engine (B-42).
  - **Options:** (A) save the tab list before the open starts: one line, and the held offer then works for PDFs too;
    (B) leave it, since PDF stops will be the engine's job. I'd take A. **Severity S4.**
- **Locked files in Press: passes.**

  | Source | Opens without a password | Permissions | Old permissions password (o-35) |
  |---|---|---|---|
  | userpw-aes128 (open password u-35), pressed | No, still u-35 | Same | Refused, so the copy has a new one |
  | restricted-aes256 (no printing or changes), pressed | Yes | No printing, no changes, as before | Refused, so the copy has a new one |

  - Both copies keep their encryption level (R4 and R6). The card says just that: "The copy opens with the same
    password and keeps the same permissions; its permissions password is new, and no one holds it." Read back with
    qpdf.
- **Stamp (header and footer) and Bind's two-page-numbers question: not reachable on this build.** D-225 holds
  header and footer (greyed in the Reader and on Arrange's desks, `t_patch36.py d225a`), so no desk can get a footer
  slot showing `{page}`. I'll check both when the hold lifts.

## Linux Test — 3 Dec, build log 70–72 on `platform/linux` eaa1804e (patch 38: files are read in the engine)

Patch 38 merged at fe0e6706 (Reader main 6ca4c94, D-238), plus the Linux host's engine (61d2a524), B-43's host side
(e923bc2c) and UI-test memory counting (a8fb5037). eaa1804e adds only a doc. The sign-off moves to eaa1804e: see
`RESULTS.md`.

- **The engine and its crash checks: all pass** (`t_patch38.py`; the table is in `RESULTS.md`).
  - Killing it while a file opens or a page draws gives the bar or the banner in 0.11–0.23 s.
  - Try again works, the other tabs keep working, and the second stop gives the "each time" text.
  - A frozen engine gives "It took too long." at 30.4 s.
  - The deflate bomb gives "It needed too much memory." with the engine at most 747 MB under its 1 GB cap. The app
    stays at 278 MB; before the engine it reached 4.85 GB.
  - The back-off waits 3.9 s after the third death, and the engine dies with the app.
  - Small wording point: for a memory refusal the engine stays, but the bar still says "This file stopped Chuvadi's
    reader". Build log 71 calls a memory refusal "not a stop". It's harmless, so I'm only noting it.
- **B-42: still open, and confirmed with the engine on.** The deep form-field file (k11) takes the app, not the
  engine, to 4.0–4.9 GB. It died of SIGSEGV in one of three runs, and once in the synthetic-files run, where the app
  died right after k11 while the engine was untouched. The signature check opens the file in the app's own process.
- **B-43: fixed on Linux.** From a fresh start, the first Markdown file's link asks "Open example.org/… in your
  browser?" and nothing opens. Open runs `xdg-open`. The question goes at 15.4 s. A failing `xdg-open` now shows
  "Couldn't open example.org/…". Word and later Markdown files ask as before. The Markdown view's root (its handler
  missing on the first file) stays with Foundation, as build log 71 says.
- **Long scroll with the engine:**
  - 24 drawn pages are kept and the other 376 are stand-ins, as before.
  - The app peaks at 504 MB (525 before).
  - The engine grows steadily from 47 MB to 107 MB across 400 pages, not given back at the top. That's well under its
    caps, so I'm noting it for Foundation's memory work, not filing it.
- **Full regression: the same as d42208bc,** apart from timings and dictionary order. That covers the session-end
  checks, patches 29, 32, 33, 35, 36 and 37, the pager, encoding, pinch, marks, crop, multi, drag, print, D-205, B-37
  and AT-24 `findfoot`.
  - One `t_patch35.py userpw` run was cut short by my own 115 s timeout before Save as; the re-run with the usual
    limit matched.
  - `t_patch38.py again` needed a fix in my script: a new engine starts only on the next request, so the script now
    starts one from the other tab first.
- **HO33's PDF gap and Press:** unchanged. A PDF still opening when the app dies isn't offered at the next start
  (S4); Press keeps the lock.
- **CI:** Linux run 46990851134 on a8fb5037 (the app of eaa1804e). The installed-engine step passes. The full UI
  pass is 127/129 on x64 and ARM64. The fails are 36a (page 400 after fast paging: the engine trims around the old
  focus page; one-line fix in Linux's `PROPOSAL-engine-keep-near.md`) and 36b (after closing a drawing mid-render,
  the next file waits 3.1–3.9 s for the engine). Both are shared engine findings with Foundation (Linux's
  `FINDINGS-PATCH38-FOR-FOUNDATION.md`). Arun's checklist uses this run's package: SHA-256 `6bbb172c9fcab01dab06af7ebad5a8648f0eaac6feeeb39343cb49834b58dc7c`,
  kept until 2 Mar 2027.

Open: B-31 (library), B-37 (S3 Linux), B-39 (text box), B-41, B-42. B-43 is fixed on Linux, with its shared root
at Foundation. For Arun: B-42 (I'd take an app-side bounded guard now, plus the library fix, and the check in the
engine with step 2) and HO33's PDF gap (I'd save the tab list before the open starts).

## Linux Test — 3 Dec, 07:15 IST: b96404cf carries the sign-off; getting ready for patches 39–41

- **`platform/linux` b96404cf:** Linux's build log and findings only (CI on a8fb5037 recorded). The eaa1804e
  sign-off carries.
- **B-42, updated lean:** patch 41 (PR body on main, 1c067416) moves the signatures check, the page-operation card,
  properties, outline, folder search and the Library's page counts into the viewing engine. That is option A. If
  patch 41 is close, I'd take it and skip the app-side guard (option B); if it's far off, B is still the cheap fix in
  between. I'll check `k11-field-deep.pdf` on the 41 build (`t_patch38.py sig41`).
- **New parts in `t_patch38.py` for the next builds:**
  - `vstall` (patch 40): Word/Excel from a pipe that never delivers.
  - `vkill` (patch 40): the engine killed while a Word file opens.
  - `job` (patch 41): Press's own job engine killed mid-job.
  - `sig41` (patch 41): B-42 in the engine.
- **Baseline on patch 38** (viewers and tools still in the app):
  - A stalling Word file showed no message within 60 s.
  - The stalling Excel file's "Chuvadi stopped waiting for this file" was already showing when its check began, so
    when it appeared isn't measured.
  - No job engine exists yet.
- **Patch 39 brings B-41 and B-39's Linux side:** `t_patch36.py b40`/`b39` and `t_patch35.py note` on that build.

## Linux Test — 3 Dec, build log 73 on `platform/linux` c0bff359 (B-37 fixed) and 84e3cbe0 (docs)

- **B-37: fixed. I've closed it.**
  - Linux took option A, fail closed: a named print server that isn't a socket path and can't be read as an address
    is refused before GTK's dialog, with "This computer's print-server setting ("…") can't be read, so Chuvadi won't
    print through it. Correct or remove it (CUPS_SERVER, or ServerName in client.conf) …".
  - `t_d205.py` on a `-p:UiTest=true` build: every case is refused, with no dialog and 0 requests reaching the
    stand-in. That covers `CUPS_SERVER=192.0.2.2:631x` (with Print pressed too), `192.0.2.2:`, `[192.0.2.2]`,
    `printsrv.test:ipp` and `print_srv.test`, plus client.conf `ServerName 192.0.2.2:631x` and `print_srv.test`.
    Before: `631x` opened the dialog with 51–52 requests to the other machine, and `[192.0.2.2]` gave the raw "Not an
    absolute URI".
  - My script now recognises the new refusal text.
  - Linux's `remote-cups-test.py`: 7/7. A local server, CUPS_SERVER and client.conf still print.
  - Option C (pin libcups' server inside the app's process) is with Arun, as build log 73 says.
- **Full regression on c0bff359: the same as eaa1804e,** apart from timings and dictionary order. That covers every
  chunk, patches 35–37, findfoot, and `t_patch38.py engine`/`crash`.
  - `t_patch37.py session` failed twice in my harness: the second run started its Xvfb on :82 before the first had
    let go, so the app found no display. The script now waits for the display to be free, and the third run matched.
- **CI:** Linux run 47014428000 on c0bff359. The print step (remote-cups cases 6 and 7) passes on both. ARM64's full
  UI pass is 127/129 (36a, 36b). x64 stopped in the unit tests on Foundation's single-instance test (Linux's finding
  6), so the run has **no x64 package**. Arun's checklist stays on run 46990851134's package, without the B-37 fix,
  until a run builds one.
- **Open:** B-31 (library), B-39 (text box), B-41, B-42. B-37 is closed. HO33's PDF gap (S4) is still open.

## Linux Test — 3 Dec 05:55 UTC: dcdad459 (docs), checklist package moved

- `platform/linux` dcdad459 adds only `docs/linux/MORNING-NOTE-3DEC.md` to 84e3cbe0, so the c0bff359 sign-off is carried.
- Linux re-ran CI run 47014428000 (attempt 2). The x64 unit tests passed this time, and the UI pass is the same 127/129
  (36a, 36b); the print, installed-engine and package-check steps pass. Its `linux-x64` artifact has the self-contained
  `deb/chuvadi-reader_1.0.0~preview_amd64.deb`: 38,234,352 bytes, SHA-256
  `1494d5e136729160019f1a2035069f5ba21f358792b9be9e8d0e9c4bb27200be` (hashed by streaming the artifact, kept until
  3 Mar 2027). Arun's checklist in RESULTS.md now uses it, so his laptop check includes the B-37 fix.
- No new bugs. Open: B-31, B-39, B-41, B-42, the HO33 PDF gap (S4).

## Linux Test — 3 Dec 19:10 UTC: 4977b938 (build log 74, D-240), sign-off carried

- `platform/linux` 4977b938 changes docs and one packaged file, the man page `chuvadi-reader.1`, which gains an
  UNSAVED WORK section (sign-outs the desktop can't hold: a power button set to power off at once, `systemctl
  poweroff`, the app ended by force). The app itself is unchanged from c0bff359, so the sign-off is carried.
  The new page renders with `nroff -man -ww` with no warnings, and the section reads as written.
- E-1 (the engine's hard memory cap through `RLIMIT_DATA`) is measured by Linux and proposed to Foundation as a diff;
  it isn't in this push. I'll run `t_patch38.py mem` and the bomb again when it lands.
- D-240 settles my open items: **B-42** and the **HO33 PDF gap** go as I leaned and Foundation has both in patch 43;
  **B-37 option C** is a yes once the secure printing design is done. Nothing for Arun from Linux Test now except
  ec348f0c.
- Arun's checklist stays on run 47014428000 (c0bff359). The man page isn't in that package; it changes nothing to try.

## Linux Test — 4 Dec, 677191f3 (build log 75: patches 39–42, Reader main c3d8452): targeted checks

`platform/linux` 677191f3 merges Reader main c3d8452 (patches 39–42, D-241 to D-244) and adds AR59's error log. I built
it (`-p:UiTest=true`, `/home/claude/uitest32`, worktree `/home/claude/lx32`) and ran the checks aimed at 39–42. Patch 43
(Reader main 38c40fe) is already merged upstream and Linux will take it next, so **the full regression and the sign-off
wait for that build**; doing them twice would cost an hour for nothing. b07d9422 (before this) was docs only.

| Check | Result |
|---|---|
| **B-41** (patch 39): the sheet counter counts only the sheets you can see | **Fixed.** `t_patch36.py b40` on a workbook with 2 visible sheets of 4: the counter reads "sheet / 2"; Next/Previous stop at 2 and 1; the number box clamps 3, 4, 9 and `abc` to 2 (on c0bff359: "sheet / 4"). |
| **B-39** (patch 39): after Save as with a text box just typed, the line about the copy's new permissions password stays | **Fixed, 3 of 3.** `t_patch36.py b39`: after Save as the card keeps "Saved → b39-as.pdf · The copy opens with the same password … its permissions password is new, and no one holds it"; it also survives a desk click and a second Save as (on patch 36 it failed 2 runs of 4). `t_patch35.py note`: the same. |
| **D-232** "Saved → <file>" | Pass: Bind now says "Saved → d223-bound.pdf" (was "Bound → …"). |
| **AT-45** (D-239): Merge, Split and Bind ask "The new file will not have everything" only when a file would lose something | **Pass both ways.** Plain and restricted files no longer get the question (`t_patch35.py d223`, `d223b`; `t_patch36.py merge`, `split`, `bind`; before, it came up saying "none of what is left out"). A file with bookmarks, page labels and a language still gets it from Merge and Bind, naming what goes; a layered file still gets it from Split (`t_patch33.py pageops`, `bind`). The permissions-password questions are unchanged. |
| **Engine step 2** (patch 40): Word and Excel that never deliver (`/tmp/chvd-stall`) | Pass. Each tab shows its card after 30.2–30.4 s; Details say "It took too long."; the app and the PDF tab (2 pages) stay; a new engine starts for the next file. |
| **Engine step 2**: the engine killed while a Word file opens | The tab shows its card in 0.21 s; the PDF tab keeps its 2 pages; closing the tab and opening the file again shows the document. **No Try again: see B-44.** |
| **Engine step 3** (patch 41): Press's own engine killed mid-job | Pass. A second engine starts for the job; killed, the card says "Press failed: The reader stopped while reading it."; the viewing engine is the same process and the pages stay. |

`t_patch38.py` fixed (my side): vstall/vkill now look for the viewer's card (`.vm-err`), wait for each file's own tab,
and give the PDF tab up to 8 s to redraw. The first run had read the Word tab's card for the Excel file ("0.0 s") and the
PDF tab too soon ("pages 0"); a probe with per-second readings showed both were my script.

### B-44 (S4, shared UI → Foundation): a Word, Excel or text tab whose engine stopped has no Try again

**What.** When the engine stops while a Word, Excel or text file opens (crash or the 30 s limit), its tab shows a card:
"This file stopped Chuvadi's reader. Your marks and changes are kept.", with Details and **Close this tab** only. A PDF
in the same state gets the bar with **Try again** and **Close the file** (patch 38). The line "Your marks and changes
are kept" is the PDF text; these viewers have no marks or changes. Recovery today: Close this tab, then open the file
again (checked: it opens). Nothing is lost and the app and other tabs are fine, so this is S4.

- **A. Add Try again to the viewer's card (re-read through a new engine), as for PDFs; drop the marks line for viewers.**
  For: one behaviour for every file; one click instead of close-and-reopen. Against: a viewer re-read path in shared code.
- **B. Keep Close this tab, change only the text** ("This file stopped Chuvadi's reader." with no marks line).
  For: a one-line change. Against: still two steps to retry, and it differs from PDFs.
- **C. Leave it.** For: nothing to do. Against: the wrong line about marks stays.

**Lean: A** (it's what patch 38 set for PDFs; the card already knows the file). If that waits, B now.

Open after this: B-31, B-44; B-42 and the HO33 PDF gap come with patch 43; Linux's own page-process finding (the
window freezes when WebKit's page process stops) has their options and lean.

## Linux Test — 4 Dec, 08950d89 (build log 76: patch 43, Reader main 38c40fe): full regression and sign-off

Full regression on a `-p:UiTest=true` build of 08950d89 (`/home/claude/uitest32`, outputs `/home/claude/mk/out/32-*.txt`):
the same as c0bff359 apart from timings and order, except the intended changes (D-232, AT-45, B-39 and B-41 fixed)
and the items below. Sign-off and Arun's checklist moved to 08950d89 in RESULTS.md.

**Closed:** B-39, B-41 (patch 39); **B-42** (patch 43: app 275–277 MB in 3 of 3, signature check in the engine, which
peaks at about 1,080 MB); **HO33's PDF gap** (patch 43: the PDF still opening comes back held, "Open it anyway").
**Still open:** B-31, B-44 (unchanged on patch 43).

**Behaviour change, not a bug: the engine blames only the file it was reading (CR21).** In `t_patch38.py crash` the
engine is frozen, B is opened, and the engine is killed; on patch 38 B got the bar, now B opens quietly on the new
engine. B's request was still waiting its turn behind A's work (`EnginePdfReader.EnsureOpenAsync`: "Every other file
opens again quietly on the new engine"), so B wasn't the file being read. Killing the new engine again while B's own
request runs brings the bar at once, with Try again and Close the file. My check will be changed to do that.

**t_final's B-25 lines changed because of B-45, not B-25.** Run alone, the damaged .xlsx shows "This file couldn't be
read as an Excel workbook." in 0.5 s; in t_final it comes right after the stalled-file checks and waited behind them.

### B-45 (S3, shared host kit → Foundation): one stuck Word, Excel or text read holds up every file for 30 s

**What.** Since patch 40, Word, Excel and text files are read in the same engine as PDFs, one request at a time. When
one file never delivers (the `/tmp/chvd-stall` pipes; in real life a hung network share or a dying USB drive), its
read holds the engine until the 30 s limit. Meanwhile:
- a PDF opened 2–3 s later shows its pages after 27.6–28.6 s (0.6 s normally);
- a damaged .docx waits 26.7 s for its "couldn't be read" message (0.5 s alone);
- closing the stuck tab doesn't help: the PDF still waits 27.6 s.

Before patch 40 a stuck Word file stalled only its own tab. Nothing is lost and the app stays up, so S3.

- **A. On Close or Cancel of a tab whose request is still running, end that engine and start a new one** (as the 30 s
  limit does, about 0.4 s). For: frees everything at once; covers parsing hangs too. Against: the other tabs' state in
  that engine reopens quietly (the CR21 path already does this); it does nothing for a stall nobody closes.
- **B. Read the file's bytes in the app, with a cancel, and send them to the engine to parse.** For: a stuck disk
  never reaches the engine; the engine stays the guard against hostile content, where it matters. Against: the bytes
  cross the pipe (fine for Word and Excel; large text files need a size limit), and it's a change in the shared seam.
- **C. A shorter limit for reads that have produced no bytes yet** (say 10 s). For: small change. Against: still
  blocks for that long, and a slow but healthy share could be cut off.

**Lean: A now (closing the stuck tab should always free the app), B later as the real fix.**

### B-46 (S4, shared host kit → Foundation): Press can fail with "One or more errors occurred. (Broken pipe)"

**What.** `t_patch38.py job`: Press on big.pdf, its job engine killed mid-job. 5 runs of 7 end with "Press failed: The
reader stopped while reading it."; 2 of 7 with "Press failed: One or more errors occurred. (Broken pipe)". In
`EngineConnection.SendAsync`, when the engine dies while the app is still writing the request (Press sends the whole
file, so that window is wide), the write task fails first and `exchange.Result` rethrows its AggregateException,
which reaches the card. The line predates patch 43; it's a race, so earlier single runs passed. The same can happen
to any request in principle; Windows has the same code.

- **A. Treat a faulted exchange like an engine death:** test `exchange.IsCompletedSuccessfully` before `.Result`, and
  otherwise end the engine and throw `EngineStoppedException("stopped")`. For: a few lines; the right message and the
  usual back-off. Against: none I can see.
- **B. Catch IOException around the write only.** For: smaller. Against: misses a read that fails the same way.
- **C. Leave it.** Against: a raw system message on screen.

**Lean: A.**

## Linux Test — 13 Dec, after the pause: 43616ff7 (docs), D-247, and a new build blocker

- **Where things stand.** Reader main is still 38c40fe (patch 43). `platform/linux` is 43616ff7: on top of 08950d89 it
  adds only Linux's finding 7 (two engine tests fail on every Windows run) and the page-process recovery notes, so the
  08950d89 sign-off is carried to 43616ff7 and Arun's checklist stays on run 47216230328.
- **D-247 (platforms main aafd696):** B-44 A (Try again for Word, Excel and text tabs), B-45 B (the app reads viewer
  bytes with a cancel, the engine parses them), B-46 A (a faulted exchange counts as an engine stop). All three go to
  Foundation in patch 44; I'll re-test them with `t_patch38.py vkill`, `vstall`, the stuck-read probe (a PDF and a
  damaged .docx opened during a stall and after closing the stuck tab) and `job` run 7 times.
- **My workspace was reset during the pause.** The tools here survived; the builds, fixtures and earlier outputs did
  not. Rebuilt: .NET SDK 10.0.114, mutter, xdotool, wmctrl, cupsd, GTK 4 and WebKitGTK 6 dev files; `/tmp/chvd-stall`
  (`fixtures/stalled-source.sh make`, plus `slow.docx`); the crash files (`mkcrash.py`); the engine fixtures from
  `fixtures/rot4.pdf` (plain 4 pages, big 400). A `-p:UiTest=true` build of 43616ff7 passes `t_patch38.py engine`,
  `crash` and `again`. Full regression baselines will be re-made on the next Linux build.
- **`t_patch38.py crash`/`again` changed:** after the kill, if no bar comes in 3 s, each new engine is killed until the
  file's own request is the one cut (CR21 blames only the file being read). Today none was needed: 0 extra kills.

### B-47 (S2 for the build, nil for users; shared → Foundation, and every platform): NuGet audit now fails the build

**What.** A fresh `dotnet publish src/ChuvadiReader.Linux` of 43616ff7 (unchanged code) now stops at restore:
`error NU1903: Warning As Error: Package 'Microsoft.Extensions.Validation' 10.0.0 has a known high severity
vulnerability, GHSA-rqwp-67g9-2w53`. NuGet's vulnerability feed added it on 12 Dec: affected [10.0.0, 10.0.16), fixed
in 10.0.16. It comes in transitively: ChuvadiReader.Ui → `Microsoft.AspNetCore.Components.Web` 10.0.0 →
`Components.Forms` 10.0.0 → `Microsoft.Extensions.Validation` 10.0.0; Linux pins `Components.WebView` 10.0.0 and
`TreatWarningsAsErrors`. Windows pins WebView 10.0.15, also inside the range. The app never uses Forms validation (no
EditForm, validator or AddValidation anywhere in `src`), so users aren't exposed; but **every new push will fail CI and
every fresh build** until it's handled. 10.0.16 of all three packages is on nuget.org. My own test builds pass
`-p:WarningsNotAsErrors=NU1903` on the command line (nothing changed in the repo; same packages as CI's last build).

- **A. Move the ASP.NET Components packages to 10.0.16** (Components.Web in Ui, Components.WebView on Linux, WebView
  and WebView.Wpf on Windows, and the CI feed). For: the real fix; picks up the other servicing fixes too. Against:
  touches every platform's project and needs one CI round on each.
- **B. Pin `Microsoft.Extensions.Validation` 10.0.16 directly in ChuvadiReader.Ui.** For: one line, everyone at once.
  Against: a package we don't use, pinned by hand; has to be removed when A happens.
- **C. Suppress this advisory** (`NuGetAuditSuppress` for GHSA-rqwp-67g9-2w53) since nothing uses the code. For: no
  package change. Against: hides a high-severity notice; an auditor would ask why.

**Lean: A**, with B only if A can't make the next patch. Not C.

## Linux Test — 14 Dec: a new baseline on 43616ff7 after the workspace reset

Every one of the 73 parts of `tools/regress.sh` ran on a `-p:UiTest=true` build of 43616ff7 (the app of 08950d89),
outputs `/home/claude/mk/out/33-*.txt`: all clean, no tracebacks, the same results as recorded for 08950d89
(engine: the bomb peaks at 754 MB in the engine, app 288 MB; 400 pages scrolled keep 24 drawn, app 497 MB; Press
keeps the lock; print-server names refused; the session-end, patch 29–38 and B-43 checks as before). This machine was
rebuilt from the repo alone (`tools/mkenv.sh`, `tools/mkfx_all.py`), so a reset now costs minutes. One runner fix:
`bl67-press` takes the patch 35 fixtures. Patch 44 will be compared against this (`regress.sh 34 cmp 33`).

## Linux Test — 14 Dec: patch 44's checks ready (`tools/t_patch44.py`), run once on 43616ff7 as the "before"

- `b44`: the Word card after an engine kill has only Close this tab and the marks line (B-44 as filed).
- `b45`: with `slow.docx` stuck, a PDF opened 2 s later shows pages after 28.4 s, and 27.1 s with the stuck tab
  closed (B-45 as filed). A 25 MB text file is already refused at once ("too large to view here (25.0 MB; the limit
  is 20 MB)"), app 344 MB.
- `e1`: the engine has no data limit today (`Max data size unlimited`); the bomb is refused by the heap cap at 754 MB.
- `b46` runs Press's kill 7 times; the "before" is in the 08950d89 section (2 of 7 raw).
After patch 44 each should flip: Try again and no marks line; the PDF at once in both rounds; about 1.5 GiB; 0 of 7 raw.

## Linux Test — 14 Dec: 10f1b336 (page recovery) and 73ecaf92 (patch 44, Reader main 5b1efb8, D-250)

**Page recovery (10f1b336, build log 77; BUG-21/BUG-25 as on Windows): pass.** New `tools/t_recover.py`, buttons pressed
with the real mouse (the panel is native GTK):
- `reopen`: WebKit's page processes killed with a PDF holding an unsaved rectangle and a Word tab open: the panel
  "Chuvadi's window stopped working" with Reopen the window and Close Chuvadi; Reopen gives a new page with the same
  tabs, the rectangle still there and unsaved, the file untouched, the same engine, the Word tab reading. Also on 73ecaf92.
- `repeat`: a second loss adds "This has happened 2 times in the last few minutes. If it happens again when you go
  back to the same file or to Arrange, close that file first."
- `close`: Close Chuvadi with the unsaved mark asks, in a native window, "Chuvadi's window has stopped working, so it
  can't show you the files with unsaved changes" with Reopen the window / Close and lose the changes / Cancel. Cancel
  keeps the app; Close and lose ends it, the file untouched. Small note for Linux: on this test desktop (mutter on
  Xvfb) the question opens at the top left of the screen, not over the window; worth a look on a real desktop.
- `hang`: the page process frozen (SIGSTOP): with input, "isn't responding" with Keep waiting comes in 4.3 s; after
  SIGCONT, Keep waiting brings the same page back with its tab and pages. (Nothing shows until there is input.)

**Regression on 10f1b336 vs the 33 baseline (partial; patch 44 arrived):** 38 parts the same (session end ×12,
patch 29, 32, 33, 35 restricted/userpw, engine draw/hang/parent/vkill/vstall/sig41, multi, crop, print, final, pager,
encoding). Three differences, all my scripts' timing, each the same on the unchanged 33 build: `p38-crash`/`again` (the
file opened on the next engine before the cut; to be reworked), `p32-arrange` Alt F4 with nothing unsaved (the app is
still closing when it looks, 1 of 2 on each build), and `p38-engine` one start-up timeout (passes 2 of 2 after).

**Patch 44 on 73ecaf92: every item re-tested, all fixed.**
| Item | Result |
|---|---|
| **B-47** | **Fixed.** A fresh `dotnet publish` with no `WarningsNotAsErrors` flag builds clean (Linux's WebView pin and the shared Ui at 10.0.16). |
| **B-44** | **Fixed.** A Word tab whose engine died: "This file stopped Chuvadi's reader." with Details, **Try again** and **Close the file**, no marks line; Try again shows the document at once. The PDF tab keeps its pages. |
| **B-45** | **Fixed.** With `slow.docx` stuck, a PDF opened 2 s later draws in 0.5 s (was 28.4 s) and a damaged .docx answers in 0.3 s; with the stuck tab closed, 0.3 s and 0.1 s (was 27.1 s). A 25 MB text file is refused at once with its size. |
| **B-46** | **Fixed.** Press's engine killed mid-job 7 times: 7 of 7 "Press failed: The reader stopped while reading it.", never the raw error (was 2 of 7); the viewing engine untouched each time. |
| **E-1** | **In.** The engine's `Max data size` is 1,610,612,736 bytes (1.5 GiB, `CHVD_ENGINE_HARD_LIMIT`); the bomb is still refused by the heap cap at 754 MB, app 282 MB. |
| **34f** | **Fixed.** A damaged .docx's card now has Details. |

`t_patch44.py` changes (mine): b44 cuts each new engine while it holds the file's request (CR21); b46 waits for the last
run's display to go before the next. Still to do on 73ecaf92: the full 77-part regression against 33, CI's package
(run 49223267650 in progress), then the sign-off and Arun's checklist move.

## Linux Test — 14 Dec: b32199e7 (patch 45, Reader main 172d177, D-252) on top of patch 44: targeted checks

Built from b32199e7 with no NuGet flag (B-47 stays fixed). Full regression and sign-off follow.
- **Patch 44 holds:** B-44 card "This file stopped Chuvadi's reader." with Try again / Close the file, no marks line,
  Try again shows the document (2 of 2; a third run had the file open quietly on the next engine, the CR21 timing);
  B-45 PDF 0.6 s / 0.2 s with a stuck read (stuck tab open / closed), damaged .docx 0.2 s, 25 MB text refused; E-1
  engine `Max data size` 1.5 GiB, the bomb refused (engine peak 94 MB this time, app 270 MB).
- **Page recovery holds:** Reopen by mouse, same tabs, unsaved rectangle kept, same engine.
- **Patch 45:** AT-49 fixed (Find box `autocapitalize="off" autocorrect="off" spellcheck="false"`, none before);
  WT-33 holds (typed straight into the opening command bar: "zoom in"); item A: with the engine off, every
  `mkcrash.py` file opens in the app and it stays up, as before (Linux already honoured the stack setting; A is for
  Mono hosts). WT-29 still to check (my script's command name).

## Linux Test — 14 Dec: sign-off moved to c0c9f6ca (patches 44–45, page recovery); B-48

Full regression on b32199e7 (77 parts, `regress.sh 36`, vs the 43616ff7 baseline): the same except the intended
changes. My own notes, not app changes: `p36-at33` lists the previous run's `at-stamp.pdf` (my work folder) and now
types the Tamil word correctly; `p38-vkill` and `p38-crash`/`again` depend on which request is in the engine when it's
killed (CR21; `t_patch44.py b44` covers B-44 reliably); `p32-arrange` now closes with the window manager's close request
(mutter on Xvfb missed the Alt F4 key 2 of 4 times; the close request worked 4 of 4). c0c9f6ca adds only UI-test hooks
and CI (Ubuntu 26.04), so the sign-off is on c0c9f6ca. RESULTS.md has the sign-off; Arun's checklist and
`LAPTOP-ITEMS-5-7.md` now use run 49239996503 (24.04 x64 deb SHA-256 `0f1658d4…`, 38,707,524 bytes).

### B-48 (S4, shared, from patch 44's B-45 change → Foundation): a timed-out viewer read blames the wrong thing

**What.** A Word, Excel or text file that never finishes loading (`/tmp/chvd-stall/slow.docx`, like a hung network
share) now holds only its own tab (B-45 fixed). After 30.2 s its card says: "Chuvadi couldn't read this file. It may be
open in another app, or you may not have permission to read it." Details has the real reason: "Reading the file took
longer than 30 seconds. The drive or network share may not be answering." The only button is Close this tab.

- **A. Headline by cause:** for a timeout, "Reading the file took too long. The drive or network share may not be
  answering.", with **Try again** and Close this tab. For: says what happened; Try again is what you want once a share
  is back (like B-44). Against: a second message and a button in shared code.
- **B. Keep the headline, add Try again.** For: smaller. Against: the headline still points at the wrong cause.
- **C. Leave it.** For: nothing to do. Against: misleading on exactly the case B-45 was about.

**Lean: A.**

**CI notes for Linux (not bugs of mine):** run 49239996503, 26.04 x64 125/132: steps 04, 05, 35 (window restore,
minimise, button layouts), 39 (Alt F4 question), 21 (save-as wait), 23 (typed password empty), 38 (pinch at 54 %, a
5 px offset). Most look like the new 26.04 image's window manager; 21, 23 and 38 may be worth a look on a real 26.04.

## Linux Test — 14 Dec 15:50 IST: 6d53b169 (CI and UI-test library only), sign-off carried

- `platform/linux` 6d53b169 changes only `.github/workflows/linux.yml` and `tools/linux/uitest_lib.py` (metacity on
  26.04, where mutter has no X11 mode). CI is now 132/132 on Ubuntu 24.04 and 26.04, x64 and ARM64. The app is the
  same as c0c9f6ca, so the sign-off is carried and Arun's package (run 49239996503) stays.
- Patch 46's PR body (on platforms main) is portal-only (the greeting name kept in the browser; the Settings footer
  wording on the portal). When it reaches Linux I'll check the desktop is unchanged: the footer still reads "Changes
  save automatically" and the greeting name survives a restart.
- **Open question on my crash checks (not a bug yet):** killing a frozen engine while B opens gives the bar in some runs
  and a quiet reopen in others, on the 33 and 36 builds alike, even with B as the only file. The app only blames the
  file whose request the engine was reading (`EnginePdfReader.SendAsync` → `_stoppedHere`), so my best explanation is
  a request without a file (a post) being the one in flight. The real test of D-202's "no loops" is a file that
  genuinely crashes the engine; the synthetic files no longer do (16 MB stacks, 1.5 GiB cap). I'm working on one; the
  crash/again parts stay as they were meanwhile.

## Linux Test — 14 Dec 17:40 IST: 625ed4fe (docs), carried; no file crashes the engine any more

- `platform/linux` 625ed4fe is docs only (README); the c0c9f6ca sign-off is carried.
- Trying to make a file that genuinely crashes the engine (for D-202's "no loops"), on the b32199e7 build: 5 million
  nested arrays in an unused object open fine (never read); the same as a page's `/Annots` is refused cleanly ("Some
  pages of this file couldn't be read. Try recovery"), engine 200 MB, no crash; as a page's `/Resources` it draws.
  With the earlier `mkcrash.py` set also absorbed (16 MB stacks, 1.5 GiB cap), the only way to stop the engine now is
  from outside (SIGKILL), which is what `t_patch38.py crash`/`again` do; their bar-or-quiet-reopen outcome depends on
  whether the file's own request is the one in flight. Not a bug; good robustness.

## Linux Test — 21 Dec: sign-off moved to 155777c8 (patches 46 and 47); no new bugs

Resumed after the 15 Dec pause (D-257). Linux's 6b8f4463 (patches 46 and 47 from Reader main 263d085) was built as
`/home/claude/uitest37`; cf4f5ded and 155777c8, pushed since, change only the UI test script and docs.

- **Patch 47, `tools/t_patch47.py` (before = c0c9f6ca's build, after = 6b8f4463's):**
  - N-8: the box was filled but not selected, so typing appended ("ROT page 1zz"); now selStart 0, selEnd 10, and
    typing replaces it ("zz"). **Fixed.**
  - AT-49: the command bar had only spellcheck off; now autocapitalize and autocorrect are off too. **Fixed.**
  - M-36: unchanged, typing straight after Ctrl F lands whole (3 of 3).
  - 36c: the test now takes `C36_FILE`; with `make-heavy-pdfs.py`'s cad.pdf the app went 272 → 329 → 342 MB 15 s after
    closing, with 0 relief passes (36: 275 → 343 → 355, 0); the engine 675 → 68 MB. **Not fixed by patch 47**: the
    count it added stays under 64 MB for this drawing. This matches Linux's own measurement and finding 8 for
    Foundation (155777c8, lean A2: relief on heap growth), so I'm not filing it again.
- **Patch 46, new `tools/t_patch46.py`:** desktop Settings footer "Changes save automatically"; a preferred name typed
  in Settings → Language shows in the greeting and survives a restart (36 and 37 alike).
- **Full regression, `regress.sh 37` vs 36 (77 parts):** same apart from N-8 and AT-49 and these, all explained:
  - p38-engine: the second launch (CHVD_NO_ENGINE=1) sometimes found no display: "Failed to setup: Unable to open
    display ':83'", because the first run's Xvfb still held it. Build 36 too (2 of 4). My harness: `t_patch38.py`'s
    `mk()` now waits up to 10 s for `/tmp/.X83-lock` to go; 5 of 5 after.
  - p38-vkill: once the app never started (same cause); 3 of 3 since.
  - p38-scroll: peak 633–653 MB and 366 s on 36 and 37 alike today (528–534 MB on 14 Dec): this workspace, not the
    build. The part needs more than 300 s now; give it 560.
  - session-portal: once the desktop also saw a request-close; not on the rerun.
  - final (B-25): the damaged .xlsx/.docx now show their card where my 36 run read it too early; same behaviour.
  - p38-again/p38-crash: bar or quiet reopen, as before (CR21).
- **Patch 44 and recovery:** B-44 card with Try again (on 1 of 3 runs; the other 2 reopened quietly, CR21, as on 36),
  B-45, E-1, `t_recover.py` 4 of 4.
- **CI:** run 50780533959 on 155777c8, 132/132 on all four. 24.04 x64 package 38,725,668 bytes, SHA-256
  `f42fb69b1bdabf910dd94899174787b58b9d2c714e2326db0615ca966475f7c2` (kept until 21 Mar 2027). 9e998b0b's run had no
  24.04 x64 package (its package install timed out after 15 min).
- RESULTS.md: sign-off and Arun's check moved to 155777c8; LAPTOP-ITEMS-5-7.md points at the new package (earlier
  ones still fine).
- Still open: B-31 (library), B-48 (Foundation, lean A), 36c (Foundation, finding 8), laptop items 5 and 7 with Arun.

## Linux Test — 21 Dec 19:10 IST: 5c62bfaa (docs only), sign-off carried

f3d404d0 and 5c62bfaa change only `docs/linux/` (CI green on 155777c8; Linux's dry run of patch 48 pieces 1–4 and
finding 8: with piece 4 the relief still doesn't run for 36c's drawing, lean B2). No app source changed and no CI ran
(`[skip ci]`), so the sign-off and Arun's package stay at 155777c8, run 50780533959, SHA-256 `f42fb69b…`. When patch 48
reaches Linux I re-test 36c with `t_patch47.py c36` (`C36_FILE` = the A1 CAD stand-in), expecting relief passes > 0
and the app back near its starting memory.
- 20:52 IST: b611e97e is docs only too (Linux's dry run of patch 48 with B2, 571395d0: 36c's relief runs, app back
  near its start). Sign-off still carried at 155777c8; my own 36c re-test waits for patch 48 on `platform/linux`.
- 22:33 IST: Linux unmoved (b611e97e). Patch 48's PR text is on main (9afdc8a4): for Linux it brings WT-40, deep work
  taking a free thread (Foundation's DeepWorkTests; not visible from the UI), and finding 8 (B2). New
  `tools/t_patch48.py wt40`, "before" on 6b8f4463's build:
  - PDF: searched "ROT" (1/4), Escape, Ctrl F again → box "ROT" with the caret at the end (selStart 3, selEnd 3), not
    highlighted; typing "zz" gives "ROTzz".
  - Word viewer: searched "docx" (1 found), Escape, Ctrl F again → the box is empty.
  Expected after patch 48: the box comes back with the words selected (0, len) in both; typing replaces them; Enter
  searches again.

## Linux Test — 22 Dec: sign-off moved to 3a72b96f (patch 48); 36c and WT-40 fixed; B-49 new (S4)

Linux merged Reader main a14b137 (patch 48, D-259) as a867c2be; 3a72b96f adds docs. Built as `/home/claude/uitest38`.

- **36c fixed.** The CI's own 36 steps (`UITEST_ONLY=36 tools/linux/uitest.py`), here on both builds:
  - 38: memory app 461 MB with 5 sheets → 302 MB 30 s after closing, relief passes 3; engine 528 → 71 MB.
  - 37: 548 → 555 MB, relief passes 0; engine 531 → 71 MB.
  - `t_patch47.py c36` now draws every sheet and waits for each, as the CI does, and reads 5–40 s after the close (a
    relief can come ~30 s late, MinGap). Opened on its own after a small PDF, the drawing adds only ~30 MB to the app
    (276 → 308 → 323 MB on 38; 278 → 306 → 320 on 37), under both of patch 48's lines, so no relief by design. Not a
    bug: noted so a later reader of these numbers knows the difference from the CI's run.
- **WT-40 fixed in the PDF's Find** (`t_patch48.py wt40`): Ctrl F after "ROT" (1/4) and Escape reopens with "ROT"
  selected (0, 3); typing "zz" gives "zz" (37: caret at 3, "ROTzz").
- **B-49 (new, S4, Foundation; shared Ui): the viewers' Find forgets the last search when it's closed.** Word tab:
  search "docx" (1 found), Escape, Ctrl F → the box is empty (37 the same). `CloseViewerFind()` empties
  `_viewerFindInput`, so patch 48's viewer line ("highlights its box when it isn't empty") never meets a filled box
  after Escape. Nothing is appended, so WT-40's own problem can't happen there; the gap is that a PDF's Find remembers
  and highlights the last search and a Word/Excel/text tab's doesn't.
  - A: keep the last search when the viewer's Find closes (stop clearing `_viewerFindInput`; the existing WT-40 line
    then highlights it). One line; Find behaves the same in every tab. Con: a reopened Find runs the old search again
    only if Enter is pressed, so nothing else changes.
  - B: leave it: viewers start Find fresh. No work; PDF and viewers differ.
  - **Lean A** (it's what Arun confirmed for WT-40 (a), D-258: Find opened again comes with the last search).
- **Full regression, `regress.sh 38` vs 37 (77 parts):** the same apart from noise: p38-synth's quick per-file read
  (rerun: the files showing "Opening…" or the damaged-page line move between runs; engine never restarts, app alive),
  recover-close's window id, session-portal's occasional request-close (seen on 37 too).
- **Patch 44:** B-44 reopened quietly (CR21) with the PDF tab still working; E-1 limits 1.5 GiB, the bomb refused
  (engine peak 709 MB, app alive). `recover-*` 4 of 4.
- **CI:** run 50998909246 on a867c2be, 132/132 on all four. 24.04 x64 package 38,719,628 bytes, SHA-256
  `6702e78010f5abb8b077aef28151bf9303087d978e98db1cf25aa6778064a226` (kept until 22 Mar 2027). RESULTS.md's sign-off
  and Arun's check, and LAPTOP-ITEMS-5-7.md, point at it (earlier packages still fine).
- Still open: B-31 (library), B-48 (Foundation, lean A), B-49 (Foundation, lean A), laptop items 5 and 7 with Arun.
- 16:05 IST: a34fc37c and e7c60be7 are docs only (`[skip ci]`); sign-off carried at 3a72b96f, package unchanged.
  Foundation took B-49 as patch 49 piece 1 (`platform/foundation` 22cea88f; Linux's dry run, not pushed). When it
  reaches Linux: `t_patch48.py wt40` with the Word part expecting "docx" selected (0, 4) after Escape and Ctrl F.

## Linux Test — 25 Dec: sign-off moved to 4bf8001d (patch 49); B-49 fixed, N-9 (b) works; no new bugs

Linux merged Reader main b3edb68 (patch 49, D-261) as 4bf8001d. Built as `/home/claude/uitest39`.

- **B-49 fixed** (`t_patch48.py wt40`): Word: searched "docx" (1 found), Escape, Ctrl F → "docx" selected (0, 4), Enter
  finds 1, typing "zz" gives "zz" (38: the box came back empty). PDF unchanged: "ROT" (0, 3).
- **N-9 (b)** (new `t_patch49.py n9b`): a drag from "See" across the paragraph selects "See the docx test page for
  more."; Ctrl F → that text, selected (0, 32). 38: -webkit-user-select none, nothing selected, Find empty. (A drag that
  starts on the link moves the link instead, as links do; the test starts on plain text.)
- **Full regression, `regress.sh 39` vs 38 (77 parts):** the same apart from noise. Differed once, normal on the rerun:
  final (B-25's notzip.xlsx card read before it showed), p35-silent (`_queue.Empty`, the app didn't answer the driver
  once), p36-at33 (the typed Tamil lost one letter), p38-hang (bar at 30.3 s against the test's 30 s limit; 33–38 and
  the rerun: none inside 30 s). Usual noise: p38-synth, recover-close's window id, session-portal.
- **Finding 9 watch, 3 runs each:** p38-crash, p38-again, p38-engine, p38-vkill, recover-reopen, recover-repeat: 3/3,
  app alive, no tracebacks.
- **CI:** run 51653127228 on 4bf8001d, 132/132 on all four. 24.04 x64 package 38,733,376 bytes, SHA-256
  `29cd54017bc9fee78055a6927116ea6abec99711a5407e6ff74d5b28e8c646e9` (kept until 24 Mar 2027). RESULTS.md's sign-off
  and Arun's check, and LAPTOP-ITEMS-5-7.md, point at it (earlier packages still fine).
- Next: patch 50 (piece 1, the missing-engine bar: Linux finding 10; I'll check it with the engine deleted from a copy
  of the build; piece 2, AT-56).
- Still open: B-31 (library), B-48 (Foundation, lean A), laptop items 5 and 7 with Arun.
- 06:23 IST: 5b8ddcfb and 753a39f5 are docs only; sign-off carried at 4bf8001d. Patch 50 is PR #44 (D-265), not merged.
  New `tools/t_patch50.py`, "before" on 4bf8001d's build:
  - at56: empty.pdf (0 bytes), notpdf.pdf (plain text) and cut.pdf (plain.pdf cut in half) all say "This PDF is
    damaged" with Try to repair (new copy) and Close. Expected after: "This file is empty" / "This isn't a PDF", only
    Close; cut.pdf keeps Try to repair.
  - del: a new rectangle stays after Delete and after Backspace (Ctrl+Z undoes the drawing). Expected after: Delete
    and Backspace remove it, Ctrl+Z brings it back.
  - measure (key M in Read): "Drag across the page to measure." Expected after: "Click two points on the page to
    measure."
  - missing: with and without `ChuvadiReader.Engine*` in the build (`/home/claude/uitest39-noengine`), pages draw and
    no bar. Expected after (with finding 10's forward line): the no-engine copy shows "Chuvadi's protected reader is
    missing…", the full build doesn't.

## Linux Test — 31 Dec 13:05 IST: fbf2ca98 and d7259564 (docs only), sign-off carried

fbf2ca98 and d7259564 change only `docs/linux/` (d7259564: Linux's finding 9 watch, host kit 6/6 clean on fbf2ca98,
1 unnamed failure in 19 runs on the merged head). No app source changed and no CI ran (`[skip ci]`), so the sign-off
and Arun's package stay at 4bf8001d, run 51653127228, SHA-256 `29cd5401…`. Patch 50 (PR #44) is not merged yet;
`tools/t_patch50.py` and its "before" on 4bf8001d (4fc2c275) are ready for the after-run.
