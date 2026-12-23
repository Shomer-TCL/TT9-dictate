#!/usr/bin/env bash
# Applies the FUTO/Whisper patch onto a checked-out upstream tt9 tree.
# Usage: apply_patch.sh <upstream-dir> <this-repo-dir>
#
# Reject conflicts without changing sources; only the reviewed upstream base is supported.
set -euo pipefail

UP="${1:?Usage: apply_patch.sh <upstream-dir> <this-repo-dir>}"
ME="$(cd "${2:?Usage: apply_patch.sh <upstream-dir> <this-repo-dir>}" && pwd)"
PATCH="$ME/patch/futo.patch"
MANIFEST="app/src/main/AndroidManifest.xml"
PINNED_SHA="$(cat "$ME/.github/upstream-commit")"

cd "$UP"
[[ "$PINNED_SHA" =~ ^[0-9a-f]{40}$ ]]
[[ "$(git rev-parse HEAD)" == "$PINNED_SHA" ]] || {
  echo "Upstream HEAD is not the reviewed commit $PINNED_SHA" >&2; exit 1;
}
[[ -z "$(git status --porcelain --untracked-files=all)" ]] || {
  echo "Start from a clean upstream checkout." >&2; exit 1;
}

# Neither fuzzy merge results nor partially applied conflicts enter the build.
git apply --check --index "$PATCH"
git apply --index "$PATCH"

# 2. Binary files the patch can't carry as text: the certificate, and the Whistle speech model.
#    Whistle (Cactus Compute, Apache-2.0) is downloaded rather than stored in this repo, and its
#    SHA-256 is checked, so a changed or corrupted download fails the build instead of shipping.
#    The ".not.tflite" suffix keeps Android from compressing it inside the APK.
WHISTLE_URL="https://huggingface.co/Cactus-Compute/whistle/resolve/d3ea19e/whistle.cact?download=true"
WHISTLE_SHA256="b6e02f048568ac5d01a2042556c658061e699acbc0aa2a1439f52f3d461dffeb"
WHISTLE_FILE="app/src/main/ml/whistle.cact.not.tflite"

mkdir -p app/src/main/ml app/src/main/res/raw
cp "$ME/patch/binaries/cert.der" app/src/main/res/raw/

# The notices and license texts travel inside every APK (src/main/ml is an assets folder) and show in Settings > Licenses.
mkdir -p app/src/main/ml/licenses
cp "$ME/NOTICE" app/src/main/ml/licenses/NOTICE.txt
cp "$ME/FUTO_LICENSE.md" app/src/main/ml/licenses/FUTO_LICENSE.md
cp "$ME/LICENSE" app/src/main/ml/licenses/LICENSE.txt

curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$WHISTLE_FILE.part" "$WHISTLE_URL" \
  || { echo "::error::Could not download the Whistle model from $WHISTLE_URL"; rm -f "$WHISTLE_FILE.part"; exit 1; }
if ! echo "$WHISTLE_SHA256  $WHISTLE_FILE.part" | sha256sum -c --status -; then
  echo "::error::Whistle model checksum mismatch (got $(sha256sum "$WHISTLE_FILE.part" | cut -d' ' -f1))"
  rm -f "$WHISTLE_FILE.part"
  exit 1
fi
mv "$WHISTLE_FILE.part" "$WHISTLE_FILE"
echo "Whistle model downloaded and verified ($(stat -c %s "$WHISTLE_FILE") bytes)"

# 3. Manifest: add only the permissions. The versionCode stays upstream's (the original commit hardcoded
#    versionCode 59, which breaks upgrades); the versionName is set in step 6.
python3 - "$MANIFEST" <<'PY'
import re, sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
add = [
 ('android.permission.INTERNET',
  '\t<uses-permission android:name="android.permission.INTERNET"/> <!-- allows downloading the Whisper models picked in Settings -->'),
 ('android.permission.BLUETOOTH"',
  '\t<uses-permission android:name="android.permission.BLUETOOTH" android:maxSdkVersion="30" /> <!-- Bluetooth headset voice input on Android < 12 -->'),
 ('android.permission.BLUETOOTH_CONNECT',
  '\t<uses-permission android:name="android.permission.BLUETOOTH_CONNECT" /> <!-- Bluetooth headset voice input on Android >= 12 -->'),
]
m = re.search(r'^.*android\.permission\.RECORD_AUDIO.*\n', s, re.M)
if not m:
    sys.exit("RECORD_AUDIO anchor not found in manifest; edit apply_patch.sh")
block = "".join(line + "\n" for key, line in add if key not in s)
if block:
    open(p, "w", encoding="utf-8").write(s[:m.end()] + block + s[m.end():])
