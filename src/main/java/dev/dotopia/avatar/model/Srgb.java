package dev.dotopia.avatar.model;

/** sRGB ⇄ linear conversions (IEC 61966-2-1) for the catalog swatches and glTF colour factors. */
public final class Srgb {
	private Srgb() {}

	public static float toLinear(float srgb) {
		return srgb <= 0.04045f ? srgb / 12.92f : (float) Math.pow((srgb + 0.055) / 1.055, 2.4);
	}

	public static float fromLinear(float linear) {
		float l = Math.max(0f, Math.min(1f, linear));
		return l <= 0.0031308f ? 12.92f * l : (float) (1.055 * Math.pow(l, 1 / 2.4) - 0.055);
	}

	/** Linear RGB (glTF {@code baseColorFactor}) to 0xRRGGBB sRGB. */
	public static int fromLinearRgb(float r, float g, float b) {
		return toByte(fromLinear(r)) << 16 | toByte(fromLinear(g)) << 8 | toByte(fromLinear(b));
	}

	/** Multiplies an sRGB colour by {@code factor} in linear space (how albedo factors are defined). */
	public static int scaleLinear(int rgb, float factor) {
		return fromLinearRgb(toLinear(channel(rgb, 16)) * factor, toLinear(channel(rgb, 8)) * factor, toLinear(channel(rgb, 0)) * factor);
	}

	private static float channel(int rgb, int shift) {
		return ((rgb >> shift) & 0xFF) / 255f;
	}

	private static int toByte(float unit) {
		return Math.round(Math.max(0f, Math.min(1f, unit)) * 255f);
	}
}
