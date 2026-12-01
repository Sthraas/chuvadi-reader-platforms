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
