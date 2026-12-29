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
  "$up/app/src/main/java/$voice/"{VoiceCapture,VoiceCutter,VoiceJoin,VoiceSpeed}.java \
  "$root/tests/java/$voice/"{VoiceCaptureTest,VoiceCutterTest,VoiceTextTest}.java
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceCaptureTest
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceCutterTest
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceTextTest

"$javac" -encoding UTF-8 --release 17 -cp "$out" -d "$out" \
  "$up/app/src/main/java/$voice/"{SpeechCheck,InventedText}.java "$root/tests/java/$voice/SpeechCheckTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.SpeechCheckTest "$root/tests/voice"

"$javac" --release 17 -d "$out" \
  "$up/app/src/main/java/$voice/VoiceHold.java" "$root/tests/java/$voice/VoiceHoldTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceHoldTest

"$javac" --release 17 -d "$out" \
  "$up/app/src/main/java/$voice/VoiceCaptureRun.java" "$root/tests/java/$voice/VoiceCaptureRunTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.voice.VoiceCaptureRunTest

favorites=io/github/sspanak/tt9/ime/favorites
"$javac" --release 17 -d "$out" \
  "$up/app/src/main/java/$favorites/FavoritesRules.java" "$root/tests/java/$favorites/FavoritesRulesTest.java"
timeout 120 "$java" -cp "$out" io.github.sspanak.tt9.ime.favorites.FavoritesRulesTest

python3 "$root/tests/host/favorites-launch-first.py" "$up"
