package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.activity.ActivityTracker;
import dev.dotopia.avatar.model.AvatarModel;
import org.joml.Quaternionf;

import java.util.random.RandomGenerator;

/**
 * The procedural "alive" layer shared by every body: it only moves the semantic rig nodes {@code hover} and
 * {@code body_motion} and chooses where the eyes look, so silhouettes, face fitting and accessory attachment stay
 * exactly as authored (everything under {@code body_motion} moves together; nothing deforms against anything else).
 *
 * <p>Each activity state is a <em>posture</em> (tilt, lean, float rhythm, gaze behaviour). Postures are targets for
 * damped springs, so changing state eases in and out with a little follow-through instead of snapping. One-shot
 * reactions (success bounce, failure hesitation, waking up) play on top. Gaze beyond the eye limits turns the body
 * instead of pushing the eyes. All motion is time-based (frame-rate independent).
 *
 * <p>Angles in degrees; model space is glTF: front +Z, up +Y, the character's left +X. Render-thread only.
 */
public final class CompanionBehavior {
	/** Gentle float, in asset units (1 = body diameter): main swell plus a slower, incommensurate one. */
	static final float FLOAT_AMPLITUDE = 0.045f;
	static final float FLOAT_PERIOD = 3.2f;
	static final float SWELL_PERIOD = 5.3f;
	/** Beyond this share of the eye range the body turns to help (the eyes keep the rest). */
	static final float EYE_SHARE = 0.6f;
	/** Kept under ~55° so the face stays readable from the player (75° showed a profile in game). */
	static final float MAX_BODY_TURN = 55f;
	static final float MAX_BODY_PITCH = 14f;
	/** Lean per block/s of the companion's own motion, and its cap. */
	static final float LEAN_PER_SPEED = 3.5f;
	static final float MAX_LEAN = 9f;

	/** Per-frame input from the client: what to look at and how the companion moves. */
	public static final class Input {
		public ActivityState state = ActivityState.IDLE;
		/** Direction to the player's eyes, model space. */
		public float playerYaw, playerPitch;
		/** Direction to the block the companion attends to, when {@link #hasAttention}. */
		public boolean hasAttention;
		public float attentionYaw, attentionPitch;
		/** The companion's velocity in its own frame, blocks per second (forward = towards its face). */
		public float speedForward, speedSide;
		/** One-shot reaction to start this frame, or null. */
		public ActivityTracker.Reaction reaction;
	}

	enum Oneshot { NONE, SUCCESS, FAILURE, WAKE }

	private final int hover;
	private final int bodyMotion;
	private final GazeRig gaze;
	private final RandomGenerator random;

	private final Spring tiltRoll = new Spring(1.6f, 0.7f);
	private final Spring tiltPitch = new Spring(1.6f, 0.7f);
	private final Spring turn = new Spring(1.1f, 0.8f);
	private final Spring leanForward = new Spring(1.3f, 0.5f);
	private final Spring leanSide = new Spring(1.3f, 0.5f);
	private final Spring floatAmount = new Spring(0.5f, 1f);
	private final Spring floatRate = new Spring(0.4f, 1f);
	private final Spring sink = new Spring(0.6f, 1f);
	private final Spring eyeYaw = new Spring(4.5f, 0.95f);
	private final Spring eyePitch = new Spring(4.5f, 0.95f);
	private final Spring talk = new Spring(1.5f, 1f);

	private double floatPhase;
	private double swellPhase;
	private double talkPhase;
	private double lastTime = Double.NaN;
	private ActivityState previous = ActivityState.IDLE;
	private float listenSide = 1f;
	private double glanceUntil = -1;
	private double nextGlance;
	private float glanceYaw, glancePitch;
	private boolean glanceStarted;
	private Oneshot oneshot = Oneshot.NONE;
	private double oneshotStart;
	private float shakeSign = 1f;
	private final Quaternionf q = new Quaternionf();
	private final Quaternionf rest = new Quaternionf();

	public CompanionBehavior(AvatarModel model, GazeRig gaze, RandomGenerator random) {
		this.hover = model.rig().indexOf("hover").orElse(-1);
		this.bodyMotion = model.rig().indexOf("body_motion").orElse(-1);
		this.gaze = gaze;
		this.random = random;
		floatAmount.snap(1f);
		floatRate.snap(1f);
	}

	/** True once when a glance large enough to deserve a blink has just started. */
	boolean glanceStarted() {
		boolean g = glanceStarted;
		glanceStarted = false;
		return g;
	}

	Oneshot oneshot() {
		return oneshot;
	}

