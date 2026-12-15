#!/usr/bin/env python3
"""Compile exact punctuation-reservation methods with synthetic language/settings fixtures."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

source = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/preferences')

def method(source, name):
    m = re.search(r'^\t(?:public|protected) char\[\] ' + name + r'\([^\n]*\) \{\n.*?^\t\}', source, re.M | re.S)
    assert m, name
    return m.group(0)

def preference(name):
    s = (source / f'screens/keychars/{name}.java').read_text(encoding='utf-8')
    fields = '\n'.join(re.findall(r'^\tprivate char\[\] forbiddenChars;$', s, re.M))
    return 'class ' + name + ' extends Base {\n' + fields + '\n' + method(s, 'getForbiddenChars') + '\n}\n'

rules = (source / 'settings/SettingsKeyChars.java').read_text(encoding='utf-8')
constants = '\n'.join(re.findall(r'^\t(?:private|public) final static char\[\] (?:MANDATORY_CHARS_1_EU|FORBIDDEN_CHARS_0) = [^\n]+;$', rules, re.M))
assert constants.count(';') == 2
harness = '''
import java.util.*;
@interface Nullable {}
record Language(String id) {}
class LanguageKind {
    static boolean isCyrillic(Language l) { return false; }
    static boolean isLatinBased(Language l) { return l != null && l.id().equals("en"); }
}
class SettingsStore {
''' + constants + '\n' + method(rules,'getMandatoryChars0') + '''
}
abstract class Base {
    Language language;
    final SettingsStore settings=new SettingsStore();
    SettingsStore getSettings() { return settings; }
    protected abstract char[] getForbiddenChars();
}
''' + preference('PreferenceChars0') + preference('PreferenceCharsExtra') + '''
public class CharacterReservationFixture {
    public static void main(String[] args) {
        for (Base p : List.of(new PreferenceChars0(),new PreferenceCharsExtra())) {
            String name=p.getClass().getSimpleName();
            p.language=new Language("en");
            expect("'\\\"- \\n\\t",new String(p.getForbiddenChars()),name+" English reservations");
            p.language=new Language("he");
            expect(" \\n\\t",new String(p.getForbiddenChars()),name+" Hebrew after English");
            p.language=new Language("ji");
            expect(" \\n\\t",new String(p.getForbiddenChars()),name+" Yiddish after Hebrew");
            p.language=new Language("en");
            expect("'\\\"- \\n\\t",new String(p.getForbiddenChars()),name+" restored English reservations");
        }
        System.out.println("8 synthetic cross-language key-character assertions passed.");
    }
    private static void expect(String wanted,String got,String label) {
        if (!Objects.equals(wanted,got)) throw new AssertionError(label+" expected "+wanted.strip()+" got "+got.strip());
    }
}
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, 'CharacterReservationFixture.java')
    path.write_text(harness, encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(path)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'CharacterReservationFixture'], check=True)
