package dev.dotopia.core;

import com.google.gson.JsonObject;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;

/** Bounded, process-wide event buffer with monotonic ids and long-poll reads. Survives world changes. */
public final class EventLog {
	public static final int MAX_BATCH = 100;

	public record Event(long id, String sessionId, String type, JsonObject data, long timeMs) {
		public JsonObject toJson() {
			JsonObject o = new JsonObject();
			o.addProperty("id", id);
			o.addProperty("session_id", sessionId);
			o.addProperty("type", type);
			o.addProperty("time_ms", timeMs);
			o.add("data", data);
			return o;
		}
	}

	/** The cursor is outside the buffered window: the client must resync from {@code oldest - 1}. */
	public static final class Gone extends Exception {
		public final long oldest;
		public final long latest;

		Gone(long oldest, long latest) {
			super(null, null, false, false);
			this.oldest = oldest;
			this.latest = latest;
		}
	}

	private final ArrayDeque<Event> buffer = new ArrayDeque<>();
	private final int capacity;
	private long lastId = 0;

	public EventLog(int capacity) {
		this.capacity = capacity;
	}

	public synchronized Event publish(String sessionId, String type, JsonObject data) {
		Event e = new Event(++lastId, sessionId, type, data, System.currentTimeMillis());
		buffer.addLast(e);
		if (buffer.size() > capacity) buffer.removeFirst();
		notifyAll();
		return e;
	}

	public synchronized long latest() {
		return lastId;
	}

	/** Events with id &gt; after, waiting up to waitMs for the first one. Empty list on timeout. */
	public List<Event> poll(long after, long waitMs) throws Gone, InterruptedException {
		long deadline = System.nanoTime() + waitMs * 1_000_000L;
		synchronized (this) {
			while (true) {
				long oldest = buffer.isEmpty() ? lastId + 1 : buffer.peekFirst().id();
				if (after > lastId || after < oldest - 1) throw new Gone(oldest, lastId);
				if (lastId > after) {
					List<Event> out = new ArrayList<>();
					for (Event e : buffer) {
						if (e.id() > after) {
							out.add(e);
							if (out.size() == MAX_BATCH) break;
						}
					}
					return out;
				}
				long remainingMs = (deadline - System.nanoTime()) / 1_000_000L;
				if (remainingMs <= 0) return List.of();
				wait(remainingMs);
			}
		}
	}
}
