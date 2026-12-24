"""Three things people reported from the phone, on the ephemeral CI emulator:

1. holding Favorites in a text box dictates at once, also while the keyboard is hidden;
2. no empty bar under the keyboard, on an Android that behaves like TCL's;
3. dictation writes nothing for silence and noise, and still writes a "thank you" that somebody says.

The third argument is the part to test. Each runs on an emulator of its own, because recordings play in real time.
Release 0.1.2 on such an emulator: Favorites held 5 s with the keyboard hidden, and it stayed hidden
(Actions run 51515954070).
"""
import array
import os
from pathlib import Path
import random
import re
import subprocess
import sys
import time
import wave

import dictation_and_favorites as base
from dictation_and_favorites import (IME, PACKAGE, RATE, TEST, VOICE, check, clear_log, empty_editor, f11, field,
                                     ime_window, key, log, pcm, record_from, shell, shot, start, wait_log, words)

THANKS = VOICE.parent / "thank-you"
NOISE = Path(os.environ["RUNNER_TEMP"]) / "noise"
MODEL = Path(os.environ["RUNNER_TEMP"]) / "tiny_acft_q8_0.bin"
PREFS = f"shared_prefs/{PACKAGE}_preferences.xml"
PHANTOM = re.compile(r"\W*((thank you|thanks)( (very|so) much)?( for \w+)?|you|(good)?bye|תודה( רבה)?)\W*", re.I)
random.seed(5)


def shown():
    return "mInputShown=true" in shell("dumpsys", "input_method")


def app_file(name, there):
    shell(f"run-as {PACKAGE} sh -c 'mkdir -p files; {'touch' if there else 'rm -f'} files/{name}'")


def stop_keyboard(then="true"):
    """Android starts it again by itself, a second later or more. "then" runs before that."""
    shell(f"kill -9 $(pidof {PACKAGE}); {then}")


def restart_keyboard():
    stop_keyboard()
    time.sleep(6)


# ── 1. Favorites wakes the keyboard ─────────────────────────────────────────────────────────

def recording_now():
    lines = [line.strip() for line in shell("dumpsys", "audio").splitlines() if PACKAGE in line and "rec" in line.lower()]
    return lines[-6:]


def hidden_box():
    empty_editor("--ez", "hidden", "true")
    print("hard-key setting:", shell("settings", "get", "secure", "show_ime_with_hard_keyboard"), "| screen:",
          re.findall(r"mGlobalConfig=\{[^}]*", shell("dumpsys", "activity", "activities"))[:1], flush=True)
    check(not shown(), "the text box has the focus and the keyboard is hidden")
    clear_log()


def wake():
    shell("pm", "grant", PACKAGE, "android.permission.RECORD_AUDIO")
    record_from(pcm())
    for setting in ("0", "1"):
        shell("settings", "put", "secure", "show_ime_with_hard_keyboard", setting)
        for attempt in range(3):
            hidden_box()
            f11(True)
            began = time.monotonic()
            started = wait_log("Dictating from the test recording", 20)
            print(f"dictating {time.monotonic() - began:.1f} s after the press", flush=True)
            check(started, f"one hold dictates although the keyboard was hidden (setting {setting}, try {attempt + 1})")
            time.sleep(4)
            check(shown(), "and the keyboard is on the screen")
            if attempt == 0:
                shot(f"wake-{setting}-held")
            f11(False)
            wait_log("Dictation finished", 120)
            time.sleep(1)
            print("WRITTEN:", repr(field()), flush=True)
            check("bicycle" in field().lower(), "and the words are written")
            check("FavTest" not in log(), "no app gets the signal")

    # Let go at once: nothing may start later.
    hidden_box()
    f11(True)
    time.sleep(0.05)
    f11(False)
    time.sleep(5)
    text = log()
    check("Dictating" not in text or "Dictation finished" in text, "a short press leaves no dictation running")

    # The real microphone path: Android must not call this recording a background one.
    app_file("test-voice.pcm", False)
    hidden_box()
    f11(True)
    time.sleep(5)
    print("MICROPHONE:", recording_now(), flush=True)
    f11(False)
    time.sleep(4)
    record_from(pcm())

    for hidden in ("true", "false"):
        empty_editor("--ez", "password", "true", "--ez", "hidden", hidden)
        clear_log()
        f11(True)
        time.sleep(6)
        shot(f"wake-password-hidden-{hidden}")
        f11(False)
        time.sleep(3)
        check("Dictating" not in log() and field() == "", f"a password box never dictates (hidden: {hidden})")

    start("-n", TEST + "other/com.shomer.test.Main")
    time.sleep(3)
    got = base.pressed()
    check("signal com.shomer.test.same" in got and "key com.shomer.test.other" in got, "outside a text box the signal goes out", str(got))
    check(not shown(), "and the keyboard stays away")
    shell("settings", "put", "secure", "show_ime_with_hard_keyboard", "1")


