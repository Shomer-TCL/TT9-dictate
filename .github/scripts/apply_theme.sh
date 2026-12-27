#!/usr/bin/env bash
# Shomer look: a light bluish white palette and the dark slate one, each with one blue accent, and a bolder
# focus in Settings (2dp accent outline plus a fill). The Theme setting picks Follow system, Shomer Light
# or Shomer Dark, for the keyboard, its pop-ups and its settings. Looks only: typing does not change.
# Run inside the upstream checkout AFTER the patch commit (build_loop.sh does this and commits it
# separately, so the versionCode, which upstream takes from the commit count, goes up by one).
# Dark: bg #0B0E13, surface #161B22, focus fill #1E2A3C, press #24344A, line #2A313C,
#       text #F2F4F7, dim #9AA4B2, accent #3D8BFF.
# Light: page #E2ECF7, card #F1F7FD, focus fill #A9CBF1, line #BFD1E6, text #14202E, accent #1B57B0.
# Safe to run twice.
set -euo pipefail

python3 - <<'PY'
import os, re, sys

RES = "app/src/main/res/"
JAVA = "app/src/main/java/io/github/sspanak/tt9/"

def die(what):
    sys.exit("apply_theme.sh: " + what + " not found; edit this script")

def read(path):
    return open(path, encoding="utf-8").read()

def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)

def swap(path, old, new, what):
    """Replaces one piece of upstream text; a second run finds the new text and leaves it."""
    s = read(path)
    if new in s:
        return
    if s.count(old) != 1:
        die(what + " in " + path)
    write(path, s.replace(old, new))

# 1. Keyboard colours.
LIGHT = {
    "keyboard_background": "#D5E3F2",
    "keyboard_text": "#14202E",
    "keyboard_top_separator": "#9DB3CC",
    "key_num_background": "#F1F7FD",
    "key_num_ripple": "#A9CBF1",
    "key_num_text": "#14202E",
    "key_num_alternative_text": "#4C5B70",
    "key_fn_background": "#BFD1E6",
    "key_fn_ripple": "#A9CBF1",
    "key_fn_text": "#14202E",
    "key_fn_alternative_text": "#34435A",
    "key_ok_background": "#1B57B0",
    "key_ok_ripple": "#14438A",
    "key_ok_text": "#FFFFFF",
    "suggestion_selected_background": "#1B57B0",
    "suggestion_selected_text": "#FFFFFF",
    "suggestion_separator": "#9DB3CC",
}
DARK = {
    "keyboard_background": "#0B0E13",
    "keyboard_text": "#F2F4F7",
    "keyboard_top_separator": "#2A313C",
    "key_num_background": "#161B22",
    "key_num_ripple": "#24344A",
    "key_num_text": "#F2F4F7",
    "key_num_alternative_text": "#9AA4B2",
    "key_fn_background": "#1E2A3C",
    "key_fn_ripple": "#24344A",
    "key_fn_text": "#F2F4F7",
    "key_fn_alternative_text": "#9AA4B2",
    "key_ok_background": "#3D8BFF",
    "key_ok_ripple": "#24344A",
    "key_ok_text": "#0B0E13",
    "suggestion_selected_background": "#3D8BFF",
    "suggestion_selected_text": "#0B0E13",
    "suggestion_separator": "#2A313C",
}
assert LIGHT.keys() == DARK.keys()
for path, colours in ((RES + "values/colors.xml", LIGHT), (RES + "values-night/colors.xml", DARK)):
    s = read(path)
    for name, value in colours.items():
        s, n = re.subn(r'(<color name="%s">)[^<]*(</color>)' % name, r"\g<1>%s\g<2>" % value, s)
        if n == 0 and colours is LIGHT:
            die('colour "%s" in %s' % (name, path))
        if n == 0: # upstream leaves a few names out of the night file
            s = s.replace("</resources>", '\t<color name="%s">%s</color>\n</resources>' % (name, value), 1)
    write(path, s)
print("apply_theme.sh: keyboard colours set")

