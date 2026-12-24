"""The keyboard's Settings are open once, however they are opened: icon, Open button, from the keyboard, and mixes of these."""
from pathlib import Path
import re
import subprocess
import sys
import time

from android_smoke import PACKAGE, key, shell, wait_until

SHOTS = Path(sys.argv[1])
SHOTS.mkdir(exist_ok=True)
SCREEN = f"{PACKAGE}/io.github.sspanak.tt9.preferences.PreferencesActivity"
LAUNCH = f"-a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n {SCREEN}"
WAYS = {
    "icon": f"am start -f 0x10200000 {LAUNCH}",  # as Shomer Launcher sends it
    "open": f"am start -f 0x10000000 -p {PACKAGE} {LAUNCH}",  # as an Open button sends it: names the package too
    # what the keyboard sends for one page of its Settings: NEW_TASK and CLEAR_TASK, and the page's name
    "page": f"su 0 am start -f 0x10008000 --es screen Appearance -n {SCREEN}",
    "settings": f"am start -a android.intent.action.MAIN -n {SCREEN}",  # as Android's own Settings sends it
}
ORDERS = ("icon", "open", "page", "settings", "icon open", "open icon", "page icon", "page open", "page open icon",
          "icon page", "icon page icon", "settings icon open", "settings open icon page open", "page page", "open page open icon")


def dump():
    return shell("dumpsys", "activity", "activities").splitlines()


def screens():
    """The keyboard's screens in every task."""
    found = []
    for line in dump():
        seen = re.search(r"^\s*\* Hist\s+#\d+: ActivityRecord\{\S+ \S+ (\S+)/(\S+) t\d+( f\})?", line)
        if seen and seen[1] == PACKAGE and not seen[3]:
            found.append(seen[2])
    return found


def on_top():
    return any("mResumedActivity" in line and f" {PACKAGE}/" in line for line in dump())


def until(what, condition, seconds=20):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.4)
    raise AssertionError(f"Timed out waiting for {what}; screens: {screens()}")


def texts(nodes):
    return {node.get("text", "") for node in nodes}


def one(order):
    # The whole app is not stopped: that would switch the keyboard off. Back closes the Settings between orders.
    for _ in range(4):
        if on_top():
            key("BACK")
            time.sleep(0.7)
    steps = order.split()
    for step in steps:
        key("HOME")
        until("the home screen", lambda: not on_top())
        time.sleep(0.5)
        out = shell(WAYS[step])
        assert "Error" not in out, out
        until(f"{step} opening the Settings", on_top)
        time.sleep(1.5)
    if steps[-1] == "page":
        wait_until(f"{order}: the page asked for", lambda nodes: "Appearance" in texts(nodes) and "Keypad" not in texts(nodes))
    else:
        wait_until(f"{order}: the main list", lambda nodes: {"Appearance", "Keypad"} <= texts(nodes))
    (SHOTS / f"one-copy-{order.replace(' ', '-')}.png").write_bytes(
        subprocess.run(("adb", "exec-out", "screencap", "-p"), check=True, timeout=30, stdout=subprocess.PIPE).stdout)
    there = screens()
    key("BACK")
    until(f"{order}: one Back leaving the Settings", lambda: not on_top(), 8)
    assert len(there) == 1, f"{order}: open more than once: {there}"
    print("PASS one copy:", order, flush=True)


failed = []
shell("wm", "size", "240x320")
shell("wm", "density", "120")
for each in ORDERS:
    try:
        one(each)
    except Exception as error:
        print("FAIL one copy:", each, "|", error, flush=True)
        failed.append(each)
if failed:
    sys.exit("FAILED one copy: " + ", ".join(failed))
print("PASS: the Settings are open once by every way in")
