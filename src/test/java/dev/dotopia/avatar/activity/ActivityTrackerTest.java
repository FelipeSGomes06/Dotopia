package dev.dotopia.avatar.activity;

import dev.dotopia.core.CompanionActivity.Kind;
import dev.dotopia.core.CompanionActivity.Signal;
import dev.dotopia.core.CompanionActivity.Target;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** Visual activity derived only from Core signals: transitions, priorities, timeouts, sessions and identities. */
class ActivityTrackerTest {
	private static final String S1 = "session-1";
	private static final String S2 = "session-2";
	/** The player is moving: never relaxed for that reason. */
	private static final double MOVING = 0;

	private static Signal signal(Kind kind, String session) {
		return new Signal(kind, session, null, null, true, null, 0, 0);
	}

	private static Signal action(Kind kind, String dot, String type, boolean ok, Target target) {
		return new Signal(kind, S1, dot, type, ok, target, 0, 0);
	}

	private static Signal line(String dot, int length, boolean tts) {
		return new Signal(Kind.LINE_SHOWN, S1, dot, "say", tts, null, length, 0);
	}

	@Test
	void anAcceptedLineGoesStraightFromWaitingToSpeaking() {
		ActivityTracker t = started();
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), 1);
		assertEquals(ActivityState.WAITING_RESPONSE, t.state(1.5, MOVING));
		t.accept(action(Kind.ACTION_ACCEPTED, "dot-a", "say", true, null), 2);
		assertEquals(ActivityState.SPEAKING, t.state(2.05, MOVING), "no IDLE tick before the line reaches the screen");
		t.accept(line("dot-a", 40, true), 2.05);
		assertEquals(ActivityState.SPEAKING, t.state(2.1, MOVING));
		ActivityTracker lost = started();
		lost.accept(action(Kind.ACTION_ACCEPTED, "dot-a", "say", true, null), 2);
		assertEquals(ActivityState.IDLE, lost.state(2 + ActivityTracker.SAY_GRACE + 0.01, MOVING), "bounded if the line never comes");
	}

	private static ActivityTracker started() {
		ActivityTracker t = new ActivityTracker(ActivityTracker.AUTO);
		t.accept(signal(Kind.SESSION_STARTED, S1), 0);
		return t;
	}

	@Test
	void aConversationGoesThroughListeningWaitingSpeakingAndBackToIdle() {
		ActivityTracker t = started();
		assertEquals(ActivityState.IDLE, t.state(0, MOVING));
		t.accept(signal(Kind.VOICE_STARTED, S1), 1);
		assertEquals(ActivityState.LISTENING, t.state(2, MOVING), "push-to-talk held");
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), 4);
		t.accept(signal(Kind.VOICE_ENDED, S1), 4);
		assertEquals(ActivityState.WAITING_RESPONSE, t.state(5, MOVING), "message sent, no answer yet");
		t.accept(line("local", 40, false), 7);
		assertEquals(ActivityState.SPEAKING, t.state(7.5, MOVING), "the companion's line is on screen");
		double read = 40 * ActivityTracker.READ_SECONDS_PER_CHAR;
		assertEquals(ActivityState.IDLE, t.state(7 + read + 0.01, MOVING), "line read, nothing pending");
	}

	@Test
	void prioritiesAreFixed() {
		ActivityTracker t = started();
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), 0);
		t.accept(action(Kind.ACTION_ACCEPTED, "local", "place_block", true, null), 0.1);
		assertEquals(ActivityState.EXECUTING_ACTION, t.state(0.2, MOVING), "executing beats waiting (and answers it)");
		t.accept(line("local", 50, false), 0.3);
		assertEquals(ActivityState.SPEAKING, t.state(0.4, MOVING), "speaking beats executing");
		t.accept(signal(Kind.VOICE_STARTED, S1), 0.5);
		assertEquals(ActivityState.LISTENING, t.state(0.6, MOVING), "listening beats everything: the player is talking");
		t.accept(signal(Kind.VOICE_ENDED, S1), 0.7);
		assertEquals(ActivityState.SPEAKING, t.state(0.8, MOVING));
	}

	@Test
	void waitingGivesUpWhenNobodyAnswers() {
		ActivityTracker t = started();
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), 10);
		assertEquals(ActivityState.WAITING_RESPONSE, t.state(10 + ActivityTracker.WAIT_TIMEOUT - 0.1, MOVING));
		assertEquals(ActivityState.IDLE, t.state(10 + ActivityTracker.WAIT_TIMEOUT, MOVING), "never waits forever");
	}

	@Test
	void stuckSignalsTimeOut() {
		ActivityTracker t = started();
		t.accept(signal(Kind.VOICE_STARTED, S1), 0);
		assertEquals(ActivityState.IDLE, t.state(ActivityTracker.LISTEN_TIMEOUT, MOVING), "a lost VOICE_ENDED does not listen forever");
		t.accept(action(Kind.ACTION_ACCEPTED, "local", "move", true, null), 100);
		assertEquals(ActivityState.EXECUTING_ACTION, t.state(101, MOVING));
		assertEquals(ActivityState.IDLE, t.state(100 + ActivityTracker.ACTION_TIMEOUT, MOVING), "an action that never reports back");
		t.accept(line("local", 10, true), 200);
		t.accept(signal(Kind.SPEECH_STARTED, null), 201);
		assertEquals(ActivityState.SPEAKING, t.state(220, MOVING), "TTS still playing");
		assertEquals(ActivityState.IDLE, t.state(201 + ActivityTracker.SPEECH_MAX, MOVING), "a playback that never ends");
	}

	@Test
	void speakingFollowsTheActualPlaybackWhenTtsIsOn() {
		ActivityTracker t = started();
		t.accept(line("local", 5, true), 0);
		assertEquals(ActivityState.SPEAKING, t.state(1, MOVING), "line shown, TTS about to start");
		t.accept(signal(Kind.SPEECH_STARTED, null), 1.5);
		assertEquals(ActivityState.SPEAKING, t.state(5, MOVING), "longer than the reading time: the voice is still playing");
		t.accept(signal(Kind.SPEECH_ENDED, null), 6);
		assertEquals(ActivityState.IDLE, t.state(6.1, MOVING), "playback over");
	}

	@Test
	void anotherDotsSpeechAndActionsDoNotDriveThisCompanion() {
		ActivityTracker t = new ActivityTracker("local");
		t.accept(signal(Kind.SESSION_STARTED, S1), 0);
		t.accept(line("red-account", 30, true), 0);
		t.accept(signal(Kind.SPEECH_STARTED, null), 0.5);
		assertEquals(ActivityState.IDLE, t.state(1, MOVING), "a friend's Dot is speaking, not ours");
		t.accept(action(Kind.ACTION_FINISHED, "red-account", "break_block", true, new Target("minecraft:overworld", 1, 2, 3)), 1);
		assertNull(t.takeReaction());
		assertNull(t.attention(1.1));
		assertEquals(2, t.ignoredSignals());
		t.accept(signal(Kind.SPEECH_ENDED, null), 2);
		t.accept(line("local", 5, true), 3);
		t.accept(signal(Kind.SPEECH_STARTED, null), 3.2);
		assertEquals(ActivityState.SPEAKING, t.state(9, MOVING), "our own line, in TTS queue order");
	}

	@Test
	void autoBindsToTheFirstDotThatActsInTheSession() {
		ActivityTracker t = started();
		assertNull(t.boundDot());
		t.accept(action(Kind.ACTION_ACCEPTED, "dot-a", "move", true, null), 0);
		t.accept(action(Kind.ACTION_ACCEPTED, "dot-b", "move", true, null), 0);
		assertEquals("dot-a", t.boundDot());
		assertEquals(1, t.ignoredSignals());
		t.accept(signal(Kind.SESSION_STARTED, S2), 1);
		assertNull(t.boundDot(), "a new session binds afresh");
	}

	@Test
	void actionsGiveAttentionAndAOneShotReaction() {
		ActivityTracker t = started();
		Target block = new Target("minecraft:overworld", 10, 64, -3);
		t.accept(action(Kind.ACTION_ACCEPTED, "local", "place_block", true, block), 0);
		assertEquals(block, t.attention(0.1));
		t.accept(action(Kind.ACTION_FINISHED, "local", "place_block", true, block), 0.05);
		assertEquals(ActivityTracker.Reaction.SUCCESS, t.takeReaction());
		assertNull(t.takeReaction(), "consumed once");
		assertEquals(ActivityState.EXECUTING_ACTION, t.state(0.05 + ActivityTracker.ACTION_LINGER - 0.01, MOVING), "visible a moment");
		assertEquals(ActivityState.IDLE, t.state(0.05 + ActivityTracker.ACTION_LINGER, MOVING));
		assertNull(t.attention(0.05 + ActivityTracker.ATTENTION_SECONDS));
		t.accept(action(Kind.ACTION_FINISHED, "local", "break_block", false, block), 5);
		assertEquals(ActivityTracker.Reaction.FAILURE, t.takeReaction());
	}

	@Test
	void sessionEndCancelsEverythingAndLateSignalsAreIgnored() {
		ActivityTracker t = started();
		t.accept(signal(Kind.VOICE_STARTED, S1), 0);
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), 0);
		t.accept(action(Kind.ACTION_ACCEPTED, "local", "move", true, null), 0);
		t.accept(signal(Kind.SESSION_ENDED, S1), 1);
		assertEquals(ActivityState.IDLE, t.state(1, MOVING), "nothing outlives its session");
		assertNull(t.takeReaction());
		t.accept(action(Kind.ACTION_FINISHED, "local", "move", false, null), 1.1); // the Core fails queued actions on close
		t.accept(signal(Kind.VOICE_ENDED, S1), 1.1);
		assertNull(t.takeReaction(), "late results of a closed session never react");
		assertNull(t.session());
		t.accept(signal(Kind.SESSION_STARTED, S2), 2);
		assertEquals(S2, t.session());
		assertEquals(ActivityState.IDLE, t.state(2, MOVING));
	}

	@Test
	void aSignalOfANewSessionReplacesTheOldOne() {
		ActivityTracker t = started();
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), 0);
		t.accept(signal(Kind.VOICE_STARTED, S2), 1); // SESSION_STARTED of S2 not seen (avatar restarted)
		assertEquals(S2, t.session());
		assertEquals(ActivityState.LISTENING, t.state(1.5, MOVING));
		t.accept(signal(Kind.VOICE_ENDED, S2), 2);
		assertEquals(ActivityState.IDLE, t.state(2.5, MOVING), "S1's message is not waited for in S2");
	}

	@Test
	void relaxesOnlyAfterQuietAndStillness() {
		ActivityTracker t = started();
		double r = ActivityTracker.RELAX_AFTER;
		assertEquals(ActivityState.RELAXED, t.state(r, r));
		assertEquals(ActivityState.IDLE, t.state(r, r - 1), "player moved recently");
		t.accept(signal(Kind.PLAYER_MESSAGE, S1), r + 1);
		assertEquals(ActivityState.WAITING_RESPONSE, t.state(r + 2, 100), "an interaction wakes it");
		assertEquals(ActivityState.WAITING_RESPONSE, t.state(2 * r + 0.5, 100), "still waiting: not relaxed while a message is open");
		assertEquals(ActivityState.RELAXED, t.state(r + 1 + ActivityTracker.WAIT_TIMEOUT, 100), "given up and quiet long enough");
		assertEquals(ActivityState.IDLE, t.state(r + 1 + ActivityTracker.WAIT_TIMEOUT, r - 1), "but only while the player is still");
	}

	@Test
	void lateCloseAndResultsDoNotReplaceAnActiveSession() {
		ActivityTracker t = started();
		t.accept(signal(Kind.SESSION_STARTED, S2), 1);
		t.accept(signal(Kind.VOICE_STARTED, S2), 1.1);
		t.accept(action(Kind.ACTION_FINISHED, "local", "move", false, null), 1.2);
		t.accept(signal(Kind.SESSION_ENDED, S1), 1.3);
		t.accept(signal(Kind.SESSION_STARTED, S1), 1.4);
		assertEquals(S2, t.session());
		assertEquals(ActivityState.LISTENING, t.state(1.5, MOVING));
		assertNull(t.takeReaction());
	}

	@Test
	void duplicateSessionStartKeepsActivity() {
		ActivityTracker t = started();
		t.accept(signal(Kind.VOICE_STARTED, S1), 1);
		t.accept(signal(Kind.SESSION_STARTED, S1), 1.1);
		assertEquals(ActivityState.LISTENING, t.state(1.2, MOVING));
	}
}
