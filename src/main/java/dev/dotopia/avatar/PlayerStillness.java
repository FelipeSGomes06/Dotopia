package dev.dotopia.avatar;

/**
 * How long the host player has stood still (no movement, no turning), counted in client ticks. Drives a purely
 * visual cue: a companion left alone for a while relaxes and closes its eyes, and wakes when the player moves.
 * It is not the Companion Core's state.
 */
final class PlayerStillness {
	static final double TICKS_PER_SECOND = 20.0;
	/** Below these the player counts as still (blocks per tick, degrees per tick). */
	static final double MOVE_EPSILON = 1e-3;
	static final float TURN_EPSILON = 0.5f;

	private boolean initialised;
	private double x, y, z;
	private float yaw, pitch;
	private long stillTicks;

	void reset() {
		initialised = false;
		stillTicks = 0;
	}

	void tick(double px, double py, double pz, float playerYaw, float playerPitch) {
		boolean moved = !initialised || Math.abs(px - x) > MOVE_EPSILON || Math.abs(py - y) > MOVE_EPSILON || Math.abs(pz - z) > MOVE_EPSILON
				|| Math.abs(playerYaw - yaw) > TURN_EPSILON || Math.abs(playerPitch - pitch) > TURN_EPSILON;
		stillTicks = moved ? 0 : stillTicks + 1;
		initialised = true;
		x = px;
		y = py;
		z = pz;
		yaw = playerYaw;
		pitch = playerPitch;
	}

	double stillSeconds() {
		return stillTicks / TICKS_PER_SECOND;
	}
}
