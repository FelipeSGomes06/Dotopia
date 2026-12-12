package dev.dotopia.avatar;

import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.asset.AvatarResources;
import dev.dotopia.avatar.model.AvatarModel;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Arrays;

import static dev.dotopia.avatar.asset.AvatarCatalog.Slot.*;
import static org.junit.jupiter.api.Assertions.*;

class AppearanceEditorTest {
	@TempDir Path directory;
	private Path file;
	private final ArrayDeque<Runnable> jobs = new ArrayDeque<>();
	private final AvatarResources resources = AvatarResources.classpath(getClass().getClassLoader());
	private AvatarCatalog catalog;
	private AvatarSettings settings;

	@BeforeEach void setup() throws Exception {
		file = directory.resolve("dotopia-avatar.json");
		catalog = AvatarCatalog.load(resources);
		settings = AvatarSettings.load(file);
	}

	private AppearanceEditor edit() {
		return new AppearanceEditor(catalog, new AvatarModelLoader(resources, catalog),
				settings.appearance.toAppearance(), jobs::add, Runnable::run);
	}

	@Test void exposesOnlyReleaseOptionsInCatalogOrder() {
		assertArrayEquals(new int[]{11, 2, 10, 2, 4},
				Arrays.stream(values()).mapToInt(slot -> catalog.options(slot).size()).toArray());
		assertEquals("body_flower", catalog.options(BODY).getFirst());
		assertThrows(UnsupportedOperationException.class, () -> catalog.options(BODY).clear());
		assertThrows(IllegalArgumentException.class, () -> edit().select(BODY, "unreleased"));
	}

	@Test void coalescesLoadsAndNeverShowsStaleResult() {
		var editor = edit();
		for (String id : catalog.options(BODY)) editor.select(BODY, id);
		editor.select(MATERIAL, catalog.options(MATERIAL).getLast());
		assertEquals(1, jobs.size());
		jobs.remove().run();
		assertNull(editor.preview());
		assertTrue(editor.loading());
		jobs.remove().run();
		assertFalse(editor.loading());
		assertEquals(editor.draft(), editor.preview().appearance());
		assertTrue(jobs.isEmpty());
	}

	@Test void cancelDropsPendingResultAndKeepsDisk() throws Exception {
		String before = Files.readString(file);
		var editor = edit();
		editor.select(EYES, catalog.options(EYES).getLast());
		editor.close();
		jobs.remove().run();
		assertNull(editor.preview());
		assertEquals(before, Files.readString(file));
		assertThrows(IllegalStateException.class, () -> editor.save(file, settings, m -> fail()));
	}

	@Test void resetChangesOnlyDraft() throws Exception {
		settings.saveAppearance(file, catalog.defaultAppearance().withBody(catalog.options(BODY).getFirst()));
		var editor = edit();
		editor.reset();
		assertTrue(editor.dirty());
		assertEquals(catalog.defaultAppearance(), editor.draft());
		assertEquals(settings.appearance.toAppearance(), AvatarSettings.load(file).appearance.toAppearance());
	}

	@Test void applyUsesExactPreviewAndPreservesLegacySettingsAndCore() throws Exception {
		Path core = Files.writeString(directory.resolve("dotopia.json"), "untouched");
		Files.writeString(file, """
				{"enabled":false,"scale":1.3,"placement":{"side":-2},"companion_dot":"existing",
				 "extra":42,"appearance":{"body":"missing","extension":true}}
				""");
		settings = AvatarSettings.load(file);
		var editor = edit();
		assertEquals(catalog.defaultAppearance(), editor.draft());
		editor.select(ACCESSORY, catalog.options(ACCESSORY).getLast());
		while (!jobs.isEmpty()) jobs.remove().run();
		var expected = editor.preview();
		var applied = new ArrayList<AvatarModel>();
		editor.save(file, settings, applied::add);
		assertSame(expected, applied.getFirst());
		var restored = AvatarSettings.load(file);
		assertEquals(expected.appearance(), restored.appearance.toAppearance());
		assertEquals("existing", restored.companionDot);
		assertFalse(restored.enabled);
		assertEquals(1.3f, restored.scale);
		assertEquals(-2, restored.placement.side);
		assertTrue(Files.readString(file).contains("extension"));
		assertTrue(Files.readString(file).contains("extra"));
		assertEquals("untouched", Files.readString(core));
	}

