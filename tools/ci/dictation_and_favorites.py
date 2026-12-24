"""Dictation longer than a minute, and the Favorites button, on the ephemeral CI emulator.

The emulator has no microphone: the debug build reads files/test-voice.pcm instead (synthetic speech), at the
speed of speech. Everything behind that is the shipped code. Every check runs; failures are listed at the end.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from android_smoke import IME, PACKAGE, adb, key, shell, start

FIXTURES, SHOTS = Path(sys.argv[1]), Path(sys.argv[2])
SHOTS.mkdir(exist_ok=True)
DEVICE = None
VOICE = Path(__file__).resolve().parents[2] / "tests/voice/long-take.ulaw"
TEST = "com.shomer.test."
CHOSEN = "shomer_favorites_app"
RATE = 16000
failures = []


def check(ok, what, detail=""):
    print(("PASS: " if ok else "FAIL: ") + what + ("" if ok or not detail else f" ({detail})"), flush=True)
    if not ok:
        failures.append(what)


def shot(name):
    (SHOTS / f"{name}.png").write_bytes(subprocess.run(("adb", "exec-out", "screencap", "-p"), check=True,
                                                       timeout=30, stdout=subprocess.PIPE).stdout)


def log():
    return subprocess.run(("adb", "logcat", "-d", "-v", "time"), timeout=60, stdout=subprocess.PIPE,
                          check=True).stdout.decode("utf-8", "replace")


def clear_log():
    adb("logcat", "-c")


def wait_log(pattern, seconds):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if re.search(pattern, log()):
            return True
        time.sleep(1)
    return False


# ── A real key, held down and let go ─────────────────────────────────────────────────────────

def keyboard_device():
    """The emulator's own keyboard: its F11 goes the whole way through Android, like the phone's button."""
    device = None
    for line in shell("getevent", "-pl").splitlines():
        found = re.search(r"add device \d+: (\S+)", line)
        if found:
            device = found[1]
        if "KEY_F11" in line and device:
            return device
    raise AssertionError("no input device with F11")


def f11(down):
    shell(f"sendevent {DEVICE} 1 87 {int(down)} && sendevent {DEVICE} 0 0 0")


def press_favorites():
    f11(True)
    time.sleep(0.15)
    f11(False)


# ── Dictation ───────────────────────────────────────────────────────────────────────────────

def pcm(recording=VOICE):
    def sample(byte):
        byte = ~byte & 0xFF
        value = (((byte & 0x0F) << 3) + 0x84 << (byte >> 4 & 7)) - 0x84
        return (-value if byte & 0x80 else value).to_bytes(2, "little", signed=True)
    table = [sample(byte) for byte in range(256)]
    return b"".join(table[byte] for byte in recording.read_bytes())


def record_from(sound):
    local = Path(os.environ["RUNNER_TEMP"]) / "test-voice.pcm"
    local.write_bytes(sound)
    adb("push", str(local), "/data/local/tmp/test-voice.pcm")
    shell("chmod", "644", "/data/local/tmp/test-voice.pcm")
    shell(f"run-as {PACKAGE} sh -c 'mkdir -p files && cp /data/local/tmp/test-voice.pcm files/test-voice.pcm'")


def field():
    """What is in the test app's text box now; the app logs every change."""
    texts = re.findall(r"FieldTest *\( *\d+\): \[(.*)\]", log())
    return texts[-1].strip() if texts else ""


def keyboard():
    return shell("settings", "get", "secure", "default_input_method")


def empty_editor(*extras):
    # Only the test app is stopped by force. Doing that to the keyboard makes Android pick another one a moment later.
    shell("am", "force-stop", TEST + "other")
    time.sleep(1)
    start("-n", TEST + "other/com.shomer.test.Main\\$Field", *extras)
    time.sleep(6)
    check(resumed() == TEST + "other", "the text box is open", resumed())
    check(keyboard() == IME, "the Shomer keyboard is in use", keyboard())


def words(text):
    return re.findall(r"[a-z]+", text.lower())


