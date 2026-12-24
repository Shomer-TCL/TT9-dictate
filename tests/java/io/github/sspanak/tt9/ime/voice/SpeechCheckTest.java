package io.github.sspanak.tt9.ime.voice;

import java.io.IOException;
import java.nio.file.DirectoryStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Random;

/** Argument: the repository's tests/voice folder, which has real people saying "thank you" and a longer take. */
public final class SpeechCheckTest {
	private static final int RATE = VoiceCapture.SAMPLE_RATE;
	private static final Random random = new Random(11);

	public static void main(String[] args) throws IOException {
		final Path recordings = Path.of(args[0]);
		silenceAndNoiseAreNothing();
		keypadClicksAreNothing();
		knocksAreNoVoice();
		tooShortForAnything();
		realThankYou(recordings.resolve("thank-you"));
		clickNextToThankYou(recordings.resolve("thank-you"));
		quietSpeech(recordings.resolve("long-take.ulaw"));
		silenceIsTrimmed(recordings.resolve("thank-you"));
		inventedText(recordings.resolve("thank-you"));
		System.out.println("SpeechCheckTest: silence, noise, clicks, quiet speech and spoken thanks passed");
	}

	private static void silenceAndNoiseAreNothing() {
		is(new short[4 * RATE], SpeechCheck.Verdict.NOTHING, "digital silence");
		for (int level : new int[]{1, 3, 10, 30, 100, 300}) is(noise(4, level), SpeechCheck.Verdict.NOTHING, "noise of " + level);
		final short[] hum = noise(4, 5);
		for (int i = 0; i < hum.length; i++) hum[i] += (short) (30 * Math.sin(2 * Math.PI * 60 * i / RATE));
		is(hum, SpeechCheck.Verdict.NOTHING, "a faint hum");
	}

	private static void keypadClicksAreNothing() {
		final short[] sound = noise(5, 8);
		for (int at = RATE / 4; at < sound.length - RATE / 4; at += RATE / 3) {
			for (int i = 0; i < 400; i++) sound[at + i] += (short) (random.nextGaussian() * 5000 * Math.exp(-i / 60.0));
			for (int i = 0; i < 200; i++) sound[at + 1500 + i] += (short) (random.nextGaussian() * 2000 * Math.exp(-i / 40.0));
		}
		is(sound, SpeechCheck.Verdict.NOTHING, "keypad clicks");
	}

	/** A bang that goes on ringing with a tone, as a door does. */
	private static void knocksAreNoVoice() {
		final short[] sound = noise(3, 5);
		for (int at = RATE / 2; at < 2 * RATE; at += RATE / 2) {
			for (int i = 0; i < RATE / 3; i++) {
				final double bang = random.nextGaussian() * 9000 * Math.exp(-i / 500.0);
				sound[at + i] += (short) (bang + 700 * Math.sin(2 * Math.PI * 180 * i / RATE) * Math.exp(-i / 3000.0));
			}
		}
		final SpeechCheck heard = new SpeechCheck(sound);
		check(heard.longestTone >= 6 && heard.toneFrames >= 9, "the knocks ring: " + heard);
		check(heard.verdict == SpeechCheck.Verdict.DOUBTFUL && !heard.sure, "knocks are no voice: " + heard);
	}

	/** The button itself clicks when it is let go, close to the microphone. */
	private static void clickNextToThankYou(Path folder) throws IOException {
		try (DirectoryStream<Path> files = Files.newDirectoryStream(folder, "alone-*.ulaw")) {
			for (Path file : files) {
				final short[] sound = quieter(read(file), 0.3, 4);
				final int at = sound.length - RATE / 4;
				for (int i = 0; i < 800; i++) sound[at + i] += (short) (random.nextGaussian() * 9000 * Math.exp(-i / 150.0));
				final SpeechCheck heard = new SpeechCheck(sound);
				check(heard.verdict == SpeechCheck.Verdict.SPEECH && heard.sure, file.getFileName() + " and a loud click: " + heard);
			}
		}
	}

	private static void tooShortForAnything() {
		for (int length : new int[]{0, 1, 319, 320, 1000}) is(new short[length], SpeechCheck.Verdict.NOTHING, length + " samples");
	}

	private static void realThankYou(Path folder) throws IOException {
		int alone = 0;
		try (DirectoryStream<Path> files = Files.newDirectoryStream(folder, "*.ulaw")) {
			for (Path file : files) {
				alone++;
				for (double loudness : new double[]{1, 0.1, 0.03}) {
					final SpeechCheck heard = new SpeechCheck(quieter(read(file), loudness, 4));
					check(heard.verdict == SpeechCheck.Verdict.SPEECH && heard.sure, file.getFileName() + " at " + loudness + ": " + heard);
					check(!InventedText.is("Thank you.", heard, 0.9f, -2), "a spoken thank you is written");
				}
			}
		}
		check(alone == 12, "all the recordings were tried: " + alone);
	}

