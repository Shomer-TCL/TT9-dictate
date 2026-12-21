"""Black-box Android 11 smoke on the ephemeral CI device, not a handset."""
import os
import re
import subprocess
import time
import xml.etree.ElementTree as ET

PACKAGE = "com.shomer.keyboard"
DUMP_PATH = "/data/local/tmp/shomer-e2e.xml"
assert os.environ.get("ANDROID_SERIAL") == "emulator-5554"


def adb(*args):
    return subprocess.check_output(("adb", *args), text=True, timeout=25).strip()


def shell(*args):
    return adb("shell", *args)


def start(*args):
    output = shell("am", "start", "-W", *args)
    assert "Status: ok" in output and "Error:" not in output, output


def key(name):
    shell("input", "keyevent", "KEYCODE_" + name)


def snapshot():
    shell("rm", "-f", DUMP_PATH)
    shell("uiautomator", "dump", DUMP_PATH)
    every = [node.attrib for node in ET.fromstring(adb("exec-out", "cat", DUMP_PATH)).iter("node")]
    # A slow CI emulator sometimes shows "System UI isn't responding" over the app; let it wait.
    for node in every:
        if node.get("resource-id") == "android:id/aerr_wait":
            print("tapping Wait on a system 'not responding' dialog", flush=True)
            tap(node)
            return []
    return [node for node in every if node.get("package") == PACKAGE]


def resource(nodes, name):
    return [node for node in nodes if node.get("resource-id", "").endswith(":id/" + name)]


def wait_until(what, condition, seconds=30):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        try:
            nodes = snapshot()
        except (ET.ParseError, subprocess.SubprocessError):
            time.sleep(0.4)
            continue
        if condition(nodes):
            return nodes
        time.sleep(0.4)
    try:
        print("resumed:", [line.strip() for line in shell("dumpsys", "activity", "activities").splitlines()
                           if "ResumedActivity" in line][:2])
        shell("rm", "-f", DUMP_PATH)
        print(subprocess.run(("adb", "shell", "uiautomator dump " + DUMP_PATH + " 2>&1"), text=True,
                             timeout=25, stdout=subprocess.PIPE).stdout.strip())
        for node in ET.fromstring(adb("exec-out", "cat", DUMP_PATH)).iter("node"):
            if node.get("text") or node.get("resource-id") or node.get("focused") == "true":
                print("screen:", node.get("package", ""), node.get("resource-id", "").rsplit("/", 1)[-1],
                      node.get("class", "").rsplit(".", 1)[-1], repr(node.get("text", "")[:60]),
                      "focused" if node.get("focused") == "true" else "")
    except Exception as error:
        print("screen not readable:", error)
    raise AssertionError(f"Timed out waiting for {what}")


def launcher():
    start("-a", "android.intent.action.MAIN", "-c", "android.intent.category.LAUNCHER", "-p", PACKAGE)


def assert_installed():
    assert shell("pm", "path", PACKAGE).startswith("package:"), f"Missing APK: {PACKAGE}"


def tap(node):
    match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
    assert match, "Missing screen bounds"
    left, top, right, bottom = map(int, match.groups())
    assert left < right and top < bottom, "Control is not visible"
    shell("input", "tap", str((left + right) // 2), str((top + bottom) // 2))


IME = PACKAGE + "/io.github.sspanak.tt9.ime.TraditionalT9"
EDITOR = PACKAGE + "/io.github.sspanak.tt9.preferences.screens.debug.TestInputActivity"


def text_editor(nodes):
    for i, node in enumerate(nodes[:-1]):
        if node.get("text") == "Text (unspecified)" and nodes[i + 1].get("class") == "android.widget.EditText":
            return nodes[i + 1]
    return None


def typed(nodes):
    editor = text_editor(nodes) or {}
    return editor.get("focused") == "true" and bool(re.search(r"[A-Za-z]", editor.get("text", "")))


def main():
    assert_installed()
    shell("settings", "put", "secure", "show_ime_with_hard_keyboard", "1")
    # The input method service registers a moment after "adb install" returns; wait for it.
    deadline = time.monotonic() + 60
    while IME not in shell("ime", "list", "-a", "-s").split():
        assert time.monotonic() < deadline, "TT9 never appeared as an input method:\n" + \
            shell("ime", "list", "-a", "-s") + "\n" + shell("dumpsys", "package", PACKAGE)[:3000]
        time.sleep(1)
    shell("ime", "enable", IME)
    shell("ime", "set", IME)
    assert shell("settings", "get", "secure", "default_input_method") == IME
    start("-n", EDITOR)
    nodes = wait_until("the built-in synthetic text input field", text_editor)
    tap(text_editor(nodes))
    wait_until("focus in the synthetic editor", lambda ui: (
        (text_editor(ui) or {}).get("focused") == "true"
    ))
    state = shell("dumpsys", "input_method")
    assert IME in state and "mInputShown=true" in state, "TT9 did not bind and show as the keyboard"
    key("2")
    key("3")
    key("SPACE")
    try:
        wait_until("text composed by TT9 from numeric key events", typed, seconds=12)
    except AssertionError:
        # A fresh install has no dictionary loaded yet, so a predictive mode can type nothing.
        # Show what the field holds, then step through the input modes with # and type again.
        for attempt in range(3):
            editor = text_editor(snapshot()) or {}
            print("editor text after attempt", attempt, repr(editor.get("text", "")),
                  "focused" if editor.get("focused") == "true" else "not focused", flush=True)
            key("POUND")
            time.sleep(1)
            key("2")
            time.sleep(1.5)
            if typed(snapshot()):
                break
        wait_until("text composed by TT9 from numeric key events", typed)
    print("PASS: installed ARMv7 TT9, selected its IME, and typed synthetic text with numeric keys")


if __name__ == "__main__":
    main()
