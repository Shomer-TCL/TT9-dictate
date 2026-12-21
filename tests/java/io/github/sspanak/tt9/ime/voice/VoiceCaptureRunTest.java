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

		VoiceCaptureRun capped = new VoiceCaptureRun();
		check(capped.started(), "capture started before cap");
		check(!capped.expirePreparation() && capped.recording(), "late preparation timer cannot shorten capture");
		capped.cap();
		check(!capped.recording() && capped.hasResult() && capped.awaitingCappedRelease(), "cap preserves audio, stops reads, and does not authorize held insertion");
		capped.cap();
		check(capped.requestRelease() && capped.hasResult() && !capped.awaitingCappedRelease(), "matching release authorizes preserved result");
		capped.cap();
		check(!capped.awaitingCappedRelease(), "late duplicate cap cannot undo valid release");

		VoiceCaptureRun canceledAtCap = new VoiceCaptureRun();
		check(canceledAtCap.started(), "second capture started");
		canceledAtCap.cap();
		canceledAtCap.discard();
		check(!canceledAtCap.requestRelease() && !canceledAtCap.hasResult(), "lifecycle cancel wins over queued result and late release");
		canceledAtCap.cap();
		check(!canceledAtCap.expirePreparation() && !canceledAtCap.hasResult(), "canceled attempt cannot report a stale timeout or result");

		VoiceCaptureRun lostRelease = new VoiceCaptureRun();
		check(lostRelease.started() && !lostRelease.expireCappedRelease(), "release grace cannot expire live capture");
		lostRelease.cap();
		check(lostRelease.expireCappedRelease() && !lostRelease.hasResult(), "a missing release discards queued text");
		check(!lostRelease.expireCappedRelease() && !lostRelease.requestRelease(), "a late stale release cannot restore expired text");
		check(!capped.expireCappedRelease(), "a valid release wins over its queued grace timeout");

		VoiceCaptureRun releaseAtCap = new VoiceCaptureRun();
		check(releaseAtCap.started() && releaseAtCap.requestRelease(), "release racing the last sample is recorded");
		releaseAtCap.cap();
		check(releaseAtCap.hasResult() && !releaseAtCap.awaitingCappedRelease(), "sample cap does not invalidate a valid release");
		releaseAtCap.discard();
		check(!releaseAtCap.hasResult(), "discard wins over release racing the cap");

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
