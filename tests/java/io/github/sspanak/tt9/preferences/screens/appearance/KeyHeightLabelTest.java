package io.github.sspanak.tt9.preferences.screens.appearance;

import java.util.Objects;

final class KeyHeightLabelTest {
	private static void expect(Integer expected, Integer actual) {
		if (!Objects.equals(expected, actual)) throw new AssertionError(expected + " != " + actual);
	}
	public static void main(String[] args) {
		expect(null, KeyHeightLabel.customPercent(97, 97));
		expect(null, KeyHeightLabel.customPercent(97, 68));
		expect(103, KeyHeightLabel.customPercent(97, 100));
		expect(156, KeyHeightLabel.customPercent(97, 151));
		expect(null, KeyHeightLabel.customPercent(0, 100));
		System.out.println("5 key-height label assertions passed");
	}
}
