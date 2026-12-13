package dev.dotopia.avatar.model;

import java.util.List;

/**
 * Everything the runtime needs to aim one composed face (handoff 14, 15, 18; gaze interpolation contract).
 * Built by the loader from the face GLB and {@code contracts/face_fitting.v1.json}; immutable.
 *
 * @param maxYawDeg   symmetric gaze limit of this body × eye-style combination, already inside the table range
 * @param maxPitchDeg same for pitch
 * @param eyes        one rigid table per eye node ({@code eye_left}, {@code eye_right})
 * @param correctives the parts (eye and stroke meshes) that carry {@code gaze_corr_*} morphs; empty on bodies without
 */
public record FaceGaze(float maxYawDeg, float maxPitchDeg, List<Eye> eyes, List<CorrectivePart> correctives) {
	/** No gaze data: the eyes stay at rest. */
	public static final FaceGaze NONE = new FaceGaze(0f, 0f, List.of(), List.of());

	/**
	 * @param node        rig index of {@code eye_left} / {@code eye_right}
	 * @param bodyOffsetX translation from the {@code body} bone to the eye node's parent (the legacy {@code eyes_gaze}
	 *                    pivot); the table works in body space, so the runtime moves in and out of it
	 */
	public record Eye(int node, GazeTable table, float bodyOffsetX, float bodyOffsetY, float bodyOffsetZ) {}

	/**
	 * A mesh with corrective morphs. Morph indices are into the part's target list; -1 marks a morph the part lacks.
	 * The expression morphs are read back from the same part to compute its closed fraction {@code c} (rule 7).
	 *
	 * @param weights [yaw][pitch][k] signed basis weights, flattened, on {@link #grid}
	 */
	public record CorrectivePart(int part, GazeGrid grid, float[] weights, int[] open, int[] closed, int[] half,
			int blink, int relaxLine, int relaxVanish, int relaxMid) {
		public int basisSize() {
			return open.length;
		}
	}

	public FaceGaze {
		eyes = List.copyOf(eyes);
		correctives = List.copyOf(correctives);
	}

	public boolean enabled() {
		return !eyes.isEmpty();
	}
}
