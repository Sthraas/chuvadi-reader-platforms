#!/usr/bin/env bash
# Every Web UI portal check, one line each, for a patch or the release candidate. Run the preview first (serve.sh,
# with PREVIEW_SAVE_DIR and WEBUI_TEST_DIR set). Usage: run_all.sh <tag> [sweep-baseline-tag]
#   -> "<check>: <tag> problems: N" per check, then the sweep against the baseline if one is given.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; PY="${PY:-/home/claude/pw/bin/python}"; TAG="${1:?tag}"
for c in settings_footer xfoot drop_overlay rails rail_frames signout_card session_roundtrip wt35_settings at50_desk_sheet cmdbar find_typeahead find_selection viewer_select shell_switch at56_pages mark_delete width_office bench_d266; do
  out="$(timeout 900 "$PY" "$HERE/$c.py" "$TAG" 2>&1)"
  last="$(printf '%s\n' "$out" | tail -1)"
  case "$c" in settings_footer) last="$(printf '%s\n' "$out" | grep -c "errors \[\]") of 12 lines without errors";; esac
  echo "$c: $last"
done
"$PY" "$HERE/sweep.py" take "$TAG" | tail -1
[ $# -ge 2 ] && "$PY" "$HERE/sweep.py" compare "$2" "$TAG"
