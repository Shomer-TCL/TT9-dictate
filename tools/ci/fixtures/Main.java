package com.shomer.test;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.text.Editable;
import android.text.InputType;
import android.text.TextWatcher;
import android.util.Log;
import android.view.Gravity;
import android.view.KeyEvent;
import android.view.WindowManager;
import android.widget.EditText;
import android.widget.TextView;

/** Test only: a screen without a text box that logs the Favorites key and signal, and one with a text box. */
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

	/** A text box that logs what is in it. */
	public static class Field extends Activity {
		@Override protected void onCreate(Bundle state) {
			super.onCreate(state);
			EditText field = new EditText(this);
			// --ez password true: a private field. --ez hidden true: the box has the focus, but nobody asked for the keyboard.
			boolean password = getIntent().getBooleanExtra("password", false);
			boolean hidden = getIntent().getBooleanExtra("hidden", false);
			field.setInputType(InputType.TYPE_CLASS_TEXT
				| (password ? InputType.TYPE_TEXT_VARIATION_PASSWORD : InputType.TYPE_TEXT_FLAG_MULTI_LINE));
			field.setGravity(Gravity.TOP);
			field.addTextChangedListener(new TextWatcher() {
				@Override public void beforeTextChanged(CharSequence text, int start, int count, int after) {}
				@Override public void onTextChanged(CharSequence text, int start, int before, int count) {}
				@Override public void afterTextChanged(Editable text) {
					Log.i("FieldTest", "[" + text.toString().replace('\n', '|') + "]");
				}
			});
			setContentView(field);
			getWindow().setSoftInputMode((hidden ? WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_HIDDEN
				: WindowManager.LayoutParams.SOFT_INPUT_STATE_ALWAYS_VISIBLE)
				| WindowManager.LayoutParams.SOFT_INPUT_ADJUST_RESIZE);
			field.requestFocus();
		}
	}

	public static class Receiver extends BroadcastReceiver {
		@Override public void onReceive(Context context, Intent intent) {
			Log.i("FavTest", "signal " + context.getPackageName());
		}
	}
}
