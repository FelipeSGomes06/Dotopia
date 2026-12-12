package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.AvatarModel;

import java.util.OptionalInt;
import java.util.random.RandomGenerator;

/**
 * Basic visual behaviour built only from the clips authored in the V1 GLBs (handoff 4, 5 and 19.5):
 * <ul>
 *   <li>the body's {@code idle} loop, plus a gentle procedural float on {@code hover} (handoff 5, layer 1);</li>
 *   <li>{@code blink} at irregular intervals, never while the eyes are relaxed-closed;</li>
 *   <li>{@code relax_in} / {@code relax_out} between {@code expr_neutral} and {@code expr_relaxed_closed},
 *       always starting from the neutral face and never cut mid-transition.</li>
 * </ul>
 * Gaze and the behavioural state machine come later (Integration 03). Missing clips are simply skipped.
 * Render-thread only.
 */
public final class AvatarAnimator {
	public enum Expression { NEUTRAL, RELAXED }

	enum FaceState { OPEN, CLOSING, CLOSED, OPENING }

	/** Seconds between blinks: irregular, so the companion does not look mechanical. */
	static final float BLINK_MIN_INTERVAL = 2.5f;
	static final float BLINK_MAX_INTERVAL = 6.0f;
	/** Procedural float on the hover node, in asset units (1 = body diameter), and its period in seconds. */
	static final float FLOAT_AMPLITUDE = 0.05f;
	static final float FLOAT_PERIOD = 3.2f;
	/** Time running backwards by more than this (new world, new game time) restarts the animation. */
	private static final double REWIND_TOLERANCE = 1.0;

	private final BoundClip idle;
	private final BoundClip blink;
	private final BoundClip relaxIn;
	private final BoundClip relaxOut;
	private final int hoverNode;
	private final RandomGenerator random;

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
		OptionalInt hover = model.rig().indexOf("hover");
		this.hoverNode = hover.orElse(-1);
		this.random = random;
	}

	/** The expression the face should settle in; transitions play from the current state. */
	public void setTargetExpression(Expression expression) {
		target = expression;
	}

	/**
	 * Resets the pose to rest and applies every layer for time {@code seconds} (monotonic game time).
	 */
	public void update(double seconds, AvatarPose pose) {
		if (Double.isNaN(lastTime) || seconds < lastTime - REWIND_TOLERANCE) restart(seconds);
		lastTime = seconds;
		pose.reset();
		if (idle != null && idle.duration() > 0f) idle.apply((float) (seconds % idle.duration()), pose);
		if (hoverNode >= 0) pose.translate(hoverNode, 0f, (float) (Math.sin(seconds * 2 * Math.PI / FLOAT_PERIOD) * FLOAT_AMPLITUDE), 0f);
		updateFace(seconds, pose);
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
		return BLINK_MIN_INTERVAL + random.nextDouble() * (BLINK_MAX_INTERVAL - BLINK_MIN_INTERVAL);
	}

	private static BoundClip clip(AvatarModel model, String name) {
		AnimationClip clip = model.clips().get(name);
		return clip == null ? null : BoundClip.bind(clip, model);
	}
}
