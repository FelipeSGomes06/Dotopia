package dev.dotopia.avatar.asset;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Matrix4f;
import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The node hierarchy, meshes and animations of one avatar component GLB (body, face or accessory).
 * Every V1 component carries the full 14-node semantic rig; meshes are rigid children of named rig nodes.
 *
 * @param nodes      every node reachable from the scene, parents first, with its local rest transform
 * @param nodeWorld  rest world matrix (glTF space, Y-up, +Z front) of every named node
 * @param meshNodes  nodes that carry a mesh, in document order
 * @param animations clips in document order; clips using unsupported features are skipped with a warning
 */
public record GlbScene(List<Node> nodes, Map<String, Matrix4f> nodeWorld, List<MeshNode> meshNodes, List<AnimationClip> animations) {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");

	/** A scene node: parent index in {@link #nodes} (-1 for roots) and local rest TRS. */
	public record Node(String name, int parent, Vector3f translation, Quaternionf rotation, Vector3f scale, boolean hasMesh) {}

	/**
	 * A node with a mesh: its parent's name (the rig node it hangs from) and its transform relative to that parent.
	 *
	 * @param extras the node's glTF {@code extras} (gaze tables of the eye nodes, for instance); empty when absent
	 */
	public record MeshNode(String name, String parentName, Matrix4f local, Matrix4f world, List<MorphMesh> primitives, JsonObject extras) {}

	private static final int MODE_TRIANGLES = 4;
	private static final int MAX_DEPTH = 64;

	public static GlbScene read(GlbFile file) throws GlbFormatException {
		JsonObject json = file.json();
		JsonArray nodes = AccessorReader.arrayOrEmpty(json, "nodes");
		JsonArray meshes = AccessorReader.arrayOrEmpty(json, "meshes");
		AccessorReader accessors = new AccessorReader(file);

		int[] parent = new int[nodes.size()];
		Arrays.fill(parent, -1);
		for (int i = 0; i < nodes.size(); i++) {
			for (int child : childrenOf(nodes.get(i).getAsJsonObject())) {
				if (child < 0 || child >= nodes.size() || parent[child] != -1 || child == i) throw new GlbFormatException("invalid node hierarchy at node " + child);
				parent[child] = i;
			}
		}

		// Depth-first from the scene roots: parents always precede children in the output order.
		List<Integer> order = new ArrayList<>();
		Matrix4f[] world = new Matrix4f[nodes.size()];
		for (int root : sceneRoots(json, nodes.size())) visit(nodes, root, new Matrix4f(), world, order, 0);

		int[] newIndex = new int[nodes.size()];
		Arrays.fill(newIndex, -1);
		List<Node> sceneNodes = new ArrayList<>();
		Map<String, Matrix4f> named = new LinkedHashMap<>();
		List<MeshNode> meshNodes = new ArrayList<>();
		for (int i : order) {
			JsonObject node = nodes.get(i).getAsJsonObject();
			String name = nameOf(nodes, i);
			Matrix4f local = localMatrix(node);
			newIndex[i] = sceneNodes.size();
			sceneNodes.add(new Node(name, parent[i] < 0 ? -1 : newIndex[parent[i]], local.getTranslation(new Vector3f()),
					local.getUnnormalizedRotation(new Quaternionf()).normalize(), local.getScale(new Vector3f()), node.has("mesh")));
			named.putIfAbsent(name, new Matrix4f(world[i]));
			if (!node.has("mesh")) continue;
			if (node.has("skin")) throw new GlbFormatException("skinned mesh node '" + name + "' is not supported (V1 avatars are rigid)");
			int meshIndex = node.get("mesh").getAsInt();
			if (meshIndex < 0 || meshIndex >= meshes.size()) throw new GlbFormatException("node '" + name + "' references missing mesh " + meshIndex);
			JsonObject mesh = meshes.get(meshIndex).getAsJsonObject();
			float[] weights = weightsOf(node.has("weights") ? node : mesh);
			String parentName = parent[i] < 0 ? null : nameOf(nodes, parent[i]);
			JsonObject extras = node.has("extras") && node.get("extras").isJsonObject() ? node.getAsJsonObject("extras") : new JsonObject();
			meshNodes.add(new MeshNode(name, parentName, local, new Matrix4f(world[i]), readPrimitives(json, mesh, weights, accessors, name), extras));
		}
		List<AnimationClip> animations = readAnimations(json, nodes, accessors);
		return new GlbScene(List.copyOf(sceneNodes), Collections.unmodifiableMap(named), List.copyOf(meshNodes), animations);
	}

