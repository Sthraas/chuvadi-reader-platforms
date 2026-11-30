# TESTING ONLY. BUG-25: records the memory of Chuvadi's WebView2 processes every 2 seconds while you work.
# Start Chuvadi first, run this, do the steps, then press Ctrl+C. It writes a CSV next to this script and
# prints the peak of each process type. Nothing in Chuvadi is changed.
param([int]$Seconds = 2, [string]$Exe = 'ChuvadiReader.Windows.exe')

$csv = Join-Path $PSScriptRoot ("webview2-memory-{0:yyyyMMdd-HHmmss}.csv" -f (Get-Date))
"time,app_MB,browser_MB,renderer_MB,gpu_MB,utility_MB,other_MB,renderer_private_MB,webview2_total_MB" | Set-Content $csv
$peak = @{}
Write-Host "Recording to $csv  (Ctrl+C to stop)"
try {
    while ($true) {
        $app = Get-CimInstance Win32_Process -Filter "Name='$Exe'" | Select-Object -First 1
        if (-not $app) { Write-Host "Chuvadi is not running."; Start-Sleep $Seconds; continue }
        $wv = Get-CimInstance Win32_Process -Filter "Name='msedgewebview2.exe'" |
              Where-Object { $_.CommandLine -match [regex]::Escape("--webview-exe-name=$Exe") }
        $sum = @{ browser = 0; renderer = 0; 'gpu-process' = 0; utility = 0; other = 0 }
        $rendererPrivate = 0
        foreach ($p in $wv) {
            $type = if ($p.CommandLine -match '--type=([\w-]+)') { $Matches[1] } else { 'browser' }
            if (-not $sum.ContainsKey($type)) { $type = 'other' }
            $sum[$type] += $p.WorkingSetSize / 1MB
            if ($type -eq 'renderer') { $rendererPrivate += $p.PrivatePageCount / 1MB }
        }
        $appMB = $app.WorkingSetSize / 1MB
        $total = ($sum.Values | Measure-Object -Sum).Sum
        $row = [ordered]@{ app = $appMB; browser = $sum.browser; renderer = $sum.renderer; gpu = $sum.'gpu-process'; utility = $sum.utility; other = $sum.other; rendererPrivate = $rendererPrivate; total = $total }
        foreach ($k in $row.Keys) { if (-not $peak.ContainsKey($k) -or $row[$k] -gt $peak[$k]) { $peak[$k] = $row[$k] } }
        $line = "{0:HH:mm:ss},{1:F0},{2:F0},{3:F0},{4:F0},{5:F0},{6:F0},{7:F0},{8:F0}" -f (Get-Date), $row.app, $row.browser, $row.renderer, $row.gpu, $row.utility, $row.other, $row.rendererPrivate, $row.total
        Add-Content $csv $line
        Write-Host ("{0:HH:mm:ss}  app {1,6:N0} MB   WebView2 {2,6:N0} MB  (renderer {3,6:N0}, gpu {4,5:N0}, browser {5,5:N0})" -f (Get-Date), $row.app, $total, $row.renderer, $row.gpu, $row.browser)
        Start-Sleep $Seconds
    }
}
finally {
    Write-Host ""
    Write-Host "Peaks (MB):"
    foreach ($k in 'app', 'renderer', 'rendererPrivate', 'gpu', 'browser', 'utility', 'other', 'total') { if ($peak.ContainsKey($k)) { Write-Host ("  {0,-16} {1,8:N0}" -f $k, $peak[$k]) } }
    Write-Host "CSV: $csv"
}
