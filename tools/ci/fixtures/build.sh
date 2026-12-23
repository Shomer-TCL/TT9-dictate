#!/usr/bin/env bash
# Usage: build.sh <output dir>. Builds the small test apps for the Favorites button:
#   same  signed with the keyboard's test key          other  signed with another key
#   tag   same key, and handles the button itself
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:?output dir}"
mkdir -p "$out/classes"
# The key Gradle signed the debug keyboard with; its place depends on the runner image.
debug="$(find "$HOME" -name debug.keystore -path '*android*' 2>/dev/null | head -1)"
[[ -n "$debug" ]] || { echo "No debug.keystore under $HOME" >&2; exit 1; }
echo "test key: $debug"
jar="$ANDROID_HOME/platforms/android-34/android.jar"
tools="$ANDROID_HOME/build-tools/35.0.0"
javac --release 11 -cp "$jar" -d "$out/classes" "$here/Main.java"
"$tools/d8" --lib "$jar" --min-api 30 --output "$out" "$out"/classes/com/shomer/test/*.class
keytool -genkeypair -keystore "$out/other.jks" -storepass android -keypass android -alias other \
  -dname CN=other -keyalg RSA -validity 30 >/dev/null 2>&1
for app in same other tag; do
  tag=''
  [[ $app == tag ]] && tag='<meta-data android:name="com.shomer.favorites.HANDLES_KEY" android:value="true" />'
  cat > "$out/AndroidManifest.xml" <<XML
<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.shomer.test.$app"
	android:versionCode="1" android:versionName="1">
	<uses-sdk android:minSdkVersion="30" android:targetSdkVersion="30" />
	<uses-permission android:name="com.shomer.permission.FAVORITES_BUTTON" />
	<application android:label="Test $app">
		$tag
		<activity android:name="com.shomer.test.Main" android:exported="true">
			<intent-filter>
				<action android:name="android.intent.action.MAIN" />
				<category android:name="android.intent.category.LAUNCHER" />
			</intent-filter>
		</activity>
		<receiver android:name="com.shomer.test.Main\$Receiver" android:exported="true"
			android:permission="com.shomer.permission.FAVORITES_BUTTON">
			<intent-filter><action android:name="com.shomer.action.FAVORITES_BUTTON" /></intent-filter>
		</receiver>
	</application>
</manifest>
XML
  "$tools/aapt2" link -o "$out/$app-raw.apk" -I "$jar" --manifest "$out/AndroidManifest.xml"
  (cd "$out" && zip -q "$app-raw.apk" classes.dex)
  "$tools/zipalign" -f 4 "$out/$app-raw.apk" "$out/$app.apk"
  if [[ $app == other ]]; then
    "$tools/apksigner" sign --ks "$out/other.jks" --ks-pass pass:android "$out/$app.apk"
  else
    "$tools/apksigner" sign --ks "$debug" --ks-pass pass:android "$out/$app.apk"
  fi
done
