package io.github.sspanak.tt9.ui;

import java.util.Map;

final class StatusIconFallbackTest {
	private static void expect(int expected, int actual) {
		if (expected != actual) throw new AssertionError(expected + " != " + actual);
	}

	public static void main(String[] args) {
		Map<String, Integer> icons = Map.of("ic_lang_he", 10, "ic_lang_ji", 11, "ic_lang_en_lo", 12);
		expect(10, StatusIconFallback.resolve(icons, "ic_lang_he_lo", 1));
		expect(10, StatusIconFallback.resolve(icons, "ic_lang_he_cp", 1));
		expect(11, StatusIconFallback.resolve(icons, "ic_lang_ji_up", 1));
		expect(12, StatusIconFallback.resolve(icons, "ic_lang_en_lo", 1));
		expect(1, StatusIconFallback.resolve(icons, "ic_lang_he_missing", 1));
		expect(1, StatusIconFallback.resolve(icons, null, 1));
		System.out.println("6 status-icon fallback assertions passed");
	}
}
