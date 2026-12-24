# Windows build log

The Windows chat's dated record (RULEBOOK 12): what was done, why, the commands, and the results. Earlier entries
(15 to 24 Nov) were kept in `docs/PHASE1-PARITY.md`, sections "Windows …"; this log carries on from there.
Arun runs every command on his PC (`C:\Users\aruns\Documents\ChuvadiReader\chuvadi-reader-platforms`) and pushes;
the chat never pushes.

## 24 Nov — host fixes (Reader PR 28, main 0d3c639)

- The page's browser stopping (BUG-21) is caught: a native panel offers "Reopen the window", "Keep waiting" or
  "Close Chuvadi"; app state lives in Core, so a new page shows the same tabs and unsaved marks.
- Printing (BUG-16): a sheet is a `DrawingVisual`, not a `FixedPage` (XPS refused a FixedPage inside a FixedPage).
- App name "Chuvadi" in Task Manager, release hygiene (no .pdb or .xml in publish, no source revision in the
  version), window-button tooltips, a tab strip without a scrollbar that keeps the active tab in view, F5 does nothing.
- Checked by Arun on Windows: F5, print to PDF, tooltips, tab strip, Task Manager name. The Reopen panel is still to be
  seen on a real browser crash.

## 30 Nov — D-222 installers, AR51, BUG-25 (platform/windows db010d1, on patch 35)

- **D-222:** `src/ChuvadiReader.Setup` (our own C# setup: Windows' task dialog, registry and shortcut called
  directly; self-contained, trimmed, single file), `packaging/msix`, `scripts/windows/build-installers.ps1`,
  `new-test-certificate.ps1`, `test-installer.ps1`, `.github/workflows/release.yml` (a `v*` tag makes a draft
  release, TEST-signed). `tests/ChuvadiReader.Setup.Tests` (10 tests).
- **AR51 (Save session… did nothing):** the Session menu sat under its click-catcher; the one line
  `.pop.bench-sessionpop { z-index: 81; }`. Foundation took it into shared Ui (patch 36, its wording kept).
- **BUG-25:** in Chromium the renderer held the memory, from the text inside the Arrange thumbnails;
  `tools/WindowsProbe/webview2-memory.ps1` records the WebView2 processes on Windows.

## 1 Dec — D-222 checked on Arun's PC

```powershell
dotnet build .\ChuvadiReader.slnx -c Release
dotnet test .\ChuvadiReader.Platforms.slnx -c Release
dotnet test .\tests\ChuvadiReader.Setup.Tests -c Release
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\build-installers.ps1 -Version 1.0.0
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\test-installer.ps1 -Setup .\dist\windows\Chuvadi-Reader-Setup-1.0.0-x64.exe
```

- Build and 655 tests pass (6 known library skips); the setup tests 10 of 10.
- Installers built and TEST-signed with the Windows SDK 10.0.26100: setup 105.7 MB, MSIX 91 MB, zip 95 MB.
- `test-installer.ps1`: all 32 checks pass (install just for me, update over it, uninstall the way Settings does,
  Open with for .pdf .docx .xlsx .txt .md .html .htm, Default apps, page cache cleared, settings kept, Chuvadi
  Documents untouched).
- By hand: the setup window (icon, folder per choice, licence link), "Open Chuvadi now", Open with lists Chuvadi
  Reader with the default app unchanged, Settings > Apps shows "Chuvadi Reader 1.0.0, Sthraas Intelligence Pvt Ltd,
  234 MB", the uninstall window (settings box unticked) and "Chuvadi Reader was removed". No shield on Install for
  "For everyone" because setup already ran as administrator (correct). No SmartScreen because the file was built on
  the PC, not downloaded.
- **The MSIX install check: done (Arun, 1 Dec).**
- Drag and drop from Explorer did nothing when Chuvadi was started from an administrator PowerShell: Windows blocks
  drops into an elevated program. From a normal window it works. Installed copies start as the person.
