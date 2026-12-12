package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.junit.jupiter.api.Test;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

import static org.junit.jupiter.api.Assertions.*;

/** GLB container, accessor and composition checks against hand-built files and the packaged V1 release. */
class GlbLoadingTest {
	private static final AvatarResources RESOURCES = AvatarResources.classpath(GlbLoadingTest.class.getClassLoader());

	@Test
	void parsesPackagedBodyGlb() throws Exception {
		GlbScene scene = GlbScene.read(GlbFile.parse(RESOURCES.read("models/bodies/body_sphere.glb")));
		assertEquals(1, scene.meshNodes().size());
		assertEquals("body", scene.meshNodes().getFirst().parentName());
		// The semantic rig: hover at 0.75 above the ground origin.
		Vector3f hover = scene.nodeWorld().get("hover").getTranslation(new Vector3f());
		assertEquals(0.75f, hover.y, 1e-5f);
		for (String bone : new String[] {"root", "hover", "body_motion", "body", "face", "eye_left", "eye_right", "head_anchor", "bottom_anchor"})
			assertTrue(scene.nodeWorld().containsKey(bone), bone);
	}

	@Test
	void rejectsInvalidGlb() {
		assertThrows(GlbFormatException.class, () -> GlbFile.parse(new byte[0]));
		byte[] notGlb = "not a glb file at all, definitely".getBytes(StandardCharsets.US_ASCII);
		assertThrows(GlbFormatException.class, () -> GlbFile.parse(notGlb));
		byte[] truncated = Arrays.copyOf(glb("{\"asset\":{\"version\":\"2.0\"}}", new byte[0]), 30);
		assertThrows(GlbFormatException.class, () -> GlbFile.parse(truncated));
		assertThrows(GlbFormatException.class, () -> GlbFile.parse(glb("{\"asset\":{\"version\":\"1.0\"}}", new byte[0])));
		assertThrows(GlbFormatException.class, () -> GlbFile.parse(glb(
				"{\"asset\":{\"version\":\"2.0\"},\"extensionsRequired\":[\"KHR_draco_mesh_compression\"]}", new byte[0])));
	}

	@Test
	void decodesStridedAndSparseAccessors() throws Exception {
		// Two VEC3 floats interleaved with 4 padding bytes (stride 16), then a sparse override of element 1.
		ByteBuffer bin = ByteBuffer.allocate(48).order(ByteOrder.LITTLE_ENDIAN);
		bin.putFloat(1).putFloat(2).putFloat(3).putFloat(0).putFloat(4).putFloat(5).putFloat(6).putFloat(0);
		bin.putShort((short) 1).putShort((short) 0); // sparse index 1 (+2 bytes padding)
		bin.putFloat(7).putFloat(8).putFloat(9);
		String json = "{\"asset\":{\"version\":\"2.0\"},\"buffers\":[{\"byteLength\":48}],"
				+ "\"bufferViews\":[{\"buffer\":0,\"byteOffset\":0,\"byteLength\":32,\"byteStride\":16},"
				+ "{\"buffer\":0,\"byteOffset\":32,\"byteLength\":2},{\"buffer\":0,\"byteOffset\":36,\"byteLength\":12}],"
				+ "\"accessors\":[{\"bufferView\":0,\"componentType\":5126,\"count\":2,\"type\":\"VEC3\"},"
				+ "{\"bufferView\":0,\"componentType\":5126,\"count\":2,\"type\":\"VEC3\",\"sparse\":{\"count\":1,"
				+ "\"indices\":{\"bufferView\":1,\"componentType\":5123},\"values\":{\"bufferView\":2}}},"
				+ "{\"componentType\":5126,\"count\":2,\"type\":\"VEC3\",\"sparse\":{\"count\":1,"
				+ "\"indices\":{\"bufferView\":1,\"componentType\":5123},\"values\":{\"bufferView\":2}}}]}";
		AccessorReader reader = new AccessorReader(GlbFile.parse(glb(json, bin.array())));
		assertArrayEquals(new float[] {1, 2, 3, 4, 5, 6}, reader.readFloats(0, 3));
		assertArrayEquals(new float[] {1, 2, 3, 7, 8, 9}, reader.readFloats(1, 3));
		assertArrayEquals(new float[] {0, 0, 0, 7, 8, 9}, reader.readFloats(2, 3));
		assertThrows(GlbFormatException.class, () -> reader.readFloats(0, 2));
		assertThrows(GlbFormatException.class, () -> reader.readFloats(9, 3));
	}

