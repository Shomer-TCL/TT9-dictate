# Shomer Keyboard

The T9 keyboard of the Shomer ROM for the TCL Flip 2 (4058G, Android 11, keypad, no touch screen).
It is [Traditional T9](https://github.com/sspanak/tt9) by sspanak with offline voice input added.

- **Package name:** `com.shomer.keyboard` (the Java package stays upstream's `io.github.sspanak.tt9`, so the patch keeps
  applying to new upstream releases)
- **Input method id:** `com.shomer.keyboard/io.github.sspanak.tt9.ime.TraditionalT9`

This repository is not an app tree. It holds [`patch/futo.patch`](patch/futo.patch) and the scripts that apply it to an
upstream `sspanak/tt9` release tag.

## What the patch adds to Traditional T9

- **Offline voice input.** whisper.cpp runs FUTO's ACFT Whisper models, and the Whistle model by Cactus Compute is built into
  the APK. Settings gets a "Voice input model" choice and a "Model status" row. A Whisper model is downloaded from FUTO's servers
  when it is picked or when dictation needs a fallback that is not installed. Dictation itself processes audio on the device.
  The download is kept only if its SHA-256 matches. The app asks for `INTERNET` (those downloads) and
  `BLUETOOTH` / `BLUETOOTH_CONNECT` (headset microphones).
- **Hold F11 to dictate.** The ROM maps the phone's Favorites button to F11. Holding it in a text box starts
  dictation, also when the keyboard is not showing yet; the text is written while you speak, in pieces: at the first short pause after 3 to 5 seconds, or by 9 seconds without one.
  Letting go writes the rest. It stops by itself after 15 seconds of silence or 10 minutes. An interrupted hold or editor
  change drops only what is not written yet. Dictation is disabled in password and private fields.
  Each piece is first checked for a voice: silence, hiss and key clicks never reach the speech model, because models write
  "Thank you." for them. A closing phrase like that is dropped only when the recording holds no clear voice, never by its words alone.
  The TCL keycode 292 is caught too. Settings > Debug > Dictation Speed shows how long the phone took (times only, no words).
- **Favorites outside a text box** goes to the apps: see [docs/FAVORITES_BUTTON.md](docs/FAVORITES_BUTTON.md).
- **No empty bar.** TCL's Android puts 30 empty pixels under every keyboard window; the keyboard takes them away.
- **Default layout "Suggestion list only"** on phones with a hardware keypad.
- **Focus outline in Settings.** The settings row that has the D-pad focus gets an accent outline, so it is easy to see on the
  small screen. Moving between rows (one row per press), OK and the number-key shortcuts stay upstream's.
- **Shomer light and dark looks** ([`apply_theme.sh`](.github/scripts/apply_theme.sh), its own commit after the patch commit): the
  keyboard, Settings and dialogs have a light look (bluish white, blue accent) and a dark one (slate, blue accent). The Theme row in
  Settings > Appearance has Follow system (the default), Shomer Light, Shomer Dark, and every upstream colour scheme. The focused
  row gets a 2dp outline and a fill. Colours and focus only.
- **English, Hebrew and Yiddish only.** All other language definitions, dictionaries and n-grams are removed at build time.
- A bundled root certificate (`patch/binaries/cert.der`, The Security Appliance) is trusted for model downloads, so they work
  behind that filter.

## ROM requirements

- Use the `com.shomer.keyboard` install package and select
  `com.shomer.keyboard/io.github.sspanak.tt9.ime.TraditionalT9` in Android's keyboard settings.
  The upstream Java namespace is unchanged. Normal use does not require platform signing or a
  `privapp-permissions` XML entry. Android binds the exported IME through its protected
  `BIND_INPUT_METHOD` service gate; it is not an additional permission grant to the app.
  Only one thing needs the platform signature: opening the app chosen for the Favorites button
  (`START_ACTIVITIES_FROM_BACKGROUND`).
- The reviewed Flip 2 build includes 32-bit **armeabi-v7a** native voice code. Use an Android build with
  32-bit ARM application support (API 24+); a 64-bit-only install cannot substitute for it. The APK
  selected here is the upstream **Full** build flavor with the reviewed Shomer patch, not a Lite or
  Premium release. Different upstream flavor names do not clear the voice, native, or dictionary
  redistribution terms.
- Map the physical Favorites button to F11 if you want hold-to-dictate on the ROM. The patch also
  handles the reported TCL keycode 292; verify the actual keypad and lid behavior on your firmware.
  Voice use requires normal microphone permission and, for a supported headset on appropriate Android
  versions, Bluetooth access. Do not blanket-grant microphone, background audio, or input-method
  privileges. Users can leave voice disabled and still use ordinary T9.

## Build a review artifact

The build is pinned to upstream Traditional T9 v65.0, commit
`06b127ed31d97370ccb5733039cdc67505dc8b5a`. Start with a clean checkout at that exact commit.
Use JDK 21, the Android SDK, NDK 28.2.13676358 and CMake 3.22.1.

```sh
git clone --filter=blob:none https://github.com/sspanak/tt9.git tt9
git -C tt9 checkout --detach 06b127ed31d97370ccb5733039cdc67505dc8b5a
bash TT9-dictate/.github/scripts/build_reviewed.sh "$PWD/tt9" "$PWD/tt9-unsigned"
```

This produces an **unsigned** candidate and build evidence, not a release. Review upstream or patch changes
as source changes; a conflict or test failure is a stop, not permission to rewrite the patch automatically.
The separate **Android end-to-end checks** workflow uses the same pinned preparation and host tests,
builds the Full debug variant, and selects TT9 on a fresh Android 11 emulator with 32-bit ARM translation.
It types synthetic text, dictates a synthetic recording longer than a minute (there is no microphone on
the emulator), presses the Favorites button with small test apps, imitates TCL's empty bar, and dictates silence, noises and
real recordings of people saying thank you. No account or network access at
runtime, and no retained or published APK. The normal debug build uses the runner's test key, never a
release key. Release signing and distribution remain manual and separate after device and license review.

The build verifies the pinned Whistle download. The CMake step also verifies the pinned ARM
Cactus Needle archive. These integrity checks do not grant redistribution rights.

## Before signing or distributing

- On a spare 32-bit Flip 2, verify that a short Favorites/F11 hold inserts text once, key repeat doesn’t
  start a second recording, and a long hold writes piece by piece and stops after a long silence.
- With test text, verify the microphone stops when you close the lid, hide or switch keyboards,
  change the focused editor, or switch to a password/PIN field. An interrupted recording must not
  insert text into the next editor. Repeat with the built-in mic and a Bluetooth headset.
- Verify a fresh install and an upgrade with the intended signing certificate. Verify voice input in
  airplane mode using the built-in model; also test missing/denied microphone permission and model errors.
- Resolve the FUTO-derived voice bridge, native Needle artifact, and Hebrew dictionary distribution
  terms in [NOTICE](NOTICE) before bundling or posting a release. A successful build is not license clearance.

## Credits

- [sspanak/tt9](https://github.com/sspanak/tt9), Traditional T9, by sspanak and contributors.
- [JMTDI/tt9-futo](https://github.com/JMTDI/tt9-futo), where this patch began.
- [whisper.cpp / ggml](https://github.com/ggml-org/whisper.cpp) (MIT), vendored in the patch.
- [FUTO](https://github.com/futo-org) for the ACFT Whisper models and the voice-input app the bridge follows.
- [Whistle](https://huggingface.co/Cactus-Compute/whistle) by Cactus Compute.

## License

Traditional T9 is licensed under the Apache License 2.0; the full text is in [LICENSE](LICENSE). Third-party parts and their
licenses (including the FUTO-derived voice code, which is under a non-open-source license, and the dictionaries) are listed in
[NOTICE](NOTICE).

Not affiliated with or endorsed by sspanak, FUTO or Cactus Compute.