# 2. Settings and pop-up colours, light and night: every name is in both files.
LOOK = {
    #                 light      dark
    "page":          ("#E2ECF7", "#0B0E13"),
    "bar":           ("#CFDFF0", "#161B22"),
    "card":          ("#F1F7FD", "#161B22"),
    "ink":           ("#14202E", "#F2F4F7"),
    "second":        ("#34435A", "#9AA4B2"),
    "off":           ("#56657A", "#6B7688"),
    "accent":        ("#1B57B0", "#3D8BFF"),
    "on_accent":     ("#FFFFFF", "#0B0E13"),
    "fill":          ("#A9CBF1", "#1E2A3C"),
    "on_fill":       ("#0A2540", "#FFFFFF"),
    "bad":           ("#AE231B", "#FF6B6B"),
}
for i, folder in enumerate(("values", "values-night")):
    write(RES + folder + "/shomer_look.xml",
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        + "".join('\t<color name="shomer_%s">%s</color>\n' % (k, v[i]) for k, v in LOOK.items())
        + '\t<bool name="shomer_light_bars">%s</bool>\n</resources>\n' % ("true", "false")[i])

A = 'xmlns:android="http://schemas.android.com/apk/res/android"'
HEAD = '<?xml version="1.0" encoding="utf-8"?>\n'
def colour_list(*items):
    return HEAD + "<selector %s>\n" % A + "".join(
        '\t<item %sandroid:color="@color/shomer_%s" />\n' % (('android:state_%s ' % st) if st else "", c)
        for st, c in items) + "</selector>\n"
write(RES + "color/shomer_text.xml", colour_list(('enabled="false"', "off"), (None, "ink")))
write(RES + "color/shomer_text_second.xml", colour_list(('enabled="false"', "off"), (None, "second")))
write(RES + "color/shomer_button_text.xml", colour_list(
    ('enabled="false"', "off"), ('focused="true"', "on_fill"), ('pressed="true"', "on_fill"), (None, "accent")))
write(RES + "drawable/shomer_focus.xml", HEAD + '<shape %s android:shape="rectangle">\n'
    '\t<solid android:color="@color/shomer_fill" />\n'
    '\t<stroke android:width="2dp" android:color="@color/shomer_accent" />\n'
    '\t<corners android:radius="4dp" />\n</shape>\n' % A)
write(RES + "drawable/shomer_list_selector.xml", HEAD + '<selector %s>\n'
    '\t<item android:state_enabled="false" android:drawable="@android:color/transparent" />\n'
    '\t<item android:state_focused="true" android:drawable="@drawable/shomer_focus" />\n'
    '\t<item android:state_selected="true" android:drawable="@drawable/shomer_focus" />\n'
    '\t<item android:state_pressed="true" android:drawable="@color/shomer_fill" />\n'
    '\t<item android:drawable="@android:color/transparent" />\n</selector>\n' % A)

COMMON = (
    '\t\t<item name="colorPrimary">@color/shomer_bar</item>\n'
    '\t\t<item name="colorPrimaryDark">@color/shomer_page</item>\n'
    '\t\t<item name="colorAccent">@color/shomer_accent</item>\n'
    '\t\t<item name="android:textColorPrimary">@color/shomer_text</item>\n'
    '\t\t<item name="android:textColorSecondary">@color/shomer_text_second</item>\n'
    '\t\t<item name="android:textColorHint">@color/shomer_off</item>\n'
    '\t\t<item name="textColorAlertDialogListItem">@color/shomer_text</item>\n'
    '\t\t<item name="android:textColorAlertDialogListItem">@color/shomer_text</item>\n'
    '\t\t<item name="colorBackgroundFloating">@color/shomer_card</item>\n'
    '\t\t<item name="android:colorBackgroundFloating">@color/shomer_card</item>\n'
    '\t\t<item name="listChoiceBackgroundIndicator">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="android:listChoiceBackgroundIndicator">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="selectableItemBackground">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="android:selectableItemBackground">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="selectableItemBackgroundBorderless">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="buttonBarButtonStyle">@style/ShomerDialogButton</item>\n'
    '\t\t<item name="android:buttonBarButtonStyle">@style/ShomerDialogButton</item>\n')

