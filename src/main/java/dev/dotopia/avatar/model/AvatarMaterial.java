package dev.dotopia.avatar.model;

/**
 * How one avatar part is shaded (runtime integration handoff 7 and 19.6). Colours are sRGB, as authored in the
 * catalog; the shader converts them to linear.
 *
 * @param shading    which matcap technique draws the part
 * @param albedoSrgb surface colour, 0xRRGGBB, sRGB. For Fuzzy bodies it already includes the 0.84 albedo factor
 * @param specLevel  weight of the neutral highlight matcap (split techniques); 0 for single-matcap shading
 */
public record AvatarMaterial(Shading shading, int albedoSrgb, float specLevel) {

	public enum Shading {
		/** {@code matcap_smooth_golden × colour}: Smooth bodies and the dark eyes. The universal fallback. */
		SMOOTH,
		/** Fuzzy matcap split {@code D × colour × detail + S × specLevel} (handoff 7.2). */
		FUZZY,
		/** Accessory matcap split {@code D × colour + S × specLevel}, accessory colours fixed (handoff 7.3). */
		ACCESSORY
	}

	public AvatarMaterial {
		if (shading == null) throw new IllegalArgumentException("shading is required");
		if (!(specLevel >= 0f && specLevel <= 1f)) throw new IllegalArgumentException("specLevel must be within [0, 1]: " + specLevel);
		albedoSrgb &= 0xFFFFFF;
	}
}
