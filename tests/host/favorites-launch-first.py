#!/usr/bin/env python3
"""Exercise the actual Favorites launch class with recorded Android calls and a queued Looper."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

src = Path(sys.argv[1], "app/src/main/java/io/github/sspanak/tt9/ime/favorites")
button = (src / "FavoritesButton.java").read_text(encoding="utf-8")
rules = (src / "FavoritesRules.java").read_text(encoding="utf-8")
button = button[button.index("public final class FavoritesButton"):].replace(
    "public final class FavoritesButton", "final class FavoritesButton", 1)
rules = rules[rules.index("final class FavoritesRules"):]
harness = r'''
import java.util.*;
public class FavoritesFixture {
    static int checks;
    static void check(boolean value,String label) {
        if (!value) throw new AssertionError(label);
        checks++;
    }
    static void events(Context ctx,String... expected) {
        check(ctx.events.equals(List.of(expected)), "actual "+ctx.events+" expected "+List.of(expected));
    }
    static void pending(int count) { check(Handler.queue.size()==count,"pending signals"); }
    static final String camera="com.shomer.camera";
    static void signalOnly(Context ctx,String front,String... before) {
        ctx.press(front); events(ctx,before); pending(1); Handler.drain();
        var all=new ArrayList<>(List.of(before)); all.addAll(List.of("receivers","signal:listener.one","signal:listener.two"));
        events(ctx,all.toArray(String[]::new)); pending(0);
    }
    public static void main(String[] args) {
        Context ctx=new Context();
        ctx.press("home");
        events(ctx,"front:home","choice","browser:"+camera,"resolve:"+camera,"launch:"+camera);
        pending(1); Handler.drain();
        events(ctx,"front:home","choice","browser:"+camera,"resolve:"+camera,"launch:"+camera,
            "receivers","signal:listener.one","signal:listener.two"); pending(0);
        // No choice, forbidden choice, and chosen app already in front avoid needless browser discovery.
        ctx=new Context(); ctx.chosen=null; signalOnly(ctx,"home","front:home","choice");
        ctx=new Context(); ctx.chosen=""; signalOnly(ctx,"home","front:home","choice");
        ctx=new Context(); ctx.chosen="com.android.chrome"; signalOnly(ctx,"home","front:home","choice");
        ctx=new Context(); signalOnly(ctx,camera,"front:"+camera,"choice");
        ctx=new Context(); ctx.browser=true; signalOnly(ctx,"home","front:home","choice","browser:"+camera);
        ctx=new Context(); ctx.missing=true; signalOnly(ctx,"home","front:home","choice","browser:"+camera,"resolve:"+camera);
        ctx=new Context(); ctx.handles=true; ctx.press("tag"); events(ctx,"front:tag"); pending(0);
        ctx=new Context(); ctx.power.interactive=false; ctx.press("home"); events(ctx); pending(0);
        ctx=new Context(); ctx.lock.locked=true; ctx.press("home"); events(ctx); pending(0);
        ctx=new Context(); ctx.press("home"); ctx.lock.locked=true; Handler.drain();
        events(ctx,"front:home","choice","browser:"+camera,"resolve:"+camera,"launch:"+camera); pending(0);
        ctx=new Context(); ctx.press("home"); ctx.power.interactive=false; Handler.drain();
        events(ctx,"front:home","choice","browser:"+camera,"resolve:"+camera,"launch:"+camera); pending(0);
        ctx=new Context(); ctx.failLaunch=true; ctx.press("home"); pending(1); Handler.drain();
        events(ctx,"front:home","choice","browser:"+camera,"resolve:"+camera,"launch:"+camera,
            "receivers","signal:listener.one","signal:listener.two"); pending(0);
        ctx=new Context(); ctx.failSignal=true; ctx.press("home"); Handler.drain();
        events(ctx,"front:home","choice","browser:"+camera,"resolve:"+camera,"launch:"+camera,
            "receivers","signal:listener.one"); pending(0);
        // The key handler calls once per physical DOWN: two distinct calls retain two independent signals.
        ctx=new Context(); ctx.chosen=null; ctx.press("home"); ctx.press("home"); pending(2); Handler.drain();
        events(ctx,"front:home","choice","front:home","choice","receivers","signal:listener.one",
            "signal:listener.two","receivers","signal:listener.one","signal:listener.two"); pending(0);
        // An unknown front still validates the current setting and opens the allowed app.
        ctx=new Context(); ctx.press(null); Handler.drain();
        events(ctx,"choice","browser:"+camera,"resolve:"+camera,"launch:"+camera,"receivers",
            "signal:listener.one","signal:listener.two"); pending(0);
        System.out.println(checks+" Favorites key launch-priority assertions passed");
    }
}
@interface NonNull {}
@interface Nullable {}
class Logger {
    static void d(String tag, String message) {}
    static void e(String tag, String message) {}
}
class Looper { static Looper getMainLooper() { return new Looper(); } }
class Handler {
    static final Queue<Runnable> queue = new ArrayDeque<>();
    Handler(Looper looper) {}
    boolean post(Runnable runnable) { queue.add(runnable); return true; }
    static void drain() { while (!queue.isEmpty()) queue.remove().run(); }
}
class PowerManager {
    boolean interactive = true;
    boolean isInteractive() { return interactive; }
}
class KeyguardManager {
    boolean locked;
    boolean isKeyguardLocked() { return locked; }
}
class Uri { static Uri parse(String value) { return new Uri(); } }
class ActivityNotFoundException extends RuntimeException {}
record ComponentName(String packageName, String name) {}
class Intent {
    static final String ACTION_MAIN="main", ACTION_VIEW="view", CATEGORY_LAUNCHER="launcher",
        CATEGORY_BROWSABLE="browsable";
    static final int FLAG_INCLUDE_STOPPED_PACKAGES=1, FLAG_RECEIVER_FOREGROUND=2,
        FLAG_ACTIVITY_NEW_TASK=4, FLAG_ACTIVITY_RESET_TASK_IF_NEEDED=8;
    final String action;
    String category, app;
    int flags;
    ComponentName component;
    Intent(String action) { this.action=action; }
    Intent(String action, Uri uri) { this(action); }
    Intent(Intent other) {
        this(other.action); category=other.category; app=other.app;
        flags=other.flags; component=other.component;
    }
    Intent addFlags(int more) { flags |= more; return this; }
    Intent addCategory(String value) { category=value; return this; }
    Intent setPackage(String value) { app=value; return this; }
    Intent setComponent(ComponentName value) { component=value; return this; }
}
class Bundle {
    boolean tag;
    boolean getBoolean(String name, boolean fallback) {
        if (!FavoritesButton.HANDLES_KEY.equals(name)) throw new AssertionError(name);
        return tag;
    }
}
class ApplicationInfo { Bundle metaData = new Bundle(); }
class ActivityInfo {
    String packageName, name;
    ActivityInfo(String p, String n) { packageName=p; name=n; }
}
class IntentFilter { int countDataAuthorities() { return 0; } }
class ResolveInfo {
    final ActivityInfo activityInfo;
    final IntentFilter filter;
    ResolveInfo(String p, String name) { activityInfo=new ActivityInfo(p,name); filter=new IntentFilter(); }
}
class PackageManager {
    static final int GET_META_DATA=1, MATCH_ALL=2, GET_RESOLVED_FILTER=4;
    static class NameNotFoundException extends Exception {}
    final Context ctx;
    PackageManager(Context ctx) { this.ctx=ctx; }
    ApplicationInfo getApplicationInfo(String app,int opts) throws NameNotFoundException {
        ctx.events.add("front:"+app);
        ApplicationInfo info=new ApplicationInfo(); info.metaData.tag=ctx.handles; return info;
    }
    List<ResolveInfo> queryBroadcastReceivers(Intent intent,int flags) {
        ctx.events.add("receivers");
        if (ctx.dispatching) throw new AssertionError("receiver discovery blocked the physical key");
        if (!FavoritesButton.ACTION.equals(intent.action)) throw new AssertionError("wrong signal action");
        return List.of(new ResolveInfo("listener.one","Receiver"), new ResolveInfo("listener.two","Receiver"));
    }
    List<ResolveInfo> queryIntentActivities(Intent intent,int flags) {
        ctx.events.add("browser:"+intent.app);
        if (!Intent.ACTION_VIEW.equals(intent.action) || !Intent.CATEGORY_BROWSABLE.equals(intent.category))
            throw new AssertionError("browser validation changed");
        return ctx.browser ? List.of(new ResolveInfo(intent.app,"Browser")) : List.of();
    }
    ResolveInfo resolveActivity(Intent intent,int flags) {
        ctx.events.add("resolve:"+intent.app);
        if (!Intent.ACTION_MAIN.equals(intent.action) || !Intent.CATEGORY_LAUNCHER.equals(intent.category))
            throw new AssertionError("launch resolution changed");
        return ctx.missing ? null : new ResolveInfo(intent.app,"Main");
    }
}
class Settings {
    static class Secure {
        static String getString(Context ctx,String key) {
            if (!FavoritesButton.CHOSEN_APP.equals(key)) throw new AssertionError(key);
            ctx.events.add("choice"); return ctx.chosen;
        }
    }
}
class Context {
    final List<String> events = new ArrayList<>();
    final PowerManager power = new PowerManager();
    final KeyguardManager lock = new KeyguardManager();
    final PackageManager pm = new PackageManager(this);
    String chosen="com.shomer.camera";
    boolean browser, missing, handles, dispatching, failLaunch, failSignal;
    <T> T getSystemService(Class<T> c) {
        return c.cast(c == PowerManager.class ? power : lock);
    }
    Context getContentResolver() { return this; }
    PackageManager getPackageManager() { return pm; }
    void startActivity(Intent intent) {
        if (!dispatching) throw new AssertionError("chosen launch was deferred");
        if (intent.component == null || !chosen.equals(intent.component.packageName())
            || !"Main".equals(intent.component.name()) ||
            intent.flags != (Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED))
            throw new AssertionError("explicit launch or task flags changed");
        events.add("launch:"+intent.component.packageName());
        if (failLaunch) throw new IllegalStateException("synthetic start failure");
    }
    void sendBroadcast(Intent intent,String permission) {
        if (dispatching) throw new AssertionError("broadcast blocked the physical key");
        if (!FavoritesButton.PERMISSION.equals(permission) || intent.component == null ||
            intent.flags != (Intent.FLAG_INCLUDE_STOPPED_PACKAGES | Intent.FLAG_RECEIVER_FOREGROUND))
            throw new AssertionError("receiver permission/explicit signal/flags changed");
        events.add("signal:"+intent.component.packageName());
        if (failSignal) throw new IllegalStateException("synthetic receiver failure");
    }
    void press(String front) {
        dispatching=true;
        try { FavoritesButton.onPress(this,front); }
        finally { dispatching=false; }
    }
}

'''
java = Path(os.environ["JAVA_HOME"], "bin", "java") if os.environ.get("JAVA_HOME") else "java"
with tempfile.TemporaryDirectory() as tmp:
    fixture = Path(tmp, "FavoritesFixture.java")
    fixture.write_text(harness + "\n" + button + "\n" + rules, encoding="utf-8")
    subprocess.run([str(java), str(fixture)], check=True)
