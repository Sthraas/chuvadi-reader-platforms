# NEW-2 / NEW-3: checks that Chuvadi survives a screen being taken away. TESTING ONLY.
#
# Needs a laptop with a second screen plugged in. The script starts Chuvadi, asks you to put it on the second
# screen, then switches Windows to "PC screen only" (the same as unplugging that screen, done by Windows'
# own DisplaySwitch.exe) and checks:
#   - the window came back onto the screen that is left, sized for it,
#   - the page is still drawing (not a blank window),
#   - a file dialog opens on the app's screen (you look and answer y/n).
# If Windows minimises Chuvadi when the screen goes (Windows 11 does by default), the script brings it back the way a
# click on its taskbar button does and then checks. Then it switches back to "Extend" and checks the window again. Your screen settings end as "Extend".
#
#   .\scripts\windows\test-screen-change.ps1
#   .\scripts\windows\test-screen-change.ps1 -Exe <path to ChuvadiReader.Windows.exe>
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
public static class ScreenProbe
{
    [StructLayout(LayoutKind.Sequential)] public struct RECT { public int Left, Top, Right, Bottom; }
    [StructLayout(LayoutKind.Sequential)] public struct MONITORINFO { public int cbSize; public RECT rcMonitor; public RECT rcWork; public int dwFlags; }
    [DllImport("user32.dll")] public static extern IntPtr SetThreadDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr hwnd, out RECT rect);
    [DllImport("user32.dll")] public static extern IntPtr MonitorFromRect(ref RECT rect, int flags);
    [DllImport("user32.dll")] public static extern bool GetMonitorInfo(IntPtr monitor, ref MONITORINFO info);
    [DllImport("user32.dll")] public static extern int GetSystemMetrics(int index);
    [DllImport("user32.dll")] public static extern bool IsZoomed(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr hwnd, int cmd);
    public static int Screens() { return GetSystemMetrics(80); } // SM_CMONITORS
}
'@
# Real pixels, the same numbers Chuvadi sees (this thread per-monitor aware v2; works whatever PowerShell itself is).
[void][ScreenProbe]::SetThreadDpiAwarenessContext([IntPtr](-4))

function Get-Place($hwnd) {
    $r = New-Object ScreenProbe+RECT
    [void][ScreenProbe]::GetWindowRect($hwnd, [ref]$r)
    $mon = [ScreenProbe]::MonitorFromRect([ref]$r, 0) # 0 = none when the window is on no screen
    $info = New-Object ScreenProbe+MONITORINFO
    $info.cbSize = [Runtime.InteropServices.Marshal]::SizeOf($info)
    $onScreen = $mon -ne [IntPtr]::Zero -and [ScreenProbe]::GetMonitorInfo($mon, [ref]$info)
    $share = 0.0
    if ($onScreen) {
        $w = $info.rcWork
        $iw = [Math]::Min($r.Right, $w.Right) - [Math]::Max($r.Left, $w.Left)
        $ih = [Math]::Min($r.Bottom, $w.Bottom) - [Math]::Max($r.Top, $w.Top)
        $area = [double]($r.Right - $r.Left) * ($r.Bottom - $r.Top)
        if ($iw -gt 0 -and $ih -gt 0 -and $area -gt 0) { $share = $iw * $ih / $area }
    }
    [pscustomobject]@{
        Rect = $r; Work = $info.rcWork; OnScreen = $onScreen; Share = $share
        Primary = $onScreen -and (($info.dwFlags -band 1) -eq 1)
        Maximised = [ScreenProbe]::IsZoomed($hwnd)
    }
}

