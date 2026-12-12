package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AvatarAppearance;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class AvatarCatalogTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(AvatarCatalogTest.class.getClassLoader());

	@Test
	void defaultAppearanceIsTheCanonicalConfiguration() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		assertEquals(new AvatarAppearance("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none"), catalog.defaultAppearance());
		assertEquals(0xFFFFFF, catalog.colorSrgb("color_white"));
	}

	@Test
	void idsOutsideV1FallBack() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarAppearance post = new AvatarAppearance("body_heart", "color_pink", "eyes_round", "mat_fuzzy", "acc_flower_crown");
		AvatarCatalog.Resolution r = catalog.resolve(post);
		assertEquals(new AvatarAppearance("body_heart", "color_pink", "eyes_oval", "mat_fuzzy", "acc_none"), r.appearance());
		assertEquals(2, r.substitutions().size());
		assertEquals(catalog.defaultAppearance(), catalog.resolve(null).appearance());
	}

	@Test
	void resolvesRuntimePathsPerHandoff() {
		AvatarAppearance a = new AvatarAppearance("body_rounded_triangle", "color_white", "eyes_dot", "mat_smooth", "acc_bow_tie");
		assertEquals("models/bodies/body_rounded_triangle.glb", AvatarAssetPaths.body(a));
		assertEquals("models/faces/eyes_dot/face_dot__rounded_triangle.glb", AvatarAssetPaths.face(a));
		assertEquals("models/accessories/acc_bow_tie/acc_bow_tie__rounded_triangle.glb", AvatarAssetPaths.accessory(a).orElseThrow());
		assertTrue(AvatarAssetPaths.accessory(a.withAccessory("acc_none")).isEmpty());
		assertThrows(IllegalArgumentException.class, () -> AvatarAssetPaths.bodyKey("sphere"));
	}

	@Test
	void rejectsMalformedCatalog() {
		assertThrows(GlbFormatException.class, () -> AvatarCatalog.parse("{}"));
		assertThrows(GlbFormatException.class, () -> AvatarCatalog.parse("not json"));
	}

	@Test
	void rejectsUnusableReleaseOptionsBeforeShowingThem() throws Exception {
		String raw = new String(RESOURCES.read(AvatarAssetPaths.CATALOG), java.nio.charset.StandardCharsets.UTF_8);
		var root = com.google.gson.JsonParser.parseString(raw).getAsJsonObject();
		var release = root.getAsJsonObject("release_v1");
		var bodies = release.getAsJsonArray("bodies");
		bodies.add(bodies.get(0));
		assertThrows(GlbFormatException.class, () -> AvatarCatalog.parse(root.toString()));
		bodies.remove(bodies.size()-1);
		var fallback = release.getAsJsonObject("fallbacks");
		var original = fallback.remove("eyes");
		fallback.addProperty("eyes", "unreleased");
		assertThrows(GlbFormatException.class, () -> AvatarCatalog.parse(root.toString()));
		fallback.add("eyes", original);
		root.getAsJsonArray("colors").get(0).getAsJsonObject().addProperty("srgb", "");
		assertThrows(GlbFormatException.class, () -> AvatarCatalog.parse(root.toString()));
	}
}
