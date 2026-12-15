package io.github.sspanak.tt9.ui;
import static io.github.sspanak.tt9.ui.SettingsNumberTap.Result.*;
class SettingsNumberTapTest {
 static void eq(Object a,Object b){if(a!=b)throw new AssertionError(a+" != "+b);}
 static SettingsNumberTap.Result tap(SettingsNumberTap g,int k,int d,long t,boolean canceled) {
  g.down(k,d,t);return g.up(k,d,t,t+20,canceled);
 }
 public static void main(String[] args){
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
  System.out.println("14 settings tap assertions passed");
 }
}
