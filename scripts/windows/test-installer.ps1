# D-222: checks a built Chuvadi setup on a real Windows PC, without a window: install for this user, look at
# everything it made, uninstall the way Windows Settings does, and check what is left. TESTING ONLY.
#
#   .\scripts\windows\test-installer.ps1 -Setup dist\windows\Chuvadi-Reader-Setup-1.0.0-x64.exe
#   .\scripts\windows\test-installer.ps1 -Setup ... -Msix dist\windows\Chuvadi-Reader-1.0.0-x64.msix -Cer dist\windows\Chuvadi-TEST-certificate.cer
#
# On your own PC it never touches your settings: "remove my settings" is tried only with -ThrowawayMachine
# (the release workflow's runner). The page cache (%LocalAppData%\Chuvadi\Reader\WebView2) is cleared by
# uninstall; Chuvadi rebuilds it on the next start. The MSIX check needs an administrator PowerShell (it trusts
# the TEST certificate on this PC, then removes that trust again).
param(
    [Parameter(Mandatory)][string]$Setup,
    [string]$Msix,
    [string]$Cer,
    [switch]$ThrowawayMachine,
    [switch]$Force
)
$ErrorActionPreference = 'Stop'
$failures = [System.Collections.Generic.List[string]]::new()
function Check($ok, $what) {
    if ($ok) { Write-Host "  ok    $what" -ForegroundColor Green } else { Write-Host "  FAIL  $what" -ForegroundColor Red; $failures.Add($what) }
}

$dir = Join-Path $env:LOCALAPPDATA 'Programs\Chuvadi Reader'
$lnk = Join-Path ([Environment]::GetFolderPath('Programs')) 'Chuvadi Reader.lnk'
$uninstallKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\ChuvadiReader'
$types = '.pdf', '.docx', '.xlsx', '.txt', '.md', '.html', '.htm'
$settings = Join-Path $env:APPDATA 'Chuvadi'
$cache = Join-Path $env:LOCALAPPDATA 'Chuvadi\Reader\WebView2'
$docs = Join-Path ([Environment]::GetFolderPath('MyDocuments')) 'Chuvadi Documents'

if ((Test-Path $uninstallKey) -and -not $Force) { throw 'Chuvadi is already installed for you on this PC. Uninstall it first, or pass -Force to test over it.' }

function Run($exe, $arguments) {
    $p = Start-Process -FilePath $exe -ArgumentList $arguments -Wait -PassThru
    $p.ExitCode
}
function Uninstall-Quiet($extra) {
    $cmd = (Get-ItemProperty $uninstallKey).QuietUninstallString
    if ($cmd -notmatch '^"([^"]+)"\s*(.*)$') { throw "Unexpected QuietUninstallString: $cmd" }
    Run $Matches[1] (($Matches[2] + ' ' + $extra).Trim())
}

Write-Host "== Install (just for me, quiet): $Setup"
$code = Run (Resolve-Path $Setup).Path '/quiet'
Check ($code -eq 0) "setup /quiet ended with 0 (got $code)"
Check (Test-Path (Join-Path $dir 'ChuvadiReader.Windows.exe')) 'the app is in %LocalAppData%\Programs\Chuvadi Reader'
Check (Test-Path (Join-Path $dir 'ChuvadiReader.Engine.exe')) 'the PDF engine (D-202) is beside the app'
Check (Test-Path (Join-Path $dir 'Uninstall Chuvadi.exe')) 'the uninstaller is beside it'
Check (Test-Path (Join-Path $dir 'setup-files.txt')) 'the list of installed files is there'
Check (Test-Path $lnk) 'Start menu shortcut'
if (Test-Path $lnk) {
    $target = (New-Object -ComObject WScript.Shell).CreateShortcut($lnk).TargetPath
    Check ($target -eq (Join-Path $dir 'ChuvadiReader.Windows.exe')) "the shortcut opens the app ($target)"
}
$u = Get-ItemProperty $uninstallKey -ErrorAction SilentlyContinue
Check ($u -and $u.DisplayName -eq 'Chuvadi Reader' -and $u.Publisher -eq 'Sthraas Intelligence Pvt Ltd') 'Installed apps lists "Chuvadi Reader" by Sthraas Intelligence Pvt Ltd'
Check ($u -and $u.DisplayVersion) "with its version ($($u.DisplayVersion))"
foreach ($t in $types) {
    $v = Get-ItemProperty "HKCU:\Software\Classes\$t\OpenWithProgids" -Name "Chuvadi.Reader$t" -ErrorAction SilentlyContinue
    Check ($null -ne $v) "Open with offers Chuvadi for $t"
}
Check ((Get-ItemProperty 'HKCU:\Software\RegisteredApplications' -Name 'Chuvadi Reader' -ErrorAction SilentlyContinue) -ne $null) 'Default apps in Settings lists Chuvadi'