	@Test
	void rejectsAccessorOutsideBuffer() throws Exception {
		String json = "{\"asset\":{\"version\":\"2.0\"},\"buffers\":[{\"byteLength\":12}],"
				+ "\"bufferViews\":[{\"buffer\":0,\"byteLength\":12}],"
				+ "\"accessors\":[{\"bufferView\":0,\"componentType\":5126,\"count\":2,\"type\":\"VEC3\"}]}";
		AccessorReader reader = new AccessorReader(GlbFile.parse(glb(json, new byte[12])));
		assertThrows(GlbFormatException.class, () -> reader.readFloats(0, 3));
	}

	@Test
	void nodeTransformsComposeTranslationRotationScale() {
		com.google.gson.JsonObject node = com.google.gson.JsonParser.parseString(
				"{\"translation\":[1,2,3],\"rotation\":[0,0.7071068,0,0.7071068],\"scale\":[2,2,2]}").getAsJsonObject();
		Matrix4f m = GlbScene.localMatrix(node);
		Vector3f p = m.transformPosition(new Vector3f(0, 0, 1)); // +Z rotated 90° about Y -> +X, scaled 2, translated
		assertEquals(3f, p.x, 1e-5f);
		assertEquals(2f, p.y, 1e-5f);
		assertEquals(3f, p.z, 1e-5f);
	}