STYLES = ('<!-- Shomer look: Follow system, light or dark; one blue accent -->\n'
    '\t<style name="TTheme.Preferences" parent="Theme.AppCompat.DayNight">\n' + COMMON +
    '\t\t<item name="android:windowBackground">@color/shomer_page</item>\n'
    '\t\t<item name="android:colorBackground">@color/shomer_page</item>\n'
    '\t\t<item name="android:statusBarColor">@color/shomer_page</item>\n'
    '\t\t<item name="android:navigationBarColor">@color/shomer_page</item>\n'
    '\t\t<item name="android:windowLightStatusBar">@bool/shomer_light_bars</item>\n'
    '\t\t<item name="android:windowLightNavigationBar">@bool/shomer_light_bars</item>\n'
    '\t\t<item name="android:alertDialogTheme">@style/ShomerDialog</item>\n'
    '\t</style>\n\n'
    '\t<!-- the pop-ups are the platform\'s own AlertDialog, so these are platform names -->\n'
    '\t<style name="ShomerDialog" parent="android:ThemeOverlay.Material.Dialog.Alert">\n'
    '\t\t<item name="android:colorBackgroundFloating">@color/shomer_card</item>\n'
    '\t\t<item name="android:colorAccent">@color/shomer_accent</item>\n'
    '\t\t<item name="android:textColorPrimary">@color/shomer_text</item>\n'
    '\t\t<item name="android:textColorSecondary">@color/shomer_text_second</item>\n'
    '\t\t<item name="android:textColorAlertDialogListItem">@color/shomer_text</item>\n'
    '\t\t<item name="android:listChoiceBackgroundIndicator">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="android:buttonBarButtonStyle">@style/ShomerDialogButton</item>\n'
    '\t</style>\n\n'
    '\t<style name="ShomerDialogButton" parent="Widget.AppCompat.Button.ButtonBar.AlertDialog">\n'
    '\t\t<item name="android:background">@drawable/shomer_list_selector</item>\n'
    '\t\t<item name="android:textColor">@color/shomer_button_text</item>\n'
    '\t\t<item name="android:paddingLeft">10dp</item>\n'
    '\t\t<item name="android:paddingRight">10dp</item>\n'
    '\t</style>')
p = RES + "values/styles.xml"
s = read(p)
if "Shomer look:" not in s:
    s, n = re.subn(r'<style name="TTheme\.Preferences" parent="Theme\.AppCompat\.DayNight" />', lambda m: STYLES, s, count=1)
    if n != 1:
        die("TTheme.Preferences in values/styles.xml")
    s, n = re.subn(r'(<style name="TTheme\.AddWord" parent="Theme\.AppCompat\.DayNight\.Dialog\.Alert">\n)',
        lambda m: m.group(1) + COMMON
        + '\t\t<item name="android:colorBackground">@color/shomer_card</item>\n'
        + '\t\t<item name="android:alertDialogTheme">@style/ShomerDialog</item>\n', s, count=1)
    if n != 1:
        die("TTheme.AddWord in values/styles.xml")
    write(p, s)
print("apply_theme.sh: settings and pop-ups light and dark")

# 3. Focus in Settings: the patch's outline becomes 2dp accent, and the focused row gets a fill under it.
p = JAVA + "dpad/FocusedRowOutline.java"
s = read(p)
if "R.color.shomer_accent" not in s:
    s, n = re.subn(r"paint\.setColor\(new AccentSystemColor\(list\.getContext\(\)\)\.get\(\)\);",
        "paint.setColor(ContextCompat.getColor(list.getContext(), R.color.shomer_accent));\n"
        "\t\tfill.setStyle(Paint.Style.FILL);\n"
        "\t\tfill.setColor(ContextCompat.getColor(list.getContext(), R.color.shomer_fill));", s, count=1)
    if n != 1:
        die("outline colour in FocusedRowOutline.java")
    s, n = re.subn(r"(@NonNull private final Paint paint = new Paint\(Paint\.ANTI_ALIAS_FLAG\);\n)",
        r"\g<1>\t@NonNull private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG);\n", s, count=1)
    if n != 1:
        die("paint field in FocusedRowOutline.java")
    s, n = re.subn(r"(\n\t@Override\n\tpublic void onDrawOver\()",
        "\n\t@Override\n"
        "\tpublic void onDraw(@NonNull Canvas canvas, @NonNull RecyclerView parent, @NonNull RecyclerView.State state) {\n"
        "\t\tif (focusedBox(parent)) {\n"
        "\t\t\tcanvas.drawRoundRect(box, radius, radius, fill); // drawn under the row, so its text stays on top\n"
        "\t\t}\n"
        "\t}\n\n\n"
        "\tprivate boolean focusedBox(@NonNull RecyclerView parent) {\n"
        "\t\tView row = parent.getFocusedChild();\n"
        "\t\tif (row == null || !parent.hasFocus()) {\n"
        "\t\t\treturn false;\n"
        "\t\t}\n"
        "\t\tfloat dx = row.getTranslationX();\n"
        "\t\tfloat dy = row.getTranslationY();\n"
        "\t\tbox.set(row.getLeft() + dx + inset, row.getTop() + dy + inset, row.getRight() + dx - inset, row.getBottom() + dy - inset);\n"
        "\t\treturn true;\n"
        "\t}\n\n"
        r"\g<1>", s, count=1)
    if n != 1:
        die("onDrawOver() in FocusedRowOutline.java")
    old = "import io.github.sspanak.tt9.util.colors.AccentSystemColor;\n"
    if old not in s:
        die("AccentSystemColor import in FocusedRowOutline.java")
    s = s.replace(old, "import io.github.sspanak.tt9.R;\n")
    s = s.replace("import androidx.recyclerview.widget.RecyclerView;\n",
        "import androidx.core.content.ContextCompat;\nimport androidx.recyclerview.widget.RecyclerView;\n", 1)
    write(p, s)