- **BUG-25 on WebView2** (F02 + F01 + F06 into Arrange, shelf scrolled): renderer about 90 MB → 390–480 MB after the
  drop → 2,440 MB at the peak (3,625 MB private); GPU 150–351 MB; browser about 120–140 MB; Chuvadi 528–644 MB
  (eight tabs open). The PC was at 97–98 % memory. D-226 (raster thumbnails, Foundation) is the fix; the same steps
  will be repeated after it.

## 1 Dec — D-228 visible signature box (platform/windows b6fab2a), a proposal for shared Ui

- Held by `LibraryHolds.VisibleSignatureHeld` until Protect returns with Pdf 3.35.1. Box at the bottom-right of the
  last page, dragged and resized before signing; "Digitally signed by" the certificate's name and the local time,
  Reason and Place lines by tickbox, never "valid" or "verified"; an optional JPEG or PNG chosen each time and never
  kept; "Don't show a box on the page" one click; a box over an earlier signature's box is named, never blocked.
- `Core/Documents/SignatureBox.cs`, `CertificateSignService` (`Box`, `CoveredBy`), the Reader's card and page layer;
  `SignatureBoxTests` (9). Proofs in `docs/windows/proofs/d228`.
- Two library items: on a turned page the box's text reads sideways; a long name runs past the box's edge.
- MakeAppx's file-by-file output is shown only when it fails.
- On Arun's PC: build and 664 tests pass (6 skips).

## 1 Dec — patch 36 taken (Reader main 666d28f = platforms platform/foundation-pr36 13c25c3)

```powershell
git fetch origin
git merge origin/platform/foundation-pr36
git checkout --theirs src/ChuvadiReader.Ui/Pages/Bench.razor.css
git add src/ChuvadiReader.Ui/Pages/Bench.razor.css
```

- One clash, the AR51 line: the same rule on both sides, Foundation's comment kept.
- New `.github/workflows/windows.yml`: platform/windows gets its own CI (it had none). `build`: the Windows solution
  with `-warnaserror`, the shared tests, the setup tests. `setup`: installers built TEST-signed and checked on the
  runner, MSIX included, with "remove my settings" too (a throwaway machine).
- Checked here before handing over (Linux, Windows targeting): zero warnings; 500 + 16 + 51 + 103 shared tests and
  10 setup tests pass (10 skips, all library items).
- On Arun's PC: build succeeded; shared tests 680, 0 failed (670 passed, 10 skipped: D-225 header and footer hold
  and the known library items); setup tests 10 of 10. Pushed as platform/windows **7979e35**.
- **First Windows CI run, 46568352803: success.** `build and test` 2 m 55 s (zero warnings, shared and setup tests);
  `installers (TEST-signed) checked on the runner` 3 m 34 s (built, then install, update, uninstall with and without
  "remove my settings", and the MSIX installed and removed). Ready for the Windows Test chat to re-test on patch 36.

## 1 Dec — patch 37 taken (Reader main e2c5f7d = platforms platform/foundation-pr37 5266b15)

```powershell
git fetch origin
git merge origin/platform/foundation-pr37 -m "Take patch 37 (Reader main e2c5f7d): WT-34 and D-230"
```

- WT-34 and D-230 (on the portal a session file never opens a path; desktop and Android unchanged). A clean merge,
  6 files, none in the Windows host.
- On Arun's PC: build succeeded; shared tests 686, 0 failed (676 passed, 10 skipped: the D-225 header and footer
  hold and the known library items); setup tests 10 of 10. Pushed as platform/windows **74a419b**.
- **Windows CI run 46707120897: success.** `build and test` 3 m 33 s; `installers (TEST-signed) checked on the
  runner` 3 m 47 s. Ready for the Windows Test chat to re-test on patch 37.

## 2 Dec — engine step 1 proved on Windows (platform/foundation 5715fde, pieces 1 to 5, checked out detached)

Proof tool beside the repo, never in it (`C:\Users\aruns\Documents\ChuvadiReader\engine-proof`): it drives the app's own
`EnginePdfReader` and `ProcessParseEngineHost` against the engine the Windows build puts beside the app. Probe files:
the library chat's three crafted PDF crash reproducers (c08_softmask_cycle, c09_type3_self, c23_cff_subr_self_call,
about 1 KB each, no real content). sec01 and sec-s1 are Excel and go through the engine only in step 2 (sec-s1 would
still end the app today), so they were not run.