	/** Body layer: float, posture, lean and reactions. Call after the idle clip, before the face layers. */
	public void applyBody(double now, Input in, AvatarPose pose) {
		float dt = step(now);
		ActivityState s = in.state;
		if (s != previous) enterState(s, now);
		if (in.reaction != null) start(in.reaction == ActivityTracker.Reaction.SUCCESS ? Oneshot.SUCCESS : Oneshot.FAILURE, now);

		Posture p = posture(s, now);
		floatAmount.update(p.floatAmount, dt);
		floatRate.update(p.floatRate, dt);
		sink.update(p.sink, dt);
		talk.update(s == ActivityState.SPEAKING ? 1f : 0f, dt);

		// Where to look and how much of it the body takes.
		Look look = look(in, now);
		float wantTurn = excess(look.yaw, gaze.maxYaw() * EYE_SHARE, MAX_BODY_TURN);
		float wantPitch = excess(look.pitch, gaze.maxPitch() * EYE_SHARE, MAX_BODY_PITCH);
		turn.update(wantTurn, dt);
		tiltRoll.update(p.roll, dt);
		// Leaning forward (positive about +X) lowers the gaze: looking down leans in, looking up leans back.
		tiltPitch.update(p.lean - wantPitch * 0.8f, dt);
		leanForward.update(clamp(in.speedForward * LEAN_PER_SPEED, MAX_LEAN), dt);
		leanSide.update(clamp(in.speedSide * LEAN_PER_SPEED, MAX_LEAN), dt);

		floatPhase += dt * floatRate.value / FLOAT_PERIOD;
		swellPhase += dt * floatRate.value / SWELL_PERIOD;
		talkPhase += dt * 2.3;
		float bob = (float) (0.78 * Math.sin(2 * Math.PI * floatPhase) + 0.22 * Math.sin(2 * Math.PI * swellPhase + 1.3));
		float y = bob * FLOAT_AMPLITUDE * floatAmount.value - sink.value;
		float nod = 0f;
		if (talk.value > 0.01f) {
			// Restrained "talking" rhythm: syllable-like bumps under a slow, irregular envelope.
			double envelope = 0.55 + 0.45 * Math.sin(2 * Math.PI * talkPhase * 0.23) * Math.sin(2 * Math.PI * talkPhase * 0.37 + 0.7);
			float beat = (float) Math.max(0, Math.sin(2 * Math.PI * talkPhase));
			y += talk.value * 0.016f * beat * (float) envelope;
			nod = talk.value * 2.2f * beat * (float) envelope;
		}

		float roll = tiltRoll.value - leanSide.value;
		float pitch = tiltPitch.value + leanForward.value + nod;
		float yaw = turn.value;
		float stretch = 1f;
		double t = now - oneshotStart;
		switch (oneshot) {
			case SUCCESS -> {
				// Anticipation squash, hop with stretch, landing squash, settle.
				y += 0.11f * hop(t, 0.12, 0.5);
				stretch = (float) (1 - 0.07 * bump(t, 0.0, 0.12, 0.2) + 0.06 * bump(t, 0.12, 0.25, 0.42) - 0.05 * bump(t, 0.44, 0.52, 0.7));
				if (t > 0.8) oneshot = Oneshot.NONE;
			}
			case FAILURE -> {
				float hold = (float) bump(t, 0.0, 0.3, 1.3);
				roll += 9f * shakeSign * hold;
				pitch -= 3f * hold;
				y -= 0.02f * hold;
				yaw += (float) (6.0 * Math.sin(2 * Math.PI * t * 2.2) * Math.max(0, 1 - t / 0.9)) * shakeSign;
				if (t > 1.35) oneshot = Oneshot.NONE;
			}
			case WAKE -> {
				y += 0.035f * (float) bump(t, 0.0, 0.18, 0.6);
				stretch = (float) (1 + 0.035 * bump(t, 0.0, 0.15, 0.5));
				if (t > 0.65) oneshot = Oneshot.NONE;
			}
			case NONE -> {}
		}

		if (hover >= 0) pose.translate(hover, 0f, y, 0f);
		if (bodyMotion >= 0) {
			int n = bodyMotion;
			rest.set(pose.rotation[n * 4], pose.rotation[n * 4 + 1], pose.rotation[n * 4 + 2], pose.rotation[n * 4 + 3]);
			q.rotationYXZ(rad(yaw), rad(pitch), rad(roll)).premul(rest);
			pose.setRotation(n, q.x, q.y, q.z, q.w);
			if (stretch != 1f) {
				float side = (float) (1 / Math.sqrt(stretch)); // volume-preserving
				pose.setScale(n, pose.scale[n * 3] * side, pose.scale[n * 3 + 1] * stretch, pose.scale[n * 3 + 2] * side);
			}
		}
		eyeYaw.update(look.yaw - turn.value, dt);
		eyePitch.update(look.pitch + tiltPitch.value + leanForward.value, dt);
	}

	/** Eye layer: call after the face (blink / relax) layers so correctives see this frame's expression. */
	public void applyEyes(AvatarPose pose) {
		gaze.apply(pose, eyeYaw.value, eyePitch.value);
	}

	float eyeYaw() {
		return eyeYaw.value;
	}

	float eyePitch() {
		return eyePitch.value;
	}

