#!/usr/bin/env bash
# The keyboard is chosen, opened once, and given keys for its pop-ups (F1 to F3 are on no phone keypad).
set -euo pipefail
pkg=$1
me="$pkg/io.github.sspanak.tt9.ime.TraditionalT9"
for ((i=0; i<60; i++)); do
  adb shell ime list -a -s | tr -d '\r' | grep -Fxq "$me" && break
  sleep 1
done
adb shell ime enable "$me"
adb shell ime set "$me"
adb shell am start -W -n "$pkg/io.github.sspanak.tt9.preferences.PreferencesActivity"
sleep 8
cat > "$RUNNER_TEMP/pref.sh" <<'PREF'
# pref.sh <name> <value>: stores one text setting and lets the keyboard start over with it.
p=com.shomer.keyboard; f=/data/data/$p/shared_prefs/${p}_preferences.xml
own=$(stat -c %u:%g /data/data/$p)
sed -i -e "/name=\"$1\"/d" -e "s|<map />|<map></map>|" -e "s|</map>|<string name=\"$1\">$2</string>\n</map>|" "$f"
chown "$own" "$f"; restorecon "$f"
kill -9 $(pidof $p); sleep 2
PREF
adb push "$RUNNER_TEMP/pref.sh" /data/local/tmp/pref.sh
adb shell sh /data/local/tmp/pref.sh key_add_word 131
adb shell sh /data/local/tmp/pref.sh key_next_language 132
adb shell sh /data/local/tmp/pref.sh key_command_palette 133
adb shell cat "/data/data/$pkg/shared_prefs/${pkg}_preferences.xml"
