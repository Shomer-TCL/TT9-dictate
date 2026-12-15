#!/usr/bin/env python3
"""Compile the exact language filter methods against synthetic preference rows."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

path = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/preferences/screens/languageSelection/PreferenceSearchLanguage.java')
source = path.read_text(encoding='utf-8')
start = source.index('	protected void onTextChangeDebounced()')
end = source.index('	PreferenceSearchLanguage setLanguageItems(', start)
methods = source[start:end]
harness = r'''
import java.util.*;
public final class PreferenceSearchLanguage {
    String text = "";
    private boolean noResult;
    private final ArrayList<PreferenceSwitchLanguage> languageItems = new ArrayList<>();
    private record Label(String title, String summary) {}
    private static final class PreferenceSwitchLanguage {
        private final Label label;
        private boolean visible;
        PreferenceSwitchLanguage(String title, String summary) { label = new Label(title,summary); }
        CharSequence getTitle() { return label.title(); }
        CharSequence getSummary() { return label.summary(); }
        void setVisible(boolean v) { visible=v; }
        boolean isVisible() { return visible; }
    }
    private void showNoResultItem(boolean show) { noResult=show; }
    private void search(String query, boolean yiddish, boolean english, boolean hebrew, boolean none) {
        text = query;
        onTextChangeDebounced();
        List<Boolean> want = List.of(yiddish, english, hebrew, none);
        List<Boolean> actual = List.of(languageItems.get(0).visible, languageItems.get(1).visible,
                                       languageItems.get(2).visible, noResult);
        if (!want.equals(actual)) throw new AssertionError(query + " expected " + want + ", got " + actual);
    }
    public static void main(String[] args) {
        Locale.setDefault(Locale.forLanguageTag("tr-TR")); // This isolated JVM only.
        PreferenceSearchLanguage p = new PreferenceSearchLanguage();
        p.languageItems.add(new PreferenceSwitchLanguage("Yiddish", null));
        p.languageItems.add(new PreferenceSwitchLanguage("English", "İngilizce"));
        p.languageItems.add(new PreferenceSwitchLanguage("Hebrew (Modern)", "Modern Hebrew"));
        p.search("YIDDISH", true,false,false,false);
        p.search(" ingilizce ", false,true,false,false);
        p.search("MODERN", false,false,true,false);
        p.search("HEBREW", false,false,true,false);
        p.search("ddish", false,false,false,true); // not a prefix or supported word boundary
        p.search("  ", true,true,true,false);
        System.out.println("6 synthetic language search cases passed.");
    }
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp, 'PreferenceSearchLanguage.java')
    file.write_text(harness + methods + '}\n', encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(file)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'PreferenceSearchLanguage'], check=True)