# ── 2. The empty bar ────────────────────────────────────────────────────────────────────────

def rows():
    """The screen as rows of pixels."""
    raw = subprocess.run(("adb", "exec-out", "screencap"), check=True, timeout=30, stdout=subprocess.PIPE).stdout
    raw = raw[len(raw) - 240 * 320 * 4:]
    return [array.array("I", raw[y * 960:(y + 1) * 960]) for y in range(320)]


def strip_place():
    """Where the keyboard's strip begins, and how many rows at the very bottom hold nothing at all."""
    screen = rows()
    app = max(set(screen[200]), key=screen[200].count)
    empty = 0
    while empty < 320 and len(set(screen[319 - empty])) == 1:
        empty += 1
    top = 320 - (empty if empty >= 20 else 0)  # the room TCL leaves shows the app's own colour here, so look above it
    while top > 0 and screen[top - 1].count(app) < 200:
        top -= 1
    return top, empty


def bar():
    print("navigation bar: mainkeys", shell("getprop", "qemu.hw.mainkeys"), "|",
          re.findall(r"Window\{\S+ \S+ NavigationBar\d*\}", shell("dumpsys", "window", "windows"))[:1], flush=True)
    seen = {}
    for name, tcl, fix in (("plain Android", False, True), ("TCL's Android, uncorrected", True, False), ("TCL's Android", True, True)):
        app_file("test-tcl-room", tcl)
        app_file("test-tcl-room-off", not fix)
        restart_keyboard()
        clear_log()
        start("-n", TEST + "other/com.shomer.test.Main")
        time.sleep(1)
        start("-n", TEST + "other/com.shomer.test.Main\\$Field")
        places = [strip_place() for _ in range(12)]
        time.sleep(3)
        for digit in "2", "3", "4":
            key(digit)
            places += [strip_place(), strip_place()]
        key("DEL")
        time.sleep(1)
        places.append(strip_place())
        seen[name] = places[-1]
        print(f"{name}: (top of the strip, empty rows under it) {places}", re.findall(r"Empty room.*", log())[:3],
              re.findall(r"mFrame=\S+ \S+", ime_window())[:1], flush=True)
        shot("bar-" + re.sub(r"\W+", "-", name.lower()))
        if fix:
            tops = {top for top, _ in places if top < 320}
            check(len(tops) == 1, f"{name}: the strip never jumps", str(places))
    plain, wrong, right = seen.values()
    check(wrong[0] == plain[0] - 30 and wrong[1] >= 30, "TCL's empty bar can be reproduced", str(wrong))
    check(right == plain and right[1] < 15, "and it is gone: the strip sits at the very bottom", f"{right}, without TCL's change {plain}")
    app_file("test-tcl-room", False)
    app_file("test-tcl-room-off", False)
    restart_keyboard()


# ── 3. Invented words ───────────────────────────────────────────────────────────────────────

