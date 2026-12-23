package com.shomer.test;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.util.Log;
import android.view.KeyEvent;
import android.widget.TextView;

/** Test only: an app without a text box that logs the Favorites key and the Favorites signal. */
public class Main extends Activity {
	@Override protected void onCreate(Bundle state) {
		super.onCreate(state);
		TextView text = new TextView(this);
		text.setText("Test app " + getPackageName());
		text.setFocusable(true);
		setContentView(text);
	}

	@Override public boolean onKeyDown(int code, KeyEvent event) {
		if (code != KeyEvent.KEYCODE_F11) return super.onKeyDown(code, event);
		if (event.getRepeatCount() == 0) Log.i("FavTest", "key " + getPackageName());
		return true;
	}

	public static class Receiver extends BroadcastReceiver {
		@Override public void onReceive(Context context, Intent intent) {
			Log.i("FavTest", "signal " + context.getPackageName());
		}
	}
}