print("apply_theme.sh: settings focus = accent outline + fill")

# 4. The focused row of the language pop-up, and the colour of a mistake in a text box.
swap(JAVA + "ui/LanguageRadioButton.java", "getDrawable(context, R.color.key_num_ripple)",
    "getDrawable(context, R.drawable.shomer_focus)", "highlight")
p = JAVA + "util/colors/ErrorSystemColor.java"
s = read(p)
if "shomer_bad" not in s:
    s, n = re.subn(r"\t\tfinal boolean isDark = [^\n]*\n\t\tfinal int colorResource = [^\n]*\n\t\tcolor = [^\n]*\n",
        "\t\tcolor = ContextCompat.getColor(context, R.color.shomer_bad);\n", s, count=1)
    if n != 1:
        die("colours in ErrorSystemColor.java")
    s = s.replace("import io.github.sspanak.tt9.util.sys.SystemSettings;\n", "import io.github.sspanak.tt9.R;\n")
    write(p, s)

# 5. The three choices: one class knows which was picked, and everything that draws asks it.
write(JAVA + "colors/ShomerTheme.java", '''package io.github.sspanak.tt9.colors;

import android.content.Context;
import android.content.res.Configuration;

import androidx.annotation.NonNull;
import androidx.appcompat.app.AppCompatDelegate;
import androidx.preference.PreferenceManager;

import io.github.sspanak.tt9.preferences.screens.appearance.DropDownColorScheme;
import io.github.sspanak.tt9.util.ThemedContextBuilder;

/**
 * Shomer: the Theme setting (Follow system, Shomer Light, Shomer Dark) for the settings pages and
 * the pop-ups. The keys and the words take their colors from the scheme with the same number.
 */
public final class ShomerTheme {
	private static final int SYSTEM = 0;
	private static final int DARK = -1;
	private static final int LIGHT = -2;


	private static int picked(@NonNull Context context) {
		try {
			return Integer.parseInt(PreferenceManager
				.getDefaultSharedPreferences(context)
				.getString(DropDownColorScheme.NAME, DropDownColorScheme.DEFAULT)
			);
		} catch (RuntimeException e) {
			return SYSTEM;
		}
	}


	/** The settings pages, now and when they open next. An open page is drawn again. */
	public static void apply(@NonNull Context context) {
		final int picked = picked(context);
		AppCompatDelegate.setDefaultNightMode(
			picked == DARK ? AppCompatDelegate.MODE_NIGHT_YES
				: picked == LIGHT ? AppCompatDelegate.MODE_NIGHT_NO
				: AppCompatDelegate.MODE_NIGHT_FOLLOW_SYSTEM
		);
	}


	/** The keyboard window and the pop-ups over it. They are not activities. */
	@NonNull
	public static ThemedContextBuilder apply(@NonNull ThemedContextBuilder builder, @NonNull Context context) {
		final int picked = picked(context);
		return picked == DARK || picked == LIGHT ? builder.setNightMode(picked == DARK) : builder.setAutoNightMode();
	}


	/** Which look the keyboard shows now: 1 light, 2 dark. */
	public static int look(@NonNull Context context) {
		final int picked = picked(context);
		if (picked == DARK || picked == LIGHT) {
			return picked == DARK ? 2 : 1;
		}
		final int night = context.getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
		return night == Configuration.UI_MODE_NIGHT_YES ? 2 : 1;
	}
}
''')

IMPORT = "import io.github.sspanak.tt9.colors.ShomerTheme;\n"
def java(path, imports_before, *edits):
    s = read(path)
    if "ShomerTheme" in s:
        return
    if s.count(imports_before) != 1:
        die(imports_before.strip() + " in " + path)
    s = s.replace(imports_before, IMPORT + imports_before)
    for old, new in edits:
        if s.count(old) != 1:
            die(repr(old) + " in " + path)
        s = s.replace(old, new)
    write(path, s)

