package io.github.sspanak.tt9.preferences.screens.hotkeys;

import static io.github.sspanak.tt9.preferences.screens.hotkeys.HotkeyPress.Result.*;

final class HotkeyPressTest {
	private static void expect(HotkeyPress.Result expected, HotkeyPress.Result actual) {
		if (expected != actual) throw new AssertionError(expected + " != " + actual);
	}

	public static void main(String[] args) {
		HotkeyPress press = new HotkeyPress();
		expect(NONE, press.up(24, 1, 100, false));
		press.down(24, 1, 100, 0, false);
		expect(NONE, press.up(24, 2, 100, false));
		expect(TAP, press.up(24, 1, 100, false));
		press.down(24, 1, 200, 0, false);
		press.down(24, 1, 200, 1, false);
		expect(NONE, press.up(24, 1, 200, true));
		press.down(24, 1, 300, 0, false);
		press.down(24, 1, 300, 1, false);
		expect(HOLD, press.up(24, 1, 300, false));
		press.down(24, 1, 400, 0, false);
		press.reset();
		expect(NONE, press.up(24, 1, 400, false));
		System.out.println("6 hotkey capture assertions passed");
	}
}
