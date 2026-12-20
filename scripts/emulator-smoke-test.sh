#!/usr/bin/env bash
set -Eeuo pipefail

APK="$(find upstream/app/build/outputs/apk/stable/debug -maxdepth 1 -name '*.apk' -print -quit)"
if [[ -z "$APK" ]]; then
  echo "::error::Build APK not found."
  find upstream/app/build/outputs/apk -maxdepth 5 -type f -print || true
  exit 1
fi

echo "Waiting for Android emulator..."
adb wait-for-device
for attempt in $(seq 1 30); do
  BOOTED="$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' || true)"
  [[ "$BOOTED" == "1" ]] && break
  sleep 1
done
if [[ "${BOOTED:-}" != "1" ]]; then
  echo "::error::Android emulator did not finish booting."
  adb devices -l
  exit 1
fi

echo "Installing $APK"
installed=false
for attempt in 1 2 3; do
  if adb install -r "$APK"; then
    installed=true
    break
  fi
  echo "Install attempt $attempt failed; reconnecting ADB..."
  adb kill-server || true
  adb start-server
  adb wait-for-device
  sleep 2
done
if [[ "$installed" != "true" ]]; then
  echo "::error::NexCam APK could not be installed."
  adb devices -l
  exit 1
fi

adb shell pm grant com.nexcam.camera android.permission.CAMERA || true
adb shell pm grant com.nexcam.camera android.permission.RECORD_AUDIO || true
adb shell am force-stop com.nexcam.camera || true
echo "Launching NexCam..."
adb shell monkey -p com.nexcam.camera -c android.intent.category.LAUNCHER 1
sleep 5

if ! adb shell pidof com.nexcam.camera >/dev/null 2>&1; then
  echo "::error::NexCam did not remain running after 5 seconds."
  adb shell dumpsys activity activities || true
  adb logcat -d -v time
  exit 1
fi

if adb logcat -d -v brief | grep -A 12 "FATAL EXCEPTION" | grep -q "com.nexcam.camera"; then
  echo "::error::NexCam crashed during emulator launch."
  adb logcat -d -v time
  exit 1
fi

echo "TESTED BY EMULATOR: install PASS; launch PASS; process alive after 5 seconds on Android API 35."
