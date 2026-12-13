package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AvatarAppearance;

import java.util.Optional;

/**
 * Maps catalog IDs to runtime GLB paths, following the composition algorithm of the
 * runtime integration handoff (section 19.4). Paths are relative to {@link #RESOURCE_ROOT}.
 */
public final class AvatarAssetPaths {
	public static final String RESOURCE_ROOT = "assets/dotopia/avatar/";
	public static final String CATALOG = "catalog/catalog.v1.json";
	public static final String NO_ACCESSORY = "acc_none";

	private AvatarAssetPaths() {}

	/** "body_rounded_triangle" -> "rounded_triangle". */
	public static String bodyKey(String bodyId) {
		return stripPrefix(bodyId, "body_");
	}

	public static String body(AvatarAppearance a) {
		return "models/bodies/" + a.body() + ".glb";
	}

	/** "eyes_oval" on "body_heart" -> models/faces/eyes_oval/face_oval__heart.glb */
	public static String face(AvatarAppearance a) {
		return "models/faces/" + a.eyes() + "/face_" + stripPrefix(a.eyes(), "eyes_") + "__" + bodyKey(a.body()) + ".glb";
	}

	/** Empty for {@code acc_none}; otherwise models/accessories/acc_x/acc_x__body.glb (already fitted to that body). */
	public static Optional<String> accessory(AvatarAppearance a) {
		if (NO_ACCESSORY.equals(a.accessory())) return Optional.empty();
		return Optional.of("models/accessories/" + a.accessory() + "/" + a.accessory() + "__" + bodyKey(a.body()) + ".glb");
	}

	private static String stripPrefix(String id, String prefix) {
		if (!id.startsWith(prefix) || id.length() == prefix.length()) throw new IllegalArgumentException("'" + id + "' does not start with " + prefix);
		return id.substring(prefix.length());
	}
}
