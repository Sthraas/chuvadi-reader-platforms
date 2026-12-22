# Chuvadi Reader for Windows

WPF + BlazorWebView (WebView2), .NET 10. The host is `src/ChuvadiReader.Windows`; the shared app is Core and Ui.
Our own setup is `src/ChuvadiReader.Setup` (D-222). What was done and when: `BUILD-LOG.md`.

## Build, test, run

From the repo folder (Arun's: `C:\Users\aruns\Documents\ChuvadiReader\chuvadi-reader-platforms`):

```powershell
New-Item -ItemType Directory -Force .\localpackages | Out-Null
Copy-Item .\ci\packages\*.nupkg .\localpackages\ -Force
dotnet build .\ChuvadiReader.slnx -c Release
dotnet test .\ChuvadiReader.Platforms.slnx -c Release
dotnet test .\tests\ChuvadiReader.Setup.Tests -c Release
dotnet run --project .\src\ChuvadiReader.Windows -c Release
```

Run Chuvadi from a normal (not administrator) window: Windows blocks drag and drop from Explorer into a program
started as administrator.

The build puts Chuvadi and its engine (`ChuvadiReader.Engine.exe`) in
`src\ChuvadiReader.Windows\bin\Release\net10.0-windows10.0.19041.0`. A `win-x64` folder under it, if there is one,
is an old ReadyToRun publish (`dotnet publish -r win-x64`), not this build: don't test from it.

## Package (TEST-signed until the OV certificate, Phase 2)

Needs the Windows SDK (SignTool and MakeAppx).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\build-installers.ps1 -Version 1.0.0
```

Makes, in `dist\windows` (kept out of git): `Chuvadi-Reader-Setup-1.0.0-x64.exe`, `Chuvadi-Reader-1.0.0-x64.msix`,
`Chuvadi-Reader-1.0.0-x64.zip`, `SHA256SUMS.txt` and `Chuvadi-TEST-certificate.cer`. Without `-Thumbprint` it makes or
reuses a TEST certificate in your own certificate store.

## Install and uninstall

- **Setup:** "Just for me" (`%LocalAppData%\Programs\Chuvadi Reader`, no administrator) or "For everyone"
  (`Program Files`, asks for administrator). Offers Chuvadi in Open with for .pdf .docx .xlsx .txt .md .html .htm,
  never as the default. If Chuvadi is open it asks you to close it.
- **Uninstall:** Settings > Apps > Installed apps > Chuvadi Reader. It asks "Also remove my Chuvadi settings"
  (unticked: kept). The page cache is always cleared. Documents are never touched.
- **Scripts:** `/quiet`, `/allusers` (administrator), `/noopenwith`; uninstall `/uninstall [/allusers] [/quiet]
  [/removesettings]`. Setup's log: `%TEMP%\Chuvadi-Setup.log`.
- **MSIX:** trust the TEST certificate first (administrator: `Import-Certificate -FilePath
  .\dist\windows\Chuvadi-TEST-certificate.cer -CertStoreLocation Cert:\LocalMachine\TrustedPeople`), then open the .msix.

## Checking the installers

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\test-installer.ps1 -Setup .\dist\windows\Chuvadi-Reader-Setup-1.0.0-x64.exe
```

Installs quietly for you, updates over it, uninstalls the way Settings does and checks every step; it never removes
your settings on your own PC. Add `-Msix … -Cer …` in an administrator window for the MSIX.

## Checking a screen change (NEW-2, NEW-3)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\test-screen-change.ps1
```

Needs a second screen plugged in (Extend), and is run in a normal (not administrator) window. Starts the built Chuvadi, asks you to maximise it on the second screen,
switches Windows to "PC screen only" (like unplugging) with Windows' own `DisplaySwitch.exe`, and checks the window
came back onto the screen left, sized for it and still drawing; you confirm a file dialog opens on the app's screen.
It ends by switching back to Extend.

## Checking the fallback copy (D-240, NEW-1)

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\windows\test-fallback-copy.ps1
```

Starts the built Chuvadi, freezes it for a moment (Windows' own suspend, as Resource Monitor's "Suspend process"),
launches Chuvadi again and checks that this fallback copy draws its window, responds and has a WebView2 folder of
its own; closes it and checks the folder is removed; then un-freezes the first copy (always) and checks it carries on.

## CI

`.github/workflows/windows.yml` on every push to `platform/windows` (docs-only pushes run nothing): build with zero
warnings and tests, then installers built and checked on the runner. `release.yml` on a `v*` tag makes a draft
release (untried until code signing).

## Memory recording (BUG-25)

Start Chuvadi, then in a second PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\WindowsProbe\webview2-memory.ps1
```

Ctrl+C prints the peaks (in Windows PowerShell 5.1 it can stop before printing them; the lines on screen and the
CSV have them). The CSV beside the script is a reading from your PC; git ignores it.
