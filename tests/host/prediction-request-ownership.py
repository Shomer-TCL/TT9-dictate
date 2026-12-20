#!/usr/bin/env python3
"""Run the exact first-party prediction request methods with synthetic queued futures."""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

source = Path(sys.argv[1], 'app/src/main/java/io/github/sspanak/tt9/db/DataStore.java').read_text(encoding='utf-8')
start = re.search(r'\tpublic static (?:synchronized )?void getWords\(Consumer', source).start()
end = source.index('\tpublic static void getCustomWords(', start)
methods = source[start:end]
harness = r'''
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Consumer;

public class DataStore {
    private static Future<?> getWordsTask;
    private static CancellationSignal getWordsCancellationSignal = new CancellationSignal();
    private static final String LOG_TAG = "fake";
    private static final ArrayList<Task> queue = new ArrayList<>();
    private static final ArrayList<String> lookups = new ArrayList<>();
    private static final ArrayList<String> delivered = new ArrayList<>();
    private static final WordStore words = new WordStore();
    private static final class SettingsStore { static final int SLOW_QUERY_TIMEOUT = 3000; }
    private static final class Language {}
    private static final class Logger { static void e(String tag, String message) {} }
    private static final class CancellationSignal {
        private boolean cancelled;
        void cancel() { cancelled = true; }
        boolean isCanceled() { return cancelled; }
    }
    private static final class WordStore {
        ArrayList<String> getMany(CancellationSignal cancel, Language language, String sequence, boolean exact, String filter, boolean orderByLength, int min, int max) {
            lookups.add(sequence);
            if ("D".equals(sequence)) cancel.cancel(); // simulate cancellation at cursor completion
            return new ArrayList<>(List.of(sequence));
        }
    }
    private static final class Task implements Future<Void> {
        final Runnable action;
        boolean done;
        Task(Runnable action) { this.action = action; }
        void run() { try { action.run(); } finally { done = true; } }
        public boolean isDone() { return done; }
        public boolean isCancelled() { return false; }
        public boolean cancel(boolean interrupt) { return false; }
        public Void get() { return null; }
        public Void get(long timeout, TimeUnit unit) throws TimeoutException {
            if (timeout != 3000 || unit != TimeUnit.MILLISECONDS) throw new AssertionError("timeout policy changed");
            if (!done) throw new TimeoutException("synthetic paused worker");
            return null;
        }
    }
    private static Future<?> runInThread(Runnable action) {
        Task task = new Task(action);
        queue.add(task);
        return task;
    }
    private static void request(String sequence) {
        getWords(delivered::addAll, new Language(), sequence, false, "", false, 0, 10);
    }
    private static void expect(Object value, Object actual, String label) {
        if (!Objects.equals(value, actual)) throw new AssertionError(label + ": expected " + value + ", got " + actual);
    }
    public static void main(String[] args) {
        request("A");
        request("B");
        queue.get(0).run();
        expect(List.of(), lookups, "subsequent key must suppress the older queued lookup");
        queue.get(1).run();
        expect(false, getWordsCancellationSignal.isCanceled(), "old watchdog must not cancel the replacement");
        queue.get(2).run();
        expect(List.of("B"), delivered, "latest query still delivers");
        queue.get(3).run();
        request("C");
        queue.get(5).run();
        expect(true, getWordsCancellationSignal.isCanceled(), "request's own watchdog must cancel its timeout");
        queue.get(4).run();
        expect(List.of("B"), lookups, "timed-out lookup must not touch the database");
        request("D");
        queue.get(6).run();
        expect(List.of("B"), delivered, "a result canceled while reading must be dropped");
        System.out.println("6 prediction-request ownership assertions passed.");
    }
'''
java = Path(os.environ['JAVA_HOME']) / 'bin' if os.environ.get('JAVA_HOME') else Path('')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp, 'DataStore.java')
    path.write_text(harness + methods + '}\n', encoding='utf-8')
    subprocess.run([str(java / 'javac'), '--release', '17', '-d', tmp, str(path)], check=True)
    subprocess.run([str(java / 'java'), '-cp', tmp, 'DataStore'], check=True)
