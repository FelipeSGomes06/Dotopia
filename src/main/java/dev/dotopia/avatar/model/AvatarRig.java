package dev.dotopia.avatar.model;

import org.joml.Quaternionf;
import org.joml.Quaternionfc;
import org.joml.Vector3f;
import org.joml.Vector3fc;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.OptionalInt;

/**
 * The shared semantic rig of an avatar (root, hover, body_motion, body, face, eye_left, eye_right, anchors...),
 * taken from the body GLB. Each node keeps its rest transform relative to its parent, so animation can change
 * one node and its children follow. Nodes are ordered parents-first, which lets world matrices be computed in
 * one pass. Immutable.
 */
public final class AvatarRig {
	/** Rest transform of one node, relative to its parent (glTF axes, metres). */
	public record Node(String name, int parent, Vector3fc translation, Quaternionfc rotation, Vector3fc scale) {
		public Node {
			translation = new Vector3f(translation);
			rotation = new Quaternionf(rotation);
			scale = new Vector3f(scale);
		}
	}

	private final List<Node> nodes;
	private final Map<String, Integer> indexByName;

	/** @param nodes parents-first: every {@code parent} is -1 or a smaller index */
	public AvatarRig(List<Node> nodes) {
		Map<String, Integer> index = new HashMap<>();
		for (int i = 0; i < nodes.size(); i++) {
			Node n = nodes.get(i);
			if (n.parent() >= i) throw new IllegalArgumentException("rig node '" + n.name() + "' is listed before its parent");
			if (index.putIfAbsent(n.name(), i) != null) throw new IllegalArgumentException("duplicate rig node '" + n.name() + "'");
		}
		this.nodes = List.copyOf(nodes);
		this.indexByName = Map.copyOf(index);
	}

	public int size() {
		return nodes.size();
	}

	public Node node(int index) {
		return nodes.get(index);
	}

	public OptionalInt indexOf(String name) {
		Integer i = indexByName.get(name);
		return i == null ? OptionalInt.empty() : OptionalInt.of(i);
	}
}