	private static void visit(JsonArray nodes, int index, Matrix4f parentWorld, Matrix4f[] world, List<Integer> order, int depth) throws GlbFormatException {
		if (depth > MAX_DEPTH) throw new GlbFormatException("node hierarchy too deep or cyclic");
		if (world[index] != null) throw new GlbFormatException("node " + index + " is reachable twice");
		JsonObject node = nodes.get(index).getAsJsonObject();
		world[index] = new Matrix4f(parentWorld).mul(localMatrix(node));
		order.add(index);
		for (int child : childrenOf(node)) visit(nodes, child, world[index], world, order, depth + 1);
	}

	private static List<MorphMesh> readPrimitives(JsonObject json, JsonObject mesh, float[] weights, AccessorReader accessors, String nodeName) throws GlbFormatException {
		List<String> targetNames = targetNamesOf(mesh);
		List<MorphMesh> out = new ArrayList<>();
		for (JsonElement el : mesh.getAsJsonArray("primitives")) {
			JsonObject prim = el.getAsJsonObject();
			int mode = prim.has("mode") ? prim.get("mode").getAsInt() : MODE_TRIANGLES;
			if (mode != MODE_TRIANGLES) throw new GlbFormatException("primitive mode " + mode + " in '" + nodeName + "' is not supported (triangles only)");
			JsonObject attributes = prim.getAsJsonObject("attributes");
			if (attributes.has("JOINTS_0") || attributes.has("WEIGHTS_0")) throw new GlbFormatException("skinning attributes in '" + nodeName + "' are not supported");
			if (!attributes.has("POSITION") || !attributes.has("NORMAL")) throw new GlbFormatException("primitive in '" + nodeName + "' lacks POSITION or NORMAL");
			float[] positions = accessors.readFloats(attributes.get("POSITION").getAsInt(), 3);
			float[] normals = accessors.readFloats(attributes.get("NORMAL").getAsInt(), 3);
			if (normals.length != positions.length) throw new GlbFormatException("POSITION and NORMAL counts differ in '" + nodeName + "'");
			int vertexCount = positions.length / 3;
			float[] uvs = attributes.has("TEXCOORD_0") ? accessors.readFloats(attributes.get("TEXCOORD_0").getAsInt(), 2) : new float[0];
			if (uvs.length != 0 && uvs.length != vertexCount * 2) throw new GlbFormatException("TEXCOORD_0 count differs from POSITION in '" + nodeName + "'");
			int[] indices = prim.has("indices") ? accessors.readIndices(prim.get("indices").getAsInt()) : sequence(vertexCount);
			if (indices.length % 3 != 0) throw new GlbFormatException("index count is not a multiple of 3 in '" + nodeName + "'");
			for (int idx : indices) if (idx >= vertexCount) throw new GlbFormatException("index " + idx + " out of range in '" + nodeName + "'");

			List<MorphMesh.MorphTarget> targets = new ArrayList<>();
			JsonArray targetArray = AccessorReader.arrayOrEmpty(prim, "targets");
			for (int t = 0; t < targetArray.size(); t++) {
				JsonObject target = targetArray.get(t).getAsJsonObject();
				float[] dp = target.has("POSITION") ? accessors.readFloats(target.get("POSITION").getAsInt(), 3) : new float[positions.length];
				float[] dn = target.has("NORMAL") ? accessors.readFloats(target.get("NORMAL").getAsInt(), 3) : new float[0];
				if (dp.length != positions.length) throw new GlbFormatException("morph target " + t + " size mismatch in '" + nodeName + "'");
				String name = t < targetNames.size() ? targetNames.get(t) : "target_" + t;
				targets.add(new MorphMesh.MorphTarget(name, dp, dn));
			}
			float[] defaults = new float[targets.size()];
			System.arraycopy(weights, 0, defaults, 0, Math.min(weights.length, defaults.length));
			out.add(new MorphMesh(positions, normals, uvs, indices, targets, defaults, materialOf(json, prim)));
		}
		return out;
	}

