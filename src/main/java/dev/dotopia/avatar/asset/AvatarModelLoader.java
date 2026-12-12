package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/**
 * Composes an avatar from the separate canonical V1 components (handoff 19.4): the body GLB provides the rig,
 * the face and the optional accessory hang from rig nodes of the same name. Accessories are already fitted
 * to their body inside the GLB, so no extra offset is applied.
 *
 * <p>Runs off the render thread (file I/O and parsing). Morph targets are applied with the weights stored in the
 * assets, which encode the neutral expression; live expression weights belong to the animation phase.
 */
public final class AvatarModelLoader {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	/** Rig nodes of a component may differ from the body rig by float noise only. */
	private static final float RIG_TOLERANCE = 1e-4f;
	private static final int OPAQUE = 0xFF000000;

	private enum Source { BODY, COMPONENT }

	private final AvatarResources resources;
	private final AvatarCatalog catalog;

	public AvatarModelLoader(AvatarResources resources, AvatarCatalog catalog) {
		this.resources = resources;
		this.catalog = catalog;
	}

	public AvatarModel load(AvatarAppearance appearance) throws IOException, GlbFormatException {
		GlbScene body = readScene(AvatarAssetPaths.body(appearance));
		GlbScene face = readScene(AvatarAssetPaths.face(appearance));
		Optional<String> accessoryPath = AvatarAssetPaths.accessory(appearance);
		GlbScene accessory = accessoryPath.isPresent() ? readScene(accessoryPath.get()) : null;

		int bodyColor = OPAQUE | catalog.colorSrgb(appearance.color());
		List<AvatarModel.Part> parts = new ArrayList<>();
		addParts(body, body, Source.BODY, bodyColor, parts);
		addParts(face, body, Source.COMPONENT, bodyColor, parts);
		if (accessory != null) addParts(accessory, body, Source.COMPONENT, bodyColor, parts);
		if (parts.isEmpty()) throw new GlbFormatException("avatar has no renderable parts");
		return new AvatarModel(appearance, List.copyOf(parts));
	}

	private GlbScene readScene(String path) throws IOException, GlbFormatException {
		try {
			return GlbScene.read(GlbFile.parse(resources.read(path)));
		} catch (GlbFormatException e) {
			throw new GlbFormatException(path + ": " + e.getMessage(), e);
		}
	}

	private void addParts(GlbScene component, GlbScene rig, Source source, int bodyColor, List<AvatarModel.Part> out) throws GlbFormatException {
		for (GlbScene.MeshNode node : component.meshNodes()) {
			Matrix4f world = worldInRig(node, component, rig);
			Matrix3f normalMatrix = world.normal(new Matrix3f());
			for (MorphMesh mesh : node.primitives()) {
				float[][] morphed = mesh.morphed(mesh.defaultWeights());
				float[] positions = transformPoints(morphed[0], world);
				float[] normals = transformNormals(morphed[1], normalMatrix);
				int argb = source == Source.BODY ? bodyColor : colorOf(mesh.material(), bodyColor);
				out.add(new AvatarModel.Part(node.name(), node.parentName(), positions, normals, mesh.indices(), argb));
			}
		}
	}

	/** World transform of a mesh node with its parent taken from the body rig, so all components share one rig. */
	private static Matrix4f worldInRig(GlbScene.MeshNode node, GlbScene component, GlbScene rig) throws GlbFormatException {
		if (node.parentName() == null) return node.world();
		Matrix4f bone = rig.nodeWorld().get(node.parentName());
		if (bone == null) throw new GlbFormatException("mesh '" + node.name() + "' hangs from '" + node.parentName() + "', which the body rig lacks");
		Matrix4f own = component.nodeWorld().get(node.parentName());
		if (own != null && !own.equals(bone, RIG_TOLERANCE))
			LOG.warn("Rig node '{}' differs between the body and component of '{}'; using the body rig", node.parentName(), node.name());
		return new Matrix4f(bone).mul(node.local());
	}

	private static int colorOf(MorphMesh.MaterialInfo material, int fallback) {
		float[] c = material.baseColorLinear();
		if (c == null) return fallback;
		return OPAQUE | toSrgbByte(c[0]) << 16 | toSrgbByte(c[1]) << 8 | toSrgbByte(c[2]);
	}

	/** glTF colour factors are linear; vertex colours in Minecraft's shaders are sRGB. */
	static int toSrgbByte(float linear) {
		float l = Math.max(0f, Math.min(1f, linear));
		double s = l <= 0.0031308 ? 12.92 * l : 1.055 * Math.pow(l, 1 / 2.4) - 0.055;
		return (int) Math.round(s * 255.0);
	}

	private static float[] transformPoints(float[] p, Matrix4f m) {
		float[] out = new float[p.length];
		Vector3f v = new Vector3f();
		for (int i = 0; i < p.length; i += 3) {
			m.transformPosition(v.set(p[i], p[i + 1], p[i + 2]));
			out[i] = v.x;
			out[i + 1] = v.y;
			out[i + 2] = v.z;
		}
		return out;
	}

	private static float[] transformNormals(float[] n, Matrix3f m) {
		float[] out = new float[n.length];
		Vector3f v = new Vector3f();
		for (int i = 0; i < n.length; i += 3) {
			m.transform(v.set(n[i], n[i + 1], n[i + 2])).normalize();
			out[i] = v.x;
			out[i + 1] = v.y;
			out[i + 2] = v.z;
		}
		return out;
	}
}
