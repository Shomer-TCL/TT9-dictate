package io.github.sspanak.tt9.ime.voice;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

public final class VoiceCaptureRunTest {
	public static void main(String[] args) throws Exception {
		VoiceCaptureRun capture = new VoiceCaptureRun();
		check(capture.mayOpen(), "a fresh take can open");
		check(!capture.requestRelease(), "releasing before startup discards");
		check(!capture.started(), "a native call returning after early release cannot start a live take");

		VoiceCaptureRun active = new VoiceCaptureRun();
		check(active.started() && active.recording(), "successful startup goes live");
		check(active.requestRelease() && active.released() && !active.recording(), "release ends reads and permits a result");
		check(active.requestRelease(), "repeated stop while processing does not invalidate the legitimate release");
		active.discard();
		check(!active.released() && !active.recording(), "lifecycle cancel overrides a pending result");

		VoiceCaptureRun stalled = new VoiceCaptureRun();
		CountDownLatch driverEntered = new CountDownLatch(1);
		CountDownLatch driverMayReturn = new CountDownLatch(1);
		AtomicBoolean becameLive = new AtomicBoolean(true);
		Thread worker = new Thread(() -> {
			if (!stalled.mayOpen()) throw new AssertionError("initial opening rejected");
			driverEntered.countDown();
			try {
				if (!driverMayReturn.await(3, TimeUnit.SECONDS)) throw new AssertionError("faked native setup stalled");
				becameLive.set(stalled.started());
			} catch (InterruptedException e) {
				throw new AssertionError(e);
			}
		});
		worker.start();
		check(driverEntered.await(3, TimeUnit.SECONDS), "simulated native setup began");
		stalled.discard();
		driverMayReturn.countDown();
		worker.join(3000);
		check(!worker.isAlive() && !becameLive.get() && !stalled.released(), "cancel proceeds before native setup returns");
		System.out.println("VoiceCaptureRunTest: worker startup, release, and cancellation passed");
	}

	private static void check(boolean condition, String message) {
		if (!condition) throw new AssertionError(message);
	}
}