	float bodyTurn() {
		return turn.value;
	}

	private record Posture(float roll, float lean, float floatAmount, float floatRate, float sink) {}

	private record Look(float yaw, float pitch) {}

	private Posture posture(ActivityState s, double now) {
		// Idle: tiny, slow, never-repeating sway from incommensurate sines.
		float idleRoll = (float) (1.6 * Math.sin(now * 0.41 + 0.3) + 0.9 * Math.sin(now * 0.67 + 2.1));
		float idleLean = (float) (1.2 * Math.sin(now * 0.29 + 1.1));
		return switch (s) {
			case LISTENING -> new Posture(8f * listenSide, 5f, 0.55f, 0.9f, 0f);
			case WAITING_RESPONSE -> new Posture((float) (3.0 * Math.sin(now * 2 * Math.PI * 0.45)), 2f, 0.9f, 1.05f, 0f);
			case SPEAKING -> new Posture(idleRoll * 0.6f, 1.5f, 0.8f, 1f, 0f);
			case EXECUTING_ACTION -> new Posture(idleRoll * 0.4f, 4f, 0.7f, 1.1f, 0f);
			case RELAXED -> new Posture(idleRoll * 0.5f + 2f, 4f, 0.65f, 0.55f, 0.03f);
			case IDLE -> new Posture(idleRoll, idleLean, 1f, 1f, 0f);
		};
	}

	private Look look(Input in, double now) {
		if (in.state == ActivityState.RELAXED) return new Look(0f, 0f);
		if (in.hasAttention && (in.state == ActivityState.EXECUTING_ACTION || in.state == ActivityState.IDLE || in.state == ActivityState.WAITING_RESPONSE))
			return new Look(in.attentionYaw, in.attentionPitch);
		boolean wanders = in.state == ActivityState.IDLE || in.state == ActivityState.WAITING_RESPONSE;
		if (wanders && now >= nextGlance && glanceUntil < now) {
			boolean waiting = in.state == ActivityState.WAITING_RESPONSE;
			glanceYaw = (float) ((random.nextBoolean() ? 1 : -1) * (8 + random.nextDouble() * (waiting ? 18 : 32)));
			glancePitch = (float) ((random.nextDouble() - (waiting ? 0.2 : 0.55)) * 14);
			glanceUntil = now + 0.6 + random.nextDouble() * 1.0;
			nextGlance = glanceUntil + (waiting ? 1.2 + random.nextDouble() * 2.0 : 3.0 + random.nextDouble() * 5.0);
			glanceStarted = Math.abs(glanceYaw) > 15;
		}
		if (wanders && now < glanceUntil) return new Look(in.playerYaw + glanceYaw, in.playerPitch + glancePitch);
		return new Look(in.playerYaw, in.playerPitch);
	}

	private void enterState(ActivityState s, double now) {
		if (previous == ActivityState.RELAXED && s != ActivityState.RELAXED) start(Oneshot.WAKE, now);
		if (s == ActivityState.LISTENING) listenSide = random.nextBoolean() ? 1f : -1f;
		if (s == ActivityState.IDLE || s == ActivityState.WAITING_RESPONSE) nextGlance = now + 1.0 + random.nextDouble() * 2.0;
		glanceUntil = -1;
		previous = s;
	}

	private void start(Oneshot o, double now) {
		// A reaction never cuts another one short except to replace a wake-up.
		if (oneshot != Oneshot.NONE && oneshot != Oneshot.WAKE && o == Oneshot.WAKE) return;
		oneshot = o;
		oneshotStart = now;
		shakeSign = random.nextBoolean() ? 1f : -1f;
	}

	private float step(double now) {
		float dt = Double.isNaN(lastTime) || now < lastTime ? 0f : (float) (now - lastTime);
		if (Double.isNaN(lastTime) || now < lastTime - 1.0) nextGlance = now + 2.0;
		lastTime = now;
		return dt;
	}

	/** The part of {@code value} beyond ±{@code free}, capped at ±{@code cap}. */
	static float excess(float value, float free, float cap) {
		float over = Math.abs(value) - free;
		return over <= 0 ? 0f : Math.signum(value) * Math.min(over, cap);
	}

	/** 0 → 1 → 0 between {@code a} and {@code c}, peaking at {@code b}, eased. */
	static double bump(double t, double a, double b, double c) {
		if (t <= a || t >= c) return 0;
		double x = t < b ? (t - a) / (b - a) : (c - t) / (c - b);
		return x * x * (3 - 2 * x);
	}

	/** A parabolic hop from {@code a} to {@code b}, height 1 at the middle. */
	static double hop(double t, double a, double b) {
		if (t <= a || t >= b) return 0;
		double x = (t - a) / (b - a);
		return 4 * x * (1 - x);
	}

	private static float clamp(float v, float limit) {
		return Math.max(-limit, Math.min(limit, v));
	}

	private static float rad(float deg) {
		return (float) Math.toRadians(deg);
	}
}
