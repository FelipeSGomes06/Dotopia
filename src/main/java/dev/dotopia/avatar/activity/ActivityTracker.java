package dev.dotopia.avatar.activity;

import dev.dotopia.core.CompanionActivity;
import dev.dotopia.core.CompanionActivity.Kind;
import dev.dotopia.core.CompanionActivity.Signal;

import java.util.ArrayDeque;

/**
 * Turns the Core's observable signals into the companion's visual activity. Pure logic: time is passed in
 * (seconds of unpaused play), so pauses freeze every timeout and tests are deterministic.
 *
 * <h2>What each state means (only what the Core can observe)</h2>
 * <ul>
 *   <li>{@link ActivityState#LISTENING}: push-to-talk capture or its transcription is running;</li>
 *   <li>{@link ActivityState#SPEAKING}: the companion's line is on screen and, when TTS is on, until its playback ends;</li>
 *   <li>{@link ActivityState#EXECUTING_ACTION}: an action of the companion is queued, or finished moments ago;</li>
 *   <li>{@link ActivityState#WAITING_RESPONSE}: a player addressed the Dot and the companion has not answered yet.
 *       This is the player's outstanding message, not the external agent's reasoning, and it gives up after
 *       {@link #WAIT_TIMEOUT} seconds;</li>
 *   <li>{@link ActivityState#RELAXED}: nothing happened for a while and the player stands still;</li>
 *   <li>{@link ActivityState#IDLE}: anything else.</li>
 * </ul>
 * Priority, highest first: LISTENING, SPEAKING, EXECUTING_ACTION, WAITING_RESPONSE, RELAXED, IDLE.
 *
 * <h2>Identity</h2>
 * Several Dots can act in one world (the local agent and Red accounts over the bridge). The V1 draws one
 * companion, bound to one Dot id per session: the configured id, or with {@link #AUTO} the first Dot that acts in the
 * session. Actions and lines of other Dots never drive this companion.
 *
 * <p>Every session change (start, end, a signal of another session) resets everything: nothing outlives its session.
 * Client-thread only.
 */
public final class ActivityTracker {
	public static final String AUTO = "auto";

	/** Longest push-to-talk capture plus transcription before LISTENING is considered stale. */
	static final double LISTEN_TIMEOUT = 60.0;
	/** A message nobody answers stops being "waited for" after this long. */
	static final double WAIT_TIMEOUT = 20.0;
	/** A queued action that never reports back (game stopped mid-way) stops counting after this long. */
	static final double ACTION_TIMEOUT = 10.0;
	/** Actions usually finish within a tick; the companion still visibly attends to them this long. */
	static final double ACTION_LINGER = 1.4;
	/** How long the companion keeps looking at the block an action named. */
	static final double ATTENTION_SECONDS = 2.6;
	/** Reading time of a line shown without TTS: per character, plus a floor and a ceiling. */
	static final double READ_SECONDS_PER_CHAR = 0.06;
	static final double READ_MIN = 1.6;
	/**
	 * An accepted {@code say} is shown on the client's next tick, a moment after the HTTP thread accepted it: the
	 * companion is already answering, so this bridges the gap instead of flashing IDLE between waiting and speaking.
	 */
	static final double SAY_GRACE = 1.0;
	static final double READ_MAX = 8.0;
	/** TTS that was queued but has not started within this long is assumed lost. */
	static final double TTS_START_TIMEOUT = 6.0;
	/** Playback longer than this is assumed stuck (the Core's TTS timeout is shorter). */
	static final double SPEECH_MAX = 40.0;
	/** Idle this long, with the player standing still as long, before relaxing. */
	public static final double RELAX_AFTER = 15.0;

	public enum Reaction { SUCCESS, FAILURE }

	private final String configuredDot;

	private String session;
	private String endedSession;
	private String boundDot;

	private boolean voice;
	private double voiceSince;
	private boolean waiting;
	private double waitingSince;
	private int pendingActions;
	private double lastActionAccepted;
	private double actionUntil = Double.NEGATIVE_INFINITY;
	private double lineUntil = Double.NEGATIVE_INFINITY;
	/** TTS jobs in Core order (single worker, FIFO): true for this companion's lines. */
	private final ArrayDeque<Boolean> queuedSpeech = new ArrayDeque<>();
	private double ttsQueuedAt;
	private boolean speechPlaying;
	private boolean speechOwned;
	private double speechSince;
	private double lastActivity = Double.NEGATIVE_INFINITY;
	private CompanionActivity.Target attention;
	private double attentionUntil = Double.NEGATIVE_INFINITY;
	private Reaction pendingReaction;
	private int ignoredSignals;

	/** @param companionDot the Dot id this companion represents, or {@link #AUTO} */
	public ActivityTracker(String companionDot) {
		this.configuredDot = companionDot == null || companionDot.isBlank() ? AUTO : companionDot;
	}

