package dev.dotopia.avatar.model;

import java.util.List;

/**
 * One triangle primitive in its own node space, with optional morph targets (glTF "targets").
 * Immutable by convention: arrays are never modified after construction.
 *
 * @param positions      xyz per vertex
 * @param normals        xyz per vertex
 * @param uvs            uv per vertex (TEXCOORD_0), or empty when the primitive has none
 * @param indices        three per triangle, all below the vertex count
 * @param targets        morph targets in glTF order
 * @param defaultWeights weights stored in the asset (the mesh's rest expression)
 * @param material       material as authored, including the {@code dotopia_runtime_*} extras
 */
public record MorphMesh(float[] positions, float[] normals, float[] uvs, int[] indices, List<MorphTarget> targets,
		float[] defaultWeights, MaterialInfo material) {

	/** Position and normal offsets of one morph target; {@code normalDeltas} may be empty. */
	public record MorphTarget(String name, float[] positionDeltas, float[] normalDeltas) {}

	/**
	 * @param baseColorLinear RGBA in linear space, or null when the asset leaves the colour to the runtime
	 * @param runtimeShader   {@code dotopia_runtime_shader} ({@code matcap} | {@code matcap_split}), or null
	 * @param runtimeTextures {@code dotopia_runtime_textures} file names, empty when absent
	 * @param specLevel       {@code dotopia_runtime_spec_level}, or null when absent
	 */
	public record MaterialInfo(String name, float[] baseColorLinear, String runtimeShader, List<String> runtimeTextures, Float specLevel) {
		public MaterialInfo {
			runtimeTextures = List.copyOf(runtimeTextures);
		}

		public static MaterialInfo unnamed() {
			return new MaterialInfo("default", null, null, List.of(), null);
		}
	}

	public MorphMesh {
		targets = List.copyOf(targets);
	}

	public int vertexCount() {
		return positions.length / 3;
	}

	public boolean hasUvs() {
		return uvs.length == vertexCount() * 2;
	}

	/** Allocating form of {@link #morphInto}: returns {positions, normals}. */
	public float[][] morphed(float[] weights) {
		float[] p = new float[positions.length];
		float[] n = new float[normals.length];
		morphInto(weights, p, n);
		return new float[][] {p, n};
	}

	/**
	 * Linear glTF morphing, {@code base + Σ weight × delta}; weights may be negative (signed correctives).
	 * Normals are renormalised. Writes into the given arrays, which must match the base sizes.
	 */
	public void morphInto(float[] weights, float[] outPositions, float[] outNormals) {
		System.arraycopy(positions, 0, outPositions, 0, positions.length);
		System.arraycopy(normals, 0, outNormals, 0, normals.length);
		for (int t = 0; t < targets.size() && t < weights.length; t++) {
			float w = weights[t];
			if (w == 0f) continue;
			MorphTarget target = targets.get(t);
			addScaled(outPositions, target.positionDeltas(), w);
			if (target.normalDeltas().length == outNormals.length) addScaled(outNormals, target.normalDeltas(), w);
		}
		normalize(outNormals);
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