# A blank window is one flat colour; a drawn page has text, tiles and lines. Samples a grid below the title bar.
function Get-Colours($place) {
    $r = $place.Rect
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

function Switch-Display($mode) {
    # Older Windows takes /internal and /extend; newer Windows 11 takes 1 (PC screen only) and 3 (extend).
    $want = if ($mode -eq 'internal') { 1 } else { 2 }
    foreach ($arg in $(if ($mode -eq 'internal') { '/internal', '1' } else { '/extend', '3' })) {
        Start-Process DisplaySwitch.exe -ArgumentList $arg
        for ($i = 0; $i -lt 40; $i++) {
            Start-Sleep -Milliseconds 500
            $n = [ScreenProbe]::Screens()
            if (($want -eq 1 -and $n -eq 1) -or ($want -eq 2 -and $n -ge 2)) { return $true }
        }
    }
    $false
}

$Exe = [IO.Path]::GetFullPath($Exe)
if (-not (Test-Path $Exe)) { throw "Chuvadi isn't built here: $Exe. Build first: dotnet build .\ChuvadiReader.slnx -c Release" }
if (Get-Process ChuvadiReader.Windows -ErrorAction SilentlyContinue) { throw 'Chuvadi is already running. Close it first (this test starts its own).' }
if ([ScreenProbe]::Screens() -lt 2) { throw 'Only one screen is connected. Plug in the second screen (set to Extend) and run again.' }

Write-Host "== Starting Chuvadi: $Exe"
$p = Start-Process -FilePath $Exe -PassThru
for ($i = 0; $i -lt 60 -and $p.MainWindowHandle -eq [IntPtr]::Zero; $i++) { Start-Sleep -Milliseconds 500; $p.Refresh() }
if ($p.MainWindowHandle -eq [IntPtr]::Zero) { throw 'Chuvadi started but showed no window within 30 s.' }
$hwnd = $p.MainWindowHandle
Start-Sleep -Seconds 5

Write-Host ''
Write-Host 'Drag Chuvadi onto the SECOND screen and maximise it there (double-click its title bar).' -ForegroundColor Yellow
Read-Host 'Press Enter when it is maximised on the second screen'
$before = Get-Place $hwnd
Check (-not $before.Primary) 'Chuvadi is on the second screen'
Check ((Get-Colours $before) -gt 4) 'its page is drawing before the change'

Write-Host '== Switching to "PC screen only" (like unplugging the second screen)'
Check (Switch-Display 'internal') 'Windows is down to one screen'
Start-Sleep -Seconds 4
$p.Refresh()
Check (-not $p.HasExited) 'Chuvadi is still running'
Check $p.Responding 'Chuvadi is responding'
if ([ScreenProbe]::IsIconic($hwnd)) {
    # Windows 11 minimises the windows of a screen that goes away (Settings > System > Display > Multiple displays:
    # "Minimize windows when a monitor is disconnected", on by default). Bring it back as a person would, by its
    # taskbar button (the same restore), then check where it came back.
    Write-Host '  note  Windows minimised Chuvadi when the screen went (its own setting); bringing it back like a click on its taskbar button'
    [void][ScreenProbe]::ShowWindow($hwnd, 9) # SW_RESTORE
    Start-Sleep -Seconds 3
}
$after = Get-Place $hwnd
Check ($after.OnScreen -and $after.Share -ge 0.95) ("the window is on the screen that is left ({0:P0} of it)" -f $after.Share)
Check $after.Maximised 'it is still maximised'
$fits = [Math]::Abs($after.Rect.Left - $after.Work.Left) -le 16 -and [Math]::Abs($after.Rect.Right - $after.Work.Right) -le 16 -and
        [Math]::Abs($after.Rect.Top - $after.Work.Top) -le 16 -and [Math]::Abs($after.Rect.Bottom - $after.Work.Bottom) -le 16
Check $fits ('it is sized for that screen (window {0},{1}-{2},{3}; screen {4},{5}-{6},{7})' -f $after.Rect.Left, $after.Rect.Top, $after.Rect.Right, $after.Rect.Bottom, $after.Work.Left, $after.Work.Top, $after.Work.Right, $after.Work.Bottom)
Check ((Get-Colours $after) -gt 4) 'its page is drawing (not a blank window)'

Write-Host ''
Write-Host 'In Chuvadi, click Open (or press Ctrl+O). Look where the file dialog appears, then press Esc to close it.' -ForegroundColor Yellow
$answer = Read-Host 'Did the dialog open on top of Chuvadi, on this screen? (y/n)'
Check ($answer -match '^[yY]') 'the file dialog opened on the app''s screen'

Write-Host '== Switching back to "Extend"'
Check (Switch-Display 'extend') 'Windows has both screens again'
Start-Sleep -Seconds 4
$p.Refresh()
$back = Get-Place $hwnd
Check ($back.OnScreen -and $back.Share -ge 0.95) 'the window is still on a screen'
Check ((Get-Colours $back) -gt 4) 'its page is still drawing'

Write-Host ''
if ($failures.Count -eq 0) { Write-Host 'All screen-change checks passed. You can close Chuvadi.' -ForegroundColor Green; exit 0 }
Write-Host "$($failures.Count) check(s) failed. Leave Chuvadi open and take a screenshot of it." -ForegroundColor Red
exit 1
