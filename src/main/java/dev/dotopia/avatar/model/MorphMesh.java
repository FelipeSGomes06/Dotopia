package dev.dotopia.avatar.model;

import java.util.List;

/**
 * One triangle primitive in its own node space, with optional morph targets (glTF "targets").
 * Immutable by convention: arrays are never modified after construction.
 *
 * @param positions     xyz per vertex
 * @param normals       xyz per vertex
 * @param indices       three per triangle, all below the vertex count
 * @param targets       morph targets in glTF order
 * @param defaultWeights weights stored in the asset (the mesh's rest expression)
 * @param material      material name and colour as authored
 */
public record MorphMesh(float[] positions, float[] normals, int[] indices, List<MorphTarget> targets,
		float[] defaultWeights, MaterialInfo material) {

	/** Position and normal offsets of one morph target; {@code normalDeltas} may be empty. */
	public record MorphTarget(String name, float[] positionDeltas, float[] normalDeltas) {}

	/** @param baseColorLinear RGBA in linear space, or null when the asset leaves the colour to the runtime */
	public record MaterialInfo(String name, float[] baseColorLinear) {}

	public int vertexCount() {
		return positions.length / 3;
	}

	/**
	 * Applies morph weights: {@code base + sum(weight * delta)}; normals are renormalised.
	 * Returns new arrays {positions, normals}; the mesh is left unchanged.
	 */
	public float[][] morphed(float[] weights) {
		float[] p = positions.clone();
		float[] n = normals.clone();
		for (int t = 0; t < targets.size() && t < weights.length; t++) {
			float w = weights[t];
			if (w == 0f) continue;
			MorphTarget target = targets.get(t);
			addScaled(p, target.positionDeltas(), w);
			if (target.normalDeltas().length == n.length) addScaled(n, target.normalDeltas(), w);
		}
		normalize(n);
		return new float[][] {p, n};
	}

	private static void addScaled(float[] into, float[] delta, float w) {
		for (int i = 0; i < into.length; i++) into[i] += delta[i] * w;
	}

	private static void normalize(float[] n) {
		for (int i = 0; i + 2 < n.length; i += 3) {
			float len = (float) Math.sqrt(n[i] * n[i] + n[i + 1] * n[i + 1] + n[i + 2] * n[i + 2]);
			if (len > 1e-8f) {
				n[i] /= len;
				n[i + 1] /= len;
				n[i + 2] /= len;
			}
		}
	}
}
