package dev.dotopia.avatar.render;

import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.renderpearl.api.pipeline.BindGroupLayout;
import com.mojang.renderpearl.api.pipeline.ColorTargetState;
import com.mojang.renderpearl.api.pipeline.DepthStencilState;
import com.mojang.renderpearl.api.pipeline.PrimitiveTopology;
import com.mojang.renderpearl.api.pipeline.UniformType;
import com.mojang.renderpearl.api.textures.FilterMode;
import dev.dotopia.avatar.model.AvatarMaterial.Shading;
import dev.dotopia.avatar.model.FuzzyParameters;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.BindGroupLayouts;
import net.minecraft.client.renderer.RenderPassLayouts;
import net.minecraft.client.renderer.rendertype.RenderSetup;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/**
 * The render types the avatar draws with. Normally one custom pipeline per {@link Shading}, all built from the
 * {@code dotopia:core/avatar} shader (matcap, handoff 7). Before first use every pipeline is compiled and every
 * texture checked; if anything is missing the avatar falls back to Minecraft's own entity shading with flat
 * catalog colours, which keeps it visible but drops the matcap look (logged once). A pipeline that failed to
 * compile is never handed to Minecraft, because a failing draw would stop the game's frame.
 * Created on the render thread.
 */
public final class AvatarRenderTypes {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	private static final String NAMESPACE = "dotopia";
	private static final Identifier SHADER = Identifier.fromNamespaceAndPath(NAMESPACE, "core/avatar");
	private static final Identifier FALLBACK_TEXTURE = Identifier.fromNamespaceAndPath(NAMESPACE, "textures/avatar/white.png");
	static final Identifier MATCAP_SMOOTH = texture("matcap_smooth_golden.png");
	static final Identifier MATCAP_FUZZY_DIFFUSE = texture("matcap_fuzzy_diffuse.png");
	static final Identifier MATCAP_FUZZY_HIGHLIGHT = texture("matcap_fuzzy_highlight.png");
	static final Identifier FUZZY_DETAIL = texture("tex_fuzzy_detail.png");
	static final Identifier MATCAP_ACCESSORY_DIFFUSE = texture("matcap_accessory_diffuse.png");
	static final Identifier MATCAP_ACCESSORY_HIGHLIGHT = texture("matcap_accessory_highlight.png");

	private final Map<Shading, RenderType> types;
	private final boolean matcap;

	private AvatarRenderTypes(Map<Shading, RenderType> types, boolean matcap) {
		this.types = types;
		this.matcap = matcap;
	}

	/** Matcap render types when they compile and their textures exist; otherwise the vanilla fallback. */
	public static AvatarRenderTypes create(FuzzyParameters fuzzy) {
		try {
			List<Identifier> textures = List.of(MATCAP_SMOOTH, MATCAP_FUZZY_DIFFUSE, MATCAP_FUZZY_HIGHLIGHT, FUZZY_DETAIL,
					MATCAP_ACCESSORY_DIFFUSE, MATCAP_ACCESSORY_HIGHLIGHT);
			for (Identifier t : textures)
				if (Minecraft.getInstance().getResourceManager().getResource(t).isEmpty()) return fallback("textura ausente " + t);
			Map<Shading, RenderType> types = new EnumMap<>(Shading.class);
			types.put(Shading.SMOOTH, matcapType("smooth", MATCAP_SMOOTH, null, null, 0f));
			types.put(Shading.FUZZY, matcapType("fuzzy", MATCAP_FUZZY_DIFFUSE, MATCAP_FUZZY_HIGHLIGHT, FUZZY_DETAIL, fuzzy.detailAmplitude()));
			types.put(Shading.ACCESSORY, matcapType("accessory", MATCAP_ACCESSORY_DIFFUSE, MATCAP_ACCESSORY_HIGHLIGHT, null, 0f));
			return new AvatarRenderTypes(types, true);
		} catch (RuntimeException e) {
			LOG.error("Shader do avatar indisponivel; usando o sombreamento padrao do Minecraft", e);
			return fallback(e.getMessage());
		}
	}

	public RenderType forShading(Shading shading) {
		return types.get(shading);
	}

