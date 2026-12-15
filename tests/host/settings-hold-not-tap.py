#!/usr/bin/env python3
"""Compile the exact Settings numeric callbacks with minimal synthetic key events."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

source = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/ui')
activity = (source / 'ActivityWithNavigation.java').read_text(encoding='utf-8')
start = activity.index('	@Override\n	final public boolean onKeyDown(')
end = activity.index('	@Override\n	public void onWindowFocusChanged(', start)
callbacks = activity[start:end]
harness = r'''
package io.github.sspanak.tt9.ui;
import java.util.*;
class InputDevice { static final int SOURCE_UNKNOWN=0; }
record KeyEvent(int source, int device, long down, long time, int repeat, boolean canceled) {
    int getSource() { return source; }
    int getDeviceId() { return device; }
    long getDownTime() { return down; }
    long getEventTime() { return time; }
    int getRepeatCount() { return repeat; }
    boolean isCanceled() { return canceled; }
}
class Key {
    static boolean isNumber(int k) { return k>=0 && k<=9; }
    static int codeToNumber(Object settings, int k) { return k; }
}
class EdgeToEdgeActivity {
    public boolean onKeyDown(int code, KeyEvent key) { return false; }
    public boolean onKeyUp(int code, KeyEvent key) { return false; }
}
public final class HoldFixture extends EdgeToEdgeActivity {
    final SettingsNumberTap numberTap = new SettingsNumberTap();
    final Object settings = new Object();
    final ArrayList<String> choices = new ArrayList<>();
    void resetKeyRepeat() { numberTap.reset(); }
    void selectOption(int pos, boolean activated) { choices.add(pos+":"+activated); }
    static KeyEvent event(int device,long down,long time,int repeat,boolean canceled) {
        return new KeyEvent(1,device,down,time,repeat,canceled);
    }
    private void tap(int digit,int device,long down) {
        onKeyDown(digit,event(device,down,down,0,false));
        onKeyUp(digit,event(device,down,down+35,0,false));
    }
    private void held(int digit,int device,long down) {
        onKeyDown(digit,event(device,down,down,0,false));
        onKeyDown(digit,event(device,down,down+500,1,false));
        onKeyUp(digit,event(device,down,down+650,0,false));
    }
    public static void main(String[] args) {
        HoldFixture f = new HoldFixture();
        f.tap(2,5,1000);
        f.held(2,5,1150);
        expect(List.of("2:false"),f.choices,"repeat within double-tap window cannot activate a row");
        f.tap(2,5,1850);
        expect(List.of("2:false","2:false"),f.choices,"after a hold the next tap only selects");
        f.tap(2,5,1990);
        expect(List.of("2:false","2:false","2:true"),f.choices,"two short valid taps still activate");
        HoldFixture single = new HoldFixture();
        single.held(3,5,3000);
        expect(List.of(),single.choices,"a held initial number cannot select a row");
        HoldFixture other = new HoldFixture();
        other.tap(4,5,4000);
        other.onKeyDown(4,event(5,4200,4200,0,false));
        other.onKeyDown(4,event(9,4200,4250,1,false));
        other.onKeyUp(4,event(5,4200,4290,0,false));
        expect(List.of("4:false","4:true"),other.choices,"foreign repeat does not cancel an owned short tap");
        System.out.println("5 synthetic Settings hold/tap assertions passed.");
    }
    private static void expect(Object wanted,Object got,String label) {
        if (!Objects.equals(wanted,got)) throw new AssertionError(label+": expected "+wanted+", got "+got);
    }
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp, 'HoldFixture.java')
    file.write_text(harness + callbacks + '}\n', encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(source / 'SettingsNumberTap.java'), str(file)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'io.github.sspanak.tt9.ui.HoldFixture'], check=True)
