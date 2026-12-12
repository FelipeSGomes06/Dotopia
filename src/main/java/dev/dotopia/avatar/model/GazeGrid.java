package dev.dotopia.avatar.model;

/**
 * The yaw × pitch grid of a face's gaze data, and the cell lookup of the gaze interpolation contract
 * ({@code avatar-engine/docs/specifications/gaze-interpolation-contract.md}, rules 1–3): angles are clamped to the
 * grid (no extrapolation), the cell is the last node at or below the angle, and corners blend bilinearly.
 * Degrees; yaw positive towards the character's left (+X in glTF), pitch positive upwards. Immutable.
 */
public final class GazeGrid {
	private final float[] yaw;
	private final float[] pitch;

	public GazeGrid(float[] yawDeg, float[] pitchDeg) {
		if (yawDeg.length < 2 || pitchDeg.length < 2) throw new IllegalArgumentException("gaze grid needs at least 2 x 2 nodes");
		checkAscending(yawDeg, "yaw");
		checkAscending(pitchDeg, "pitch");
		this.yaw = yawDeg.clone();
		this.pitch = pitchDeg.clone();
	}

	public int yawCount() {
		return yaw.length;
	}

	public int pitchCount() {
		return pitch.length;
	}

	public float minYaw() { return yaw[0]; }

	public float maxYaw() { return yaw[yaw.length - 1]; }

	public float minPitch() { return pitch[0]; }

	public float maxPitch() { return pitch[pitch.length - 1]; }

	public boolean sameAs(GazeGrid other) {
		return java.util.Arrays.equals(yaw, other.yaw) && java.util.Arrays.equals(pitch, other.pitch);
	}

	/** Mutable result of {@link #locate}: cell (i, j) and the fractions (u, v) inside it. Reused per frame. */
	public static final class Cell {
		public int i;
		public int j;
		public float u;
		public float v;

		/** Bilinear weights of the four corners, rule 3: (i,j), (i+1,j), (i,j+1), (i+1,j+1). */
		public float w00() { return (1 - u) * (1 - v); }

		public float w10() { return u * (1 - v); }

		public float w01() { return (1 - u) * v; }

		public float w11() { return u * v; }
	}

	public void locate(float yawDeg, float pitchDeg, Cell out) {
		out.i = index(yaw, yawDeg);
		out.j = index(pitch, pitchDeg);
		out.u = fraction(yaw, out.i, yawDeg);
		out.v = fraction(pitch, out.j, pitchDeg);
	}

	private static int index(float[] nodes, float value) {
		int i = 0;
		while (i < nodes.length - 2 && nodes[i + 1] <= value) i++;
		return i;
	}

	private static float fraction(float[] nodes, int i, float value) {
		float t = (value - nodes[i]) / (nodes[i + 1] - nodes[i]);
		return Math.max(0f, Math.min(1f, t));
	}

	private static void checkAscending(float[] nodes, String axis) {
		for (int i = 1; i < nodes.length; i++)
			if (!(nodes[i] > nodes[i - 1])) throw new IllegalArgumentException(axis + " grid is not strictly ascending");
	}
}