def samples(raw):
    out = array.array("h")
    out.frombytes(raw)
    return out


def hiss(seconds, level):
    return array.array("h", (round(random.gauss(0, level)) for _ in range(int(seconds * RATE))))


def quieter(sound, loudness):
    return array.array("h", (round(value * loudness + random.gauss(0, 4)) for value in sound))


def noise_file(path):
    with wave.open(str(path)) as file:
        rate, sound = file.getframerate(), samples(file.readframes(file.getnframes()))
    step = rate / RATE
    out = array.array("h")
    for i in range(int(len(sound) / step) - 1):
        part = sound[int(i * step):max(int(i * step) + 1, int((i + 1) * step))]
        out.append(round(sum(part) / len(part) * 0.3))
    return out


def cases():
    """(kind, name, sound). "quiet" must write nothing, "noise" must not write a film's closing words."""
    room = hiss(0.4, 6)
    yield "quiet", "digital silence", array.array("h", bytes(4 * RATE * 2))
    yield "quiet", "quiet room", hiss(4, 6)
    yield "quiet", "louder hiss", hiss(4, 60)
    yield "quiet", "short hold in silence", hiss(1, 6)
    for path in sorted(NOISE.glob("*.wav")):
        yield "noise", path.stem, noise_file(path)
    said = samples(pcm())
    first = said[:int(6.2 * RATE)]
    yield "speech", "speech, then 12 s of silence", first + hiss(12, 6)
    yield "speech", "the same, very quiet", quieter(first, 0.03) + hiss(1, 4)
    for path in sorted(THANKS.glob("*.ulaw")):
        yield path.stem.split("-")[0], path.stem, room + samples(pcm(path)) + room
    quiet = samples(pcm(THANKS / "alone-354.ulaw"))
    yield "alone", "alone-354 very quiet", room + quieter(quiet, 0.05) + room
    yield "alone", "alone-126, then 5 s of silence", samples(pcm(THANKS / "alone-126.ulaw")) + hiss(5, 6)


def said_into(sound):
    """Holds the button for as long as the sound lasts, and returns what was written."""
    record_from(sound.tobytes())
    clear_log()
    f11(True)
    if not wait_log("Dictating from the test recording", 40):
        f11(False)
        return None, "did not start"
    time.sleep(len(sound) / RATE + 0.3)
    f11(False)
    finished = wait_log("Dictation finished", 200)
    time.sleep(1)
    text = log()
    details = re.findall(r"Piece checked: (.*)|(Piece dropped.*)|(Model's own.*)", text)
    return (field() if finished else None), " / ".join("".join(each) for each in details)


def table(engine, wanted, english=True):
    counts = {}
    for on in (False, True):
        app_file("test-no-speech-check", not on)
        for kind, name, sound in cases():
            if not wanted(kind, name):
                continue
            start("-n", TEST + "same/com.shomer.test.Main")
            time.sleep(0.5)
            shell("am", "force-stop", TEST + "other")
            start("-n", TEST + "other/com.shomer.test.Main\\$Field")
            time.sleep(2.5)
            text, details = said_into(sound)
            written = (text or "").strip()
            print(f"{engine} | check {'on ' if on else 'off'} | {kind:6} | {name} | {written!r} | {details}", flush=True)
            count = counts.setdefault((kind, on), [0, 0, 0, 0])
            count[0] += 1
            count[1] += bool(written)
            count[2] += bool(PHANTOM.fullmatch(written))
            count[3] += "thank" in written.lower()
            if not on:
                counts[name] = written
                continue
            check(text is not None, f"{engine}: {name}: the dictation ended")
            if kind == "quiet":
                check(written == "", f"{engine}: {name} writes nothing", written)
            elif kind == "noise":
                check(not PHANTOM.fullmatch(written), f"{engine}: {name} invents no thanks", written)
            elif english:
                # What the model hears is the model's affair. Nothing it heard may be lost.
                before = counts[name]
                check("thank" in written.lower() or "thank" not in before.lower(), f"{engine}: {name} is still written",
                      f"{written!r}, without the check {before!r}")
                if kind == "speech":
                    check("bicycle" in written.lower() and "thank" not in written.lower(), f"{engine}: {name}", written)
    for key_, value in counts.items():
        if isinstance(key_, tuple):
            print(f"COUNT {engine} | {key_[0]} | check {'on' if key_[1] else 'off'} | recordings {value[0]}, "
                  f"wrote something {value[1]}, only a phantom phrase {value[2]}, has 'thank' {value[3]}", flush=True)


