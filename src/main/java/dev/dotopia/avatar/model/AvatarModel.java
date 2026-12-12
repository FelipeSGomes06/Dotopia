package dev.dotopia.avatar.model;

import java.util.List;
import java.util.Map;

/**
 * A composed avatar: the body's rig, every mesh part still in its own node space (so animation can move rig
 * nodes and change morph weights), and the clips of its components. Built once off the render thread and
 * read-only afterwards; per-frame state lives in {@code AvatarPose}.
 *
 * @param clips by name; the body supplies {@code idle}, the face {@code blink}, {@code relax_in}, {@code relax_out}
 * @param fuzzy constants of the Fuzzy shading, needed by the renderer as well as by the materials
 */
public record AvatarModel(AvatarAppearance appearance, AvatarRig rig, List<Part> parts, Map<String, AnimationClip> clips,
		FuzzyParameters fuzzy) {

	/**
	 * @param name      source mesh node name; morph-weight tracks address parts by this name
	 * @param node      index of the rig node the mesh hangs from
	 * @param meshLocal column-major 4×4 transform of the mesh node relative to that rig node
	 */
	public record Part(String name, int node, float[] meshLocal, MorphMesh mesh, AvatarMaterial material) {
		public int triangleCount() {
			return mesh.indices().length / 3;
		}
	}

	public AvatarModel {
		parts = List.copyOf(parts);
		clips = Map.copyOf(clips);
	}

	public int triangleCount() {
		return parts.stream().mapToInt(Part::triangleCount).sum();
	}
}
