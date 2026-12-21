#!/usr/bin/env bash
# The whole browser set against a published portal, in gateway mode as in production (test tooling only).
#
#   run_all.sh <publish folder> <work folder> [engines…]      engines default: chrome firefox webkit chromium
#
# Prints one line per run: "<script>-<engine> pass=N fail=M rc=R"; each run's output is <work>/run-<script>-<engine>.txt.
# Exits 0 only when every run passed. The gateway is started afresh for each group of scripts with that group's
# settings (normal; expiry's short limits; the come-back limits), and each run has a time limit so one hang can't
# stall the rest. Sangam's check needs a Sangam running and is run separately (sangam_signin.py).
set -uo pipefail

publish=${1:?publish folder}
work=${2:?work folder}
shift 2
engines=("$@")
[[ ${#engines[@]} -eq 0 ]] && engines=(chrome firefox webkit chromium)

here=$(cd "$(dirname "$0")" && pwd)
port=5601
base="http://127.0.0.1:$port"
root="$work/data"
log="$work/portal.log"
pdf="$work/sample.pdf"
mkdir -p "$work"
python3 -c "import sys; sys.path.insert(0, '$here'); import pdfs; pdfs.sample_pdf('$pdf')"

failed=0
run() {   # run <name> <engine> <time limit s> <script and arguments…>
    local name=$1 engine=$2 limit=$3; shift 3
    local out="$work/run-$name-$engine.txt"
    (cd "$here" && timeout "$limit" python3 "$@" --browser "$engine") > "$out" 2>&1
    local rc=$?
    local pass fail
    pass=$(grep -c '^PASS' "$out"); fail=$(grep -c '^FAIL' "$out")
    echo "$name-$engine pass=$pass fail=$fail rc=$rc"
    [[ $rc -eq 0 && $fail -eq 0 ]] || failed=1
}
start() { "$here/portal.sh" start "$publish" "$port" "$root" "$log" "$@" || { echo "portal didn't start"; exit 1; }; }

for e in "${engines[@]}"; do
    out="$work/out-$e"; mkdir -p "$out"

    start
    run flows "$e" 900 flows.py "$base" "$pdf" "$out" "$log"
    run page-images "$e" 600 page_images.py "$base" "$out"
    run office-limits "$e" 600 office_limits.py "$base" "$out"
    run reload "$e" 600 reload.py "$base" "$pdf" "$out"
    run leave-guard "$e" 600 leave_guard.py "$base" "$pdf"
    run close-card "$e" 600 close_card.py "$base" "$pdf" "$out"
    run arrange-signout "$e" 600 arrange_signout.py "$base" "$pdf" "$out"
    run encoding-picker "$e" 600 encoding_picker.py "$base" "$out"
    run mark-zoom "$e" 600 mark_zoom.py "$base" "$pdf"
    run phone-back "$e" 600 phone_back.py "$base" "$pdf"
    [[ $e == chromium ]] || {
        run crash "$e" 600 worker_crash.py "$base" "$pdf" "$root" "$log"
        run lost "$e" 600 worker_lost.py "$base" "$root" "$log" --runs 3
    }

    start   # a fresh portal: this engine's first visit is the slow one
    run early-drop "$e" 600 early_drop.py "$base" "$pdf"

    start Portal__IdleTimeout=00:00:40 Portal__ExpiryWarning=00:00:25 Portal__ExpiryCheckInterval=00:00:02
    run expiry "$e" 600 expiry.py "$base" "$pdf" "$out" --data-root "$root"

    start Portal__IdleTimeout=00:00:40 Portal__ExpiryWarning=00:00:10 Portal__ExpiryCheckInterval=00:00:02 \
          Portal__Workers__IdleStop=00:00:05 Portal__Workers__CheckInterval=00:00:02
    run comeback "$e" 600 comeback.py "$base" "$pdf" "$root"
    run gone-browser "$e" 600 gone_browser.py "$base" "$pdf" "$root"
done

start
out="$work/out-load"; mkdir -p "$out"
(cd "$here" && timeout 900 python3 load.py "$base" "$pdf" "$out" 3 --server-dir "$publish") > "$work/run-load.txt" 2>&1
rc=$?; echo "load rc=$rc"; [[ $rc -eq 0 ]] || failed=1
"$here/portal.sh" stop "$port"

bash "$here/check-package.sh" "$publish" > "$work/run-package.txt" 2>&1
rc=$?; echo "package rc=$rc"; [[ $rc -eq 0 ]] || failed=1
exit $failed
