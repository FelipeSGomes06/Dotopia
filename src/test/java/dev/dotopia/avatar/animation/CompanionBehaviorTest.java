package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.activity.ActivityTracker;
import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.asset.AvatarResources;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import org.joml.Matrix4f;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import java.util.Random;

import static org.junit.jupiter.api.Assertions.*;

/** The procedural layer on real V1 avatars: smooth, frame-rate independent, within the face contracts. */
class CompanionBehaviorTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(CompanionBehaviorTest.class.getClassLoader());
	private static AvatarModelLoader loader;

	@BeforeAll
	static void load() throws Exception {
		loader = new AvatarModelLoader(RESOURCES, AvatarCatalog.load(RESOURCES));
	}

	private static AvatarModel model(String body, String eyes, String accessory) throws Exception {
		return loader.load(new AvatarAppearance(body, "color_white", eyes, "mat_fuzzy", accessory));
	}

	private static CompanionBehavior.Input input(ActivityState state) {
		CompanionBehavior.Input in = new CompanionBehavior.Input();
		in.state = state;
		return in;
	}

	/** Runs the animator at {@code fps} until {@code seconds}, with a fixed seed. */
	private static AvatarAnimator run(AvatarModel m, AvatarPose pose, CompanionBehavior.Input in, double fps, double seconds) {
		AvatarAnimator a = new AvatarAnimator(m, new Random(7));
		for (int i = 0; i <= Math.round(seconds * fps); i++) a.update(i / fps, pose, in);
		return a;
	}

	@Test
	void motionDoesNotDependOnTheFrameRate() throws Exception {
		AvatarModel m = model("body_heart", "eyes_dot", "acc_none");
		CompanionBehavior.Input in = input(ActivityState.LISTENING);
		in.playerYaw = 25f; // beyond the eyes: the body turns too
		in.playerPitch = -6f;
		AvatarPose slow = new AvatarPose(m), fast = new AvatarPose(m);
		CompanionBehavior a = run(m, slow, in, 30, 2.0).behavior();
		CompanionBehavior b = run(m, fast, in, 240, 2.0).behavior();
		assertEquals(a.bodyTurn(), b.bodyTurn(), 0.3f, "body turn at 30 vs 240 fps");
		assertEquals(a.eyeYaw(), b.eyeYaw(), 0.3f);
		int bm = m.rig().indexOf("body_motion").getAsInt();
		for (int k = 0; k < 4; k++) assertEquals(slow.rotation[bm * 4 + k], fast.rotation[bm * 4 + k], 0.005f, "body_motion rotation");
	}

	@Test
	void aTargetBeyondTheEyeRangeTurnsTheBodyAndKeepsTheEyesInRange() throws Exception {
		AvatarModel m = model("body_frog", "eyes_oval", "acc_crown");
		CompanionBehavior.Input in = input(ActivityState.EXECUTING_ACTION);
		in.hasAttention = true;
		in.attentionYaw = 60f;
		in.attentionPitch = -30f;
		AvatarPose pose = new AvatarPose(m);
		CompanionBehavior b = run(m, pose, in, 60, 3.0).behavior();
		float maxYaw = m.gaze().maxYawDeg();
		assertEquals(60f - maxYaw * CompanionBehavior.EYE_SHARE, b.bodyTurn(), 1.5f, "the body takes what the eyes cannot");
		assertEquals(maxYaw * CompanionBehavior.EYE_SHARE, b.eyeYaw(), 1.5f, "the eyes look the rest of the way, inside their range");
		assertTrue(Math.abs(b.eyeYaw()) <= maxYaw, "never beyond the fitted range");
	}

	@Test
	void stateChangesEaseInsteadOfSnapping() throws Exception {
		AvatarModel m = model("body_sphere", "eyes_oval", "acc_none");
		AvatarAnimator a = new AvatarAnimator(m, new Random(1));
		AvatarPose pose = new AvatarPose(m);
		int bm = m.rig().indexOf("body_motion").getAsInt();
		int hover = m.rig().indexOf("hover").getAsInt();
		CompanionBehavior.Input in = input(ActivityState.IDLE);
		float maxStepDeg = 0, maxStepY = 0;
		float[] prevQ = null;
		float prevY = 0;
		ActivityState[] script = {ActivityState.IDLE, ActivityState.LISTENING, ActivityState.WAITING_RESPONSE, ActivityState.SPEAKING,
				ActivityState.EXECUTING_ACTION, ActivityState.RELAXED, ActivityState.LISTENING, ActivityState.IDLE};
		for (int i = 0; i < 60 * 24; i++) {
			in.state = script[i / (60 * 3)];
			a.update(i / 60.0, pose, in);
			float[] q = {pose.rotation[bm * 4], pose.rotation[bm * 4 + 1], pose.rotation[bm * 4 + 2], pose.rotation[bm * 4 + 3]};
			float y = pose.translation[hover * 3 + 1];
			if (prevQ != null) {
				float dot = Math.abs(q[0] * prevQ[0] + q[1] * prevQ[1] + q[2] * prevQ[2] + q[3] * prevQ[3]);
				maxStepDeg = Math.max(maxStepDeg, (float) Math.toDegrees(2 * Math.acos(Math.min(1f, dot))));
				maxStepY = Math.max(maxStepY, Math.abs(y - prevY));
			}
			prevQ = q;
			prevY = y;
		}
		assertTrue(maxStepDeg < 1.5f, "body tilts at most ~1.5° per frame at 60 fps (no snap): " + maxStepDeg);
		assertTrue(maxStepY < 0.01f, "float moves smoothly: " + maxStepY);
	}

	@Test
	void anInteractionWakesARelaxedCompanion() throws Exception {
		AvatarModel m = model("body_sphere", "eyes_oval", "acc_none");
		AvatarAnimator a = new AvatarAnimator(m, new Random(2));
		AvatarPose pose = new AvatarPose(m);
		CompanionBehavior.Input in = input(ActivityState.RELAXED);
		double t = 0;
		for (; t < 4; t += 1 / 60.0) a.update(t, pose, in);
		assertEquals(AvatarAnimator.FaceState.CLOSED, a.faceState(), "relaxed: eyes closed");
		in.state = ActivityState.LISTENING;
		a.update(t, pose, in);
		assertEquals(CompanionBehavior.Oneshot.WAKE, a.behavior().oneshot(), "perks up");
		for (double end = t + 2; t < end; t += 1 / 60.0) a.update(t, pose, in);
		assertEquals(AvatarAnimator.FaceState.OPEN, a.faceState(), "awake and attentive");
	}

	@Test
	void reactionsPlayOnceAndSettle() throws Exception {
		AvatarModel m = model("body_sphere", "eyes_oval", "acc_bow_tie");
		AvatarAnimator a = new AvatarAnimator(m, new Random(3));
		AvatarPose pose = new AvatarPose(m);
		int bm = m.rig().indexOf("body_motion").getAsInt();
		int hover = m.rig().indexOf("hover").getAsInt();
		CompanionBehavior.Input in = input(ActivityState.EXECUTING_ACTION);
		in.reaction = ActivityTracker.Reaction.SUCCESS;
		float maxLift = 0, minSquash = 1, maxStretch = 1;
		double t = 0;
		for (; t < 1.0; t += 1 / 60.0) {
			a.update(t, pose, in);
			in.reaction = null;
			maxLift = Math.max(maxLift, pose.translation[hover * 3 + 1]);
			minSquash = Math.min(minSquash, pose.scale[bm * 3 + 1]);
			maxStretch = Math.max(maxStretch, pose.scale[bm * 3 + 1]);
		}
		assertEquals(CompanionBehavior.Oneshot.NONE, a.behavior().oneshot(), "over within a second");
		assertTrue(minSquash < 0.97f && maxStretch > 1.03f, "anticipation squash and stretch: " + minSquash + " / " + maxStretch);
		assertTrue(minSquash > 0.9f && maxStretch < 1.1f, "subtle");
		assertEquals(1f, pose.scale[bm * 3 + 1], 1e-6f, "back to rest shape");
		float sx = pose.scale[bm * 3];
		assertEquals(1f, sx, 1e-6f);
		in.reaction = ActivityTracker.Reaction.FAILURE;
		a.update(t, pose, in);
		assertEquals(CompanionBehavior.Oneshot.FAILURE, a.behavior().oneshot());
	}

	@Test
	void behaviourMovesOnlyHoverAndBodyMotionSoAttachmentsStayFitted() throws Exception {
		AvatarModel m = model("body_bunny", "eyes_dot", "acc_headphones");
		AvatarPose rest = new AvatarPose(m);
		AvatarPose pose = new AvatarPose(m);
		CompanionBehavior b = new CompanionBehavior(m, new GazeRig(m.gaze()), new Random(4));
		CompanionBehavior.Input in = input(ActivityState.SPEAKING);
		in.speedForward = 4f;
		in.reaction = ActivityTracker.Reaction.FAILURE;
		for (double t = 0; t < 1; t += 1 / 60.0) {
			pose.reset();
			b.applyBody(t, in, pose);
			in.reaction = null;
		}
		int hover = m.rig().indexOf("hover").getAsInt();
		int bodyMotion = m.rig().indexOf("body_motion").getAsInt();
		for (int n = 0; n < m.rig().size(); n++) {
			if (n == hover || n == bodyMotion) continue;
			for (int k = 0; k < 3; k++) assertEquals(rest.translation[n * 3 + k], pose.translation[n * 3 + k], 0f, m.rig().node(n).name());
			for (int k = 0; k < 4; k++) assertEquals(rest.rotation[n * 4 + k], pose.rotation[n * 4 + k], 0f, m.rig().node(n).name());
		}
		for (int p = 0; p < m.parts().size(); p++)
			assertArrayEquals(rest.weights(p), pose.weights(p), 0f, "the body layer never touches morphs (ear sway stays the clip's): " + m.parts().get(p).name());
		// Headphones and face hang below body_motion: their offset from the body is the rest one.
		Matrix4f[] restWorld = matrices(m, rest), world = matrices(m, pose);
		int body = m.rig().indexOf("body").getAsInt();
		int head = m.rig().indexOf("head_anchor").getAsInt();
		Matrix4f restRel = new Matrix4f(restWorld[body]).invert().mul(restWorld[head]);
		Matrix4f rel = new Matrix4f(world[body]).invert().mul(world[head]);
		assertTrue(rel.equals(restRel, 1e-5f), "accessory anchor fixed relative to the body");
	}

	@Test
	void idleGlancesAndNeverRepeatsExactly() throws Exception {
		AvatarModel m = model("body_sphere", "eyes_oval", "acc_none");
		AvatarAnimator a = new AvatarAnimator(m, new Random(5));
		AvatarPose pose = new AvatarPose(m);
		CompanionBehavior.Input in = input(ActivityState.IDLE);
		int glances = 0;
		boolean away = false;
		int hover = m.rig().indexOf("hover").getAsInt();
		float[] y = new float[60 * 30];
		for (int i = 0; i < y.length; i++) {
			a.update(i / 60.0, pose, in);
			y[i] = pose.translation[hover * 3 + 1];
			boolean now = Math.abs(a.behavior().eyeYaw()) > 3f;
			if (now && !away) glances++;
			away = now;
		}
		assertTrue(glances >= 3 && glances <= 12, "occasional curious glances in 30 s: " + glances);
		float period = CompanionBehavior.FLOAT_PERIOD;
		int lag = Math.round(period * 60);
		float maxDiff = 0;
		for (int i = 0; i + lag < y.length; i++) maxDiff = Math.max(maxDiff, Math.abs(y[i] - y[i + lag]));
		assertTrue(maxDiff > 0.005f, "the float is not a plain loop of one period: " + maxDiff);
	}

	private static Matrix4f[] matrices(AvatarModel m, AvatarPose pose) {
		Matrix4f[] world = new Matrix4f[m.rig().size()];
		for (int i = 0; i < world.length; i++) world[i] = new Matrix4f();
		pose.worldMatrices(world);
		return world;
	}
}
