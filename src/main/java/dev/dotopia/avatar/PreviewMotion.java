package dev.dotopia.avatar;

import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.model.AvatarModel;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.util.Random;

/** Owned by one viewport, independent of Fabric's per-frame surface index. */
final class PreviewMotion {
	final AvatarPose pose;
	final AvatarAnimator animator;
	final float radius;
	final long started;
	final long changed;

	PreviewMotion(AvatarModel model, PreviewMotion previous, long now) {
		pose = new AvatarPose(model);
		radius = extent(model, pose);
		changed = now;
		// Body and face precede accessory parts in AvatarModelLoader. Their clip bindings
		// remain valid for colour, material and accessory changes.
		if (previous != null && compatible(previous.pose.model(), model)) {
			animator = previous.animator;
			started = previous.started;
		} else {
			animator = new AvatarAnimator(model, new Random());
			started = now;
		}
	}

	private static boolean compatible(AvatarModel old, AvatarModel next) {
		return old.appearance().body().equals(next.appearance().body())
				&& old.appearance().eyes().equals(next.appearance().eyes());
	}

	/** Conservative rest bounds for any yaw, including attachment geometry. */
	private static float extent(AvatarModel model, AvatarPose pose) {
		Matrix4f[] nodes = new Matrix4f[model.rig().size()];
		for (int i = 0; i < nodes.length; i++) nodes[i] = new Matrix4f();
		pose.worldMatrices(nodes);
		float radius = 0.5f;
		Vector3f v = new Vector3f();
		for (var part : model.parts()) {
			Matrix4f matrix = new Matrix4f(nodes[part.node()]).mul(new Matrix4f().set(part.meshLocal()));
			float[] xyz = part.mesh().positions();
			for (int i = 0; i < xyz.length; i += 3) {
				matrix.transformPosition(v.set(xyz[i], xyz[i+1], xyz[i+2]));
				radius = Math.max(radius, Math.max(Math.abs(v.y - 0.75f), (float) Math.hypot(v.x, v.z)));
			}
		}
		return radius;
	}

	float scale(float framing, float zoom) {
		return Math.min(framing * zoom, 0.475f / (radius + 0.065f));
	}
}
