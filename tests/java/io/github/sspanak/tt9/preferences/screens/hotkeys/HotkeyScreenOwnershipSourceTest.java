package io.github.sspanak.tt9.preferences.screens.hotkeys;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.regex.Pattern;

/** Ownership source guard; this does not create Android views or activity instances. */
public final class HotkeyScreenOwnershipSourceTest {
	public static void main(String[] args) throws Exception {
		String screen = Files.readString(Path.of(args[0]));
		String row = Files.readString(Path.of(args[1]));
		if (Pattern.compile("\\bstatic\\b[^;\\n]*\\bPreferenceHotkey\\b").matcher(screen).find()) {
			throw new AssertionError("HotkeysScreen must not retain context-bearing preferences in static fields");
		}
		if (row.contains("HotkeysScreen.hotkeys") ||
			!row.contains("PreferenceManager manager = getPreferenceManager()") ||
			!row.contains("manager == null ? null : manager.findPreference(otherFunctionId)")) {
			throw new AssertionError("Reassignment must resolve its peer using its attached preference manager");
		}
		if (!screen.contains("ArrayList<PreferenceHotkey> hotkeys = createOptions()") ||
			!screen.contains("activity, hotkeys)).enableClickHandler()")) {
			throw new AssertionError("Reset must refresh this screen's returned rows");
		}
		System.out.println("3 hotkey screen ownership source assertions passed");
	}
}