def dictation():
    sound = pcm()
    seconds = len(sound) / 2 / RATE
    print(f"the take is {seconds:.0f} s long", flush=True)
    shell("pm", "grant", PACKAGE, "android.permission.RECORD_AUDIO")
    record_from(sound)

    empty_editor()
    clear_log()
    f11(True)
    began = time.monotonic()
    started = wait_log("Dictating from the test recording", 40)
    print("in use while holding:", keyboard(), flush=True)
    if not started:
        (SHOTS / "logcat-first-hold.txt").write_text(log())
    check(started, "holding Favorites in a text box starts dictation")
    check(re.search(r"FavTest.*signal", log()) is None, "in a text box no app gets the Favorites signal")
    first = None
    while time.monotonic() - began < 150 and first is None:
        text = field()
        if text:
            first = time.monotonic() - began
            print(f"first words after {first:.0f} s of holding: {text!r}", flush=True)
    shot("dictation-1-writing")
    check(first is not None, "words are written while the button is still held")
    check("KEEP_SCREEN_ON" in shell("dumpsys", "window", "windows"), "the screen is kept on")
    # The take runs out, 15 s of silence follow, and the button is still held.
    ended = wait_log("Dictation ended: long silence", max(1, seconds + 90 - (time.monotonic() - began)))
    check(ended, "dictation stops by itself after a long silence")
    shot("dictation-2-stopped")
    all_written = wait_log(r"Speed: ", 420)
    f11(False)
    check(all_written, "every piece is written, however long the phone takes")
    time.sleep(3)
    text = field()
    shot("dictation-3-done")
    print("WRITTEN:", repr(text), flush=True)
    everything = log()
    pieces = [int(ms) for ms in re.findall(r"Piece recorded: (\d+) ms", everything)]
    print("PIECES (ms):", pieces, flush=True)
    print("SPEED:", re.findall(r"Speed: .*", everything), flush=True)
    check(len(pieces) >= 8 and max(pieces, default=0) <= 9200, "the take is cut into pieces of at most 9 s")
    check(sum(pieces) > seconds * 700, "the pieces hold the whole take")
    said = words((VOICE.parent / "long-take.txt").read_text())
    got = words(text)
    marks = ["bicycle", "apples", "chicago", "bridge", "boat", "thursday", "kitchen", "boston", "gloves",
             "umbrella", "coffee", "elephant"]
    found = [mark for mark in marks if mark in got]
    check(len(found) >= 10, "words from the start, middle and end are there", f"missing {set(marks) - set(found)}")
    places = [got.index(mark) for mark in found]
    check(places == sorted(places), "in the order they were said", str(places))
    common = sum(min(said.count(word), got.count(word)) for word in set(said))
    print(f"ACCURACY: {common} of {len(said)} words said are in the text", flush=True)
    check(common >= len(said) * 0.75, "most words are right", f"{common} of {len(said)}")
    check("  " not in text and not re.search(r"[a-z][.,][A-Za-z]", text), "pieces are joined with one space")

    # Let go in the middle: what was said so far is written.
    empty_editor()
    clear_log()
    f11(True)
    wait_log("Dictating from the test recording", 40)
    time.sleep(6)
    f11(False)
    check(wait_log(r"Speed: ", 200), "letting go finishes the dictation")
    time.sleep(2)
    text = field()
    print("LET GO AFTER 6 s:", repr(text), flush=True)
    check("bicycle" in text.lower(), "letting go writes what was said so far")

    # Back, a number key and leaving the text box stop it: written text stays, nothing comes after.
    for name in ("BACK", "5", "HOME"):
        empty_editor()
        clear_log()
        f11(True)
        wait_log("Dictating from the test recording", 40)
        deadline = time.monotonic() + 120
        before = ""
        while time.monotonic() < deadline and not words(before):
            before = field()
        key(name)
        time.sleep(12)
        f11(False)
        after = field()
        time.sleep(8)
        later = field()
        print(f"BEFORE {name}:", repr(before), "AFTER:", repr(after), "LATER:", repr(later), flush=True)
        check(bool(words(before)) and after.startswith(before[:20]), f"{name} keeps the text already written")
        check(after == later and len(words(after)) <= len(words(before)) + 2, f"{name} stops the dictation")
        check("KEEP_SCREEN_ON" not in ime_window(), f"{name}: the screen may sleep again")
        shot(f"dictation-4-after-{name.lower()}")
    # The keyboard's process dies, as it may on a phone short of memory. Android starts it again by itself.
    empty_editor()
    old = shell("pidof", PACKAGE)
    shell("kill", "-9", old)
    time.sleep(8)
    print("killed", old, "now", shell("pidof", PACKAGE), keyboard(), flush=True)
    clear_log()
    f11(True)
    started = wait_log("Dictating from the test recording", 40)
    time.sleep(6)
    f11(False)
    if not started:
        (SHOTS / "logcat-after-kill.txt").write_text(log())
    check(started and wait_log(r"Speed: ", 200), "the first dictation of a freshly started keyboard works")
    time.sleep(2)
    check("bicycle" in field().lower(), "and writes its words")

    # What an earlier version of this test did: stop the keyboard by force, then select it one second later.
    shell("am", "force-stop", PACKAGE)
    time.sleep(1)
    print("1 s after a force-stop:", keyboard(), flush=True)
    shell("ime", "set", IME)
    for _ in range(8):
        print("  then:", keyboard(), flush=True)
        time.sleep(1)
    shell("ime", "set", IME)
    time.sleep(4)

    empty_editor()
    clear_log()
    f11(True)
    wait_log("Dictating from the test recording", 40)
    time.sleep(6)
    f11(False)
    check(wait_log(r"Speed: ", 200), "a normal dictation ends")
    shell(f"run-as {PACKAGE} rm -f files/test-voice.pcm")
    key("HOME")
    time.sleep(2)
    check("signal com.shomer.test.same" in pressed(), "after a dictation, the button on the home screen sends its signal again")


