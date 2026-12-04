#!/bin/bash
# Runs the screen tour on a newer and an older simulator, in light and dark, one simulator at a time.
# Output: build/screens/<os>/<mode>/NN-name.png and manifest.jsonl.
# Configure with env vars (never commit device ids):
#   TOUR_PROJECT   the .xcodeproj (or TOUR_WORKSPACE for a workspace)
#   TOUR_SCHEME    the scheme that builds the UI-test target
#   TOUR_TEST      "<UITestTarget>/<TourClass>"   (add "/testMethod" to re-run one method)
#   TOUR_SIM_NEW   simulator id of the newest OS     TOUR_SIM_OLD   simulator id of the minimum OS
# Usage: screen-tour.sh [new|old ...]   (default: both)
set -uo pipefail
cd "$(dirname "$0")/.."   # adjust: this must end up in the project root
root="$PWD"
: "${TOUR_SCHEME:?set TOUR_SCHEME}" "${TOUR_TEST:?set TOUR_TEST}" "${TOUR_SIM_NEW:?}" "${TOUR_SIM_OLD:?}"
if [ -n "${TOUR_WORKSPACE:-}" ]; then proj=(-workspace "$TOUR_WORKSPACE"); else proj=(-project "${TOUR_PROJECT:?set TOUR_PROJECT}"); fi
targets=("$@"); [ ${#targets[@]} -eq 0 ] && targets=(new old)
failed=0
for target in "${targets[@]}"; do
  case "$target" in new) sim="$TOUR_SIM_NEW" ;; old) sim="$TOUR_SIM_OLD" ;; *) echo "unknown target $target" >&2; exit 1 ;; esac
  xcrun simctl boot "$sim" 2>/dev/null
  xcrun simctl bootstatus "$sim" >/dev/null
  for mode in light dark; do
    out="$root/build/screens/$target/$mode"
    rm -rf "$out"; mkdir -p "$out"
    xcrun simctl ui "$sim" appearance "$mode"
    echo "==> $target $mode -> build/screens/$target/$mode"
    log="$root/build/screens/$target-$mode.log"
    TEST_RUNNER_SCREEN_TOUR_DIR="$out" xcodebuild test "${proj[@]}" -scheme "$TOUR_SCHEME" \
      -destination "id=$sim" -derivedDataPath build/DerivedData CODE_SIGNING_ALLOWED=NO \
      -only-testing:"$TOUR_TEST" >"$log" 2>&1 || { failed=1; echo "   test run failed, see $log"; }
    echo "   $(ls "$out"/*.png 2>/dev/null | wc -l | tr -d ' ') screenshots, $(grep -c 'TOUR SKIP' "$log") skipped"
  done
  xcrun simctl ui "$sim" appearance light
  xcrun simctl shutdown "$sim"   # one simulator at a time
done
exit $failed
