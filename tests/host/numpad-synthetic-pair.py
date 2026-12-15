#!/usr/bin/env python3
"""Run the exact shipped numeric soft-key class against timed synthetic event handlers."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

src = Path(sys.argv[1], "app/src/main/java/io/github/sspanak/tt9/ui/main/keys/SoftKeyNumberNumpad.java").read_text()
body = src[src.index("public class SoftKeyNumberNumpad"):].replace(
    "public class SoftKeyNumberNumpad", "class SoftKeyNumberNumpad", 1)
harness = r'''
import java.util.*;
@interface NonNull {}
@interface Nullable {}
class Context {}
interface AttributeSet {}
class SparseArray<T> {
  final Map<Integer,T> values=new HashMap<>();
  void put(int k,T v){values.put(k,v);}
  T get(int k,T fallback){return values.getOrDefault(k,fallback);}
}
class R { static class id {
  static final int soft_key_0=10,soft_key_200=20,soft_key_1=11,soft_key_2=12,soft_key_3=13,
    soft_key_4=14,soft_key_5=15,soft_key_6=16,soft_key_7=17,soft_key_8=18,soft_key_9=19;
} }
class SettingsStore {
  int getKeyBackgroundColor(){return 0;}
  int getKeyBorderColor(){return 0;}
  int getKeyCornerElementColor(){return 0;}
  int getKeyRippleColor(){return 0;}
  int getKeyTextColor(){return 0;}
}
class Key {
  static int numberToCode(SettingsStore s,int n){return s!=null && n>=0 ? n+7 : -1;}
  static int numberToCode(int n){return n+7;}
}
class KeyEvent {
  static final int ACTION_DOWN=0,ACTION_UP=1;
  static long clock=100;
  final int action,code,device;
  final long downTime;
  KeyEvent(int a,int c){this(a,c,-1,clock);}
  KeyEvent(int a,int c,int d,long t){action=a;code=c;device=d;downTime=t;}
  static KeyEvent changeAction(KeyEvent from,int action){return new KeyEvent(action, from.code,from.device,from.downTime);}
  boolean samePress(KeyEvent other){return code==other.code && device==other.device && downTime==other.downTime;}
}
class LanguageKind { static boolean isArabicBased(Language l){return false;} }
class Language { String getKeyNumeral(int n){return ""+n;} }
interface Command { String getId(); }
class NullCommand implements Command { public String getId(){return "";} }
class CommandCollection {
  static final String COLLECTION_HOTKEYS="";
  static Command getByHotkey(SettingsStore s,int n){return new NullCommand();}
  static Command getById(String s,String id){return new NullCommand();}
}
class Vibration { static int getHoldVibration(){return 0;} }
class IME {
  KeyEvent down,up;
  boolean held;
  int holds,shorts;
  SettingsStore getSettings(){return new SettingsStore();}
  boolean isInputModeNumeric(){return false;}
  Language getLanguage(){return null;}
  void onKeyLongPress(int code,KeyEvent e){held=true;holds++;down=e;KeyEvent.clock+=3;}
  void onKeyDown(int code,KeyEvent e){held=false;down=e;KeyEvent.clock+=2;}
  void onKeyUp(int code,KeyEvent e){up=e;if(!held||!down.samePress(e))shorts++;}
}
class BaseSwipeableKey {
  IME tt9 = new IME();
  int backgroundColor,borderColor,cornerElementColor,rippleColor,centralIconColor,textColor;
  static final int ICON_POSITION_TOP_RIGHT=1;
  int id=R.id.soft_key_2;
  int stops;
  BaseSwipeableKey(Context c){}
  BaseSwipeableKey(Context c,AttributeSet a){}
  BaseSwipeableKey(Context c,AttributeSet a,int i){}
  void initColors(SettingsStore s){}
  protected void handleHold(){}
  protected boolean handleRelease(){return false;}
  protected void preventRepeat(){stops++;}
  boolean validateTT9Handler(){return tt9!=null;}
  void vibrate(int type){}
  int getId(){return id;}
  void resetIconCache(){}
  protected float getCornerElementScale(int position){return 1;}
  float getScreenSizeScale(){return 1;}
}
public class NumpadPairFixture {
  static int checks=0;
  static void c(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;}
  public static void main(String[] args) {
    SoftKeyNumberNumpad longKey=new SoftKeyNumberNumpad(new Context());
    longKey.handleHold();
    c(longKey.tt9.holds==1,"one hold");
    c(longKey.tt9.shorts==0,"held release should not leak a short action");
    c(longKey.tt9.down.samePress(longKey.tt9.up),"hold preserves synthetic press identity");
    c(longKey.tt9.down.action==KeyEvent.ACTION_DOWN&&longKey.tt9.up.action==KeyEvent.ACTION_UP,"hold action phases");
    c(longKey.stops==1,"still stops repeat");
    SoftKeyNumberNumpad tap=new SoftKeyNumberNumpad(new Context());
    c(tap.handleRelease(),"ordinary tap handled");
    c(tap.tt9.holds==0&&tap.tt9.shorts==1,"one short action");
    c(tap.tt9.down.samePress(tap.tt9.up),"tap preserves synthetic press identity");
    c(tap.tt9.down.action==KeyEvent.ACTION_DOWN&&tap.tt9.up.action==KeyEvent.ACTION_UP,"tap action phases");
    tap.id=99;
    c(!tap.handleRelease(),"invalid key not handled");
    tap.handleHold();
    c(tap.tt9.holds==0&&tap.tt9.shorts==1,"invalid key dispatches nothing");
    tap.tt9=null;
    c(!tap.handleRelease(),"missing handler not handled");
    System.out.println(checks+" synthetic numpad paired-event assertions passed.");
  }
}
'''
java = Path(os.environ["JAVA_HOME"]) / "bin" if os.environ.get("JAVA_HOME") else Path("")
with tempfile.TemporaryDirectory() as tmp:
    fixture = Path(tmp, "NumpadPairFixture.java")
    fixture.write_text(harness + body, encoding="utf-8")
    subprocess.run([str(java / "javac"), "--release", "17", "-d", tmp, str(fixture)], check=True)
    subprocess.run([str(java / "java"), "-cp", tmp, "NumpadPairFixture"], check=True)
