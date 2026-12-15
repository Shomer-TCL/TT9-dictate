package io.github.sspanak.tt9.ui.dialogs;

import java.util.Objects;

final class LanguageShortcutTest {
	private static void equal(String expected, String actual) {
		if (!Objects.equals(expected, actual)) throw new AssertionError(expected + " != " + actual);
	}

	public static void main(String[] args) {
		for (int row = 0; row < 9; row++) equal((row + 1) + ". ", LanguageShortcut.label(row, true));
		equal(null, LanguageShortcut.label(9, true));
		equal(null, LanguageShortcut.label(99, true));
		equal(null, LanguageShortcut.label(0, false));
		System.out.println("12 language shortcut assertions passed");
	}
}
