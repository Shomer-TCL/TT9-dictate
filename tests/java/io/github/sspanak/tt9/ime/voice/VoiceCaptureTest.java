package io.github.sspanak.tt9.ime.voice;

public final class VoiceCaptureTest {
	public static void main(String[] args) {
		VoiceCapture shortReads = new VoiceCapture(4);
		shortReads.append(new short[]{Short.MIN_VALUE, 16384, 123, 456}, 2);
		shortReads.append(new short[]{8192, 100, 200}, 1);
		shortReads.append(new short[]{123, 456}, 0);
		check(shortReads.size() == 3, "short and empty reads");
		float[] output = shortReads.toArray();
		check(output.length == 3 && output[0] == -1 && output[1] == .5 && output[2] == .25, "PCM prefix only");

		shortReads.append(new short[]{-16384, 2000, 3000}, 3);
		check(shortReads.isFull() && shortReads.size() == 4, "append clips at cap");
		check(shortReads.toArray()[3] == -.5, "last available slot retained");
		shortReads.append(new short[]{1}, 1);
		check(shortReads.size() == 4, "capacity cannot grow");

		VoiceCapture minimum = new VoiceCapture();
		check(!minimum.hasEnoughAudio(), "empty take is too short");
		minimum.append(new short[VoiceCapture.MIN_SAMPLES - 1], VoiceCapture.MIN_SAMPLES - 1);
		check(!minimum.hasEnoughAudio(), "just under 0.4 s is too short");
		minimum.append(new short[]{16384}, 1);
		check(minimum.hasEnoughAudio(), "0.4 s can be transcribed");
		float[] padded = minimum.toTranscriptionArray();
		check(padded.length == VoiceCapture.PADDED_SAMPLES && padded.length > VoiceCapture.SAMPLE_RATE, "short take padded past one second");
		check(padded[VoiceCapture.MIN_SAMPLES - 1] == .5 && padded[VoiceCapture.MIN_SAMPLES] == 0 && padded[padded.length - 1] == 0, "padding is silence after the take");
		check(minimum.toArray().length == VoiceCapture.MIN_SAMPLES, "raw take is not padded");

		VoiceCapture defaultLimit = new VoiceCapture();
		short[] chunk = new short[1600];
		for (int i = 0; i < VoiceCapture.MAX_SECONDS * 10 + 10; i++) defaultLimit.append(chunk, chunk.length);
		check(defaultLimit.isFull() && defaultLimit.size() == VoiceCapture.SAMPLE_RATE * 30, "real thirty-second limit");

		reject(() -> shortReads.append(new short[1], 2), "over-reported read");
		reject(() -> shortReads.append(new short[1], -1), "negative read");
		reject(() -> new VoiceCapture(0), "zero capture capacity");
		reject(() -> new VoiceCapture(VoiceCapture.MAX_SAMPLES + 1), "oversized capture");

		check(VoiceCapture.allowsEditor(0x01, 0), "ordinary text");
		check(VoiceCapture.allowsEditor(0x20001, 0), "ordinary multiline text");
		check(!VoiceCapture.allowsEditor(0, 0), "missing editor");
		check(!VoiceCapture.allowsEditor(0x81, 0), "text password");
		check(!VoiceCapture.allowsEditor(0x91, 0), "visible password");
		check(!VoiceCapture.allowsEditor(0xe1, 0), "web password");
		check(!VoiceCapture.allowsEditor(0x12, 0), "numeric password");
		check(!VoiceCapture.allowsEditor(0x01, 0x01000000), "private editor hint");
		System.out.println("VoiceCaptureTest: bounded samples and editor policy passed");
	}

	private static void check(boolean value, String message) {
		if (!value) throw new AssertionError(message);
	}

	private static void reject(Runnable test, String message) {
		try {
			test.run();
		} catch (IllegalArgumentException expected) {
			return;
		}
		throw new AssertionError(message);
	}
}