```powershell
git switch --detach origin/platform/foundation
dotnet build .\ChuvadiReader.slnx -c Release
cd C:\Users\aruns\Documents\ChuvadiReader\engine-proof
dotnet run -c Release --no-build -- job    <app bin folder>
dotnet run -c Release --no-build -- probes <app bin folder> <F01> <c08> <c09> <c23>
dotnet run -c Release --no-build -- pages  <app bin folder> C:\Users\aruns\Documents\ChuvadiReader\ClaudeTesting\fixtures
```

1. **Job object** (read back from Windows): the engine is in a job; kill on close yes; die on unhandled exception yes
   (no error-reporting round); process memory limit 1,536 MB. In the app the engine's parent is Chuvadi, and ending
   Chuvadi (Stop-Process) took the engine with it within 2 s.
2. **Crash files** (each in its own reader, so the back-off doesn't start): all three "The reader stopped while reading
   it", last words "Stack overflow.", the tool kept running.
   - **Crash noticed: 490–562 ms** (bench before, without the crash watch: 5.7–7.4 s).
   - **Crash to the next file's first page: 2.6–2.7 s, not under 1 s.** The time is the new engine's start: the same
     F01 on a fresh engine took 2.1–2.2 s with no crash at all (the very first engine 19.9 s, a first-run cost, likely
     Windows Defender scanning the new program). Linux: 0.2–0.4 s for the same step. A plain Release build, no
     ReadyToRun, so most of it is likely JIT in the new process.
   - Two suggestions for Foundation: start the replacement engine as soon as the crash is noticed, not when the next
     file is asked for; and measure the engine's start in a ReadyToRun published build.
3. **Pages:** 10 files, 592 pages, **0 different** between the engine and the app's own reader (F04 and F05b need
   their passwords and were not compared).
4. **The bar in the app:** c08 dragged in: "This file stopped Chuvadi's reader. Your marks and changes are kept. The
   reader stopped while reading it." with Try again and Close the file; Chuvadi stayed up. Try again: "This file stops
   the reader each time. It may be damaged or made to attack the reader." F01 then opened. (Polish note: under the
   bar the stopped file shows a blank page marked "page 1", 1 of 1.)
5. **Memory** after F02 opened and scrolled (eight tabs open): Chuvadi 657 MB, engine 80 MB.
6. **Startup** (`measure-startup.ps1 -Runs 5`, JIT publish): with the engine median 7,609 ms (7,535–17,454);
   `CHVD_NO_ENGINE=1` median 8,951 ms (8,253–16,225). The engine adds nothing to the first window (it starts after
   it). Both are slow in absolute terms on this PC (JIT build, PC near full memory); the first run of each is a cold start.

Back on platform/windows afterwards, status clean.

## 2 Dec, after a restart — BUG-21 panel on a real crash; engine restart with ReadyToRun

**BUG-21 (platform/windows 89a70bd, Release build).** Chuvadi open with its tabs; its WebView2 page process ended:

