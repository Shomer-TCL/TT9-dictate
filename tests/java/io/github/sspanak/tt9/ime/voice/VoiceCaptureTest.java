package io.github.sspanak.tt9.ime.voice;

public final class VoiceCaptureTest {
	public static void main(String[] args) {
		short[] piece = new short[VoiceCapture.MIN_SAMPLES];
		piece[0] = Short.MIN_VALUE;
		piece[piece.length - 1] = 16384;
		float[] padded = VoiceCapture.toTranscriptionArray(piece);
		check(padded.length == VoiceCapture.PADDED_SAMPLES && padded.length > VoiceCapture.SAMPLE_RATE, "short piece padded past one second");
		check(padded[0] == -1 && padded[piece.length - 1] == .5 && padded[piece.length] == 0 && padded[padded.length - 1] == 0, "padding is silence after the piece");
		check(VoiceCapture.toTranscriptionArray(new short[50_000]).length == 50_000, "a long piece is not padded");
		check(VoiceCapture.MAX_SECONDS == 600 && VoiceCapture.MAX_SAMPLES == 9_600_000L, "ten minutes, not thirty seconds");

		check(VoiceCapture.allowsEditor(0x00000001, 0), "normal text field");
		check(VoiceCapture.allowsEditor(0x00020001, 0), "multiline text field");
		check(!VoiceCapture.allowsEditor(0, 0), "TYPE_NULL blocked");
		check(!VoiceCapture.allowsEditor(0x00000081, 0), "password blocked");
		check(!VoiceCapture.allowsEditor(0x00000091, 0), "visible password blocked");
		check(!VoiceCapture.allowsEditor(0x000000e1, 0), "web password blocked");
		check(!VoiceCapture.allowsEditor(0x00000012, 0), "numeric password blocked");
		check(!VoiceCapture.allowsEditor(0x00000001, 0x01000000), "no-personalized-learning blocked");
		System.out.println("VoiceCaptureTest: limits, padding and private fields passed");
	}

	private static void check(boolean condition, String message) {
		if (!condition) throw new AssertionError(message);
	}
}
