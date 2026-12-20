package io.github.sspanak.tt9.ui;
import static io.github.sspanak.tt9.ui.SettingsNumberTap.Result.*;
class SettingsNumberTapTest {
 static void eq(Object a,Object b){if(a!=b)throw new AssertionError(a+" != "+b);}
 static SettingsNumberTap.Result tap(SettingsNumberTap g,int k,int d,long t,boolean canceled) {
  g.down(k,d,t);return g.up(k,d,t,t+20,canceled);
 }
 public static void main(String[] args) throws Exception {
  SettingsNumberTap g=new SettingsNumberTap();
  eq(tap(g,2,1,100,false),SELECT);
  eq(tap(g,2,1,300,false),ACTIVATE);
  eq(tap(g,2,1,400,false),SELECT);
  eq(tap(g,2,1,1500,false),SELECT);
  eq(tap(g,2,2,1700,false),SELECT);
  eq(tap(g,2,2,1800,true),NONE);
  eq(tap(g,2,2,1900,false),SELECT);
  g.reset();
  eq(tap(g,2,2,2000,false),SELECT);
  g.down(2,2,2200);
  eq(g.up(2,2,2000,2220,false),NONE);
  eq(g.up(2,2,2200,2220,false),ACTIVATE);
  eq(g.up(2,2,2200,2220,false),NONE);
  eq(tap(g,2,2,2300,false),SELECT);
  g.down(2,2,2400);
  eq(g.up(2,2,2400,4001,false),NONE);
  eq(tap(g,2,2,4100,false),SELECT);
  // Replacing the visible screen clears both the armed option and an in-flight press.
  g.down(2,2,4200);
  g.reset();
  eq(g.up(2,2,4200,4220,false),NONE);
  eq(tap(g,2,2,4300,false),SELECT);
  if (args.length > 0) {
   String activity = java.nio.file.Files.readString(java.nio.file.Path.of(args[0]));
   String screen = activity.split("private void displayScreen",2)[1].split("transaction.commit",2)[0];
   if (!screen.contains("setOptionsCount(screen::getPreferenceCount);") ||
       screen.contains("getOptionsCount =")) {
    throw new AssertionError("Screen replacement must clear any prior numbered shortcut");
   }
  }
  System.out.println("16 settings tap assertions passed");
 }
}