	private static void quietSpeech(Path file) throws IOException {
		final short[] take = quieter(read(file), 0.03, 4);
		final int[] pieces = {0, 0};
		final VoiceCutter cutter = new VoiceCutter(piece -> {
			pieces[0]++;
			if (new SpeechCheck(piece).verdict == SpeechCheck.Verdict.SPEECH) pieces[1]++;
		});
		cutter.append(take, take.length);
		cutter.finish();
		check(pieces[0] >= 8 && pieces[1] == pieces[0], "quiet speech: " + pieces[1] + " of " + pieces[0] + " pieces kept");
	}

	private static void silenceIsTrimmed(Path folder) throws IOException {
		final short[] said = read(folder.resolve("alone-354.ulaw"));
		final short[] sound = noise(8, 4);
		System.arraycopy(said, 0, sound, 2 * RATE, said.length);
		final SpeechCheck heard = new SpeechCheck(sound);
		check(heard.verdict == SpeechCheck.Verdict.SPEECH, "speech between silences");
		check(heard.trimmed(sound).length <= said.length + RATE, "the silence is cut off: " + heard);
		check(heard.from <= 2 * RATE + 1600 && heard.to >= 2 * RATE + said.length - 3200, "and none of the words: " + heard);
	}

	private static void inventedText(Path folder) throws IOException {
		final SpeechCheck spoken = new SpeechCheck(read(folder.resolve("alone-126.ulaw")));
		final short[] rustle = noise(3, 5);
		for (int i = RATE; i < RATE + RATE / 2; i++) rustle[i] = (short) (random.nextGaussian() * 400);
		final SpeechCheck doubtful = new SpeechCheck(rustle);
		check(doubtful.verdict == SpeechCheck.Verdict.DOUBTFUL, "half a second of rustling is doubtful: " + doubtful);

		for (String phrase : new String[]{"Thank you.", " thank you very much!", "Thank you. Thank you.", "Thanks for watching!", "You", "Bye.",
			"תודה רבה.", "תודה רבה!", "תּוֹדָה", "אַ דאַנק", "...", "♪"}) {
			check(InventedText.is(phrase, doubtful, -1, 0), "invented without a voice: " + phrase);
		}
		for (String phrase : new String[]{"Thank you for the bicycle.", "Call you", "I want to thank you", "תודה על האוכל", "whisper this"}) {
			check(!InventedText.is(phrase, doubtful, -1, 0), "other words are never refused by name: " + phrase);
		}
		check(InventedText.is("Something else", doubtful, 0.9f, -1.5f), "the model itself says nobody spoke");
		check(!InventedText.is("Something else", doubtful, 0.9f, -0.3f), "sure words stay");
		for (String phrase : new String[]{"Thank you.", "Bye.", "תודה רבה"}) {
			check(!InventedText.is(phrase, spoken, 0.95f, -3), "with a voice it is written: " + phrase);
		}
	}

	private static void is(short[] sound, SpeechCheck.Verdict expected, String what) {
		final SpeechCheck heard = new SpeechCheck(sound);
		check(heard.verdict == expected, what + ": " + heard);
		check(heard.from >= 0 && heard.to <= sound.length && heard.from <= heard.to, what + " trims within itself");
	}

	private static short[] noise(double seconds, double level) {
		final short[] out = new short[(int) (seconds * RATE)];
		for (int i = 0; i < out.length; i++) out[i] = (short) Math.round(random.nextGaussian() * level);
		return out;
	}

	private static short[] quieter(short[] sound, double loudness, double room) {
		// half a second of the room before and after, as when a button is held
		final short[] out = noise(sound.length / (double) RATE + 1, room);
		for (int i = 0; i < sound.length; i++) out[i + RATE / 2] += (short) Math.round(sound[i] * loudness);
		return out;
	}

	private static short[] read(Path file) throws IOException {
		final byte[] bytes = Files.readAllBytes(file);
		final short[] out = new short[bytes.length];
		for (int i = 0; i < out.length; i++) {
			final int b = ~bytes[i] & 0xFF;
			final int value = (((b & 15) << 3) + 0x84 << (b >> 4 & 7)) - 0x84;
			out[i] = (short) ((b & 0x80) != 0 ? -value : value);
		}
		return out;
	}

	private static void check(boolean ok, String what) {
		if (!ok) throw new AssertionError(what);
	}
}
