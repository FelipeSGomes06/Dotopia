package dev.dotopia.client;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.mojang.renderpearl.api.pipeline.ColorTargetState;
import com.mojang.renderpearl.api.pipeline.DepthStencilState;
import com.mojang.renderpearl.api.pipeline.PrimitiveTopology;
import net.minecraft.client.renderer.pipeline.RenderPipelines;
import net.minecraft.client.renderer.rendertype.RenderSetup;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.resources.Identifier;

/** Common additive pass for the lantern, revival and avatar defense. */
public final class DotiumRenderTypes {
	private DotiumRenderTypes() {}

	private static final RenderType ADDITIVE = create();

	public static RenderType additive() {
		return ADDITIVE;
	}

	private static RenderType create() {
		var passes = new java.util.HashMap<net.minecraft.client.renderer.oit.OitStage, RenderPipeline>();
		return RenderType.create("dotopia_lantern", RenderSetup.builder(pass -> passes.computeIfAbsent(pass, stage -> new ShaftPipeline(
				RenderPipelines.additiveVisualEffect(new RenderPipelines.AdditiveVisualEffectParameters(
						PrimitiveTopology.QUADS, stage)), stage == null ? "main" : stage.name().toLowerCase(java.util.Locale.ROOT))))
				.sortOnUpload().createRenderSetup());
	}

	// Test against opaque geometry without making the shaft an occluder for water,
	// glass and particles. Keep vanilla's additive blending for each OIT stage.
	private static final class ShaftPipeline extends RenderPipeline {
		ShaftPipeline(RenderPipeline base, String pass) {
			super(Identifier.fromNamespaceAndPath("dotopia", "lantern/" + pass),
					base.getShaders(), base.getShaderDefines(), base.getBindGroupLayouts(),
					base.getColorTargetStates().toArray(ColorTargetState[]::new),
					new DepthStencilState(base.getDepthStencilState().depthTest(), false),
					base.getPolygonMode(), base.isCull(), base.getVertexFormatBindings().toArray(VertexFormat[]::new),
					base.getPrimitiveTopology(), base.pushConstantSize());
		}
	}
}