```powershell
Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" | Where-Object { $_.CommandLine -match 'webview-exe-name=ChuvadiReader.Windows.exe' -and $_.CommandLine -match '--type=renderer' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

- The native panel came at once: "Chuvadi's window stopped working", why, that open files and unsaved changes are kept,
  with **Reopen the window** and **Close Chuvadi** ("Keep waiting" is offered only when the page hangs, not when its
  process is gone, as designed). Reopen brought Chuvadi back with its tabs; a second crash, then Close Chuvadi closed
  it. First seen on Windows (PR 28 had it proved only in the preview).

**Engine restart, plain build against ReadyToRun** (platform/foundation 5715fde; ReadyToRun = the app published with
`-r win-x64 --self-contained false -p:PublishReadyToRun=true`, the engine beside it compiled ahead too):

| | Plain Release build | ReadyToRun publish |
|---|---|---|
| Fresh engine: open F01, draw page 1 (no crash) | 1,880–1,903 ms | 1,331–1,346 ms |
| Crash noticed | 475–540 ms | 200–766 ms |
| Crash to the next file's first page | 2,372–2,406 ms | 1,525–2,087 ms |
| First engine of the run (cold) | 11,033 ms | 5,168 ms |

- ReadyToRun takes about 0.55 s off a fresh engine, but a fresh engine still costs about 1.3 s before it draws (process
  and runtime start, then the PDF code's first use), so crash to next file stays above 1 s.
- **For Foundation:** starting the replacement engine as soon as the crash is noticed (not when the next file is asked
  for) moves that 1.3 s off the person's wait; with the shipped installers being ReadyToRun, the next file should then
  open about as fast as on a warm engine.

## 3 Dec — NEW-2 and NEW-3: a screen taken away (Windows host only)

Found by Windows Test on c911526: after the second screen was unplugged, the window that had been on it went blank
(process alive, only a restart helped), and a file dialog opened off-screen, blocking Open and Recent until Esc.

- **NEW-2** (`MainWindow.xaml.cs`, `Platform/ScreenFit.cs`): the window now listens for screen changes
  (`WM_DISPLAYCHANGE`, `WM_DPICHANGED`, a work-area change) and acts once, 300 ms after the last. A window with under
  1/8 of it on a screen is moved, centred, onto the nearest connected one; a maximised window still sized for another
  screen is put down and maximised again, so the existing clamp sizes it for the screen it is on. A window placed
  across two screens on purpose is left alone. Then the page is hidden and shown once, which tells WebView2 it is
  visible and it draws again. A page whose process really died still gets the BUG-21 panel.
- **NEW-3** (`Platform/WpfFilePicker.cs`, `Platform/WpfPrintService.cs`): all nine file and folder dialogs are owned
  by the app's window (`ShowDialog(owner)`), so Windows centres them on that window's screen; before a dialog opens
  the window is put back on a connected screen if it needs it. The print dialog takes no owner (it parents itself to
  the active window), so it gets the screen check only.
- **First run on Arun's laptop (3 Dec, 23:00):** Windows 11 did not leave the window on the gone screen, it
  *minimised* it (Settings > System > Display > Multiple displays: "Minimize windows when a monitor is
  disconnected", on by default), so there was nothing to place at that moment and the check skipped it. Now a
  screen change seen while minimised is remembered, and the window is placed and its page woken when it is brought
  back. The test script brings it back the way a taskbar click does before checking. The dialog check (NEW-3) passed.
- `scripts/windows/test-screen-change.ps1`: switches to "PC screen only" and back with `DisplaySwitch.exe` and checks
  the window's place, size and that the page is drawing (sampled colours, a blank window is one flat colour).
- NEW-1 (a second launch makes a second, windowless copy) is not in this change: single instance exists already
  (F-1, D-236). Windows Test and Arun ruled out admin rights (the first copy was not elevated). The likely causes
  are in Foundation's shared hand-over (a busy copy declines after 1 s; its reply can miss the 1.5 s wait; the
  listener stops for good after one read timeout), with the fallback copy hanging on the first copy's WebView2
  cache on the Windows side. Written up for Foundation; the Windows part waits for Windows Test's Resource Monitor check.
- **Proved on Arun's laptop (3 Dec, 23:22):** `test-screen-change.ps1` all checks passed. Windows minimised the
  window when the screen went; brought back, it was maximised on the laptop screen (window -8,-8 to 1928,1040 on a
  1920x1032 work area: the normal border of a maximised window), its page drawing; the file dialog opened over
  Chuvadi; back on Extend all still well.

## 3 Dec — patch 38 taken: engine step 1 (Reader main 6ca4c94, D-238)

- Merged `platform/foundation-pr38` (the same files as Reader main 6ca4c94) on top of NEW-2/NEW-3. One conflict,
  `ChuvadiReader.slnx`: our setup project and the new engine project were added on the same line; both kept.
- PDFs are now read in the separate engine process (`ChuvadiReader.Engine.exe`, beside the app). The installers
  carry it: `test-installer.ps1` now checks the engine is beside the installed app, so CI fails if it goes missing.
- Arun's laptop: build clean; shared tests 691 passed, 10 skipped (the known library items and D-225); setup tests
  10 of 10; F01 opens normally through the engine.
- CI run 47167486804 green on c104246c: build with zero warnings, shared and setup tests, installers built,
  installed, updated, uninstalled and the MSIX check, on the runner.
- Ahead of time, trial merges only (not on this branch): Foundation's patches 39 to 43 merge onto this branch with
  no conflicts in Windows files, build with zero warnings for Windows and pass their tests. They come in as one
  merge once they reach Reader main.
- Noted for Foundation from Arun (3 Dec): a locked PDF cannot be added to the Arrange shelf unless it was unlocked
  in Read this run (no password box there; Fetch has no error handling). Asked: a password box on the shelf. For
  the next version: a lock mark on locked files in the Library.

## 3 Dec — D-240: NEW-1, the Windows side (the fallback copy)

Arun's decisions D-240 (platforms main 2e1e145). Foundation does the hand-over change (wait 5 to 6 s, the listener
fix, a log line per launch) in patch 43; this is the Windows app's part.

- **The fallback copy gets its own WebView2 folder** (`Platform/WebViewCache.cs`, `App.xaml.cs`, `MainWindow.xaml.cs`).
  When a launch can't hand over (single instance's Standalone role), its window used the running copy's WebView2
  folder, joined that copy's browser, and with that copy busy it hung without drawing (Windows Test, 09:08). It now
  uses `s-<process id>-<random>` under `%LOCALAPPDATA%\Chuvadi\Reader\WebView2`, removed when it exits (trying for
  about 2 s while WebView2 lets go; anything left is removed by a later start once nothing holds it). The cost is
  a cold first paint for that copy only.
- **The start-up clean-up skips folders in use.** It deleted every other build's folder, even one in use by
  another running copy (the installed app beside a dev build), removing what it could under that copy's feet. Now
  each copy holds a small mark file open in its folder for its life, and the clean-up leaves a folder alone while
  that mark, or WebView2's own lock file, is held. Fallback folders of copies that have ended are cleaned up too.
- The page rebuilt after a crash (BUG-21) keeps the same folder.
- `scripts/windows/test-fallback-copy.ps1`: freezes a first copy, launches again, checks the fallback copy draws,
  responds and has its own folder, that the folder goes when it closes, and that the first copy carries on.

## 4 to 22 Dec — patches 43 to 48 taken; checks A to D on Arun's PC

- **Patch 43** (Reader main 38c40fe, D-246; brings patches 39 to 42, D-241 to D-244), merged as 4ad6409f on 4 Dec.
  On Arun's PC one engine test (EngineJobTests) failed on Windows; Foundation fixed it in patch 44 (NewFileLock's
  merge now compares full paths). D-248: the next take waited for that fix.
- **Patches 44 and 45** (Reader main 172d177, D-250, D-252: the NewFileLock fix for Windows; the 6 s limit on a
  hand-over's blocking write, D-249), merged as bae3d632 on 14 Dec. The two D-228 conflicts
  (`CertificateSignService.cs`, `SignatureBoxTests.cs`) took Foundation's version.
- **Patches 46 to 48** (Reader main a14b137 = `platform/foundation-pr48` c12b865b; D-253, D-255, D-259), merged as
  **6defe5e4** on 22 Dec: no conflicts, 30 files, none in the Windows host. Arun's PC: build succeeded; shared
  tests **858: 848 passed, 10 skipped** (D-225 and the known library items), 0 failed; setup tests 10 of 10.
  **Windows CI run 51120859345: success** (build and test 4 m 52 s; installers checked on the runner 3 m 54 s).

Checks on 6defe5e4, Release build from the repo folder (`bin\Release\net10.0-windows10.0.19041.0`). Probe files: the
library chats' made-up reproducers only.

**A. Excel crash files in the app (engine step 2).**

| File | Result |
|---|---|
| sec-s1 (20,000 nested shape groups) | Opens in the engine: A1 = 1, "1 picture or chart isn't shown". On Windows the engine's 16 MB reading threads hold the depth (on Linux it overflowed the engine). Chuvadi up. |
| sec08 (nested brackets in a conditional format) | Opens normally; "Conditional colours return with the next update" (D-200). |
| sec01 (6 million cells) | The bar: "This file stopped Chuvadi's reader", Details "It needed too much memory" (the engine's 1,536 MB limit). Chuvadi and the other tabs up. |

- First run by mistake from an old `win-x64` ReadyToRun publish (2 Dec, before Excel went to the engine, no engine
  beside it): sec-s1 ended the **app** (Windows' record: ChuvadiReader.Windows.exe, StackOverflowException in
  Chuvadi.Sheets 2.0.4) with no message, and sec01 held about 2 GB in the app. On the next start Chuvadi held sec-s1
  back ("Chuvadi closed while opening this file last time, so it isn't opened again by itself") with Open it anyway,
  as designed. README now names the right folder.
- **Arun's decision (22 Dec), for Foundation:** when the engine is missing on Windows or Linux, show a bar once
  ("Chuvadi's protected reader is missing, so a damaged file could close Chuvadi. Reinstall to fix this.") and carry
  on reading in the app (option B; A was quiet fallback, C was refusing). `CHVD_NO_ENGINE` stays a test switch.
- For later: a 6-million-cell workbook now can't be viewed at all (the whole-workbook load needs more than the
  engine's limit); for Foundation and the Sheets library.

**B. Memory, BUG-25** (`webview2-memory.ps1`; F02, F01 and F06 into Arrange, shelf scrolled):

| | 1 Dec, before D-226 | 22 Dec |
|---|---|---|
| Renderer at the peak | 2,440 MB (3,625 MB private) | **441 MB** |
| WebView2 in all | about 2,900 MB | **1,054 MB** |
| GPU | 150 to 351 MB | 151 to 407 MB |
| Chuvadi | 528 to 644 MB | 290 to 360 MB; for a few seconds while thumbnails are made, up to **1,062 MB**, then back to about 590 MB |

- Passes: the renderer is down about 80 %. For Foundation: the thumbnails are now drawn in the app, which jumps to
  about 1 GB while it makes them and gives it back.

**C. Crash to the next file** (`engine-proof probes`, `PAUSE_MS=2000`, F01-normal-20p.pdf after each crash file):

| | 2 Dec | 22 Dec |
|---|---|---|
| Crash noticed (c08, c09, c23: "Stack overflow.") | 475 to 562 ms | **62 to 81 ms** |
| Crash to the next file's first page | 2,372 to 2,700 ms | **148 to 152 ms** |
| A warm engine, F01 page 1 | | 208 to 295 ms |

- Passes: the replacement engine starts when the crash is noticed (Foundation's build log 73), so the next file opens faster
  than a warm open. The tool stayed up each time.

**D. The fallback copy, D-240** (`test-fallback-copy.ps1`): all 13 checks passed. The fallback copy showed its window
7.4 s after the launch, responded and drew, had its own `s-...` folder, removed it on close; the frozen first copy
carried on with its folder untouched.

Housekeeping: `tools/WindowsProbe/.gitignore` keeps the memory readings (`webview2-memory-*.csv`) out of git.

## 25 Dec — patch 49 taken

- **Patch 49** (Reader main b3edb68 = `platform/foundation-pr49` 8891b783; D-260 W-17: a file that stops the reading or
  writing engines is refused too; AT-55; D-261), merged as **d20e7221**: no conflicts, 17 files, none in the Windows
  host. Arun's PC: build succeeded; shared tests **871: 861 passed, 10 skipped**, 0 failed; setup tests 10 of 10.
  **Windows CI run 51671760925: success** (build and test 4 m 47 s; installers checked on the runner 3 m 28 s).
- Still with Foundation from 22 Dec: the missing-engine bar (Arun's decision B), the 6-million-cell workbook, and the
  app's 1 GB spike while Arrange makes thumbnails.
