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
- **Hold F11 to dictate.** The ROM maps the phone's Favorites button to F11. Holding it starts dictation with the built-in model;
  a matching release inserts the completed transcript into the same editor. Capture is capped at 30 seconds;
  an interrupted hold or editor change discards it. Dictation is disabled in password and private fields.
  The TCL keycode 292 is caught too.
- **Default layout "Suggestion list only"** on phones with a hardware keypad.
- **Focus outline in Settings.** The settings row that has the D-pad focus gets an accent outline, so it is easy to see on the
  small screen. Moving between rows (one row per press), OK and the number-key shortcuts stay upstream's.
- **Shomer modern-1 look** ([`apply_theme.sh`](.github/scripts/apply_theme.sh), its own commit after the patch commit): the keyboard,
  Settings and dialogs use the dark slate palette (#0B0E13 / #161B22) with one blue accent (#3D8BFF); the focused settings row
  gets a 2dp blue outline and a lighter fill. Colours and focus only.
- **English, Hebrew and Yiddish only.** All other language definitions, dictionaries and n-grams are removed at build time.
- A bundled root certificate (`patch/binaries/cert.der`, The Security Appliance) is trusted for model downloads, so they work
  behind that filter.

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
The manual workflow is for verification and unsigned artifacts only. GitHub Actions are currently off.
Signing and any publication are separate, human-approved steps after device and distribution review.

The build verifies the pinned Whistle download. The CMake step also verifies the pinned ARM
Cactus Needle archive. These integrity checks do not grant redistribution rights.

## Before signing or distributing

- On a spare 32-bit Flip 2, verify that a short Favorites/F11 hold inserts text once, key repeat doesn’t
  start a second recording, and a long hold stops at the recording limit.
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
