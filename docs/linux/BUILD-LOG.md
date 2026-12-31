# Linux build log

## 2026-11-06 — Session 1: host proven end to end

### 1. Inputs read
- Kickoff + rulebook (`docs/coordination/RULEBOOK.md`), package report, `DESIGN-NOTE.md`, handout README
  ("Linux: same as Windows, 12 px window corners, honour GNOME/KDE button layout").
- chuvadi-reader `main` at `c7b9e44` (chuvadi-pdf 3.31.1 + Chuvadi.Fonts 1.0.0).
- Windows host (`ChuvadiReader.Windows`): ~1,500 lines over eight Core interfaces — `IFilePicker`,
  `IImageClipboard`, `IPrintService`, `IAppStorage`, `IUiScale`, `IExternalLinks`, `IWindowControls`,
  `IAppReadySignal`. The Linux host implements the same set.
- Foundation's `PLATFORM-INTERFACE.md`: not published yet. Building the host directly, as instructed.

### 2. Sandbox
Ubuntu 24.04.5, x64, 2 cores, 7 GB, no GPU.
```bash
apt-get install dotnet-sdk-10.0 libgtk-4-dev libwebkitgtk-6.0-dev libwebkit2gtk-4.1-dev xvfb mutter imagemagick dbus-x11
```
.NET SDK 10.0.114 (Ubuntu package). WebKitGTK 2.52.6. Xvfb, mutter, imagemagick: test only.

### 3. Existing projects on Linux
`ChuvadiReader.Core` and `ChuvadiReader.Ui` build unchanged on Linux: 0 warnings, 0 errors.
All 161 tests in `ChuvadiReader.Tests` pass on Linux.

### 4. GTK / WebKitGTK availability (packages.ubuntu.com, checked today)
| Ubuntu | WebKitGTK 4.1 (GTK 3) | WebKitGTK 6.0 (GTK 4) | GTK 4 |
|---|---|---|---|
| 22.04 jammy | 2.50.4 | 2.50.4 | 4.6.9 |
| 24.04 noble | 2.52.6 | 2.52.6 | 4.14 |
| 26.04 resolute | 2.52.6 | 2.52.6 | 4.22 |

Decision pending with Arun (see status). The host is written against GTK 4 + WebKitGTK 6.0.

### 5. WebViewManager API (Microsoft.AspNetCore.Components.WebView 10.0.0)
Abstract `NavigateCore(Uri)`, `SendMessage(string)`; protected `MessageReceived(Uri, string)`,
`TryGetResponseContent(...)`. It serves `_framework/blazor.webview.js` itself and resolves
`_content/...` through the static-web-assets manifest internally (`StaticWebAssetsLoader`), so a host
supplies only a window, a URI scheme and a message pipe.

### 6. Native shim — `src/ChuvadiReader.Linux/native/chvdhost.c` (new)
GTK 4 window (custom chrome: empty hidden titlebar keeps CSD frame and resize edges), WebKitGTK 6.0
view, `app://` scheme (registered secure + CORS-enabled), bridge user script defining
`window.external`, script-message handler, navigation policy (only `app://localhost` loads; user
links go to .NET → `IExternalLinks`), window-level file drop (capture phase), begin-move from the last
press, clipboard image, `GtkFileDialog` (portal), coalesced thread-safe wake.
Ephemeral network session: nothing on disk, so an update can never be served stale assets (the
problem `WebViewCache` solves on Windows).
Built with `-Wall -Wextra -Werror`. 17+ exports, ~40 KB.

### 7. .NET host — `src/ChuvadiReader.Linux` (new)
- `Program.cs`: same service registrations as `App.xaml.cs`; pre-paint colour per theme; opens a
  file passed on the command line after first render; drop rules as Windows (Bench vs Reader).
- `LinuxWebViewManager`: `app://localhost/`, `Dispatcher.CreateDefault()`.
- `GtkHost`: unmanaged callbacks, main-thread queue.
- Platform: `FileAppStorage` (copy of the Windows one, `~/.config/Chuvadi`), `LinuxWindowControls`,
  `LinuxUiScale` (WebKit zoom = whole-window zoom), `LinuxExternalLinks` (`xdg-open`),
  `LinuxImageClipboard`, `GtkFilePicker` (same titles and filters as WpfFilePicker).
- `IPrintService` = `NoopPrintService` until the print design is agreed (card greyed out, not broken).

### 8. Bugs found and fixed in my own code
- Dev build has no `wwwroot` folder → `DirectoryNotFoundException`. Fixed: `NullFileProvider` when
  absent (the manifest supplies the assets).
- I had dropped the host stylesheet link, believing `ChuvadiReader.Windows.styles.css` was a dead link.
  Wrong: the host bundle `@import`s the Ui's scoped CSS. Restored as `chuvadi-reader.styles.css`.
  (Retracted my note about a 404 on Windows — there is none.)

### 9. Result
Home renders identically to the Windows design, maximised, under mutter (screenshot in CI artifacts).

### 10. Startup (published, ReadyToRun, framework-dependent; this VM, software rendering)
| Stage | ms since process start |
|---|---|
| .NET main | 35–88 |
| GTK ready | 124–197 |
| window + web view created | 184–315 |
| window on screen (theme colour) | 337–591 |
| page loaded | 755–1253 |
| Blazor first render | 1277–1815 |

Next: profile page load (WebKit web-process start, CSS/fonts) and Blazor boot.

### 11. Repo
New files only on `platform/linux`. `tools/linux/prepare-tree.sh` overlays them on chuvadi-reader at
`c7b9e44` and fails if any existing file differs. CI: `.github/workflows/linux.yml` (x64 + arm64).

### 12. CI — first runs
- Build, all 161 Reader tests and ReadyToRun publish pass on **x64 and ARM64** runners.
- Launch failed on both: `bwrap: setting up uid map: Permission denied`. Ubuntu 24.04+ sets
  `kernel.apparmor_restrict_unprivileged_userns = 1` (confirmed on the runner); WebKitGTK's bubblewrap
  sandbox needs a user namespace. **Real Ubuntu 24.04/26.04 desktops have the same restriction**, so
  this is a packaging requirement. My sandbox runs as root without AppArmor, which hid it.
  Fix (new file): `packaging/apparmor/chuvadi-reader` — adds only `userns` for our binary, as Ubuntu
  does for its own browsers; WebKit's sandbox stays on. The `.deb` will install it; CI loads it now.
- An x64 run hung 20 min inside `apt-get install` (mirror). Added apt retries/timeouts and job timeouts.
- With the profile: both architectures launch. x64 shows the dashboard. **ARM64 shows only the theme
  colour** — .NET reports first render, but no page pixels reach the screen. Under investigation.
- The launch test only checked the .NET first-render event, so it passed a blank window. Fixed: it
  now requires a real picture on screen (more than 200 colours) within 10 s of first render.

CI startup (ms since process start, 3 runs): x64 window 297–817, dashboard 1071–1961;
ARM64 window 528–996, first render 1533–2565. First launch on a fresh runner pays a one-time
font-cache cost (`gtk init` 2.1 s once, ~80 ms after).

## 2026-11-06 — Session 2: on the Foundation, printing, packages, full UI pass

