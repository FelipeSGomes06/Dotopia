package dev.dotopia.avatar.animation;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.asset.AvatarResources;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.FaceGaze;
import dev.dotopia.avatar.model.GazeGrid;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** Gaze on the real V1 faces, checked against the interpolation contract and face_fitting.v1.json. */
class GazeRigTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(GazeRigTest.class.getClassLoader());
	private static final List<String> BODIES = List.of("body_sphere", "body_bunny", "body_capsule", "body_rounded_triangle", "body_flower",
			"body_frog", "body_heart", "body_butterfly", "body_rosette", "body_rounded_polygon", "body_rounded_diamond");
	private static AvatarModelLoader loader;
	private static JsonObject fitting;

	@BeforeAll
	static void load() throws Exception {
		loader = new AvatarModelLoader(RESOURCES, AvatarCatalog.load(RESOURCES));
		fitting = JsonParser.parseString(new String(RESOURCES.read("contracts/face_fitting.v1.json"), StandardCharsets.UTF_8)).getAsJsonObject();
	}

	private static AvatarModel model(String body, String eyes) throws Exception {
		return loader.load(new AvatarAppearance(body, "color_white", eyes, "mat_smooth", "acc_none"));
	}

	@Test
	void everyFaceHasGazeWithinItsCombinationLimits() throws Exception {
		for (String body : BODIES)
			for (String eyes : List.of("eyes_oval", "eyes_dot")) {
				FaceGaze g = model(body, eyes).gaze();
				String id = body + " x " + eyes;
				assertTrue(g.enabled(), id);
				assertEquals(2, g.eyes().size(), id);
				var limits = fitting.getAsJsonObject("bodies").getAsJsonObject(body).getAsJsonObject(eyes).get("limits_deg");
				if (!limits.isJsonNull()) {
					assertTrue(g.maxYawDeg() <= limits.getAsJsonArray().get(0).getAsFloat() + 1e-6, id + " yaw " + g.maxYawDeg());
					assertTrue(g.maxPitchDeg() <= limits.getAsJsonArray().get(1).getAsFloat() + 1e-6, id + " pitch " + g.maxPitchDeg());
				}
				assertTrue(g.maxYawDeg() >= 4 && g.maxPitchDeg() >= 3, id + " has a usable range");
				var flag = fitting.getAsJsonObject("bodies").getAsJsonObject(body).getAsJsonObject(eyes).get("gaze_correctives");
				if (flag != null) assertEquals(flag.getAsBoolean(), !g.correctives().isEmpty(), id + " correctives as in face_fitting");
				for (FaceGaze.CorrectivePart c : g.correctives())
					assertTrue(c.open()[0] >= 0 && c.closed()[0] >= 0, id + " " + c.part() + " resolves its morphs");
			}
	}

	@Test
	void restGazeLeavesTheFaceUntouched() throws Exception {
		AvatarModel m = model("body_heart", "eyes_dot");
		AvatarPose rest = new AvatarPose(m);
		AvatarPose aimed = new AvatarPose(m);
		new GazeRig(m.gaze()).apply(aimed, 0f, 0f);
		assertArrayEquals(rest.translation, aimed.translation, 1e-6f);
		assertArrayEquals(rest.rotation, aimed.rotation, 1e-6f);
		for (int p = 0; p < m.parts().size(); p++) assertArrayEquals(rest.weights(p), aimed.weights(p), 1e-6f, m.parts().get(p).name());
	}

	@Test
	void anglesBeyondTheLimitsAreClamped() throws Exception {
		AvatarModel m = model("body_frog", "eyes_oval");
		GazeRig rig = new GazeRig(m.gaze());
		AvatarPose atLimit = new AvatarPose(m);
		AvatarPose beyond = new AvatarPose(m);
		rig.apply(atLimit, rig.maxYaw(), -rig.maxPitch());
		rig.apply(beyond, 80f, -60f);
		assertArrayEquals(atLimit.translation, beyond.translation, 1e-6f, "never pushed past the fitted range");
		assertArrayEquals(atLimit.rotation, beyond.rotation, 1e-6f);
	}

	@Test
	void eyesSlideTowardsTheTargetSide() throws Exception {
		AvatarModel m = model("body_sphere", "eyes_oval");
		GazeRig rig = new GazeRig(m.gaze());
		int left = m.rig().indexOf("eye_left").getAsInt();
		Vector3f rest = eyePosition(m, new AvatarPose(m), left);
		AvatarPose pose = new AvatarPose(m);
		rig.apply(pose, rig.maxYaw(), 0f);
		Vector3f toLeft = eyePosition(m, pose, left);
		assertTrue(toLeft.x > rest.x + 0.05, "yaw+ moves the eye towards the character's left (+X): " + rest + " -> " + toLeft);
		pose.reset();
		rig.apply(pose, 0f, rig.maxPitch());
		assertTrue(eyePosition(m, pose, left).y > rest.y + 0.03, "pitch+ moves it up");
		// On the sphere the eye slides over the surface: its distance to the centre stays the body radius.
		Vector3f centre = bodyOrigin(m, pose);
		assertEquals(rest.distance(centre), toLeft.distance(centre), 0.002f);
	}

	@Test
	void gridNodesReproduceTheTableExactly() throws Exception {
		AvatarModel m = model("body_heart", "eyes_dot");
		FaceGaze.Eye eye = m.gaze().eyes().getFirst();
		GazeGrid grid = eye.table().grid();
		GazeGrid.Cell cell = new GazeGrid.Cell();
		Vector3f t = new Vector3f();
		Quaternionf q = new Quaternionf();
		grid.locate(grid.minYaw(), grid.maxPitch(), cell);
		assertEquals(0f, cell.u);
		assertEquals(1f, cell.v);
		eye.table().sample(cell, t, q);
		AvatarPose pose = new AvatarPose(m);
		int n = eye.node();
		Vector3f restT = new Vector3f(pose.translation[n * 3], pose.translation[n * 3 + 1], pose.translation[n * 3 + 2]);
		Quaternionf restQ = new Quaternionf(pose.rotation[n * 4], pose.rotation[n * 4 + 1], pose.rotation[n * 4 + 2], pose.rotation[n * 4 + 3]);
		new GazeRig(m.gaze()).apply(pose, -90f, 90f); // clamped to the corner (limit = table range on the heart)
		Vector3f off = new Vector3f(eye.bodyOffsetX(), eye.bodyOffsetY(), eye.bodyOffsetZ());
		assertTrue(off.length() > 0.01f, "the heart's eyes_gaze pivot is offset from body");
		Vector3f expectT = q.transform(new Vector3f(restT).add(off)).add(t).sub(off);
		Quaternionf expectQ = new Quaternionf(q).mul(restQ);
		assertEquals(expectT.x, pose.translation[n * 3], 1e-5f);
		assertEquals(expectT.y, pose.translation[n * 3 + 1], 1e-5f);
		assertEquals(expectT.z, pose.translation[n * 3 + 2], 1e-5f);
		assertEquals(1f, Math.abs(expectQ.dot(new Quaternionf(pose.rotation[n * 4], pose.rotation[n * 4 + 1], pose.rotation[n * 4 + 2], pose.rotation[n * 4 + 3]))), 1e-5f);
	}

	@Test
	void correctivesFollowTheExpressionCoupling() throws Exception {
		AvatarModel m = model("body_heart", "eyes_dot");
		FaceGaze.CorrectivePart part = m.gaze().correctives().stream()
				.filter(c -> m.parts().get(c.part()).name().startsWith("eyes_dot_left")).findFirst().orElseThrow();
		assertTrue(part.blink() >= 0 && part.half()[0] >= 0, "Dot eyes carry blink and half twins");
		GazeRig rig = new GazeRig(m.gaze());
		float yaw = 6f, pitch = -3f;
		AvatarPose open = new AvatarPose(m);
		rig.apply(open, yaw, pitch);
		float[] w = open.weights(part.part());
		float[] basis = new float[part.basisSize()];
		for (int i = 0; i < basis.length; i++) basis[i] = w[part.open()[i]];
		assertTrue(Math.abs(basis[0]) + Math.abs(basis[1]) > 0.01f, "an off-centre gaze needs correction");
		for (int i = 0; i < basis.length; i++) assertEquals(0f, w[part.closed()[i]], 1e-6f, "c = 0: no closed twin");

		AvatarPose half = new AvatarPose(m);
		half.weights(part.part())[part.blink()] = 0.5f;
		rig.apply(half, yaw, pitch);
		float[] h = half.weights(part.part());
		for (int i = 0; i < basis.length; i++) {
			assertEquals(basis[i] * 0.5f, h[part.open()[i]], 1e-5f);
			assertEquals(basis[i] * 0.5f, h[part.closed()[i]], 1e-5f);
			assertEquals(basis[i], h[part.half()[i]], 1e-5f, "4c(1-c) = 1 at c = 0.5");
		}

		AvatarPose closed = new AvatarPose(m);
		closed.weights(part.part())[part.blink()] = 1f;
		rig.apply(closed, yaw, pitch);
		float[] c = closed.weights(part.part());
		for (int i = 0; i < basis.length; i++) {
			assertEquals(0f, c[part.open()[i]], 1e-6f);
			assertEquals(basis[i], c[part.closed()[i]], 1e-5f, "blinking while looking aside uses the closed fit");
			assertEquals(0f, c[part.half()[i]], 1e-6f);
		}
	}

	/**
	 * The face GLBs also ship a {@code gaze} clip sampled by the asset pipeline. Every eye position it reaches must lie
	 * on the surface the runtime's table interpolation sweeps; this pins the body-space convention (rule 8).
	 */
	@Test
	void runtimeGazeMatchesTheAuthoredGazeClip() throws Exception {
		for (String body : List.of("body_frog", "body_capsule", "body_heart")) {
			AvatarModel m = model(body, "eyes_dot");
			int left = m.rig().indexOf("eye_left").getAsInt();
			var track = m.clips().get("gaze").tracks().stream()
					.filter(t -> t.target().equals("eye_left") && t.property() == dev.dotopia.avatar.model.AnimationClip.Property.TRANSLATION)
					.findFirst().orElseThrow();
			GazeRig rig = new GazeRig(m.gaze());
			GazeGrid grid = m.gaze().eyes().getFirst().table().grid();
			AvatarPose pose = new AvatarPose(m);
			List<Vector3f> swept = new java.util.ArrayList<>();
			int steps = 160;
			for (int a = 0; a <= steps; a++)
				for (int b = 0; b <= steps; b++) {
					pose.reset();
					float yaw = grid.minYaw() + (grid.maxYaw() - grid.minYaw()) * a / steps;
					float pitch = grid.minPitch() + (grid.maxPitch() - grid.minPitch()) * b / steps;
					rig.applyUnclamped(pose, yaw, pitch);
					swept.add(new Vector3f(pose.translation[left * 3], pose.translation[left * 3 + 1], pose.translation[left * 3 + 2]));
				}
			float worst = 0;
			float[] v = track.values();
			for (int k = 0; k < v.length; k += 3) {
				Vector3f key = new Vector3f(v[k], v[k + 1], v[k + 2]);
				float best = Float.MAX_VALUE;
				for (Vector3f s : swept) best = Math.min(best, s.distance(key));
				worst = Math.max(worst, best);
			}
			assertTrue(worst < 0.0015f, body + ": authored gaze key " + worst * 1000 + " mm from the runtime's gaze surface");
		}
	}

	private static Vector3f eyePosition(AvatarModel m, AvatarPose pose, int node) {
		Matrix4f[] world = matrices(m, pose);
		return world[node].getTranslation(new Vector3f());
	}

	private static Vector3f bodyOrigin(AvatarModel m, AvatarPose pose) {
		return matrices(m, pose)[m.rig().indexOf("body").getAsInt()].getTranslation(new Vector3f());
	}

	private static Matrix4f[] matrices(AvatarModel m, AvatarPose pose) {
		Matrix4f[] world = new Matrix4f[m.rig().size()];
		for (int i = 0; i < world.length; i++) world[i] = new Matrix4f();
		pose.worldMatrices(world);
		return world;
	}
}
