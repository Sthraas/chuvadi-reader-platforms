# D-222: builds Chuvadi Reader's Windows installers from this repo, on Windows.
#
#   Chuvadi-Reader-Setup-<version>-x64.exe   our own C# setup (src/ChuvadiReader.Setup), self-contained .NET inside
#   Chuvadi-Reader-<version>-x64.msix        Microsoft's MakeAppx and SignTool (Windows SDK)
#   Chuvadi-Reader-<version>-x64.zip         the same app files, for people who want no installer
#   SHA256SUMS.txt
#
# Signing: -Thumbprint picks a certificate in your store. Without it, the TEST certificate is made or reused
# (new-test-certificate.ps1). Real installers go out only with the OV certificate (Phase 2), with -TimestampUrl.
#
#   .\scripts\windows\build-installers.ps1 -Version 1.0.0
#   .\scripts\windows\build-installers.ps1 -Version 1.0.0 -NuGetConfig ci\nuget.config      # as the release workflow
param(
    [Parameter(Mandatory)][string]$Version,
    [string]$Thumbprint,
    [string]$TimestampUrl,
    [string]$NuGetConfig = 'nuget.config',
    [string]$OutDir = 'dist\windows',
    [string]$Runtime = 'win-x64'
)
$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
Set-Location $repo
$nugetConfig = (Resolve-Path $NuGetConfig).Path

if ($Version -notmatch '^(\d+)\.(\d+)\.(\d+)(-[0-9A-Za-z.-]+)?$') { throw "Version must look like 1.0.0 or 1.0.0-rc.1, not '$Version'." }
$msixVersion = "$($Matches[1]).$($Matches[2]).$($Matches[3]).0"
$arch = $Runtime.Split('-')[1]
$out = Join-Path $repo $OutDir
$work = Join-Path $out 'work'
if (Test-Path $work) { Remove-Item $work -Recurse -Force }
New-Item -ItemType Directory -Force -Path $out, $work | Out-Null

function Step($text) { Write-Host ''; Write-Host "== $text" -ForegroundColor Cyan }

function Find-SdkTool($name) {
    $kits = "${env:ProgramFiles(x86)}\Windows Kits\10\bin"
    $tool = Get-ChildItem $kits -Recurse -Filter $name -ErrorAction SilentlyContinue |
            Where-Object { $_.DirectoryName -match '\\x64$' } |
            Sort-Object { [version]($_.DirectoryName -replace '.*\\bin\\([\d.]+)\\x64$', '$1') } -Descending |
            Select-Object -First 1
    if (-not $tool) { throw "$name was not found. Install the Windows SDK (it comes with Visual Studio's 'Desktop development' or on its own)." }
    $tool.FullName
}
$signtool = Find-SdkTool 'signtool.exe'
$makeappx = Find-SdkTool 'makeappx.exe'

Step 'Signing certificate'
if (-not $Thumbprint) { $Thumbprint = (& (Join-Path $PSScriptRoot 'new-test-certificate.ps1') -CerPath (Join-Path $out 'Chuvadi-TEST-certificate.cer') | Select-Object -Last 1) }
$cert = Get-ChildItem Cert:\CurrentUser\My, Cert:\LocalMachine\My | Where-Object Thumbprint -eq $Thumbprint | Select-Object -First 1
if (-not $cert) { throw "No certificate with thumbprint $Thumbprint in your store." }
$publisher = $cert.Subject
$isTest = $publisher -match '\(TEST\)'
Write-Host "Signing as: $publisher$(if ($isTest) { '   <- TEST certificate: for testing only' })"

function Sign($files) {
    $signArgs = @('sign', '/fd', 'SHA256', '/sha1', $Thumbprint, '/d', 'Chuvadi Reader')
    if ($TimestampUrl) { $signArgs += @('/tr', $TimestampUrl, '/td', 'SHA256') }
    & $signtool @signArgs @files
    if ($LASTEXITCODE -ne 0) { throw "signtool failed ($LASTEXITCODE)." }
}

