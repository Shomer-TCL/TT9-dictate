package io.github.sspanak.tt9.ime.voice;

import java.io.File;
import java.nio.file.Files;

public final class VoiceTextTest {
	public static void main(String[] args) throws Exception {
		joins("", " Hello there. ", "Hello there.");
		joins(null, "Hello", "Hello");
		joins("Hello there.", "How are you", " How are you");
		joins("Hello there. ", "How are you", "How are you");
		joins("one\n", "two", "two");
		joins("one", ", two", ", two");
		joins("one (", "two", "two");
		joins("one", "  ", "");
		joins("one", null, "");
		joins("שלום", "מה שלומך?", " מה שלומך?");
		joins("שלום ", "מה שלומך?", "מה שלומך?");
		joins("בית־", "ספר", "ספר");
		joins("וואָס מאַכסטו", "גוט", " גוט");
		joins("ok 😀", "yes", " yes");

		VoiceSpeed speed = new VoiceSpeed();
		check(speed.isEmpty(), "no piece yet");
		speed.add(4, 1, 1.5);
		speed.add(6, 4, 3.25);
		String line = speed.line("Dec 23 16:00", "Whistle en");
		check(line.equals("Dec 23 16:00, Whistle en: 10.0 s of sound took 5.0 s (0.50 s per second), 2 pieces, longest wait 3.3 s"), line);

		File dir = Files.createTempDirectory("speed").toFile();
		check(VoiceSpeed.report(dir, 5) == null, "no dictation yet");
		for (int i = 0; i < 60; i++) VoiceSpeed.save(dir, "take " + i);
		check(VoiceSpeed.read(dir).size() == 50, "the file stays small");
		check(VoiceSpeed.report(dir, 2).equals("take 59\ntake 58"), "newest first");
		System.out.println("VoiceTextTest: joins in English, Hebrew and Yiddish, and the speed log passed");
	}

	private static void joins(String before, String piece, String expected) {
		String got = VoiceJoin.join(before, piece);
		check(expected.equals(got), "after \"" + before + "\" expected \"" + expected + "\", got \"" + got + "\"");
	}

	private static void check(boolean condition, String message) {
		if (!condition) throw new AssertionError(message);
	}
}
