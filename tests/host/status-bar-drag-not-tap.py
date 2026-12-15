#!/usr/bin/env python3
"""Compile exact status-bar touch dispatch with synthetic events and resize recorder."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

source = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/ui/tray')
body = (source / 'StatusBar.java').read_text(encoding='utf-8')
start = body.index('	private boolean onTouch(')
end = body.index('	public boolean isErrorShown()', start)
dispatch = body[start:end]
helper = source / 'ResizeTapGesture.java'
state = ('private final ResizeTapGesture resizeTaps = new ResizeTapGesture(8, SettingsStore.SOFT_KEY_DOUBLE_CLICK_DELAY);'
         if helper.exists() else 'private double lastClickTime = 0;')
harness = '''
package io.github.sspanak.tt9.ui.tray;
class View {}
record MotionEvent(int action,float x,float y,long time) {
    static final int ACTION_DOWN=0, ACTION_UP=1, ACTION_MOVE=2, ACTION_CANCEL=3;
    int getActionMasked() { return action; }
    float getRawX() { return x; }
    float getRawY() { return y; }
    long getEventTime() { return time; }
}
class SettingsStore {
    static final int SOFT_KEY_DOUBLE_CLICK_DELAY=500;
    boolean drag=true;
    boolean doubleTap=true;
    boolean getDragResize() { return drag; }
    boolean getDoubleTapResize() { return doubleTap; }
}
class MainView {
    int snappings, moves, releases;
    void onResizeStart(float y) {}
    void onSnap() { snappings++; }
    void onResizeThrottled(float y) { moves++; }
    void onResize(float y) { releases++; }
}
public class StatusBarDragFixture {
    boolean isShown=true;
    final MainView mainView=new MainView();
    final SettingsStore settings=new SettingsStore();
    final Runnable onSwipe=()->{};
    ''' + state + dispatch + '''
    private void event(int act,float x,float y,long t) { onTouch(new View(),new MotionEvent(act,x,y,t)); }
    private void tap(long t) {
        event(MotionEvent.ACTION_DOWN,0,0,t);
        event(MotionEvent.ACTION_UP,1,1,t+35);
    }
    private void drag(long t) {
        event(MotionEvent.ACTION_DOWN,0,0,t);
        event(MotionEvent.ACTION_MOVE,0,40,t+40);
        event(MotionEvent.ACTION_UP,0,42,t+60);
    }
    public static void main(String[] args) {
        StatusBarDragFixture first=new StatusBarDragFixture();
        first.drag(1000);
        first.tap(1200);
        expect(0,first.mainView.snappings,"a tap after drag cannot snap");
        expect(1,first.mainView.moves,"drag movement remains delivered");
        expect(2,first.mainView.releases,"normal drag completion and tap behavior preserved");
        StatusBarDragFixture second=new StatusBarDragFixture();
        second.tap(1000);
        second.drag(1200);
        expect(0,second.mainView.snappings,"a drag after tap cannot snap");
        expect(2,second.mainView.releases,"the second drag is finalized normally");
        StatusBarDragFixture taps=new StatusBarDragFixture();
        taps.tap(1000); taps.tap(1200);
        expect(1,taps.mainView.snappings,"valid two taps still snap despite slight movement");
        StatusBarDragFixture cancel=new StatusBarDragFixture();
        cancel.tap(1000);
        cancel.event(MotionEvent.ACTION_DOWN,0,0,1100);
        cancel.event(MotionEvent.ACTION_CANCEL,0,0,1110);
        cancel.tap(1200);
        expect(0,cancel.mainView.snappings,"cancel clears pending tap pair");
        StatusBarDragFixture far=new StatusBarDragFixture();
        far.tap(1000); far.tap(1700);
        expect(0,far.mainView.snappings,"existing double tap window preserved");
        StatusBarDragFixture horizontal=new StatusBarDragFixture();
        horizontal.tap(1000);
        horizontal.event(MotionEvent.ACTION_DOWN,0,0,1200);
        horizontal.event(MotionEvent.ACTION_MOVE,40,0,1220);
        horizontal.event(MotionEvent.ACTION_UP,0,0,1230);
        expect(0,horizontal.mainView.snappings,"moving away and back is not a tap");
        System.out.println("9 synthetic status-bar resize assertions passed.");
    }
    private static void expect(int want,int got,String text) {
        if (want!=got) throw new AssertionError(text+": expected "+want+", got "+got);
    }
}
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    path=Path(tmp, 'StatusBarDragFixture.java')
    path.write_text(harness, encoding='utf-8')
    extra=[str(helper)] if helper.exists() else []
    subprocess.run([str(java / 'javac'), '--release','17','-d',tmp,str(path),*extra], check=True)
    subprocess.run([str(java / 'java'), '-cp',tmp,'io.github.sspanak.tt9.ui.tray.StatusBarDragFixture'],check=True)
