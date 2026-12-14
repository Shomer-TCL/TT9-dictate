package io.github.sspanak.tt9.ime.voice;

import static io.github.sspanak.tt9.ime.voice.VoiceHold.Release.*;

public final class VoiceHoldTest {
	private static int checks;

	public static void main(String[] args) {
		VoiceHold hold = new VoiceHold();
		VoiceHold.Press original = new VoiceHold.Press(4, 141, 100L);
		VoiceHold.Press newHold = new VoiceHold.Press(4, 141, 200L);

		hold.arm(original);
		check(hold.owns(original), "same physical down recognized");
		check(hold.release(new VoiceHold.Press(6, 141, 100L), 150L, true) == UNRELATED, "another device cannot finish");
		check(hold.release(new VoiceHold.Press(4, 292, 100L), 150L, true) == UNRELATED, "another Favorites alias cannot finish");
		check(hold.active(), "unrelated releases leave original owner intact");
		check(hold.release(original, 150L, true) == FINISH, "valid matching release finishes");
		check(hold.release(original, 150L, true) == UNRELATED, "duplicate release cannot finish twice");

		hold.arm(newHold);
		check(hold.release(original, 250L, true) == UNRELATED, "stale release cannot finish new hold");
		check(hold.release(newHold, 250L, false) == CANCEL, "canceled matching release discards");
		check(!hold.active(), "cancel releases ownership");

		hold.arm(newHold);
		check(hold.release(newHold, 199L, true) == CANCEL, "out-of-order matching release discards");
		hold.arm(newHold);
		hold.cancel();
		check(hold.release(newHold, 250L, true) == UNRELATED, "lifecycle cancellation suppresses late release");

		System.out.println(checks + " physical Favorites press assertions passed");
	}

	private static void check(boolean condition, String what) {
		if (!condition) throw new AssertionError(what);
		checks++;
	}
}
