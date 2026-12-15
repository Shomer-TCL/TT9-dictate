#!/usr/bin/env python3
"""Compile the production language-toggle callback with synthetic settings and UI peers."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

source = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/preferences/screens/languageSelection')
row = (source / 'PreferenceSwitchLanguage.java').read_text(encoding='utf-8')
screen = (source / 'LanguageSelectionScreen.java').read_text(encoding='utf-8')
start = row.index('	private static boolean handleChange(')
end = row.index('	void setLoaded(', start)
method = row[start:end]
harness = r'''
import java.util.*;
class SettingsStore {
    final Set<String> persisted = new HashSet<>();
    int writes;
    ArrayList<Integer> getEnabledLanguageIds() {
        ArrayList<Integer> out = new ArrayList<>();
        for (String id : persisted) out.add(Integer.parseInt(id));
        return out;
    }
    void saveEnabledLanguageIds(Set<String> choices) {
        writes++;
        if (!choices.isEmpty()) { persisted.clear(); persisted.addAll(choices); }
    }
}
class PreferencesActivity {
    final SettingsStore store;
    PreferencesActivity(SettingsStore s) { store=s; }
    SettingsStore getSettings() { return store; }
}
class Preference {
    final PreferencesActivity owner;
    private final PreferenceCategory category;
    Preference(PreferencesActivity a, PreferenceCategory c) { owner=a; category=c; }
    PreferencesActivity getContext() { return owner; }
    PreferenceCategory getParent() { return category; }
}
class PreferenceCategory {}
public final class PreferenceSwitchLanguage extends Preference {
    static final ArrayList<PreferenceSwitchLanguage> items = new ArrayList<>(); // only used by pre-fix callback
    final String rowId;
    final boolean checked;
    PreferenceSwitchLanguage(PreferencesActivity a, PreferenceCategory c, String id, boolean checked) {
        super(a,c); rowId=id; this.checked=checked;
    }
    String getLanguageId() { return rowId; }
    boolean isChecked() { return checked; }
    public static void main(String[] args) {
        SettingsStore settings = new SettingsStore();
        settings.persisted.addAll(Set.of("1","2"));
        PreferencesActivity original = new PreferencesActivity(settings);
        PreferencesActivity reconstructed = new PreferencesActivity(settings);
        PreferenceCategory first = new PreferenceCategory(), second = new PreferenceCategory();
        PreferenceSwitchLanguage chosen = new PreferenceSwitchLanguage(original,first,"3",false);
        items.add(new PreferenceSwitchLanguage(reconstructed,second,"1",true));
        expect(true,handleChange(chosen, true),"valid attached toggle accepted");
        expect(Set.of("1","2","3"),settings.persisted,"toggle must preserve a persisted ID not checked on another screen");
        PreferenceSwitchLanguage disable = new PreferenceSwitchLanguage(original,first,"1",false);
        expect(true,handleChange(disable,false),"disabling one of multiple languages accepted");
        expect(Set.of("2","3"),settings.persisted,"only the selected disabled ID is removed");
        settings.persisted.clear(); settings.persisted.add("2");
        int writes = settings.writes;
        expect(false,handleChange(new PreferenceSwitchLanguage(original,first,"2",true),false),"existing no-empty policy must veto last switch");
        expect(writes,settings.writes,"last-language veto does not rewrite");
        expect(false,handleChange(new PreferenceSwitchLanguage(original,null,"3",false),true),"detached row cannot change a setting");
        expect(Set.of("2"),settings.persisted,"detached row leaves stored list untouched");
        System.out.println("8 synthetic language-toggle ownership assertions passed.");
    }
    private static void expect(Object wanted,Object got,String label) {
        if (!Objects.equals(wanted,got)) throw new AssertionError(label+" expected "+wanted+" got "+got);
    }
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, 'PreferenceSwitchLanguage.java')
    path.write_text(harness + method + '}\n', encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(path)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'PreferenceSwitchLanguage'], check=True)
assert 'static final ArrayList<PreferenceSwitchLanguage>' not in row
assert 'enableFiltering(createLanguageList());' in screen
assert '.setLanguageItems(items)' in screen
print('3 screen-local language filtering source assertions passed.')
