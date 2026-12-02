#!/usr/bin/env bash
# D-202, engine step 1, for the installed package (test-only, never shipped). Launches the installed app on a PDF
# under Xvfb and checks: the app starts its engine from its own folder, as its child, with the heap cap in its
# environment; a killed engine leaves the app running; and when the app is killed the engine goes with it
# (PR_SET_PDEATHSIG).
#
#   tools/linux/engine-installed-test.sh <installed-lib-dir> <pdf> <out-dir>
set -euo pipefail
lib="${1:?installed lib dir, e.g. /usr/lib/chuvadi-reader}"
pdf="${2:?a PDF}"
out="${3:?output dir}"
mkdir -p "$out"
export XDG_RUNTIME_DIR="$(mktemp -d)"; chmod 700 "$XDG_RUNTIME_DIR"
export HOME="$(mktemp -d)" DISPLAY=:96 GTK_A11Y=none
Xvfb :96 -screen 0 1600x1000x24 >"$out/xvfb.log" 2>&1 & xvfb=$!
bus_info="$(dbus-daemon --session --fork --print-address=1 --print-pid=1)"
export DBUS_SESSION_BUS_ADDRESS="$(sed -n 1p <<<"$bus_info")"; bus="$(sed -n 2p <<<"$bus_info")"
app=""
cleanup() { [ -n "$app" ] && kill -9 "$app" 2>/dev/null || true; kill "$xvfb" "$bus" 2>/dev/null || true; }
trap cleanup EXIT
sleep 1
engine_of() { pgrep -f "^$lib/ChuvadiReader.Engine" | head -1 || true; }
fail() { echo "FAIL: $*"; exit 1; }

"$lib/chuvadi-reader" "$pdf" >"$out/app.log" 2>&1 & app=$!
for _ in $(seq 1 60); do e="$(engine_of)"; [ -n "$e" ] && break; sleep 0.5; done
[ -n "${e:-}" ] || fail "no engine started from $lib within 30 s"
[ "$(awk '{print $4}' /proc/"$e"/stat)" = "$app" ] || fail "the engine ($e) is not the app's ($app) child"
tr '\0' '\n' </proc/"$e"/environ | grep -q '^DOTNET_GCHeapHardLimit=' || fail "the engine has no heap cap"
cap="$(tr '\0' '\n' </proc/"$e"/environ | sed -n 's/^DOTNET_GCHeapHardLimit=//p')"
echo "engine $e started from $lib, child of the app $app, heap cap 0x$cap"

kill -9 "$e"; sleep 3
kill -0 "$app" 2>/dev/null || fail "the app ended when its engine was killed"
for _ in $(seq 1 20); do e2="$(engine_of)"; [ -n "$e2" ] && [ "$e2" != "$e" ] && break; sleep 0.5; done
echo "engine killed: the app is still running; engine now ${e2:-none (started again when next needed)}"

e="$(engine_of)"
kill -9 "$app"; wait "$app" 2>/dev/null || true; app=""
sleep 2
if [ -n "$e" ] && kill -0 "$e" 2>/dev/null; then fail "the engine ($e) outlived the app"; fi
[ -z "$(engine_of)" ] || fail "an engine is still running after the app was killed"
echo "app killed: no engine left running"
echo "PASS engine (installed)"
