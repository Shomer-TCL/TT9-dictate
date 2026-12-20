#!/usr/bin/env python3
"""Exercise the exact touchscreen Backspace class with a fake Handler and command recorder."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

path = Path(sys.argv[1], "app/src/main/java/io/github/sspanak/tt9/ui/main/keys/SoftKeyBackspace.java")
src = path.read_text(encoding="utf-8")
body = src[src.index("public class SoftKeyBackspace"):].replace("public class SoftKeyBackspace", "class SoftKeyBackspace", 1)
harness = r'''
import java.util.*;
class Context {}
interface AttributeSet {}
class View {}
class MotionEvent {
  static final int ACTION_DOWN=0,ACTION_UP=1,ACTION_CANCEL=3;
  final int action;
  MotionEvent(int action){this.action=action;}
  int getActionMasked(){return action;}
}
class Looper { static Looper getMainLooper(){return new Looper();} }
class SystemClock { static long uptimeMillis(){return 70L;} }
class Handler {
  record Item(Handler handler,Runnable callback,Object token,long time){}
  static final List<Item> queue=new ArrayList<>();
  Handler(Looper l){}
  void postAtTime(Runnable r,Object token,long time){queue.add(new Item(this,r,token,time));}
  void postDelayed(Runnable r,long delay){postAtTime(r,null,SystemClock.uptimeMillis()+delay);}
  void removeCallbacksAndMessages(Object token){
    queue.removeIf(i -> i.handler()==this && (token==null || i.token()==token));
  }
  static void flush(){while(!queue.isEmpty()) queue.remove(0).callback().run();}
}
class SettingsStore {
  static final int SOFT_KEY_REPEAT_DELAY=85;
  boolean getBackspaceAcceleration(){return true;}
  boolean isMainLayoutLarge(){return false;}
}
class FakeIME {
  SettingsStore getSettings(){return new SettingsStore();}
  Object getLanguage(){return null;}
  boolean isVoiceInputActive(){return false;}
}
class R { static class string { static final int virtual_key_del=1; } }
class LanguageKind { static boolean isRTL(Object language){return false;} }
class Vibration {
  static int getReleaseVibration(){return 1;}
  static int getNoVibration(){return 0;}
}
class CmdBackspace {
  static int deletes, words, lastRepeat;
  static void deleteText(FakeIME ime,int repeat){deletes++;lastRepeat=repeat;}
  static void deleteWord(FakeIME ime){words++;}
  String getIconTxt(boolean rtl){return "delete";}
}
class BaseSwipeableKey extends View {
  FakeIME tt9=new FakeIME();
  boolean isSwipeable;
  static final float SWIPE_X_THRESHOLD=20;
  BaseSwipeableKey(Context c){}
  BaseSwipeableKey(Context c,AttributeSet a){}
  BaseSwipeableKey(Context c,AttributeSet a,int s){}
  boolean onTouch(View v,MotionEvent e){
    if(e.getActionMasked()==MotionEvent.ACTION_DOWN)return handlePress();
    if(e.getActionMasked()==MotionEvent.ACTION_UP)return handleRelease();
    return false;
  }
  protected void onDetachedFromWindow(){}
  protected boolean allowTwoStepInAccessibility(){return true;}
  protected float getHoldDurationThreshold(){return 500;}
  protected float getSwipeXThreshold(){return SWIPE_X_THRESHOLD;}
  protected float getSwipeYThreshold(){return 20;}
  protected long getAverageSwipeProcessingTime(){return 50;}
  protected boolean handlePress(){return false;}
  protected void handleStartSwipeX(float p,float d){}
  protected void handleSwipeX(float p,float d){}
  protected void handleEndSwipeX(float p,float d){}
  protected void handleHold(){}
  protected boolean handleRelease(){return false;}
  protected float getTitleScale(){return 1;}
  protected int getNoEmojiTitle(){return 0;}
  protected String getTitle(){return "";}
  protected void vibrate(int v){}
  public void render(){}
  void setEnabled(boolean v){}
}
public class BackspaceFixture {
  static int checks;
  static void e(int expected,int actual,String label){
    if(expected!=actual) throw new AssertionError(label+": "+actual);
    checks++;
  }
  static class Key extends SoftKeyBackspace {
    Key(){super(new Context());}
    void action(int code){onTouch(this,new MotionEvent(code));}
    void cancel(){action(MotionEvent.ACTION_CANCEL);}
    void down(){action(MotionEvent.ACTION_DOWN);}
    void up(){action(MotionEvent.ACTION_UP);}
    void detach(){onDetachedFromWindow();}
    void swipe(){handleStartSwipeX(0,25);handleEndSwipeX(0,25);}
    void hold(){handleHold();}
    void virtualTap(){handlePress();handleRelease();}
  }
  public static void main(String[] args){
    Key k=new Key();
    k.down(); k.cancel(); Handler.flush();
    e(0,CmdBackspace.deletes,"canceled down cannot invoke later command");
    k.down(); k.detach(); Handler.flush();
    e(0,CmdBackspace.deletes,"detached key cannot invoke later command");
    k.down(); e(121,(int)Handler.queue.get(0).time(),"unchanged debounce interval"); Handler.flush();
    e(1,CmdBackspace.deletes,"normal delayed down still acts"); k.up();
    k.down(); k.up(); Handler.flush();
    e(2,CmdBackspace.deletes,"quick completed tap retained");
    k.down(); k.up(); k.down(); k.cancel();
    e(1,Handler.queue.size(),"cancel removes only its token"); Handler.flush();
    e(3,CmdBackspace.deletes,"previous completed tap survives");
    k.down(); k.swipe(); k.up(); Handler.flush();
    e(1,CmdBackspace.words,"swipe still requests one word action");
    e(3,CmdBackspace.deletes,"swipe suppresses initial single action");
    k.down(); Handler.flush(); k.cancel();
    e(4,CmdBackspace.deletes,"already completed command does not repeat on cancel");
    k.down(); Handler.flush(); k.hold(); k.cancel(); k.down(); Handler.flush();
    e(0,CmdBackspace.lastRepeat,"local repeat resets after canceled hold"); k.up();
    int before=CmdBackspace.deletes; k.virtualTap(); Handler.flush();
    e(before+1,CmdBackspace.deletes,"virtual accessibility-style tap preserves single command");
    k.down(); k.up(); k.detach(); Handler.flush();
    e(before+1,CmdBackspace.deletes,"detach drops even a waiting quick tap on this key");
    System.out.println(checks+" synthetic backspace debounce cancellation assertions passed.");
  }
}
'''
java = Path(os.environ["JAVA_HOME"]) / "bin" if os.environ.get("JAVA_HOME") else Path("")
with tempfile.TemporaryDirectory() as tmp:
    fixture = Path(tmp, "BackspaceFixture.java")
    fixture.write_text(harness + body, encoding="utf-8")
    subprocess.run([str(java / "javac"), "--release", "17", "-d", tmp, str(fixture)], check=True)
    subprocess.run([str(java / "java"), "-cp", tmp, "BackspaceFixture"], check=True)
