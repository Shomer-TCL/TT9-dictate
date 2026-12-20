#!/usr/bin/env python3
"""Compile the exact soft-key implementation with synthetic events and identity-based callbacks."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

path = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/ui/main/keys/BaseClickableKey.java')
source = path.read_text(encoding='utf-8')
body = source[source.index('public class BaseClickableKey'):]
body = body.replace('public class BaseClickableKey extends com.google.android.material.button.MaterialButton',
                    'class BaseClickableKey extends MaterialButton', 1)
harness = r'''
import java.util.*;
@interface NonNull {}
@interface SuppressLint { String value(); }
class Context {}
interface AttributeSet {}
class AccessibilityNodeInfo { void setLongClickable(boolean v) {} }
class Looper { static Looper getMainLooper() { return new Looper(); } }
class Handler {
    static final ArrayList<Runnable> queued=new ArrayList<>();
    Handler(Looper l) {}
    void removeCallbacks(Runnable r) { queued.removeIf(p -> p == r); }
    void postDelayed(Runnable r,long delay) { queued.add(r); }
    static void runOne() { if (!queued.isEmpty()) queued.remove(0).run(); }
}
class MotionEvent {
    static final int ACTION_MASK=255,ACTION_DOWN=0,ACTION_UP=1,ACTION_CANCEL=3,ACTION_HOVER_ENTER=9,ACTION_HOVER_EXIT=10;
    final int action;
    MotionEvent(int action) { this.action=action; }
    int getAction() { return action; }
    int getActionMasked() { return action; }
}
class View {
    static final int VISIBLE=0;
    interface OnTouchListener { boolean onTouch(View v,MotionEvent e); }
    interface OnLongClickListener { boolean onLongClick(View v); }
}
class MaterialButton extends View {
    MaterialButton(Context c) {}
    MaterialButton(Context c, AttributeSet a) {}
    MaterialButton(Context c, AttributeSet a, int style) {}
    void setHapticFeedbackEnabled(boolean yes) {}
    void setOnTouchListener(OnTouchListener l) {}
    void setOnLongClickListener(OnLongClickListener l) {}
    public void onInitializeAccessibilityNodeInfo(AccessibilityNodeInfo info) {}
    public boolean onTouchEvent(MotionEvent e) { return false; }
    public boolean onHoverEvent(MotionEvent e) { return false; }
    protected void onDetachedFromWindow() {}
    public boolean performClick() { return false; }
    int getId() { return 1; }
    int getVisibility() { return VISIBLE; }
}
class TraditionalT9 {
    boolean exploring;
    boolean isTouchExplorationEnabled() { return exploring; }
    SettingsStore getSettings() { return new SettingsStore(); }
}
class Vibration {
    Vibration(SettingsStore s,View v) {}
    static int getPressVibration(View v) { return 0; }
    void vibrate(int v) {}
}
class SettingsStore { static final int SOFT_KEY_DOUBLE_CLICK_DELAY=500, SOFT_KEY_REPEAT_DELAY=85; }
class Logger { static void w(String tag,String message) {} }
public class RepeatFixture {
    private static class Key extends BaseClickableKey {
        int holds, releases;
        boolean stopDuringHold;
        Key() { super(new Context()); }
        protected void handleHold() { holds++; if (stopDuringHold) preventRepeat(); }
        protected boolean handleRelease() { releases++; return true; }
        void action(int e) { onTouch(this,new MotionEvent(e)); }
        void beginHold() { action(MotionEvent.ACTION_DOWN); onLongClick(this); }
        void stopFromKey() { preventRepeat(); }
        void detach() { onDetachedFromWindow(); }
    }
    public static void main(String[] args) {
        Key cancelled=new Key();
        cancelled.beginHold();
        expect(1,Handler.queued.size(),"normal hold schedules one repeat");
        Handler.runOne();
        expect(2,cancelled.holds,"normal active repeat still executes");
        cancelled.action(MotionEvent.ACTION_CANCEL);
        expect(0,Handler.queued.size(),"touch cancellation removes pending repeat");
        Handler.runOne();
        expect(2,cancelled.holds,"no hold after cancellation");
        expect(0,cancelled.releases,"cancellation is not a normal release");
        Key detached=new Key();
        detached.beginHold();
        detached.detach();
        expect(0,Handler.queued.size(),"detachment removes pending repeat");
        expect(0,detached.releases,"detachment does not invoke release");
        Key normal=new Key();
        normal.beginHold();
        normal.action(MotionEvent.ACTION_UP);
        expect(1,normal.releases,"normal hold UP executes normal release");
        expect(0,Handler.queued.size(),"normal UP removes pending repeat");
        Key stopped=new Key();
        stopped.beginHold();
        stopped.stopFromKey();
        expect(0,Handler.queued.size(),"preventRepeat clears actual queued callback identity");
        stopped.action(MotionEvent.ACTION_UP);
        expect(0,stopped.releases,"explicitly stopping a repeated command keeps prior release suppression");
        Key inline=new Key();
        inline.stopDuringHold=true;
        inline.beginHold();
        expect(0,Handler.queued.size(),"hold that stops itself never schedules");
        Key explored=new Key();
        TraditionalT9 ime=new TraditionalT9();
        explored.setTT9(ime);
        explored.beginHold();
        ime.exploring=true;
        explored.action(MotionEvent.ACTION_CANCEL);
        expect(0,Handler.queued.size(),"changing accessibility mode does not block cancellation cleanup");
        System.out.println("13 synthetic soft-key repeat cancellation assertions passed.");
    }
    static void expect(int want,int got,String m) {
        if (want!=got) throw new AssertionError(m+": expected "+want+", got "+got);
    }
}
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    file=Path(tmp,'RepeatFixture.java')
    file.write_text(harness + body, encoding='utf-8')
    subprocess.run([str(java/'javac'),'--release','17','-d',tmp,str(file)],check=True)
    subprocess.run([str(java/'java'),'-cp',tmp,'RepeatFixture'],check=True)