	private static MorphMesh.MaterialInfo materialOf(JsonObject json, JsonObject prim) {
		if (!prim.has("material")) return MorphMesh.MaterialInfo.unnamed();
		JsonObject material = AccessorReader.arrayOrEmpty(json, "materials").get(prim.get("material").getAsInt()).getAsJsonObject();
		String name = material.has("name") ? material.get("name").getAsString() : "material";
		float[] baseColor = null;
		JsonObject pbr = material.getAsJsonObject("pbrMetallicRoughness");
		if (pbr != null && pbr.has("baseColorFactor")) {
			JsonArray f = pbr.getAsJsonArray("baseColorFactor");
			baseColor = new float[] {f.get(0).getAsFloat(), f.get(1).getAsFloat(), f.get(2).getAsFloat(), f.get(3).getAsFloat()};
		}
		JsonObject extras = material.has("extras") && material.get("extras").isJsonObject() ? material.getAsJsonObject("extras") : new JsonObject();
		String shader = extras.has("dotopia_runtime_shader") ? extras.get("dotopia_runtime_shader").getAsString() : null;
		Float spec = extras.has("dotopia_runtime_spec_level") ? extras.get("dotopia_runtime_spec_level").getAsFloat() : null;
		List<String> textures = new ArrayList<>();
		for (JsonElement t : AccessorReader.arrayOrEmpty(extras, "dotopia_runtime_textures")) textures.add(t.getAsString());
		return new MorphMesh.MaterialInfo(name, baseColor, shader, textures, spec);
	}

	private static List<AnimationClip> readAnimations(JsonObject json, JsonArray nodes, AccessorReader accessors) throws GlbFormatException {
		List<AnimationClip> clips = new ArrayList<>();
		for (JsonElement el : AccessorReader.arrayOrEmpty(json, "animations")) {
			JsonObject animation = el.getAsJsonObject();
			String clipName = animation.has("name") ? animation.get("name").getAsString() : "animation_" + clips.size();
			try {
				clips.add(readAnimation(clipName, animation, nodes, accessors));
			} catch (UnsupportedClipException e) {
				LOG.warn("Animation '{}' skipped: {}", clipName, e.getMessage());
			}
		}
		return List.copyOf(clips);
	}

	private static AnimationClip readAnimation(String clipName, JsonObject animation, JsonArray nodes, AccessorReader accessors) throws GlbFormatException, UnsupportedClipException {
		JsonArray samplers = AccessorReader.arrayOrEmpty(animation, "samplers");
		List<AnimationClip.Track> tracks = new ArrayList<>();
		float duration = 0f;
		for (JsonElement ch : AccessorReader.arrayOrEmpty(animation, "channels")) {
			JsonObject channel = ch.getAsJsonObject();
			JsonObject target = channel.getAsJsonObject("target");
			if (target == null || !target.has("node")) continue; // glTF allows targets resolved by extensions only
			int node = target.get("node").getAsInt();
			if (node < 0 || node >= nodes.size()) throw new GlbFormatException("animation '" + clipName + "' targets missing node " + node);
			AnimationClip.Property property = switch (target.get("path").getAsString()) {
				case "translation" -> AnimationClip.Property.TRANSLATION;
				case "rotation" -> AnimationClip.Property.ROTATION;
				case "scale" -> AnimationClip.Property.SCALE;
				case "weights" -> AnimationClip.Property.WEIGHTS;
				default -> throw new UnsupportedClipException("path " + target.get("path").getAsString());
			};
			int samplerIndex = channel.get("sampler").getAsInt();
			if (samplerIndex < 0 || samplerIndex >= samplers.size()) throw new GlbFormatException("animation '" + clipName + "' references missing sampler " + samplerIndex);
			JsonObject sampler = samplers.get(samplerIndex).getAsJsonObject();
			AnimationClip.Interpolation interpolation = switch (sampler.has("interpolation") ? sampler.get("interpolation").getAsString() : "LINEAR") {
				case "LINEAR" -> AnimationClip.Interpolation.LINEAR;
				case "STEP" -> AnimationClip.Interpolation.STEP;
				default -> throw new UnsupportedClipException("interpolation " + sampler.get("interpolation").getAsString());
			};
			float[] times = accessors.readFloats(sampler.get("input").getAsInt(), 1);
			int components = switch (property) {
				case TRANSLATION, SCALE -> 3;
				case ROTATION -> 4;
				case WEIGHTS -> 1;
			};
			float[] values = accessors.readFloats(sampler.get("output").getAsInt(), components);
			if (times.length == 0 || values.length % times.length != 0) throw new GlbFormatException("animation '" + clipName + "' has mismatched key counts");
			int width = values.length / times.length;
			try {
				tracks.add(new AnimationClip.Track(nameOf(nodes, node), property, interpolation, times, values, width));
			} catch (IllegalArgumentException e) {
				throw new GlbFormatException("animation '" + clipName + "': " + e.getMessage(), e);
			}
			duration = Math.max(duration, times[times.length - 1]);
		}
		return new AnimationClip(clipName, duration, tracks);
	}

