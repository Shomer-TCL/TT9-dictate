package io.github.sspanak.tt9.ui.main.keys;

import java.nio.file.Files;
import java.nio.file.Path;

final class SwipeCancellationSourceTest {
	public static void main(String[] args) throws Exception {
		String source = Files.readString(Path.of(args[0]));
		String dispatch = source.substring(source.indexOf("case MotionEvent.ACTION_CANCEL:"));
		dispatch = dispatch.substring(0, dispatch.indexOf("break;"));
		if (!dispatch.contains("onCancel();") || dispatch.contains("onRelease")) {
			throw new AssertionError("Cancellation must not release or finish a swipe");
		}
		String cancel = source.substring(source.indexOf("private void onCancel()"));
		cancel = cancel.substring(0, cancel.indexOf("private void cancelLongClick()"));
		for (String action : new String[] {"cancelLongClick();", "Timer.stop(TIMER_ID);",
			"isHolding = false;", "isSwipingX = false;", "isSwipingY = false;", "notSwiped = false;"}) {
			if (!cancel.contains(action)) throw new AssertionError("Missing reset: " + action);
		}
	}
}