java(JAVA + "hacks/EarlyInitProvider.java", "import io.github.sspanak.tt9.ime.TraditionalT9;\n",
    ("\t\tContext context = getContext();\n", "\t\tContext context = getContext();\n"
     "\t\tif (context != null) {\n\t\t\tShomerTheme.apply(context);\n\t\t}\n"))
java(JAVA + "preferences/PreferencesActivity.java", "import io.github.sspanak.tt9.R;\n",
    ("AppCompatDelegate.setDefaultNightMode(AppCompatDelegate.MODE_NIGHT_FOLLOW_SYSTEM);", "ShomerTheme.apply(this);"))
p = JAVA + "preferences/PreferencesActivity.java"
s = read(p)
if s.count("AppCompatDelegate") == 1:
    write(p, s.replace("import androidx.appcompat.app.AppCompatDelegate;\n", ""))
java(JAVA + "preferences/screens/appearance/DropDownColorScheme.java",
    "import io.github.sspanak.tt9.preferences.custom.EnhancedDropDownPreference;\n",
    ("\t\tsettings.setColorScheme(scheme);\n", "\t\tsettings.setColorScheme(scheme);\n\t\tShomerTheme.apply(getContext());\n"))
java(JAVA + "ui/dialogs/PopupDialog.java", "import io.github.sspanak.tt9.ime.TraditionalT9;\n",
    ("this.context = new ThemedContextBuilder()", "this.context = ShomerTheme.apply(new ThemedContextBuilder(), tt9)"))
java(JAVA + "ui/main/BaseMainLayout.java", "import io.github.sspanak.tt9.ime.TraditionalT9;\n",
    ("ContextThemeWrapper themedContext = new ThemedContextBuilder()",
     "ContextThemeWrapper themedContext = ShomerTheme.apply(new ThemedContextBuilder(), tt9)"))
java(JAVA + "ime/UiHandler.java", "import io.github.sspanak.tt9.hacks.AppHacks;\n",
    ("\tprotected boolean isMainViewShown = false;\n",
     "\tprotected boolean isMainViewShown = false;\n\tprivate int shownLook = 0; // Shomer: light or dark, as last drawn\n"),
    ("\tprotected void initTray() {\n", "\tprotected void initTray() {\n\t\tshownLook = ShomerTheme.look(this);\n"),
    ("\t\tif (mainView.create()) {\n", "\t\tif (mainView.create() || shownLook != ShomerTheme.look(this)) {\n"))

# The Theme row colors the settings pages too, so it stays when the keyboard layout is "Invisible".
p = JAVA + "preferences/screens/appearance/AppearanceScreen.java"
s = read(p)
for old in ('\t\tItemCategory categoryColors = new ItemCategory(findPreference("category_keyboard_color_scheme"));\n',
            "\t\tcategoryColors.onLayoutChange(activity.getSettings().getMainViewLayout());\n",
            '\t\t\t\t.addOnChangeItem(new ItemCategory(findPreference("category_keyboard_color_scheme")))\n'):
    if s.count(old) > 1:
        die(old.strip() + " in " + p)
    s = s.replace(old, "")
if "category_keyboard_color_scheme" in s or "categoryColors" in s:
    die("the Theme row's category in " + p)
write(p, s)

# 6. What the choices are called and their order. The numbers stored for them stay.
p = RES + "values/strings.xml"
for name, old, new in (("pref_dark_theme_auto", "Auto", "Follow system"),
                       ("pref_color_scheme_device_light", "System Light", "Shomer Light"),
                       ("pref_color_scheme_device_dark", "System Dark", "Shomer Dark")):
    swap(p, '<string name="%s">%s</string>' % (name, old), '<string name="%s">%s</string>' % (name, new), name)
swap("app/src/full/java/io/github/sspanak/tt9/colors/CollectionColorScheme.java",
    "\t\t\tnew ColorSchemeSystemDark(context),\n\t\t\tnew ColorSchemeSystemLight(context)\n",
    "\t\t\tnew ColorSchemeSystemLight(context),\n\t\t\tnew ColorSchemeSystemDark(context)\n", "scheme list")
print("apply_theme.sh: Theme = Follow system, Shomer Light, Shomer Dark")
PY
echo "apply_theme.sh: done"
