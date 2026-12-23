#!/usr/bin/env bash
set -euo pipefail
trap 'echo "android-e2e.sh: line $LINENO failed: $BASH_COMMAND" >&2' ERR

# Fresh, account-free Android 11 image with an ARM native bridge. Never use a physical phone.
image='system-images;android-30;google_apis;x86_64'
sdkmanager 'emulator' "$image"
echo no | avdmanager create avd --name shomer-e2e --package "$image" --device pixel_2 --force
# Runner disks vary (4-7 GB free) and the emulator needs about 7.4 GB for its default
# data partition; drop preinstalled toolchains this job never uses.
sudo rm -rf /usr/share/dotnet /opt/ghc /usr/local/.ghcup /usr/local/share/boost "$AGENT_TOOLSDIRECTORY/CodeQL"; df -h /
test -c /dev/kvm
sudo chgrp "$(id -gn)" /dev/kvm
sudo chmod g+rw /dev/kvm

export ANDROID_SERIAL=emulator-5554
emulator -avd shomer-e2e -port 5554 -accel on -no-window -no-audio -no-boot-anim \
  -gpu swiftshader_indirect -memory 2048 -no-snapshot -wipe-data >"$RUNNER_TEMP/emulator.log" 2>&1 &
emulator_pid=$!
diagnostics() {
  status=$?
  trap - EXIT
  if [[ $status != 0 ]]; then
    tail -n 100 "$RUNNER_TEMP/emulator.log" >&2 || true
    timeout 10s adb logcat -d -t 200 AndroidRuntime:E '*:S' >&2 || true
  fi
  kill "$emulator_pid" 2>/dev/null || true
  exit "$status"
}
trap diagnostics EXIT

timeout 180s adb wait-for-device
for ((try=0; try<120; try++)); do
  if [[ $(adb shell getprop sys.boot_completed | tr -d '\r') == 1 ]]; then
    break
  fi
  sleep 2
done
[[ $(adb shell getprop sys.boot_completed | tr -d '\r') == 1 ]]
[[ $(adb shell getprop ro.build.version.sdk | tr -d '\r') == 30 ]]
adb shell input keyevent KEYCODE_WAKEUP
adb shell wm dismiss-keyguard
for setting in window_animation_scale transition_animation_scale animator_duration_scale; do
  adb shell settings put global "$setting" 0
done

adb shell svc data disable
adb shell svc wifi disable
adb shell wm density 160

bridge=$(adb shell getprop ro.dalvik.vm.native.bridge | tr -d '\r')
abis=$(adb shell getprop ro.product.cpu.abilist32 | tr -d '\r')
if [[ -z "$bridge" || "$bridge" == 0 || ",$abis," != *,armeabi-v7a,* ]]; then
  echo "Android 11 image did not expose ARMv7 translation; an x86 build is not an equivalent test." >&2
  exit 1
fi
shopt -s nullglob
apks=("$RUNNER_TEMP"/tt9/app/build/outputs/apk/full/debug/*.apk)
(( ${#apks[@]} == 1 ))
unzip -Z1 "${apks[0]}" | grep -Fx 'lib/armeabi-v7a/libwhistle.so' >/dev/null
for text in NOTICE.txt FUTO_LICENSE.md LICENSE.txt; do
  unzip -Z1 "${apks[0]}" | grep -Fx "assets/licenses/$text"
done
# A throwaway key made for this run only: it signs the test keyboard and the test app that must share its signature.
test_key="$RUNNER_TEMP/throwaway.jks"
keytool -genkeypair -keystore "$test_key" -storepass android -keypass android -alias test \
  -dname CN=throwaway -keyalg RSA -validity 30
"$ANDROID_HOME/build-tools/35.0.0/apksigner" sign --ks "$test_key" --ks-pass pass:android "${apks[0]}"
adb install --abi armeabi-v7a "${apks[0]}"
python3 tools/ci/android_smoke.py
bash tools/ci/fixtures/build.sh "$RUNNER_TEMP/fixtures" "$test_key"
python3 tools/ci/dictation_and_favorites.py "$RUNNER_TEMP/fixtures" shots
