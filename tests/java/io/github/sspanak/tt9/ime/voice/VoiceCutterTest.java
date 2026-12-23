package io.github.sspanak.tt9.ime.voice;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

public final class VoiceCutterTest {
	private static final int RATE = VoiceCutter.RATE;
	private static final Random random = new Random(7);

	private final List<short[]> pieces = new ArrayList<>();
	private final VoiceCutter cutter = new VoiceCutter(pieces::add);
	private final List<short[]> said = new ArrayList<>();

	public static void main(String[] args) {
		firstPauseAfterThreeSeconds();
		noPauseIsCutByNineSeconds();
		quietestSpotIsUsedWhenThereIsNoPause();
		nothingIsLostOrRepeated();
		silenceGivesNoPieces();
		shortTakes();
		speechFromTheFirstMoment();
		noisyRoom();
		tenMinutes();
		System.out.println("VoiceCutterTest: pieces, pauses, silence and joins passed");
	}

	private static void firstPauseAfterThreeSeconds() {
		VoiceCutterTest t = new VoiceCutterTest();
		t.noise(0.5, 20);
		t.voice(1.0, 2000);
		t.noise(0.6, 20); // a pause, but too early
		t.voice(1.9, 2000); // up to 4.0 s
		t.noise(0.6, 20);
		check(t.pieces.size() == 1, "one piece at the first pause after 3 s, got " + t.pieces.size());
		double seconds = t.pieces.get(0).length / (double) RATE;
		check(seconds > 4.0 && seconds < 4.6, "cut inside the pause, got " + seconds);
	}

	private static void noPauseIsCutByNineSeconds() {
		VoiceCutterTest t = new VoiceCutterTest();
		t.noise(0.2, 20);
		t.steady(29.8, 2000);
		check(t.pieces.size() >= 3, "talking without a pause is still written, got " + t.pieces.size());
		for (short[] p : t.pieces) check(p.length >= 5 * RATE && p.length <= 9 * RATE, "piece of " + p.length);
	}

	private static void quietestSpotIsUsedWhenThereIsNoPause() {
		VoiceCutterTest t = new VoiceCutterTest();
		t.noise(0.2, 20);
		t.steady(6.8, 2000); // to 7.0 s
		t.noise(0.12, 20); // a gap between words, too short to count as a pause
		t.steady(3, 2000);
		double seconds = t.pieces.get(0).length / (double) RATE;
		check(seconds > 6.98 && seconds < 7.14, "cut in the gap at 7 s, got " + seconds);
	}

	private static void nothingIsLostOrRepeated() {
		VoiceCutterTest t = new VoiceCutterTest();
		for (int i = 0; i < 40; i++) {
			t.voice(0.3 + random.nextDouble() * 7, 1500);
			t.noise(0.1 + random.nextDouble(), 15);
		}
		t.cutter.finish();
		short[] in = join(t.said), out = join(t.pieces);
		check(in.length == out.length, "every sample once: " + in.length + " in, " + out.length + " out");
		for (int i = 0; i < in.length; i++) check(in[i] == out[i], "sample " + i + " differs");
	}

	private static void silenceGivesNoPieces() {
		VoiceCutterTest t = new VoiceCutterTest();
		t.voice(4, 2000);
		t.noise(1, 20);
		int before = t.pieces.size();
		t.noise(20, 20);
		check(t.pieces.size() == before, "silence is not transcribed");
		check(t.cutter.silentSeconds() > VoiceCapture.SILENCE_SECONDS, "long silence is noticed: " + t.cutter.silentSeconds());
		t.voice(0.3, 2000);
		check(t.cutter.silentSeconds() < 1, "speech ends the silence: " + t.cutter.silentSeconds());
		t.cutter.finish();
		check(t.pieces.size() == before + 1, "a last short word after a silence is kept");
	}

	private static void shortTakes() {
		VoiceCutterTest quick = new VoiceCutterTest();
		quick.voice(0.45, 2000);
		quick.cutter.finish();
		check(quick.pieces.size() == 1 && quick.pieces.get(0).length == (int) (0.45 * RATE), "a quick yes is one whole piece");

		VoiceCutterTest faint = new VoiceCutterTest();
		faint.noise(2, 20);
		faint.cutter.finish();
		check(faint.pieces.size() == 1, "a short take is always tried, as before");

		VoiceCutterTest empty = new VoiceCutterTest();
		empty.cutter.finish();
		check(empty.pieces.isEmpty(), "nothing said");
	}

	private static void speechFromTheFirstMoment() {
		VoiceCutterTest t = new VoiceCutterTest();
		t.voice(3.2, 2000);
		t.noise(0.6, 10);
		check(t.pieces.size() == 1, "speech with no quiet start is kept");
		VoiceCutterTest digital = new VoiceCutterTest();
		digital.voice(3.2, 60);
		digital.noise(0.6, 0);
		check(digital.pieces.size() == 1, "a soft voice over digital silence is kept");
	}

	private static void noisyRoom() {
		VoiceCutterTest t = new VoiceCutterTest();
		t.noise(1, 300);
		t.voice(3, 2500);
		t.noise(0.7, 300);
		check(t.pieces.size() == 1, "a pause is found over a fan");
		t.noise(16, 300);
		check(t.cutter.silentSeconds() > VoiceCapture.SILENCE_SECONDS, "a fan is not a voice: " + t.cutter.silentSeconds());
	}

	private static void tenMinutes() {
		VoiceCutterTest t = new VoiceCutterTest();
		for (int i = 0; i < 100; i++) {
			t.voice(5.4, 2000);
			t.noise(0.6, 20);
		}
		t.cutter.finish();
		int all = join(t.said).length, written = join(t.pieces).length;
		check(all == VoiceCapture.MAX_SAMPLES && all - written < RATE / 2, "ten minutes, all but the last silence");
	}

	/** Syllables: loud and soft in turn, four a second, like speech. */
	private void voice(double seconds, double level) {
		feed(seconds, i -> level * (0.55 + 0.45 * Math.sin(2 * Math.PI * 4 * i / RATE)) * Math.sin(2 * Math.PI * 180 * i / RATE) * 1.4);
	}

	/** Fast talk with no gap at all: it only gets softer between syllables. */
	private void steady(double seconds, double level) {
		feed(seconds, i -> level * 1.4 * (0.6 + 0.4 * Math.sin(2 * Math.PI * 6 * i / RATE)) * Math.sin(2 * Math.PI * 180 * i / RATE));
	}

	private void noise(double seconds, double level) {
		feed(seconds, i -> level * random.nextGaussian());
	}

	private interface Sound { double at(int i); }

	private void feed(double seconds, Sound sound) {
		short[] all = new short[(int) Math.round(seconds * RATE)];
		for (int i = 0; i < all.length; i++) all[i] = (short) sound.at(i);
		said.add(all);
		for (int from = 0; from < all.length; ) {
			int count = Math.min(all.length - from, 1 + random.nextInt(1600)); // uneven reads, like a microphone's
			short[] read = new short[1600];
			System.arraycopy(all, from, read, 0, count);
			cutter.append(read, count);
			from += count;
		}
	}

	private static short[] join(List<short[]> parts) {
		int length = 0;
		for (short[] p : parts) length += p.length;
		short[] out = new short[length];
		int at = 0;
		for (short[] p : parts) {
			System.arraycopy(p, 0, out, at, p.length);
			at += p.length;
		}
		return out;
	}

	private static void check(boolean condition, String message) {
		if (!condition) throw new AssertionError(message);
	}
}
