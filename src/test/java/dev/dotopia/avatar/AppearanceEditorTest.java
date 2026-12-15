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

	@Test void retainsLastGoodFrameButBlocksStaleSave() {
		var editor = edit();
		jobs.remove().run();
		var before = editor.preview();
		editor.select(BODY, catalog.options(BODY).getFirst());
		assertSame(before, editor.preview());
		assertFalse(editor.canSave());
		assertThrows(IllegalStateException.class, () -> editor.save(file, settings, m -> fail()));
		editor.select(EYES, catalog.options(EYES).getLast());
		jobs.remove().run();
		assertSame(before, editor.preview());
		assertFalse(editor.canSave());
		jobs.remove().run();
		assertTrue(editor.canSave());
		assertEquals(editor.draft(), editor.preview().appearance());
	}

	@Test void failedReplacementCanBeRetriedWithoutBlanking() {
		var unavailable = new java.util.concurrent.atomic.AtomicBoolean();
		AvatarResources unreliable = path -> {
			if (unavailable.get()) throw new IOException("temporarily unavailable");
			return resources.read(path);
		};
		var editor = new AppearanceEditor(catalog, new AvatarModelLoader(unreliable, catalog),
				catalog.defaultAppearance(), Runnable::run, Runnable::run);
		var good = editor.preview();
		assertNotNull(good);
		unavailable.set(true);
		editor.select(BODY, catalog.options(BODY).getFirst());
		assertSame(good, editor.preview());
		assertNotNull(editor.error());
		assertFalse(editor.canSave());
		unavailable.set(false);
		editor.select(BODY, editor.draft().body());
		assertTrue(editor.canSave());
	}

	@Test void identicalChoiceAndRevertingWhilePendingAvoidRedundantLoads() {
		var editor = edit();
		jobs.remove().run();
		var good = editor.preview();
		editor.select(BODY, editor.draft().body());
		assertTrue(jobs.isEmpty());
		editor.select(BODY, catalog.options(BODY).getFirst());
		editor.reset();
		assertFalse(editor.canSave());
		jobs.remove().run();
		assertTrue(jobs.isEmpty());
		assertSame(good, editor.preview());
		assertTrue(editor.canSave());
	}

	@Test void sameRigKeepsMotionAcrossCosmeticChanges() throws Exception {
		var loader = new AvatarModelLoader(resources, catalog);
		var appearance = catalog.defaultAppearance();
		var first = new PreviewMotion(loader.load(appearance), null, 1);
		first.animator.update(0.4, first.pose);
		var latest = first;
		for (var slot : java.util.List.of(COLOR, MATERIAL, ACCESSORY, ACCESSORY)) {
			appearance = catalog.select(appearance, slot, catalog.options(slot).getLast());
			latest = new PreviewMotion(loader.load(appearance), latest, 20);
			assertSame(first.animator, latest.animator);
			assertEquals(first.started, latest.started);
			latest.animator.update(1, latest.pose);
		}
		var changed = new PreviewMotion(loader.load(appearance.withEyes(catalog.options(EYES).getLast())), latest, 30);
		assertNotSame(first.animator, changed.animator);
	}

	@Test void allBodiesAndAttachmentsFitAtRestForAnyYaw() throws Exception {
		var loader = new AvatarModelLoader(resources, catalog);
		for (String body : catalog.options(BODY)) {
			for (String acc : catalog.options(ACCESSORY)) {
				var model = loader.load(catalog.defaultAppearance().withBody(body).withAccessory(acc));
				var motion = new PreviewMotion(model, null, 0);
				assertTrue(motion.radius >= 0.5f && Float.isFinite(motion.radius));
				assertTrue(motion.scale(0.68f, 1.18f) * motion.radius < 0.48f, body + acc);
				assertTrue(motion.scale(0.68f, 1) > 0.25f);
			}
		}
	}

	@Test void localizedNamesCoverCatalogAndCamera() throws Exception {
		for (String locale : java.util.List.of("pt_br", "en_us")) {
			try (var stream = getClass().getResourceAsStream("/assets/dotopia/lang/" + locale + ".json")) {
				var labels = com.google.gson.JsonParser.parseString(new String(stream.readAllBytes(),
						java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
				var ids = new ArrayList<>(java.util.List.of("left", "right", "in", "out", "center", "loading", "save", "cancel", "reset"));
				for (var slot : values()) {
					ids.add(slot.name().toLowerCase(java.util.Locale.ROOT));
					ids.addAll(catalog.options(slot));
				}
				for (String id : ids) {
					var value = labels.get("dotopia.editor." + id).getAsString();
					assertFalse(value.isBlank() || value.contains("\ufffd"), id);
				}
			}
		}
	}

	@Test void cameraControlsStayWithinStageWidthAndClearOfPanel() {
		for (int[] size : new int[][]{{320,240},{640,360},{426,240},{280,440},{854,480},{1280,720}}) {
			var layout = EditorLayout.fit(size[0], size[1], 11);
			var chest = layout.chest();
			assertEquals(chest, layout.button(19));
			assertTrue(chest.x() + chest.w() <= layout.stage().x() + layout.stage().w());
			assertTrue(chest.y() + chest.h() <= Math.min(size[1], layout.panel().y() > layout.stage().cy()
					? layout.panel().y() : size[1]));
			for (int i = 0; i < 5; i++) {
				var box = layout.camera(i);
				assertTrue(box.x() >= layout.stage().x());
				assertTrue(box.x() + box.w() < chest.x());
				assertTrue(box.x()+box.w() <= layout.stage().x()+layout.stage().w());
				assertFalse(layout.panel().contains(box.cx(), box.cy()));
				assertTrue(box.y()+box.h() <= size[1]);
			}
		}
	}

	@Test void animatedCrownAndHeadphonesFitAcrossBodyShapes() throws Exception {
		var loader = new AvatarModelLoader(resources, catalog);
		for (String body : catalog.options(BODY)) {
			for (String accessory : catalog.options(ACCESSORY)) {
				var model = loader.load(catalog.defaultAppearance().withBody(body).withAccessory(accessory));
				var motion = new PreviewMotion(model, null, 0);
				var animator = new dev.dotopia.avatar.animation.AvatarAnimator(model, new java.util.Random(41));
				var nodes = new org.joml.Matrix4f[model.rig().size()];
				Arrays.setAll(nodes, i -> new org.joml.Matrix4f());
				var v = new org.joml.Vector3f();
				float furthest = 0;
				for (int frame = 0; frame < 24; frame++) {
					double t = frame * 0.25;
					animator.update(t, motion.pose);
					motion.pose.worldMatrices(nodes);
					float bounce = (float)(0.055 * Math.sin(13*t) * Math.exp(-5*t));
					for (int i = 0; i < model.parts().size(); i++) {
						var part = model.parts().get(i);
						var mesh = part.mesh();
						var matrix = new org.joml.Matrix4f(nodes[part.node()]).mul(new org.joml.Matrix4f().set(part.meshLocal()));
						float[] xyz = new float[mesh.positions().length];
						mesh.morphInto(motion.pose.weights(i), xyz, new float[mesh.normals().length]);
						for (int j = 0; j < xyz.length; j += 3) {
							matrix.transformPosition(v.set(xyz[j], xyz[j+1], xyz[j+2]));
							furthest = Math.max(furthest, Math.max(Math.abs(v.y - 0.75f + bounce),
									(float) Math.hypot(v.x, v.z)));
						}
					}
				}
				float projected = motion.scale(0.68f, 1.18f) * furthest;
				assertTrue(projected < 0.5f, body + " " + accessory + " extent " + projected);
			}
		}
	}

	@Test void tabChangeInvalidatesQueuedCallbacksBeforeNextGalleryStarts() {
		var client = new ArrayDeque<Runnable>();
		var editor = new AppearanceEditor(catalog, new AvatarModelLoader(resources, catalog),
				catalog.defaultAppearance(), jobs::add, client::add);
		jobs.remove().run();
		client.remove().run();
		editor.gallery(EYES, (id, model) -> fail("Stale gallery result"));
		jobs.remove().run();
		assertEquals(2, client.size());
		editor.cancelGallery();
		while (!client.isEmpty()) client.remove().run();
		assertTrue(editor.canSave());
	}
}
