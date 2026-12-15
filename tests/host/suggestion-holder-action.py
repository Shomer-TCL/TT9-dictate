#!/usr/bin/env python3
"""Exercise exact click and hold wiring with synthetic RecyclerView holder positions."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

path = Path(sys.argv[1], "app/src/main/java/io/github/sspanak/tt9/ui/tray/SuggestionsAdapter.java")
src = path.read_text(encoding="utf-8")
body = src[src.index("public class SuggestionsAdapter"):].replace(
    "public class SuggestionsAdapter", "class SuggestionsAdapter", 1)
harness = r'''
import java.util.*;
import java.util.function.Consumer;
@interface NonNull {}
@interface SuppressLint { String value(); }
class Context {}
class Color { static final int TRANSPARENT=0; }
class SpannableString {
  final String value;
  SpannableString(String s){value=s;}
  int length(){return value.length();}
  void setSpan(RelativeSizeSpan s,int a,int b,int f){}
}
class RelativeSizeSpan { RelativeSizeSpan(float f){} }
class View {
  interface Click { void action(View v); }
  interface Hold { boolean action(View v); }
  Click click; Hold hold; Object tag;
  void setOnClickListener(Click c){click=c;}
  void setOnLongClickListener(Hold h){hold=h;}
  void setTag(Object value){tag=value;}
  Object getTag(){return tag;}
  TextView findViewById(int id){return new TextView();}
}
class ViewGroup extends View {}
class TextView extends View {
  void setText(SpannableString s){}
  void setTextColor(int color){}
  void setBackgroundColor(int color){}
}
class LayoutInflater {
  static LayoutInflater from(Context c){return new LayoutInflater();}
  View inflate(int l,ViewGroup p,boolean a){return new View();}
}
class RecyclerView {
  static final int NO_POSITION=-1;
  static class ViewHolder {
    int position=NO_POSITION;
    ViewHolder(View v){}
    int getBindingAdapterPosition(){return position;}
  }
  static abstract class Adapter<T extends ViewHolder> {
    final ArrayList<T> attached = new ArrayList<>();
    public abstract T onCreateViewHolder(ViewGroup p,int t);
    public abstract void onBindViewHolder(T holder,int position);
    public abstract int getItemCount();
    void notifyItemChanged(int i){}
    void notifyDataSetChanged(){attached.forEach(h -> h.position=NO_POSITION);}
    void bind(T h,int p){if(!attached.contains(h))attached.add(h);h.position=p;onBindViewHolder(h,p);}
  }
}
public class HolderFixture {
  static int checks;
  static void c(boolean ok,String label){if(!ok)throw new AssertionError(label);checks++;}
  public static void main(String[] args){
    List<String> items=new ArrayList<>(List.of("synthetic-a","synthetic-b"));
    List<Integer> clicks=new ArrayList<>(), holds=new ArrayList<>();
    SuggestionsAdapter a=new SuggestionsAdapter(new Context(),clicks::add,holds::add,1,2,items);
    SuggestionsAdapter.ViewHolder h=a.onCreateViewHolder(new ViewGroup(),0); a.bind(h,1);
    TextView v=h.suggestionItem;
    items.set(0,"synthetic-c");items.set(1,"synthetic-d");a.resetItems(0);
    v.click.action(v);c(clicks.isEmpty(),"old display must not activate replacement item");
    c(!v.hold.action(v)&&holds.isEmpty(),"invalid hold neither dispatches nor handles");
    a.bind(h,1);v.click.action(v);c(clicks.equals(List.of(1)),"valid rebind dispatches current index");
    c(v.hold.action(v)&&holds.equals(List.of(1)),"valid hold dispatches and is handled");
    a.setSelection(0);v.click.action(v);c(clicks.equals(List.of(1,1)),"selection refresh keeps valid binding");
    items.remove(1);v.click.action(v);c(clicks.size()==2,"out-of-range binding ignored");
    c(!v.hold.action(v)&&holds.size()==1,"out-of-range hold ignored");
    h.position=-1;v.click.action(v);c(clicks.size()==2,"detached or unbound holder ignored");
    System.out.println(checks+" synthetic suggestion holder assertions passed.");
  }
}
'''
java = Path(os.environ["JAVA_HOME"]) / "bin" if os.environ.get("JAVA_HOME") else Path("")
with tempfile.TemporaryDirectory() as tmp:
    fixture = Path(tmp, "HolderFixture.java")
    fixture.write_text(harness + body, encoding="utf-8")
    subprocess.run([str(java / "javac"), "--release", "17", "-d", tmp, str(fixture)], check=True)
    subprocess.run([str(java / "java"), "-cp", tmp, "HolderFixture"], check=True)
