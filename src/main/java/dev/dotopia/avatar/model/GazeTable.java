package dev.dotopia.avatar.model;

import org.joml.Quaternionf;
import org.joml.Vector3f;

/**
 * One eye's rigid gaze table ({@code gaze_table_gltf}): for every grid node a transform {@code p' = R(q)·p + t} in
 * the space of the {@code body} bone, identity at the rest gaze. It slides the eye over the surface of its body
 * instead of turning it about a pivot. Sampling follows the contract: bilinear translation, quaternion nlerp with
 * every corner's sign aligned to corner (i, j). Immutable; {@link #sample} allocates nothing.
 */
public final class GazeTable {
	private final GazeGrid grid;
	/** [yaw][pitch][t_xyz q_xyzw], flattened. */
	private final float[] transforms;

	public GazeTable(GazeGrid grid, float[] transforms) {
		if (transforms.length != grid.yawCount() * grid.pitchCount() * 7) throw new IllegalArgumentException("gaze table size does not match its grid");
		this.grid = grid;
		this.transforms = transforms.clone();
	}

	public GazeGrid grid() {
		return grid;
	}

	/** Writes the transform for an already located cell. */
	public void sample(GazeGrid.Cell c, Vector3f t, Quaternionf q) {
		int a = offset(c.i, c.j), b = offset(c.i + 1, c.j), d = offset(c.i, c.j + 1), e = offset(c.i + 1, c.j + 1);
		float w00 = c.w00(), w10 = c.w10(), w01 = c.w01(), w11 = c.w11();
		t.set(blend(a, b, d, e, 0, w00, w10, w01, w11), blend(a, b, d, e, 1, w00, w10, w01, w11), blend(a, b, d, e, 2, w00, w10, w01, w11));
		q.set(0, 0, 0, 0);
		addAligned(q, a, a, w00);
		addAligned(q, a, b, w10);
		addAligned(q, a, d, w01);
		addAligned(q, a, e, w11);
		q.normalize();
	}

	/** Adds corner {@code o}'s quaternion, sign-aligned with the reference corner, times {@code w}. */
	private void addAligned(Quaternionf q, int reference, int o, float w) {
		float s = dot(reference, o) < 0 ? -w : w;
		q.set(q.x + s * transforms[o + 3], q.y + s * transforms[o + 4], q.z + s * transforms[o + 5], q.w + s * transforms[o + 6]);
	}

	private float blend(int a, int b, int d, int e, int k, float w00, float w10, float w01, float w11) {
		return transforms[a + k] * w00 + transforms[b + k] * w10 + transforms[d + k] * w01 + transforms[e + k] * w11;
	}

	private float dot(int a, int b) {
		return transforms[a + 3] * transforms[b + 3] + transforms[a + 4] * transforms[b + 4]
				+ transforms[a + 5] * transforms[b + 5] + transforms[a + 6] * transforms[b + 6];
	}

	private int offset(int yaw, int pitch) {
		return (yaw * grid.pitchCount() + pitch) * 7;
	}
}
