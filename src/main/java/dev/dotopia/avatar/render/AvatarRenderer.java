package dev.dotopia.avatar.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.model.AvatarMaterial.Shading;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.model.MorphMesh;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.texture.OverlayTexture;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import java.util.Arrays;
import java.util.stream.IntStream;

/**
 * Draws one {@link AvatarModel} in a given {@link AvatarPose}. Per frame it evaluates the rig (one matrix per
 * node), re-morphs only the parts whose weights changed, and submits one custom-geometry draw per shading
 * technique. Vertex data follows Minecraft's entity layout: colour = material albedo (sRGB), alpha = highlight
 * weight, UV0 = detail UV, lightmap from the avatar's position.
 *
 * <p>No I/O, parsing or per-vertex allocation happens here. All scratch state belongs to the render thread;
 * the geometry callbacks run later in the same frame, before the next {@link #submit} overwrites it.
 */
public final class AvatarRenderer {
	private static final int OPAQUE_ALPHA = 0xFF;

	private final AvatarModel model;
	private final AvatarRenderTypes types;
	private final Matrix4f[] nodeWorld;
	private final Matrix4f[] partMatrix;
	private final Matrix3f[] partNormal;
	private final int[] partColor;
	private final float[][] morphedPositions;
	private final float[][] morphedNormals;
	private final float[][] appliedWeights;
	private final int[][] partsByShading;
	private final SubmitNodeCollector.CustomGeometryRenderer[] emitters;
	private final Matrix4f yawRotation = new Matrix4f();
	private long emitNanos;
	private final Vector3f position = new Vector3f();
	private final Vector3f normal = new Vector3f();
	private final Matrix4f scratch = new Matrix4f();
	private int light;

	public AvatarRenderer(AvatarModel model, AvatarRenderTypes types) {
		this.model = model;
		this.types = types;
		int nodes = model.rig().size(), parts = model.parts().size();
		nodeWorld = filled(new Matrix4f[nodes], Matrix4f::new);
		partMatrix = filled(new Matrix4f[parts], Matrix4f::new);
		partNormal = filled(new Matrix3f[parts], Matrix3f::new);
		partColor = new int[parts];
		morphedPositions = new float[parts][];
		morphedNormals = new float[parts][];
		appliedWeights = new float[parts][];
		for (int p = 0; p < parts; p++) {
			AvatarModel.Part part = model.parts().get(p);
			int alpha = types.matcap() ? Math.round(part.material().specLevel() * 255f) : OPAQUE_ALPHA;
			partColor[p] = alpha << 24 | part.material().albedoSrgb();
			MorphMesh mesh = part.mesh();
			if (mesh.targets().isEmpty()) continue;
			morphedPositions[p] = new float[mesh.positions().length];
			morphedNormals[p] = new float[mesh.normals().length];
			appliedWeights[p] = new float[mesh.targets().size()];
			Arrays.fill(appliedWeights[p], Float.NaN); // forces the first morph
		}
		Shading[] shadings = Shading.values();
		partsByShading = new int[shadings.length][];
		for (Shading s : shadings)
			partsByShading[s.ordinal()] = IntStream.range(0, parts).filter(p -> model.parts().get(p).material().shading() == s).toArray();
		emitters = new SubmitNodeCollector.CustomGeometryRenderer[shadings.length];
		for (Shading s : shadings) {
			int[] group = partsByShading[s.ordinal()];
			emitters[s.ordinal()] = (pose, consumer) -> {
				long start = System.nanoTime();
				for (int part : group) emit(pose, consumer, part);
				emitNanos += System.nanoTime() - start;
			};
		}
	}

	/** CPU time spent writing vertices since the last call (the geometry callbacks run after {@link #submit}). */
	public long takeEmitNanos() {
		long n = emitNanos;
		emitNanos = 0;
		return n;
	}

	public AvatarModel model() {
		return model;
	}

	/**
	 * @param poseStack   camera-relative pose stack from the level submit context
	 * @param offsetX     rig root position minus camera position, in blocks (likewise Y and Z)
	 * @param yaw         rotation about +Y in radians (turns the model's +Z front)
	 * @param scale       uniform world scale
	 * @param packedLight Minecraft packed light coordinates at the avatar
	 */
	public void submit(SubmitNodeCollector collector, PoseStack poseStack, AvatarPose pose,
			double offsetX, double offsetY, double offsetZ, float yaw, float scale, int packedLight) {
		light = packedLight;
		pose.worldMatrices(nodeWorld);
		for (int p = 0; p < partMatrix.length; p++) {
			AvatarModel.Part part = model.parts().get(p);
			partMatrix[p].set(nodeWorld[part.node()]).mul(scratch.set(part.meshLocal()));
			partMatrix[p].normal(partNormal[p]);
			updateMorph(p, pose.weights(p));
		}
		poseStack.pushPose();
		poseStack.translate(offsetX, offsetY, offsetZ);
		poseStack.mulPose(yawRotation.rotationY(yaw));
		poseStack.scale(scale, scale, scale);
		for (Shading shading : Shading.values()) {
			if (partsByShading[shading.ordinal()].length == 0) continue;
			collector.submitCustomGeometry(poseStack, types.forShading(shading), emitters[shading.ordinal()]);
		}
		poseStack.popPose();
	}

	/** Re-applies morph targets only when the weights changed since the last frame. */
	private void updateMorph(int p, float[] weights) {
		float[] applied = appliedWeights[p];
		if (applied == null || Arrays.equals(applied, weights)) return;
		model.parts().get(p).mesh().morphInto(weights, morphedPositions[p], morphedNormals[p]);
		System.arraycopy(weights, 0, applied, 0, applied.length);
	}

	private void emit(PoseStack.Pose pose, VertexConsumer consumer, int p) {
		MorphMesh mesh = model.parts().get(p).mesh();
		float[] positions = morphedPositions[p] != null ? morphedPositions[p] : mesh.positions();
		float[] normals = morphedNormals[p] != null ? morphedNormals[p] : mesh.normals();
		float[] uvs = mesh.hasUvs() ? mesh.uvs() : null;
		int[] indices = mesh.indices();
		boolean quads = types.quads();
		for (int i = 0; i < indices.length; i += 3) {
			vertex(pose, consumer, p, positions, normals, uvs, indices[i]);
			vertex(pose, consumer, p, positions, normals, uvs, indices[i + 1]);
			vertex(pose, consumer, p, positions, normals, uvs, indices[i + 2]);
			// Quad render types (vanilla fallback) get each triangle as a degenerate quad.
			if (quads) vertex(pose, consumer, p, positions, normals, uvs, indices[i + 2]);
		}
	}

	private void vertex(PoseStack.Pose pose, VertexConsumer consumer, int p, float[] positions, float[] normals, float[] uvs, int v) {
		int o = v * 3;
		partMatrix[p].transformPosition(position.set(positions[o], positions[o + 1], positions[o + 2]));
		partNormal[p].transform(normal.set(normals[o], normals[o + 1], normals[o + 2])).normalize();
		float u = uvs == null ? 0f : uvs[v * 2];
		float t = uvs == null ? 0f : uvs[v * 2 + 1];
		consumer.addVertex(pose, position.x, position.y, position.z)
				.setColor(partColor[p])
				.setUv(u, t)
				.setOverlay(OverlayTexture.NO_OVERLAY)
				.setLight(light)
				.setNormal(pose, normal.x, normal.y, normal.z);
	}

	private static <T> T[] filled(T[] array, java.util.function.Supplier<T> factory) {
		for (int i = 0; i < array.length; i++) array[i] = factory.get();
		return array;
	}
}
