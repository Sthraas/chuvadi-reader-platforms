#!/usr/bin/env bash
# Builds the Android test composition (sandbox and CI only — nothing here is shipped as-is):
#   1. a checkout of platform/foundation at FOUNDATION_REF (Core, Ui with the combined hooks, kit)
#   2. + platform/mobile-ui at MOBILEUI_REF, merged in (not committed). The Mobile UI branch is based on
#        an earlier Foundation; the merge brings its phone components, mobile.css and mobile.js.
#   (Mobile UI's hook patches are Foundation's to take into its combined patches; not applied here — coordinator, 9 Nov.)
#   4. + Android's pending proposals (docs/android/proposal/*.patch), PENDING Foundation's combined patch
#   5. + this branch's src/ChuvadiReader.Android
#
#   compose.sh <foundation-checkout (full history)> <mobile-ui-ref> <android-branch-checkout>
set -euo pipefail

READER="$(cd "$1" && pwd)"
MOBILEUI_REF="$2"
ANDROID="$(cd "$3" && pwd)"
G=(git -C "$READER" -c user.name=compose -c user.email=compose@localhost)

# MOBILEUI_REF=none: Foundation alone (when Mobile UI hasn't merged Foundation's latest yet).
if [ "$MOBILEUI_REF" = none ]; then
    echo "Foundation $("${G[@]}" rev-parse --short HEAD) alone (no Mobile UI merge)"
else
    echo "Merge platform/mobile-ui $MOBILEUI_REF into Foundation $("${G[@]}" rev-parse --short HEAD)"
    "${G[@]}" cat-file -e "$MOBILEUI_REF^{commit}" 2>/dev/null || "${G[@]}" fetch -q origin "$MOBILEUI_REF"
    if ! "${G[@]}" merge --no-commit --no-ff "$MOBILEUI_REF" >/dev/null; then
        # MOBILEUI_THEIRS (space-separated paths): conflicts the coordinator has been told of where Mobile UI's side is
        # the right one (a Foundation hook that only receives what Mobile UI's file then uses). Only those files take
        # Mobile UI's side; any other conflict still stops the composition. Never pushed anywhere: Mobile UI merges
        # Foundation themselves, and their resolution replaces this.
        left="$("${G[@]}" diff --name-only --diff-filter=U)"
        for f in ${MOBILEUI_THEIRS:-}; do
            if grep -qxF "$f" <<<"$left"; then
                "${G[@]}" checkout --theirs -- "$f" && "${G[@]}" add -- "$f"
                echo "Conflict in $f: Mobile UI's side taken (MOBILEUI_THEIRS)"
            fi
        done
        # MOBILEUI_RESOLVED (space-separated "path=file" pairs, file relative to this repo): a conflict whose resolution
        # is recorded in full (both sides kept), listed in docs/android/BUILD-LOG.md and told to the coordinator.
        left="$("${G[@]}" diff --name-only --diff-filter=U)"
        for pair in ${MOBILEUI_RESOLVED:-}; do
            f="${pair%%=*}"; r="${pair#*=}"
            if grep -qxF "$f" <<<"$left"; then
                cp "$ANDROID/$r" "$READER/$f" && "${G[@]}" add -- "$f"
                echo "Conflict in $f: recorded resolution $r"
            fi
        done
        left="$("${G[@]}" diff --name-only --diff-filter=U)"
        if [ -n "$left" ]; then
            echo "platform/mobile-ui does not merge cleanly into Foundation"; echo "$left"; exit 1
        fi
    fi
    # MOBILEUI_RESOLVE (space-separated patch files, relative to this repo): the rest of a recorded resolution, where
    # the merge went through but left both sides' copy of one thing (e.g. a Foundation hook placeholder and Mobile
    # UI's real declaration). Listed in docs/android/BUILD-LOG.md; dropped once Mobile UI merges that Foundation.
    for r in ${MOBILEUI_RESOLVE:-}; do
        "${G[@]}" apply "$ANDROID/$r" || { echo "resolution $r does not apply"; exit 1; }
        echo "Resolution applied: $r"
    done
fi

# 4. Android's own pending proposals for Foundation's combined patch (docs/android/proposal/*.patch),
#    so the emulators test them; skipped once Foundation has applied them.
for P in "$ANDROID"/docs/android/proposal/*.patch; do
    [ -e "$P" ] || continue
    if "${G[@]}" apply --check --whitespace=nowarn "$P" 2>/dev/null; then
        echo "Android proposal: $(basename "$P")"
        "${G[@]}" apply --whitespace=nowarn "$P"
    elif "${G[@]}" apply --check --reverse --whitespace=nowarn "$P" 2>/dev/null; then
        echo "Android proposal already in Foundation: $(basename "$P")"
    else
        echo "$(basename "$P") does not apply"; exit 1
    fi
done

echo "Android host"
rm -rf "$READER/src/ChuvadiReader.Android"
mkdir -p "$READER/src/ChuvadiReader.Android"
( cd "$ANDROID/src/ChuvadiReader.Android" && tar --exclude=./bin --exclude=./obj -cf - . ) | tar -xf - -C "$READER/src/ChuvadiReader.Android"

echo "Composed in $READER"
