#!/bin/bash
# Android sketch: runs the instrumented tour on one emulator per API level, light and dark, one emulator at a time.
# Output: build/screens/<api>/<mode>/NN-name.png and manifest.jsonl   (matches variants[].dir in the config)
# Env: TOUR_AVD_NEW, TOUR_AVD_OLD (AVD names), TOUR_PKG (app id), TOUR_CLASS (test class)
set -uo pipefail
cd "$(dirname "$0")/.."   # adjust to the project root
: "${TOUR_PKG:?}" "${TOUR_CLASS:?}" "${TOUR_AVD_NEW:?}" "${TOUR_AVD_OLD:?}"
for target in new old; do
  avd_var="TOUR_AVD_${target^^}"; avd="${!avd_var}"
  emulator -avd "$avd" -no-snapshot-save -no-audio -no-window >/dev/null 2>&1 &
  adb wait-for-device
  until [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = "1" ]; do sleep 2; done
  ./gradlew :app:installDebug :app:installDebugAndroidTest >/dev/null || exit 1
  for mode in light dark; do
    out="build/screens/$target/$mode"; rm -rf "$out"; mkdir -p "$out"
    adb shell cmd uimode night $([ "$mode" = dark ] && echo yes || echo no)
    adb shell rm -rf /sdcard/Download/tour
    adb shell am instrument -w -e class "$TOUR_CLASS" -e screenTourDir /sdcard/Download/tour \
      "$TOUR_PKG.test/androidx.test.runner.AndroidJUnitRunner" > "build/screens/$target-$mode.log" 2>&1
    adb pull /sdcard/Download/tour/. "$out" >/dev/null
    echo "$target $mode: $(ls "$out"/*.png 2>/dev/null | wc -l | tr -d ' ') screenshots, $(grep -c 'TOUR SKIP' "build/screens/$target-$mode.log") skipped"
  done
  adb shell cmd uimode night no
  adb emu kill   # one emulator at a time
done