Write-Host '== Install again over it (an update)'
$code = Run (Resolve-Path $Setup).Path '/quiet'
Check ($code -eq 0) "second setup /quiet ended with 0 (got $code)"

Write-Host '== Uninstall the way Settings does (quiet), keeping settings'
$keep = Join-Path $settings 'chuvadi-installer-test-keep.txt'
$hadSettings = Test-Path $settings
New-Item -ItemType Directory -Force -Path $settings | Out-Null
Set-Content $keep 'kept'
$docsBefore = if (Test-Path $docs) { (Get-ChildItem $docs -Recurse -File | Measure-Object).Count } else { -1 }
$code = Uninstall-Quiet ''
Check ($code -eq 0) "uninstall ended with 0 (got $code)"
Check (-not (Test-Path (Join-Path $dir 'ChuvadiReader.Windows.exe'))) 'the app is gone'
# The uninstaller's last step (removing itself and the folder) runs a few seconds after it closes.
for ($i = 0; $i -lt 20 -and (Test-Path $dir); $i++) { Start-Sleep -Milliseconds 500 }
Check (-not (Test-Path $dir)) 'the install folder is gone'
Check (-not (Test-Path $lnk)) 'the Start menu shortcut is gone'
Check (-not (Test-Path $uninstallKey)) 'Installed apps no longer lists it'
foreach ($t in $types) {
    $v = Get-ItemProperty "HKCU:\Software\Classes\$t\OpenWithProgids" -Name "Chuvadi.Reader$t" -ErrorAction SilentlyContinue
    Check ($null -eq $v) "Open with no longer offers Chuvadi for $t"
}
Check (-not (Test-Path $cache)) 'the page cache is cleared'
Check (Test-Path $keep) 'your settings are kept (the default)'
$docsAfter = if (Test-Path $docs) { (Get-ChildItem $docs -Recurse -File | Measure-Object).Count } else { -1 }
Check ($docsBefore -eq $docsAfter) 'Chuvadi Documents untouched'
Remove-Item $keep -Force
if (-not $hadSettings -and -not (Get-ChildItem $settings -Force)) { Remove-Item $settings -Force }

if ($ThrowawayMachine) {
    Write-Host '== Install, then uninstall with "remove my settings" (this machine is thrown away afterwards)'
    $code = Run (Resolve-Path $Setup).Path '/quiet'
    Check ($code -eq 0) "setup /quiet ended with 0 (got $code)"
    New-Item -ItemType Directory -Force -Path $settings | Out-Null
    Set-Content (Join-Path $settings 'chuvadi-installer-test.txt') 'remove me'
    $code = Uninstall-Quiet '/removesettings'
    Check ($code -eq 0) "uninstall /removesettings ended with 0 (got $code)"
    Check (-not (Test-Path $settings)) 'settings removed when asked'
}

if ($Msix) {
    Write-Host "== MSIX: $Msix"
    $admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $admin) { Check $false 'the MSIX check needs an administrator PowerShell' }
    else {
        $trusted = $null
        if ($Cer) { $trusted = Import-Certificate -FilePath $Cer -CertStoreLocation Cert:\LocalMachine\TrustedPeople }
        try {
            Add-AppxPackage -Path (Resolve-Path $Msix).Path
            $pkg = Get-AppxPackage -Name 'Sthraas.ChuvadiReader'
            Check ($null -ne $pkg) "the MSIX installs ($($pkg.Version))"
            if ($pkg) {
                Check (Test-Path (Join-Path $pkg.InstallLocation 'ChuvadiReader.Windows.exe')) 'the app is inside it'
                Remove-AppxPackage -Package $pkg.PackageFullName
                Check ($null -eq (Get-AppxPackage -Name 'Sthraas.ChuvadiReader')) 'the MSIX uninstalls'
            }
        }
        finally { if ($trusted) { Remove-Item -Path "Cert:\LocalMachine\TrustedPeople\$($trusted.Thumbprint)" } }
    }
}

Write-Host ''
if ($failures.Count -eq 0) { Write-Host 'All installer checks passed.' -ForegroundColor Green; exit 0 }
Write-Host "$($failures.Count) check(s) failed. Setup's own log: $env:TEMP\Chuvadi-Setup.log" -ForegroundColor Red
exit 1
