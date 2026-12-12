package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarMaterial;
import dev.dotopia.avatar.model.AvatarMaterial.Shading;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.FuzzyParameters;
import dev.dotopia.avatar.model.MorphMesh;
import dev.dotopia.avatar.model.Srgb;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.*;

/** Material selection and colour handling for bodies, faces and accessories (handoff 7, 19.6). */
class AvatarMaterialTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(AvatarMaterialTest.class.getClassLoader());

	@Test
	void fuzzyParametersComeFromTheCanonicalFile() throws Exception {
		FuzzyParameters p = AvatarMaterialResolver.loadFuzzyParameters(RESOURCES);
		assertEquals(0.84f, p.albedoScale(), 1e-6f);
		assertEquals(0.12f, p.specLevel(), 1e-6f);
		assertEquals(0.12f, p.detailAmplitude(), 1e-6f);
	}

	@Test
	void bodyFollowsConfiguredMaterialAndCatalogColour() {
		AvatarMaterialResolver r = new AvatarMaterialResolver(new FuzzyParameters(0.84f, 0.12f, 0.12f));
		assertEquals(new AvatarMaterial(Shading.SMOOTH, 0xFA71AB, 0f), r.body("mat_smooth", 0xFA71AB));
		AvatarMaterial fuzzy = r.body("mat_fuzzy", 0xFFFFFF);
		assertEquals(Shading.FUZZY, fuzzy.shading());
		assertEquals(0.12f, fuzzy.specLevel(), 1e-6f);
		// albedo = 0.84 × linear(white), stored back as sRGB: 0.84 linear → 0.9261 sRGB → 236
		assertEquals(0xECECEC, fuzzy.albedoSrgb());
		assertEquals(Shading.SMOOTH, r.body("mat_unknown", 0x123456).shading(), "unknown material → Smooth fallback");
	}

	@Test
	void unknownComponentMaterialFallsBackToSmoothWithItsColour() {
		AvatarMaterialResolver r = new AvatarMaterialResolver(new FuzzyParameters(0.84f, 0.12f, 0.12f));
		MorphMesh.MaterialInfo odd = new MorphMesh.MaterialInfo("odd", new float[] {1, 0, 0, 1}, "pbr_magic", List.of(), null);
		assertTrue(r.component(odd).isEmpty());
		MorphMesh mesh = new MorphMesh(new float[9], new float[9], new float[0], new int[] {0, 1, 2}, List.of(), new float[0], odd);
		assertEquals(new AvatarMaterial(Shading.SMOOTH, 0xFF0000, 0f), r.componentOrFallback(mesh));
	}

	@Test
	void srgbConversionsMatchTheStandard() {
		assertEquals(0f, Srgb.toLinear(0f), 1e-7f);
		assertEquals(1f, Srgb.toLinear(1f), 1e-6f);
		assertEquals(0.21404f, Srgb.toLinear(0.5f), 1e-4f);
		for (int i = 0; i <= 255; i += 15) assertEquals(i / 255f, Srgb.fromLinear(Srgb.toLinear(i / 255f)), 1e-4f);
		assertEquals(0x282828, Srgb.fromLinearRgb(0.0212190f, 0.0212190f, 0.0212190f), "eye colour of the V1 faces");
		assertEquals(0xFA71AB, Srgb.scaleLinear(0xFA71AB, 1f));
	}

	@Test
	void facesAndAccessoriesKeepTheirOwnMaterialsWhateverTheBodyColour() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModelLoader loader = new AvatarModelLoader(RESOURCES, catalog);
		Map<String, AvatarMaterial> pink = byPart(loader.load(new AvatarAppearance("body_bunny", "color_pink", "eyes_dot", "mat_fuzzy", "acc_headphones")));
		Map<String, AvatarMaterial> lime = byPart(loader.load(new AvatarAppearance("body_bunny", "color_lime", "eyes_dot", "mat_smooth", "acc_headphones")));
		assertEquals(Shading.FUZZY, pink.get("body_bunny_rt").shading());
		assertEquals(Srgb.scaleLinear(0xFA71AB, 0.84f), pink.get("body_bunny_rt").albedoSrgb());
		assertEquals(new AvatarMaterial(Shading.SMOOTH, 0xB7D80B, 0f), lime.get("body_bunny_rt"));
		for (String part : List.of("eyes_dot_left_rt", "expr_relaxed_closed_right_rt", "acc_headphones_frame__bunny_rt", "acc_headphones_cushion_left__bunny_rt"))
			assertEquals(pink.get(part), lime.get(part), part + " does not follow the body colour");
		assertEquals(new AvatarMaterial(Shading.SMOOTH, 0x282828, 0f), pink.get("eyes_dot_left_rt"));
		assertEquals(new AvatarMaterial(Shading.ACCESSORY, 0x141418, 0.30f), pink.get("acc_headphones_frame__bunny_rt"));
		assertEquals(new AvatarMaterial(Shading.ACCESSORY, 0x1E1E23, 0.13f), pink.get("acc_headphones_cushion_left__bunny_rt"));

		Map<String, AvatarMaterial> crown = byPart(loader.load(new AvatarAppearance("body_frog", "color_lime", "eyes_dot", "mat_smooth", "acc_crown")));
		assertEquals(new AvatarMaterial(Shading.ACCESSORY, 0xE8B33F, 0.45f), crown.get("acc_crown__frog_rt"));
		Map<String, AvatarMaterial> bow = byPart(loader.load(new AvatarAppearance("body_heart", "color_coral", "eyes_oval", "mat_fuzzy", "acc_bow_tie")));
		assertEquals(new AvatarMaterial(Shading.ACCESSORY, 0x141418, 0.30f), bow.get("acc_bow_tie__heart_rt"));
	}

	private static Map<String, AvatarMaterial> byPart(AvatarModel model) {
		return model.parts().stream().collect(Collectors.toMap(AvatarModel.Part::name, AvatarModel.Part::material, (a, b) -> a));
	}
}
