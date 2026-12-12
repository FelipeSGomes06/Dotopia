package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarMaterial;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.AvatarRig;
import dev.dotopia.avatar.model.FuzzyParameters;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Matrix4f;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.OptionalInt;

/**
 * Composes an avatar from the separate canonical V1 components (handoff 19.4): the body GLB provides the rig,
 * the face and the optional accessory hang from rig nodes of the same name. Accessories are already fitted
 * to their body inside the GLB, so no extra offset is applied.
 *
 * <p>Parts stay in their own node space and keep their rig node, so the animation layer can move rig nodes and
 * drive morph weights. Runs off the render thread (file I/O and parsing).
 */
public final class AvatarModelLoader {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	/** Rig nodes of a component may differ from the body rig by float noise only. */
	private static final float RIG_TOLERANCE = 1e-4f;

	private final AvatarResources resources;
	private final AvatarCatalog catalog;

	public AvatarModelLoader(AvatarResources resources, AvatarCatalog catalog) {
		this.resources = resources;
		this.catalog = catalog;
	}

	public AvatarModel load(AvatarAppearance appearance) throws IOException, GlbFormatException {
		FuzzyParameters fuzzy = AvatarMaterialResolver.loadFuzzyParameters(resources);
		AvatarMaterialResolver materials = new AvatarMaterialResolver(fuzzy);
		GlbScene body = readScene(AvatarAssetPaths.body(appearance));
		GlbScene face = readScene(AvatarAssetPaths.face(appearance));
		Optional<String> accessoryPath = AvatarAssetPaths.accessory(appearance);
		GlbScene accessory = accessoryPath.isPresent() ? readScene(accessoryPath.get()) : null;

		AvatarRig rig = rigOf(body);
		AvatarMaterial bodyMaterial = materials.body(appearance.material(), catalog.colorSrgb(appearance.color()));
		List<AvatarModel.Part> parts = new ArrayList<>();
		addParts(body, body, rig, part -> bodyMaterial, parts);
		addParts(face, body, rig, materials::componentOrFallback, parts);
		if (accessory != null) addParts(accessory, body, rig, materials::componentOrFallback, parts);
		if (parts.isEmpty()) throw new GlbFormatException("avatar has no renderable parts");

		// Body clips first (idle), then the face's (blink, relax_in, relax_out): a name is taken from the first owner.
		Map<String, AnimationClip> clips = new LinkedHashMap<>();
		for (GlbScene scene : accessory == null ? List.of(body, face) : List.of(body, face, accessory))
			for (AnimationClip clip : scene.animations()) clips.putIfAbsent(clip.name(), clip);
		return new AvatarModel(appearance, rig, parts, clips, fuzzy);
	}

	private GlbScene readScene(String path) throws IOException, GlbFormatException {
		try {
			return GlbScene.read(GlbFile.parse(resources.read(path)));
		} catch (GlbFormatException e) {
			throw new GlbFormatException(path + ": " + e.getMessage(), e);
		}
	}

	/** The body's non-mesh nodes, parents first (the scene order already guarantees it). */
	static AvatarRig rigOf(GlbScene body) throws GlbFormatException {
		List<GlbScene.Node> sceneNodes = body.nodes();
		int[] rigIndex = new int[sceneNodes.size()];
		List<AvatarRig.Node> nodes = new ArrayList<>();
		for (int i = 0; i < sceneNodes.size(); i++) {
			GlbScene.Node n = sceneNodes.get(i);
			rigIndex[i] = -1;
			if (n.hasMesh()) continue;
			int parent = n.parent() < 0 ? -1 : rigIndex[n.parent()];
			if (n.parent() >= 0 && parent < 0) throw new GlbFormatException("rig node '" + n.name() + "' hangs from a mesh node");
			rigIndex[i] = nodes.size();
			nodes.add(new AvatarRig.Node(n.name(), parent, n.translation(), n.rotation(), n.scale()));
		}
		try {
			return new AvatarRig(nodes);
		} catch (IllegalArgumentException e) {
			throw new GlbFormatException("body rig: " + e.getMessage(), e);
		}
	}

	private interface MaterialChoice {
		AvatarMaterial of(MorphMesh mesh);
	}

	private void addParts(GlbScene component, GlbScene body, AvatarRig rig, MaterialChoice materials, List<AvatarModel.Part> out) throws GlbFormatException {
		for (GlbScene.MeshNode node : component.meshNodes()) {
			if (node.parentName() == null) throw new GlbFormatException("mesh '" + node.name() + "' is not attached to a rig node");
			OptionalInt bone = rig.indexOf(node.parentName());
			if (bone.isEmpty()) throw new GlbFormatException("mesh '" + node.name() + "' hangs from '" + node.parentName() + "', which the body rig lacks");
			Matrix4f own = component.nodeWorld().get(node.parentName());
			Matrix4f shared = body.nodeWorld().get(node.parentName());
			if (own != null && shared != null && !own.equals(shared, RIG_TOLERANCE))
				LOG.warn("Rig node '{}' differs between the body and component of '{}'; using the body rig", node.parentName(), node.name());
			float[] local = node.local().get(new float[16]);
			for (MorphMesh mesh : node.primitives()) out.add(new AvatarModel.Part(node.name(), bone.getAsInt(), local, mesh, materials.of(mesh)));
		}
	}
}
