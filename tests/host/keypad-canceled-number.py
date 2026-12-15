#!/usr/bin/env python3
"""Compile the exact KeyPadHandler body against minimal synthetic key/framework fixtures."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

path = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/ime/KeyPadHandler.java')
source = path.read_text(encoding='utf-8')
production = source[source.index('abstract class KeyPadHandler'):]
harness = r'''
import java.util.*;
class KeyEvent {
    static final int ACTION_UP=1, KEYCODE_F11=141, KEYCODE_DEL=67, KEYCODE_BACK=4, KEYCODE_ENTER=66;
    private final boolean canceled;
    private final int device;
    private final long downTime;
    KeyEvent(boolean c) { this(c, 42, 1L); }
    KeyEvent(boolean c, int d, long t) { canceled=c; device=d; downTime=t; }
    int getRepeatCount() { return 0; }
    boolean isCanceled() { return canceled; }
    long getEventTime() { return 15; }
    long getDownTime() { return downTime; }
    void startTracking() {}
    char getUnicodeChar() { return '2'; }
    int getDeviceId() { return device; }
    boolean isLongPress() { return false; }
    int getAction() { return ACTION_UP; }
}
class DropDownInputHandlingMode {
    static final int NORMAL=0, RETURN_FALSE=1, CALL_SUPER=2;
}
class SettingsStore {
    int mode=DropDownInputHandlingMode.NORMAL;
    SettingsStore(Object unused) {}
    int getInputHandlingMode() { return mode; }
    int getKeyPadDebounceTime() { return 0; }
}
class Timer {
    static long get(String unused) { return 0; }
    static void start(String unused) {}
}
class Key {
    static boolean isNumber(int k) { return k>=7 && k<=16; }
    static int codeToNumber(SettingsStore unused, int k) { return k-7; }
    static boolean isBackspace(SettingsStore unused,int k) { return k==KeyEvent.KEYCODE_DEL; }
    static boolean isBack(int k) { return k==KeyEvent.KEYCODE_BACK; }
    static boolean isOK(int k) { return k==KeyEvent.KEYCODE_ENTER; }
    static boolean isPoundOrStar(int unused) { return false; }
    static boolean isHandledInSuper(int unused) { return false; }
    static boolean isHandled(int unused) { return false; }
    static boolean setHandled(int unused, boolean value) { return value; }
}
class VoiceHold { record Press(int deviceId,int keyCode,long downTime) {} }
class UiHandler {
    SettingsStore settings;
    boolean off;
    int forwarded;
    final ArrayList<String> presses=new ArrayList<>();
    boolean voiceReleaseValid=true;
    public void onCreate() {}
    public boolean onKeyDown(int code, KeyEvent e) { return false; }
    public boolean onKeyLongPress(int code, KeyEvent e) { return false; }
    public boolean onKeyUp(int code, KeyEvent e) { forwarded++; return true; }
    protected void onInit() {}
    Object getApplicationContext() { return null; }
    boolean shouldBeOff() { return off; }
    UiHandler getFinalContext() { return this; }
    boolean isHoldHotkey(int code) { return false; }
    void startHoldDictation(VoiceHold.Press press) {}
    boolean releaseHoldDictation(VoiceHold.Press press,long time,boolean valid) { voiceReleaseValid=valid; return false; }
    boolean onBackspace(int count) { return false; }
    boolean onBack() { return false; }
    boolean onOK() { return false; }
    boolean onText(String text,boolean hardware) { return false; }
    boolean onHotkey(int code,boolean repeat,boolean validate) { return false; }
    boolean onNumber(int digit, boolean hold, int repeat) {
        presses.add(digit+":"+hold+":"+repeat);
        return true;
    }
}
public class KeypadFixture {
    private static void expect(Object wanted,Object got,String label) {
        if (!Objects.equals(wanted,got)) throw new AssertionError(label+" expected "+wanted+" got "+got);
    }
    public static void main(String[] args) {
        KeyPadHandler k=new KeyPadHandler(){};
        k.onCreate();
        int two=9;
        KeyEvent up=new KeyEvent(false), canceled=new KeyEvent(true);
        expect(true,k.onKeyUp(two,canceled),"normal canceled digit consumed");
        expect(List.of(),k.presses,"canceled digit must not insert");
        k.onKeyUp(two,up);
        k.onKeyUp(two,up);
        k.onKeyUp(two,canceled);
        k.onKeyUp(two,up);
        expect(List.of("2:false:0","2:false:1","2:false:0"),k.presses,"canceled digit must not cycle and resets repeat");
        k.onKeyLongPress(two,up);
        k.onKeyUp(two,canceled);
        k.onKeyUp(two,up);
        expect(List.of("2:false:0","2:false:1","2:false:0","2:true:0","2:false:0"),k.presses,"matched hold cleanup preserved");
        k.settings.mode=DropDownInputHandlingMode.RETURN_FALSE;
        expect(false,k.onKeyUp(two,canceled),"pass-through mode preserved");
        k.settings.mode=DropDownInputHandlingMode.CALL_SUPER;
        expect(true,k.onKeyUp(two,canceled),"super mode preserved");
        expect(1,k.forwarded,"super receives its existing callback");
        k.settings.mode=DropDownInputHandlingMode.NORMAL;
        k.off=true;
        expect(false,k.onKeyUp(two,canceled),"IME-off scope preserved");
        k.off=false;
        k.onKeyUp(KeyEvent.KEYCODE_F11,canceled);
        expect(false,k.voiceReleaseValid,"Favorites cancellation remains separate");
        KeyPadHandler fresh=new KeyPadHandler(){};
        fresh.onCreate();
        KeyEvent held = new KeyEvent(false, 42, 10L);
        fresh.onKeyLongPress(two,held);
        fresh.onKeyUp(two,new KeyEvent(false,42,30L));
        expect(List.of("2:true:0","2:false:0"),fresh.presses,"a lost hold release must not consume a fresh tap of the same digit");
        fresh.onKeyUp(two,held);
        expect(List.of("2:true:0","2:false:0"),fresh.presses,"original matched hold release remains suppressed");
        KeyPadHandler second=new KeyPadHandler(){};
        second.onCreate();
        second.onKeyLongPress(two,held);
        second.onKeyUp(two,new KeyEvent(false,43,10L));
        expect(List.of("2:true:0","2:false:0"),second.presses,"the other device's release is not the held press");
        second.onKeyUp(two,held);
        expect(List.of("2:true:0","2:false:0"),second.presses,"matching device release suppresses only its own hold");
        System.out.println("13 synthetic keypad release assertions passed.");
    }
}
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp, 'KeypadFixture.java')
    file.write_text(harness + production, encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(file)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'KeypadFixture'], check=True)
