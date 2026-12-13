package dev.dotopia.core;

import java.util.concurrent.ArrayBlockingQueue;
import java.util.function.Consumer;

/**
 * Read-only feed of what the Companion Core is observably doing, for visual subsystems (the avatar).
 * The Core reports facts as {@link Signal}s; a consumer drains them on its own thread.
 *
 * <p>Deliberately narrow: no conversation text, no tokens, no request ids, no player names. A signal says only that
 * something happened (a message arrived, an action was accepted or finished, speech started or ended), to which
 * session and Dot, and where in the world when the action itself names a block.
 *
 * <p>Thread-safe and never throws into the Core: HTTP workers, the integrated server, the client thread and the
 * TTS/voice workers all publish here. Nothing is recorded until a consumer {@link #attach() attaches}, and the
 * buffer is bounded, so the Core behaves exactly as before when no avatar is running.
 */
public final class CompanionActivity {
	public enum Kind {
		/** The session became live (the Core's {@code world.opened}). */
		SESSION_STARTED,
		/** The session ended (the Core's {@code world.closed}); every activity of it is over. */
		SESSION_ENDED,
		/** Push-to-talk capture began for this session. */
		VOICE_STARTED,
		/** Capture and transcription are over, whatever the outcome (message sent, too short, failed, cancelled). */
		VOICE_ENDED,
		/** A player addressed the Dot ({@code player.message}, typed or transcribed). */
		PLAYER_MESSAGE,
		/** An action entered the queue (first acceptance of its request id only). */
		ACTION_ACCEPTED,
		/** An action finished ({@code action.result}); {@link Signal#ok()} says how. */
		ACTION_FINISHED,
		/** A Dot line was shown in chat; {@link Signal#textLength()} is its length, {@link Signal#ok()} whether TTS was queued. */
		LINE_SHOWN,
		/** TTS playback began for a Dot line. */
		SPEECH_STARTED,
		/** TTS playback ended (finished, timed out or failed). */
		SPEECH_ENDED
	}

	/** A block the action names, in absolute world coordinates. */
	public record Target(String dimension, int x, int y, int z) {}

	/**
	 * @param sessionId  null when the publisher cannot know it (TTS worker)
	 * @param dotId      the acting Dot ({@code Actions.Dot#id()}), null when no Dot is involved (player side)
	 * @param actionType for action signals: {@code say}, {@code move}, {@code place_block}...; otherwise null
	 * @param target     for actions that name a block; otherwise null
	 * @param timeNanos  {@link System#nanoTime()} at publication
	 */
	public record Signal(Kind kind, String sessionId, String dotId, String actionType, boolean ok, Target target,
			int textLength, long timeNanos) {}

	static final int CAPACITY = 256;

	private static final ArrayBlockingQueue<Signal> QUEUE = new ArrayBlockingQueue<>(CAPACITY);
	private static volatile boolean attached;
	private static String preferredDot;

	private CompanionActivity() {}

	/** Starts recording signals. Called once by the consumer. */
	public static void attach() {
		attached = true;
	}

	/** At startup the consumer may identify which agent represents the player's companion. */
	public static void attach(String id) {
		preferredDot = "auto".equals(id) ? null : id;
		attach();
	}

	static String preferredDot() {
		return preferredDot;
	}

	/** Hands every pending signal, oldest first, to {@code consumer}. @return how many */
	public static int drain(Consumer<Signal> consumer) {
		int n = 0;
		for (Signal s; (s = QUEUE.poll()) != null; n++) consumer.accept(s);
		return n;
	}

	static void publish(Kind kind, String sessionId, String dotId, String actionType, boolean ok, Target target, int textLength) {
		if (!attached) return;
		try {
			Signal s = new Signal(kind, sessionId, dotId, actionType, ok, target, textLength, System.nanoTime());
			// Full (consumer stalled): drop the oldest, the newest facts matter most.
			while (!QUEUE.offer(s)) QUEUE.poll();
		} catch (RuntimeException e) {
			// A visual feed must never break the Core.
		}
	}

	static void publish(Kind kind, String sessionId) {
		publish(kind, sessionId, null, null, true, null, 0);
	}

	/** The block an action names, if any. */
	static Target targetOf(Action action, String dimension) {
		return switch (action) {
			case Action.Move m -> new Target(dimension, m.x(), m.y(), m.z());
			case Action.PlaceBlock p -> new Target(dimension, p.x(), p.y(), p.z());
			case Action.BreakBlock b -> new Target(dimension, b.x(), b.y(), b.z());
			default -> null;
		};
	}

	/** Test hook: forget everything and detach. */
	static void resetForTests() {
		preferredDot = null;
		attached = false;
		QUEUE.clear();
	}
}
