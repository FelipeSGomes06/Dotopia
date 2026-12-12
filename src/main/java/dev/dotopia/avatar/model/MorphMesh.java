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

	/**
	 * Position and normal offsets of one morph target; {@code normalDeltas} may be empty. {@code touched} lists the
	 * vertices with a non-zero offset, so morphing costs what the target moves (an ear sway moves a few hundred
	 * vertices of a two-thousand-vertex body), not the whole mesh. Normal offsets below {@link #NORMAL_NOISE} (export
	 * noise; invisible in shading) do not mark a vertex as touched, and such vertices keep their base normal.
	 */
	public record MorphTarget(String name, float[] positionDeltas, float[] normalDeltas, int[] touched) {
		public MorphTarget(String name, float[] positionDeltas, float[] normalDeltas) {
			this(name, positionDeltas, normalDeltas, touchedVertices(positionDeltas, normalDeltas));
		}

		public static final float NORMAL_NOISE = 1e-4f;

		private static int[] touchedVertices(float[] positionDeltas, float[] normalDeltas) {
			int vertices = positionDeltas.length / 3, count = 0;
			int[] out = new int[vertices];
			for (int v = 0; v < vertices; v++) {
				boolean moved = positionDeltas[v * 3] != 0f || positionDeltas[v * 3 + 1] != 0f || positionDeltas[v * 3 + 2] != 0f;
				if (!moved && normalDeltas.length == positionDeltas.length)
					moved = Math.abs(normalDeltas[v * 3]) > NORMAL_NOISE || Math.abs(normalDeltas[v * 3 + 1]) > NORMAL_NOISE
							|| Math.abs(normalDeltas[v * 3 + 2]) > NORMAL_NOISE;
				if (moved) out[count++] = v;
			}
			return java.util.Arrays.copyOf(out, count);
		}
	}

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
	 * Normals of moved vertices are renormalised. Writes into the given arrays, which must match the base sizes.
	 */
	public void morphInto(float[] weights, float[] outPositions, float[] outNormals) {
		System.arraycopy(positions, 0, outPositions, 0, positions.length);
		System.arraycopy(normals, 0, outNormals, 0, normals.length);
		int active = Math.min(targets.size(), weights.length);
		for (int t = 0; t < active; t++) {
			float w = weights[t];
			if (w == 0f) continue;
			MorphTarget target = targets.get(t);
			boolean withNormals = target.normalDeltas().length == outNormals.length;
			for (int v : target.touched()) {
				int i = v * 3;
				outPositions[i] += target.positionDeltas()[i] * w;
				outPositions[i + 1] += target.positionDeltas()[i + 1] * w;
				outPositions[i + 2] += target.positionDeltas()[i + 2] * w;
				if (!withNormals) continue;
				outNormals[i] += target.normalDeltas()[i] * w;
				outNormals[i + 1] += target.normalDeltas()[i + 1] * w;
				outNormals[i + 2] += target.normalDeltas()[i + 2] * w;
			}
		}
		for (int t = 0; t < active; t++)
			if (weights[t] != 0f) for (int v : targets.get(t).touched()) normalize(outNormals, v * 3);
	}

	private static void normalize(float[] n, int i) {
		float len = (float) Math.sqrt(n[i] * n[i] + n[i + 1] * n[i + 1] + n[i + 2] * n[i + 2]);
		if (len > 1e-8f) {
			n[i] /= len;
			n[i + 1] /= len;
			n[i + 2] /= len;
		}
	}
}