### 13. Inputs
- `docs/coordination/DECISIONS.md` (D-01…D-54) on main. Applied to Linux: D-01 packages from
  `ci/packages`; D-02 working path + write-back (desktop: none needed); D-04/D-05 contracts + shared
  `AddChuvadiReader` kit; D-06 printing (PDF as-is to CUPS, raster only as fallback, the app's Print card);
  D-21 Show in folder; D-26 combined hooks (merged); D-39 WebKit dividers (applies to `data-platform="linux"`);
  D-50 ReadyToRun publish; D-54 chuvadi-pdf 3.31.2.
- Foundation's `PLATFORM-INTERFACE.md`, `HANDOFF.md`, `STARTUP.md`, `COMBINED-HOOKS.md`.
- The three Linux options from session 1 (Ubuntu releases, runtime bundling, chrome) are not decided yet.

### 14. ARM64 "blank window" — not an app bug
A probe on the ARM64 runner (eight renderer settings, 14 s wait) showed the full dashboard with the default
settings: the session-1 launch test took its screenshot 2 s after .NET's first render, and the ARM64 runner
paints later. The pixel-checking launch test (cfbd462) passes 3/3 on ARM64. The probe branch
`platform/linux-probe` could not be deleted from here (the proxy refuses branch deletion); it is harmless.

### 15. Moved onto platform/foundation
A force-push was refused (it rewrites published history), so the branch takes Foundation by **merge**:
`2c6307f` (tree identical to a rebase, checked with `git diff`), later `8856495` (3.31.2 + combined hooks).
- Registration through `services.AddChuvadiReader(AppStateLifetime.Process)`, then the Linux seams:
  `IPlatformInfo` (Linux, Desktop, Mouse+Keyboard, buttons from the desktop's layout, `CornerRadiusPx` 12,
  `CtrlKeyLabels`), `IAppStorage` (kit's `FileAppStorage`), `IClipboard` (new: text + PNG), `IFileManager`
  (new: D-Bus `org.freedesktop.FileManager1.ShowItems`, else `xdg-open` on the folder), `IAppPaths`
  (`LinuxAppPaths`, see 17), plus the session-1 seams. `prepare-tree.sh` removed (the tree is the full Reader).
- Host page: the Windows shape, `chuvadi-reader.styles.css`, and `<html data-shell="desktop"
  data-platform="linux" data-form-factor="desktop" data-input="mouse keyboard">` for the first paint.
- `ChuvadiReader.Platforms.slnx`: the Linux host was added, which **broke the shared `platforms` CI**
  (it builds that solution on macOS/Windows/Ubuntu runners without GTK headers). Taken out again; the Linux
  workflow builds the host.
- CI now builds from the tree with `scripts/setup-feed.sh`, runs both test projects.

### 16. Linux chrome (handout: same as Windows, 12 px corners, GNOME/KDE button layout)
- **Buttons:** `gtk-decoration-layout` (GTK reads GNOME's `button-layout` and KDE's GTK settings): close on
  the left of the ':' → `WindowButtons.Left` (the Ui's left-hand component), else Right. Checked: default →
  right; `close,minimize,maximize:` → left (screenshots).
- **Corners:** window CSS `border-radius: 12px` with `overflow: hidden` clipping the web view; square when
  maximised, tiled, full screen or `solid-csd` (no compositor). Checked at 8× zoom on a restored window.
- **Pinch zoom off** (a capture-phase `GtkGestureZoom` claims it), as the Windows host turns it off.
  WebKitGTK has no Ctrl+scroll / Ctrl± page zoom of its own.

### 17. Bug found and fixed (host side): saves could land in /tmp
.NET returns "" for the Documents folder when it doesn't exist yet; the kit's `DesktopAppPaths` then gives
no default save folder and Core falls back to the temp folder, so "Chuvadi Documents" would be created
under `/tmp` (wiped at reboot). Seen in the sandbox (no `~/Documents`). `LinuxAppPaths` always uses the
XDG documents folder, else `~/Documents` (created on first save). Reported to Foundation for the shared kit.

### 18. Printing (D-06)
Print card (pages, copies, fit) → **GTK's print dialog** (`GtkPrintUnixDialog`, an OS component; the card
already says "The printer dialog opens next", as on Windows) preset from the card → the **PDF as-is** to
the chosen CUPS queue over IPP with `Chuvadi.Print.Ipp` (`IppDocumentTarget`; queue URI from
`CupsQueues.List`). Settings sent: pages, copies, collate, two-sided, paper size (from the dialog — the
library always sends a paper size, so it must be the printer's), orientation, fit/actual size, page set,
reverse order, pages per sheet, the queue's own options (tray, media type, resolution… — PPD names) and
the Job tab (priority, cover pages, print-at time, billing), each typed as its IPP attribute. The dialog
lists CUPS printers only (GTK setting `gtk-print-backends` = `cups`; GTK 4 no longer reads the GTK 3
`GTK_PRINT_BACKENDS` variable — my first attempt used it and "Print to File" still showed; caught on the
dialog screenshot and fixed). Checked in CUPS's own job file: `sides`, `media iso_a4_210x297mm`,
`print-scaling fit`, `number-up-layout`, `job-priority`, `Resolution 300dpi`, `job-sheets none`,
`job-hold-until no-hold` all accepted, and the job printed. Files with an open password are sent decrypted from
memory (CUPS can't open them), made with the library calls Core uses. Messages as on Windows.
- **Not done (library):** the raster fallback needs `Chuvadi.Print.Pdf.Raster` (no release/tag exists) and
  the router's PDF route needs a font inspector to know every font is embedded. Until then every job goes
  as-is to CUPS, which converts it with its own filters (every local queue accepts PDF).
- Packages: `Chuvadi.Print` and `Chuvadi.Print.Ipp` **1.0.0-rc.2** from the `print-v1.0.0-rc.2` release
  (no checksum file is published), added to `ci/packages`:
  - `Chuvadi.Print.1.0.0-rc.2.nupkg` sha256 `252b6d10204d37069a35040ea89d58e1662a452c4e05fd90a0d8b90cd1049cbf`
  - `Chuvadi.Print.Ipp.1.0.0-rc.2.nupkg` sha256 `82304b782ce23ac5dcb3895e1fee31898abf3c22222f9f9c65c423fba68aa562`

### 19. Bugs found and fixed in my code
- **App kept running after its window closed.** After the GTK loop ends, disposing the WebView manager waits
  on components that clean up through JS interop — the page is gone, so it waited forever. Disposal now
  gets 1 s, then the process ends (as the Windows app ends with its window). Measured: exits ~1 s after Close.
- **Message order to the page.** Blazor's dispatcher can run inline on the GTK main thread; a message sent
  from there was delivered at once and could overtake messages still queued from worker threads. All
  messages now go through one FIFO drained on the main thread. (Prevention: reasoned from how the
  dispatcher works; not observed.)
- **Tests leaked processes** (not an app bug): one `dbus-run-session` per launch left its portal services
  running after the app was killed — 46 D-Bus daemons and 39 portal sets, load average 37 on 2 cores — which
  stalled launches by up to 85 s. Smoke and UI tests now use one session bus per run, as a desktop session
  has. With that: 0 of 40 launches stalled; first render 1.3–1.9 s each time.

### 20. UI test build and harness
- `-p:UiTest=true` adds `UiTestDriver` (stdin: `js`, `commands`, `invoke`, `open`; numbered replies, each
  command on its own task). The shipped build never contains it.
- `tools/linux/uitest.py` + `uitest_lib.py`: Xvfb, one session bus, mutter, the app with a fresh profile;
  DOM clicks for buttons, real pointer and keys (xdotool) for window chrome, typing, drawing and GTK dialogs;
  `make-fixtures.py` writes the PDF (5 pages, page 4 landscape), DOCX and XLSX by hand. Each step checks the
  app is alive, Blazor's error bar is hidden and no new "Chuvadi error" is logged, and keeps a screenshot.
- GTK file dialogs open through the desktop portal (`xdg-desktop-portal-gtk`, another process) — so KDE
  users get KDE's dialog; the harness finds dialogs by title.

### 21. Startup (D-50 ReadyToRun; Arun: "load in milliseconds")
Published Release, ReadyToRun, framework-dependent; this sandbox (2 cores, **no GPU**, software GL);
one warm-up launch, then medians of 12 (ms since process start; `tools/linux` stage marks):

| Stage | Before | After the renderer change |
|---|---|---|
| .NET `Main` | 34 | 30 |
| GTK ready | 110 | 103 |
| services built (`AddChuvadiReader`) | 136 | 129 |
| window + web view created | 156 | 147 |
| navigation started | 192 | 170 |
| **window on screen** (theme colour) | **656** | **177** |
| page loaded (WebKit) | 1116 | 379 |
| **Blazor first render** (dashboard) | **1504** | **785** |

- Showing the window cost ~460 ms: GTK set up its GL renderer, which without a GPU runs in software
  (llvmpipe). Measured alternatives: `GSK_RENDERER=gl` 1420, `vulkan` 1464, **`cairo` 813** (first render);
  WebKit's own switches on top of cairo (no DMA-BUF 781, Skia CPU 796) are within noise.
- Change (shim): **without a DRM render node** (`/dev/dri/renderD*` absent — VMs, remote sessions, CI)
  GTK's CPU renderer is used; **with a GPU, GTK's default stays** (it was not measured here: no GPU in the
  sandbox or on GitHub's runners). A `GSK_RENDERER` the person sets always wins.
- What is left: WebKit's web process + page load ~200 ms, Blazor building the dashboard ~400 ms (shared Ui;
  Foundation's S3 profiling, D-51). Cold first launch after install: ~2.5–3 s (font cache, first WebKit
  process), once.

### 22. Packages (.deb)
`src/ChuvadiReader.Linux/packaging/deb/build-deb.sh <out> [--framework-dependent]`, run on the target
architecture (CI builds amd64 on `ubuntu-24.04`, arm64 on `ubuntu-24.04-arm`).

| | self-contained (default, pending decision) | framework-dependent |
|---|---|---|
| download (amd64) | 36.7 MB | 10.7 MB |
| installed | 105 MB | 25 MB + `dotnet-runtime-10.0` (~70 MB, shared) |
| .NET | inside the package | Ubuntu's package |

- Dependencies from `dpkg-shlibdeps` on every native library (24.04 names, valid on 26.04: `libglib2.0-0t64`,
  `libgtk-4-1`, `libwebkitgtk-6.0-4`, `libjavascriptcoregtk-6.0-1`, `libsoup-3.0-0`…), plus what .NET loads
  at run time: `libicu74 | libicu78` (24.04 / 26.04) and `libssl3t64` (self-contained) or `dotnet-runtime-10.0`.
  Recommends `cups` and a portal backend.
- `libcoreclrtraceptprovider.so` (.NET's optional LTTng tracing hook) is left out: it links
  `liblttng-ust.so.0`, which 24.04 no longer ships, and .NET runs without it.
- Contents: `/usr/lib/chuvadi-reader` (app), `/usr/bin/chuvadi-reader` (symlink),
  `in.chuvadi.Reader.desktop` (PDF / DOCX / XLSX; `desktop-file-validate` clean),
  `in.chuvadi.Reader.metainfo.xml` (`appstreamcli validate` passes; one pedantic note: capital letter in the
  ID, which is a placeholder anyway), icons 16–256 px copied byte for byte from the PNG images inside the
  Windows app's `chuvadi.ico`, `/etc/apparmor.d/chuvadi-reader` (conffile; `postinst` loads it).
- Installed here: `xdg-mime query default application/pdf` → `in.chuvadi.Reader.desktop`; `xdg-open
  five-pages.pdf` started the installed app on that file (first render 1.48 s); the profile compiles
  (`apparmor_parser -Q`). `apt remove` leaves only the profile (standard for a conffile); `purge` removes it.
- Placeholders for Arun: app ID `in.chuvadi.Reader`, Maintainer `Sthraas Intelligence Pvt Ltd
  <maintainer@chuvadi.in>`, Homepage `https://chuvadi.in`, licence "to be confirmed" (no licence file).

### 23. UI test pass (sandbox, x64) — `tools/linux/uitest.py`
Final build: **106 / 106 steps pass** (report and screenshots: CI artifact `linux-<arch>/uitest`).
- Chrome: theme toggle; restore → real drag of the top bar moves the window → double-click maximises;
  Minimise (WM state Iconic + hidden; a compositing WM keeps the window mapped) and raise; Close ends the
  process (exit 0); rail collapse/expand; all 10 Settings sections; all 5 themes; interface size 125/150/100.
- Open through the GTK file dialog (via the desktop portal), pager, every Read rail tool (Print and
  Immersive tested separately), page strip, every Document ▾ item, tab menu, Ctrl K (60 items), and **every
  enabled command in the Ctrl K registry: 44 run, 0 errors** (2 open a dialog, closed by the test).
- Mark: rectangle drawn with a real pointer drag → **Save as new PDF through the GTK save dialog** → valid
  5-page PDF; every Mark rail tool. Protect: **Password-protect a copy** typed into the card → the copy won't
  open without the password, and with it `Encrypted: yes (AES-256)`; every Protect rail tool.
- Arrange: Fetch file through the GTK dialog → the file on the shelf with 5 thumbnails; every rail tool.
- Word and Excel viewers show the fixture content. Shortcuts Ctrl ±/0, Ctrl F, Ctrl Tab, Ctrl O, F11,
  Ctrl Shift W.
- **Print**: Print card (Custom 2-4, 2 copies) → GTK print dialog → the CUPS PDF queue wrote **6 pages:
  2, 3, 4, 2, 3, 4 (collated), 0 images, real font data — vector**; the card said "Sent 3 pages to the
  printer" (Windows wording). Cancel in the dialog sends nothing.
- Harness fixes on the way (all test-side): dialogs belong to the portal process, so they are found by
  title; dismissing never clicks the window's Close; stray keys (1–4 switch modes) avoided by focusing
  the main window and checking typed values; numbered driver replies; functional checks run on a fresh
  process after the toolbar sweep (which toggles every View tool); cups-pdf reuses file names, so output is
  found by time.
- Not covered by automation: dragging a file in from another app (needs a drag source in the test
  session); Show in folder with a real file manager (none in the test session; the fallback ran).

### 24. Compared with the Windows design — `tools/linux/compare-design.py`
Same pages, same documents, 1440 × 900 (the handout's reference), clock hidden: the Ui in **Chromium**
(WebView2's engine) through Foundation's dev-only preview host in its Windows-desktop mode, and in the
**Linux app**. Sheets in `docs/linux/screenshots/compare-*.png`.

| Page | Pixels differing (fuzz 6 %) |
|---|---|
| Home | 6.2 % |
| Reader | 1.8 % |
| Library | 2.3 % |
| Settings | 5.6 % |

Layout, chrome, colours, icons and type match element for element. What differs: text antialiasing
(every glyph edge), 2–3 px of line-height rounding in Settings (WebKit vs Chromium font metrics), data (the
Linux run's Recent list and storage path), and scrollbars (headless Chromium hides them; the Linux app
shows the Ui's styled scrollbar, as WebView2 does). Linux-only by design: window buttons follow the desktop's
layout, 12 px corners when not maximised (`screenshots/linux-buttons-left-gnome-kde-layout.png`,
`linux-12px-corner-8x.png`). The Ui itself implements the handout's D-10 rails partly (DESIGN-NOTE); that is
the Reader chat's work, not a platform difference.

### 25. CI: both architectures green — `.github/workflows/linux.yml`
Run 42225596444 (commit `a77674e`, both architectures green; x64 also green on `dbc989b`), GitHub-hosted Ubuntu 24.04:
build (warnings are errors), both test projects, ReadyToRun publish, launch test, both `.deb` packages, install
of the `.deb` (postinst loads the AppArmor profile; `xdg-mime` default for PDF), launch of the installed app,
CUPS PDF queue, full UI pass.

| | x64 | ARM64 |
|---|---|---|
| `.deb` self-contained (download / installed) | 36.7 MB / 105 MB | 33.0 MB / 115 MB |
| `.deb` framework-dependent | 10.7 MB | 10.2 MB |
| Full UI pass | 106 / 106 | 106 / 106 |
| Blazor first render, launch test (runner, no GPU) | 1.2–1.5 s | 1.06–1.23 s (first launch 3.5 s, cold disk) |

Fixes on the way: `smoke.sh` read the session bus with `read` (stopped by `set -e`) → `sed`; the ARM64 image
has no `xdg-utils` → installed with the test tools. One x64 rerun after Ubuntu's mirror timed out (apt).

Known upstream warning, harmless: GTK 4.14's print dialog logs two `Gtk-CRITICAL` lines
(`gtk_column_view_get_model`, `gtk_single_selection_get_selected_item`) when it is closed with Escape — inside
GTK's own dispose (`g_list_store_remove_all` on its printer list after the list view is gone; backtrace taken).
No crash, no effect on the job. A two-dialog C reproducer without our code does not always trigger it; not
worked around (it would mean reaching into GTK's internals).
Also in the CI log: Microsoft Edge (preinstalled on the runner) aborts at teardown — the UI pass's external
link opened it through `xdg-open`; test environment only.

## 2026-11-07 — Session 3: coordinator decisions, ReadyToRun check

### 26. ReadyToRun publish (HANDOFF §2a, D-50)
The host csproj carries §2a's block (only when publishing; `PublishReadyToRun`, `SelfContained` false unless
asked). One difference, kept on purpose: the default runtime is the SDK's own (`linux-x64` on x64,
`linux-arm64` on ARM64) rather than a fixed `linux-x64`, so a plain `dotnet publish` on an ARM64 machine
builds ARM64; `-r` still picks either.

Checked on a fresh publish: **all 40 of our assemblies are precompiled** (CLI header has a non-zero
ManagedNativeHeader): `chuvadi-reader.dll`, Ui, Core, Hosting, Platform, every Chuvadi library
(Pdf.*, Sheets, Docs, Fonts, Print, Print.Ipp) and Blazor's Components / WebView.

Measured on the real app (not only the shared part): `smoke.sh`, launches alternating between the two
builds, 2-CPU sandbox, no GPU, build servers stopped.

| Publish | Size | Window shown (median) | Blazor first render (median) |
|---|---|---|---|
| JIT (`-p:PublishReadyToRun=false`) | 17 MB | 252 ms | 1,267 ms |
| **ReadyToRun (shipped)** | 25 MB | 229 ms | **1,089 ms** (−14 %) |

The rest of first render is WebKit's page load and Blazor's first render in the page, not JIT.
(Absolute numbers are higher than §21's 785 ms: this session's sandbox has 2 CPUs.)

### 27. Window drag: ignore a move that arrives after the button is up
One local full pass (2-CPU sandbox, first step after launch) failed `04-window-restore-drag-maximise`: the
top bar's mouse-down reaches `chvd_begin_move` one page → .NET → GTK round trip later, and the test's
half-second drag had ended by then. Repeated drags moved the window 8/8 with no stuck move afterwards, so
the outcome was only "no move". To make a late move safe, `chvd_begin_move` now checks the pointer's button
state and skips the move when the button is already released (otherwise the window manager could start a
move with no release to end it). Checked: drags at two speeds 8/8 move; quick clicks on the top bar 5/5 leave
the window where it was, and it does not follow the pointer afterwards.

### 28. Green on both architectures with the fix
Run 42274653421 (commit `7634036`): x64 and ARM64 each 106/106 in the full UI pass, both `.deb` packages built,
installed and launched (self-contained 36.7 MB x64 / 33.0 MB ARM64; framework-dependent 10.7 / 10.2 MB);
shared `platforms` workflow green. Local full pass on the same build: 106/106.

## 2026-11-07 — Session 3 (cont.): Arun's decisions on licence, single instance, no-printing files

### 29. "No printing" files refused before the dialog (D-66, L-8)
`CupsPrintService` reads the file's permissions while loading it (chuvadi-pdf `PdfDocument.Encryption.AllowPrint`)
and, when printing isn't allowed, returns "This file's permissions don't allow printing." without opening the
GTK dialog, decrypting the file or contacting CUPS. A file without encryption always prints.
- The library doesn't say which password opened a file, so a file opened with its permissions (owner)
  password is refused too; question to the coordinator.
- New fixture `no-print.pdf` (five-pages.pdf, AES-256, permissions password only, printing not allowed) made
  with qpdf (test tool, CI installs it); new UI step `31-print-not-allowed`: message shown, no dialog, nothing
  in CUPS.
- The Ui's Print card shows every result message in the same toast (with a tick), failures included — on
  Windows too; noted for the coordinator, not a Linux change.

### 30. Licence in the package (Arun: proprietary, free for everyone, not open source)
- `copyright` (DEP-5): `Files: *` → `Copyright: 2026 Dr. Arun Shiva B` (year of the Reader's first commit),
  `License: Chuvadi-Proprietary`. Its text is the repository's `LICENSE` when the Foundation adds it
  (`build-deb.sh` embeds it); until then the decision's own words. An `EULA*` file at the repository root is
  installed next to it.
- Microsoft's parts corrected: Blazor and Microsoft.Extensions ship in **both** variants (the file said
  self-contained only); the .NET runtime only in self-contained. Full MIT text included; their
  `THIRD-PARTY-NOTICES` are installed from the exact packages in the build's `deps.json` (self-contained: 4
  files, framework-dependent: 3).
- AppStream `project_license`: `LicenseRef-proprietary` (`appstreamcli validate` passes). Lintian: no copyright
  warnings.

### Single instance (approved programme-wide)
Waits for the Foundation's kit contract; the Linux side will be D-Bus (the session bus the app already uses
for Show in folder) or a Unix socket — options with pros and cons when the contract lands.

### 31. Green
Run 42283536949 (commit `833cea3`): x64 and ARM64 each **107/107** in the full UI pass (with
`31-print-not-allowed`), both `.deb` packages built, installed and launched with the licence and notices in
`/usr/share/doc/chuvadi-reader/`; shared `platforms` workflow green. Local: 107/107. (One earlier local run
failed the print step only because the sandbox's CUPS scheduler had exited — no service manager here; CI's
runs under systemd.)

## 2026-11-07 — Session 3 (end): holder, Print card proposal, local run of the whole workflow

### 32. Copyright holder and the Print card fix
- `copyright`: `Copyright: 2026 Sthraas Intelligence Pvt Ltd` (Arun's decision for all products). AppStream
  already names Sthraas Intelligence Pvt Ltd as developer.
- Print card errors in the error style: approved; diff in `PROPOSAL-print-card-errors.md` for the Foundation's
  combined patch (one existing file, `PrintCard.razor`; not committed here). Checked with the diff applied:
  the refusal shows the error toast, a successful print keeps the success toast.

### 33. The whole Linux workflow, run locally — green
GitHub Actions on Sthraas is stopped (billing), so every step of `.github/workflows/linux.yml` was run locally on
commit `5d742dd` (x64, Ubuntu 24.04 sandbox, 2 CPUs, no GPU), in order:

| Step | Result |
|---|---|
| Package feed, build (warnings are errors) | pass |
| Reader tests / host-kit tests | 161 / 161, 28 / 28 |
| ReadyToRun publish, UI-test publish | pass |
| Launch test (3 launches, real pixels) | pass; first render 0.97–1.07 s |
| `.deb` self-contained / framework-dependent | 36.7 MB / 10.7 MB |
| Install the `.deb` (status, AppArmor profile, `desktop-file-validate`, Sthraas in the copyright file) | pass |
| Launch the installed app (2 launches) | pass; first render 0.95–1.12 s |
| CUPS PDF queue | pass |
| Full UI pass | **107 / 107** |

ARM64 can't run in this sandbox: its last run is CI 42283536949 (commit `833cea3`, 107 / 107); since then only
the copyright holder line and documents changed.

### Linux build: complete
Everything asked of the Linux build is done and green locally. Open only because they wait on others:
1. Delete `LinuxAppPaths`' save-folder fallback and the Linux copies of the Print packages in `ci/packages`
   — when the Foundation's second patch lands (rebase).
2. Single instance — when the Foundation's kit contract lands (D-Bus or Unix socket; options then).
3. The Print card fix — arrives with the Foundation's combined patch.
4. ARM64 re-run in CI when Actions is back.

### 34. ARM64 rerun on the current head (D-93)
CI is back. Run 42314276500 (workflow_dispatch on `eb65770`, the head that was green locally on x64):

| | x64 | ARM64 |
|---|---|---|
| Full UI pass | 107 / 107 | **107 / 107** |
| `.deb` self-contained / framework-dependent | 36.7 / 10.7 MB | 33.1 / 10.2 MB |
| Blazor first render, launch test | 0.85–1.09 s | 0.89–1.01 s (first launch 4.2 s, cold disk) |

Build, all tests, ReadyToRun publish, launch test, both `.deb` packages, install + launch of the installed
app, CUPS queue: green on both.

## 2026-11-08 — Session 4: window buttons follow the desktop's layout exactly

### 35. Bug (D-93): close-only and every other layout
The design note says to honour the GNOME/KDE button layout. Linux took only the *side*; the Ui then drew
all three buttons, so vanilla GNOME (`appmenu:close`) showed minimise and maximise, and layouts such as
`close:maximize` couldn't be shown. Fixed — details and the shared-file diff in
`PROPOSAL-window-button-layout.md`:
- Contract: `ShellChrome.ButtonLayout` (ordered buttons at each end; null = today's behaviour elsewhere).
- Ui: `WindowButtons` draws a given list in order; `MainLayout` uses it at both ends when set.
- Linux: the shim returns GTK's whole `gtk-decoration-layout`; `GtkButtonLayout.Parse` reads it exactly as
  GTK 4.14's header bar does — checked against Ubuntu's GTK 4.14.5 source (`gtkwindowcontrols.c`): split
  at the first ':', exact names (strcmp), non-button names skipped, duplicates drawn twice, no ':' = left.
- Tests: new `tests/ChuvadiReader.Linux.Tests` (25 parser cases, in the workflow); new UI step
  `35-button-layouts` — the real app under 8 layouts set through GTK's own settings file, buttons and order
  at both ends checked, minimise / maximise checked against the window manager's state; the window-close
  step now runs under vanilla GNOME's close-only layout.
- Test-harness fix on the way: a fresh profile can open maximised, so the step reads the state first.
- Local (x64): all tests incl. Web and Mobile Ui (shared Ui changed); full UI pass **108 / 108**.
- Not built: following a layout *change* while the app runs (read at start-up) — option B in the proposal.

### 36. Green in CI on both architectures with the fix
Run 42481652554 (commit `f7d0034`): x64 and ARM64 each **108 / 108** in the full UI pass, including
`35-button-layouts` (8 layouts exact, window close under vanilla GNOME's close-only layout); Linux parser
tests 25 / 25 on both; both `.deb` packages built, installed and launched (36.7 / 10.8 MB x64,
33.1 / 10.2 MB ARM64). The shared `platforms` workflow (run 42481652486) is green too — the Windows app,
and the shared build on Windows, macOS, Ubuntu x64 and ARM64 — so the contract and Ui change is safe for
every other host.

The Linux Test chat (`platform/linux-test`, 9ef12c4) has a test plan and no `BUGS.md` yet; its T3.4 covers
this layout bug.

## 2026-11-08 — Session 4 (cont.): the Linux Test chat's bugs (B-01 to B-23), Foundation's patches merged

### 37. Every Linux bug fixed with a test
| Bug | Fix | Test | Commit |
|---|---|---|---|
| B-01 lintian | file modes (0644, apphost/createdump 0755), stripped shim, `changelog.gz`, man page, md5sums, unused precompressed copies dropped; overrides with reasons for Microsoft's binaries, the app's web fonts, LiPi's licence and `index.html` | `tools/linux/check-deb.py`: `lintian --pedantic` must report nothing un-overridden; file modes | 043e490 |
| B-02 (Linux) | copyright: one stanza per font family with the holder from the font's own metadata, `License: OFL-1.1` and the full OFL text | check-deb.py: every font file has its own stanza naming its holder; OFL text present | 043e490 |
| B-04, B-06 | every file from the command line, the desktop entry's `%F` or a drop opens in its own tab, in order (now through the kit's `IncomingFiles`) | UI steps 34b, 34c | 4e9e244 → 606d01b |
| B-05 | single instance: the kit's `DesktopSingleInstance` (L-A: lock file + Unix socket, F-1), claimed on a thread during start-up; a later launch hands over and exits; the window comes forward with the launcher's activation token | UI step 34c2 (hand-over in 0.11 s, one window) | 606d01b (replaces my D-Bus version, 29db68a) |
| B-12 | no GPU → WebKit compositing off (D-110 A); first launch on a fresh profile: 4.7 s → 1.0 s to real content (6 runs each) | UI step 34b2 (the choice); `first-launch.py` records the time in CI | e8ca522 |
| B-13 | no IntelliSense XML (project setting + package script) | check-deb.py | 043e490 |
| B-14 | landscape pages: the ticket's `orientation-requested` is removed unless the dialog chose one, so CUPS turns each page to fit (measured: rot 90, full size) | UI step 30: printed page 4 is turned | 4e9e244 |
| B-15 | bubblewrap probed once (in parallel with services, 0.6 ms on the critical path) before any web view; if it can't start: a plain message window and exit 2 (D-110 A: never switch the sandbox off) | `no-userns-test.sh` under a seccomp rule refusing user namespaces (as Docker's default) | e8ca522 |
| B-16 | `ResilientAppStorage`: settings in memory when the folder can't be written, one error notice | `readonly-home-test.py` as an ordinary user | e8ca522 |
| B-17 | `UseSystemResourceKeys` removed | check-deb.py (runtimeconfig); UI step 34d on non-root runners | 4e9e244 |
| B-20 | no printer / CUPS down: a plain message, no empty dialog | `no-printer-test.py` with CUPS stopped | 606d01b |
| B-21 | Show in folder falls back to `xdg-open` only when there's no file manager on the bus, never on a slow one (30 s) | `reveal-test.py`: an 8-second stand-in file manager → 1 call, no fallback; none → 1 fallback | c9f5500 |

Shared ones (B-02 OFL texts in the Ui, B-03, B-07, B-08b, B-10, B-11b, B-19, B-23, and D-101) are exact diffs in
`PROPOSAL-shared-fixes-8nov.md` for Foundation's next combined patch; library asks are listed there too.
B-18 (left bar resting state) belongs to the Reader chat's desktop revamp (it changes Windows too); B-22 (focus
style) is a design option for the coordinator.

### 38. Foundation's second to seventh combined patches merged (ec9de75)
No conflicts; the shared code on `platform/linux` is now identical to `platform/foundation` (9fbed93). Applied to
the Linux host: `LinuxAppPaths` deleted (the kit's `DesktopAppPaths` has the fallback); the Print packages are
the centrally adopted copies (same SHA-256s); print refusal uses Core's `PrintPermission` text; single instance
and the open router are the kit's. The Print card now locks itself for a no-printing file (Foundation), so UI step
31 checks the locked card; the Linux print service refuses too.

### 39. CI on ffb2823; the shared diff tested on Linux (8 Nov)
- CI on `ffb2823`: green on x64 and ARM64, including the new steps (B-15 no user namespaces, first launch,
  `check-deb.py`, B-16 read-only home, B-21 Show in folder, B-20 no printing service); the shared workflow green
  on Ubuntu x64/ARM64, macOS and Windows; the Windows app and pack-check green.
- Shared fixes (D-101 live layout, B-02 Ui OFL, B-03, B-07 to B-11, B-19, B-23) rebased on `ffb2823` as one
  exact diff in `PROPOSAL-shared-fixes-8nov.md` (applies cleanly with `git apply`). With it applied: Reader
  179/179, host kit 54/54, Linux 25/25, Web Ui 33/33, Mobile Ui 16/16; full UI pass 114/114 (step 35: 8 layouts
  exact, B-19 divider within 1.5 px, three live changes; step 34b3: B-23 Tab order).
- BUGS.md on `platform/linux-test` (14b1c43) lists each fix's commit and test for the Test chat to re-verify.

### 40. Foundation's eighth combined patch merged (839d39d, 9 Nov)
No conflicts. Foundation now carries the shared fixes (D-101 contract and top bar, B-02 Ui OFL, B-03, B-07 to
B-11, B-19, B-22, B-23), so the Linux chat's local shared branch is retired; its Linux-only part lands here:
GTK's `gtk-decoration-layout` changes raise `ChromeChanged` (D-101, live), with the `set-layout` test verb.
B-16 now uses the kit's `FileAppStorage` (keeps settings in memory, `CannotSave`); `ResilientAppStorage` is
deleted. Results: Reader 187/187, host kit 59/59, Linux 25/25, Web Ui 33/33, Mobile Ui 16/16; full UI pass
115/115 (step 35: 8 layouts + live changes, B-19 divider; 34b3 B-23; 34b4 B-22 accent ring in all five themes);
B-16 read-only home as an ordinary user: PASS.

### 41. Printing through a separate CUPS server (9 Nov)
Print asks the CUPS server this computer prints through, read as lpstat and GTK's print dialog read it:
`CUPS_SERVER`, then `ServerName` in `~/.cups/client.conf`, then in `/etc/cups/client.conf`
(`Platform/CupsServer.cs`; `CupsQueues.List(server)`). Nothing set, or a socket path, keeps the local CUPS with
the network printers it browses (`CupsQueues.List()`, as before). Tests: 19 parser tests (Linux 44/44);
`tools/linux/remote-cups-test.py` with a stand-in server (a second cupsd on localhost:8631 with a cups-pdf
queue) and the local CUPS stopped: nothing configured → the "can't reach" message; `CUPS_SERVER` → job completed
there; `client.conf` → the same. The previous build fails both remote cases (no dialog), so the test catches it.

Orientation (B-14) is unchanged. In Chuvadi.Print 1.0.0-rc.2, `PrintSettings.AutoRotate` only changes raster mode;
in document mode (CUPS lays out the PDF, as Linux prints) `IppJobTicket.Build` still sends `orientation-requested`
(3 for portrait) with it on, which is what shrinks landscape pages. Checked with a small program against the
package; options in the report.

### 42. Foundation's ninth to eleventh combined patches merged (1016987, 9 Nov)
B-07 through the library, B-24 (a stalled read never freezes the Reader), Chuvadi.Zip 1.0.0, Chuvadi.Docs 2.0.0 and
Chuvadi.Sheets 2.0.2 with their limits and cancellation (D-136). No conflicts; no Linux change needed. Results:
Reader 199/199, host kit 59/59, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16; both packages pass `check-deb.py`;
full UI pass 115/115.

Found on the way: a local build put a stale ReadyToRun image of Sheets 1.1.2 in the app under a deps.json that
said 2.0.2 (ReadyToRun recompiles only when an input is newer, and the release asset is dated earlier), so
Settings › About threw. Clean CI runners can't hit it, but a package built on a developer's machine could ship
it. `build-deb.sh` now clears ReadyToRun's cache before publishing, and `check-deb.py` checks that every Chuvadi
and LiPicons DLL is the version deps.json names (it fails on the stale package and passes with a stale image
planted in the cache).

### 43. Foundation's twelfth combined patch merged (022b7c0, c91a581; 9 Nov)
chuvadi-pdf 3.32.0 (owner password lifts a file's permissions, D-139), AT-03 typed registrations (D-146), W-01,
W-02, path labels (P-08). No conflicts; no Linux change needed (Linux isn't trimmed; it already uses
`PrintPermission.Allows`). Built with warnings as errors; Reader 212/212, host kit 66/66, Linux 44/44, Web Ui
39/39, Mobile Ui 16/16; `tools/TrimProbe` published trimmed for linux-x64 and launched: 53/53 services.

Found by a new UI step (31b, owner password → print): the Print card is unlocked, but printing fails with "This
PDF is encrypted and needs a password to open". `Reader.razor` opens `PrintCard` without the tab's password, so
the print service gets none (Windows too). One-line shared fix (`Password="@tab.Password"`) sent to Foundation
with B-24 and B-25 in `PROPOSAL-shared-fixes-9nov.md`; step 31b lands here with it.

### 44. Foundation's thirteenth combined patch, part 1 (7d1ac03, 9 Nov)
Carries the Linux chat's B-24 (no file probe on the page's thread), B-25 (viewer errors as WT-10) and S3 (the Print
card gets the tab's password, so an owner-password open prints, D-139). The tests that prove them land here:
- 31b: no-printing file with both passwords — user password: card locked; owner password: CUPS writes 5 pages.
- 34e: named-pipe `slow.pdf` / `slow.xlsx` — "Opening…" 0.3 s, "Stop opening" 10 s, the next file opens meanwhile.
- 34f: `notzip.xlsx` / `notzip.docx` — plain sentence, the library's text under a collapsed Details. (It now
  waits for the message naming the opened file's kind: both viewers can stay in the page; 3/3 runs.)

Built with warnings as errors; Reader 212/212, host kit 75/75, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16; full
UI pass 118/118.

### 45. Foundation's fourteenth combined patch: pages render off the Ui thread (21a222d, b41f25c; 9 Nov)
No conflicts; no Linux change. Built with warnings as errors; Reader 220/220 (incl. `RenderOffUiThreadTests`),
host kit 75/75, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16. Full UI pass 121/121 with three new steps on
generated PDFs (`tools/linux/make-heavy-pdfs.py`, test-only; no real drawing used):
- 36a, 400 pages, 6 bursts of 25 PageDowns: the page answers within 0.10 s throughout; page 400 draws after a jump.
  **Finding:** the page landed on (103) draws 7.5–8.3 s after the last key: every page that scrolled past queued
  a render (`EnsureRendered` from the page observer) and nothing cancels it when the page leaves the view, so the
  visible page waits behind the backlog (one render at a time per document). Shared Ui/Core; reported.
- 36b, a CAD tab closed as it opens: next file drawn in 0.1 s, page answers ≤ 0.06 s, no errors. (Sheet 1 draws in
  ~0.3 s, so the close usually lands just after it; Core's `RenderOffUiThreadTests` hold a render open with a hook
  for the deterministic case. A generated page couldn't be made reliably slow: a 6000 x 6000 CMYK image draws
  in 0.3 s.)
- 36c, 5 A1 sheets of ~120,000 strokes: sheets draw in 0.2–0.3 s (4.7 s for sheet 1 in the full flow, behind
  earlier work); the page answers ≤ 0.14 s. Memory after 5 sheets: app 600–700 MB, web 246 MB, and it stays high
  after the tab closes (B-27's growth, smaller). Once in four runs a ~2.2 s pause held either a sheet or the
  page's answer — consistent with a full garbage collection on that heap; not yet proven.

### 46. Foundation's fifteenth combined patch (bcd1ab1, 10 Nov) — and a correction to §45
Merged without conflicts; Reader 223/223, host kit 75/75, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16; full UI pass
121/121.

**Correction:** §45's "render backlog" finding was wrong. Step 36a timed the landed page from the last key, but
WebKitGTK plays each PageDown as a smooth-scroll step, one after another: after 150 fast PageDowns the view keeps
moving for 12–14 s and only then reaches page ~150. Traced on both the fourteenth- and fifteenth-patch builds: all
400 pages of `big.pdf` were already drawn; the page counter climbed ~10 pages a second after the keys stopped. The
pages weren't late, the scroll was. (Foundation's queue change — pages that left the view are cancelled, the
nearest waiting page goes next — is still right for genuinely heavy pages.) 36a now waits for the view to settle
and fails if the landed page isn't drawn within 2 s of that: on both builds it is drawn within the 1 s it takes to
count as settled.

The real Linux finding is the scroll itself: held PageDown keeps scrolling for ~12 s after release. Reported with
options (it's WebKit's smooth scrolling, a host setting).

### 47. Foundation's sixteenth combined patch: memory after closing a heavy document (add7b05, 10 Nov)
Merged without conflicts; Reader 226/226, host kit 75/75, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16; full UI pass
121/121. 36c now records the app's memory before opening the 5-sheet drawing, with it open, and after closing
(target: back within 100 MB of before). A test-only `gc` driver verb reports what an aggressive collection gives back.

- In the full pass (a warm app): 616 MB before, 691 MB with 5 sheets, 691 MB after closing — within the target.
- On its own (cold app, a small PDF kept open so closing returns to it, not Home): 269 → 360 MB with 5 sheets →
  **506–525 MB after closing**, i.e. memory *rises* ~150 MB at the close and stays (33 s). It is private memory
  (not shared/pixel buffers); the .NET heap is ~100–120 MB throughout. The patch's collection doesn't run here:
  it needs the closed document's rendered pages to hold ≥ 64 MB, and these vector sheets hold far less. An
  aggressive collection right after closing gives back ~150 MB (→ 362–368 MB), but within 2 s it is back to
  466–479 MB: something keeps allocating after the close. The close path itself (TabsService.CloseAsync: Release,
  then load the remaining tab) makes no thumbnails. Reported to Foundation; 36c becomes an assertion once fixed.

### 48. Foundation's sixteenth combined patch, part 2 (4f67a4c, 10 Nov)
Merged without conflicts; Reader 229/229, host kit 75/75, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16. Closing the
5-sheet drawing now gives memory back when its drawing allocated ≥ 256 MB: cold 36c runs 5 of 7 back to 272–275 MB
from 257–259 MB. The 2 that weren't peaked lower (424–486 MB, i.e. the drawing allocated just under 256 MB) and kept
446–523 MB. With the heavy-drawing line at 64 MB (`PROPOSAL-memory-relief-10nov.md`, one line in Core): cold 6 of 6
(→ 270–277 MB), warm full pass 121/121 (548 → 726 → 351 MB). 36c stays a measurement on `platform/linux` until that
lands, then becomes the assertion (written and tested on the local branch).

### 49. Foundation's sixteenth combined patch, part 3 (3759b6f, 10 Nov)
Merged without conflicts; Reader 230/230, host kit 75/75, Linux 44/44, Web Ui 39/39, Mobile Ui 16/16. Closing one
drawing now gives its memory back every time: 36c cold, 4 of 4 (257–260 MB before, 442–545 MB with 5 sheets,
273–276 MB after closing). But the full pass (warm) failed 36c as an assertion — 341 → 671 → 680 MB — because 36b
closes a CAD tab just before, and `MemoryRelief.Request` drops a heavy close within 30 s of the last relief (or
while its 65 s follow-up runs). 36b then 36c without a fix: still 589 MB 40 s after closing. With the deferral in
`PROPOSAL-memory-relief-defer-10nov.md` (a close inside the gap waits for it; test added): 36b then 36c 3 of 3
(→ 290–292 MB, 18 s after closing), full pass 121/121 (542 → 755 → 330 MB). 36c becomes the assertion (waiting up
to 40 s) on `platform/linux` when Foundation takes it; until then it stays a measurement here.

### 50. Foundation's seventeenth and eighteenth combined patches (fc6286a, 10 Nov); B-28 fixed in the UI tests
Merged without conflicts (Chuvadi.Sheets 2.0.4; D-156 deferral; B-29/B-30 tests). Reader 233/233, host kit 75/75,
Linux 44/44, Web Ui 39/39, Mobile Ui 16/16; full UI pass 121/121.

**B-28 (Linux Test):** `rendered(i)` counted the 24 x 24 loading icon as a drawn page, so 36a–36c's draw times and
36c's memory were wrong (my mistake). A page now counts as drawn only when its page-sized svg is there. Re-measured:
- 36a: page answers ≤ 0.10 s; the landed page is drawn within 1 s of the view settling (13 s of smooth scrolling).
- 36b: now really closes mid-render; the next file draws in 0.3 s.
- 36c: the 120,000-stroke stand-in really took ~49 s a sheet and up to 2.4 GB (with sheets that never drew), far
  heavier than the real CAD file (~1 s a sheet), so it is now 10,000 strokes a sheet, sized to the real file's
  memory. Every sheet must draw within 30 s: 4.9–5.6 s each; the page answers ≤ 0.37 s. Memory is recorded: 371 MB
  before, 2.5 GB with 5 sheets drawn, 817 MB 90 s after closing.

Three findings, in `PROPOSAL-render-findings-10nov.md`: (1) a page back in view after its render was cancelled is
never drawn (one-line diff; seen with 49 s sheets); (2) moving to a page while the view fits the first drawing lands
two sheets on (36c waits for the page heights to hold); (3) after closing, the .NET heap still holds ~680 MB of
garbage that one aggressive collection clears (678 → 5 MB): the relief runs before the drawing is garbage, and ~150
MB stays outside the heap even then. 36c's memory becomes an assertion when (3) is settled.

### 51. Foundation's nineteenth combined patch (f88f9ef, 10 Nov); glibc trim after each memory relief
Merged without conflicts (the three render findings). Reader 233/233, host kit 77/77, Linux 46/46, Web Ui 41/41,
Mobile Ui 16/16. The Linux host hooks `MemoryReliefNotice.Relieved` to glibc's `malloc_trim(0)` (`GlibcTrim`;
`libc.so.6` only, turns itself off on another C library), so native memory freed by WebKitGTK and GLib goes back
too. Tests: 64 MB of small freed blocks given back to the system; hooking twice is harmless.

36c (memory still recorded, not asserted): every sheet draws (4.4–6.8 s), the page answers ≤ 0.41 s; 259 MB
before, 2.1 GB with 5 sheets, 616 MB 90 s after closing. The relief runs (2 passes, trim called each time), but
80 s after closing the .NET heap still holds 681–807 MB that one more aggressive collection clears to 3–5 MB (app
then 330–363 MB, within 100 MB of the start). So the closed drawing's memory is still held, or made, after both
passes. Reported to Foundation; 36c's memory becomes the assertion once that's found.

### 52. Foundation's twentieth and twenty-first combined patches (c7712d0, 10 Nov); page images by address on Linux
Merged without conflicts. Reader 247/247, host kit 81/81, Linux 46/46, Web Ui 41/41, Mobile Ui 16/16.
- **Page images (D-158):** the Linux host wraps its asset provider in `PageImageFileProvider` (in process, through
  the app:// scheme; no server). Two Linux fixes found by the new UI step 36d: page images are never cached
  (`private, no-store`; everything else may be), and an unknown, freed or other owner's token is "not found" (the
  scheme's fallback to the host page had answered 200). 36d: a drawn A1 sheet comes from `_chvd/pages/<token>.png`,
  its page markup is 964 characters (was ~77 MB inline), the address serves a PNG that decodes (4967 px wide), and
  an unknown token gives 404. (WebKitGTK's `fetch` reports no content type for any app:// asset, scripts and
  styles included, so 36d checks the PNG bytes and decodes it in an image element.)
- **36c memory is an assertion again:** 259–333 MB before, 860 MB–1.2 GB with 5 sheets drawn (was ~2 GB), and back
  to 247–293 MB at once after closing (within 100 MB of the start), with the glibc trim after each relief pass.
- Full UI pass 122/122 on the second run. **The first run failed 36c (and 36d after it):** a fresh open of the
  drawing kept the previous zoom (115 %), never fitted the view, showed sheet 1 as a portrait placeholder and never
  drew it in 30 s — as if the document's page sizes never arrived. Not reproduced by steps 01–19 + 36 or 20–34 + 36,
  nor by the second full run; the same symptom as x64 CI on 8dcf4d8. Reported to Foundation with the screenshot.

### 53. Foundation's patches 22 to 24 merged from platform/foundation-pr (dd59362, 10 Nov)
Excel number formats as the file holds them (D-161), the CropBox everywhere (D-160), Mark with a finger, and the fix
for the intermittent fresh-open stall. `platform/foundation-pr` carries PR #12 as one squashed commit, so the merge
conflicted in 13 shared files (none Linux-owned); resolved by taking Foundation's version of each, and checked:
every shared source and test file is identical to dd59362 (only the working repo's own CI workflows, coordination
docs and design handoff differ). No Linux change needed.

Built with warnings as errors; Reader 292/292 (3 skipped), host kit 89/89, Linux 46/46, Web Ui 41/41, Mobile Ui
16/16. Fresh-open stall: 10 of 10 opens of the drawing in one app (after a small PDF at a fixed 111 % zoom) drew
sheet 1 in 5.8–7.6 s and fitted the view (43 %); 36c as the first step in three fresh apps, 3 of 3. Full UI pass
122/122 on the first run (36c: 338 MB before, 954 MB with 5 sheets drawn, 273 MB after closing).

### 54. Foundation's twenty-fifth combined patch, parts 1 to 4 (742a5da, 11 Nov)
Merged without conflicts (cold open straight into the Reader, Chuvadi.Docs 2.1.0 with left-out parts named, tab saves
one at a time); every shared source and test file identical to 742a5da; no Linux change needed. Built with warnings
as errors; Reader 305/305 (3 skipped), host kit 91/91, Linux 46/46, Web Ui 41/41, Mobile Ui 16/16; full UI pass 122/122.
- **Open with (cold launch with a file, as the desktop entry's `%F` does):** a path with spaces and brackets, a
  `file://` address with %20, and a Word file each went straight to the Reader — Home never shown (sampled every
  0.1 s from the first render); document shown 1.3 s after start (8.2 s on the very first launch of a fresh build).
  A second launch with two files handed both to the running copy in 0.1 s (exit 0); both tabs opened.
- **Word:** `discharge.docx` and `landscape.docx` show all their text with no notice (the 4 x 4 px picture at 4 pt
  is drawn at that size, as the file says); a copy of `discharge.docx` with its header part damaged opens with its
  text and "Part of this document is damaged and is left out: a header."

### 55. Patch 26 merged (07ed3ca); start-up mark; pinch zooms the page (11 Nov)
- **Merge of `platform/foundation-pr` 07ed3ca** (PR 17, Reader main 0cd4915): clean; shared `src` and `tests`
  identical to 07ed3ca. Unit tests: Reader 374 passed / 6 skipped, host kit 91, Linux 61, Web Ui 41, Mobile Ui 16.
  Full UI pass under Xvfb: **124/124** (two new steps, below). Checked by hand on this build: a page's `/Rotate`
  90, 180 and 270 is followed on screen (B-32); Foundation's `layout.xlsx` shows as a grid with the two hidden
  sheets dimmed and marked "hidden"; a Windows-1252 text file reads "Café résumé – “quoted” €5, naïve".
- **Start-up gap** (Arun's laptop check: blank for about 1.3 s, then everything at once). Measured here: window
  shown at 0.3 to 0.7 s in its pre-paint colour, host page loaded at 0.9 s, first render at 1.3 to 1.6 s; nothing
  drawn in between. Now the host draws the splash's 230 x 6 progress bar (theme accent) on the pre-paint colour
  over the web view from the window's first frame, and removes it (140 ms fade) at `IAppReadySignal.Ready`;
  after 20 s it goes anyway, as the Windows splash does. GTK widgets and CSS only (`chvdhost.c`: `make_cover`,
  `chvd_start_mark`, `chvd_ready`). Frames captured through start-up show the bar from the first frame the window
  is on screen until the app appears.
- **Dark theme flashed light** in the same gap: the host page painted light parchment until `theme.js` ran. The
  host page is now served with the saved theme on its root element (`HostPageTheme`), and its dark background is
  the window's own (#1b1410, was #100b08). Tests: `HostPageThemeTests`.
- **Pinch did nothing.** Cause: the host claims GTK's zoom gesture so WebKit doesn't zoom the whole app, and
  sent it nowhere; WebKitGTK doesn't turn a pinch into a wheel event with Ctrl, as the other engines do. Now
  each change of the gesture's scale goes to the page as that event (`forward_pinch`: a `WheelEvent` with
  `ctrlKey`, at the pinch's place, `deltaY = -ln(step) / 0.0015` to match reader.js). No shared file changed. The
  0.0015 is reader.js's own constant: if Foundation changes it, pinch speed on Linux drifts (not direction or
  anchoring). Ctrl+scroll already worked. Home and Settings have no zoom; nothing moves there.
- **UI steps:** 01b (the mark is gone after the first render), 37 (pinch steps zoom 0.86 → 1.39 and back, the
  point under the fingers stays put once the page is wider than the view; real Ctrl+scroll up and down; the app
  itself never scales; Home unchanged). A real pinch can't be made under Xvfb: step 37 calls the host's
  forwarding with the values the gesture would send. **Not checked here:** a real trackpad, GNOME Wayland, a GPU.
- **Not done, for a decision:** Settings → "Splash screen on launch" does nothing on Linux (Windows shows the
  designed splash window when it's on).

### 56. Start-up times recorded; M-27 checked on Linux: not present (15 Nov)
No app change: one UI step added (38). Build under test: 7cd960c5.
- **Start-up, on screen** (Xvfb, software drawing, no GPU; six launches, the first set aside; screen grabbed about
  every 90 ms, and the grabbing itself slows the app by roughly a third):
  - window on screen, with the start-up mark in its first frame: **0.80 to 0.89 s** after the process starts
    (median; range 0.70 to 0.91 s). No grabbed frame shows the window without the mark.
  - Home on screen: **1.86 to 1.94 s** (range 1.65 to 2.02 s).
  - the app's own marks in the same launches: window presented 0.42 s, host page loaded 0.85 s, first render
    1.54 s. Without the grabbing: presented 0.22 s, page loaded 0.58 s, first render 1.13 s.
  - So before the mark there is no window at all (0.4 to 0.5 s between GTK presenting it and the desktop showing
    its first frame here); after it, about 1 s of mark, then Home. Arun's laptop measured 1.35 s warm to Home;
    time to the mark on a real GPU desktop is not measured here.
- **M-27 (Mac Test, S1: a mark drawn with the mouse lands away from the pointer, offset following the zoom).**
  Not present on Linux. A rectangle dragged with the real mouse (xdotool) sits on the drag's own corners, to
  under 0.1 px on every side, in each case:
  - a session with no pinch at all: 86 % (fit), 111 % and 161 % (rail), 54 % and 138 % (real Ctrl+scroll);
  - zoom reached by pinch steps: 54 %, 100 %, 150 %, 300 %; then 175 % by the rail and 53 % by Ctrl+scroll after
    those pinches; 100 % after pinching in, out and in again; 150 % after paging on.
  Why Linux is not exposed: the pinch here only sends the Reader its own Ctrl+wheel event, so the Reader's zoom
  (one CSS value) is the only thing that changes; the web view's own page scale and zoom level are never
  touched, and marks are placed from the mark layer's measured box at the moment of the press.
  One first-run "failure" was the check's own: it pressed on a rectangle already there, which moves it.
- **UI step 38** keeps this checked on every pass (54, 100, 150 % by pinch, then rail and Ctrl+scroll).
- **Limit, as before:** the pinch steps are sent through the host's forwarding, not made by a real trackpad.
- **To do when Foundation's PR 18 lands:** move the pinch to `window.chuvadiPinch` and drop the 0.0015 constant.

### 57. Patch 27 merged (57a63c5); pinch through the shared `window.chuvadiPinch`; workflows on the pinned SDK (16 Nov)
- **Merge of `platform/foundation-pr` 57a63c5** (PR 18, Reader main 04d97d7): clean; shared `src` and `tests`
  identical to 57a63c5. Unit tests: Reader 374 passed / 6 skipped, host kit 97, Linux 61, Web Ui 41, Mobile Ui 16.
  Full UI pass under Xvfb: **125/125**, then step 37b added and run with its neighbours (126 steps in all).
- **Pinch moved to the shared entry.** The host passes GTK's zoom gesture as `window.chuvadiPinch('begin' |
  'change' | 'end', scale since begin, x, y)` (`forward_pinch`, `on_zoom_begin`, `on_zoom_scale_changed`,
  `on_zoom_end` for both "end" and "cancel"). The wheel-with-Ctrl events and reader.js's 0.0015 constant are gone
  from the host. Where no view that zooms is open (Home, Settings) the entry isn't there and nothing moves.
- **New with patch 27, checked here:** a pinch and Ctrl+scroll also change the Word and Excel viewers' text size
  (100 → 140 → 100 %, Ctrl+scroll → 137 %); UI step 37b. Steps 37 and 38 now send the pinch as the gesture does.
- **`global.json` (SDK 10.0.403, workload set 10.0.403, roll-forward off).** This machine had Ubuntu's SDK
  10.0.114 only, which the file refuses. SDK 10.0.403 installed beside it at `/opt/dotnet-403` (Microsoft's
  archive; same runtime, 10.0.14), `dotnet workload update` run once in the repo folder.
- **`linux.yml`:** installed Ubuntu's `dotnet-sdk-10.0`; now `actions/setup-dotnet` with `global-json-file`, then
  `dotnet workload update`. Ubuntu's `dotnet-runtime-10.0` is still installed and the steps that run the
  published app set `DOTNET_ROOT` to it, so the app is tested on the runtime Ubuntu users get, as before.
- **`platforms.yml`, `platform-build.yml`:** the Reader PR branch carries only `ci.yml`, so these two still asked
  for `10.0.x` with no workload step and would not build. Taken unchanged from `platform/foundation` 7fd806fb.
- **Limit, as before:** the pinch is sent through the host's forwarding, not made by a real trackpad.

### 58. Patch 28 merged (87f95c0) (16 Nov)
- **Merge of `platform/foundation-pr` 87f95c0** (PR 19, Reader main 814f755: Find and Fit on turned pages, hidden
  Find matches named above the sheet, the Find box in Excel and Word taking the cursor, keys with no PDF opened
  yet and Ctrl F opening the viewer's Find, a close control on a mark's card): clean; shared `src` and `tests`
  identical to 87f95c0. No Linux host change.
- Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 382 passed / 6 skipped, host kit 100,
  Linux 61, Web Ui 41, Mobile Ui 16. Full UI pass under Xvfb: **126/126**.
- Patch 28's own changes were not checked by hand here beyond the pass; Linux Test re-checks from the branch.

### 59. Patch 29 merged (71754e1); the window asks before closing with unsaved marks (D-190) (16 Nov)
- **Merge of `platform/foundation-pr` 71754e1** (PR 20, Reader main cc8134b): clean; shared `src` and `tests`
  identical to 71754e1. Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 434 passed /
  6 skipped, host kit 102, Linux 68, Web Ui 41, Mobile Ui 16. Full UI pass under Xvfb: **127/127**.
- **Closing the window.** Every way it is asked to close (the title bar's close button, Alt F4, the desktop's own
  Close, the in-app close through `chvd_close`) raises GTK's `close-request`. The host now reads `IUnsavedWork`
  there (`WindowCloseGuard`, wired in `Program.cs`): nothing unsaved, the window closes at once as before;
  otherwise the request is held (`chvd_hold_close`, valid inside the request only), the window is brought
  forward, `ConfirmCloseAsync()` is awaited, and the window is closed only on true. A second close while the
  question is up is held and does not ask twice. If the question cannot be shown, the next close goes through.
  The same rules as `MainWindow.OnClosing` on Windows.
- **Closing a tab, the inactive tabs, all tabs:** shared (`TabsService`), nothing in the host. Checked on Linux.
- **Tests:** `WindowCloseGuardTests` (7). UI step 39, real input: a tab's x, Close all tabs (Ctrl Shift W), Close
  inactive tabs (Ctrl Alt W), Alt F4, the title bar's close button, a second Alt F4 while asked; Cancel and Escape
  keep tabs, marks and window; two files with marks are asked one at a time, Save wrote the first (file changed),
  Discard left the second byte-for-byte, then the app exited 0. Step 36 still shows a close with nothing unsaved.
- **Not asked about on Linux: signing out, shutting down, a kill.** The host is a plain GTK window with no tie to
  the desktop's session, so those end the process without a close request. Windows holds a shutdown
  (`OnSessionEnding`). Possible here with OS parts only (GLib's D-Bus: an inhibit with the GNOME or KDE session
  manager while marks are unsaved); not done, it is new behaviour.
- **Seen in the shared Ui, for Foundation:** asked about a file that was not on screen (Close inactive tabs, or
  the second file on closing the window), that file is shown in Read, where marks are not drawn: the card says
  "1 mark that is not saved" over a page showing none (`39-ask-inactive-tab.png` in the pass's output). Nothing
  is lost.
- Excel resize, the sheet pager fix, WT-18, P-09, M-24: not checked by hand here beyond the pass.

### 60. Patch 30 merged (4b704c8); B-33 traced to the shared Reader page (16 Nov)
- **Merge of `platform/foundation-pr` 4b704c8** (PR 21, Reader main fc54ece: a rare blank page fixed, Find stays on
  the match page, pinch in Mark leaves no mark, hidden-matches line under the sheet): clean; shared `src` and
  `tests` identical to 4b704c8. No Linux host change. Release build `-warnaserror` clean on SDK 10.0.403. Unit
  tests: Reader 438 passed / 6 skipped, host kit 102, Linux 68, Web Ui 41, Mobile Ui 16. Full UI pass under Xvfb:
  **127/127**.
- **B-33 (Linux Test, S2): the title bar's sheet arrows and number box do nothing.** Reproduced on this head. Not
  WebKitGTK and not the host: the shared Reader page loses its reference to the tab's viewer.
  1. On a tab change `SyncActive` calls `LoadPageBgAsync` before `OnActiveDocChanged`. Linux's settings store
     answers at once, so `LoadPageBgAsync` draws the page before it returns: the new viewer is made, and the reset
     two lines later forgets it. A host whose store answers later draws after the reset, which is why the Web
     portal passes. Seen with a trace build (stack: `OnTabsChanged → SyncActive → LoadPageBgAsync →
     Renderer.ProcessRenderQueue → XlsxView created`, then `OnActiveDocChanged … viewer was #…`, then every
     `CounterGoAsync` with a null viewer).
  2. A second file of the same kind reuses the first one's viewer (no `@key`), whose reference is never handed
     over again: every host.
  Nothing shared is changed on this branch. `PROPOSAL-b33-sheet-pager.md` has the exact diff with three tests.
  A build with that diff: unit tests Reader 438 / 6 skipped, host kit 105; full UI pass with step 40 on,
  **128/128**.
- **UI step 40** (sheet pager: Next, Previous, a typed number, a tab press then Next; from Home, with a PDF open,
  on a second workbook and back; real clicks and typing). Fails on this head, passes with the fix. In the tree,
  run by name (`UITEST_ONLY=40`, or `UITEST_B33=1` for the whole pass) until the shared fix is merged.
- Foundation's patch 31 (6c85f066, not merged here yet) keys each viewer by its tab and keeps the reference when
  the new tab is a viewer tab: the same second cause, and another way round the first. To be checked on Linux
  with step 40.

### 61. Patch 31 merged (b895750): B-33 gone on Linux; the encoding picker works in the Linux app (16 Nov)
- **Merge of `platform/foundation-pr` b895750** (PR 22, Reader main 24b2bac): clean; shared `src` and `tests`
  identical to b895750. No Linux host change. Release build `-warnaserror` clean on SDK 10.0.403. Unit tests:
  Reader 438 passed / 6 skipped, host kit 102, Linux 68, Web Ui 41, Mobile Ui 16. Full UI pass under Xvfb:
  **129/129** (steps 40 and 41 new in the pass).
- **B-33 is gone.** UI step 40, real clicks and typing: Next, Previous and a typed sheet number change the sheet
  from Home, with a PDF already open, on a second workbook, and back on the first; a tab press and the arrows
  stay in step. Foundation's fix (6c85f066: each viewer keyed by its tab, the reference kept when the new tab is
  a viewer tab) covers both causes in §60. `PROPOSAL-b33-sheet-pager.md` is marked superseded; its diff is not to
  be applied.
- **Encoding picker (D-191), UI step 41**, files of known bytes written by the step:
  - a Windows-1252 text file reads right on Automatic, and the status bar's button says "Windows-1252";
  - read as UTF-8 the accents go, the card says "8 bytes don't fit UTF-8", the button says UTF-8;
  - close the tab and open the file again: still UTF-8 (remembered with Recents); Automatic puts it right;
  - the Document menu's "Text encoding…" (`doc.encoding`) opens the same card; Windows-1252 and UTF-16 LE re-read;
  - a UTF-8 Markdown file and a Windows-1252 HTML file have it too; a PDF offers neither button nor entry;
  - the three files are byte-for-byte as written afterwards.
- Not checked by hand beyond the pass: the outline after moving between viewer tabs, the first key in a new text
  box, the close card keeping the keyboard.

### 62. A sign-out or shutdown with unsaved work is held and asked about (D-194), first part (17 Nov)
On b08b0e5d (patch 31, signed off by Linux Test). Patch 32 is not merged here yet.
- **Why a lock.** The desktop ends the session without a close request to the window, so §59's close guard never
  hears of it. A sign-out can only be held by a lock on the session, over D-Bus. GLib's D-Bus is used (in
  `chvdhost.c`, "the session"); nothing external, nothing new in the package.
- **The lock.** `chvd_session_hold(reason)`: `org.freedesktop.portal.Inhibit.Inhibit("", 1 = logout, {reason})`;
  closing the request it returns gives the lock up. Where the portal call fails (no portal), the GNOME session
  manager's `Inhibit(app, 0, reason, 1)` / `Uninhibit(cookie)`. The reason the desktop shows: "Chuvadi has work
  that is not saved."
- **The notice.** `chvd_session_watch()` asks the portal for a session monitor (`CreateMonitor`). On its
  `StateChanged` with session-state 2 ("about to end") the host raises `GtkHost.SessionEnding`, and sends
  `QueryEndResponse` only after any lock just asked for is in place.
- **Asking.** `SessionEndGuard.OnSessionEnding`: takes the lock if work is unsaved, then asks the window to
  close: the close `WindowCloseGuard` already holds and asks about (`IUnsavedWork.ConfirmCloseAsync`: Save /
  Save as / Discard / Cancel). Every file answered: the window closes, the lock goes with the process, the
  sign-out can go on. Cancel: the window and the lock stay.
- **No session bus** (no `DBUS_SESSION_BUS_ADDRESS`, no `$XDG_RUNTIME_DIR/bus`): nothing is asked for and no bus
  is started.
- **Waits for patch 32:** `SessionEndGuard.Refresh()` takes and gives up the lock to match
  `IUnsavedWork.HasUnsavedWork`; it is to be called on `IUnsavedWork.Changed` (patch 32), so the lock is held
  from the moment work is unsaved. Until then it is taken at the notice, which only a desktop that sends the
  notice gives (the portal's monitor).
- **Tests.** `SessionEndGuardTests` (5). UI step 42 with a stand-in for the desktop's side
  (`tools/linux/fake-session.c`, test only, built by the step, each on a session bus of its own): nothing
  unsaved, answered at once and not held; a mark unsaved, `Inhibit flags=1` with the reason arrives before
  `QueryEndResponse`, the window asks, Cancel keeps the lock; a second notice asks again with no second
  `Inhibit`; Save writes the file and the app exits 0; with only a GNOME session manager on the bus, its
  `Inhibit` (app `in.chuvadi.Reader`, flags 1) is taken and Discard closes the app. Full UI pass: **130/130**.
  Unit tests: Reader 438 / 6 skipped, host kit 102, Linux 73, Web Ui 41, Mobile Ui 16.
- **Against the real portal** (xdg-desktop-portal with its gtk backend is installed on this machine, interface
  version 3): `Inhibit` and `CreateMonitor` with exactly these arguments are accepted and return their handles.
  Found on the way: on the test run's own bus that real portal answers to the name first, which is why the
  stand-in gets its own bus.
- **Not checked here:** what GNOME and KDE show and whether they wait (no desktop session runs here). For a real
  laptop: sign out, restart and power off from the desktop's menu with a mark unsaved.
- **Not held, and cannot be asked about:** the power button's own action, `systemctl poweroff` from a terminal,
  a kill. They do not go through the desktop's sign-out.

### 63. Patch 32 merged (149f4fc); D-194 finished: the lock follows the unsaved work (B-34), a refused lock is not one (B-35) (18 Nov)
- **Merge of `platform/foundation-pr` 149f4fc** (PR 24, Reader main 6c33eab): clean; shared `src` and `tests`
  identical to 149f4fc. Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 446 passed /
  6 skipped, host kit 103, Linux 73, Web Ui 41, Mobile Ui 16. Full UI pass under Xvfb: **130/130**.
- **B-34.** `IUnsavedWork.Changed` (patch 32) now calls `SessionEndGuard.Refresh()` on the window's thread, and
  once at start: the session lock is taken as soon as work is unsaved (marks, and with patch 32 bookmark edits,
  redaction areas, changed Arrange desks) and given up as soon as it is saved or discarded. A desktop that sends
  no notice is held too.
- **B-35.** The portal request is given our own `handle_token`, so its `Response` is listened for before the
  call is made. A non-zero Response (refused) drops it, and the GNOME session manager is asked instead.
- **UI step 42**, against the stand-in desktop (which can now refuse, and offer both a portal and a GNOME session
  manager): nothing unsaved, no lock; a mark, the portal lock at once with no notice; the notice asks, Cancel
  keeps it; Discard on the tab gives the lock up (`Request.Close`) and the next sign-out goes on unasked; a new
  mark, a new lock, Save on the question writes the file and the app exits 0; GNOME only: `Inhibit`, `Uninhibit`
  on discard, `Inhibit` again, Discard closes; portal refuses: `Inhibit`, `Refused`, then the GNOME `Inhibit`.
- **For a real laptop:** sign out, restart and power off from the desktop's menu with unsaved work.
- **Print note (advisory item 2i), nothing changed:** the app talks IPP to `ipp://localhost:631` (loopback TCP;
  CUPS listens only on localhost and its socket). A CUPS server named in `CUPS_SERVER` or `client.conf` gets the
  printer list and the job as plain `ipp://<server>:631`. Network printers are reached by the local CUPS, never
  by the app. GTK's print dialog (libcups) lists a named server's printers itself.
- **D-198:** what a parsing helper can use on Linux, measured: `D-198-PARSE-HELPER-LINUX.md`.

### 64. Patch 33 merged (9e00fdf) (18 Nov)
- **Merge of `platform/foundation-pr` 9e00fdf** (PR 25, Reader main b193ab0: Protect's redaction hidden until the
  next library update, signatures shown without a verdict, every page operation asks first, Excel conditional
  colours skipped; D-198, D-200): clean; shared `src` and `tests` identical to 9e00fdf. No Linux host change.
  Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 448 passed / 6 skipped, host kit 103,
  Linux 73, Web Ui 41, Mobile Ui 16. Full UI pass under Xvfb: **128/128**.
- 128, not 130: step 24 clicks each Protect rail tool that is enabled, and "Redact box" and "Find & redact" are now
  greyed (patch 33), so they are no longer clicked. Expected; nothing else changed in the list of steps.
- Not checked by hand beyond the pass: the greyed redaction's reason, signatures shown as "not checked", the
  card before each page operation, Excel conditional colours.

### 65. Print only through a CUPS server on this computer until the Print patch (D-205, advisory item 2i) (18 Nov)
- **The rule.** A print server named in `CUPS_SERVER` or `client.conf` (`CupsServer.Configured()`) that is not this
  computer is refused: `CupsServer.Refusal`. This computer means `localhost` (and `*.localhost`), 127.x.x.x and
  `::1`, judged from the name alone (nothing is looked up). Any port is fine. A socket path or nothing named means
  the local CUPS, as before.
- **When.** In `PrintAsync` before the printer list is asked for and before GTK's dialog opens, so the refused
  server is never contacted and its printers are never shown. Again in `Submit`, in case one was named while the
  dialog was open.
- **The message** (`PrintOutcome.Unavailable`): "This computer is set to print through the print server "<name>".
  Until an update makes that connection secure, Chuvadi prints only to printers set up on this computer. Add the
  printer in Settings › Printers, then print again."
- **Where a job goes.** `CupsServer.JobUri`: always the server the printer list came from, at the queue's own
  path (`/printers/<name>` or `/classes/<name>`); the host in the address CUPS reports for a queue is not
  followed. Any other path is not printed to ("isn't set up as a printer").
- **Tests.** `CupsServerRefusalTests` (this computer's names, other machines named in the message, the
  `client.conf` chain, job addresses). Linux unit tests 98. `remote-cups-test.py` (CI step, local CUPS stopped):
  cases 2 and 3 (`localhost:8631`) still print; new cases 4 (`CUPS_SERVER=office-printing.invalid`) and 5
  (`client.conf` `ServerName 192.0.2.10:631`, an address that answers nothing): refused in 0.0 s, no dialog,
  nothing sent. Full UI pass: **128/128**.
- **Unchanged:** the local CUPS's own network printers; GTK's dialog itself (libcups) still lists a named server's
  printers if it is opened by anything else, but Chuvadi never opens it for a refused server.

### 66. Patch 34 merged (5e63202) (18 Nov)
- **Merge of `platform/foundation-pr` 5e63202** (PR 27, Reader main c160070: Arrange keeps desks on close with
  "Keep what you arranged?" (D-203); a greyed Save redacted copy with its reason (B-36); AT-24 page boxes never
  squeezed; M-29): clean; shared `src` and `tests` identical to 5e63202. No Linux host change. Release build
  `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 449 passed / 6 skipped, host kit 103, Linux 98, Web Ui 41,
  Mobile Ui 16. Full UI pass under Xvfb: **129/129**.
- 129, not 128: step 24 clicks each enabled Protect rail tool, and the "Redaction" section is enabled again in
  patch 34 (only Save redacted copy stays greyed, with its reason). Expected.
- Not checked by hand beyond the pass: "Keep what you arranged?" on closing an Arrange tab or the window, the
  greyed Save redacted copy's reason, AT-24, M-29.

### 67. Patch 35 merged (41e5285, Reader main 4ffd755, with D-223) (30 Nov)
- **Merge of `platform/foundation-pr35` 41e5285d** (PR 29, merged into Reader main as 4ffd755: save safety
  (D-207, D-210), unlocked files in every tool (BUG-19), group 3, D-214's hidden Excel parts and narrow side bar,
  text a font can't hold refused (D-210, D-215 wording), HO16, PR21, RD47, RD35, BUG-02/05/10/20, UI30/31; and the
  D-223 top-up: a new file from locked pages keeps the lock and asks which when sources differ, Bind asks before
  two page numbers). Clean. Shared `src/ChuvadiReader.{Ui,Core,Platform}` and `tests/ChuvadiReader.Tests` are
  identical to 41e5285d, and to Reader main 4ffd755 (checked against a read-only fetch of it). No platform
  interface changed; no Linux host change.
- Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 489 passed / 6 skipped, host kit 103,
  Linux 98, Web Ui 41, Mobile Ui 16.
- **Full UI pass under Xvfb: 129/129.** A first run was 127/129: step 41 still looked for the Document menu's old
  "Text encoding…", now "Read this file as…" (D-215), and stopped with its text file open, so step 39 counted
  one tab too many. Step 41 now follows the new wording; both pass, and the whole pass was run again.
- Not checked by hand beyond the pass, for Linux Test: a save into a file opened with only its open password
  (asks for the owner password or offers Save as); a file changed or moved since it was opened; locked files in
  every tool; D-223's lock question and the two-page-numbers question at Bind; hidden Excel parts and the switch;
  links out asking first; tabs held after a crash offered at the next start; messages fading (three at most); the
  narrow-window side bar below 760 px; memory on a long scroll (BUG-20).

### 68. Patch 36 merged (13c25c3, Reader main 666d28f) (1 Dec)
- **Merge of `platform/foundation-pr36` 13c25c34** (PR 30, merged into Reader main as 666d28f: patch 35 re-test
  bugs including Linux Test's B-38 (Mark's permissions-password field), B-39, B-40, AT-33, AT-34, D-225, WT-32,
  AR51, the Web Ui's D-206 and D-227, Android P-11). Clean. Shared `src/ChuvadiReader.{Ui,Core,Platform}` and
  `tests/ChuvadiReader.Tests` are identical to 13c25c34 and to Reader main 666d28f (read-only fetch).
- **The one platform interface change:** `IFileWriteBack.CheckSourceAsync` (P-11), with a default that does
  nothing; it is for hosts whose tab works on a copy (Android). Linux's paths are the real files, so the Linux
  host adds nothing, as Foundation's note says.
- Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 491 passed / 10 skipped, host kit 103,
  Linux 98, Web Ui 51, Mobile Ui 16. Full UI pass under Xvfb: **129/129**.
- Not checked by hand beyond the pass, for Linux Test: B-38 (typing into Mark's permissions-password field),
  B-39, B-40, AT-33, AR51, D-225 (1) and (2), WT-32.

### 69. Patch 37 merged (5266b15, Reader main e2c5f7d) (1 Dec)
- **Merge of `platform/foundation-pr37` 5266b15f** (PR 31, merged into Reader main as e2c5f7d: WT-34 and D-230,
  on the portal a session file never opens a path). Clean. Shared `src/ChuvadiReader.{Ui,Core,Platform}` and
  `tests/ChuvadiReader.Tests` are identical to 5266b15f and to Reader main e2c5f7d (read-only fetch).
- **The platform change:** a new `ISessionSources` (where Arrange's Open session… may take a session file's
  files from). The shared registration gives every app host `OwnSessionSources` (paths trusted, as before); only
  the portal registers its own. No Linux host change: Linux opens a session file's own paths, as before.
- Release build `-warnaserror` clean on SDK 10.0.403. Unit tests: Reader 497 passed / 10 skipped, host kit 103,
  Linux 98, Web Ui 51, Mobile Ui 16. Full UI pass under Xvfb: **129/129**.
- For Linux Test: Arrange's Open session… still opens the files a session names, and Save session still writes
  their paths (desktop unchanged).
- **CI on b39de149:** x64 passed; ARM64's full UI pass was 128/129. Step 15 opened the Document menu and pressed
  "Password-protect a copy" after a fixed 0.5 s, and on the slower ARM64 runner the menu was not open yet (the
  items before and after it passed in the same run; it has passed on every earlier run). A test timing fault,
  not the app: `doc_menu_item` now waits up to 5 s for the item itself and opens the menu again once if it has
  not appeared. Step 15 passes here; CI re-run on the next commit.

### 70. Patch 38 merged (Reader main 6ca4c94, D-238): files are read in the engine on Linux (3 Dec)
Merged without conflicts; the shared trees are identical to `6ca4c94`. The two host lines Windows has: the engine
project is referenced (built and published beside the app), and the host registers its engine host. On Linux that is
`LinuxParseEngineHost`, the shared `ProcessParseEngineHost` started from a thread of its own (below).

**Proofs with the engine on (UI-test build, Xvfb):** the engine starts about a second after the window, beside the app
and as its child, with `DOTNET_GCHeapHardLimit=40000000` (1 GB); killing the engine leaves the app up with its pages
shown, and the next file opens in 0.4 s on a new engine; killing the app ends the engine at once (PR_SET_PDEATHSIG).
The same on the installed package: new `tools/linux/engine-installed-test.sh`, also a CI step.

**Bug found and fixed (Linux host): the engine was killed under the app.** `PR_SET_PDEATHSIG` follows the parent
*thread*, not the process. The kit starts the engine from a thread-pool thread, and .NET retires a spare pool thread
after about 20 s idle: the engine then got SIGKILL, and a page being read at that moment would blame its file ("this
file stopped the reader") with no reopen. Proved with the real engine: started from a thread that ends 3 s later, it is
killed (exit −9); from the main thread it lives. `LinuxParseEngineHost` starts each engine on its own background
thread that waits for that engine to end, so it can't retire first and still ends with the app. Tests:
`LinuxParseEngineHostTests` (the kit's start from a passing thread is killed; the Linux host's engine outlives it and
answers; its thread goes with its engine; a failed start leaves no thread).

**Shared bug, to Foundation: UI step 36a (page 400 after fast paging) fails with the engine.** `EngineSession` trims its
24 kept pages around the focus page, which after a jump is still the old one, so page 400 is drawn and dropped at once.
One-line diff and test in `PROPOSAL-engine-keep-near.md`; with it, 36a passes 3 of 3. **Until Foundation takes it, 36a
fails here and in CI** (honestly, not skipped).

**Package:** the engine ships 0755 in both packages (build-deb.sh checks it is there); self-contained package, self-
contained engine (its runtimeconfig carries the runtime like the app's); framework-dependent, both on the system .NET.
`check-deb.py` now checks the engine: present, executable, same kind as the app, 16 MB stacks (D-219), every file its
deps.json names present (except .NET's optional LTTng hook, removed on purpose). Two lintian overrides for the engine,
as for the app's own launcher. Both packages: all checks pass; the installed engine test passes.

**Tests:** Reader 504 passed, 10 skipped; host kit 111/111; Linux 101/101; Web Ui 51/51; Mobile Ui 16/16. Full UI pass
with the engine on (build before the thread fix): 128/129, only 36a; the pass on the pushed build follows in §71. (Once, with every test project running at once on this 2-core machine, a
single-instance timing test in the host kit failed; 8 of 8 on its own, and the next two full runs passed.)

Also: older proposals in `docs/linux` now say at the top whether they were taken or superseded;
`OPTIONS-FOR-COORDINATOR.md` has a dated status table and a new item, E-1 (a hard memory cap for the engine on Linux).

### 71. Patch 38: the full pass on the pushed build; B-43 fixed in the Linux host (3 Dec)
**Full UI pass on `61d2a524`'s build (engine on, the thread fix in): 125/129.** 36a as expected (§70). 41 and 39 (its
usual knock-on) failed once and pass 3 of 3 alone. **36b is new with the engine:** closing a drawing mid-render makes
the next file wait 9.7 s / 0.3 s / 9.2 s (3.3 s in the pass); without the engine 0.3 s. The engine takes one request
at a time and can't stop a render once sent. To Foundation with options (lean: a cancel on the wire), in
`FINDINGS-PATCH38-FOR-FOUNDATION.md`, with a Windows CI race in their crash test and B-43's Windows side.

**B-43 (Linux Test, S2): a link that escaped a viewer opened without asking.** The host handed every outside
navigation straight to `xdg-open`. Now `EscapedLinkGuard` asks the viewers' own question ("Open … in your browser?",
Open), on the Ui's dispatcher, and drops links not allowed out. `LinuxExternalLinks` (its own file now) counts an open
only when `xdg-open` exits 0 or is still running after 10 s, so a failing opener shows "Couldn't open …". Tests:
`LinkOutTests` (asks first, opens only on Open; a failed open says so; file and javascript links dropped; the opener's
exit code decides). Linux 105/105; short UI smoke 5/5. The Markdown view's root (the handler missing on the first
file) is shared Ui, Foundation's.

### 72. Patch 38: CI, and memory after closing a drawing with the engine (3 Dec)
CI on `61d2a524`: the installed-engine step passes on x64; the full UI pass is 126/129 there (36a and 36b as known,
and 36c). The UI tests now count the engine apart from WebKit (it was added to "web"), and 36c records the engine's
own memory. With the engine the engine gives its memory back (27 → 508 → 60 MB), but the app keeps ~100 MB after the
close (263 → 359 → 359 MB, no relief pass; without the engine 260 → 1,353 → 275 MB, one pass): 36c sits on its 100 MB
line (106 MB on CI, 96 MB here). Closing an engine session doesn't ask for the memory relief. To Foundation as
finding 5 in `FINDINGS-PATCH38-FOR-FOUNDATION.md`. The Windows `shared` job failed once on Foundation's engine crash
test (finding 3), not on Linux code.
- **CI on `a8fb5037`:** x64 and ARM64 127/129, only 36a and 36b (Foundation, findings 1 and 2); 36c passed on both,
  the engine 522–554 MB with 5 sheets → 70 MB after closing; installed-engine step passes. Windows `shared` job: a
  second Foundation engine test failed on timing (finding 3).

### 73. B-37 fixed: a print-server name the app can't read is refused, never taken as this computer (3 Dec)
Linux Test's B-37 (S3, open since 18 Nov; I missed it in their list, sorry). `CupsServer.ToUri` returned null for a
name it couldn't read, and null means "this computer", so `CUPS_SERVER=192.0.2.2:631x` went through; libcups reads
`631x` as port 631, and GTK's dialog listed the other machine's printers (51 requests to it; the job itself was
safe, `Submit` keeps to the app's own list). `[192.0.2.2]` also went through and failed with a raw "Not an absolute
URI".

Now (Linux Test's option A, fail closed): a named server that isn't a socket path and that the app can't read as an
address is marked `CupsServer.Unreadable` and refused before the dialog, with "This computer's print-server setting
("…") can't be read, so Chuvadi won't print through it. Correct or remove it (CUPS_SERVER, or ServerName in
client.conf) …". Tests: `CupsServerTests` (seven unreadable names marked and refused, `[192.0.2.2]` refused with its
own name, both from CUPS_SERVER and client.conf; sockets and localhost still local), Linux 111/111;
`remote-cups-test.py` gains cases 6 and 7: 7/7 here (refused in 0.0 s, no dialog, nothing sent).
Option C (pin libcups' server inside the app's own process as well) is a process-environment change: to Arun.
- **CI on `c0bff359` (B-37):** the print step, with remote-cups cases 6 and 7, passes on x64 and ARM64; the full UI
  pass is 127/129 on ARM64 (36a and 36b, Foundation). Not Linux code: Foundation's single-instance test failed on both
  Linux runners (finding 6, a 1.5 s wait beside the parallel engine tests) and their engine timing test on Windows
  again (finding 3).

### 74. D-240: Arun's decisions on the morning note, and what Linux did (3 Dec)
All nine decided as leaned (table in `OPTIONS-FOR-COORDINATOR.md`).

**E-1, the engine's hard memory cap on Linux: measured, and sent to Foundation as an exact diff**
(`PROPOSAL-engine-hard-cap-linux.md`). The host passes D-219's hard cap (`EnginePdfReader.Desktop.HardLimitBytes`,
1.5 GiB, the number the Windows job uses) as `CHVD_ENGINE_HARD_LIMIT`; the engine sets `RLIMIT_DATA` on itself beside
`PR_SET_PDEATHSIG`. Measured on the heaviest UI steps (36, 36a, 36c, 36d): the engine's reserved data peaks at 786 MB
without the cap and 823 MB with it, every step the same way. A new test-only hook takes memory outside .NET: 2 GB is
refused as "memory" by the same engine, which stays up; with the limit switched off the test fails. Host kit 112/112,
Linux 111/111, the solution builds with no warnings. Applied here only to measure; not in this push (shared code).

**Sign-outs that can't be held: in the help.** The app has no help page yet, so the Linux side's own user help, the
man page, gains UNSAVED WORK: Chuvadi asks the desktop to wait and asks you; it can't when the computer is switched
off at once (a power button set to power off without asking, `systemctl poweroff`, the app ended by force), so save
first. The package rebuilt with it passes every check, lintian included. When Foundation adds an in-app help page,
the same three cases belong there.

The rest needs no Linux change today: 24.04 + 26.04 and a self-contained .deb are what's built; no AppImage; Splash
as is; placeholders kept; B-37's second lock waits on the secure printing design; B-42 and HO33 come in patch 43.

### 75. Patches 39–42 merged (Reader main c3d8452, D-241 to D-244) (4 Dec)
Merged without conflicts; every shared tree (Ui, Core, Platform, Hosting, Engine, both test projects) is identical to
`c3d8452`. Engine steps 2 and 3 (Word, Excel, text and every file tool in an engine) need no host change: their
engines start through the host's `IParseEngineHost`, on Linux `LinuxParseEngineHost`, so each gets its own parent
thread (§70).

**AR59 on Linux, as on Windows.** The error log (`~/.config/Chuvadi/startup-error.log`) now appends, newest at the
end, started afresh past about 1 MB (it kept only the last error); a page component's error reaches it through the
kit's `ErrorLogProvider`; and when WebKit's page process stops, the shim reports it (new event 11, from
`web-process-terminated`) and the log says so with the app's memory: "The page's web process stopped: crashed. App
resident 259 MB, private 86 MB." New UI step 43 kills the page process and checks the line.

**Found: when the page process stops, the Linux window freezes.** It keeps the last picture and answers nothing; WebKit
starts no new page process, and the host did nothing. Windows shows a recovery panel (BUG-21, BUG-25). Options and
lean in `FINDING-PAGE-PROCESS-RECOVERY.md` (lean: the same as Windows, next).

**Found, to Foundation: an engine-read file's error lost its Details (WT-10, UI step 34f).** The engine's error answer
didn't carry the inner exception's message. Exact diff and test in `PROPOSAL-engine-view-error-details.md`; with it
34f passes and the host kit is 170/170.

**Tests:** Reader 537 passed, 10 skipped; host kit 170/170; Web Ui 56/56; Mobile Ui 16/16; Linux 111/111. Full UI pass:
127/130: 36a and 36b (the engine findings, still open; CR21 didn't change 36b: 4.4 s) and 34f (above).

### 76. Patch 43 merged (Reader main 38c40fe, D-246), in place of c3d8452 (4 Dec)
Merged without conflicts; every shared tree is identical to `38c40fe`. The two host lines Windows gained, on Linux:
the single-instance claim writes one line per launch to the error log (NEW-1, `ClaimAsync(args, log: LogText)`), and
files given at launch are marked opened (AT-46, `IncomingWay.Opened`); a drop on the window stays a drop (the default),
and files handed over by a second launch are marked opened by the kit itself.

**Foundation took three of the Linux engine findings, and they hold on Linux:** 36a passes (page 400 drawn after fast
paging); 36b passes (the next file drawn in 0.4 s after closing a drawing mid-render, was 9–10 s); 36c passes (app
461 → 540 → 541 MB, engine 82 → 536 → 82 MB). No relief pass ran in 36c: by design, an engine close now asks for relief
only when the file brought enough into the app (`ReaderMemory.AfterClose`, the app's own reader's test), and here it
was about 80 MB. Also in: the flaky single-instance and crash tests (findings 3, 6), B-42 and HO33.

**Still with Foundation:** the error Details for engine-read files (34f, `PROPOSAL-engine-view-error-details.md`) and
the engine's hard cap on Linux (E-1, `PROPOSAL-engine-hard-cap-linux.md`).

**Tests:** Reader 538 passed, 10 skipped; host kit 178/178; Web Ui 56/56; Mobile Ui 16/16; Linux 111/111. Full UI pass
129/130: only 34f. CI on the c3d8452 push: Windows failed two of Foundation's engine tests (the crash test, and
`EngineJobTests.The_apps_state_crosses_to_a_job_and_what_it_adds_comes_back`); patch 43's test fixes should cover
the first, to be seen on this push.

### 77. When the page's process stops, the window recovers, as on Windows (BUG-21, BUG-25) (14 Dec)
Built on 4 Dec, lost uncommitted when the cloud workspace was replaced during the pause, rebuilt from the same edits
on 14 Dec and committed as it passed (`8072e006`, then the UI step). Before, a stopped WebKit page process left the
window frozen on its last picture (§75). Now, as Windows' `MainWindow` does:
- **The panel.** On `web-process-terminated` the shim hides the page and shows a native GTK panel over it, with
  Windows' words: "Chuvadi's window stopped working", why, that open files and unsaved changes are kept, and the repeat
  advice after two losses in 10 minutes; buttons Reopen the window and Close Chuvadi. A page that stops answering
  (`is-web-process-responsive` false) gets "Chuvadi's window isn't responding" with Keep waiting as well. Colours from
  the saved theme (dark when its background is dark, Windows' rule). What it says and when: `PageRecovery`.
- **Reopen** starts a new page over the same app: a new `LinuxWebViewManager` over the same services, attached and
  pointed at "/"; the old one is let go of. A reload alone doesn't work (Blazor's manager won't take the new page;
  tried on 4 Dec). Program.cs keeps the page in one holder, so the window wiring, the settings warning and the UI-test
  driver follow a new page.
- **Closing with unsaved work and no page** (the panel's Close Chuvadi, or the desktop's close): the page can't ask, so a
  native question does, with Windows' words: Reopen the window / Close and lose the changes / Cancel. A page that stops
  while its own question is on screen hands the question over, so the window can always close.

Tests: `PageRecoveryTests` (5) and three new `WindowCloseGuardTests`; Linux 119/119. UI step 43 kills the page
process, checks the log line and the panel (Reopen and Close, no Keep waiting), presses Reopen, and finds a working page
with the same tabs: passes. Not in a UI step: "isn't responding" (not caused on purpose here) and the native question
(unit tests cover both).

**Builds until patch 44:** every fresh restore fails on NuGet's new advisory for `Microsoft.Extensions.Validation`
10.0.0 (B-47). Local builds here pass `-p:WarningsNotAsErrors=NU1903` on the command line only; nothing in the repo
changes. CI fails at restore on every push until patch 44 (shared Ui to 10.0.16); Linux's own
`Components.WebView` pin moves to 10.0.16 in the same merge.
- **Full UI pass on the rebuilt recovery (`90bb5924`'s build), on the fresh workspace:** 128/130. 34f is the error
  Details fix that comes with patch 44. Step 23 lost the end of a typed password once ("Chuvadi-Lin"), and passes 3 of 3
  on its own: keyboard timing, not the app. Step 43 (recovery) passes in the full pass too.
- **UI step 43b: a page that stops answering.** The page's process is paused (`SIGSTOP`, as a page busy with a very
  large file is) while keys are pressed; WebKit notices only when it waits on the page. "Chuvadi's window isn't
  responding" with Keep waiting shows after 3.4 s; Keep waiting brings the same page back with its tabs. 3 of 3, also
  run back to back with step 43. Only the native question when closing without a page is now left to unit tests.

### 78. Patch 44 merged (Reader main 5b1efb8, D-250); B-47 fixed on Linux (14 Dec)
Merged without conflicts; every shared tree is identical to `5b1efb8`. The Windows host didn't change.
- **B-47 (NuGet advisory GHSA-rqwp-67g9-2w53):** the shared Ui moved to `Components.Web` 10.0.16; Linux's own
  `Components.WebView` pin moves to 10.0.16 too, so `Microsoft.Extensions.Validation` is 10.0.16 throughout. The
  solution builds as CI does, `-warnaserror` and no override: 0 warnings.
- **W-13:** `IParseEngineHost` gains `Profile` (the desktop's by default); `LinuxParseEngineHost` passes on its
  inner host's, so a wrapped host's limits are never replaced.
- **E-1 is in (Linux's diff):** the running engine shows `Max data size 1610612736` (D-219's 1.5 GiB).
- **34f is in (Linux's diff):** an unreadable `.xlsx` read in the engine shows its Details again.
- Also in: B-44 (Try again on a viewer tab whose file stopped the reader), B-45 (a stuck Word/Excel/text read holds
  only its own tab), B-46 (a broken pipe is an engine stop), the Windows CI test fixes.

Tests: Reader 538 passed, 10 skipped; host kit 200/200; Web Ui 61/61; Mobile Ui 16/16; Linux 119/119. Targeted UI
steps 34f, 36b (next file in 0.3 s), 43 and 43b: 8/8. Full UI pass follows.
- **Full UI pass on patch 44 (`73ecaf92`'s build): 131/131.** The first full pass with every step green since the
  engine came in (36a–36c, 34f, 43 and 43b included). CI's `platforms` workflow passed, Windows included.

### 79. Patch 45 merged (Reader main 172d177, D-252), on top of patch 44 (14 Dec)
Merged without conflicts; every shared tree is identical to `172d177`. Patch 45 is shared Ui and Core only (WT-29,
WT-32/AT-43, WT-33, WT-37, AT-37, AT-49, and a page in the render zone that still shows its stand-in is asked for
again): no host, package or workflow change, so nothing to mirror on Linux. Tests: Reader 546 passed, 10 skipped;
host kit 206/206; Web Ui 61/61; Mobile Ui 16/16; Linux 119/119. Full UI pass follows.

### 80. Ubuntu 26.04 in CI; UI step 43c; patch 45's CI (14 Dec)
- **Full UI pass on patch 45 (`b32199e7`'s build): 131/131.** CI: `platforms` green; Linux ARM64 green; Linux x64
  130/131, 36c at 102 MB kept against its 100 MB line with no relief pass (finding 8 for Foundation).
- **Ubuntu 26.04 in CI (D-240, L-1):** CI built and tested on 24.04 only; 26.04 x64 and ARM64 (GitHub's GA images) now
  run the same steps (`47e93db0`). Their packages are `linux-*-26.04`; 24.04's names are unchanged.
- **UI step 43c, closing with unsaved work and no page:** a mark drawn, the page's process killed, Close Chuvadi on the
  panel: the native question shows Windows' words (Reopen the window / Close and lose the changes / Cancel); Escape
  keeps the window and panel; Enter (Reopen, the default) gives a new page with the file and its unsaved mark. 3 of 3,
  also run with 43 and 43b. Test hook `ask-pending` (UI-test builds only). On Xvfb the question sits at the screen's
  top left rather than over the window (no desktop placing it); noted, not filed. The recovery is now covered end to
  end by UI steps.

### 81. Ubuntu 26.04 CI: what the first runs showed, and the test-harness fixes (14 Dec)
- **Install:** 26.04 has no `cups-pdf` binary package; its binary is `printer-driver-cups-pdf` (on 24.04 too). CI
  installs that (`c0c9f6ca`). With it, 26.04 x64 and ARM64 pass everything up to the full UI pass: build, unit tests,
  both packages and their checks, the installed app, the installed engine, no user namespaces, first launch.
- **Full UI pass on 26.04: 125/132 and 124/132.** Two causes, both in the test session, not the app:
  - **No window manager.** GNOME 50 dropped mutter's X11 mode (`mutter.log`: "Failed to configure: Unknown option
    --x11"), so the Xvfb session had none: restore, minimise, the button layouts, Alt F4's question and keyboard focus
    in GTK's dialogs (21's Save as, 23's password) failed. The harness now starts GNOME's other X11 window manager,
    metacity, when `mutter --x11` ends at once (CI installs it; test only). With a stand-in mutter that refuses `--x11`
    here, the eight steps that failed pass 12/12 under metacity; 24.04 still uses mutter.
  - **Edge opened by Show in folder.** With no file manager, step 17's fallback opens the folder with the desktop's
    default, which on the 26.04 runner image is Microsoft Edge; its window then covered the app from step 20 on. Each
    test home now sends folders to a handler that does nothing (`mimeapps.list`), so the runner's apps can't step in.
    The app itself behaves as the desktop says.
- 36c on 26.04 ARM64 and 24.04 x64: finding 8 (the engine close's relief), Foundation's.
- **CI on `0f15711b`: all green.** Ubuntu 24.04 and 26.04, x64 and ARM64: build, unit tests, both packages and their
  checks, the installed app and engine, and the full UI pass 132/132 on each of the four. D-240's L-1 (24.04 + 26.04)
  is now built and tested on every push. (36c passed on all four this time; finding 8 stands, it sits on its line.)

### 82. Patches 46 and 47 merged (Reader main 263d085, D-253, D-255) (15 Dec)
Merged without conflicts; every shared tree is identical to `263d085`. No host, package or workflow change (the
Windows host is unchanged), so nothing to mirror. Patch 46 is portal-only in effect (the greeting name and the
appearance footer on the portal; the desktop footer still reads "Changes save automatically"). Patch 47 reworks the
engine's bookkeeping (`EngineLedger`) and takes Linux's finding 8 (36c). Tests: Reader 546 passed, 10 skipped; host kit
220/220; Web Ui 61/61; Mobile Ui 16/16; Linux 119/119. (A dry run of 47's shared code on 14 Dec passed the engine and
recovery UI steps 12/12.) Full UI pass and CI follow.
- **Full UI pass on patches 46 and 47 (`9e998b0b`'s build): 132/132.** 36c: app 457 → 551 → 550 MB (93 MB kept, line
  100), no relief pass; the engine 84 → 544 → 84 MB. Passes, but the relief still doesn't run for this drawing, so
  36c stays near its line; to look at again when work resumes (not started: Arun's 00:38 IST pause).

## 2026-12-21 — Resumed after the 15–21 Dec pause

- **CI on `9e998b0b` (14 Dec): 2 of 4 jobs green (arm64 on 24.04 and 26.04).** 24.04 x64: the package install
  timed out at 15 min (Ubuntu mirror, before anything was built). 26.04 x64: step 23 read the password field as
  `'Chuvadi-Linux-'`, the last key missing, 0.4 s after typing; the same step lost a key here once on 14 Dec.
- **Fix (test tool only): `type_into` waits up to 3 s for the typed text to arrive** instead of reading once after
  0.4 s. It does not re-type, so a key that is really lost still fails. Steps 23, 30, 31 and 31b (every step that types)
  9/9 three times on `uib-57`. The push re-runs all four CI jobs.
- **36c, measured after patch 47: the relief still never runs.** Count 0 at the close, at 30 s and at 70 s; 80 MB of
  .NET heap held after closing, and one aggressive collection would bring the app from 386 to 323 MB (25 MB above
  before, instead of ~87). Patch 47's count stays under 64 MB for this drawing. Finding 8 updated for Foundation
  (`FINDINGS-PATCH38-FOR-FOUNDATION.md`, options A2/B/C, lean A2: relief on heap growth). Our side: 36c reads the
  relief count after its 30 s wait (it read it when the wait loop ended, which could be before any relief could run);
  36b + 36c 6/6.
- **CI green on `155777c8`, all four jobs** (26.04 ARM64 after one re-run: its package install timed out at 15 min, the
  second Ubuntu mirror stall in three runs after 24.04 x64 on 14 Dec; nothing built or tested had failed). Linux Test
  moved its sign-off to `155777c8`.
- **Patch 48 pieces 1-4 dry run (`92c0c56f`, scratch, not pushed):** build clean; Reader 547/10 skipped, host kit 222, Web
  Ui 61, Mobile Ui 16, Linux 119; UI 32, 36b, 36c pass. Piece 4 (finding 8 A2) still leaves 36c without a relief: at the
  close the count is 30 MB and `GetTotalMemory` growth 40-47 MB, both under 64. With the relief let in at 32 MB (scratch)
  36c gives everything back (297 → 394 → 295 MB). Finding 8 updated: lean B2, a 16 MB line on the engine close's count.
- **Patch 48 with piece 4 amended (B2, `571395d0`) dry run, scratch, not pushed:** build clean; Reader 547/10 skipped,
  host kit 224, Web Ui 61, Mobile Ui 16, Linux 119; UI 32, 36b, 36c twice, 7/7 each. **36c fixed:** 1 relief pass, app
  313 → 394 → 301 MB and 300 → 391 → 277 MB 30 s after closing (was ~90 MB kept, no relief). Finding 8 closes when
  patch 48 merges.

## 2026-12-22 — Patch 48 (Reader main `a14b137`, D-259)

- **Merged Reader main `a14b137` (PR #42, `platform-foundation-48` = `c12b865b`) as `a867c2be`;** its shared code is
  the same as the `571395d0` dry run of 21 Dec. Build clean with warnings as errors; Reader 547 passed / 10 skipped,
  host kit 224, Web Ui 61, Mobile Ui 16, Linux 119.
- **Full UI pass (`uib-58`): 132/132.** 36c: app 345 → 482 → 286 MB 30 s after closing, relief passes 3; the engine
  84 → 544 → 85 MB. **Finding 8 closed** (B2, 16 MB line on the engine close's count).
- **CI green on `a867c2be`:** Linux workflow on all four (24.04 + 26.04, x64 + ARM64) first time. The platforms workflow's
  shared ubuntu-latest job failed once: `SingleInstanceTests.A_stalled_launch_doesnt_stop_the_running_copy_listening`,
  `SocketException: Cannot assign requested address` connecting to the test's instance socket (shared test, unchanged
  since patch 43; first failure seen). Re-run green; 15/15 here. Watching it; a finding for Foundation if it comes back.
- **Linux Test moved its sign-off to `3a72b96f` (patch 48):** 36c and WT-40 fixed; new B-49 (S4, shared Ui: the
  viewers' Find forgets its words when closed), taken by Foundation as patch 49 piece 1.
- **Patch 49 piece 1 dry run (`platform/foundation` `22cea88f`, scratch, not pushed):** build clean; Reader 547/10
  skipped, host kit 226, Web Ui 61, Mobile Ui 16, Linux 119; UI steps 28 (Word), 29 (Excel), 32 (shortcuts, Find)
  pass. Nothing Linux-specific in it (one line in `Reader.Shell.cs`, viewer CSS).
- **Patch 49 pieces 1-2 dry run (`8231b053`, scratch, not pushed):** piece 2 (AT-55, reading place across a phone/tablet
  switch) touches the shared `reader.js`, `Reader.razor` and `TabsService`. Build clean; Reader 547/10 skipped, host kit
  226, Web Ui 61, Mobile Ui 16, Linux 119; UI 32, 36a (paging a big PDF), 36b pass. Foundation's CI failures on both
  pieces are macOS runners never starting, not a test.

## 2026-12-23 — Patch 49 complete (pieces 1-3) dry run

- **`c6ef6b71` (piece 3: W-17, D-260, engine ledger), scratch, not pushed:** build clean; Reader 547/10 skipped, Web Ui
  61, Mobile Ui 16, Linux 119; host kit 237 but `EngineClientTests.A_crash_ends_only_the_engine_…` failed 3 of 20 whole
  suite runs (0 of 12 on our patch 48 head, alternated; 0 of 12 alone on either). Finding 9 for Foundation, lean A
  (look before merging). UI steps 34, 36 and 43 (engine errors and crashes, big files, page recovery) 21/21.
- **Finding 9, option C (23 Dec):** 12 more alternating whole host-kit runs per head (3 with both at once): all pass.
  Totals patch 49 3/32 failed, patch 48 0/24; all three early (first runs after the build). Not shown to be new; lean
  moved to B (merge and watch). A background loop started overnight was stopped after my reply; runs now done in the
  foreground.
- **Finding 9:** Foundation (build log 162) found no path from piece 3 to the crash test's reopen; B agreed (merge and watch).

## 2026-12-24 — Patch 50 piece 1 (missing-engine bar) checked on Linux

- Scratch build of `platform/foundation` `cdb86c3e` (patches 49 + 50 piece 1), engine deleted from the build: no bar,
  because `LinuxParseEngineHost` doesn't pass on the new `EngineMissing`. With the one-line forward (scratch): bar shown,
  and none with the engine present. Finding 10; Linux adds the line, a test and a UI step when patch 50 merges.
- **Patch 50 piece 1 follow-up (`25471517`, bar and signature banner in one column):** re-probed on a fresh scratch with the forward: bar shown with the engine deleted, none with it present. Foundation took finding 10's lean A.
- **Patches 49 + 50 pieces 1-2 dry run (`d00c8ffc`, scratch with finding 10's forward, not pushed):** build clean; Reader
  555/10 skipped, host kit 244 (crash test passed), Web Ui 61, Mobile Ui 16, Linux 119; UI step 34 14/14. AT-56 on
  Linux: an empty `.pdf` says "This file is empty", a text file named `.pdf` says "This isn't a PDF", no repair offered.
  Noted for Foundation, not a finding: that page also shows a "Fetch…" button beside "Close this tab".

## 2026-12-25 — Patch 49 (Reader main `b3edb68`, D-261)

- **Merged Reader main `b3edb68` as `4bf8001d`;** its shared code is the `c6ef6b71` tried here on 23 Dec. Build clean with
  warnings as errors; Reader 547 passed / 10 skipped, host kit 237, Web Ui 61, Mobile Ui 16, Linux 119.
- **Full UI pass (`uib-59`): 132/132.**
- **Finding 9 watch:** the whole host-kit suite 13 times on the merged head, all while the UI pass ran beside it: 12 passed,
  1 (run 5) failed one test whose name I didn't keep; 8 more runs with full output all passed. So something in the host
  kit still fails about 1 time in 13 under load; whether it's the crash test isn't known.
- **CI on `4bf8001d`:** Linux workflow green on all four (24.04 + 26.04, x64 + ARM64). Platforms workflow: shared ubuntu
  and windows test jobs, pack check and the Linux trimmed launches green (crash test passed there); still waiting for a
  macOS runner when logged.
- **Platforms run on `4bf8001d`:** green, macOS launch included. **Linux Test moved its sign-off to `4bf8001d`** (patch 49:
  B-49 fixed, N-9 (b) works).
- **D-262 (`d376fe40`, AT-56 pages offer only Close), re-probed on the patch 50 scratch:** the empty and non-PDF pages
  each show one button, "Close this tab" (the "Fetch…" noted on 24 Dec is gone).

## 2026-12-25 — Patch 50 complete (pieces 1-6, PR text `c9b28111`) dry run

- **Scratch `/home/claude/work/p50d`: our head + `platform/foundation` (patch 50) + finding 10's forward, not pushed.**
  Build clean; Reader 557/10 skipped, host kit 251 (4 more whole-suite runs, all passed, output kept), Web Ui 61, Mobile Ui
  16, Linux 119. UI steps 21, 38, 34, 36 and 43: 23/23.
- **Piece 5 (D-264 (1)) with real keys on Linux: new step 38b**, 3/3: a selected rectangle goes with Delete and with
  Backspace, Ctrl+Z brings it back, Delete with nothing selected removes nothing, and in a text box Backspace/Delete edit
  the words ("Hello" → "Hell", the box stays). On the way I learned a click on the page with the Rectangle tool on
  draws a new rectangle, so the step tests "nothing selected" straight after Ctrl+Z instead.
- **Ready for the patch 50 merge: `docs/linux/PENDING-PATCH50-LINUX.diff`** = finding 10's forward in
  `LinuxParseEngineHost` + step 38b. Still to write at the merge: the forward's unit test and the missing-engine UI step.
- **Patch 51 pieces 1-5 (on top of patch 50) dry run, `platform/foundation` `96a1838a` + our pending diff, scratch, not
  pushed:** build clean; Reader 588/10 skipped, host kit 252, Web Ui 61, Mobile Ui 16, Linux 119. UI 21, 23, 25, 26, 28,
  29, 37b, 38, 38b, 40 pass. Step 38b failed once after step 38 (its fixed spot landed on one of 38's rectangles, so the
  press moved it instead of drawing); it now looks for a clear spot as 38 does and selects the shape it drew: 2/2 after 38.
  `PENDING-PATCH50-LINUX.diff` updated.
- **Finding 10's remaining pieces written ahead of the patch 50 merge (scratch `p51`):** unit test
  `Missing_engine_is_passed_on_from_the_shared_host` (through `IParseEngineHost`, as the Reader reads it: passes with the
  forward, fails on its assert without it), and UI step 34g (engine present: no bar; a copy of the build with the engine
  deleted, on a display of its own: bar shown and the PDF still read in the app), 2/2. All in
  `PENDING-PATCH50-LINUX.diff` with the forward and step 38b; at the merge it is one `git apply`.

## 2026-12-31 — Finding 9 watch while waiting for patch 50

- Nothing moved since 25 Dec (Reader main `b3edb68`, foundation `96a1838a`, Linux Test `4fc2c275`), so I used the wait
  to gather more numbers on finding 9 on our head `fbf2ca98` (patch 49 merged). Host kit
  (`tests/ChuvadiReader.Hosting.Tests`, Release) run 6 times in a row, full output kept in `/home/claude/work/hk-10.log`
  to `hk-15.log`: **6/6 clean, 237/237 each**, `A_crash_ends_only_the_engine_is_noticed_at_once_and_open_files_come_back`
  passed every time. Running total on the merged head: 1 unnamed failure in 19 runs. Still watching, no change asked.
