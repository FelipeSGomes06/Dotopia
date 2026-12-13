package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarMaterial;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.AvatarRig;
import dev.dotopia.avatar.model.FuzzyParameters;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Quaternionf;
import org.joml.Vector3fc;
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
 * <p>A component may carry its own rest pose for the nodes it uses: the Dot face places {@code eye_left} and
 * {@code eye_right} wider than the Oval eyes stored in the body GLB. A component's rest pose wins for a node only
 * when that component is the only one with parts at or below the node; anything shared keeps the body's pose.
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

		List<GlbScene> components = accessory == null ? List.of(face) : List.of(face, accessory);
		AvatarRig rig = withComponentRestPoses(rigOf(body), body, components);
		AvatarMaterial bodyMaterial = materials.body(appearance.material(), catalog.colorSrgb(appearance.color()));
		List<AvatarModel.Part> parts = new ArrayList<>();
		addParts(body, rig, part -> bodyMaterial, parts);
		addParts(face, rig, materials::componentOrFallback, parts);
		if (accessory != null) addParts(accessory, rig, materials::componentOrFallback, parts);
		if (parts.isEmpty()) throw new GlbFormatException("avatar has no renderable parts");

		// Body clips first (idle), then the face's (blink, relax_in, relax_out): a name is taken from the first owner.
		Map<String, AnimationClip> clips = new LinkedHashMap<>();
		for (GlbScene scene : accessory == null ? List.of(body, face) : List.of(body, face, accessory))
			for (AnimationClip clip : scene.animations()) clips.putIfAbsent(clip.name(), withoutRestPoseTracks(clip, scene));
		return new AvatarModel(appearance, rig, parts, clips, fuzzy, FaceGazeLoader.load(resources, appearance, face, rig, parts));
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

	/**
	 * Applies each component's own rest pose to the rig nodes only that component uses (see the class comment).
	 * Scene 0 is the body; a node's users are the scenes with parts attached at that node or below it.
	 */
	static AvatarRig withComponentRestPoses(AvatarRig rig, GlbScene body, List<GlbScene> components) {
		List<GlbScene> scenes = new ArrayList<>();
		scenes.add(body);
		scenes.addAll(components);
		int[] users = new int[rig.size()];
		for (int s = 0; s < scenes.size(); s++)
			for (GlbScene.MeshNode mesh : scenes.get(s).meshNodes()) {
				OptionalInt at = mesh.parentName() == null ? OptionalInt.empty() : rig.indexOf(mesh.parentName());
				for (int i = at.orElse(-1); i >= 0; i = rig.node(i).parent()) users[i] |= 1 << s;
			}
		List<AvatarRig.Node> nodes = new ArrayList<>();
		for (int i = 0; i < rig.size(); i++) nodes.add(rig.node(i));
		for (int s = 1; s < scenes.size(); s++)
			for (GlbScene.Node own : scenes.get(s).nodes()) {
				if (own.hasMesh()) continue;
				OptionalInt at = rig.indexOf(own.name());
				if (at.isEmpty()) continue;
				AvatarRig.Node shared = rig.node(at.getAsInt());
				if (sameRestPose(shared, own) || (users[at.getAsInt()] & 1 << s) == 0) continue; // unused copy: irrelevant
				if (users[at.getAsInt()] != 1 << s) {
					LOG.warn("Rig node '{}' differs in a component but is shared with other parts; using the body rig", own.name());
					continue;
				}
				nodes.set(at.getAsInt(), new AvatarRig.Node(shared.name(), shared.parent(), own.translation(), own.rotation(), own.scale()));
			}
		return new AvatarRig(nodes);
	}

	/**
	 * Drops node tracks whose every key equals the rest pose of their own file. The V1 exports key every rig node in
	 * every clip; such a track does nothing in its source file but, applied to a composed avatar, would put back
	 * that file's copy of a node (the body's {@code idle} holds the Oval eye placement, for instance).
	 */
	static AnimationClip withoutRestPoseTracks(AnimationClip clip, GlbScene source) {
		Map<String, GlbScene.Node> nodes = new LinkedHashMap<>();
		for (GlbScene.Node n : source.nodes()) nodes.putIfAbsent(n.name(), n);
		List<AnimationClip.Track> kept = new ArrayList<>();
		for (AnimationClip.Track track : clip.tracks()) {
			GlbScene.Node rest = nodes.get(track.target());
			if (rest == null || track.property() == AnimationClip.Property.WEIGHTS || !onlyRestKeys(track, rest)) kept.add(track);
		}
		return kept.size() == clip.tracks().size() ? clip : new AnimationClip(clip.name(), clip.duration(), kept);
	}

	private static boolean onlyRestKeys(AnimationClip.Track track, GlbScene.Node rest) {
		float[] v = track.values();
		for (int k = 0; k < v.length; k += track.width()) {
			boolean same = switch (track.property()) {
				case TRANSLATION -> near(rest.translation(), v, k);
				case SCALE -> near(rest.scale(), v, k);
				case ROTATION -> rest.rotation().equals(new Quaternionf(v[k], v[k + 1], v[k + 2], v[k + 3]), RIG_TOLERANCE)
						|| rest.rotation().equals(new Quaternionf(-v[k], -v[k + 1], -v[k + 2], -v[k + 3]), RIG_TOLERANCE);
				case WEIGHTS -> false;
			};
			if (!same) return false;
		}
		return true;
	}

	private static boolean near(Vector3fc rest, float[] v, int k) {
		return Math.abs(rest.x() - v[k]) <= RIG_TOLERANCE && Math.abs(rest.y() - v[k + 1]) <= RIG_TOLERANCE && Math.abs(rest.z() - v[k + 2]) <= RIG_TOLERANCE;
	}

	private static boolean sameRestPose(AvatarRig.Node a, GlbScene.Node b) {
		return a.translation().equals(b.translation(), RIG_TOLERANCE) && a.rotation().equals(b.rotation(), RIG_TOLERANCE)
				&& a.scale().equals(b.scale(), RIG_TOLERANCE);
	}

	private interface MaterialChoice {
		AvatarMaterial of(MorphMesh mesh);
	}

	private static void addParts(GlbScene component, AvatarRig rig, MaterialChoice materials, List<AvatarModel.Part> out) throws GlbFormatException {
		for (GlbScene.MeshNode node : component.meshNodes()) {
			if (node.parentName() == null) throw new GlbFormatException("mesh '" + node.name() + "' is not attached to a rig node");
			OptionalInt bone = rig.indexOf(node.parentName());
			if (bone.isEmpty()) throw new GlbFormatException("mesh '" + node.name() + "' hangs from '" + node.parentName() + "', which the body rig lacks");
			float[] local = node.local().get(new float[16]);
			for (MorphMesh mesh : node.primitives()) out.add(new AvatarModel.Part(node.name(), bone.getAsInt(), local, mesh, materials.of(mesh)));
		}
	}
}
