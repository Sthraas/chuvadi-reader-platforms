# Mac — build log

Chuvadi Reader on macOS: .NET MAUI Blazor Hybrid, Mac Catalyst, universal (arm64 + x64),
hosting the unchanged `ChuvadiReader.Ui` in WKWebView. Branch `platform/mac`.

---

## 2026-11-06 — Session 1: baseline and host project

### 1. Environment
- Sandbox: Linux x64, no Mac. `.NET SDK 10.0.403` installed with Microsoft's `dotnet-install.sh`.
- Mac Catalyst cannot be compiled on Linux (the `maccatalyst` workload is macOS-only). **All Mac
  host code is first compiled on the GitHub Actions macOS runner** (`.github/workflows/mac.yml`).
- Working repo `Sthraas/chuvadi-reader-platforms`: **not reachable yet** from this session
  (`git ls-remote` → auth prompt; `add_repo` → no access). Work is committed locally on
  `platform/mac` and will be pushed once access is granted.
- Base: `arunshivab/chuvadi-reader` main at `c7b9e44` (chuvadi-pdf 3.31.1 + Chuvadi.Fonts 1.0.0).

### 2. Baseline of what the Mac host inherits (Linux, no changes)
```
dotnet build src/ChuvadiReader.Ui/ChuvadiReader.Ui.csproj --configfile ci/nuget.config -c Release
  → Build succeeded, 0 warnings, 0 errors
dotnet restore tests/ChuvadiReader.Tests/ChuvadiReader.Tests.csproj --configfile ci/nuget.config
dotnet test  tests/ChuvadiReader.Tests/ChuvadiReader.Tests.csproj -c Release --no-restore
  → Passed: 161, Failed: 0
```
The existing `ci.yml` already builds Core/Ui and runs these tests on `macos-latest`, so Core and Ui
are known to build and pass on macOS. `ci.yml` is left untouched; the Mac host has its own workflow.

### 3. What the platform layer is
Core already defines the host interfaces. The Windows host implements them in
`src/ChuvadiReader.Windows/Platform`. The Mac host implements the same set:

| Interface (Core) | Windows | Mac (new) |
|---|---|---|
| `IAppStorage` | FileAppStorage (%AppData%\Chuvadi) | FileAppStorage — copied unchanged, at `~/Library/Application Support/Chuvadi` |
| `IFilePicker` | WPF OpenFileDialog/SaveFileDialog | MacFilePicker — native NSOpenPanel/NSSavePanel, same titles and file types |
| `IImageClipboard` | WPF Clipboard | MacImageClipboard — UIPasteboard, PNG bytes as `public.png` |
| `IExternalLinks` | Process.Start | MacExternalLinks — UIApplication.OpenUrl (http/https/mailto only) |
| `IUiScale` | WebView2 ZoomFactor | MacUiScale — WKWebView.PageZoom |
| `IWindowControls` | user32 drag/min/max | MacWindowControls — AppKit via the Objective-C runtime |
| `IPrintService` | WPF/XPS + Chuvadi rasteriser | **NoopPrintService until Arun decides** the print path |
| file drop | WPF Drop | FileDrop — UIDropInteraction on the WKWebView, in-place file URLs |

### 4. Decisions taken inside new host code (routine)
- **Mac idiom** (`UIDeviceFamily` = 6): Catalyst renders at 100 %, not the iPad idiom's 77 % —
  required for fonts and layout to match the Windows app.
- **Native NSOpenPanel / NSSavePanel** via the Objective-C runtime (libobjc, part of macOS) rather
  than UIKit's document picker: UIKit has no save panel with a name field, and the panels return real
  paths, which Core's path-based `IFilePicker` contract needs.
- **App state location** asked of the OS (NSFileManager), because .NET's
  `SpecialFolder.ApplicationData` maps to `~/.config` on macOS.
- **Not sandboxed** (`Entitlements.plist`) — documents opened and saved by path anywhere, as on
  Windows. App Store distribution would change this (open decision).
- **No trimming** (`MtouchLink=None`) until the libraries declare trim safety (package report,
  decision 4); Sheets' typed import/export loses data when trimmed.
- **Window chrome default = design untouched**: the HTML window dots (top right, already in the Ui)
  drive the real window; native buttons hidden. One switch (`MacChrome.UseHtmlWindowButtons`) — the
  alternative waits for Arun.