	public void accept(Signal s, double now) {
		if (s.kind() == Kind.SESSION_STARTED) {
			startSession(s.sessionId());
			return;
		}
		if (s.kind() == Kind.SESSION_ENDED) {
			if (s.sessionId() != null && s.sessionId().equals(endedSession)) return;
			// An old connection can finish after a replacement is already active.
			if (session == null || s.sessionId() == null || session.equals(s.sessionId())) reset();
			endedSession = s.sessionId();
			return;
		}
		if (s.sessionId() != null) {
			if (s.sessionId().equals(endedSession)) return; // late signal of a finished session
			if (!s.sessionId().equals(session)) startSession(s.sessionId());
		}
		switch (s.kind()) {
			case VOICE_STARTED -> {
				voice = true;
				voiceSince = now;
				touch(now);
			}
			case VOICE_ENDED -> {
				voice = false;
				touch(now);
			}
			case PLAYER_MESSAGE -> {
				waiting = true;
				waitingSince = now;
				touch(now);
			}
			case ACTION_ACCEPTED -> {
				if (!mine(s)) return;
				answered(now);
				if ("say".equals(s.actionType())) lineUntil = Math.max(lineUntil, now + SAY_GRACE);
				else {
					pendingActions++;
					lastActionAccepted = now;
					attend(s.target(), now);
				}
			}
			case ACTION_FINISHED -> {
				if (!mine(s) || "say".equals(s.actionType())) return;
				if (pendingActions > 0) pendingActions--;
				actionUntil = now + ACTION_LINGER;
				attend(s.target(), now);
				pendingReaction = s.ok() ? Reaction.SUCCESS : Reaction.FAILURE;
				touch(now);
			}
			case LINE_SHOWN -> {
				boolean own = mine(s);
				if (s.ok()) {
					queuedSpeech.addLast(own);
					if (queuedSpeech.size() > 16) queuedSpeech.removeFirst();
					if (own) ttsQueuedAt = now;
				}
				if (!own) return;
				answered(now);
				lineUntil = now + Math.max(READ_MIN, Math.min(READ_MAX, s.textLength() * READ_SECONDS_PER_CHAR));
			}
			case SPEECH_STARTED -> {
				Boolean own = queuedSpeech.pollFirst();
				speechPlaying = true;
				speechOwned = own != null && own;
				speechSince = now;
				if (speechOwned) touch(now);
			}
			case SPEECH_ENDED -> {
				if (speechOwned) touch(now);
				speechPlaying = false;
				speechOwned = false;
			}
			default -> {}
		}
	}

	/** The state to show now. @param playerStillSeconds how long the player has not moved */
	public ActivityState state(double now, double playerStillSeconds) {
		if (voice && now - voiceSince < LISTEN_TIMEOUT) return ActivityState.LISTENING;
		if (speaking(now)) return ActivityState.SPEAKING;
		if ((pendingActions > 0 && now - lastActionAccepted < ACTION_TIMEOUT) || now < actionUntil) return ActivityState.EXECUTING_ACTION;
		if (waiting && now - waitingSince < WAIT_TIMEOUT) return ActivityState.WAITING_RESPONSE;
		if (now - lastActivity >= RELAX_AFTER && playerStillSeconds >= RELAX_AFTER) return ActivityState.RELAXED;
		return ActivityState.IDLE;
	}

	private boolean speaking(double now) {
		if (speechPlaying && speechOwned && now - speechSince < SPEECH_MAX) return true;
		// TTS queued for our line but not started yet: the line is already on screen.
		boolean ttsExpected = queuedSpeech.contains(Boolean.TRUE) && now - ttsQueuedAt < TTS_START_TIMEOUT;
		return now < lineUntil || ttsExpected;
	}

	/** The block the companion attends to, or null. */
	public CompanionActivity.Target attention(double now) {
		return now < attentionUntil ? attention : null;
	}

	/** One-shot reaction to the last finished action of this companion, consumed by the caller. */
	public Reaction takeReaction() {
		Reaction r = pendingReaction;
		pendingReaction = null;
		return r;
	}

	/** The Dot id this companion is bound to in the current session, or null before the first one acts. */
	public String boundDot() {
		return boundDot;
	}

	public String session() {
		return session;
	}

	/** Signals of other Dots ignored so far (diagnostics). */
	public int ignoredSignals() {
		return ignoredSignals;
	}

	/** World left or the avatar restarted: forget the session, its Dot and every pending state. The id of a session that
	 * already ended is kept, so its late signals stay ignored. */
	public void reset() {
		session = null;
		boundDot = null;
		voice = false;
		waiting = false;
		pendingActions = 0;
		actionUntil = lineUntil = attentionUntil = lastActivity = Double.NEGATIVE_INFINITY;
		queuedSpeech.clear();
		speechPlaying = speechOwned = false;
		attention = null;
		pendingReaction = null;
	}

	private void startSession(String id) {
		if (id != null && (id.equals(session) || id.equals(endedSession))) return;
		if (session != null) endedSession = session;
		reset();
		session = id;
	}

	private boolean mine(Signal s) {
		String dot = s.dotId();
		if (dot == null) return false;
		if (boundDot == null) boundDot = AUTO.equals(configuredDot) ? dot : configuredDot;
		if (boundDot.equals(dot)) return true;
		ignoredSignals++;
		return false;
	}

	private void answered(double now) {
		waiting = false;
		touch(now);
	}

	private void attend(CompanionActivity.Target target, double now) {
		if (target == null) return;
		attention = target;
		attentionUntil = now + ATTENTION_SECONDS;
	}

	private void touch(double now) {
		lastActivity = now;
	}
}
