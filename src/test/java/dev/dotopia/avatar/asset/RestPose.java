package dev.dotopia.avatar.asset;

import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.model.AvatarModel;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/** Test helper: model-space vertex positions of a part in the rest pose (neutral expression). */
final class RestPose {
	private RestPose() {}

	static float[] positions(AvatarModel model, int partIndex) {
		AvatarPose pose = new AvatarPose(model);
		Matrix4f[] world = new Matrix4f[model.rig().size()];
		for (int i = 0; i < world.length; i++) world[i] = new Matrix4f();
		pose.worldMatrices(world);
		AvatarModel.Part part = model.parts().get(partIndex);
		Matrix4f m = new Matrix4f(world[part.node()]).mul(new Matrix4f().set(part.meshLocal()));
		float[] local = part.mesh().morphed(pose.weights(partIndex))[0];
		float[] out = new float[local.length];
		Vector3f v = new Vector3f();
		for (int i = 0; i < local.length; i += 3) {
			m.transformPosition(v.set(local[i], local[i + 1], local[i + 2]));
			out[i] = v.x;
			out[i + 1] = v.y;
			out[i + 2] = v.z;
		}
		return out;
	}
}
