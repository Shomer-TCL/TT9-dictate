#!/usr/bin/env bash
# Prepare exact emulator-only APK set after reviewed upstream host checks and the one shared Full debug build.
set -euo pipefail
shopt -s nullglob
apks=("$RUNNER_TEMP"/tt9/app/build/outputs/apk/full/debug/*.apk)
(( ${#apks[@]} == 1 ))
out="$RUNNER_TEMP/shared-keyboard-apks"
test ! -e "$out"
mkdir "$out"
tmp=$(mktemp -d "$RUNNER_TEMP/tt9-fixture.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
tools="$ANDROID_HOME/build-tools/35.0.0"
unzip -Z1 "${apks[0]}" | grep -Fx 'lib/armeabi-v7a/libwhistle.so' >/dev/null
for text in NOTICE.txt FUTO_LICENSE.md LICENSE.txt; do
  unzip -Z1 "${apks[0]}" | grep -Fx "assets/licenses/$text"
done
keytool -genkeypair -keystore "$tmp/throwaway.jks" -storepass android -keypass android -alias test \
  -dname CN=throwaway -keyalg RSA -validity 30
"$tools/apksigner" sign --ks "$tmp/throwaway.jks" --ks-pass pass:android --out "$out/keyboard.apk" "${apks[0]}"
bash tools/ci/fixtures/build.sh "$tmp/fixtures" "$tmp/throwaway.jks"
for role in same other tag; do cp "$tmp/fixtures/$role.apk" "$out/$role.apk"; done
for apk in keyboard same other tag; do "$tools/apksigner" verify "$out/$apk.apk"; done
cert() { "$tools/apksigner" verify --print-certs "$1" | sed -n 's/.*certificate SHA-256 digest: //p'; }
keyboard=$(cert "$out/keyboard.apk")
test -n "$keyboard"
test "$(cert "$out/same.apk")" = "$keyboard"
test "$(cert "$out/tag.apk")" = "$keyboard"
other=$(cert "$out/other.apk")
test -n "$other" && test "$other" != "$keyboard"
printf '%s\n' "$GITHUB_SHA" > "$out/recipe.txt"
cat .github/upstream-commit > "$out/upstream.txt"
(cd "$out" && sha256sum keyboard.apk same.apk other.apk tag.apk recipe.txt upstream.txt > SHA256SUMS)
# No keystore or temporary signing files are ever included in the artifact.