Step "Publishing the app ($Version, $Runtime, self-contained)"
$app = Join-Path $work 'app'
dotnet publish src\ChuvadiReader.Windows\ChuvadiReader.Windows.csproj -c Release -r $Runtime --self-contained true `
    -p:Version=$Version "-p:RestoreConfigFile=$nugetConfig" -o $app
if ($LASTEXITCODE -ne 0) { throw 'publish of the app failed' }

Step 'Publishing the uninstaller (setup without the app inside)'
$uninst = Join-Path $work 'uninstaller'
dotnet publish src\ChuvadiReader.Setup\ChuvadiReader.Setup.csproj -c Release -r $Runtime -p:Version=$Version "-p:RestoreConfigFile=$nugetConfig" -o $uninst
if ($LASTEXITCODE -ne 0) { throw 'publish of the uninstaller failed' }
Copy-Item (Join-Path $uninst 'ChuvadiReader.Setup.exe') (Join-Path $app 'Uninstall Chuvadi.exe')

Step 'Signing our own programs (Microsoft''s files keep Microsoft''s signatures)'
Sign @((Join-Path $app 'ChuvadiReader.Windows.exe'), (Join-Path $app 'Uninstall Chuvadi.exe'))

Step 'Packing the app files'
Add-Type -AssemblyName System.IO.Compression.FileSystem
$payload = Join-Path $work 'payload.zip'
[IO.Compression.ZipFile]::CreateFromDirectory($app, $payload, [IO.Compression.CompressionLevel]::Optimal, $false)
$zip = Join-Path $out "Chuvadi-Reader-$Version-$arch.zip"
Copy-Item $payload $zip -Force

Step 'Publishing setup with the app inside'
$setupOut = Join-Path $work 'setup'
# The zip is an input of the build, so this compile carries this build's files (checked below).
dotnet publish src\ChuvadiReader.Setup\ChuvadiReader.Setup.csproj -c Release -r $Runtime -p:Version=$Version "-p:RestoreConfigFile=$nugetConfig" `
    "-p:SetupPayload=$payload" -o $setupOut
if ($LASTEXITCODE -ne 0) { throw 'publish of setup failed' }
$setup = Join-Path $out "Chuvadi-Reader-Setup-$Version-$arch.exe"
if ((Get-Item (Join-Path $setupOut 'ChuvadiReader.Setup.exe')).Length -lt (Get-Item $payload).Length) { throw 'Setup came out smaller than the app files: the app is not inside it.' }
Copy-Item (Join-Path $setupOut 'ChuvadiReader.Setup.exe') $setup -Force
Sign @($setup)

Step "Making the MSIX ($msixVersion)"
$stage = Join-Path $work 'msix'
Copy-Item $app $stage -Recurse
Remove-Item (Join-Path $stage 'Uninstall Chuvadi.exe')      # Windows uninstalls an MSIX itself
Copy-Item packaging\msix\Assets (Join-Path $stage 'Assets') -Recurse
$manifest = (Get-Content packaging\msix\AppxManifest.template.xml -Raw) `
    -replace '\{VERSION\}', $msixVersion -replace '\{PUBLISHER\}', [Security.SecurityElement]::Escape($publisher)
$manifest = $manifest -replace 'ProcessorArchitecture="x64"', "ProcessorArchitecture=""$arch"""
Set-Content (Join-Path $stage 'AppxManifest.xml') $manifest -Encoding UTF8
$msix = Join-Path $out "Chuvadi-Reader-$Version-$arch.msix"
# MakeAppx names every file it packs; its output is shown only when it fails.
$packLog = & $makeappx pack /d $stage /p $msix /o 2>&1
if ($LASTEXITCODE -ne 0) { $packLog | Write-Host; throw "makeappx failed ($LASTEXITCODE)." }
Write-Host ("Packed {0} files into {1}" -f (Get-ChildItem $stage -Recurse -File).Count, (Split-Path $msix -Leaf))
Sign @($msix)

Step 'Checksums'
$sums = Get-ChildItem $out -File | Where-Object { $_.Extension -in '.exe', '.msix', '.zip' } |
        ForEach-Object { "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name }
Set-Content (Join-Path $out 'SHA256SUMS.txt') $sums -Encoding ASCII

Remove-Item $work -Recurse -Force
Step 'Done'
Get-ChildItem $out -File | Format-Table Name, @{ n = 'MB'; e = { [math]::Round($_.Length / 1MB, 1) } } -AutoSize | Out-String | Write-Host
if ($isTest) { Write-Host 'These are TEST-signed: for testing only, not for people to download.' -ForegroundColor Yellow }