PY
git add "$MANIFEST"

# 4. Application ID. The patch sets applicationId to com.shomer.keyboard (the Java package stays io.github.sspanak.tt9) and
#    points the existing settings links at it. A link that upstream adds later would still name the old package and
#    silently open nothing, so rewrite those too. The reviewed build stages these changes together with the patch.
OLD_ID="io.github.sspanak.tt9"
NEW_ID="com.shomer.keyboard"
mapfile -t stale < <(grep -rl "android:targetPackage=\"$OLD_ID\"" app/src --include='*.xml' || true)
if [ "${#stale[@]}" -gt 0 ]; then
  sed -i "s|android:targetPackage=\"$OLD_ID\"|android:targetPackage=\"$NEW_ID\"|g" "${stale[@]}"
  echo "Pointed ${#stale[@]} settings file(s) at $NEW_ID: ${stale[*]}"
fi

# 5. Shomer: two changes on top of JMTDI's build, nothing else.
#    a) Default keypad layout = "Suggestion list only" (tray) on devices with hardware keys
#       (same edit as shomer-rom commit 37f19b26, SettingsUI.java). Touchscreen-only devices keep the numpad.
#    b) Only English, Hebrew and Yiddish: delete every other language definition, dictionary and ngram file
#       (validate-languages needs definitions and dictionaries to match). Yiddish has no ngram file upstream.
#    Safe to run twice.
python3 - <<'PY2'
import re, sys
p = "app/src/main/java/io/github/sspanak/tt9/preferences/settings/SettingsUI.java"
s = open(p, encoding="utf-8").read()
new = "DEFAULT_LAYOUT = DeviceInfo.noKeyboard(context) ? DEFAULT_LARGE_LAYOUT : LAYOUT_TRAY;"
if new not in s:
    pat = re.compile(r"if \(DeviceInfo\.noKeyboard\(context\)\) \{\s*DEFAULT_LAYOUT = DEFAULT_LARGE_LAYOUT;\s*\}.*?else \{\s*DEFAULT_LAYOUT = LAYOUT_TRAY;\s*\}", re.S)
    s, n = pat.subn(new, s, count=1)
    if n != 1:
        sys.exit("DEFAULT_LAYOUT block not found in SettingsUI.java; edit apply_patch.sh step 5a")
    open(p, "w", encoding="utf-8").write(s)
    print("Default layout set to tray (Suggestion list only)")
PY2
git add app/src/main/java/io/github/sspanak/tt9/preferences/settings/SettingsUI.java

KEEP_RE='^(English\.yml|Hebrew\.yml|Yiddish\.yml|en-utf8\.csv|he-utf8\.csv|ji-utf8\.csv|en-ngrams\.zip|he-ngrams\.zip)$'
for d in app/languages/definitions app/languages/dictionaries app/languages/ngrams; do
  for f in "$d"/*; do
    [ -e "$f" ] || continue
    basename "$f" | grep -Eq "$KEEP_RE" || git rm -q -f -- "$f" 2>/dev/null || rm -f -- "$f"
  done
done
for f in English.yml Hebrew.yml Yiddish.yml; do
  [ -f "app/languages/definitions/$f" ] || { echo "::error::language definition $f missing"; exit 1; }
done
echo "Languages trimmed to: $(ls app/languages/definitions | tr '\n' ' ')"

# 6. Shomer version name 0.1.2. Upstream builds the name from its git tags; this pins it,
#    so versionName, the About text and the APK file name all say 0.1.2. The versionCode is upstream's commit count
#    (the word database's schema version and its migrations use it) plus one for each Shomer release after 0.1.1 (1673).
python3 - <<'PY3'
import sys
p = "app/version-tools.gradle"
s = open(p, encoding="utf-8").read()
old = 'return "$versionTagsCount.$commitsSinceLastTag$betaString"'
new = 'return "0.1.2"'
if new not in s:
    if s.count(old) != 1:
        sys.exit("version name line not found in app/version-tools.gradle; edit apply_patch.sh step 6")
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
    print("versionName pinned to 0.1.2")
s = open(p, encoding="utf-8").read()
old = "return Integer.valueOf(commitsCount)\n"
new = "return Integer.valueOf(commitsCount) + 1 // Shomer releases after 0.1.1\n"
if new not in s:
    if s.count(old) != 1:
        sys.exit("version code line not found in app/version-tools.gradle; edit apply_patch.sh step 6")
    open(p, "w", encoding="utf-8").write(s.replace(old, new))
PY3
git add app/version-tools.gradle

# F11 and raw TCL key handling are part of the reviewed patch, not generated here.
echo "apply_patch.sh: done"
