#!/usr/bin/env python3
"""Use exact Fn lifecycle callbacks and validator with fake Settings and UI rows only."""
import re
import os
import subprocess
import sys
import tempfile
from pathlib import Path

directory = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/preferences/screens/fnKeyOrder')
screen = (directory / 'FnKeyOrderScreen.java').read_text(encoding='utf-8')
left = (directory / 'LeftFnOrderPreference.java').read_text(encoding='utf-8')
right = (directory / 'RightFnOrderPreference.java').read_text(encoding='utf-8')
validator = (directory / 'FnKeyOrderValidator.java').read_text(encoding='utf-8')
start = screen.index('	private void createTextFields()')

def method(source, marker):
    match = re.search(r'^\t(?:public|protected) void ' + marker + r'\([^\n]*\) \{\n.*?^\t\}', source, re.M | re.S)
    return match.group(0) if match else ''

left_pop = method(left,'populate')
right_pop = method(right,'populate')
bind = method(left,'onBindViewHolder')
assert left_pop and right_pop
harness = '''
import java.util.*;
@interface NonNull {}
record PreferenceViewHolder() {}
class R {
    static class string {
        static int fn_key_order_error_wrong_key_count=1, fn_key_order_error_unsupported_key_code=2,
            fn_key_order_error_duplicate_key=3, fn_key_order_error_key_on_both_sides=4;
    }
}
class SettingsStore {
    String savedLeft="12", savedRight="34";
    final ArrayList<List<String>> attempts = new ArrayList<>();
    String getLfnKeyOrder() { return savedLeft; }
    String getRfnKeyOrder() { return savedRight; }
    FnKeyOrderValidator setFnKeyOrder(String left,String right) {
        attempts.add(List.of(left,right));
        FnKeyOrderValidator v = new FnKeyOrderValidator(left,right);
        if (v.validate()) { savedLeft=left; savedRight=right; }
        return v;
    }
}
class Activity {
    final SettingsStore settings = new SettingsStore();
    SettingsStore getSettings() { return settings; }
}
class TextInputPreference {
    String text = "";
    String error = "";
    public void onBindViewHolder(PreferenceViewHolder holder) {}
    void setText(String s) { text=s; }
    CharSequence getText() { return text; }
    void setError(String e) { error=e; }
}
class LeftFnOrderPreference extends TextInputPreference {
    static final String NAME="left";
    final SettingsStore settings;
    LeftFnOrderPreference(SettingsStore settings) { this.settings=settings; }
    Runnable handler=()->{};
    void setTextChangeHandler(Runnable callback) { handler=callback; }
    void userEdit(String value) { text=value; handler.run(); }
''' + left_pop + '\n' + bind + '''
}
class RightFnOrderPreference extends LeftFnOrderPreference {
    static final String NAME="right";
    RightFnOrderPreference(SettingsStore settings) { super(settings); }
''' + right_pop + '''
}
public class FnDraftFixture {
    private final Activity activity=new Activity();
    private final LeftFnOrderPreference leftRow=new LeftFnOrderPreference(activity.settings);
    private final RightFnOrderPreference rightRow=new RightFnOrderPreference(activity.settings);
    private LeftFnOrderPreference left;
    private RightFnOrderPreference right;
    @SuppressWarnings("unchecked")
    private <T> T findPreference(String key) { return (T)("left".equals(key) ? leftRow : rightRow); }
    private String getString(int resource) { return String.valueOf(resource); }
    public static void main(String[] args) {
        FnDraftFixture f=new FnDraftFixture();
        f.createTextFields();
        f.left.onBindViewHolder(new PreferenceViewHolder());
        f.left.userEdit("18");
        expect(List.of(List.of("18","34")),f.activity.settings.attempts,"editing visible left must preserve not-yet-bound right draft");
        expect("34",f.activity.settings.savedRight,"saved opposite side preserved");
        f.left.userEdit("88");
        expect("18",f.activity.settings.savedLeft,"validator still blocks duplicate keys");
        f.left.onBindViewHolder(new PreferenceViewHolder());
        expect("88",f.left.text,"rebinding a row must not replace its in-progress draft");
        f.left.userEdit("");
        expect("",f.activity.settings.savedLeft,"deliberate empty column still commits");
        expect("34",f.activity.settings.savedRight,"emptying one column preserves the other");
        expect(List.of(List.of("18","34"),List.of("88","34"),List.of("","34")),f.activity.settings.attempts,"only user edits notify");
        System.out.println("7 synthetic Fn-order draft assertions passed.");
    }
    private static void expect(Object wanted,Object got,String label) {
        if (!Objects.equals(wanted,got)) throw new AssertionError(label+": expected "+wanted+", got "+got);
    }
''' + screen[start:] + '\n' + validator[validator.index('public class FnKeyOrderValidator'):].replace('public class FnKeyOrderValidator','class FnKeyOrderValidator',1)
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, 'FnDraftFixture.java')
    path.write_text(harness, encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(path)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'FnDraftFixture'], check=True)