	@Test
	void composesDefaultAvatarFromSeparateComponents() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModel model = new AvatarModelLoader(RESOURCES, catalog).load(catalog.defaultAppearance());
		// Body (1) + Oval face: two eyes and two relaxed-closed strokes.
		assertEquals(5, model.parts().size());
		AvatarModel.Part body = model.parts().getFirst();
		assertEquals(0xFFFFFF, body.material().albedoSrgb(), "color_white");
		float[] bounds = bounds(RestPose.positions(model, 0));
		assertEquals(0.75f, (bounds[1] + bounds[4]) / 2, 0.02f, "body centred on the hover node");
		assertEquals(1.0f, bounds[3] - bounds[0], 0.03f, "body diameter 1.0");
		for (int p = 1; p < model.parts().size(); p++) {
			AvatarModel.Part part = model.parts().get(p);
			float[] b = bounds(RestPose.positions(model, p));
			assertTrue(b[5] > 0.4f, part.name() + " sits on the front (+Z) of the body");
			for (int idx : part.mesh().indices()) assertTrue(idx < part.mesh().vertexCount());
		}
	}

	@Test
	void composesFittedAccessoryWithoutExtraOffset() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarAppearance frogCrown = new AvatarAppearance("body_frog", "color_lime", "eyes_dot", "mat_smooth", "acc_crown");
		AvatarModel model = new AvatarModelLoader(RESOURCES, catalog).load(frogCrown);
		int crown = model.parts().size() - 1;
		assertEquals("head_anchor", model.rig().node(model.parts().get(crown).node()).name());
		float[] b = bounds(RestPose.positions(model, crown));
		float[] bodyBounds = bounds(RestPose.positions(model, 0));
		// r2: crown perched on the character's left eye bump (+X), above the body centre.
		assertTrue((b[0] + b[3]) / 2 > 0.05f, "crown on the +X side");
		assertTrue(b[1] > 0.75f && b[4] > bodyBounds[4] - 0.05f, "crown on top of the body");
	}

	@Test
	void eachFaceKeepsItsOwnEyePlacement() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarModelLoader loader = new AvatarModelLoader(RESOURCES, catalog);
		// The Dot face places its eyes wider than the Oval eyes stored in the body GLB; the bow tie GLB carries a
		// stale copy of the eye nodes without using them, which must not matter.
		for (String accessory : new String[] {"acc_none", "acc_bow_tie"}) {
			AvatarModel model = loader.load(new AvatarAppearance("body_bunny", "color_pink", "eyes_dot", "mat_fuzzy", accessory));
			// The body's idle keys every rig node at the body file's rest pose (Oval eyes): playing it must not move the Dot eyes.
			assertTrue(model.clips().get("idle").tracks().stream().noneMatch(t -> t.target().startsWith("eye_")), "idle keeps no rest-only eye tracks");
			assertTrue(model.clips().get("idle").tracks().stream().anyMatch(t -> t.target().equals("hover")), "the hover motion stays");
			GlbScene face = GlbScene.read(GlbFile.parse(RESOURCES.read("models/faces/eyes_dot/face_dot__bunny.glb")));
			for (int p = 0; p < model.parts().size(); p++) {
				AvatarModel.Part part = model.parts().get(p);
				GlbScene.MeshNode authored = face.meshNodes().stream().filter(m -> m.name().equals(part.name())).findFirst().orElse(null);
				if (authored == null || !part.name().startsWith("eyes_")) continue; // relaxed strokes are morphed away at rest
				float[] local = authored.primitives().getFirst().positions();
				float[] composed = RestPose.positions(model, p);
				Vector3f v = new Vector3f();
				for (int i = 0; i < local.length; i += 3 * 50) {
					authored.world().transformPosition(v.set(local[i], local[i + 1], local[i + 2]));
					assertEquals(v.x, composed[i], 1e-4f, part.name() + " x");
					assertEquals(v.y, composed[i + 1], 1e-4f, part.name() + " y");
					assertEquals(v.z, composed[i + 2], 1e-4f, part.name() + " z");
				}
			}
		}
	}

	@Test
	void missingAssetFailsWithIoException() throws Exception {
		AvatarCatalog catalog = AvatarCatalog.load(RESOURCES);
		AvatarResources empty = path -> {
			if (path.equals(AvatarAssetPaths.CATALOG)) return RESOURCES.read(path);
			throw new IOException("missing " + path);
		};
		assertThrows(IOException.class, () -> new AvatarModelLoader(empty, catalog).load(catalog.defaultAppearance()));
	}

	/** Builds a GLB container around a JSON document and a binary chunk. */
	static byte[] glb(String json, byte[] bin) {
		byte[] j = pad(json.getBytes(StandardCharsets.UTF_8), (byte) ' ');
		byte[] b = pad(bin, (byte) 0);
		int length = 12 + 8 + j.length + (b.length > 0 ? 8 + b.length : 0);
		ByteBuffer out = ByteBuffer.allocate(length).order(ByteOrder.LITTLE_ENDIAN);
		out.putInt(0x46546C67).putInt(2).putInt(length);
		out.putInt(j.length).putInt(0x4E4F534A).put(j);
		if (b.length > 0) out.putInt(b.length).putInt(0x004E4942).put(b);
		return out.array();
	}

	private static byte[] pad(byte[] data, byte filler) {
		ByteArrayOutputStream out = new ByteArrayOutputStream();
		out.writeBytes(data);
		while (out.size() % 4 != 0) out.write(filler);
		return out.toByteArray();
	}

	/** {minX, minY, minZ, maxX, maxY, maxZ} */
	private static float[] bounds(float[] p) {
		float[] b = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
		for (int i = 0; i < p.length; i += 3) {
			for (int c = 0; c < 3; c++) {
				b[c] = Math.min(b[c], p[i + c]);
				b[c + 3] = Math.max(b[c + 3], p[i + c]);
			}
		}
		return b;
	}
}
