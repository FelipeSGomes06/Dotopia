package dev.dotopia.avatar.model;

/**
 * Catalog IDs that describe one companion's look (the V1 companion configuration).
 * Identity-neutral: every companion, whoever owns it, is described the same way.
 */
public record AvatarAppearance(String body, String color, String eyes, String material, String accessory) {
	public AvatarAppearance withBody(String v) {
		return new AvatarAppearance(v, color, eyes, material, accessory);
	}

	public AvatarAppearance withColor(String v) {
		return new AvatarAppearance(body, v, eyes, material, accessory);
	}

	public AvatarAppearance withEyes(String v) {
		return new AvatarAppearance(body, color, v, material, accessory);
	}

	public AvatarAppearance withMaterial(String v) {
		return new AvatarAppearance(body, color, eyes, v, accessory);
	}

	public AvatarAppearance withAccessory(String v) {
		return new AvatarAppearance(body, color, eyes, material, v);
	}
}
