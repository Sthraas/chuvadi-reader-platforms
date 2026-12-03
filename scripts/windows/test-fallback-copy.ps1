# D-240 (NEW-1, Windows side): checks the fallback copy. TESTING ONLY.
#
# When Chuvadi is already running but doesn't answer (busy or frozen), a new launch opens its own window: the
# "fallback copy". Before D-240 it shared the running copy's WebView2 folder, joined that copy's browser and could
# hang without ever drawing. This script makes that situation on purpose and checks the fix:
#   1. starts Chuvadi, minimises it and FREEZES it for a moment (Windows' own suspend, the same as Resource
#      Monitor's "Suspend process"), so it cannot answer;
#   2. launches Chuvadi again: the fallback copy. Checks it opens a window that draws and responds, and that it has
#      its own WebView2 folder (s-...);
#   3. closes the fallback copy and checks its folder is removed;
#   4. un-freezes the first copy (always, even if a check fails) and checks it carries on with its folder intact.
#
#   .\scripts\windows\test-fallback-copy.ps1
param(
    [string]$Exe = (Join-Path $PSScriptRoot '..\..\src\ChuvadiReader.Windows\bin\Release\net10.0-windows10.0.19041.0\ChuvadiReader.Windows.exe')
)
$ErrorActionPreference = 'Stop'
$failures = [System.Collections.Generic.List[string]]::new()
function Check($ok, $what) {
    if ($ok) { Write-Host "  ok    $what" -ForegroundColor Green } else { Write-Host "  FAIL  $what" -ForegroundColor Red; $failures.Add($what) }
}

Add-Type -AssemblyName System.Drawing
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class FallbackProbe
{
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hwnd, int cmd);
    [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr hwnd);
    [DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr process);
    [DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr process);
}
'@
[void][FallbackProbe]::SetThreadDpiAwarenessContext([IntPtr](-4))

# A blank window is one flat colour; a drawn page has text, tiles and lines.
function Get-Colours($hwnd) {
    $r = New-Object FallbackProbe+RECT
    [void][FallbackProbe]::GetWindowRect($hwnd, [ref]$r)
    $w = $r.Right - $r.Left; $h = $r.Bottom - $r.Top
    if ($w -lt 200 -or $h -lt 200) { return 0 }
    $bmp = New-Object System.Drawing.Bitmap $w, $h
    $g = [System.Drawing.Graphics]::FromImage($bmp)
    try {
        $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bmp.Size)
        $seen = @{}
        for ($y = 80; $y -lt $h - 10; $y += [int](($h - 90) / 30)) {
            for ($x = 10; $x -lt $w - 10; $x += [int](($w - 20) / 40)) { $seen[$bmp.GetPixel($x, $y).ToArgb()] = 1 }
        }
        $seen.Count
    } finally { $g.Dispose(); $bmp.Dispose() }
}

function Wait-Window($proc, $seconds) {
    for ($i = 0; $i -lt $seconds * 2 -and $proc.MainWindowHandle -eq [IntPtr]::Zero -and -not $proc.HasExited; $i++) {
        Start-Sleep -Milliseconds 500; $proc.Refresh()
    }
    $proc.MainWindowHandle
}

$Exe = [IO.Path]::GetFullPath($Exe)
$root = Join-Path $env:LOCALAPPDATA 'Chuvadi\Reader\WebView2'
if (-not (Test-Path $Exe)) { throw "Chuvadi isn't built here: $Exe. Build first: dotnet build .\ChuvadiReader.slnx -c Release" }
if (Get-Process ChuvadiReader.Windows -ErrorAction SilentlyContinue) { throw 'Chuvadi is already running. Close it first (this test starts its own).' }

Write-Host "== Starting the first copy: $Exe"
$first = Start-Process -FilePath $Exe -PassThru
if ((Wait-Window $first 30) -eq [IntPtr]::Zero) { throw 'The first copy showed no window within 30 s.' }
Start-Sleep -Seconds 6
$firstFolders = @(Get-ChildItem $root -Directory -Filter 'v-*' | Select-Object -ExpandProperty FullName)
Check ($firstFolders.Count -ge 1) 'the first copy has its WebView2 folder (v-...)'
[void][FallbackProbe]::ShowWindow($first.MainWindowHandle, 6) # SW_MINIMIZE: so it can't cover the second window
Start-Sleep -Seconds 1

$second = $null
$suspended = $false
try {
    Write-Host '== Freezing the first copy (like Resource Monitor > Suspend process)'
    $suspended = ([FallbackProbe]::NtSuspendProcess($first.Handle) -eq 0)
    Check $suspended 'the first copy is frozen'

    Write-Host '== Launching Chuvadi again (it cannot hand over, so it opens its own window: the fallback copy)'
    $launched = Get-Date
    Start-Process -FilePath $Exe | Out-Null
    for ($i = 0; $i -lt 40 -and -not $second; $i++) {
        Start-Sleep -Milliseconds 500
        $second = Get-Process ChuvadiReader.Windows -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $first.Id } | Select-Object -First 1
    }
    Check ($null -ne $second) 'a fallback copy started'
    if ($second) {
        $hwnd = Wait-Window $second 40
        Check ($hwnd -ne [IntPtr]::Zero) ('it shows a window ({0:N1} s after the launch)' -f ((Get-Date) - $launched).TotalSeconds)
        Start-Sleep -Seconds 8
        $second.Refresh()
        Check (-not $second.HasExited) 'it is still running'
        Check $second.Responding 'it is responding (not "Not Responding")'
        if ($hwnd -ne [IntPtr]::Zero) {
            [void][FallbackProbe]::SetForegroundWindow($hwnd)
            Start-Sleep -Seconds 1
            Check ((Get-Colours $hwnd) -gt 4) 'its page is drawing (not a blank window)'
        }
        $own = @(Get-ChildItem $root -Directory -Filter "s-$($second.Id)-*" -ErrorAction SilentlyContinue)
        Check ($own.Count -eq 1) 'it has its own WebView2 folder (s-...), apart from the first copy''s'

        Write-Host '== Closing the fallback copy'
        [void]$second.CloseMainWindow()
        if (-not $second.WaitForExit(20000)) { Write-Host '  (it did not close in 20 s; stopping it)'; $second.Kill() }
        Start-Sleep -Seconds 4
        $left = @($own | Where-Object { Test-Path $_.FullName })
        Check ($left.Count -eq 0) 'its own WebView2 folder was removed when it closed'
    }
}
finally {
    if ($suspended) {
        [void][FallbackProbe]::NtResumeProcess($first.Handle)
        Write-Host '== The first copy is un-frozen'
    }
}

Start-Sleep -Seconds 3
$first.Refresh()
Check (-not $first.HasExited) 'the first copy is still running'
Check $first.Responding 'the first copy is responding'
Check (@($firstFolders | Where-Object { Test-Path $_ }).Count -eq $firstFolders.Count) 'the first copy''s WebView2 folder is untouched'
[void][FallbackProbe]::ShowWindow($first.MainWindowHandle, 9) # SW_RESTORE
Write-Host ''
if ($failures.Count -eq 0) { Write-Host 'All fallback-copy checks passed. You can close Chuvadi.' -ForegroundColor Green; exit 0 }
Write-Host "$($failures.Count) check(s) failed. Leave Chuvadi open and take a screenshot." -ForegroundColor Red
exit 1
