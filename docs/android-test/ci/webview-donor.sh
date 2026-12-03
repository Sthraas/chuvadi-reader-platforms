#!/usr/bin/env bash
# On a booted API 36 emulator: pull its Android System WebView (and Trichrome library, if split)
# so the API 35 emulators can be updated to a WebView >= 128, as real Android 15 devices are through
# Play (D-105). Test tooling only.   webview-donor.sh <out-dir>
set -uo pipefail
OUT="$1"; mkdir -p "$OUT"
adb root >/dev/null 2>&1; sleep 2; adb wait-for-device
# R24i: right after adb restarts as root, shell commands came back empty and nothing was pulled. Wait until the
# shell answers and the package manager knows the WebView.
for _ in $(seq 1 60); do
  if [ -n "$(adb shell id 2>/dev/null | tr -d '\r')" ] && [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = "1" ] \
     && adb shell pm path com.google.android.webview 2>/dev/null | grep -q package:; then break; fi
  sleep 3
done
# R26: a pull reached 74 % and then adb said "error: closed" (the connection dropped). Pull with retries.
pull() {
  for _ in 1 2 3 4 5; do
    adb wait-for-device; rm -f "$2"
    if adb pull "$1" "$2" && [ -s "$2" ]; then return 0; fi
    sleep 4
  done
  rm -f "$2"; return 1
}
adb shell dumpsys webviewupdate > "$OUT/webviewupdate-36.txt"
for p in com.google.android.trichromelibrary com.google.android.webview; do
  i=0
  for path in $(adb shell pm path "$p" 2>/dev/null | sed 's/package://' | tr -d '\r'); do
    pull "$path" "$OUT/$p-$i.apk" && i=$((i+1))
  done
done
# Trichrome library is a static shared library (pm hides it): find its .apk on disk.
i=0
adb shell id > "$OUT/id.txt"
adb shell 'find / -name "*.apk" 2>/dev/null' | tr -d '\r' | grep -i -E "trichrome|webview" | tee "$OUT/apks-found.txt"
for path in $(grep -i trichrome "$OUT/apks-found.txt"); do
  pull "$path" "$OUT/com.google.android.trichromelibrary-$i.apk" && i=$((i+1))
done
adb shell pm list libraries > "$OUT/libraries-36.txt"
# Packages, for the record.
adb shell pm list packages -f --show-versioncode | grep -i -E "webview|trichrome" > "$OUT/packages-36.txt"
ls -la "$OUT"
ls "$OUT"/*.apk >/dev/null 2>&1 || { echo "no WebView .apk pulled"; exit 1; }