	@Test void malformedFieldsDoNotResetIdentityOrPlacement() throws Exception {
		Files.writeString(file, """
				{"enabled":false,"companion_dot":"existing","appearance":[],"scale":{},
				 "placement":{"height":1.2,"side":[]}}
				""");
		settings = AvatarSettings.load(file);
		assertEquals("existing", settings.companionDot);
		assertFalse(settings.enabled);
		assertEquals(1.2, settings.placement.height);
		assertEquals(AvatarSettings.DEFAULT_SCALE, settings.scale);
		settings.saveAppearance(file, catalog.defaultAppearance());
		assertEquals("existing", AvatarSettings.load(file).companionDot);
	}

	@Test void brokenJsonIsBackedUpOnlyOnSave() throws Exception {
		Files.writeString(file, "{broken");
		settings = AvatarSettings.load(file);
		assertEquals("{broken", Files.readString(file));
		settings.saveAppearance(file, catalog.defaultAppearance());
		try (var files = Files.list(directory)) {
			assertEquals("{broken", Files.readString(files.filter(p -> !p.equals(file)).findFirst().orElseThrow()));
		}
		assertEquals(catalog.defaultAppearance(), AvatarSettings.load(file).appearance.toAppearance());
	}

	@Test void writeFailureDoesNotApplyOrLoseDraft() {
		var editor = edit();
		editor.select(COLOR, catalog.options(COLOR).getLast());
		while (!jobs.isEmpty()) jobs.remove().run();
		assertThrows(IOException.class, () -> editor.save(directory, settings, m -> fail()));
		assertTrue(editor.dirty());
		assertNotNull(editor.preview());
		assertEquals(catalog.defaultAppearance(), settings.appearance.toAppearance());
	}

	@Test void changingTabsDropsOldGalleryAndCloseStopsPublication() {
		var editor = edit();
		var published = new ArrayList<String>();
		editor.gallery(BODY, (id, model) -> published.add(id));
		editor.gallery(EYES, (id, model) -> published.add(id));
		while (!jobs.isEmpty()) jobs.remove().run();
		assertEquals(catalog.options(EYES), published);
		editor.gallery(BODY, (id, model) -> fail());
		editor.close();
		while (!jobs.isEmpty()) jobs.remove().run();
	}

	@Test void controlsFitWithoutOverlappingAtDifferentScales() {
		for (int[] size : new int[][]{{320,240},{640,360},{854,480},{1920,1080},{280,440},{480,270}}) {
			for (var slot : values()) {
				int count = catalog.options(slot).size();
				var layout = EditorLayout.fit(size[0], size[1], count);
				var panel = layout.panel();
				assertTrue(panel.y() >= 34);
				for (int i = 0; i < count + 8; i++) {
					var b = layout.button(i);
					assertTrue(b.w() > 0 && b.h() > 0);
					assertTrue(panel.contains(b.x(), b.y()));
					assertTrue(panel.contains(b.x()+b.w()-1, b.y()+b.h()-1));
					for (int j = 0; j < i; j++) {
						var other = layout.button(j);
						assertTrue(b.x() >= other.x()+other.w() || other.x() >= b.x()+b.w()
								|| b.y() >= other.y()+other.h() || other.y() >= b.y()+b.h());
					}
				}
			}
		}
	}

	@Test void failedPreviewBlocksSave() {
		AvatarResources broken = path -> {
			if (path.endsWith(".glb")) throw new IOException("Unavailable");
			return resources.read(path);
		};
		var editor = new AppearanceEditor(catalog, new AvatarModelLoader(broken, catalog),
				catalog.defaultAppearance(), Runnable::run, Runnable::run);
		assertNotNull(editor.error());
		assertThrows(IllegalStateException.class, () -> editor.save(file, settings, m -> fail()));
	}
}