	/** True for the matcap path (vertex alpha carries the highlight weight); false for the vanilla fallback. */
	public boolean matcap() {
		return matcap;
	}

	/** The custom pipelines draw triangles; Minecraft's entity types draw quads. */
	public boolean quads() {
		return types.get(Shading.SMOOTH).primitiveTopology() == PrimitiveTopology.QUADS;
	}

	private static AvatarRenderTypes fallback(String reason) {
		LOG.warn("Avatar: sombreamento matcap desativado ({}); Smooth e Fuzzy ficam iguais", reason);
		RenderType solid = RenderTypes.entitySolid(FALLBACK_TEXTURE);
		PrimitiveTopology topology = solid.primitiveTopology();
		if (topology != PrimitiveTopology.QUADS && topology != PrimitiveTopology.TRIANGLES)
			throw new IllegalStateException("entity render type uses unsupported topology " + topology);
		Map<Shading, RenderType> types = new EnumMap<>(Shading.class);
		for (Shading s : Shading.values()) types.put(s, solid);
		return new AvatarRenderTypes(types, false);
	}

	/**
	 * One matcap render type. {@code highlight} switches on the split technique (+ S × specLevel), {@code detail}
	 * the Fuzzy detail texture with the given amplitude. The pipeline is compiled here; throws if it does not
	 * compile on the active backend.
	 */
	private static RenderType matcapType(String name, Identifier diffuse, Identifier highlight, Identifier detail, float detailAmplitude) {
		BindGroupLayout.Builder samplers = BindGroupLayout.builder().withUniform("MatcapDiffuse", UniformType.COMBINED_IMAGE_SAMPLER);
		RenderPipeline.Builder builder = RenderPipeline.builder()
				.withLocation(Identifier.fromNamespaceAndPath(NAMESPACE, "pipeline/avatar_" + name))
				.withVertexShader(SHADER)
				.withFragmentShader(SHADER)
				.withBindGroupLayout(BindGroupLayouts.PROJECTION)
				.withBindGroupLayout(BindGroupLayouts.DYNAMIC_TRANSFORMS)
				.withBindGroupLayout(BindGroupLayouts.FOG)
				.withBindGroupLayout(BindGroupLayouts.SAMPLER2)
				.withVertexBinding(0, DefaultVertexFormat.ENTITY)
				.withPrimitiveTopology(PrimitiveTopology.TRIANGLES)
				.withColorTargetState(ColorTargetState.DEFAULT)
				.withDepthStencilState(DepthStencilState.DEFAULT);
		if (highlight != null) {
			builder.withShaderDefine("MATCAP_SPLIT");
			samplers.withUniform("MatcapHighlight", UniformType.COMBINED_IMAGE_SAMPLER);
		}
		if (detail != null) {
			builder.withShaderDefine("DETAIL_AMPLITUDE", detailAmplitude);
			samplers.withUniform("DetailSampler", UniformType.COMBINED_IMAGE_SAMPLER);
		}
		RenderPipeline pipeline = builder.withBindGroupLayout(samplers.build()).build();
		if (RenderSystem.getCompiledPipelineNullable(pipeline, RenderPassLayouts.COLOR_DEPTH.subpass(0)) == null)
			throw new IllegalStateException("pipeline " + pipeline.getLocation() + " did not compile");

		RenderSetup.RenderSetupBuilder setup = RenderSetup.nonOitBuilder(pipeline)
				.withTexture("MatcapDiffuse", diffuse, () -> RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR))
				.useLightmap();
		if (highlight != null) setup.withTexture("MatcapHighlight", highlight, () -> RenderSystem.getSamplerCache().getClampToEdge(FilterMode.LINEAR));
		if (detail != null) setup.withTexture("DetailSampler", detail, () -> RenderSystem.getSamplerCache().getRepeat(FilterMode.LINEAR));
		return RenderType.create("dotopia_avatar_" + name, setup.createRenderSetup());
	}

	private static Identifier texture(String file) {
		return Identifier.fromNamespaceAndPath(NAMESPACE, "avatar/textures/" + file);
	}
}
