package dev.dotopia.avatar.activity;

/** What the companion is visibly doing; see {@link ActivityTracker} for what each one is derived from. */
public enum ActivityState {
	IDLE,
	LISTENING,
	WAITING_RESPONSE,
	SPEAKING,
	EXECUTING_ACTION,
	RELAXED
}
