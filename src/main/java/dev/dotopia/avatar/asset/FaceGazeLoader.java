package dev.dotopia.avatar.asset;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.AvatarRig;
import dev.dotopia.avatar.model.FaceGaze;
import dev.dotopia.avatar.model.GazeGrid;
import dev.dotopia.avatar.model.GazeTable;
import dev.dotopia.avatar.model.MorphMesh;
import org.joml.Matrix4f;
import org.joml.Vector3f;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.OptionalInt;

/**
 * Reads the gaze data of a composed face: the per-eye rigid tables and corrective weights stored in the extras of
 * the face GLB's eye and stroke nodes, and the limits of the body × eye-style combination from
 * {@code contracts/face_fitting.v1.json} (handoff 18.1: never the body's limits alone).
 *
 * <p>Anything missing or malformed disables gaze for that avatar with a warning; the eyes then stay at rest, as in
 * Integration 02. Nothing here is guessed: no table means no gaze.
 */
final class FaceGazeLoader {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	static final String FACE_FITTING = "contracts/face_fitting.v1.json";
	private static final String[] SIDES = {"left", "right"};
	/** The table is expressed in the body bone's space; the nodes between body and the eye nodes may only translate. */
	private static final float IDENTITY_TOLERANCE = 1e-5f;

	private FaceGazeLoader() {}

	static FaceGaze load(AvatarResources resources, AvatarAppearance appearance, GlbScene face, AvatarRig rig, List<AvatarModel.Part> parts) {
		try {
			return build(readLimits(resources, appearance), face, rig, parts);
		} catch (RuntimeException | IOException e) {
			LOG.warn("Avatar: olhar desativado para {} ({})", appearance, e.getMessage());
			return FaceGaze.NONE;
		}
	}

	/** Yaw and pitch limits in degrees, or null when the contract gives none (the table range then applies). */
	static float[] readLimits(AvatarResources resources, AvatarAppearance a) throws IOException {
		JsonObject root = JsonParser.parseString(new String(resources.read(FACE_FITTING), StandardCharsets.UTF_8)).getAsJsonObject();
		JsonObject bodies = root.getAsJsonObject("bodies");
		JsonObject body = bodies == null ? null : bodies.getAsJsonObject(a.body());
		JsonObject eyes = body == null ? null : body.getAsJsonObject(a.eyes());
		if (eyes == null) throw new IllegalArgumentException("face_fitting has no entry for " + a.body() + " x " + a.eyes());
		JsonElement limits = eyes.get("limits_deg");
		if (limits == null || limits.isJsonNull()) return null;
		JsonArray l = limits.getAsJsonArray();
		return new float[] {l.get(0).getAsFloat(), l.get(1).getAsFloat()};
	}

	static FaceGaze build(float[] limits, GlbScene face, AvatarRig rig, List<AvatarModel.Part> parts) {
		List<FaceGaze.Eye> eyes = new ArrayList<>();
		List<FaceGaze.CorrectivePart> correctives = new ArrayList<>();
		GazeGrid shared = null;
		for (String side : SIDES) {
			OptionalInt eyeNode = rig.indexOf("eye_" + side);
			if (eyeNode.isEmpty()) throw new IllegalArgumentException("rig lacks eye_" + side);
			Vector3f offset = translationUpToBody(rig, eyeNode.getAsInt());
			GazeTable table = null;
			for (GlbScene.MeshNode node : face.meshNodes()) {
				if (!("eye_" + side).equals(node.parentName())) continue;
				JsonObject extras = node.extras();
				if (extras.has("gaze_table_gltf")) {
					if (table != null) throw new IllegalArgumentException("two gaze tables under eye_" + side);
					table = parseTable(embedded(extras, "gaze_table_gltf"));
				}
				if (extras.has("gaze_corrective")) {
					JsonObject corr = embedded(extras, "gaze_corrective");
					for (int p = 0; p < parts.size(); p++)
						if (parts.get(p).name().equals(node.name())) correctives.add(corrective(p, parts.get(p).mesh(), corr));
				}
			}
			if (table == null) throw new IllegalArgumentException("no gaze table under eye_" + side);
			if (shared == null) shared = table.grid();
			else if (!shared.sameAs(table.grid())) throw new IllegalArgumentException("left and right gaze grids differ");
			eyes.add(new FaceGaze.Eye(eyeNode.getAsInt(), table, offset.x, offset.y, offset.z));
		}
		float maxYaw = Math.min(-shared.minYaw(), shared.maxYaw());
		float maxPitch = Math.min(-shared.minPitch(), shared.maxPitch());
		if (limits != null) {
			maxYaw = Math.min(maxYaw, Math.abs(limits[0]));
			maxPitch = Math.min(maxPitch, Math.abs(limits[1]));
		}
		return new FaceGaze(maxYaw, maxPitch, eyes, correctives);
	}