	/** A clip uses a glTF feature the runtime does not implement; the clip is skipped, the model still loads. */
	private static final class UnsupportedClipException extends Exception {
		UnsupportedClipException(String message) {
			super(message);
		}
	}

	static Matrix4f localMatrix(JsonObject node) {
		if (node.has("matrix")) {
			JsonArray m = node.getAsJsonArray("matrix");
			float[] v = new float[16];
			for (int i = 0; i < 16; i++) v[i] = m.get(i).getAsFloat(); // glTF matrices are column-major, like JOML
			return new Matrix4f().set(v);
		}
		float[] t = floats(node, "translation", 0f, 0f, 0f);
		float[] r = floats(node, "rotation", 0f, 0f, 0f, 1f);
		float[] s = floats(node, "scale", 1f, 1f, 1f);
		return new Matrix4f().translationRotateScale(t[0], t[1], t[2], r[0], r[1], r[2], r[3], s[0], s[1], s[2]);
	}

	private static float[] floats(JsonObject node, String key, float... defaults) {
		if (!node.has(key)) return defaults;
		JsonArray a = node.getAsJsonArray(key);
		float[] v = new float[defaults.length];
		for (int i = 0; i < v.length; i++) v[i] = a.get(i).getAsFloat();
		return v;
	}

	private static int[] childrenOf(JsonObject node) {
		JsonArray c = AccessorReader.arrayOrEmpty(node, "children");
		int[] out = new int[c.size()];
		for (int i = 0; i < out.length; i++) out[i] = c.get(i).getAsInt();
		return out;
	}

	private static int[] sceneRoots(JsonObject json, int nodeCount) throws GlbFormatException {
		JsonArray scenes = AccessorReader.arrayOrEmpty(json, "scenes");
		if (scenes.isEmpty()) throw new GlbFormatException("GLB has no scene");
		int sceneIndex = json.has("scene") ? json.get("scene").getAsInt() : 0;
		if (sceneIndex < 0 || sceneIndex >= scenes.size()) throw new GlbFormatException("GLB default scene " + sceneIndex + " does not exist");
		JsonArray roots = AccessorReader.arrayOrEmpty(scenes.get(sceneIndex).getAsJsonObject(), "nodes");
		int[] out = new int[roots.size()];
		for (int i = 0; i < out.length; i++) {
			out[i] = roots.get(i).getAsInt();
			if (out[i] < 0 || out[i] >= nodeCount) throw new GlbFormatException("scene references missing node " + out[i]);
		}
		return out;
	}

	private static String nameOf(JsonArray nodes, int index) {
		JsonObject n = nodes.get(index).getAsJsonObject();
		return n.has("name") ? n.get("name").getAsString() : "node_" + index;
	}

	private static float[] weightsOf(JsonObject owner) {
		JsonArray w = AccessorReader.arrayOrEmpty(owner, "weights");
		float[] out = new float[w.size()];
		for (int i = 0; i < out.length; i++) out[i] = w.get(i).getAsFloat();
		return out;
	}

	private static List<String> targetNamesOf(JsonObject mesh) {
		JsonObject extras = mesh.getAsJsonObject("extras");
		if (extras == null || !extras.has("targetNames")) return List.of();
		List<String> out = new ArrayList<>();
		for (JsonElement name : extras.getAsJsonArray("targetNames")) out.add(name.getAsString());
		return out;
	}

	private static int[] sequence(int n) {
		int[] out = new int[n];
		for (int i = 0; i < n; i++) out[i] = i;
		return out;
	}
}
