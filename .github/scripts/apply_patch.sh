#!/usr/bin/env bash
# Applies the FUTO/Whisper patch onto a checked-out upstream tt9 tree.
# Usage: apply_patch.sh <upstream-dir> <this-repo-dir>
#
# Leaves conflict markers in the working tree if git can't merge cleanly;
# the caller (build_loop.sh) decides what to do about them. Does not commit.
set -euo pipefail

UP="$1"
ME="$2"
PATCH="$ME/patch/futo.patch"
MANIFEST="app/src/main/AndroidManifest.xml"

cd "$UP"

# 1. Text changes (3-way, so upstream drift becomes conflict markers, not hard failures).
if ! git apply --3way --index "$PATCH"; then
  if [ -z "$(git diff --name-only --diff-filter=U)" ]; then
    echo "::error::futo.patch failed to apply and left no conflicts to resolve"
    exit 1
  fi
  echo "::warning::futo.patch applied with conflicts:"
  git diff --name-only --diff-filter=U
fi

# 2. Binary files the patch can't carry as text: the certificate, and the Whistle speech model.
#    Whistle (Cactus Compute, Apache-2.0) is downloaded rather than stored in this repo, and its
#    SHA-256 is checked, so a changed or corrupted download fails the build instead of shipping.
#    The ".not.tflite" suffix keeps Android from compressing it inside the APK.
WHISTLE_URL="${WHISTLE_URL:-https://huggingface.co/Cactus-Compute/whistle/resolve/d3ea19e/whistle.cact?download=true}"
WHISTLE_SHA256="${WHISTLE_SHA256:-b6e02f048568ac5d01a2042556c658061e699acbc0aa2a1439f52f3d461dffeb}"
WHISTLE_FILE="app/src/main/ml/whistle.cact.not.tflite"

mkdir -p app/src/main/ml app/src/main/res/raw
cp "$ME/patch/binaries/cert.der" app/src/main/res/raw/

curl -fsSL --retry 4 --retry-delay 5 --retry-all-errors -o "$WHISTLE_FILE.part" "$WHISTLE_URL" \
  || { echo "::error::Could not download the Whistle model from $WHISTLE_URL"; rm -f "$WHISTLE_FILE.part"; exit 1; }
if ! echo "$WHISTLE_SHA256  $WHISTLE_FILE.part" | sha256sum -c --status -; then
  echo "::error::Whistle model checksum mismatch (got $(sha256sum "$WHISTLE_FILE.part" | cut -d' ' -f1))"
  rm -f "$WHISTLE_FILE.part"
  exit 1
fi
mv "$WHISTLE_FILE.part" "$WHISTLE_FILE"
echo "Whistle model downloaded and verified ($(stat -c %s "$WHISTLE_FILE") bytes)"

# 3. Manifest: add only the permissions. Version numbers stay upstream's
#    (the original commit hardcoded versionCode 59, which breaks upgrades).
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
#    silently open nothing, so rewrite those too. Safe to run twice. The files are not staged on purpose: one that is
#    still in conflict must stay visible to the conflict resolver, and build_loop.sh stages everything afterwards.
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

# 6. Shomer: hold F11 = built-in (FUTO Whisper/Whistle) dictation; releasing the key stops it and inserts the text.
#    The phone's ROM maps the Favorites button (scan 138) to F11; the TCL-only FAVORITE_CONTACTS keycode (292) is
#    caught too, in case a firmware ever passes it to apps. Start on key-down (not long-press: the model needs time to
#    load), stop on key-up before debouncing, key repeats ignored. If the key is released while the model is still
#    loading, recording is stopped the moment it starts. Uses the same path as Voice input (hold * then 3):
#    VoiceHandler.toggleVoiceInput()/stopVoiceInput() -> VoiceInputOps.listen()/stop(). Marker: ShomerFavDictation.
#    Safe to run twice.
python3 - <<'PY6'
import re, sys
MARK = "ShomerFavDictation"
base = "app/src/main/java/io/github/sspanak/tt9/ime/"

def sub1(s, pat, repl, what):
    s2, n = re.subn(pat, repl, s, count=1, flags=re.S)
    if n != 1:
        sys.exit(what + " not found; edit apply_patch.sh step 6")
    return s2