	/** The V1 exports store these extras as JSON text; accept an inline object as well. */
	private static JsonObject embedded(JsonObject extras, String key) {
		JsonElement e = extras.get(key);
		return e.isJsonPrimitive() ? JsonParser.parseString(e.getAsString()).getAsJsonObject() : e.getAsJsonObject();
	}

	static GazeTable parseTable(JsonObject t) {
		GazeGrid grid = grid(t);
		JsonArray rows = t.getAsJsonArray("transform_t_xyz_q_xyzw");
		float[] values = new float[grid.yawCount() * grid.pitchCount() * 7];
		fill(rows, grid, 7, values, "transform_t_xyz_q_xyzw");
		return new GazeTable(grid, values);
	}

	private static FaceGaze.CorrectivePart corrective(int partIndex, MorphMesh mesh, JsonObject c) {
		GazeGrid grid = grid(c);
		int k = c.getAsJsonArray("morphs").size();
		float[] weights = new float[grid.yawCount() * grid.pitchCount() * k];
		fill(c.getAsJsonArray("weights"), grid, k, weights, "weights");
		return new FaceGaze.CorrectivePart(partIndex, grid, weights, indices(mesh, c, "morphs", k), indices(mesh, c, "morphs_closed", k),
				indices(mesh, c, "morphs_half", k), target(mesh, "blink"), target(mesh, "relax_line"), target(mesh, "relax_vanish"), target(mesh, "relax_mid"));
	}

	private static GazeGrid grid(JsonObject o) {
		return new GazeGrid(floats(o.getAsJsonArray("yaw_deg")), floats(o.getAsJsonArray("pitch_deg")));
	}

	private static void fill(JsonArray rows, GazeGrid grid, int width, float[] out, String what) {
		if (rows.size() != grid.yawCount()) throw new IllegalArgumentException(what + ": " + rows.size() + " yaw rows, grid has " + grid.yawCount());
		int o = 0;
		for (JsonElement row : rows) {
			JsonArray cells = row.getAsJsonArray();
			if (cells.size() != grid.pitchCount()) throw new IllegalArgumentException(what + ": wrong pitch count");
			for (JsonElement cell : cells) {
				JsonArray v = cell.getAsJsonArray();
				if (v.size() != width) throw new IllegalArgumentException(what + ": expected " + width + " values per node");
				for (JsonElement x : v) out[o++] = x.getAsFloat();
			}
		}
	}

	/** Morph indices of a list (absent list or missing morph = -1: the morph is skipped). */
	private static int[] indices(MorphMesh mesh, JsonObject c, String key, int k) {
		int[] out = new int[k];
		java.util.Arrays.fill(out, -1);
		JsonArray names = c.has(key) ? c.getAsJsonArray(key) : null;
		if (names == null) return out;
		for (int i = 0; i < Math.min(k, names.size()); i++) out[i] = target(mesh, names.get(i).getAsString());
		return out;
	}

	private static int target(MorphMesh mesh, String name) {
		List<MorphMesh.MorphTarget> targets = mesh.targets();
		for (int i = 0; i < targets.size(); i++) if (targets.get(i).name().equals(name)) return i;
		return -1;
	}

	private static float[] floats(JsonArray a) {
		float[] out = new float[a.size()];
		for (int i = 0; i < out.length; i++) out[i] = a.get(i).getAsFloat();
		return out;
	}

	/**
	 * Rest transform from the {@code body} bone to the eye node's parent. In the V1 rig that is {@code face} (identity)
	 * then {@code eyes_gaze} (a pure translation, the legacy pivot); anything rotating or scaling is refused.
	 */
	static Vector3f translationUpToBody(AvatarRig rig, int eyeNode) {
		Matrix4f chain = new Matrix4f();
		Matrix4f local = new Matrix4f();
		int i = rig.node(eyeNode).parent();
		for (; i >= 0 && !rig.node(i).name().equals("body"); i = rig.node(i).parent()) {
			AvatarRig.Node n = rig.node(i);
			chain.mulLocal(local.translationRotateScale(n.translation(), n.rotation(), n.scale()));
		}
		if (i < 0) throw new IllegalArgumentException(rig.node(eyeNode).name() + " does not hang below body");
		Vector3f offset = chain.getTranslation(new Vector3f());
		if (!new Matrix4f(chain).setTranslation(0, 0, 0).equals(new Matrix4f(), IDENTITY_TOLERANCE))
			throw new IllegalArgumentException("nodes between body and " + rig.node(eyeNode).name() + " rotate or scale");
		return offset;
	}
}
