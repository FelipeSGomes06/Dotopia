package dev.dotopia.avatar.asset;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarMaterial.Shading;
import dev.dotopia.avatar.model.AvatarModel;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/** Every V1 combination stays addressable from separate components; representative ones load completely. */
class CatalogCompatibilityTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(CatalogCompatibilityTest.class.getClassLoader());

	@Test
	void all1760V1CombinationsResolveToExistingComponents() throws Exception {
		JsonObject release = JsonParser.parseString(new String(RESOURCES.read(AvatarAssetPaths.CATALOG), StandardCharsets.UTF_8))
				.getAsJsonObject().getAsJsonObject("release_v1");
		List<String> bodies = ids(release, "bodies"), colors = ids(release, "colors"), eyes = ids(release, "eyes"),
				materials = ids(release, "materials"), accessories = ids(release, "accessories");
		assertEquals(List.of(11, 10, 2, 2, 4), List.of(bodies.size(), colors.size(), eyes.size(), materials.size(), accessories.size()));

		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		Set<String> files = new HashSet<>();
		int combinations = 0;
		for (String body : bodies) for (String color : colors) for (String eye : eyes) for (String material : materials)
			for (String accessory : accessories) {
				AvatarAppearance a = new AvatarAppearance(body, color, eye, material, accessory);
				AvatarCatalog.Resolution r = catalog.resolve(a);
				assertEquals(a, r.appearance(), "V1 IDs are kept as requested");
				assertTrue(r.substitutions().isEmpty());
				files.add(AvatarAssetPaths.body(a));
				files.add(AvatarAssetPaths.face(a));
				AvatarAssetPaths.accessory(a).ifPresent(files::add);
				combinations++;
			}
		assertEquals(1760, combinations);
		assertEquals(11 + 22 + 33, files.size(), "composed from 66 component files, nothing pre-generated");
		for (String file : files) assertTrue(exists(file), file);
	}

	@Test
	void representativeConfigurationsLoadWithTheirMaterialsAndClips() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModelLoader loader = new AvatarModelLoader(RESOURCES, catalog);
		record Case(AvatarAppearance appearance, Shading body, int accessoryParts) {}
		List<Case> cases = List.of(
				new Case(new AvatarAppearance("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none"), Shading.SMOOTH, 0),
				new Case(new AvatarAppearance("body_bunny", "color_pink", "eyes_dot", "mat_fuzzy", "acc_headphones"), Shading.FUZZY, 3),
				new Case(new AvatarAppearance("body_frog", "color_lime", "eyes_dot", "mat_smooth", "acc_crown"), Shading.SMOOTH, 1),
				new Case(new AvatarAppearance("body_heart", "color_coral", "eyes_oval", "mat_fuzzy", "acc_bow_tie"), Shading.FUZZY, 1));
		for (Case c : cases) {
			AvatarModel model = loader.load(c.appearance());
			assertEquals(c.body(), model.parts().getFirst().material().shading(), c.appearance().toString());
			assertTrue(model.parts().getFirst().mesh().hasUvs(), "body carries detail UVs");
			assertEquals(1 + 4 + c.accessoryParts(), model.parts().size(), c.appearance().toString());
			long accessories = model.parts().stream().filter(p -> p.material().shading() == Shading.ACCESSORY).count();
			assertEquals(c.accessoryParts(), accessories);
			for (String clip : List.of("idle", "blink", "relax_in", "relax_out")) assertTrue(model.clips().containsKey(clip), clip);
			assertTrue(model.triangleCount() <= 6300, "within the measured V1 budget: " + model.triangleCount());
		}
	}

	private static boolean exists(String path) {
		try {
			return RESOURCES.read(path).length > 0;
		} catch (IOException e) {
			return false;
		}
	}

	private static List<String> ids(JsonObject release, String slot) {
		List<String> out = new ArrayList<>();
		for (JsonElement e : release.getAsJsonArray(slot)) out.add(e.getAsString());
		return out;
	}

	@Test
	void composesEverySelectionWithTheRuntimeLoader() throws Exception {
		var catalog = AvatarCatalog.load(RESOURCES);
		var loader = new AvatarModelLoader(RESOURCES, catalog);
		int loaded = 0;
		for (String body : catalog.options(AvatarCatalog.Slot.BODY))
			for (String eyes : catalog.options(AvatarCatalog.Slot.EYES))
				for (String material : catalog.options(AvatarCatalog.Slot.MATERIAL))
					for (String color : catalog.options(AvatarCatalog.Slot.COLOR))
						for (String accessory : catalog.options(AvatarCatalog.Slot.ACCESSORY)) {
							var appearance = new AvatarAppearance(body, color, eyes, material, accessory);
							var model = loader.load(appearance);
							assertEquals(appearance, model.appearance());
							assertTrue(model.triangleCount() > 0);
							loaded++;
						}
		assertEquals(1760, loaded);
	}
}
