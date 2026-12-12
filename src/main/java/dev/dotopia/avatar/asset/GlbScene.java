package dev.dotopia.avatar.asset;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Matrix4f;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * The node hierarchy and meshes of one avatar component GLB (body, face or accessory), at rest pose.
 * Every V1 component carries the full 14-node semantic rig; meshes are rigid children of named rig nodes.
 *
 * @param nodeWorld world matrix (glTF space, Y-up, +Z front) of every named node reachable from the scene
 * @param meshNodes nodes that carry a mesh, in document order
 */
public record GlbScene(Map<String, Matrix4f> nodeWorld, List<MeshNode> meshNodes) {

	/** A node with a mesh: its parent's name (the rig node it hangs from) and its transform relative to that parent. */
	public record MeshNode(String name, String parentName, Matrix4f local, Matrix4f world, List<MorphMesh> primitives) {}

	private static final int MODE_TRIANGLES = 4;

	public static GlbScene read(GlbFile file) throws GlbFormatException {
		JsonObject json = file.json();
		JsonArray nodes = AccessorReader.arrayOrEmpty(json, "nodes");
		JsonArray meshes = AccessorReader.arrayOrEmpty(json, "meshes");
		AccessorReader accessors = new AccessorReader(file);

		int[] parent = new int[nodes.size()];
		Arrays.fill(parent, -1);
		for (int i = 0; i < nodes.size(); i++) {
			for (int child : childrenOf(nodes.get(i).getAsJsonObject())) {
				if (child < 0 || child >= nodes.size() || parent[child] != -1) throw new GlbFormatException("invalid node hierarchy at node " + child);
				parent[child] = i;
			}
		}

		Matrix4f[] world = new Matrix4f[nodes.size()];
		for (int root : sceneRoots(json, nodes.size())) computeWorld(nodes, root, new Matrix4f(), world, 0);

		Map<String, Matrix4f> named = new LinkedHashMap<>();
		List<MeshNode> meshNodes = new ArrayList<>();
		for (int i = 0; i < nodes.size(); i++) {
			if (world[i] == null) continue; // not part of the rendered scene
			JsonObject node = nodes.get(i).getAsJsonObject();
			String name = node.has("name") ? node.get("name").getAsString() : "node_" + i;
			named.putIfAbsent(name, new Matrix4f(world[i]));
			if (!node.has("mesh")) continue;
			if (node.has("skin")) throw new GlbFormatException("skinned mesh node '" + name + "' is not supported (V1 avatars are rigid)");
			int meshIndex = node.get("mesh").getAsInt();
			if (meshIndex < 0 || meshIndex >= meshes.size()) throw new GlbFormatException("node '" + name + "' references missing mesh " + meshIndex);
			JsonObject mesh = meshes.get(meshIndex).getAsJsonObject();
			float[] weights = weightsOf(node.has("weights") ? node : mesh);
			String parentName = parent[i] < 0 ? null : nameOf(nodes, parent[i]);
			meshNodes.add(new MeshNode(name, parentName, localMatrix(node), new Matrix4f(world[i]),
					readPrimitives(json, mesh, weights, accessors, name)));
		}
		return new GlbScene(Collections.unmodifiableMap(named), List.copyOf(meshNodes));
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
			out.add(new MorphMesh(positions, normals, indices, List.copyOf(targets), defaults, materialOf(json, prim)));
		}
		return out;
	}

	private static MorphMesh.MaterialInfo materialOf(JsonObject json, JsonObject prim) {
		if (!prim.has("material")) return new MorphMesh.MaterialInfo("default", null);
		JsonObject material = AccessorReader.arrayOrEmpty(json, "materials").get(prim.get("material").getAsInt()).getAsJsonObject();
		String name = material.has("name") ? material.get("name").getAsString() : "material";
		JsonObject pbr = material.getAsJsonObject("pbrMetallicRoughness");
		if (pbr == null || !pbr.has("baseColorFactor")) return new MorphMesh.MaterialInfo(name, null);
		JsonArray f = pbr.getAsJsonArray("baseColorFactor");
		return new MorphMesh.MaterialInfo(name, new float[] {f.get(0).getAsFloat(), f.get(1).getAsFloat(), f.get(2).getAsFloat(), f.get(3).getAsFloat()});
	}

	private static void computeWorld(JsonArray nodes, int index, Matrix4f parentWorld, Matrix4f[] world, int depth) throws GlbFormatException {
		if (depth > 64) throw new GlbFormatException("node hierarchy too deep or cyclic");
		JsonObject node = nodes.get(index).getAsJsonObject();
		world[index] = new Matrix4f(parentWorld).mul(localMatrix(node));
		for (int child : childrenOf(node)) computeWorld(nodes, child, world[index], world, depth + 1);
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