def ime_window():
    windows = shell("dumpsys", "window", "windows")
    found = re.search(r"Window #\d+ Window\{\S+ \S+ InputMethod\}.*?(?=\n\s*Window #|\Z)", windows, re.S)
    return found[0] if found else ""


# ── The Favorites button ────────────────────────────────────────────────────────────────────

def resumed():
    found = re.search(r"mResumedActivity: .*? (\S+)/", shell("dumpsys", "activity", "activities"))
    return found[1] if found else ""


def choose(app):
    if app:
        shell("settings", "put", "secure", CHOSEN, app)
    else:
        shell("settings", "delete", "secure", CHOSEN)


def pressed():
    """One press: the test apps' own log lines, and the keyboard's."""
    clear_log()
    press_favorites()
    time.sleep(4)
    text = log()
    lines = re.findall(r"FavTest *\( *\d+\): (.*)", text)
    print("  apps:", lines, "| keyboard:", re.findall(r"FavoritesButton *\( *\d+\): (.*)", text),
          "| open:", resumed(), "| in use:", keyboard().split("/")[0], flush=True)
    return [line.strip() for line in lines]


def favorites():
    choose(None)
    check(keyboard() == IME, "the Shomer keyboard is in use", keyboard())
    others = [each for each in shell("ime", "list", "-s").split() if each != IME]
    check(bool(others), "there is another keyboard to compare with")
    if others:
        shell("ime", "set", others[0])
        time.sleep(4)
        key("HOME")
        check(pressed() == [], "with another keyboard selected the button sends no signal")
        start("-n", TEST + "other/com.shomer.test.Main")
        time.sleep(2)
        check(pressed() == ["key com.shomer.test.other"], "but the open app still gets the key")
        shell("ime", "set", IME)
        time.sleep(4)
    signals = {"signal com.shomer.test.same", "signal com.shomer.test.tag"}

    key("HOME")
    time.sleep(2)
    home = resumed()
    got = pressed()
    check(set(got) == signals, "home screen: closed apps with the Shomer key get the signal, never opened before", str(got))
    check("signal com.shomer.test.other" not in got, "an app with another key gets nothing")
    check(resumed() == home, "nothing opens until an app is chosen")
    for app in ("same", "tag"):
        shell("am", "force-stop", TEST + app)
    check(set(pressed()) == signals, "force-stopped apps get the signal too")

    start("-n", TEST + "other/com.shomer.test.Main")
    time.sleep(2)
    got = pressed()
    check("key com.shomer.test.other" in got, "an open app gets the key itself (F11), whatever its signature", str(got))
    check(signals <= set(got), "and the signal goes out as well")

    start("-n", TEST + "tag/com.shomer.test.Main")
    time.sleep(2)
    choose(TEST + "same")
    got = pressed()
    check(got == ["key com.shomer.test.tag"], "an open app with the tag keeps the button to itself", str(got))
    check(resumed() == TEST + "tag", "and the chosen app stays closed")

    # The phone's keyboard may start apps from the background because the ROM signs it with the platform key.
    # This emulator's platform key is not ours, so first see Android refuse, then allow it for the test.
    print("START_ACTIVITIES_FROM_BACKGROUND:", re.findall(r"prot=\S+", shell(
        "dumpsys", "package", "permission", "android.permission.START_ACTIVITIES_FROM_BACKGROUND")), flush=True)
    key("HOME")
    time.sleep(2)
    pressed()
    print("without the permission the chosen app opened:", resumed() == TEST + "same", flush=True)
    shell("device_config", "put", "activity_manager", "default_background_activity_starts_enabled", "true")
    key("HOME")
    time.sleep(6)
    pressed()
    check(resumed() == TEST + "same", "home screen: the chosen app opens", resumed())
    shot("favorites-1-chosen-app")
    got = pressed()
    check(got.count("key com.shomer.test.same") == 1 and resumed() == TEST + "same", "pressed inside the chosen app: only its key", str(got))

    for never in ("com.android.settings", "com.android.chrome"):
        choose(never)
        key("HOME")
        time.sleep(2)
        pressed()
        check(resumed() == home, f"{never} never opens, even if it is written in the setting", resumed())
    choose("com.example.gone")
    pressed()
    check(resumed() == home, "an app that is gone opens nothing")

    choose(TEST + "same")
    shell("locksettings", "set-pin", "1234")
    key("SLEEP")
    time.sleep(2)
    got = pressed()
    check(got == [], "screen off: nothing happens", str(got))
    key("WAKEUP")
    time.sleep(2)
    shot("favorites-2-locked")
    check("mDreamingLockscreen=true" in shell("dumpsys", "window") or "isStatusBarKeyguard=true" in shell("dumpsys", "window"),
          "the lock screen is showing")
    got = pressed()
    check(got == [], "lock screen: nothing happens", str(got))
    shell("wm", "dismiss-keyguard")
    time.sleep(2)
    shell("input", "text", "1234")
    key("ENTER")
    time.sleep(3)
    shell("locksettings", "clear", "--old", "1234")
    key("HOME")
    choose(None)


