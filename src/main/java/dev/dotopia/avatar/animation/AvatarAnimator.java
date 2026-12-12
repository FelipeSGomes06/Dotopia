package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.AvatarModel;

import java.util.random.RandomGenerator;

/**
 * The companion's animation, in layers applied every frame in this order (handoff 4, 5, 15 and 19.5):
 * <ol>
 *   <li>the body's {@code idle} clip;</li>
 *   <li>{@link CompanionBehavior}: float, posture of the activity state, lean, reactions, body turn
 *       ({@code hover} and {@code body_motion} only);</li>
 *   <li>the face: {@code blink} at irregular intervals (sometimes twice), never while relaxed and never during a
 *       {@code relax_in} / {@code relax_out} transition, which always runs to its end;</li>
 *   <li>gaze ({@link GazeRig}), last, so its corrective morphs see this frame's blink and relax weights.</li>
 * </ol>
 * Missing clips are simply skipped. Render-thread only.
 */
public final class AvatarAnimator {
	public enum Expression { NEUTRAL, RELAXED }

	enum FaceState { OPEN, CLOSING, CLOSED, OPENING }

	/** Seconds between blinks: irregular, so the companion does not look mechanical. */
	static final float BLINK_MIN_INTERVAL = 2.5f;
	static final float BLINK_MAX_INTERVAL = 6.0f;
	/** Chance that a blink is followed by a second, quick one. */
	static final double DOUBLE_BLINK_CHANCE = 0.15;
	/** Chance that a large glance starts with a blink, as eyes often do. */
	static final double GLANCE_BLINK_CHANCE = 0.4;
	/** Time running backwards by more than this (new world, new game time) restarts the animation. */
	private static final double REWIND_TOLERANCE = 1.0;

	private final BoundClip idle;
	private final BoundClip blink;
	private final BoundClip relaxIn;
	private final BoundClip relaxOut;
	private final RandomGenerator random;
	private final CompanionBehavior behavior;
	private final CompanionBehavior.Input idleInput = new CompanionBehavior.Input();

	private Expression target = Expression.NEUTRAL;
	private FaceState face = FaceState.OPEN;
	private double stateStart;
	private double blinkStart = -1;
	private double nextBlink = Double.NaN;
	private double lastTime = Double.NaN;

	public AvatarAnimator(AvatarModel model, RandomGenerator random) {
		this.idle = clip(model, "idle");
		this.blink = clip(model, "blink");
		this.relaxIn = clip(model, "relax_in");
		this.relaxOut = clip(model, "relax_out");
		this.random = random;
		this.behavior = new CompanionBehavior(model, new GazeRig(model.gaze()), random);
	}

	public CompanionBehavior behavior() {
		return behavior;
	}

	/** The expression the face should settle in; transitions play from the current state. */
	public void setTargetExpression(Expression expression) {
		target = expression;
	}

	/** Idle behaviour looking straight ahead, keeping the expression set by {@link #setTargetExpression} (tests, previews). */
	public void update(double seconds, AvatarPose pose) {
		run(seconds, pose, idleInput);
	}

	/**
	 * Resets the pose to rest and applies every layer for time {@code seconds} (monotonic, frozen while paused).
	 * The activity state of {@code input} also picks the face: relaxed-closed for {@link ActivityState#RELAXED}.
	 */
	public void update(double seconds, AvatarPose pose, CompanionBehavior.Input input) {
		target = input.state == ActivityState.RELAXED ? Expression.RELAXED : Expression.NEUTRAL;
		run(seconds, pose, input);
	}

	private void run(double seconds, AvatarPose pose, CompanionBehavior.Input input) {
		if (Double.isNaN(lastTime) || seconds < lastTime - REWIND_TOLERANCE) restart(seconds);
		lastTime = seconds;
		pose.reset();
		if (idle != null && idle.duration() > 0f) idle.apply((float) (seconds % idle.duration()), pose);
		behavior.applyBody(seconds, input, pose);
		if (behavior.glanceStarted() && random.nextDouble() < GLANCE_BLINK_CHANCE) requestBlink(seconds);
		updateFace(seconds, pose);
		behavior.applyEyes(pose);
	}

	/** Starts a blink now if the eyes are open and not already blinking. */
	void requestBlink(double now) {
		if (face == FaceState.OPEN && blink != null && !blinking(now) && target == Expression.NEUTRAL) nextBlink = now;
	}

	FaceState faceState() {
		return face;
	}

	private void restart(double now) {
		face = FaceState.OPEN;
		blinkStart = -1;
		nextBlink = now + nextBlinkInterval();
	}

	private void updateFace(double now, AvatarPose pose) {
		boolean canRelax = relaxIn != null && relaxOut != null;
		switch (face) {
			case OPEN -> {
				if (blinking(now)) {
					blink.apply((float) (now - blinkStart), pose);
					return;
				}
				blinkStart = -1;
				if (target == Expression.RELAXED && canRelax) {
					enter(FaceState.CLOSING, now);
					relaxIn.apply(0f, pose);
				} else if (blink != null && now >= nextBlink) {
					blinkStart = now;
					nextBlink = now + nextBlinkInterval();
					blink.apply(0f, pose);
				}
			}
			case CLOSING -> {
				relaxIn.apply((float) (now - stateStart), pose);
				if (now - stateStart >= relaxIn.duration()) enter(target == Expression.RELAXED ? FaceState.CLOSED : FaceState.OPENING, now);
			}
			case CLOSED -> {
				relaxIn.apply(relaxIn.duration(), pose);
				if (target == Expression.NEUTRAL) enter(FaceState.OPENING, now);
			}
			case OPENING -> {
				relaxOut.apply((float) (now - stateStart), pose);
				if (now - stateStart >= relaxOut.duration()) {
					enter(FaceState.OPEN, now);
					nextBlink = now + nextBlinkInterval();
				}
			}
		}
	}

	private boolean blinking(double now) {
		return blink != null && blinkStart >= 0 && now - blinkStart < blink.duration();
	}

	private void enter(FaceState state, double now) {
		face = state;
		stateStart = now;
	}

	private double nextBlinkInterval() {
		if (random.nextDouble() < DOUBLE_BLINK_CHANCE) return (blink != null ? blink.duration() : 0) + 0.12 + random.nextDouble() * 0.15;
		return BLINK_MIN_INTERVAL + random.nextDouble() * (BLINK_MAX_INTERVAL - BLINK_MIN_INTERVAL);
	}

	private static BoundClip clip(AvatarModel model, String name) {
		AnimationClip clip = model.clips().get(name);
		return clip == null ? null : BoundClip.bind(clip, model);
	}
}
