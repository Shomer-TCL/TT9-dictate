#!/usr/bin/env bash
# Shomer modern-1 look: the dark slate palette with one blue accent, and a bolder focus in Settings
# (2dp blue outline plus a lighter fill). Colours and focus only: no behaviour changes.
# Run inside the upstream checkout AFTER the patch commit (build_loop.sh does this and commits it
# separately, so the versionCode, which upstream takes from the commit count, goes up by one).
# Palette: bg #0B0E13, surface #161B22, focus fill #1E2A3C, press #24344A, line #2A313C,
#          text #F2F4F7, dim #9AA4B2, accent #3D8BFF. Safe to run twice.
set -euo pipefail

python3 - <<'PY'
import re, sys

def die(what):
    sys.exit("apply_theme.sh: " + what + " not found; edit this script")

# 1. Keyboard colours (light and dark resources get the same dark palette).
KEYBOARD = {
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
for path, required in (("app/src/main/res/values/colors.xml", True),
                       ("app/src/main/res/values-night/colors.xml", False)):
    s = open(path, encoding="utf-8").read()
    for name, value in KEYBOARD.items():
        s, n = re.subn(r'(<color name="%s">)[^<]*(</color>)' % name, r"\g<1>%s\g<2>" % value, s)
        if n == 0 and required:
            die('colour "%s" in %s' % (name, path))
    open(path, "w", encoding="utf-8").write(s)
print("apply_theme.sh: keyboard colours set")

# 2. Settings and dialogs: always dark, blue accent.
p = "app/src/main/res/values/styles.xml"
s = open(p, encoding="utf-8").read()
if "ShomerModern1" not in s:
    prefs = ('<!-- ShomerModern1: dark settings, one blue accent -->\n'
        '\t<style name="TTheme.Preferences" parent="Theme.AppCompat">\n'
        '\t\t<item name="colorPrimary">#161B22</item>\n'
        '\t\t<item name="colorPrimaryDark">#0B0E13</item>\n'
        '\t\t<item name="colorAccent">#3D8BFF</item>\n'
        '\t\t<item name="android:windowBackground">#0B0E13</item>\n'
        '\t\t<item name="android:colorBackground">#0B0E13</item>\n'
        '\t\t<item name="android:textColorPrimary">#F2F4F7</item>\n'
        '\t\t<item name="android:textColorSecondary">#9AA4B2</item>\n'
        '\t\t<item name="android:statusBarColor">#0B0E13</item>\n'
        '\t\t<item name="android:navigationBarColor">#0B0E13</item>\n'
        '\t</style>')
    s, n = re.subn(r'<style name="TTheme\.Preferences" parent="Theme\.AppCompat\.DayNight" />', prefs, s, count=1)
    if n != 1:
        die("TTheme.Preferences in values/styles.xml")
    s, n = re.subn(r'(<style name="TTheme\.AddWord" parent=")Theme\.AppCompat\.DayNight\.Dialog\.Alert(">)',
        r'\g<1>Theme.AppCompat.Dialog.Alert\g<2>\n\t\t<item name="colorAccent">#3D8BFF</item>\n'
        r'\t\t<item name="android:textColorPrimary">#F2F4F7</item>', s, count=1)
    if n != 1:
        die("TTheme.AddWord in values/styles.xml")
    open(p, "w", encoding="utf-8").write(s)
    print("apply_theme.sh: settings and dialogs dark")

# 3. Focus in Settings: the patch's outline becomes 2dp blue, and the focused row gets a lighter fill under it.
p = "app/src/main/java/io/github/sspanak/tt9/dpad/FocusedRowOutline.java"
s = open(p, encoding="utf-8").read()
if "ShomerModern1" not in s:
    s, n = re.subn(r"paint\.setColor\(new AccentSystemColor\(list\.getContext\(\)\)\.get\(\)\);",
        "paint.setColor(0xFF3D8BFF); // ShomerModern1: accent\n"
        "\t\tfill.setStyle(Paint.Style.FILL);\n"
        "\t\tfill.setColor(0xFF1E2A3C); // ShomerModern1: lighter fill behind the focused row", s, count=1)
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
    s = s.replace("import io.github.sspanak.tt9.util.colors.AccentSystemColor;\n", "")
    open(p, "w", encoding="utf-8").write(s)
    print("apply_theme.sh: settings focus = blue outline + lighter fill")
PY
echo "apply_theme.sh: done"