- **App icon**: the 256 px PNG frame extracted unchanged from the Windows `chuvadi.ico`
  (to be replaced by the handout's brand asset once readable).
- **Drop list** copied from the Windows host (`.pdf .docx .doc .xlsx .xls`) for parity — see
  finding F1.

### 5. CI (`.github/workflows/mac.yml`, new)
`macos-26` runner → newest Xcode → `dotnet workload install maui-maccatalyst` → restore with
`ci/nuget.config` → tests on macOS → universal build → `lipo` check for arm64 + x86_64 → ad-hoc sign
(`codesign -s -`; arm64 code will not launch without at least an ad-hoc signature) → smoke launch
with `CHUVADI_SMOKE_EXIT=1` (exits after the first Blazor render, prints `CHUVADI_STARTUP` timings to
the job summary) → `ditto` zip + SHA-256 → artifact `Chuvadi-mac-universal-unsigned`.
**Not yet run** — waiting for repo access.

### 6. Findings in existing code (for Arun; nothing changed — rule 4)
- **F1** Windows drop accepts `.doc` and `.xls` (no viewer for them) but not `.md .txt .html`, which
  the Open dialog accepts. Drop and Open disagree.
- **F2** `SessionService` stores under `SpecialFolder.ApplicationData`, which on macOS is
  `~/.config/Chuvadi` — app state would be split between two folders on Mac (and Linux).
- **F3** `FileAppStorage.SetAsync` writes `settings.json` in place; a crash mid-write leaves a broken
  file, which the next start reads as empty — all settings silently lost. A write-to-temp-and-replace
  would fix it.
- **F4** Core still references the umbrella `Chuvadi.Pdf`, `Chuvadi.Docs 1.1.0` and
  `Chuvadi.Sheets 1.1.2`. The package report recommends individual Pdf packages (the umbrella adds
  ~6.7 MB incl. deprecated Fonts.Bundled/Woff2 and PdfA to the Mac app) and Sheets 2.0.1.
- **F5** Shortcut labels in the Ui are fixed text "Ctrl …" (54 lines across Razor, C# and JS). Cmd already works (the JS
  treats `metaKey` as Ctrl), but a Mac user sees "Ctrl K" where macOS expects "⌘K".

---

## 2026-11-06 — Session 1 (continued): working repo, CI, handout

### 7. Working repo
- Access granted. `platform/mac` = `main` (handout + coordination docs) → one commit importing
  chuvadi-reader `c7b9e44` unchanged (tree identical to `platform/web`'s baseline) → Mac commits.
- The handout in `docs/design-handoff/` is byte-identical to chuvadi-reader's `docs/design/revamp-v3`.
- The design note settles the Mac chrome: **traffic lights on the left, app menu in the macOS menu
  bar (File, Edit, View, Document, Window, Help), ⌘ shortcuts.** The earlier "HTML dots drive the
  window" default is replaced accordingly.

### 8. CI runs
| Run | Result | Cause → fix |
|---|---|---|
| 42130951598 | Tests ✔ (161, macOS); build ✘ | Latest workload (Mac Catalyst 27.0) needs Xcode 27.1; runner newest is 26.6 → pin SDK band `10.0.4xx` and workload set `10.0.401` (Mac Catalyst 26.5.10318). Found by reading every 10.0.400-band workload set: 10.0.400–10.0.401 carry 26.5, 10.0.401.1 onward carry 27.0. |
| 42131146081 | build ✘ | `Xcode_26.6.0.app` on the image has no macOS SDK / actool → select the newest Xcode that has both. |

### 9. Mac chrome (handout › Platforms, Shell layout) — host files only
- `wwwroot/index.html` (host's own page) sets `<html data-platform="mac">` and loads
  `wwwroot/css/mac.css`, which hides the Ui's right-hand window dots and starts the top bar after
  the native lights (80 px).
- `MacWindowControls.ApplyChrome`: title text and toolbar hidden, content runs to the top edge;
  the native close/minimise/zoom buttons are placed inside the Ui's 40 px top bar (left 14, pitch
  20, vertically centred; re-applied on resize, key, full-screen exit and scale changes; follows the
  Interface size setting).
- Double-click on the bar still zooms (the Ui's own handler → `IWindowControls.ToggleMaximize`).

### 10. macOS menu bar — host files only
Built in `AppDelegate.BuildMenu` from the commands the Ui already publishes into Core's
`ShellService` (id, group, label, shortcut, action, disabled reason); rebuilt when the published set
changes, enabled state checked each time a menu opens. Actions run through
`BlazorWebView.TryDispatchAsync`, i.e. exactly like the click in the Ui.
- **File**: Open, Close, Save marks, Save as new PDF, Print, Show in folder, Copy file path, bench session.
- **Edit**: standard macOS (Undo, Redo, Cut, Copy, Paste, Select All); Edit › Find removed so ⌘F
  reaches Chuvadi's Find.
- **View**: modes (Read/Mark/Arrange/Protect), View group, reading panels, Go to, Find or do anything… ⌘K,
  plus the system's Enter Full Screen.
- **Document**: the Document ▾ items of the active page, then submenus for Mark, Protect, Arrange, Tools.
- **Window**: standard macOS. **Help**: macOS menu search only.
- Shortcuts: every "Ctrl …" becomes ⌘ (Shift → ⇧, Alt → ⌥). Single-key shortcuts (R, 1–4) stay
  with the page so typing is never captured. macOS-owned keys (⌘C/V/X/A/Z/Q/H/M/,) are never taken.
  A key used by two commands is bound once (the first in menu order).

---

## 2026-11-06 — Session 1 (continued): first green build, Foundation kit

### 11. More CI runs
| Run | Result | Cause → fix |
|---|---|---|
| 3–6 | build ✘ | C# errors (IFilePicker clash with MAUI's, menu-builder API names, a lambda named `_`) fixed; then Xcode: the pinned pack 26.5.10318 needs **Xcode 26.6**, and the image's `Xcode_26.6.0.app` fails the build's SDK lookup → select `/Applications/Xcode_26.6.app` by name. |
| 9 | build ✔, lipo ✘ | The bundle is `Chuvadi.app` (ApplicationTitle) → locate the shallowest `.app` and its CFBundleExecutable from the build output. |
| 10–11 | smoke ✘ | `_mainSceneIdentifier should have been set` — a Catalyst app launched by running its binary directly gets no scene. Smoke now launches through LaunchServices: `open -W -n --env CHUVADI_SMOKE_EXIT=1 --stdout … Chuvadi.app`. (The scene manifest removed in the same step was not the cause; MAUI manages scenes, so it stays out.) |
| **42135527900** | **✔ all steps** | universal (x86_64 + arm64), ad-hoc signed, launched to first render, artifact uploaded. Foundation's `platforms` workflow (shared code on 4 OSes, Windows app, pack check) ✔ on the same commit. |

### 12. Rebased on `platform/foundation`
- Skipped my own baseline import (Foundation's import of the same `c7b9e44` + Group A supersedes it).
- Host now uses the kit: `AddChuvadiReader(AppStateLifetime.Process)` (no duplicated service list),
  `IPlatformInfo` = `FixedPlatformInfo(MacOS, mouse+keyboard, buttons Left, NativeMenuBar, TitleBarDrag,
  desktop capabilities, MacKeyLabels)`, `IClipboard` + `IImageClipboard` (`MacClipboard`, NSPasteboard),
  `IFileManager` (`MacFileManager`, Finder reveal via NSWorkspace), `IAppPaths` (`MacAppPaths`).
- **Window chrome**: per HANDOFF the Ui draws the traffic lights on the left (Group A `WindowButtons`, handout
  15 px / gap 9). The host hides the native title bar completely (buttons and the invisible strip that would take
  clicks on the top of the page) and moves/minimises/zooms/closes the real window through AppKit. The earlier
  native-button repositioning and the host `mac.css` are removed.
- **Menu bar** now built from `IAppCommands` (Foundation's `ShellAppCommands`): Document menu keeps the Ui's order
  and separators; items run through `InvokeAsync(id)` on the Blazor dispatcher; Immersive takes ⌃⌘F and replaces
  the system Enter Full Screen item (decision 6 Nov).
- Host page: same shape as Windows; `theme.js` comes from the Ui (`_content/ChuvadiReader.Ui/js/theme.js`).
- Drop accepts the Open panel's types (HANDOFF; F1 for the Mac).

### 13. Printing (decision 6 Nov: native panel, vector)
- New Core file `Reader/PrintDocumentBuilder.cs`: chuvadi-pdf opens the file (password if any) and
  `PageOperations.Assemble` writes exactly the requested pages in order, unencrypted, still vector. Reusable by
  Android and Web. 5 new tests (`PrintDocumentBuilderTests`); suite 166/166.
- `MacPrintService` hands that PDF to `UIPrintInteractionController` (the macOS print panel). Copies, paper,
  scaling and printer are chosen in the panel.

### 14. Size — 519 MB → 166 MB
`MtouchLink=SdkOnly`: only .NET's own framework is trimmed; Chuvadi libraries and app code untouched.
Bundle 165.8 MB (native executable 109.5 MB for both architectures, MonoBundle 52.2 MB, web assets 4.1 MB);
download zip 47 MB.

### 15. Startup (CI Apple Silicon runner, cold first launch, ms since process start)
| main | MAUI built | window | WebView ready | first render |
|---|---|---|---|---|
| 148 | 403 | 421 | 556 | 2434 |
The 1.9 s from WebView ready to first render is Blazor starting inside WKWebView on a cold runner; to be
measured on a real Mac and optimised next.

### 16. Findings for Foundation / Core (no existing file changed)
- **F6 (bug, Mac Catalyst)**: `OperatingSystem.IsMacOS()` is **false** under Mac Catalyst (`IsMacCatalyst`/`IsIOS`
  are true). Effects: the kit's `DesktopAppPaths` would put Mac app data under `~/.config` (the Mac host registers
  `MacAppPaths` instead); Core `CertificateSignService.cs:117` picks `EphemeralKeySet`, which macOS doesn't support
  (signing with a .pfx would fail on Mac); `PasswordService.cs:185` uses case-sensitive path comparison on Mac.
  Fix: test `OperatingSystem.IsMacOS() || OperatingSystem.IsMacCatalyst()`.

---

## 2026-11-06 (afternoon) — Session 2: decisions D-01…D-54 applied

### 17. Rebased on `platform/foundation` (Groups B and C)
Picks up write-back at every save, host folders, account, individual chuvadi-pdf packages (F4), F1–F3,
MainLayout platform attributes, `FileAppStorage` moved into the kit (atomic write, F3). Still waiting on
Foundation for chuvadi-pdf 3.31.2 (D-54) and the Mac Catalyst `IsMacOS()` fixes (F6) — rebase again then.

### 18. Host changes for the newer HANDOFF
- Host page sets `<html data-shell="desktop" data-platform="macos" data-form-factor="desktop"
  data-input="mouse keyboard">` so the first paint is already the Mac layout.
- Mac copy of `FileAppStorage` removed; the kit's `ChuvadiReader.Hosting.Desktop.FileAppStorage` is used.
- `IShare` → `MacShare` (the macOS share sheet, anchored at the top bar).
- Incoming files in one place, `MacIncomingFiles`: Finder drop, Finder "Open With" (while running and at
  launch, via the scene lifecycle events) → Bench when open, else Reader (first file, as the Windows
  drop). Files that arrive before the first render wait for it.
- Info.plist `CFBundleDocumentTypes`: the Open panel's types (PDF as Editor, the rest as Viewer), rank
  **Alternate** — Chuvadi is offered in Open With but never takes over a type by itself.
  `LSSupportsOpeningDocumentsInPlace` so the original file arrives, not a copy.

### 19. Print fidelity (b) — approved
`PrintDocumentBuilder` now flattens the whole document with `AnnotationFlattener` (all kinds, chuvadi-pdf's
generated appearances where the file's are missing or stale, `DropRemainingAnnotations` so nothing stays
live for macOS to draw its own way), then assembles the chosen pages. Still vector. New test
`Annotations_are_baked_into_the_page_and_none_stay_live` (red square annotation → no annotations left,
red pixels in the page). Suite 167/167; Hosting 27/27.
Residual gaps → library asks (`LIBRARY-ASKS.md`): L-1 embed missing fonts; L-2 flatten with print rules.

### 20. Docs
`REAL-MAC-CHECKS.md` — the checklist for the real Mac at the end. `LIBRARY-ASKS.md` — L-1, L-2.

### 21. CI after session 2 changes
- 42201356763 ✘ — `SceneOpenUrl` handler must return bool → fixed.
- **42201712779 ✔** — tests 167/167 on macOS, universal (x86_64 + arm64), launched to first render.
  Foundation's `platforms` workflow ✔ on the same code (42201356891).
- Size with individual Pdf packages (F4): bundle **155.8 MB** (native 106.5, MonoBundle 45.3, web 4.1),
  download **42 MB** (was 165.8 / 47).
- Startup (CI, cold, ms since process start): main 131 · MAUI built 348 · window 364 · WebView ready 491 ·
  **first render 1672** (was 2434).

---

## 2026-11-06 (night) — Session 3: chuvadi-pdf 3.31.2, startup options

### 22. Rebased on `platform/foundation` at 63af90f
chuvadi-pdf 3.31.2 (D-54), combined hooks (D-26; COMBINED-HOOKS.md: "Mac: nothing to change"), Mac
Catalyst `IsMacOS()` fixes in CertificateSignService and PasswordService (F6). Clean rebase. Core 167/167,
Hosting 28/28 on Linux with warnings as errors.

### 23. Bundle size — breakdown and options (for the coordinator)
Bundle 155.8 MB / download 42 MB with `SdkOnly`; 519 MB with no trimming.

| Part | MB |
|---|---|
| `Contents/MacOS/ChuvadiReader.Mac` — native code for arm64 + x64 (incl. AOT-compiled managed code on arm64) | 106.5 |
| `Contents/MonoBundle` — managed assemblies (20.2 in per-architecture copies), AOT data | 45.3 |
| `Contents/Resources/wwwroot` — fonts, CSS, JS | 4.1 |

| # | Option | Pros | Cons |
|---|---|---|---|
| 1 | Framework-only trimming (`SdkOnly`, in place) | Standard .NET Release setting for Apple targets; Chuvadi libraries and app code untouched; 519 → 156 MB | Leaves ~156 MB |
| 2 | Drop unused Chuvadi packages (F4, done by Foundation) | Zero risk | Already taken (166 → 156) |
| 3 | Full trimming (`MtouchLink=Full`) | Largest further cut | Unsafe until the libraries declare trim safety (decision 4); Sheets' typed import/export loses data when trimmed |
| 4 | Separate Intel and Apple Silicon downloads | Each roughly half | Two downloads and a choice for the person; universal approved and the Mac norm |
| 5 | Interpreter instead of AOT | Bundle 155 → 44 MB (measured) | First render +17 % (1.80 → 2.10 s, §26) and slower document work |

Recommendation: 1 now (in place), 3 after the libraries are trim-annotated; not 4 or 5.

### 24. Startup — the Mac Catalyst equivalent of ReadyToRun (D-50)
ReadyToRun is a CoreCLR image format; .NET for Mac Catalyst runs on **Mono**, so it does not apply. The SDK's
own levers are how managed code is compiled: AOT (Release default on arm64), LLVM-optimised AOT, or the
interpreter. First attempt (`mac-startup.yml`, one runner per variant, six launches each):

| Run | default AOT, warm median | AOT + LLVM | interpreter |
|---|---|---|---|
| 42270911133 | 755 ms | 1892 ms | 2089 ms |
| 42271962808 | 1857 ms | 2048 ms | 1036 ms |

**The two runs contradict each other** — hosted runners differ machine to machine, so per-variant jobs are
not comparable. Bundle sizes from the second run are reliable: **AOT 155 MB · AOT+LLVM 188 MB ·
interpreter 43 MB**. The workflow now builds all three on one runner and launches them in 12 interleaved
rounds (A B C, A B C…) — results in §26.

### 25. CI warnings
Each job warned that `actions/checkout@v4`, `setup-dotnet@v4`, `upload-artifact@v4` target the deprecated
Node.js 20. Mac workflows moved to `checkout@v7`, `setup-dotnet@v6`, `upload-artifact@v7` (Node 24; same
inputs). Foundation's `ci.yml` / `platform-build.yml` still use v4 — reported, not changed (not my files).

### 26. Startup — fair comparison (run 42272891752: one runner, 12 interleaved rounds)
| Variant | bundle | first render, median of rounds 2–12 | min–max | WebView ready (median) |
|---|---|---|---|---|
| **AOT (default, in use)** | 155 MB | **1799 ms** | 1756–2297 | 243 ms |
| AOT + LLVM | 188 MB | 1812 ms | 1726–2069 | 257 ms |
| interpreter | 44 MB | 2103 ms (+17 %) | 1999–2425 | 374 ms |

- LLVM: no startup gain, +33 MB → not used.
- Interpreter: −111 MB bundle for ~0.3 s slower start (and slower document work, unmeasured) → a size/speed
  trade-off for the coordinator (startup is the stated priority, so AOT stays meanwhile).
- In every variant ~1.5 s of the time is between WebView ready and Blazor's first render — the next
  startup target (shared Ui/Blazor start, not Mac-specific).
- Round-1 numbers include first-launch system work (Gatekeeper/LaunchServices registration) and are not a
  fair compare.

---

## 2026-11-07 — Session 4: second combined patch, single instance, print permission

### 27. Rebased on `platform/foundation` at 2fafb60
Second combined patch (open queue F-3, print permission L-8, wording, save-folder fallback) and
Chuvadi.Print 1.0.0-rc.2 in the feed. Core 178/178, Hosting 33/33 on Linux with warnings as errors.

### 28. Decisions applied
- **Size (coordinator):** keep AOT (faster start) and framework-only trimming; full trimming later, when the
  libraries are trim-annotated. Interpreter not taken. No change needed — this is what ships.
- **Single instance, tabbed (programme-wide):** macOS LaunchServices hands a file opened while Chuvadi runs
  (Finder Open With, double-click, a drop on the Dock icon) to the running app through `SceneOpenUrl`; the
  app has one scene, so there is never a second window. `MacIncomingFiles` now requests **every** file, so
  each opens in its own tab (Bench open → all join the shelf).
- **Print permission (L-8):** `PrintDocumentBuilder` checks `PrintPermission.Allows` right after opening and
  throws `PrintRefusedException` before any work; `MacPrintService` returns the same Failed result and
  message as Windows, and the macOS panel never opens. Shared, so Android and Web get it. New test
  `A_file_whose_permissions_forbid_printing_is_refused_before_any_work`.
- **Licence (proprietary, free):** waiting for Foundation's LICENSE and EULA; then the bundle gets
  `NSHumanReadableCopyright` and both files in `Contents/Resources`.

---

## 2026-11-07 (morning) — Session 5: legal texts, kit file router; CI on hold

**CI on hold (coordinator, 04:55 IST):** no Mac runs and no pushes until confirmed — macOS minutes cost 10× Linux.
Everything below is built and checked locally; one manual run of the Mac workflow verifies it.

### 29. Rebased on `platform/foundation` at fa9d120
Third and fourth combined patches: legal documents (LICENSE, `legal/`), Licences page, host notices (D-84),
single instance in the kit (`IncomingFiles`, `IAppInstance`, D-83), Back closes card, portal wording.
Core 178/178, Hosting 48/48 on Linux with warnings as errors.

### 30. Legal texts in the bundle (D-82, D-84; HANDOFF "Mac" row)
- `Info.plist` `NSHumanReadableCopyright` = the shared Copyright value.
- `BundleResource` items put `LICENSE`, `legal/EULA.txt`, `legal/THIRD-PARTY-NOTICES.txt` unchanged in
  `Contents/Resources/legal/` (still DRAFT).
- Target `ChuvadiDotnetNotices`, hooked through `CollectBundleResourcesDependsOn` (the extension point the
  .NET for Mac Catalyst SDK documents in Xamarin.Shared.targets; checked in the pinned 26.5.10318 pack),
  copies the Mono runtime pack's `THIRD-PARTY-NOTICES.TXT` and the Mac Catalyst runtime pack's `LICENSE` from
  `@(ResolvedRuntimePack)` — the exact packs the build uses — and fails the build if either is missing.
  The item lookup and first-pack selection were run against a real self-contained build here (linux-x64
  runtime pack 10.0.14) — first-entry selection fixed after a probe showed property batching picks the last.
- `MacHostNotices` (`IHostNotices`, title ".NET runtime") reads both texts on demand, each under its own
  heading, files untouched.
- Mac workflow step **Verify bundle layout**: all five files present, the three repo texts byte-identical
  (`cmp`), DRAFT lines kept, the copyright value exact.

### 31. Kit file router
`MacIncomingFiles` removed; the Mac host now routes Finder drop, Open With, Dock drop and launch files to
the kit's `IncomingFiles` (same behaviour on every platform; it also handles "already ready", so no eager
construction). `MacFileArrivals` only hops onto the Blazor dispatcher once the WebView exists.

### 32. Workflows
`mac.yml` and `mac-startup.yml` are now **manual only** (`workflow_dispatch`), as D-90 proposes for Mac jobs.
Foundation's `platforms` workflow still runs on push (including a macOS job), so pushes stay on hold.

### 33. CI back (D-93) — legal texts verified on the Mac runner
Pushed and ran the Mac workflow by hand. Four runs to get the .NET notices lookup right — each failure was the
build's own guard stopping it, never a silent miss:

| Run | Result | What it showed → fix |
|---|---|---|
| 42314097811 | ✘ | No `Microsoft.NETCore.App` runtime pack in `@(ResolvedRuntimePack)` on Mac Catalyst → use `@(ResolvedFrameworkReference)`'s `RuntimePackPath`, as macios does |
| 42314551631 | ✘ | Universal build's outer step has no RID: framework references carry no runtime pack path → also try `_PackageToDownload` |
| 42314833601 | ✘ | Outer step has no download list either → last resort: the SDK's `KnownRuntimePack` table (Mono pack pattern + exact version), valid in every step |
| 42315095775 | ✘ | Runtime notices found; Mac Catalyst licence then hit the same outer-step gap → `KnownFrameworkReference` "Microsoft.MacCatalyst.Runtimes" (pattern + exact version), packs folder or NuGet cache |
| **42315335992** | **✔** | tests 178/178 on macOS; **bundle layout verified**; universal x86_64 + arm64; launched to first render; artifact 43 MB |

Verified in `Chuvadi.app/Contents/Resources/legal/` (sizes = sources): `LICENSE.txt` 2959, `EULA.txt` 4282,
`THIRD-PARTY-NOTICES.txt` 41491 (all three byte-identical to the repo, DRAFT line kept),
`DOTNET-RUNTIME-THIRD-PARTY-NOTICES.txt` 76623 (Mono runtime pack), `DOTNET-MACCATALYST-LICENSE.txt` 6434
(Mac Catalyst runtime pack, "Xamarin SDK" MIT + third parties). `NSHumanReadableCopyright` exact.
Each lookup step was first run locally against real SDK builds (single-RID and multi-RID) or a packs layout
copied from the pinned SDK before it went to CI.
Foundation's `platforms` workflow green on the same code after rebasing onto a73a898 (its 839571e fixed the
Windows single-instance tests that failed on fa9d120).

## 2026-11-09 — Session 6: Mac Test M-01…M-16 fixed, each with a smoke check on a real macOS runner
Rebased onto Foundation 839d39d. `.github/scripts/mac-smoke.sh` (step "Smoke run (files, menu bar, window, quit)")
launches the built app with `CHUVADI_SMOKE=1`; `Platform/MacSmoke.cs` prints what the app sees and the script asserts it.

| Bug | Fix | Commit | Smoke check |
|---|---|---|---|
| M-01 | Menu bar from IAppCommands: File, View (⌘K, Immersive ⌃⌘F), Document with Mark/Protect/Arrange/Tools; AppKit Format/Find/Enter Full Screen removed | ca3fd1d | View, Document, Print ⌘P ✔ · **Open… ⌘O waits on the shared global-commands patch** |
| M-02 | Scene manifest + `SceneDelegate`; SceneWillConnect/OpenUrl → kit `IncomingFiles`; a launch file is received before Blazor starts instead of being dropped; Platform kept untrimmed (DI-only types had lost their constructors) | ca3fd1d, 69640cb, 09bab61 | launch file → tab; two more while running → tabs 3, one process ✔ |
| M-03 | `MacQuit`: on terminate/scene disconnect, windows let go of MAUI pages before the provider is disposed; a managed exception after quit began ends the process quietly | ca3fd1d | quit leaves no crash report ✔ |
| M-04 | Full-size content view, transparent hidden title bar; `SafeAreaEdges.None` and no scroll-view inset (MAUI kept a 32 pt safe area) | ca3fd1d, 09bab61 | web view top 0, full height ✔ |
| M-05 | `XSAppIconAssets` → Assets.car + CFBundleIconName | ca3fd1d | bundle step: Assets.car, CFBundleIconName ✔ |
| M-06 | WebKit prewarm at launch; marks for WebKit page loads | 09bab61, 44404d5 | prints the breakdown (below) |
| M-07 | 1100×720 centred, clamped to the screen's visible frame | ca3fd1d, 09bab61, e11011b | size (clamped on the 1024×768 runner) and centre ✔ |
| M-11 | Settings… ⌘, in the Chuvadi menu (`go.settings`) | ca3fd1d | **waits on the shared patch** (the command reaches IAppCommands only with it) |
| M-12 | Runtime legal files copied and chmod 0644 before bundling | ca3fd1d | bundle step: every `legal/*.txt` mode 644 ✔ |
| M-14 | `UseSystemResourceKeys=false` — .NET messages stay text | 4cc889d | ObjectDisposedException message is a sentence ✔ |
| M-15 | ⌘O — the File menu gets Open… ⌘O from the shared patch | (shared) | with M-01 |
| M-16 | Same root cause as M-02's crash: trimmed Platform DI types (fixed 69640cb, after the tested 7a65178) | 69640cb | after opening: route /reader, `.reader` rendered, error bar hidden, no Error logs ✔ |

**M-06 breakdown** (run 42522567159, warm launch, ms since process start): main 190 · prewarm load asked 332 ·
MAUI built 365 · window 540 · WebView ready 597 · Ui load asked 618 · **prewarm's empty page loaded 1722** · Ui
navigation starts 1761 · Blazor script 1958 · #app content 2238 · first paint 2443 · ready 2482.
The 1.1–1.4 s hole is WebKit launching its web-content/GPU/network processes: an *empty* page takes 1.4 s from the
request. Our side (main → load asked) is 430 ms. The prewarm cut ~260 ms (WebView ready → navigation 1.42 s → 1.16 s);
it cannot start earlier — CreateMauiApp is the first point UIKit is up. These runners are GPU-less VMs; on a real Mac
WebKit's process launch is expected to be far shorter — added to REAL-MAC-CHECKS.

Shared patches for Foundation (tested on 839d39d): `docs/mac/foundation/M-08-M-09-M-10-mac-conventions.patch`,
`docs/mac/foundation/M-01-M-11-global-commands.patch`.

### 2026-11-09 (03:00) — M-16 and M-02 first (coordinator), checked through the tester's own path
- **M-16 through the Open panel**: the smoke run now starts on Home, presses the left bar's Open button, lets the real
  NSOpenPanel run modally (a modal-mode timer closes it and a fixture stands in for the choice) and checks the Reader for
  PDF (five pages), Markdown, text, HTML, Word and Excel. All six reach /reader with no error bar — on eb26aae, *before*
  any picker change — so M-16's cause was the trimmed Platform DI types (69640cb, after the tested 7a65178), not the
  panel. 6adeb7a still posts every panel to the next run-loop turn (never inside Blazor's click dispatch): defensive,
  not the fix.
- **Found and fixed: HTML documents showed blank on Mac.** MAUI's handler sent the viewer's `<iframe srcdoc>` navigation
  (`about:srcdoc`) to the browser and cancelled it. 31dfe67 keeps `about:srcdoc`/`about:blank` in the WebView, as
  WebView2 does. Proof: run 42527083558 (probe only) `frame=empty` + "error trying to open URL: about:srcdoc";
  run 42527099579 (fix) `frame="Page\nAn HTML file."`, no errors.
- **M-02**: a restored session (tabs saved by the previous launch) comes back first and the handed-over files are added
  after it; checks no longer assume an empty session. Run 42527099579: launch file and running hand-over ✔, one process ✔.
- Run 42527099579 (31dfe67): everything passes except File › Open… ⌘O (M-01/M-15) and Settings… (M-11), which wait on
  the shared global-commands patch.

### 2026-11-09 (04:00) — D-132: error log on the Mac
`Platform/MacErrorLog.cs` + `Platform/LogScrubber.cs` (6b7eeb2): warnings, errors and unhandled exceptions go to
`~/Library/Logs/Chuvadi/chuvadi.log`; at 512 KB it rolls to `chuvadi.1.log` (the older one is replaced) — about 1 MB in
all. Never sent anywhere. Every message is scrubbed: paths and file names → extension + 8-hex HMAC (per-Mac random salt in
the app's data folder, `log-salt`), quoted values (where an exception would quote document text or a password) → `<text
#hash>`, links → scheme and host, messages capped at 400 characters; stack traces keep code names and lose file paths.
Shared code logs nothing itself, so what lands here is framework errors and unhandled exceptions.
Tests: `tests/ChuvadiReader.Mac.Tests` (12, any OS, in the Mac workflow) and the smoke run reads the real file on macOS 26:
written, rolled over after 1.3 MB of warnings, 995 352 bytes total, none of the six opened fixtures' names, no `/Users/`,
no planted secret (run 42528878885). Privacy-notice wording for Foundation:
`docs/mac/foundation/D-132-privacy-notice-mac-log.patch` (new A2a under Part A; A1's "no crash reporting" stays true).

### 2026-11-09 (08:00) — rebased onto Foundation 022b7c0; trimmed Catalyst Release checked (AT-03)
- Rebased cleanly onto 022b7c0 (Docs 2.0.0, Sheets 2.0.2, Word limits D-137, chuvadi-pdf 3.32.0, typed registrations
  D-146). W-02's `host-drop.js` is WebView2-only and not needed: the Mac host takes drops natively (`FileDrop`).
- **The `TrimmerRootAssembly` workaround for ChuvadiReader.Platform is gone** (1d9a026): the bundle now relies on
  Foundation's typed registrations alone, so the launch checks test that fix, not mine. New workflow step "Prove the
  bundle is trimmed" fails if ILLink did not trim Platform or the workaround comes back.
- Run 42548722140 (1d9a026), Release, `MtouchLink=SdkOnly`, universal: Platform trimmed 25 600 → 20 480 bytes on both
  x64 and arm64; the trimmed bundle launches, opens a five-page PDF, Markdown, text, HTML, **Word and Excel** through
  the left bar's Open button and the real Open panel, hand-over at launch and while running, no Blazor error bar and
  no Error logs; quits without a crash report. Core 219/219, Mac 12/12.
  Still failing, as before: File › Open… ⌘O (M-01/M-15) and Settings… (M-11) — the global-commands patch.
- The three Mac patches for Foundation still apply on 022b7c0; with all three applied: Hosting 72/72, WebUi 39/39,
  Core 212/212.

### 2026-11-09 (23:30) — rebased onto Foundation b41f25c; M-17, M-18, M-19, M-21, M-22, M-03 (second form)
Rebased onto `platform/foundation` b41f25c (thirteenth patch with the three Mac patches, fourteenth: pages render off
the Ui thread, D-152). The smoke run now also walks the tester's sequences with **real keys**: `keys.swift` posts
HID key events (Post Event granted on the runner by `grant-post-event.py`, testing only), locked fixtures come from
qpdf (testing only), and the app reports the page after each step (route, Reader, error bar, unlock card, Immersive,
the keys the page received).
- **M-19 (fixed, 55bf376):** MAUI Blazor's renderer reports a component exception only to the page (the error bar,
  and message + .NET stack on `console.error`) and rethrows it into an unawaited dispatcher task — no logger sees it.
  The host page forwards `console.error`, window errors and unhandled rejections to `PageErrorBridge`, which writes
  them to the D-132 log, scrubbed. Smoke: a planted page error lands in `chuvadi.log` with the file name hashed.
- **Found through M-19 and fixed (863d442): Blazor was started twice** ("Blazor has already started" on every
  launch) — MAUI's Mac handler starts it from a WebKit user script, and the page also autostarted it.
  `autostart="false"` on the Mac host page, as MAUI's own templates do.
- **M-22 / D-148 (fixed, 55bf376):** `NSLocalNetworkUsageDescription` = "Chuvadi looks for printers on your network
  only when you open the Print panel. Your documents go only to the printer you choose." Workflow step checks it.
  Privacy-notice line for Foundation: `docs/mac/foundation/D-148-privacy-notice-mac-printers.patch` (A2b).
- **M-03 second form (fixed, 2d2ecd3):** `MacQuit.Detach` replaced the root of *every* window in a scene, including
  UIKit's keyboard window (`UITextEffectsWindow`, root `UIInputWindowController`); its dealloc during AppKit's quit is
  the tester's backtrace (`-[UIKeyboardSceneDelegate inputViews]`). Only windows whose root is MAUI's are detached
  now (after `EndEditing`). The smoke log shows `UITextEffectsWindow … detach=False` and counts crash reports over all
  three quits, two of them after typing in a field: none. The crash was intermittent for the tester; re-verify there.
- **M-17, M-18, M-21: not reproduced on b41f25c.** AES-256 wrong → prompt stays; right → opens; RC4 right → opens
  (real Return each time); real ⌃⌘F → Immersive, real Esc → the page gets `Escape` and leaves Immersive; mode switch,
  Document ▾, ⌘K, Library, then Settings → Settings shows. No error bar, no page errors. A probe with the old quit
  detach (f2575dc, reverted in 6bdc932) passed the same way, so my keyboard-window theory for M-17/M-18 was wrong;
  the tester saw them on c6d7705, before Foundation's thirteenth/fourteenth patches. Mac Test to re-verify.
- **M-11:** `go.settings` reaches the menu code and "Settings… ⌘," is inserted after About, but AppKit's app menu
  does not show it; diagnosis in progress (the builder's app menu is now logged).

### 2026-11-10 (01:00) — rebased onto Foundation bcd1ab1; M-11 fixed; M-18 hunted; M-19 first error
Commit hashes after this rebase: M-19 page errors 5f34138 · M-22 5f34138 · M-03 second form d390abc · Blazor once
a0c478d · reload logged 4a4b419 · M-11 a7c46be.
- **M-11 (fixed, a7c46be):** Settings… ⌘, never showed because `go.settings` was also under View › Go to, and UIKit
  silently drops a menu change that repeats a command already in the bar (same action and id). Settings now lives
  only in the Chuvadi menu, in its own section after About Chuvadi (through the Application menu's children; edits
  aimed at About itself were ignored). Run 42679963336: 38/38 checks, Settings… ⌘, present.
- **M-18 (not reproduced here):** Mac Test narrowed it to Settings › Appearance on macOS 26 and saw the page load again
  with a new WebContent process — WebKit's content process ends, the Blazor session dies with it. My smoke run (same
  image, macos-26-arm64 26.7.2) opens Settings → Appearance → Reading → Appearance, with and without an
  accessibility client reading the app throughout: the page lives, loads once, no WebContent crash report (runs
  42678975900, 42681067751). The AX walk did not reach the web area, so an AX-driven crash is not ruled out — the
  WebContent crash report from Mac Test's run 42676250705 is the next evidence.
- **M-19 (4a4b419):** when WebKit's content process ends, nothing throws first — so a second load of the Ui page is now
  logged as the error ("the page was loaded again … WebKit's content process ended or the page was reset"), ahead
  of the follow-on `MainLayout.DisposeAsync` JS-object error. Page errors (`console.error`, window errors, unhandled
  rejections) were already logged (5f34138).
- Smoke summary fixed for a run with nothing failing (bash 3.2 `set -u` and an empty array), 884b529.

### 2026-11-10 (03:00) — rebased onto Foundation 4f67a4c; D-154 recovery from a WebKit content-process end
- **Cause of M-18 (Mac Test, a5617b4):** on macOS 26 an Accessibility press (VoiceOver, Voice Control, any AX client)
  on Settings › Appearance makes Apple's `-[AXPMacPlatformElement _synthesizeMouseClick:]` index an empty Swift array
  inside the WebContent process → `EXC_BREAKPOINT`, the page is gone. A mouse click works. Apple's bug: report drafted
  in `docs/mac/APPLE-FEEDBACK.md` (FB-1).
- **D-154 (1), done (ac4e1a2):** `Platform/WebContentRecovery.cs`. A proxy in front of MAUI's navigation delegate
  (MAUI sets it after `BlazorWebViewInitialized`, so it is wrapped again 2 s later) answers
  `webViewWebContentProcessDidTerminate:` and forwards everything else to MAUI's delegate by Objective-C message
  forwarding. On termination: chuvadi.log gets "WebKit's content process ended; the page was reopened at <route>", a
  fresh BlazorWebView opens at the same route (`StartPath`, tracked from the WebView's URL; tabs and settings are
  process-wide, so they come back as they were), and the shell shows "Part of Chuvadi stopped unexpectedly and was
  reopened. Your open documents are as you left them." At most 3 times a minute.
  Smoke (run 42694841963, b790370, all 41 checks): Settings › Appearance, then WebKit's content process is killed →
  the end is noticed, the Ui is back on /settings with no error bar, the message shows, chuvadi.log has the line.
- **D-154 (2), not yet:** to try a change that avoids the trigger I need to reproduce it. My Accessibility press
  (`keys.swift ax-press`) does not reach the web content yet (6–167 elements; the Mac Test driver reaches it), so no
  control or role change has been tried. Next: reach the web area the way Mac Test's `macdrive.swift` does, then try
  the press on candidates.
- **D-154 (3), done:** `docs/mac/APPLE-FEEDBACK.md` FB-1 — steps, expected/actual, backtrace, system.
- First-launch hang seen twice on fresh runners (no `main` mark within 120 s, before any Chuvadi code runs; a re-run
  passes) — macOS's first-launch check of an ad-hoc-signed app, not the app. Watching it.

### 2026-11-10 (05:00) — M-21 fixed on the tester's path; M-15 works here
- **M-21 (3daf1ab):** after the Open panel closes the WebView often no longer has the keyboard: ⌃⌘F (a menu
  shortcut) still enters Immersive, Esc reaches nothing. The host page now reports Immersive (a MutationObserver on
  `body.chvd-immersive` → `chvdState`), and `AppDelegate.KeyCommands` carries an Esc command that UIKit offers only
  while Immersive is on (`CanPerform`); it hands Esc to the page, where reader.js calls `Reader.OnEscape` as on
  Windows. While Immersive is off the command is unavailable and Esc goes where it always went. Smoke (run 42712210203,
  re-run): two files through the Open panel, real ⌃⌘F → Immersive on, real Esc → "immersive escape → page" → off.
- **M-15:** on the same run a real ⌘O after the Open panel reaches the File menu's command
  (`menu-command file.open ran=True`), the panel runs and the file opens as a tab. Not reproduced here; the smoke
  run keeps checking it. If Mac Test still sees nothing, the next evidence is whether its ⌘O reaches the app at all.
- First-launch hang (now 3 times, every launch in that run silent): the startup step now prints processes and
  launch logs when it happens (83c2ac8).

### 2026-11-10 (06:30) — rebased onto Foundation fc6286a; M-09, M-14, M-15 checked; M-06 attributed
Run 42727139667 (c3ff2da): 47/47.
- **M-08/09/10:** the thirteenth patch is in this branch (`MacKeyLabels`: F11 → ⌃⌘F, ⌃Tab; WindowButtons "Zoom").
  The Mac host registers `MacKeyLabels` after `AddChuvadiReader`, and every Ui place that shows a shortcut formats it
  (RailButton, CommandBar, Settings › Shortcuts). On the runner the page's View rail button reads
  `title="Immersive (⌃⌘F)"`. Nothing shared is missing; no diff for Foundation.
- **M-15:** real ⌘O works first thing after launch and in the Reader — both reach File › Open a file…
  (`menu-command file.open ran=True`), the panel runs, the file opens. Not reproduced.
- **M-14 recipe for Mac Test:** make a PDF unreadable (`chmod 000 x.pdf`), open it, and open "Details" under "Can't
  read this file": .NET's own message shows ("Access to the path '…' is denied."), not a resource key. Smoke checks it.
- **M-06 — where the ~2.3 s goes** (warm, ms since process start, run 42717566474):
  | Stage | Owner | ms |
  |---|---|---|
  | process start → `main` | host (runtime, dyld) | 0 → 201 |
  | MAUI built, window, WebView ready, page load asked | host | → 796 |
  | **WebKit starts the page's content process; navigation begins** | **Apple (WebKit)** | **→ 2158 (1.36 s)** |
  | blazor.webview.js running | shared | → 2316 |
  | .NET Blazor started, #app rendered | shared | → 2751 |
  | first paint, ready | shared | → 3031 |
  Library: nothing runs before the first render. The biggest block is WebKit launching its process — slow on these
  GPU-less VMs; the prewarm cannot share it (each WKWebView gets its own content process). Host-side room is small
  (~0.6 s of MAUI/runtime start, already AOT). Shared: ~0.7 s of Blazor start and first render. A real Mac
  (REAL-MAC-CHECKS §11) is needed before more work on the WebKit part.

### 2026-11-10 (08:30) — rebased onto Foundation f88f9ef; M-08 and M-23 fixed
- **Cause:** keys that only the page handles did not arrive on Mac. After a panel closes the WebView is often no
  longer first responder (as in M-21), and UIKit uses ⌃Tab for its own keyboard focus moves. The shared side is
  right: reader.js takes ⌃Tab / ⌃⇧Tab before its ⌘ block and ⌘1–⌘9 under `isPrimary`; nothing for Foundation.
- **Fix (48f2f8c), Mac only:** `MacPageKeys` — app-level key commands for ⌃Tab, ⌃⇧Tab and ⌘1–⌘9 hand the key to the
  page's focused element as a keydown, so reader.js decides as on Windows (it ignores keys while typing in a field);
  and the WebView gets the keyboard back after every Open/Save panel and whenever the window becomes key.
- Smoke (run 42741171454): after the Open panel, real ⌃Tab → another tab, real ⌃⇧Tab → back, real ⌘1 → the first tab.

### 2026-11-10 (16:30) — rebased onto Foundation 741930b; M-08 and M-23 judged on screen; a shared race found
- **Why Mac Test still saw no tab change on 0ea9f09:** its app had no first responder (focus on the window's content
  group). UIKit offers responder-chain key commands only through a first responder, so my app-level commands never
  fired there; menu key equivalents (⌘K, ⌘O, ⌃⌘F) fire regardless — exactly the split Mac Test saw. My smoke had
  just closed the Open panel and refocused the WebView, so it passed.
- **Fix:** Window menu items "Show Next Tab ⌃Tab", "Show Previous Tab ⌃⇧Tab" and "Go to Tab" › Tab 1–9 ⌘1–⌘9 (as
  Safari has them) — they work without a first responder. While the WebView has the keyboard UIKit takes ⌃Tab for its
  own focus moves before the menu sees it, so ⌃Tab/⌃⇧Tab are also priority key commands; the two never fire together.
  The WebView is also refocused when files arrive and at first render.
- **Smoke now judges the screen** (the tab strip's `.rtab.active`, its order) and checks every press moves exactly one
  tab, in both states: page focused (after the Open panel) and no first responder (files handed over, then the
  WebView resigns). Run 42798525515: all six pass.
- **Shared race (found here, patch for Foundation):** two files handed over at once killed the Ui —
  `InvalidOperationException: Collection was modified` from `TabsService.DropOtherCaches`. `OpenAsync` continues on
  the thread pool after `ConfigureAwait(false)`, so `DropOtherCaches` and `PersistAsync` walked the tab list while the
  next open added to it. Patch: one lock around every change to the list, those two readers walk a snapshot taken
  under it; `TabsConcurrencyTests` (2) fail on 741930b with exactly that error and pass with the patch; Core 249/249.
  `docs/mac/foundation/TabsService-overlapping-opens.patch`. Not applied to platform/mac (shared code).
- **Page-image hook (D-158):** `ChuvadiWebView` overrides MAUI's `CreateFileProvider` with `PageImageFileProvider`, as
  PAGE-IMAGES.md asks. Smoke opens an A0 page (above the large-format threshold) and fetches its `_chvd/pages/…png`.

### 2026-11-11 (02:45) — rebased onto foundation-pr 742a5da (patch 25, parts 1–4)
Mac Test signed off 3bc7f68 (itself a clean rebase onto dd59362, patch 24; run 42839767989, 55/55). 742a5da carries
the TabsService lock from `docs/mac/foundation/TabsService-overlapping-opens.patch` (now landed; the file stays as the
record) and Docs 2.1.0. New smoke phase: four files handed over at launch and six more at once while running — all ten
become tabs, one process, no error bar, nothing logged as an error. The tab-key phase hands its two files over together
again.

### 2026-11-11 (06:45) — rebased onto foundation-pr 07ed3ca (patch 26); M-24; trackpad pinch
- **M-24 (tab order), Mac only:** the smoke log shows tabs follow the order files *arrive* in exactly; macOS hands a
  batch over as an unordered set (`NSSet<UIOpenURLContext>`), so the given order cannot be recovered. A batch now opens
  in Finder's Name order (name without extension, case ignored, numbers by value; then extension, then path) —
  `Platform/FileBatchOrder.cs`, 3 unit tests; smoke checks both batches (four at launch, six while running).
  Not chosen: keep macOS's order (shuffled, differs from what people see in Finder); sort by date (surprising).
- **Trackpad pinch:** the Ui zooms on wheel + Ctrl — how Chromium reports a pinch. WebKit does not; on Mac a pinch is a
  UIKit gesture and the WebView's own zoom is locked at 1, so pinch did nothing here either. `Platform/MacPinch.cs`
  watches the pinch and hands each step to the page as the wheel + Ctrl event it expects, at the pointer; reader.js
  zooms around the pointer as on Windows. No shared change. Smoke checks the page half (a 1.5× step zooms in, a 0.5×
  step out); the gesture itself needs a real trackpad — added to REAL-MAC-CHECKS §11.

### 2026-11-16 — rebased onto foundation-pr 57a63c5 (patch 27); stall, M-24 to M-28; workload set
Head fb5a806 and later. Run 43750903257 (5dbd6b8, two patches tried on the runner only — see below): **0 failed**.
- **Build blocker (open, Foundation's file):** patch 27's strict `global.json` names workload set 10.0.403, whose
  Mac Catalyst pack (27.0.10742) requires Xcode 27.1. The `macos-26` runner's newest is 26.6, so the branch as it
  stands does not build (run 43749112132). Set 10.0.401 (Mac Catalyst 26.5.10318) builds. One-line diff for Foundation:
  `docs/mac/foundation/global-json-mac-workload-10.0.401.patch`. Until it is decided, Mac runs pass it in `try_patch`,
  and such runs upload no app.
- **"Stall" after a click on a PDF page:** the `sample` (run 43747352333) shows the main thread in
  `NSContextMenuTrackingSession startRunningMenuEventLoop` — a context menu was open, not a hang. The smoke's own
  click followed a posted ⌃Tab and was taken as a Control-click. `keys.swift` now posts the click with no modifier
  keys; with that, the app answers after the click with and without the pinch recognizer, and ⌃Tab, ⌃⇧Tab, ⌘2, ⌘1
  all work after it. Still to look at: what menu a real secondary click on a page shows.
- **Pinch:** `MacPinch` calls the kit's `window.chuvadiPinch(phase, scale, x, y)` (patch 27) instead of forwarding a
  wheel event. One path only: the recognizer; the page's own gesture events do not fire for a UIKit pinch here as far
  as the runner can show — a real trackpad must confirm there is no double zoom (REAL-MAC-CHECKS §11).
- **M-27 (mark not under the pointer):** shared — the page box was measured under CSS zoom, which WebKit reports
  unzoomed. Fixed by Foundation in patch 27. Smoke drags a rectangle mark at zoom 0.505: off by 0 px.
- **M-26 (rotated page printed cut off):** `PrintDocument.Landscape` from the first printed page's shown size;
  `MacPrintService` sets the orientation. 9 unit tests. The printed result needs Mac Test.
- **M-28 (⌘F does nothing right after opening a non-PDF):** shared — the Reader's keys were bound only by the PDF
  desk. `docs/mac/foundation/M-28-keys-without-a-pdf.patch`; passes on the runner when tried, fails without it.
- **M-24, second cause (shared):** the host hands files over in name order (log), yet tabs came out many05, many07,
  many06 once. Every request starts its own run of the Reader's open loop, which awaits Recents between taking a
  request and adding its tab. `docs/mac/foundation/M-24-open-requests-one-at-a-time.patch` (Ui builds with it).
- **Several files crash on cf17eff:** `CompareOptions.NumericOrdering` is not supported on Apple; own comparer in
  `FileBatchOrder`, and ordering can no longer stop the files opening.

### 2026-11-16 (later) — rebased onto foundation-pr 87f95c0 (patch 28); M-26 second part
Head 6093598 and later. Run 43766024618 (second attempt; workload set 10.0.401 and the M-24 patch tried on the runner
only): **0 failed**. Patch 28 carries the keys patch, so M-28 now passes on the branch itself.
- **M-26, what was still clipped:** on 0e7c70d the sheet came out landscape (792 × 612) but UIKit drew the PDF printing
  item into the upright sheet's area (clip 612 × 478), cutting the right 180 pt and the bottom ~80 pt. UIKit has no
  setting for that. The app now draws each page onto the sheet itself: `Platform/MacPdfPageRenderer.cs` (a
  UIPrintPageRenderer drawing with PDFKit — vector, marks included) placed by `Platform/PrintFit.cs` — the page as
  shown, centred in the printable area, scaled to it when the request says fit to page, at its own size otherwise
  (still shrunk if larger than the sheet). The sheet's orientation follows the first page; other pages are fitted whole.
- **Checks:** 8 unit tests on the placement (Mac tests 23). Smoke draws an upright A4 page with /Rotate 90 and a frame
  22 pt inside its edges with the same drawing code onto a landscape Letter sheet and measures the ink:
  `scale=0.898 placed=18,39+756x534 ink=36,57..755,554` — the whole frame, inside the margins. The PDF the real print
  panel produces is Mac Test's to confirm.
- **Shared test failed once on macOS (reported to the coordinator):** `MemoryAfterCloseTests.A_sheet_that_left_the_
  view_while_drawing_stops_and_the_next_page_starts` — the next sheet's render returned an empty string after the
  first was cancelled (first attempt of run 43766024618); passed on the re-run.
- **M-24 second cause:** with `docs/mac/foundation/M-24-open-requests-one-at-a-time.patch` tried, both batches in name
  order. Still with Foundation.

### 2026-11-16 (evening) — rebased onto foundation-pr 71754e1 (patch 29); the question before closing (D-190)
Code head f53dd82. Run 43843112648 (workload set 10.0.401 swapped in on the runner only): first attempt 1 failed,
second attempt **0 failed** — see the last point.
- **Close paths:** closing a tab, the other tabs and all tabs ask inside the kit (`TabsService`); the Mac menu items
  call the shared commands, so the host adds nothing. **Quit** (⌘Q, the Chuvadi menu, the Dock, another app asking,
  log-out) and **closing the window** (the Ui's red button — `IWindowControls.Close`, AppKit's performClose: — and
  anything else that closes it) are the host's: `Platform/MacCloseGuard.cs`, through Foundation's `IUnsavedWork`.
  Nothing unsaved: the close goes on at once, as before. Unsaved marks: the close is held, the window comes forward,
  the card asks, and the close goes on only on "close now".
- **How:** Mac Catalyst gives a UIKit app no callback that can hold a quit or a window close. AppKit has both
  (`applicationShouldTerminate:`, `windowShouldClose:`) on delegates UIKit owns; the guard puts a method in front of
  each and passes every call it does not hold on to UIKit's own. If a hook cannot be placed it is logged and that
  close goes on unasked, as before D-190. `AllowUnsafeBlocks` is on in the Mac project for the two function pointers.
- **Smoke (marks phase):** a mark is drawn, then real ⌘Q → the card, app open; Cancel → app and tab kept; the close
  button → the card; Cancel → window kept; ⌘Q and Discard → the app quits. All other phases quit with nothing
  unsaved and no question. Not covered on the runner: Save and Save as from the card on a quit, log-out, the Dock menu.
- **M-26, vector (Arun's rule):** the smoke now also writes the page, drawn by the print renderer's own code, into a
  PDF and counts images in it: `pdf-bytes=916 pdf-images=0`.
- **Seen once, not explained:** first attempt, several-files phase — after ten files the tab on screen (many10.pdf)
  was at zoom 1.000 from the start (fit is 0.502) and two pinch steps left it at 1.000. Second attempt: 0.502 →
  0.753 → 0.377. Mac pinch code unchanged since the last green run on patch 28. Log: run 43843112648 attempt 1,
  artifact `mac-test-results/smoke-many.log`.

### 2026-11-16 (night) — D-195: minimum macOS 14; builds on xcode-27 from the repo pin; patch 30
Rebased onto foundation-pr 4b704c8 (patch 30).
- **What the trial found** (runs 43898330078, 43898743282): the `xcode-27` runner (arm64, macOS 27.0.1, Xcode 27.1
  default) installs workload set 10.0.403 from the repo `global.json` with no swap. Its Mac Catalyst pack
  (27.0.10742) refuses a minimum below Mac Catalyst 17.0: "The SupportedOSPlatformVersion value '15.0' … is lower than
  the minimum value '17.0'". With 17.0 the universal app builds; `LSMinimumSystemVersion` 14.0, `minos 17.0`,
  `sdk 27.0` on both slices. Unit tests on all four runners: Core 447 passed, 6 skipped; Mac 23 passed.
- **D-195 (Arun):** the Mac minimum is macOS 14 Sonoma. `SupportedOSPlatformVersion` 17.0 in
  `src/ChuvadiReader.Mac/ChuvadiReader.Mac.csproj` (Info.plist's minimum is written from it; the workflow checks it
  reads 14.0); README says macOS 14. Nothing else in the repo named macOS 12 or 13 — no shared file states a Mac
  minimum, so there is no patch for Foundation. The 10.0.401 runner swap and its patch file are retired.
- **Workflow:** job `build` on `xcode-27` builds once — the Intel slice is compiled on the arm64 runner and merged
  into the universal bundle, as it always was on macos-26 — and uploads the zip; job `check` unpacks that same zip on
  `macos-26`, `macos-15`, `macos-15-intel` and `xcode-27`, runs the Core and Mac tests and the smoke; job `publish`
  hands out `Chuvadi-mac-universal-unsigned` only after the checks. `macos-26` decides the run, as before; the other
  three report without failing it until each has been seen green.
- **Fallback if the preview image changes:** see README, "If the build runner changes" — the exact Xcode 27.1 app is
  named when present; an Xcode older than 27.1 stops the build with a plain message; the `build_runner` input takes
  another label with no file change; failing that, a Mac with Xcode 27.1. An older workload set is not a fallback.
- **Run 43908667013 on cf99a20, as pushed (no patch, no swap):** build on `xcode-27` succeeded; bundle minimum 14.0;
  `Chuvadi-mac-universal-unsigned.zip` handed out (47.3 MB). Unit tests passed on all four runners. Smoke on that one
  zip: **macos-26 0 failed, xcode-27 (macOS 27) 0 failed**, macos-15 2 failed, macos-15-intel 4 failed. The app
  launches and runs on macOS 15, arm64 and Intel (the Intel runner runs the x86_64 slice natively).
- **Open, from the first run of this smoke on macOS 15 (not yet explained):** real ⌃Tab did not reach the app in two
  states — the locked PDF's password prompt (keys phase) and an Excel file just opened — while it worked there with no
  first responder and after a click on a page, and ⌘1 worked in the same phase. Intel only, in addition: the window
  62 pt off vertical centre (M-07) and ⌘1 once not showing the first tab (M-23). On macOS 26 and 27 all of these pass.

### 2026-11-17 — patch 31; the macOS 15 smoke failures: cause and fix
Rebased onto foundation-pr b895750 (patch 31). Code head 5ccb12c. Run 43924145732, as pushed, built on `xcode-27`:
**0 failed on macos-26, macos-15, macos-15-intel and xcode-27**; unit tests passed on all four; zip handed out.
- **Not the SDK:** the same head built the old way (Xcode 26.6, workload set 10.0.401; run 43914242507) failed the same
  ⌃Tab checks on macOS 15. The workflow keeps a `compare_old_build` input for such a comparison (diagnosis only,
  nothing handed out) and a `check_runners` input to pick the test runners.
- **⌃Tab on macOS 15 — the app (M-08):** with the page's content view holding the keyboard and a text box of the page
  focused (the password prompt; after Find), a real ⌃Tab or ⌃⇧Tab reached neither the key commands, nor the Window
  menu items, nor the page (the smoke's page report now shows `focus`, the raw keydowns the page received, and
  before each real key which view holds the keyboard). With no view holding the keyboard it worked, and on macOS 26
  and 27 it works in every state. Which part of macOS 15 takes the key was not found. Fix:
  `Platform/MacTabKeyMonitor.cs` — an NSEvent local monitor takes ⌃Tab / ⌃⇧Tab key-downs in the app's own window
  before anything else and sends the page the same keydown as the key command did; one press, one tab. The key
  commands and menu items stay as the fallback.
- **M-07 on Intel — the check:** the app uses `-[NSWindow center]`, which on a screen with room (the Intel runner:
  1920×1080) puts a window a little above the middle, as macOS does for every window; the other runners' screens are
  too small to show it. The check now accepts AppKit's placement. Behaviour unchanged; exact middle would be a
  design decision.
- **M-23 on Intel — the check:** the key arrived 4 s late on the slow runner and the report was read 8 ms after it.
  The real-key step now reports 2 s after the key's effect is logged (10 s at most); clicks, Accessibility presses
  and ending the content process report at 4 s as before.
- **D-158 page image failed once on Intel** (run 43914220133) and not again; not traced.

### 2026-11-18 — patch 32; D-198 note; D-158 check; a page that is never drawn after ten files
Rebased onto foundation-pr 149f4fc (patch 32). Head c134bee. Run 44152741714, as pushed, built on `xcode-27`:
macos-26, macos-15 and macos-15-intel **0 failed**; xcode-27 1 failed (below). Unit tests: Core 455 passed, 6 skipped;
Mac 23 — on all four.
- **Quit and window close:** already on the shared call — `MacCloseGuard` reads `IUnsavedWork.HasUnsavedWork` and awaits
  `ConfirmCloseAsync()` for both, so Arrange, bookmark edits and redaction areas are asked through it. No change. The
  smoke covers an unsaved mark only.
- **D-198:** `docs/mac/D-198-helper-process-on-mac.md` — what macOS and the App Store allow for a parsing helper.
- **D-158 on Intel — the check:** the A0 page is the last file of the Open-panel phase; the first reports naming it
  came from earlier tabs' timers, 6 s after it opened and before it was drawn. The check now waits (45 s at most) for
  a report that shows its image. Passed on all four runners.
- **Open, probably shared — the last of ten files opened at once is never drawn:** xcode-27, several-files phase:
  many10.pdf is the tab on screen, but its page is not drawn — zoom stays at 1.000 (fit was never applied), three
  fewer SVG elements than a passing run, no error logged — for 20 s and through both pinch steps. Same signature on
  macos-26 on 16 Nov (run 43843112648, first attempt, patch 29). Passing runs show zoom 0.50–0.54 on the same tab.
  The Mac pinch code is not involved: the page was not there to zoom.

### 2026-11-18 (later) — patch 33
Rebased onto foundation-pr 9e00fdf (patch 33). Head ecb635c; no Mac code needed changing. Run 44165072867, as pushed:
first attempt — macos-15, macos-15-intel, xcode-27 **0 failed**; macos-26 1 failed (the last of ten files never
drawn: many10.pdf at zoom 1.000, 31 SVG elements, no error — third sighting, now on the runner that decides). Re-run of
macos-26: **0 failed**; zip handed out. Unit tests on all four: Core 457 passed, 6 skipped; Mac 23.

### 2026-11-18 (afternoon) — D-198 / D-202 C1 proofs on the runners
Smoke only (`Platform/EngineProbe.cs`, a branch in `Program.Main` before UIKit; a phase after M-03 in
`mac-smoke.sh`, log `smoke-engine.log`). Results in `docs/mac/D-198-helper-process-on-mac.md` §0: the app starts its
own program as a child (72–117 ms to ready on Apple silicon, ~410 ms Intel); the wire is inherited anonymous pipes
(the child's Console is not usable on Catalyst); a heap cap from the environment is overwritten by the .NET for Mac
start-up code, a baked one is honoured but applies to the app too; stated 16 MB stacks are honoured, defaults are
under 10 MB; a stack overflow ends the process by signal (132/139) and leaves a crash report under the app's name.
Trial patch kept as evidence: `docs/mac/trial-baked-heap-cap.patch` (not applied). Run 44260017671 (code 37c606d):
**0 failed on all four runners**; zip handed out.

### 2026-11-18 (evening) — patch 34
Rebased onto foundation-pr 5e63202 (patch 34: M-29 Excel resize, D-203 Arrange keeps desks, greyed redaction). No Mac
code needed changing. Run 44340514459 (code 57400e5), as pushed: **0 failed on all four runners**; Core 458 passed,
6 skipped; Mac 23; zip handed out. The smoke has no Excel column-drag check: M-29 is Mac Test's to verify.

### 2026-11-30 — patch 35
Rebased onto `platform/foundation-pr35` 41e5285 — the same source tree as Reader main 4ffd755 (PR #29, patch 35 with
Foundation's D-223 top-up; `git diff` of src, tests and global.json between the two is empty). `platform/foundation-pr`
itself is still at patch 34 (5e63202). No Mac code needed changing. Run 46442821579 (code 47391f2), as pushed, built
on `xcode-27`: **0 failed on macos-26, macos-15, macos-15-intel and xcode-27**; Core 498 passed, 6 skipped; Mac 23;
zip handed out.
- **M-29:** patch 35 carries Foundation's option 1 (1b56950: on a host with no touch screen the column drag follows
  either pointer of Catalyst's mouse-and-"touch" pair). The smoke has no column-drag check; Mac Test re-tests. D-213
  (Arun): the `UIApplicationSupportsIndirectInputEvents` Info.plist trial only if this fails.

### 2026-12-01 — patch 36
Rebased onto `platform/foundation-pr36` 13c25c3 — the same source tree as Reader main 666d28f (PR #30; `git diff` of
src, tests and global.json is empty). No Mac code needed changing. Run 46564736355 (code 9b64a48), as pushed, built on
`xcode-27`: **0 failed on macos-26, macos-15, macos-15-intel and xcode-27**; Mac 23 passed on all four; zip handed out.

### 2026-12-01 (later) — patch 37
Rebased onto `platform/foundation-pr37` 5266b15 — the same source tree as Reader main e2c5f7d (PR #31; `git diff` of
src, tests and global.json is empty). No Mac code needed changing. Core 506 passed, 10 skipped; Mac 23 — on all four.
- Run 46586936437: macos-26, macos-15, macos-15-intel **0 failed**; xcode-27 1 failed — **M-04, the check**: it read
  the last line starting `CHUVADI webview`, which on that run was a later `webview-focus` line, not the geometry. Now
  it reads `CHUVADI webview top=` only (d7af1e0).
- Run 46589665086 (code d7af1e0): macos-26, macos-15-intel, xcode-27 **0 failed** (M-04 passes on all four); macos-15
  1 failed — **the last of ten files never drawn** (zoom 1.000 → 1.000 → 1.000 in the several-files phase). Fourth
  sighting (macos-26 twice, xcode-27, now macos-15); shared, still with Foundation. Zip handed out by both runs.

### 2026-12-03 — patch 38 (engine step 1, D-238)
Rebased onto `platform/foundation-pr38` e5aa4cd — the same source tree as Reader main 6ca4c94 (PR #32; `git diff` of
src, tests and global.json is empty). No Mac code needed changing. The Mac host registers no `IParseEngineHost`, so
the shared `NoParseEngineHost` stands and `EnginePdfReader` reads PDFs in the app as before (it starts an engine
only when `host.HasEngine`). Run 46975258781 (code a990a3d), as pushed, built on `xcode-27`: **0 failed on macos-26,
macos-15, macos-15-intel and xcode-27**; Core 513 passed, 10 skipped; Mac 23; zip handed out. The first attempt of the
xcode-27 check could not download the built app (ENOTFOUND on the runner), so nothing ran there; the re-run passed.
- Smoke page report now gives the desk's size and how many pages are drawn or still loading, for the next sighting of
  the never-drawn tab.
- `docs/mac/DECISIONS-FOR-ARUN.md`: the Mac questions waiting for Arun, with options and lean.
- Landed Foundation patches moved to `docs/mac/foundation/landed/`; D-148 is still pending.
- **Right-click on a PDF page** (new smoke phase; runs 46989860744, 46994242793): WebKit's own menu — Cut, Copy,
  Paste (greyed), Speech › — appears; Accessibility does not list it while the app tracks it, so a screenshot is
  taken. Esc closes it and the app answers on all four runners. Decision item 0 in `DECISIONS-FOR-ARUN.md`.
- Runs 46989860744 (all four) and 46994242793 (macos-26, macos-15-intel), code a76ebbc / 233b5cb: **0 failed**. The
  new page report reads e.g. `desk=698x608 pages=5 drawn=3 loading=2`.
- **M-25 phase** (new): fresh launch, ⌘K, Esc, ⌘O, then a second ⌘O. Run 46997937677 (code 94ff48e): both presses
  opened the panel on all four runners, Intel included; **0 failed on all four**. Not reproduced here; it stays
  Mac Test's intermittent full-suite sighting (Intel VM only). The phase now answers "does a second press work"
  the next time it shows.

### 2026-12-04 — patches 39 to 42
Rebased onto `platform/foundation-pr42` bd89b7c — the same source tree as Reader main c3d8452 (PRs #33–#36, D-241 to
D-244; `git diff` of src, tests and global.json is empty). No Mac code needed changing. Engine steps 2 and 3 move
every file tool into an engine where the host has one; the Mac registers none, so `EngineJobRunner` returns null and
each tool runs in the app as before, as PDF reading already did. Run 47201227874 (code a7ce881), as pushed, built on
`xcode-27`: **0 failed on macos-26, macos-15, macos-15-intel and xcode-27**; zip handed out.

### 2026-12-04 (later) — patch 43
Rebased onto `platform/foundation-pr43` 3286c0f — the same source tree as Reader main 38c40fe (PR #37, D-246; includes
patches 39–42; `git diff` of src, tests and global.json is empty). No Mac code needed changing. Run 47211594644 (code
4a42528), as pushed, built on `xcode-27`: **0 failed on macos-26, macos-15, macos-15-intel and xcode-27**; zip handed
out.

### 2026-12-13/14 — shared build blocker NU1903; Mac engine host (D-202 C1, step 4 groundwork, off by default)
- **NU1903 (shared, every host):** since GitHub advisory GHSA-rqwp-67g9-2w53, restore fails with warnings-as-errors:
  `ChuvadiReader.Ui` pins `Microsoft.AspNetCore.Components.Web` 10.0.0 → `Components.Forms` → `Microsoft.Extensions.Validation`
  10.0.0. Every 10.0.x up to 10.0.15 is affected; 10.0.16 (8 Dec) is clean. Patch for Foundation:
  `docs/mac/foundation/NU1903-components-web-10.0.16.patch`. The Mac branch as pushed does not build until it lands;
  runs below try it on the runner. Run 49142085522 failed at restore for this reason only.
- **D-248:** the right-click menu stays (decision item 0 struck).
- **Mac engine host** (`Platform/MacParseEngineHost.cs`, `Platform/MacEngineProbe.cs`, branch in `Program.Main`,
  registered in `MauiProgram`; on only with `CHVD_MAC_ENGINE=1`). Smoke phase "engine host proofs" runs the kit's
  crash proofs; workflow input `mac_engine` runs every phase with it on. Results in the D-198 note §0b.
  - Run 49150045781 (NU1903 patch tried; macos-26, macos-15, xcode-27): all smoke phases pass with the engine off;
    engine proofs pass except memory (no runtime cap on the Mac; expected) — 1 failed each. Intel leg not read.
  - Run 49155481649 (plus trial 16 MB default stack + 1536 MB baked heap cap; macos-26): **0 failed**, memory proof
    passes with the baked cap; Mono ignores `System.Threading.DefaultStackSize` (pool still overflows at 4 MB).
  - Run 49158694685 (engine on for every phase): 2 failed — my single-instance checks counted the engine as a second
    app; they now count the app's own processes only (37bc28a).
  - Run 49162708802 (engine on for every phase, both trial patches): **macos-26 and macos-15 0 failed**; on macos-26
    the engine was started 23 times across the phases (21 viewing, 2 tool), i.e. PDFs and file tools really went
    through it. macos-15-intel: see the next entry.
  - macos-15-intel (same run): **0 failed** with the engine on for every phase; engine first answer 740 ms; memory
    refused at the baked cap and the engine kept running. So the engine-on smoke is green on all three runners tried.
- Foundation's `platform/foundation` now pins `Components.Web` 10.0.16 (patch 44, not merged yet), which ends NU1903.
  A trial run tries patch 44's diff against patch 43 on the runner (`docs/mac/trial-patch-44.patch`, runner only).
- **Patch 44 trial** (run 49172569604, `docs/mac/trial-patch-44.patch` = foundation-pr43..pr44 on the runner only;
  it carries the NU1903 fix): builds; Core 547 passed, 10 skipped, Mac 23 on macos-26 and macos-15; every smoke phase
  passes there. The one failure on each was my engine memory proof, which needs a baked heap cap the build does not
  have yet; it is now a note, not a failure, until decision item 1 (2ff4fc4). xcode-27's leg was cancelled by the
  runner; macos-15-intel still running at the time of writing.
  - Patch 44 trial, macos-15-intel leg: the same single note-to-be (engine memory proof without a baked cap); every
    other phase passes. So patch 44 breaks nothing Mac-side on three runners (xcode-27's leg was cancelled by GitHub).
    Mac Test ran its own early check of patch 44 on 6a4337fb (its run 49180217328).
- **14 Dec, 08:42 IST check-in.** Reader main still 38c40fe; no CI run. Mac Test's patch 44 early check is done:
  M-30 and M-32 fixed on all three runners. Two new macOS 26 items. M-33 (app crash in Apple's RemoteTextInput) asked
  the Mac chat two questions. Answered in its BUGS status (a3df9145): the host sets no text-input state, the Find
  field is a plain input, lean Apple; FB-2 drafted in APPLE-FEEDBACK.md, to file if it recurs. M-34 (Accessibility
  press on a collapsed rail button) is Foundation's Ui plus Apple (FB-1's crash signature).
- **14 Dec, 10:00 IST — D-249 (platforms main b92234b0).** Item 1: (c). Item 3: the Mac's own centring. Item 4: Help
  menu as macOS gives it. D-148 lands in Foundation's patch 45, with the engine's own 16 MB threads. M-33: Apple's.
  Built (c): `ChuvadiReader.Mac.csproj` bakes `MONO_GC_PARAMS=major=marksweep,max-heap-size=1536m` into the bundle
  (the value proven in D-198 §0b and equal to the kit's desktop hard limit); the engine host keeps its watched limit.
  The smoke's engine memory proof is a failure again, not a note.
  - Run 49212415149 failed at restore: MSB4025, my comment in `ChuvadiReader.Mac.csproj` had `--` inside an XML
    comment (Mac Test M-35 caught it first). Fixed; every csproj now parsed as XML before push.
  - **Run 49214444287 (61453331, baked cap 1536 MB, trial patch 44): 0 failed on macos-26, xcode-27 and macos-15.**
    Core 547/10 skipped, Mac 23. Every smoke phase passes with the app itself under the cap, and the engine memory
    proof is now a pass: `allocate-1800MB: stopped reason=memory` in 39–68 ms, and the same engine answers the next
    request at once. The engine reports `limit=1536MB`. macos-15-intel: also 0 failed, memory proof passes — **all four runners green**.
- **14 Dec, 11:20 IST — patch 44 taken in (D-250).** Reader main 5b1efb8 (PR #38) = `platform/foundation-pr44` c48fed0f
  (same tree). platform/mac rebased onto it; `docs/mac/trial-patch-44.patch` deleted. The branch builds as pushed again
  (NU1903 fixed by Components.Web 10.0.16 in patch 44). CI on all four runners: see the next entry.
- **14 Dec, 11:50 IST — patch 45 taken in (D-252).** Reader main 172d177 (PR #39) = `platform/foundation-pr45` f3b59173
  (same tree). platform/mac rebased onto it. Brings the engine's deep-work threads with a stated 16 MB stack
  (`DeepWork`, D-249 item 5), D-148's privacy line (A2b; my patch moved to `foundation/landed/`) and the never-drawn tab
  fix. The kit's depth request now runs on a deep-work thread, so the engine-host smoke checks it: 4 MB and 12 MB of
  nesting must answer (renamed steps `depth-4MB`, `depth-12MB`). Patch 44's run 49222537387 was still going; it is
  superseded by the patch 45 run below.
  Runs on c622892b: 49225979258 (as shipped, engine off) and 49225993177 (CHVD_MAC_ENGINE=1 for every smoke phase).
  - Patch 44 run 49222537387 (3771b4df, as pushed): 0 failed on macos-26, xcode-27 and macos-15 (Core 547/10
    skipped, Mac 23); Intel still running when patch 45 superseded it. It is the head Mac Test is signing off.
  - Patch 45 (c622892b), first legs: run 49225979258 (engine off) 0 failed on macos-26 and macos-15; run 49225993177
    (engine on everywhere) 0 failed on macos-26. Core 555/10 skipped, Mac 23. New check passes: 12 MB of nesting
    answers on the engine's deep-work thread (it crashed at 4 MB on the pool before), and the memory proof passes.
  - 12:40 IST: run 49225979258 also 0 failed on xcode-27; run 49225993177 also 0 failed on macos-15. Patch 44 run
    49222537387 finished: all four runners green (Intel too). Still running: Intel in both patch 45 runs, xcode-27 in
    the engine-on run.
  - 13:17 IST: run 49225979258 (engine off) **0 failed on all four runners**, macos-15-intel included. Run
    49225993177 (engine on everywhere): 0 failed on macos-26, macos-15 and xcode-27; Intel still running. Deep nesting
    and memory proofs pass on every finished leg.
  - 13:48 IST: run 49225993177 (engine on for every phase) also 0 failed on macos-15-intel. **c622892b (patch 45) is
    green on all four runners, engine off and engine on**; deep nesting and memory proofs pass on all eight legs.
- **14 Dec, 15:30 IST — engine on by default, prepared (not the default yet).** The coordinator's go comes after Mac
  Test's sign-off (now likely 15 Dec; M-30 on 15-Intel goes into patch 47). The change waits as
  `docs/mac/engine-on-by-default.patch`: `MacParseEngineHost.HasEngine` is on unless the kit's `CHVD_NO_ENGINE=1`;
  the workflow's `mac_engine` input becomes `mac_no_engine` (comparison runs reading in the app); the smoke drops
  `CHVD_MAC_ENGINE` and adds a check that a plain launch reads its PDFs in the engine (or, with `CHVD_NO_ENGINE=1`,
  that none starts). On the go: apply it, delete the patch file, CI on all four, head to the coordinator.
  - Trial run 49259132370 (0ba91abf + the patch): **0 failed on macos-26, macos-15 and xcode-27**. The new check
    passes (a plain launch reads its PDFs in the engine); single instance, ⌘Q close guard and quit-without-crash pass
    with engines running; deep nesting and memory proofs pass. Intel still running.
  - Intel leg also 0 failed: **the engine-on-by-default change is green on all four runners**, ready to apply on the
    go. Mac Test's M-36 (first letters after ⌘F lost on 15-Intel): answered in its status — not the host (⌘F goes
    to the page; the Find field's focus is the Ui's), Foundation's.
- **14 Dec, 18:15 IST — patch 46 merged (Reader main 52ad1de, D-253), portal-only.** Per the coordinator it is taken
  with patch 47 (M-30/M-36 for Intel) in one run, not on its own. It touches nothing in the Mac host or workflow, and
  `engine-on-by-default.patch` still applies.
- **14 Dec, 19:35 IST — patch 47 tried early (not merged yet).** `platform/foundation-pr47` 36acc76e is on pr45 and
  carries 46 too. Its diff over pr45 (src, tests, legal, build props) is `docs/mac/trial-patch-47.patch`, tried on the
  runner alone and together with `engine-on-by-default.patch` (the engine kit changes: `EngineLedger`, a third
  optional parameter on `EngineConnection`; source-compatible with the Mac host).
  - Run 49303586802 (patch 47 alone): xcode-27 0 failed; macos-26 and macos-15 were not run (GitHub could not get an
    arm64 Mac runner: "not acquired … capacity"); re-run once Intel finishes. Run 49303609279 (patch 47 + engine on
    by default): macos-26 0 failed, engine-on, deep nesting and memory pass; others running.
  - 21:00 IST. Run 49303586802 (patch 47 alone): xcode-27 and macos-15-intel 0 failed; the two arm64 legs re-run.
    Run 49303609279 (47 + engine on): macos-26, macos-15, xcode-27 0 failed (engine-on check passes everywhere);
    macos-15-intel: smoke 0 failed, but one shared Core test failed —
    `MemoryAfterCloseTests.A_sheet_that_left_the_view_while_drawing_stops_and_the_next_page_starts`: "sheet 2 was
    ready 20974 ms after sheet 1 left; one whole sheet takes 8159 ms". It is a Core unit test (no engine, no Mac
    host) on the slow Intel VM, in the deep-work scheduling patch 47 changes (`DeepWorkPool.Grow`); the same test
    passed on Intel in the patch-47-alone run. Leg re-run to see whether it is intermittent; for Foundation.
  - 21:46 IST. Run 49303586802 attempt 2: macos-26 and macos-15 0 failed, so **patch 47 alone is green on all four
    runners**. Run 49303609279 attempt 2 (47 + engine on): macos-26, macos-15, xcode-27 green again; Intel re-run
    still going (the sheet-timing test's second try).
  - 22:17 IST. Intel re-run of 49303609279 (47 + engine on): **0 failed**, the sheet-timing test passed (555/10
    skipped). So the failure was intermittent: one in three Intel runs with patch 47 (one in the two engine-on runs),
    on the slow VM (8 s per sheet). **Patch 47 is green on all four runners, engine off and engine on.** The single
    failure goes to Foundation as a watch item (`MemoryAfterCloseTests`, 20974 ms against 8159 ms per sheet).
- **14 Dec, 23:50 IST check-in.** Reader main still 52ad1de (patch 47 not merged). `platform/foundation-pr47` moved to
  063d6844 (piece 12: ⌘F's words from the selection highlighted; Ui only), no new Mac trial needed. Mac Test's patch
  47 early check passes every judged case on all three; M-34's macOS 26 remainder (WebKit keeps VoiceOver's stand-in
  pointer pressed) not fixed. Answered their idea (1) for the Mac chat in M-34's status: the host cannot see an
  Accessibility press and a synthetic mouse-up would need a private call or system mouse events with the
  Accessibility permission; agree with their lean (known macOS 26 VoiceOver limitation, Apple's).
- **15 Dec, 00:15 IST — patches 46 and 47 taken in (D-255).** Reader main 263d085 (PR #41) = `platform/foundation-pr47`
  063d6844 (same tree). platform/mac rebased onto it; `trial-patch-47.patch` deleted; `engine-on-by-default.patch`
  still applies (its go comes after Mac Test's sign-off). CI on all four runners: next entry.
  - Run 49364038235 (d8447986, patches 46 + 47 as pushed): **0 failed on all four runners** (macos-26, macos-15,
    xcode-27, macos-15-intel), and `publish` handed out `Chuvadi-mac-universal-unsigned`. The intermittent Intel
    sheet-timing test passed. d8447986 is the head for Mac Test's sign-off.
- **15 Dec 00:38 – 21 Dec 15:38 IST: paused** (usage pause, then full stop, by Arun's instruction). Nothing ran.
  Resumed 21 Dec: Reader main still 263d085; nothing changed on any branch.
- **21 Dec, 21:46 IST — patch 48 tried early (not merged).** `platform/foundation-pr48` c12b865b is on pr47: deep-work
  scheduling (piece 1), two load-fair tests incl. `MemoryAfterCloseTests` (piece 2), Find re-open highlight (piece 3),
  an engine document's close weighed by heap growth (piece 4). Its diff over pr47 is `docs/mac/trial-patch-48.patch`,
  tried alone and with `engine-on-by-default.patch`.
  - 22:47 IST. Run 50843801113 (patch 48 + engine on by default): **0 failed on all four runners**, Core 556/10
    skipped, Mac 23; the engine-on check passes everywhere; Intel's sheet-timing test passed. Run 50843778932 (48
    alone): macos-15 and xcode-27 0 failed; macos-26 not run (GitHub runner capacity again), to re-run when Intel ends.
  - 23:28 IST. Run 50843778932 (48 alone): macos-15-intel 0 failed (Core 556/10). macos-26 re-run started.
  - 00:30 IST 22 Dec. The macos-26 re-run of 50843778932 was again not acquired (GitHub arm64 capacity; Mac Test sees
    the same). Not re-run again now; one more try at a quieter hour. Patch 48's macOS 26 result is covered meanwhile by
    the engine-on run 50843801113, which passed on macos-26.
  - 03:31 IST 22 Dec. The quiet-hour retry got a macos-26 runner: 0 failed. **Patch 48 is green on all four runners,
    alone and with the engine on by default.** Ready to take in the hour it merges.
- **22 Dec, 05:32 IST — Mac Test signed off platform/mac d8447986** (8301b396; patches 44–47 = Reader main 263d085,
  D-255): "ready, with two open items" — M-30 (Intel VM only, intermittent rail click; Foundation) and the M-34
  remainder (macOS 26 VoiceOver, WebKit keeps the stand-in pointer pressed; Apple). M-33 is listed as a known Apple
  issue (not seen on d8447986). M-31, M-32 and M-36 closed. Next on the Mac: engine on by default
  (`engine-on-by-default.patch`, green on all four with patches 47 and 48), waiting for the coordinator's go.
- **22 Dec, 12:45 IST — patch 48 taken in, and the engine on by default (D-259, Arun's option (b)).** Reader main
  a14b137 (PR #42) = `platform/foundation-pr48` c12b865b (same tree). platform/mac rebased onto it;
  `engine-on-by-default.patch` applied and deleted, `trial-patch-48.patch` deleted. `MacParseEngineHost.HasEngine` is
  on unless `CHVD_NO_ENGINE=1`; the workflow input is now `mac_no_engine`; the smoke checks that a plain launch reads
  its PDFs in the engine. Both were green on all four runners as trials (runs 50843778932, 50843801113). CI as pushed:
  next entry.
  - Run 50998177473 (cbdfa614, patch 48 + engine on by default, as pushed): 0 failed on macos-26, xcode-27 and
    macos-15 (Core 556/10 skipped, Mac 23; engine on by default, deep nesting, memory, single instance and quit all
    pass). macos-15-intel still running.
  - macos-15-intel also 0 failed. **cbdfa614 (patch 48 + engine on by default) is green on all four runners**, and
    `publish` handed out `Chuvadi-mac-universal-unsigned`. It is the head for Mac Test's re-test with the engine on.
- **23 Dec, 03:15 IST — patch 49 tried early (not merged).** `platform/foundation-pr49` 8891b783 is on pr48: viewer
  text selectable and Find keeps its words (piece 1), the reading place on a phone/tablet switch (piece 2), and W-17:
  a file whose reads stop the engine is refused afterwards (piece 3, `EngineLedger`). Its diff over pr48 is
  `docs/mac/trial-patch-49.patch`, tried on the runner with the engine on (the default now).
  - Run 51177788444 did not run: the build job never got an arm64 runner ("not acquired … even after multiple
    attempts"), so nothing was built or tested. One retry at about 05:30 IST, well before Mac Test's 08:00 retry.
  - 06:22 IST. Retry of 51177788444 got runners: **patch 49 (engine on) 0 failed on macos-26, xcode-27 and macos-15**
    (Core 556/10, Mac 23, engine on by default passes). macos-15-intel still running.
  - macos-15-intel also 0 failed. **Patch 49 is green on all four runners with the engine on**; ready to take in the
    hour it merges.
- **25 Dec, 00:57 IST — patch 49 taken in (D-261).** Reader main b3edb68 (PR #43) = `platform/foundation-pr49`
  8891b783 (same tree). platform/mac rebased onto it; `trial-patch-49.patch` deleted (its trial was green on all four
  runners with the engine on). CI as pushed: next entry.
  - Run 51652554842 (75c5f853, patch 49 as pushed): 0 failed on macos-26, macos-15 and xcode-27 (engine on by
    default passes). macos-15-intel still running.
  - macos-15-intel also 0 failed. **75c5f853 (patch 49, engine on) is green on all four runners**; the app was handed
    out. It is the head for Mac Test.
- **25 Dec, 07:22 IST — patch 50 tried early (not merged).** `platform/foundation-pr50` 9d20ee63 is on pr49: the
  missing-engine bar (piece 1), empty files and non-PDFs say what they are (piece 2, AT-56), an engine ended with its
  owner mid-request is no death (piece 3), Measure's wording (piece 4). Its diff over pr49 is
  `docs/mac/trial-patch-50.patch`, tried with the engine on (default). Started once Mac Test's run 51690498528 had
  finished, so as not to compete for arm64 runners.
  - 08:18 IST. Run 51704884795 (patch 50 trial, engine on): macos-15 and xcode-27 0 failed (Core 566/10 skipped, Mac
    23; engine on by default passes). macos-26 not run (no arm64 runner); macos-15-intel running. Mac Test's p49 run on
    75c5f853 passed on macOS 26 and Intel.
  - 08:56 IST. Patch 50 trial, macos-15-intel: tests pass (566/10, Mac 23) but one smoke check failed — M-16, the
    first PDF through the Open panel (five-pages.pdf) was not yet in the Reader at the Ui report 1.7 s after the pick
    (`reader=0`, no error bar); the next six files all passed. With the engine on, the first PDF also starts the engine,
    and the Intel VM is slow. Patches 48 and 49 passed this on Intel with the engine on, so it may be timing or patch
    50's missing-engine check adding time on first open. Re-run of the failed legs (Intel, and macos-26 which got no
    runner) started; if it repeats, I look at the open timing (the harness's single snapshot vs. a real slow first
    open) before patch 50 merges.
  - 09:48 IST. Re-run: macos-26 0 failed (Core 566/10, Mac 23). So patch 50 is green on macos-26, macos-15 and
    xcode-27. Intel re-run still going. Timing of the first open, from the logs: patch 49 Intel picked→tab 0.19 s,
    Ui report at +1.54 s with `reader=1`; patch 50 Intel picked→tab 0.18 s, Ui report at +1.71 s with `reader=0`. The
    harness takes one snapshot per tab, so one run cannot say how long the first page actually took.
  - 10:19 IST. Intel re-run: **0 failed**, M-16 first PDF passed (`reader=1` at +1.60 s). So the earlier miss was
    timing on the slow VM, once in two Intel runs. **Patch 50 is green on all four runners with the engine on**; ready
    to take in when it merges. Harness note: the M-16 check takes one Ui snapshot 1.5 s after each tab; if it misses
    again I make it wait for `reader=1` with the time measured, so a real slow first open would show as a number.
- **26 Dec, 12:33 IST — Mac Test signed off platform/mac 75c5f853** (869eea08; patches 44–49 + engine on = Reader main
  b3edb68, D-261/D-263): "ready, with two open items" — M-30 (Intel VM only, intermittent; Foundation) and the M-34
  remainder (macOS 26 VoiceOver; Apple). M-33 known Apple issue, not seen on 75c5f853. Built from my run 51652554842.
  Mac-side nothing open. Patch 50 waits to merge; its trial was green on all four.
