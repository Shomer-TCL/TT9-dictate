#!/usr/bin/env bash
# Usage: bash tests/host/preference-count.sh <patched upstream checkout>
# Compile the actual pure counting path against minimal AndroidX preference fixtures.
set -euo pipefail
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
up=${1:?expected patched upstream checkout}
src="$up/app/src/main/java/io/github/sspanak/tt9/preferences/custom/ScreenPreferencesList.java"
java="${JAVA_HOME:+$JAVA_HOME/bin/}java"
javac="${JAVA_HOME:+$JAVA_HOME/bin/}javac"
mkdir -p "$tmp/src/androidx/annotation" "$tmp/src/androidx/preference" "$tmp/src/io/github/sspanak/tt9/preferences/custom"
printf '%s\n' 'package androidx.annotation; public @interface NonNull {}' > "$tmp/src/androidx/annotation/NonNull.java"
p="$tmp/src/androidx/preference"
cat > "$p/Preference.java" <<'JAVA'
package androidx.preference;
public class Preference {
    private boolean visible;
    public Preference(boolean visible) { this.visible = visible; }
    public boolean isVisible() { return visible; }
    public void setVisible(boolean value) { visible = value; }
}
JAVA
cat > "$p/PreferenceGroup.java" <<'JAVA'
package androidx.preference;
public class PreferenceGroup extends Preference {
    private final Preference[] children;
    PreferenceGroup(boolean visible, Preference... children) {
        super(visible);
        this.children = children;
    }
    public int getPreferenceCount() { return children.length; }
    public Preference getPreference(int i) { return children[i]; }
}
JAVA
printf '%s\n' 'package androidx.preference; public final class PreferenceScreen extends PreferenceGroup { public PreferenceScreen(Preference... kids) { super(true, kids); } }' > "$p/PreferenceScreen.java"
printf '%s\n' 'package androidx.preference; public final class PreferenceCategory extends PreferenceGroup { public PreferenceCategory(boolean visible, Preference... kids) { super(visible, kids); } }' > "$p/PreferenceCategory.java"
q="$tmp/src/io/github/sspanak/tt9/preferences/custom"
printf '%s\n' 'package io.github.sspanak.tt9.preferences.custom; public final class ScreenPreference { public static void setFontSize(androidx.preference.Preference unused, int alsoUnused) {} }' > "$q/ScreenPreference.java"
cat > "$q/VisiblePreferenceCountTest.java" <<'JAVA'
package io.github.sspanak.tt9.preferences.custom;
import androidx.preference.*;
public final class VisiblePreferenceCountTest {
    public static void main(String[] args) {
        Preference changing = new Preference(false);
        ScreenPreferencesList list = new ScreenPreferencesList(new PreferenceScreen(
            new Preference(true), new Preference(false),
            new PreferenceCategory(false, new Preference(true)),
            new PreferenceCategory(true, new Preference(true), changing,
                new PreferenceCategory(true, new Preference(true))),
            new PreferenceCategory(true)));
        expect(3, list.size());
        changing.setVisible(true);
        expect(4, list.size());
        expect(0, new ScreenPreferencesList(new PreferenceScreen()).size());
        System.out.println("3 directional-navigation preference count assertions passed");
    }
    private static void expect(int want, int got) {
        if (want != got) throw new AssertionError("expected visible rows " + want + ", got " + got);
    }
}
JAVA
find "$tmp/src" -name '*.java' > "$tmp/sources"
"$javac" --release 17 -d "$tmp/classes" @"$tmp/sources" "$src"
"$java" -cp "$tmp/classes" io.github.sspanak.tt9.preferences.custom.VisiblePreferenceCountTest