# a) KeyPadHandler: catch the key
p = base + "KeyPadHandler.java"
s = open(p, encoding="utf-8").read()
if MARK not in s:
    s = sub1(s,
        r"(public boolean onKeyDown\(int keyCode, KeyEvent event\) \{.*?if \(shouldBeOff\(\)\) \{\s*return false;\s*\}\n)",
        lambda m: m.group(1) +
        "\n\t\t// " + MARK + ": hold the key to dictate with the built-in voice model, release to stop and insert\n"
        "\t\tif (isShomerFavDictationKey(keyCode)) {\n"
        "\t\t\tif (event.getRepeatCount() == 0) {\n"
        "\t\t\t\tgetFinalContext().startHoldDictation();\n"
        "\t\t\t}\n"
        "\t\t\treturn true;\n"
        "\t\t}\n",
        "onKeyDown shouldBeOff() check in KeyPadHandler.java")
    s = sub1(s,
        r"(public boolean onKeyUp\(int keyCode, KeyEvent event\) \{\n)",
        lambda m: m.group(1) +
        "\t\t// " + MARK + ": checked before debouncing, so the release can never be swallowed and leave the mic on\n"
        "\t\tif (isShomerFavDictationKey(keyCode)) {\n"
        "\t\t\tgetFinalContext().stopHoldDictation();\n"
        "\t\t\treturn !shouldBeOff();\n"
        "\t\t}\n\n",
        "onKeyUp() in KeyPadHandler.java")
    s = sub1(s,
        r"(\n\tprivate boolean handleHotkey\()",
        lambda m:
        "\n\t// " + MARK + ": F11 (the ROM maps the Favorites button to it) and the TCL-only FAVORITE_CONTACTS (292)\n"
        "\tprivate static boolean isShomerFavDictationKey(int keyCode) {\n"
        "\t\treturn keyCode == KeyEvent.KEYCODE_F11 || keyCode == 292;\n"
        "\t}\n\n" + m.group(1),
        "handleHotkey() in KeyPadHandler.java")
    open(p, "w", encoding="utf-8").write(s)
    print("KeyPadHandler: hold F11 / 292 = dictation")

# b) VoiceHandler: start/stop for the held key
p = base + "VoiceHandler.java"
s = open(p, encoding="utf-8").read()
if MARK not in s:
    s = sub1(s,
        r"(@NonNull private String beforeSpeech = \"\";\n)",
        lambda m: m.group(1) +
        "\t// " + MARK + ": dictation started by holding a key; the key was released before recording started\n"
        "\tprivate boolean holdDictationActive = false;\n"
        "\tprivate boolean holdDictationStopPending = false;\n",
        "beforeSpeech field in VoiceHandler.java")
    s = sub1(s,
        r"(\n\tpublic void stopVoiceInput\(\) \{)",
        lambda m:
        "\n\t// " + MARK + ": key down. Same path as \"Voice input\" (hold * then 3), i.e. the built-in model.\n"
        "\tpublic void startHoldDictation() {\n"
        "\t\tif (voiceInputOps.isListening()) {\n"
        "\t\t\tstopVoiceInput(); // already dictating (e.g. from the command palette): the key just stops it\n"
        "\t\t\treturn;\n"
        "\t\t}\n\n"
        "\t\tholdDictationActive = true;\n"
        "\t\tholdDictationStopPending = false;\n"
        "\t\ttoggleVoiceInput();\n"
        "\t}\n\n\n"
        "\t// " + MARK + ": key up. Stops, transcribes and inserts; if the model is still loading, stops once recording starts.\n"
        "\tpublic void stopHoldDictation() {\n"
        "\t\tif (!holdDictationActive) {\n"
        "\t\t\treturn;\n"
        "\t\t}\n\n"
        "\t\tholdDictationActive = false;\n"
        "\t\tif (voiceInputOps.isListening()) {\n"
        "\t\t\tstopVoiceInput();\n"
        "\t\t} else {\n"
        "\t\t\tholdDictationStopPending = true;\n"
        "\t\t}\n"
        "\t}\n\n" + m.group(1),
        "stopVoiceInput() in VoiceHandler.java")
    s = sub1(s,
        r"(private void onVoiceInputStarted\(\) \{\n)",
        lambda m: m.group(1) +
        "\t\tif (holdDictationStopPending) { // " + MARK + ": the key was released while the model was loading\n"
        "\t\t\tholdDictationStopPending = false;\n"
        "\t\t\tstopVoiceInput();\n"
        "\t\t\treturn;\n"
        "\t\t}\n\n",
        "onVoiceInputStarted() in VoiceHandler.java")
    s = sub1(s,
        r"(private void onVoiceInputStopped\(String text\) \{\n)",
        lambda m: m.group(1) +
        "\t\tholdDictationActive = false; // " + MARK + "\n"
        "\t\tholdDictationStopPending = false;\n",
        "onVoiceInputStopped() in VoiceHandler.java")
    s = sub1(s,
        r"(private void onVoiceInputError\(VoiceInputError error\) \{\n)",
        lambda m: m.group(1) +
        "\t\tholdDictationActive = false; // " + MARK + "\n"
        "\t\tholdDictationStopPending = false;\n",
        "onVoiceInputError() in VoiceHandler.java")
    open(p, "w", encoding="utf-8").write(s)
    print("VoiceHandler: startHoldDictation() / stopHoldDictation()")
PY6
git add app/src/main/java/io/github/sspanak/tt9/ime/KeyPadHandler.java app/src/main/java/io/github/sspanak/tt9/ime/VoiceHandler.java

echo "apply_patch.sh: done"
