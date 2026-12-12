package dev.dotopia.avatar.model;

import java.util.List;

/**
 * A composed avatar ready to draw: every part already in model space (glTF axes, metres,
 * origin on the ground under the body, +Z front). Built once off the render thread; read-only afterwards.
 */
public record AvatarModel(AvatarAppearance appearance, List<Part> parts) {

	/**
	 * @param name     source node name (for logs)
	 * @param bone     rig node the part hangs from (kept for the animation phase)
	 * @param argb     flat colour, sRGB
	 */
	public record Part(String name, String bone, float[] positions, float[] normals, int[] indices, int argb) {
		public int triangleCount() {
			return indices.length / 3;
		}
	}

	public int triangleCount() {
		return parts.stream().mapToInt(Part::triangleCount).sum();
	}
}
