package dev.dotopia.avatar.animation;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.asset.AvatarResources;
import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.AnimationClip.Interpolation;
import dev.dotopia.avatar.model.AnimationClip.Property;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarMaterial;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.AvatarRig;
import dev.dotopia.avatar.model.FuzzyParameters;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Random;

import static org.junit.jupiter.api.Assertions.*;

/** Rig hierarchy, clip sampling, morph interpolation and the basic animation layers. */
class AvatarPoseTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(AvatarPoseTest.class.getClassLoader());
	private static final Quaternionf IDENTITY = new Quaternionf();
	private static final Vector3f ONE = new Vector3f(1, 1, 1);

	/** root → hover (y 0.75) → body; one 3-vertex part on body with two morph targets. */
	private static AvatarModel tinyModel(Map<String, AnimationClip> clips) {
		AvatarRig rig = new AvatarRig(List.of(
				new AvatarRig.Node("root", -1, new Vector3f(), IDENTITY, ONE),
				new AvatarRig.Node("hover", 0, new Vector3f(0, 0.75f, 0), IDENTITY, ONE),
				new AvatarRig.Node("body", 1, new Vector3f(0, 0, 0.5f), IDENTITY, ONE)));
		MorphMesh mesh = new MorphMesh(new float[] {0, 0, 0, 1, 0, 0, 0, 1, 0}, new float[] {0, 0, 1, 0, 0, 1, 0, 0, 1}, new float[0],
				new int[] {0, 1, 2}, List.of(new MorphMesh.MorphTarget("lift", new float[] {0, 1, 0, 0, 1, 0, 0, 1, 0}, new float[0]),
				new MorphMesh.MorphTarget("push", new float[] {1, 0, 0, 1, 0, 0, 1, 0, 0}, new float[0])),
				new float[] {0f, 1f}, new MorphMesh.MaterialInfo("m", null, null, List.of(), null));
		AvatarModel.Part part = new AvatarModel.Part("blob", 2, new Matrix4f().get(new float[16]), mesh, new AvatarMaterial(AvatarMaterial.Shading.SMOOTH, 0xFFFFFF, 0f));
		return new AvatarModel(new AvatarAppearance("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none"), rig,
				List.of(part), clips, new FuzzyParameters(0.84f, 0.12f, 0.12f));
	}

	private static Matrix4f[] matrices(int n) {
		Matrix4f[] m = new Matrix4f[n];
		for (int i = 0; i < n; i++) m[i] = new Matrix4f();
		return m;
	}

	@Test
	void childrenInheritTheirParentsTransform() {
		AvatarPose pose = new AvatarPose(tinyModel(Map.of()));
		Matrix4f[] world = matrices(3);
		pose.worldMatrices(world);
		assertEquals(new Vector3f(0, 0.75f, 0.5f), world[2].getTranslation(new Vector3f()));
		// Turn hover 90° about Y: body's local +Z offset becomes +X; moving hover moves body.
		Quaternionf q = new Quaternionf().rotationY((float) Math.PI / 2);
		pose.setRotation(1, q.x, q.y, q.z, q.w);
		pose.translate(1, 0, 0.1f, 0);
		pose.worldMatrices(world);
		Vector3f body = world[2].getTranslation(new Vector3f());
		assertEquals(0.5f, body.x, 1e-6f);
		assertEquals(0.85f, body.y, 1e-6f);
		assertEquals(0f, body.z, 1e-6f);
		pose.reset();
		pose.worldMatrices(world);
		assertEquals(new Vector3f(0, 0.75f, 0.5f), world[2].getTranslation(new Vector3f()), "reset restores the rest pose");
		assertArrayEquals(new float[] {0f, 1f}, pose.weights(0), "and the authored morph weights");
	}

	@Test
	void clipsInterpolateLinearlySlerpAndStep() {
		Quaternionf half = new Quaternionf().rotationY((float) Math.PI / 2);
		AnimationClip clip = new AnimationClip("test", 2f, List.of(
				new AnimationClip.Track("hover", Property.TRANSLATION, Interpolation.LINEAR, new float[] {0, 2}, new float[] {0, 0, 0, 0, 2, 0}, 3),
				new AnimationClip.Track("body", Property.ROTATION, Interpolation.LINEAR, new float[] {0, 2},
						new float[] {0, 0, 0, 1, half.x, half.y, half.z, half.w}, 4),
				new AnimationClip.Track("blob", Property.WEIGHTS, Interpolation.STEP, new float[] {0, 1}, new float[] {0, 0, 1, -0.5f}, 2),
				new AnimationClip.Track("not_in_this_avatar", Property.SCALE, Interpolation.LINEAR, new float[] {0}, new float[] {2, 2, 2}, 3)));
		AvatarModel model = tinyModel(Map.of("test", clip));
		AvatarPose pose = new AvatarPose(model);
		BoundClip bound = BoundClip.bind(clip, model);
		bound.apply(1f, pose);
		assertEquals(1f, pose.translation[4], 1e-6f, "halfway up");
		Quaternionf r = new Quaternionf(pose.rotation[8], pose.rotation[9], pose.rotation[10], pose.rotation[11]);
		assertEquals(Math.PI / 4, r.angle(), 1e-5, "slerp: half of 90°");
		assertArrayEquals(new float[] {1f, -0.5f}, pose.weights(0), "STEP holds the key; signed weights pass through");
		bound.apply(0.5f, pose);
		assertArrayEquals(new float[] {0f, 0f}, pose.weights(0));
		bound.apply(99f, pose);
		assertEquals(2f, pose.translation[4], 1e-6f, "clamped to the last key");
	}

	@Test
	void keySearchFindsThePrecedingKey() {
		float[] t = {0f, 0.1f, 0.5f, 0.5f, 2f};
		assertEquals(0, BoundClip.keyBefore(t, 0.05f));
		assertEquals(3, BoundClip.keyBefore(t, 0.5f));
		assertEquals(4, BoundClip.keyBefore(t, 3f));
	}

	@Test
	void morphsAreLinearAndAcceptSignedWeights() {
		MorphMesh mesh = tinyModel(Map.of()).parts().getFirst().mesh();
		float[][] m = mesh.morphed(new float[] {0.5f, -1f});
		assertArrayEquals(new float[] {-1, 0.5f, 0, 0, 0.5f, 0, -1, 1.5f, 0}, m[0], 1e-6f);
		assertArrayEquals(new float[] {0, 0, 1, 0, 0, 1, 0, 0, 1}, m[1], 1e-6f, "normals stay unit length");
	}

	@Test
	void sparseMorphingMatchesTheFullFormula() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModel bunny = new AvatarModelLoader(RESOURCES, catalog)
				.load(new AvatarAppearance("body_bunny", "color_pink", "eyes_dot", "mat_fuzzy", "acc_none"));
		MorphMesh body = bunny.parts().getFirst().mesh();
		assertEquals(2, body.targets().size(), "ear_right_sway, ear_left_sway");
		assertTrue(body.targets().getFirst().touched().length < body.vertexCount() / 2, "an ear sway moves part of the body only");
		float[] w = {0.44f, -0.3f};
		float[][] sparse = body.morphed(w);
		for (int v = 0; v < body.vertexCount(); v++) {
			for (int c = 0; c < 3; c++) {
				int i = v * 3 + c;
				float expected = body.positions()[i] + w[0] * body.targets().get(0).positionDeltas()[i] + w[1] * body.targets().get(1).positionDeltas()[i];
				assertEquals(expected, sparse[0][i], 1e-6f);
			}
			float len = (float) Math.sqrt(sparse[1][v * 3] * sparse[1][v * 3] + sparse[1][v * 3 + 1] * sparse[1][v * 3 + 1] + sparse[1][v * 3 + 2] * sparse[1][v * 3 + 2]);
			assertEquals(1f, len, 1e-3f, "unit normal at vertex " + v);
		}
	}

	@Test
	void relaxTransitionsReachTheContractStatesAndBlinkingPausesWhileRelaxed() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModel model = new AvatarModelLoader(RESOURCES, catalog).load(catalog.defaultAppearance());
		JsonObject states = JsonParser.parseString(new String(RESOURCES.read("contracts/expressions.v1.json"), StandardCharsets.UTF_8))
				.getAsJsonObject().getAsJsonObject("states");
		AvatarPose pose = new AvatarPose(model);
		AvatarAnimator animator = new AvatarAnimator(model, new Random(7));
		int eye = partIndex(model, "eyes_oval_left_rt"), stroke = partIndex(model, "expr_relaxed_closed_left_rt");

		animator.update(100.0, pose);
		assertState(states.getAsJsonObject("expr_neutral"), model, pose, eye, stroke);

		animator.setTargetExpression(AvatarAnimator.Expression.RELAXED);
		double t = 100.0;
		while (animator.faceState() != AvatarAnimator.FaceState.CLOSED && t < 120) animator.update(t += 1 / 60.0, pose);
		assertEquals(AvatarAnimator.FaceState.CLOSED, animator.faceState());
		for (int i = 0; i < 60 * 15; i++) { // 15 s relaxed: no blink may reopen the eyes
			animator.update(t += 1 / 60.0, pose);
			assertState(states.getAsJsonObject("expr_relaxed_closed"), model, pose, eye, stroke);
		}

		animator.setTargetExpression(AvatarAnimator.Expression.NEUTRAL);
		while (animator.faceState() != AvatarAnimator.FaceState.OPEN && t < 200) animator.update(t += 1 / 60.0, pose);
		animator.update(t, pose);
		assertState(states.getAsJsonObject("expr_neutral"), model, pose, eye, stroke);
	}

	@Test
	void eyesBlinkAtIrregularIntervalsAndTheBodyFloats() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModel model = new AvatarModelLoader(RESOURCES, catalog).load(catalog.defaultAppearance());
		AvatarPose pose = new AvatarPose(model);
		AvatarAnimator animator = new AvatarAnimator(model, new Random(3));
		int eye = partIndex(model, "eyes_oval_left_rt");
		int hover = model.rig().indexOf("hover").getAsInt();
		int blinks = 0;
		boolean closed = false;
		float minY = Float.MAX_VALUE, maxY = -Float.MAX_VALUE;
		for (int i = 0; i < 60 * 30; i++) { // 30 s at 60 fps
			animator.update(i / 60.0, pose);
			boolean nowClosed = pose.weights(eye)[0] > 0.9f;
			if (nowClosed && !closed) blinks++;
			closed = nowClosed;
			minY = Math.min(minY, pose.translation[hover * 3 + 1]);
			maxY = Math.max(maxY, pose.translation[hover * 3 + 1]);
		}
		assertTrue(blinks >= 30 / 6 && blinks <= 30 / 2.5 + 1, "blinks every 2.5–6 s: " + blinks);
		assertTrue(maxY - minY > 2 * CompanionBehavior.FLOAT_AMPLITUDE * 0.7, "hover floats: " + (maxY - minY));
		assertTrue(minY > 0.6f && maxY < 0.9f, "around the rest height of 0.75");
	}

	private static void assertState(JsonObject expected, AvatarModel model, AvatarPose pose, int eye, int stroke) {
		List<MorphMesh.MorphTarget> eyeTargets = model.parts().get(eye).mesh().targets();
		List<MorphMesh.MorphTarget> strokeTargets = model.parts().get(stroke).mesh().targets();
		for (int i = 0; i < eyeTargets.size(); i++)
			assertEquals(expected.get(eyeTargets.get(i).name()).getAsFloat(), pose.weights(eye)[i], 1e-4f, eyeTargets.get(i).name());
		for (int i = 0; i < strokeTargets.size(); i++)
			assertEquals(expected.get(strokeTargets.get(i).name()).getAsFloat(), pose.weights(stroke)[i], 1e-4f, strokeTargets.get(i).name());
	}

	private static int partIndex(AvatarModel model, String name) {
		for (int i = 0; i < model.parts().size(); i++) if (model.parts().get(i).name().equals(name)) return i;
		throw new AssertionError("no part " + name);
	}
}