def settings(model, language):
    """Writes the keyboard's settings while it is stopped."""
    local = Path(os.environ["RUNNER_TEMP"]) / "prefs.xml"
    text = shell(f"run-as {PACKAGE} cat {PREFS}")
    text = re.sub(r'\s*<string name="pref_voice_model">.*?</string>|\s*<int name="pref_input_language"[^>]*/>'
                  r'|\s*<set name="pref_languages">.*?</set>|\s*<set name="pref_languages" />', "", text, flags=re.S)
    languages = "".join(f"<string>{each}</string>" for each in (ENGLISH, HEBREW))
    text = text.replace("</map>", f'<string name="pref_voice_model">{model}</string><int name="pref_input_language" '
                        f'value="{language}" /><set name="pref_languages">{languages}</set></map>')
    local.write_text(text)
    base.adb("push", str(local), "/data/local/tmp/prefs.xml")
    shell("chmod", "644", "/data/local/tmp/prefs.xml")
    stop_keyboard(f"run-as {PACKAGE} cp /data/local/tmp/prefs.xml {PREFS}")
    deadline = time.monotonic() + 60
    while not shell(f"pidof {PACKAGE} || true") and time.monotonic() < deadline:
        time.sleep(1)
    time.sleep(6)
    check(f">{model}</string>" in shell(f"run-as {PACKAGE} cat {PREFS}"), "the voice model is set")


def identity(name):
    """The keyboard's own number for a language, as in NaturalLanguage.getId()."""
    return sum((ord(letter) & 31) << (i * 5) for i, letter in enumerate(name))


ENGLISH, HEBREW = identity("EN"), identity("IWIL")


def silence_whistle():
    shell("pm", "grant", PACKAGE, "android.permission.RECORD_AUDIO")
    table("Whistle", lambda kind, name: True)


def whisper(language):
    shell("pm", "grant", PACKAGE, "android.permission.RECORD_AUDIO")
    base.adb("push", str(MODEL), "/data/local/tmp/model.bin")
    shell("chmod", "644", "/data/local/tmp/model.bin")
    shell(f"run-as {PACKAGE} sh -c 'mkdir -p files && cp /data/local/tmp/model.bin files/{MODEL.name}'")
    settings("multi-tiny", language)


def used():
    return str(re.findall("Voice model for.*", log()))


def silence_whisper_english():
    whisper(ENGLISH)
    table("Whisper English", lambda kind, name: True)
    check("(en): run=multi-tiny" in used(), "this was Whisper in English", used())


def silence_whisper_hebrew():
    whisper(HEBREW)
    table("Whisper Hebrew", lambda kind, name: kind in ("quiet", "noise"), english=False)
    check(re.search(r"\((he|iw)\): run=multi-tiny", used()) is not None, "this was Whisper in Hebrew", used())


PARTS = {"wake-bar": (bar, wake), "silence-whistle": (silence_whistle,),
         "silence-whisper-english": (silence_whisper_english,), "silence-whisper-hebrew": (silence_whisper_hebrew,)}
base.prepare()
shell("wm", "density", "160")  # as on the phone
base.run(PARTS[sys.argv[3]], "log-" + sys.argv[3], "PASS: " + sys.argv[3])
