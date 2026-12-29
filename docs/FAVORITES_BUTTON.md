# Catching the Favorites button in your app

On the Shomer ROM the Favorites button is the key **F11** (`KeyEvent.KEYCODE_F11`, 141). No ROM change is needed
to use it. What happens on a press depends on where the user is:

| Where | What happens |
|---|---|
| In a text box, also when the keyboard is not showing yet | Dictation. Apps don't get the press. |
| Your app is open, no text box | Your app gets F11 (way 1). |
| Anywhere else, screen on and unlocked | Apps signed with the Shomer key get a signal, even when closed (way 2). |
| Lock screen, or screen off | Nothing. |

The user can also pick one app for the button to open: Settings > Keypad & flip > Favorites button opens.
It is "nothing" until they choose.

## Way 1: your app is open (any app)

```kotlin
override fun onKeyDown(keyCode: Int, event: KeyEvent): Boolean {
    if (keyCode == KeyEvent.KEYCODE_F11) {
        if (event.repeatCount == 0) doMyThing()
        return true
    }
    return super.onKeyDown(keyCode, event)
}
```

Add this tag too. It says "while I'm open, the button is mine", so the signal isn't sent and the
user's chosen app doesn't open on top of you:

```xml
<application ...>
    <meta-data android:name="com.shomer.favorites.HANDLES_KEY" android:value="true" />
</application>
```

Without the tag your app still gets F11, but the signal and the chosen app happen as well.
Your app needs a screen people can open (a `MAIN` activity) for the keyboard to see the tag.

## Way 2: your app is closed (apps signed with the Shomer key)

In the manifest:

```xml
<uses-permission android:name="com.shomer.permission.FAVORITES_BUTTON" />

<application ...>
    <receiver
        android:name=".FavoritesReceiver"
        android:exported="true"
        android:permission="com.shomer.permission.FAVORITES_BUTTON">
        <intent-filter>
            <action android:name="com.shomer.action.FAVORITES_BUTTON" />
        </intent-filter>
    </receiver>
</application>
```

In the code:

```kotlin
class FavoritesReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        // Runs once per press, for up to about 10 seconds. The signal carries nothing else.
    }
}
```

- An app signed with any other key never gets it: Android checks the signature.
- `android:permission` on the receiver makes sure only the keyboard can send it to you.
- Eligible apps get the press signal after the selected app launch is requested. The signal is skipped if the device locks or sleeps in between; receivers must not depend on running before the selected app starts. Agree on one app that acts.
- Android doesn't let a closed app put a screen up from here. To open your app with the button,
  choose it in Settings, or show a notification.
- Install the Shomer keyboard first (it is part of the ROM): it is what defines the permission.

## Good to know

- It works while the Shomer keyboard is the phone's keyboard.
- The button never opens a browser, the stock Settings or the other apps the Shomer home screen hides.
- The code is `FavoritesButton.java` and `FavoritesRules.java` in `patch/futo.patch`.
