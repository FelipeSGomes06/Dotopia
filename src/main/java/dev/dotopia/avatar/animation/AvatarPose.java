package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.AvatarRig;
import org.joml.Matrix4f;

/**
 * Mutable per-frame pose of one avatar: a local translation/rotation/scale for every rig node and the morph
 * weights of every part. {@link #reset()} restores the rest pose authored in the assets (which is also the
 * neutral expression); animation layers then overwrite what they drive. Owned by the render thread; reused
 * every frame without allocation.
 */
public final class AvatarPose {
	private final AvatarModel model;
	final float[] translation;
	final float[] rotation;
	final float[] scale;
	private final float[][] weights;

	public AvatarPose(AvatarModel model) {
		this.model = model;
		int n = model.rig().size();
		translation = new float[n * 3];
		rotation = new float[n * 4];
		scale = new float[n * 3];
		weights = new float[model.parts().size()][];
		for (int p = 0; p < weights.length; p++) weights[p] = new float[model.parts().get(p).mesh().targets().size()];
		reset();
	}

	public AvatarModel model() {
		return model;
	}

	/** Rest transforms of the rig and the morph weights stored in the assets (expression {@code expr_neutral}). */
	public void reset() {
		AvatarRig rig = model.rig();
		for (int i = 0; i < rig.size(); i++) {
			AvatarRig.Node node = rig.node(i);
			translation[i * 3] = node.translation().x();
			translation[i * 3 + 1] = node.translation().y();
			translation[i * 3 + 2] = node.translation().z();
			rotation[i * 4] = node.rotation().x();
			rotation[i * 4 + 1] = node.rotation().y();
			rotation[i * 4 + 2] = node.rotation().z();
			rotation[i * 4 + 3] = node.rotation().w();
			scale[i * 3] = node.scale().x();
			scale[i * 3 + 1] = node.scale().y();
			scale[i * 3 + 2] = node.scale().z();
		}
		for (int p = 0; p < weights.length; p++) {
			float[] defaults = model.parts().get(p).mesh().defaultWeights();
			System.arraycopy(defaults, 0, weights[p], 0, Math.min(defaults.length, weights[p].length));
		}
	}

	/** Live morph weights of a part; callers may write them (signed values allowed). */
	public float[] weights(int part) {
		return weights[part];
	}

	public void setTranslation(int node, float x, float y, float z) {
		translation[node * 3] = x;
		translation[node * 3 + 1] = y;
		translation[node * 3 + 2] = z;
	}

	/** Adds to the current translation (procedural layers on top of clips). */
	public void translate(int node, float dx, float dy, float dz) {
		translation[node * 3] += dx;
		translation[node * 3 + 1] += dy;
		translation[node * 3 + 2] += dz;
	}

	/** Unit quaternion xyzw. */
	public void setRotation(int node, float x, float y, float z, float w) {
		rotation[node * 4] = x;
		rotation[node * 4 + 1] = y;
		rotation[node * 4 + 2] = z;
		rotation[node * 4 + 3] = w;
	}

	public void setScale(int node, float x, float y, float z) {
		scale[node * 3] = x;
		scale[node * 3 + 1] = y;
		scale[node * 3 + 2] = z;
	}

	/**
	 * Model-space matrix of every rig node: parent world × local TRS, in one parents-first pass.
	 *
	 * @param out one matrix per rig node, overwritten
	 */
	public void worldMatrices(Matrix4f[] out) {
		AvatarRig rig = model.rig();
		for (int i = 0; i < rig.size(); i++) {
			out[i].translationRotateScale(translation[i * 3], translation[i * 3 + 1], translation[i * 3 + 2],
					rotation[i * 4], rotation[i * 4 + 1], rotation[i * 4 + 2], rotation[i * 4 + 3],
					scale[i * 3], scale[i * 3 + 1], scale[i * 3 + 2]);
			int parent = rig.node(i).parent();
			if (parent >= 0) out[i].mulLocal(out[parent]);
		}
	}
}
