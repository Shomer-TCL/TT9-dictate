#!/usr/bin/env python3
"""Compile actual text-preference body against fake holders/widgets only."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

path = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/preferences/items/TextInputPreference.java')
source = path.read_text(encoding='utf-8')
body = source[source.index('public class TextInputPreference'):].replace('public class TextInputPreference', 'class TextInputPreference', 1)
harness = r'''
import java.util.*;
import java.util.function.Consumer;
@interface Nullable {}
@interface NonNull {}
class Context {}
interface AttributeSet {}
class R {
    static class id { static int input_text_input_field; }
    static class layout { static int pref_input_text, pref_input_text_large; }
    static class color { static int keyboard_text; }
}
class PreferenceViewHolder {
    final EditText itemView;
    PreferenceViewHolder(EditText itemView) { this.itemView=itemView; }
}
class ScreenPreference {
    final Context context;
    ScreenPreference(Context c) { context=c; }
    ScreenPreference(Context c,AttributeSet a) { this(c); }
    ScreenPreference(Context c,AttributeSet a,int b) { this(c); }
    ScreenPreference(Context c,AttributeSet a,int b,int d) { this(c); }
    public void onBindViewHolder(PreferenceViewHolder p) {}
    public void onDetached() {}
    public int getDefaultLayout() { return 0; }
    public int getLargeLayout() { return 0; }
    Context getContext() { return context; }
}
class PorterDuff { enum Mode { SRC_ATOP } }
class Drawable {
    int color;
    Drawable mutate() { return this; }
    void setColorFilter(int color, PorterDuff.Mode m) { this.color=color; }
    void setTint(int color) {}
}
class AppCompatResources { static Drawable getDrawable(Context c,int icon) { return null; } }
class ContextCompat { static int getColor(Context c,int color) { return color; } }
class LanguageCollection { static Object getDefault() { return null; } }
class LanguageKind { static boolean isRTL(Object l) { return false; } }
class AccentSystemColor { AccentSystemColor(Context c) {} int get() { return 1; } }
class ErrorSystemColor { ErrorSystemColor(Context c) {} int get() { return 2; } }
class KeyEvent { static final int KEYCODE_ENTER=66; }
record Editable(String value) implements CharSequence {
    public char charAt(int index) { return value.charAt(index); }
    public int length() { return value.length(); }
    public CharSequence subSequence(int start,int end) { return value.subSequence(start,end); }
    public String toString() { return value; }
}
record TextChangeWatcher(Consumer<Editable> onChange) {}
class EditText {
    private final ArrayList<TextChangeWatcher> listeners=new ArrayList<>();
    interface OnKeyListener { boolean onKey(Object v,int code,Object event); }
    private final Drawable background=new Drawable();
    private Object tag;
    CharSequence value="";
    String error;
    EditText findViewById(int id) { return this; }
    Drawable getBackground() { return background; }
    void setError(String s) { error=s; }
    CharSequence getText() { return value; }
    void setText(CharSequence value) {
       this.value=value == null ? "" : value;
       for (TextChangeWatcher w : new ArrayList<>(listeners)) w.onChange().accept(new Editable(this.value.toString()));
    }
    void setSelection(int position) {}
    void setCompoundDrawablesWithIntrinsicBounds(Drawable a,Drawable b,Drawable c,Drawable d) {}
    void setOnKeyListener(OnKeyListener listener) {}
    void addTextChangedListener(TextChangeWatcher w) { listeners.add(w); }
    void removeTextChangedListener(TextChangeWatcher w) { listeners.remove(w); }
    Object getTag() { return tag; }
    void setTag(Object tag) { this.tag=tag; }
}
class Row extends TextInputPreference {
    int edits;
    Row() { super(new Context()); }
    @Override protected void onTextChange() { edits++; }
}
public class TextRowFixture {
    public static void main(String[] args) {
        Row first=new Row(), second=new Row();
        first.setText("left");
        first.setError("offscreen validation");
        EditText reused=new EditText();
        PreferenceViewHolder slot=new PreferenceViewHolder(reused);
        first.onBindViewHolder(slot);
        expect("offscreen validation",reused.error,"bind must render a stored offscreen error");
        expect(2,reused.getBackground().color,"invalid row gets error tint");
        second.setText("right");
        second.onBindViewHolder(slot);
        expect(null,reused.error,"recycled holder must not inherit previous row error");
        expect(1,reused.getBackground().color,"recycled holder loses previous error tint");
        first.setText("left edited programmatically");
        first.setError("left again");
        expect("right",reused.value,"older preference cannot update holder's new owner text");
        expect(null,reused.error,"older preference cannot update holder's new owner error");
        first.onDetached();
        reused.setText("right user edit");
        expect(1,second.edits,"detaching older row leaves new owner's watcher intact");
        expect(0,first.edits,"bind/rebind/programmatic update never call user edit handler");
        EditText different=new EditText();
        first.onBindViewHolder(new PreferenceViewHolder(different));
        expect("left edited programmatically",different.value,"retained draft visible on next bind");
        expect("left again",different.error,"retained validation visible on next bind");
        first.setError(null);
        expect(null,different.error,"explicit validation clear applies to current owner");
        System.out.println("11 synthetic Settings text-row assertions passed.");
    }
    private static void expect(Object wanted,Object got,String label) {
        if (!Objects.equals(wanted,got)) throw new AssertionError(label+": expected "+wanted+", got "+got);
    }
}
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp, 'TextRowFixture.java')
    file.write_text(harness + body, encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(file)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'TextRowFixture'], check=True)
