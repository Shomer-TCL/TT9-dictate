#!/usr/bin/env bash
# Compile the real host-compatible voice code out of a patched upstream checkout.
set -euo pipefail
root="$(cd "$(dirname "$0")/../.." && pwd)"
up="$(cd "${1:?Usage: run_tests.sh <patched-upstream-dir>}" && pwd)"
pkg=io/github/sspanak/tt9/ml
src="$up/app/src/main/java/$pkg"
tests="$root/tests/java/$pkg"
out="$(mktemp -d)"
trap 'rm -rf -- "$out"' EXIT
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
javac="${JAVA_HOME:+$JAVA_HOME/bin/}javac"
"$javac" --add-modules jdk.httpserver --release 17 -d "$out" \
  "$src/ModelData.java" "$src/WhisperModels.java" "$src/VoiceModelChooser.java" \
  "$src/ModelFetcher.java" "$src/ModelDownloads.java" "$tests/ModelLogicTests.java"
timeout 120 "$java" --add-modules jdk.httpserver -cp "$out" io.github.sspanak.tt9.ml.ModelLogicTests

voice=io/github/sspanak/tt9/ime/voice
"$javac" --release 17 -d "$out" \
  "$up/app/src/main/java/$voice/VoiceCapture.java" "$root/tests/java/$voice/VoiceCaptureTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceCaptureTest

"$javac" --release 17 -d "$out" \
  "$up/app/src/main/java/$voice/VoiceHold.java" "$root/tests/java/$voice/VoiceHoldTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceHoldTest

"$javac" --release 17 -d "$out" \
  "$up/app/src/main/java/$voice/VoiceCaptureRun.java" "$root/tests/java/$voice/VoiceCaptureRunTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceCaptureRunTest
