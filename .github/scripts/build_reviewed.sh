#!/usr/bin/env bash
# Usage: build_reviewed.sh <fresh-upstream checkout> <new-output-dir> [--verify-only]
# Verification-only applies the patch/theme and runs host tests without Android.
# A full run additionally emits an unsigned APK and provenance for human review.
set -euo pipefail

die() { printf 'build_reviewed.sh: %s\n' "$*" >&2; exit 1; }
[[ $# -ge 2 && $# -le 3 ]] || die 'usage: <fresh-upstream checkout> <new-output-dir> [--verify-only]'
mode="${3:-}"
[[ -z "$mode" || "$mode" == --verify-only ]] || die "unknown option $mode"
root="$(cd "$(dirname "$0")/../.." && pwd)"
up="$(cd "$1" && pwd)"
out="$(realpath -m "$2")"
[[ "$out" != "$up" && "$out/" != "$up/"* && "$out/" != "$root/"* ]] || die 'output must be outside both checkouts'
[[ ! -e "$out" ]] || die 'use a new output path (no existing files will be overwritten)'
pin="$(cat "$root/.github/upstream-commit")"
[[ "$pin" =~ ^[0-9a-f]{40}$ && "$(git -C "$up" rev-parse HEAD)" == "$pin" ]] || die "checkout upstream v65.0 at $pin"
[[ "$(git -C "$up" rev-parse --is-shallow-repository)" == false ]] || die 'upstream full history is required for versioning'
[[ "$(git -C "$up" rev-parse 'refs/tags/v65.0^{commit}')" == "$pin" ]] || die 'upstream v65.0 tag does not match the reviewed commit'
[[ -z "$(git -C "$up" status --porcelain --untracked-files=all)" ]] || die 'upstream checkout is dirty'
if [[ -z "$mode" ]]; then
  [[ -z "$(git -C "$root" status --porcelain --untracked-files=all)" ]] || die 'build from a clean, reviewed recipe commit'
  sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
  [[ -n "$sdk" && -d "$sdk" ]] || die 'set ANDROID_HOME to the Android SDK'
  sdk="$(cd "$sdk" && pwd)"
  [[ -d "$sdk/ndk/28.2.13676358" && -d "$sdk/cmake/3.22.1" ]] || die 'install NDK 28.2.13676358 and CMake 3.22.1 first'
fi
recipe="$(git -C "$root" rev-parse HEAD)"
mkdir -p -- "$out"
# Never pass release credentials, project signing configuration, or AI credentials to upstream Gradle.
unset AI_API_KEY PUTER_AUTH_TOKEN KEYSTORE_BASE64 KEYSTORE_PASSWORD KEY_ALIAS KEY_PASSWORD OSS_UPLOAD_TOKEN GH_TOKEN GITHUB_TOKEN
export UPSTREAM_REF=v65.0
cd "$up"
bash "$root/.github/scripts/apply_patch.sh" "$up" "$root" 2>&1 | tee "$out/patch.log"
[[ -z "$(git diff --name-only --diff-filter=U)" ]] || die 'patch contains unresolved conflicts'
commit_build_input() {
  git -c user.name='TT9 reviewed build' -c user.email='tt9-build@users.noreply.github.com' \
    -c commit.gpgsign=false -c core.hooksPath=/dev/null commit -q -m "$1"
}
git add -A
commit_build_input 'Apply reviewed Shomer patch'
bash "$root/.github/scripts/apply_theme.sh" 2>&1 | tee "$out/theme.log"
git add -A
commit_build_input 'Apply reviewed Shomer theme'
bash "$root/.github/scripts/run_tests.sh" "$up" 2>&1 | tee "$out/host-tests.log"
if [[ "$mode" == --verify-only ]]; then
  echo 'Patch, theme and host tests verified. No APK built.'
  exit 0
fi

# Upstream is a fresh worktree; request clean packaging with no Gradle build cache.
./gradlew --no-daemon --no-build-cache --console=plain clean generateDocs validateLanguages \
  buildDefinition buildDictionaryDownloads copyDownloadsToAssets assembleFullRelease 2>&1 | tee "$out/build.log"
shopt -s nullglob
apks=(app/build/outputs/apk/full/release/*.apk)
[[ "${#apks[@]}" == 1 ]] || die 'expected exactly one Full release APK'
mapfile -t signers < <(find "$sdk/build-tools" -mindepth 2 -maxdepth 2 -type f -name apksigner | sort -V)
[[ "${#signers[@]}" -gt 0 && -x "${signers[-1]}" ]] || die 'install an SDK Build Tools apksigner'
if verification="$("${signers[-1]}" verify "${apks[0]}" 2>&1)"; then
  die 'APK is already signed; refuse to stage it'
fi
# An arbitrary verifier failure (e.g. a corrupt ZIP or a failed JVM) is not evidence of an unsigned APK.
unzip -tq "${apks[0]}" >/dev/null || die 'APK ZIP integrity check failed'
grep -q 'Missing META-INF/MANIFEST.MF' <<<"$verification" || die "APK signature status is not unequivocally unsigned: $verification"
python3 - "${apks[0]}" <<'PY_UNSIGNED'
import re
import sys
import zipfile

with open(sys.argv[1], "rb") as raw, zipfile.ZipFile(raw) as apk:
    names = set(apk.namelist())
    if not {"AndroidManifest.xml", "classes.dex", "lib/armeabi-v7a/libwhistle.so"}.issubset(names):
        sys.exit("APK lacks the manifest, application code, or Flip 2 ARMv7 voice library")
    if any(re.fullmatch(r"META-INF/[^/]+\.(SF|RSA|DSA|EC)", n, flags=re.I) for n in names):
        sys.exit("APK contains JAR signature files")
    if apk.start_dir >= 16:
        raw.seek(apk.start_dir - 16)
        if raw.read(16) == b"APK Sig Block 42":
            sys.exit("APK contains a signing block")
PY_UNSIGNED
aapt2="$(dirname "${signers[-1]}")/aapt2"
[[ -x "$aapt2" ]] || die 'install SDK Build Tools aapt2'
badging="$("$aapt2" dump badging "${apks[0]}")"
grep -q "^package: name='com.shomer.keyboard'" <<<"$badging" || die 'APK package is not com.shomer.keyboard'
pending="$out/artifact.pending"
mkdir -- "$pending"
cp -- "${apks[0]}" "$pending/shomer-keyboard-v65.0-full-unsigned.apk"
cp -- "$out/host-tests.log" "$pending/HOST-TESTS.txt"
{
  printf 'Upstream: %s (v65.0)\nRecipe: %s\nPrepared tree: %s\nAPK: unsigned; not approved for release\n' \
    "$pin" "$recipe" "$(git rev-parse HEAD^{tree})"
  printf 'Patch SHA-256: %s\n' "$(sha256sum "$root/patch/futo.patch" | cut -d' ' -f1)"
} > "$pending/BUILD-PROVENANCE.txt"
(cd "$pending" && sha256sum *.apk HOST-TESTS.txt BUILD-PROVENANCE.txt > SHA256SUMS)
mv -- "$pending" "$out/artifact"
echo "Unsigned review artifact staged in $out/artifact"
