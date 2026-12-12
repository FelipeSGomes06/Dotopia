package dev.dotopia.avatar.animation;

/**
 * A damped spring towards a moving target: the building block of every procedural layer. Under-damped springs
 * (damping &lt; 1) overshoot slightly and settle, which gives follow-through for free; critically damped ones
 * ease in and out. Stepped in fixed sub-steps, so the motion is the same at 30 or 240 frames per second.
 */
final class Spring {
	/** Largest integration step, in seconds. */
	private static final float STEP = 1f / 120f;
	/** Longer frames (a hitch, a world load) are not simulated in full: the spring just continues. */
	private static final float MAX_FRAME = 0.1f;

	private final float omega;
	private final float damping;
	float value;
	float velocity;

	/** @param frequencyHz natural frequency; @param damping 1 = critical */
	Spring(float frequencyHz, float damping) {
		this.omega = (float) (2 * Math.PI * frequencyHz);
		this.damping = damping;
	}

	float update(float target, float dt) {
		float remaining = Math.min(Math.max(dt, 0f), MAX_FRAME);
		while (remaining > 0f) {
			float h = Math.min(STEP, remaining);
			float accel = omega * omega * (target - value) - 2f * damping * omega * velocity;
			velocity += accel * h;
			value += velocity * h;
			remaining -= h;
		}
		return value;
	}

	void snap(float v) {
		value = v;
		velocity = 0f;
	}
}
