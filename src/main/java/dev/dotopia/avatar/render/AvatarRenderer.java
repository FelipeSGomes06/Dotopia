package dev.dotopia.avatar.render;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.renderpearl.api.pipeline.PrimitiveTopology;
import dev.dotopia.avatar.model.AvatarModel;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import org.joml.Matrix4f;

/**
 * Draws an {@link AvatarModel} as plain lit triangles through Minecraft's entity pipeline
 * ({@code RenderTypes.entitySolid} with a white texture): vertex colour carries the catalog colour,
 * Minecraft supplies the directional entity lighting, the lightmap and fog. Matcap and Fuzzy shading come later.
 *
 * <p>Geometry is submitted per frame from immutable, pre-transformed arrays; no I/O or parsing happens here.
 */
public final class AvatarRenderer {
	private static final Identifier WHITE_TEXTURE = Identifier.fromNamespaceAndPath("dotopia", "textures/avatar/white.png");
	private static final float TEXTURE_CENTRE = 0.5f;

	private final RenderType renderType = RenderTypes.entitySolid(WHITE_TEXTURE);
	private final boolean quadTopology;

	public AvatarRenderer() {
		PrimitiveTopology topology = renderType.primitiveTopology();
		if (topology == PrimitiveTopology.QUADS) quadTopology = true;
		else if (topology == PrimitiveTopology.TRIANGLES) quadTopology = false;
		else throw new IllegalStateException("entity render type uses unsupported topology " + topology);
	}

	/**
	 * @param poseStack  camera-relative pose stack from the level submit context
	 * @param offset     rig root position minus camera position, in blocks
	 * @param yaw        rotation about +Y in radians (turns the model's +Z front)
	 * @param scale      uniform world scale
	 * @param packedLight Minecraft packed light coordinates at the avatar
	 */
	public void submit(SubmitNodeCollector collector, PoseStack poseStack, AvatarModel model,
			double offsetX, double offsetY, double offsetZ, float yaw, float scale, int packedLight) {
		poseStack.pushPose();
		poseStack.translate(offsetX, offsetY, offsetZ);
		poseStack.mulPose(new Matrix4f().rotationY(yaw));
		poseStack.scale(scale, scale, scale);
		collector.submitCustomGeometry(poseStack, renderType, (pose, consumer) -> {
			for (AvatarModel.Part part : model.parts()) emit(pose, consumer, part, packedLight);
		});
		poseStack.popPose();
	}

	private void emit(PoseStack.Pose pose, VertexConsumer consumer, AvatarModel.Part part, int light) {
		float[] p = part.positions();
		float[] n = part.normals();
		int[] idx = part.indices();
		for (int i = 0; i < idx.length; i += 3) {
			vertex(pose, consumer, p, n, idx[i], part.argb(), light);
			vertex(pose, consumer, p, n, idx[i + 1], part.argb(), light);
			vertex(pose, consumer, p, n, idx[i + 2], part.argb(), light);
			// Quad-based render types get each triangle as a degenerate quad (last vertex repeated).
			if (quadTopology) vertex(pose, consumer, p, n, idx[i + 2], part.argb(), light);
		}
	}

	private static void vertex(PoseStack.Pose pose, VertexConsumer consumer, float[] p, float[] n, int v, int argb, int light) {
		int o = v * 3;
		consumer.addVertex(pose, p[o], p[o + 1], p[o + 2])
				.setColor(argb)
				.setUv(TEXTURE_CENTRE, TEXTURE_CENTRE)
				.setOverlay(OverlayTexture.NO_OVERLAY)
				.setLight(light)
				.setNormal(pose, n[o], n[o + 1], n[o + 2]);
	}
}