def debug_page():
    start("-n", PACKAGE + "/io.github.sspanak.tt9.preferences.PreferencesActivity")
    time.sleep(4)
    shot("settings")
    lines = shell(f"run-as {PACKAGE} cat files/dictation-speed.txt")
    print("SPEED LOG ON THE PHONE:\n" + lines, flush=True)
    check(lines.count("s per second") >= 2 and "bicycle" not in lines.lower(), "the speed log has a line per dictation, and no words")


def licenses():
    start("-n", PACKAGE + "/io.github.sspanak.tt9.preferences.LicensesActivity")
    time.sleep(6)
    shot("licenses-1")
    page = ""
    for _ in range(4):  # the page's text shows up in a dump only some time after the first one asked for it
        # The dump tool itself is sometimes killed on a busy emulator; the next try reads the page.
        page = shell("uiautomator dump /data/local/tmp/licenses.xml || echo the dump tool ended early; cat /data/local/tmp/licenses.xml || true")
        if "FUTO" in page:
            break
        time.sleep(3)
    check("FUTO" in page and "Traditional T9" in page, "the keyboard's Licenses page shows the notices")
    key("DPAD_DOWN")
    key("DPAD_DOWN")
    time.sleep(1)
    shot("licenses-2-scrolled")


def prepare():
    global DEVICE
    adb("root")
    time.sleep(3)
    adb("wait-for-device")
    DEVICE = keyboard_device()
    # The input method service registers a moment after "adb install" returns.
    deadline = time.monotonic() + 60
    while IME not in shell("ime", "list", "-a", "-s").split() and time.monotonic() < deadline:
        time.sleep(1)
    shell("ime", "enable", IME)
    shell("ime", "set", IME)
    shell("settings", "put", "secure", "show_ime_with_hard_keyboard", "1")
    print("platform key:", re.findall(r"signatures=.*", shell("dumpsys", "package", "android"))[:1])
    shell("logcat", "-G", "8M")
    for each in ("same", "other", "tag"):
        adb("install", "-r", str(FIXTURES / f"{each}.apk"))
    shell("wm", "size", "240x320")


def run(parts, name, passed):
    for part in parts:
        try:
            part()
        except Exception as error:
            check(False, f"{part.__name__} ran to its end", repr(error))
            try:
                shot(f"failed-{part.__name__}")
            except Exception:
                pass
            f11(False)
    (SHOTS / f"{name}.txt").write_text("\n".join(line for line in log().splitlines()
                                                if re.search("Voice|Favorites|FavTest|FieldTest|AndroidRuntime|TT9|tt9", line)))
    if failures:
        sys.exit("FAILED:\n  " + "\n  ".join(failures))
    print(passed)


if __name__ == "__main__":
    prepare()
    shell("wm", "density", "120")
    run((dictation, debug_page, licenses, favorites), "logcat", "PASS: long dictation and the Favorites button")
