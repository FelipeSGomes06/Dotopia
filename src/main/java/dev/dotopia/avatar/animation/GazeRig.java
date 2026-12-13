package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.model.FaceGaze;
import dev.dotopia.avatar.model.GazeGrid;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * Aims the eyes exactly as the gaze interpolation contract describes, after the expression layers have set this
 * frame's morph weights:
 * <ol>
 *   <li>the angle is clamped to the combination's limits (never beyond what the face was fitted for);</li>
 *   <li>each eye node gets {@code p' = R(q)·p + t} from its table, in the space of the {@code body} bone
 *       (rule 8): the eye's local pose goes into body space through the {@code eyes_gaze} translation, is transformed
 *       and comes back (verified against the authored {@code gaze} clip: 0.6 mm on the frog, 16.6 mm without it);</li>
 *   <li>each corrective part gets {@code w_i·(1-c)}, {@code w_i·c} and, when present, {@code w_i·4c(1-c)}, where
 *       {@code c} comes from that part's own blink / relax weights (rule 7, evaluated per mesh).</li>
 * </ol>
 * Render-thread only; allocation-free per frame.
 */
public final class GazeRig {
	private final FaceGaze gaze;
	private final GazeGrid.Cell cell = new GazeGrid.Cell();
	private final Vector3f t = new Vector3f();
	private final Quaternionf q = new Quaternionf();
	private final Quaternionf local = new Quaternionf();
	private final Vector3f position = new Vector3f();
	private float[] basis = new float[4];

	public GazeRig(FaceGaze gaze) {
		this.gaze = gaze;
	}

	public boolean enabled() {
		return gaze.enabled();
	}

	public float maxYaw() {
		return gaze.maxYawDeg();
	}

	public float maxPitch() {
		return gaze.maxPitchDeg();
	}

	/** @param yawDeg towards the character's left; @param pitchDeg upwards. Clamped here. */
	public void apply(AvatarPose pose, float yawDeg, float pitchDeg) {
		if (!gaze.enabled()) return;
		applyUnclamped(pose, clamp(yawDeg, gaze.maxYawDeg()), clamp(pitchDeg, gaze.maxPitchDeg()));
	}

	/** The whole table range, ignoring the combination limits (tests compare with the authored clips). */
	void applyUnclamped(AvatarPose pose, float yaw, float pitch) {
		for (FaceGaze.Eye eye : gaze.eyes()) {
			eye.table().grid().locate(yaw, pitch, cell);
			eye.table().sample(cell, t, q);
			int n = eye.node();
			// Into body space (through the eyes_gaze pivot), the table's rigid transform, and back.
			position.set(pose.translation[n * 3] + eye.bodyOffsetX(), pose.translation[n * 3 + 1] + eye.bodyOffsetY(),
					pose.translation[n * 3 + 2] + eye.bodyOffsetZ());
			q.transform(position).add(t).sub(eye.bodyOffsetX(), eye.bodyOffsetY(), eye.bodyOffsetZ());
			local.set(pose.rotation[n * 4], pose.rotation[n * 4 + 1], pose.rotation[n * 4 + 2], pose.rotation[n * 4 + 3]);
			q.mul(local, local);
			pose.setTranslation(n, position.x, position.y, position.z);
			pose.setRotation(n, local.x, local.y, local.z, local.w);
		}
		for (FaceGaze.CorrectivePart part : gaze.correctives()) applyCorrectives(pose.weights(part.part()), part, yaw, pitch);
	}

	private void applyCorrectives(float[] w, FaceGaze.CorrectivePart part, float yaw, float pitch) {
		int k = part.basisSize();
		if (basis.length < k) basis = new float[k];
		part.grid().locate(yaw, pitch, cell);
		int py = part.grid().pitchCount();
		float[] table = part.weights();
		int a = (cell.i * py + cell.j) * k, b = ((cell.i + 1) * py + cell.j) * k;
		int d = (cell.i * py + cell.j + 1) * k, e = ((cell.i + 1) * py + cell.j + 1) * k;
		for (int i = 0; i < k; i++)
			basis[i] = table[a + i] * cell.w00() + table[b + i] * cell.w10() + table[d + i] * cell.w01() + table[e + i] * cell.w11();
		float c = clamp01(get(w, part.blink()) + get(w, part.relaxLine()) + get(w, part.relaxVanish()) + 0.5f * get(w, part.relaxMid()));
		for (int i = 0; i < k; i++) {
			set(w, part.open()[i], basis[i] * (1 - c));
			set(w, part.closed()[i], basis[i] * c);
			set(w, part.half()[i], basis[i] * 4 * c * (1 - c));
		}
	}

	private static float get(float[] w, int index) {
		return index >= 0 && index < w.length ? w[index] : 0f;
	}

	private static void set(float[] w, int index, float value) {
		if (index >= 0 && index < w.length) w[index] = value;
	}

	static float clamp(float v, float limit) {
		return Math.max(-limit, Math.min(limit, v));
	}

	private static float clamp01(float v) {
		return Math.max(0f, Math.min(1f, v));
	}
}
