package dev.dotopia.avatar.asset;

import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import dev.dotopia.avatar.model.AvatarMaterial;
import dev.dotopia.avatar.model.FuzzyParameters;
import dev.dotopia.avatar.model.MorphMesh;
import dev.dotopia.avatar.model.Srgb;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Optional;

/**
 * Decides how each avatar part is shaded (handoff 7 and 19.6). The body follows the configured material and the
 * catalog colour; faces and accessories keep the material authored in their GLB ({@code dotopia_runtime_*} extras
 * and {@code baseColorFactor}), so changing the body colour never recolours eyes or accessories.
 * Anything unrecognised is shaded Smooth, the universal fallback.
 */
public final class AvatarMaterialResolver {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	public static final String FUZZY_PARAMETERS = "materials/mat_fuzzy.params.json";
	static final String MAT_FUZZY = "mat_fuzzy";
	private static final String SHADER_MATCAP = "matcap";
	private static final String SHADER_MATCAP_SPLIT = "matcap_split";
	private static final int WHITE = 0xFFFFFF;

	private final FuzzyParameters fuzzy;

	public AvatarMaterialResolver(FuzzyParameters fuzzy) {
		this.fuzzy = fuzzy;
	}

	public static FuzzyParameters loadFuzzyParameters(AvatarResources resources) throws IOException, GlbFormatException {
		String text = new String(resources.read(FUZZY_PARAMETERS), StandardCharsets.UTF_8);
		try {
			JsonObject p = JsonParser.parseString(text).getAsJsonObject();
			return new FuzzyParameters(p.get("m").getAsFloat(), p.get("rt_spec_level").getAsFloat(), p.get("detail_amp_runtime").getAsFloat());
		} catch (JsonParseException | IllegalStateException | NullPointerException | UnsupportedOperationException | IllegalArgumentException e) {
			throw new GlbFormatException(FUZZY_PARAMETERS + " is not a valid Fuzzy parameter file", e);
		}
	}

	/** Body: {@code mat_fuzzy} → Fuzzy, everything else (mat_smooth or an unknown ID) → Smooth. */
	public AvatarMaterial body(String materialId, int colorSrgb) {
		if (MAT_FUZZY.equals(materialId)) return fuzzy(colorSrgb);
		return new AvatarMaterial(AvatarMaterial.Shading.SMOOTH, colorSrgb, 0f);
	}

	/** Face or accessory part, from its authored material. Empty when the material is not one the runtime knows. */
	public Optional<AvatarMaterial> component(MorphMesh.MaterialInfo info) {
		float[] c = info.baseColorLinear();
		int color = c == null ? WHITE : Srgb.fromLinearRgb(c[0], c[1], c[2]);
		float spec = info.specLevel() == null ? 0f : Math.max(0f, Math.min(1f, info.specLevel()));
		if (SHADER_MATCAP.equals(info.runtimeShader())) return Optional.of(new AvatarMaterial(AvatarMaterial.Shading.SMOOTH, color, 0f));
		if (SHADER_MATCAP_SPLIT.equals(info.runtimeShader())) {
			if (usesTexture(info, "matcap_accessory")) return Optional.of(new AvatarMaterial(AvatarMaterial.Shading.ACCESSORY, color, spec));
			if (usesTexture(info, "matcap_fuzzy")) return Optional.of(fuzzy(color));
		}
		return Optional.empty();
	}

	/** {@link #component}, or Smooth with the authored colour (logged) when the material is not recognised. */
	public AvatarMaterial componentOrFallback(MorphMesh mesh) {
		MorphMesh.MaterialInfo info = mesh.material();
		return component(info).orElseGet(() -> {
			LOG.warn("Material '{}' (shader {}) is not a known runtime material; shading it Smooth", info.name(), info.runtimeShader());
			float[] c = info.baseColorLinear();
			return new AvatarMaterial(AvatarMaterial.Shading.SMOOTH, c == null ? WHITE : Srgb.fromLinearRgb(c[0], c[1], c[2]), 0f);
		});
	}

	private AvatarMaterial fuzzy(int colorSrgb) {
		return new AvatarMaterial(AvatarMaterial.Shading.FUZZY, Srgb.scaleLinear(colorSrgb, fuzzy.albedoScale()), fuzzy.specLevel());
	}

	private static boolean usesTexture(MorphMesh.MaterialInfo info, String prefix) {
		return info.runtimeTextures().stream().anyMatch(t -> t.startsWith(prefix));
	}
}
