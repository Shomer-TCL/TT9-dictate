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
		check(active.requestRelease() && active.hasResult() && !active.recording(), "release ends reads and permits a result");
		check(active.requestRelease(), "repeated stop while processing does not invalidate the legitimate release");
		active.discard();
		check(!active.hasResult() && !active.recording(), "lifecycle cancel overrides a pending result");

		VoiceCaptureRun startupTimeout = new VoiceCaptureRun();
		check(startupTimeout.expirePreparation() && startupTimeout.preparationExpired(), "startup timeout has its own reason");
		check(!startupTimeout.mayOpen() && !startupTimeout.started(), "expired startup cannot open the microphone");
		check(!startupTimeout.requestRelease(), "late key-up after timeout cannot finish startup");

		VoiceCaptureRun ended = new VoiceCaptureRun();
		check(!ended.endByItself(), "a take that is not live cannot end by itself");
		check(ended.started(), "capture started before its end");
		check(!ended.expirePreparation() && ended.recording(), "late preparation timer cannot shorten capture");
		check(ended.endByItself() && !ended.recording() && ended.hasResult(), "long silence or the limit stops reads and keeps the speech");
		check(!ended.endByItself(), "it ends once");
		check(ended.requestRelease() && ended.hasResult(), "the late key-up changes nothing");
		ended.discard();
		check(!ended.hasResult() && !ended.requestRelease(), "cancel wins over what is still waiting");

		VoiceCaptureRun releasedFirst = new VoiceCaptureRun();
		check(releasedFirst.started() && releasedFirst.requestRelease(), "release racing the limit is recorded");
		check(!releasedFirst.endByItself() && releasedFirst.hasResult(), "the limit does not undo a release");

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
		check(!worker.isAlive() && !becameLive.get() && !stalled.hasResult(), "cancel proceeds before native setup returns");
		System.out.println("VoiceCaptureRunTest: worker startup, release, and cancellation passed");
	}

	private static void check(boolean condition, String message) {
		if (!condition) throw new AssertionError(message);
	}
}
