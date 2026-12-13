package dev.dotopia.gameplay.dotium.client;

import dev.dotopia.gameplay.dotium.DotiumLantern;

import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.block.dispatch.BlockModelRotation;
import net.minecraft.client.renderer.item.CuboidItemModelWrapper;
import net.minecraft.client.renderer.item.ItemModel;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.item.ModelRenderProperties;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;

record LanternModel(ModelRenderProperties properties, ItemQuads frame, ItemQuads dark, ItemQuads bright)
		implements ItemModel {
	static void initialize() {
		ModelLoadingPlugin.register(context -> context.modifyItemModelAfterBake().register((original, ctx) -> {
			if (!DotiumLantern.ID.equals(ctx.itemId())
					|| !(ctx.sourceModel() instanceof CuboidItemModelWrapper.Unbaked source)) return original;
			var baker = ctx.bakingContext().blockModelBaker();
			var model = baker.getModel(source.model());
			var slots = model.getTopTextureSlots();
			var quads = model.bakeTopGeometry(slots, baker, BlockModelRotation.IDENTITY).getAll();
			var metal = quads.stream().filter(q -> q.materialInfo().lightEmission() != 1).toList();
			var crystal = quads.stream().filter(q -> q.materialInfo().lightEmission() == 1).toList();
			return new LanternModel(ModelRenderProperties.fromResolvedModel(baker, model, slots),
					ItemQuads.split(metal), ItemQuads.split(crystal), DotiumInHand.emissive(crystal));
		}));
	}

	static float roll(LivingEntity entity, float partial) {
		return .07F * (float)Math.sin(.145 * (entity.tickCount + partial))
				+ .18F * entity.walkAnimation.speed(partial) * (float)Math.sin(entity.walkAnimation.position(partial) * .67);
	}

	@Override
	public void update(ItemStackRenderState state, ItemStack stack, ItemModelResolver resolver,
			ItemDisplayContext display, ClientLevel level, ItemOwner owner, int seed) {
		var entity = owner == null ? null : owner.asLivingEntity();
		var mc = Minecraft.getInstance();
		boolean on = DotiumLantern.lit(stack);
		boolean held = display.firstPerson() || display == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
				|| display == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
		var pose = new Matrix4f();
		if (held && entity != null) {
			float partial = mc.getDeltaTracker().getGameTimeDeltaPartialTick(false);
			float time = entity.tickCount + partial;
			float side = display.leftHand() ? -1 : 1;
			float walk = entity.walkAnimation.speed(partial);
			float step = entity.walkAnimation.position(partial);
			float roll = roll(entity, partial);
			float pitch = .035F * (float)Math.cos(.126 * time) + .24F * walk * (float)Math.cos(step * .67);
			// Grip centre is at y = 15.5 in the sixteen-unit cuboid model.
			pose.translate(.5F, .96875F, .5F).rotateZ(side * roll).rotateX(pitch).translate(-.5F, -.96875F, -.5F);
			state.setAnimated();
			if (display.firstPerson() && entity == mc.player) {
				DotiumGrip.appendAt(state, mc, display.leftHand(), new Matrix4f().translation(.5F, .5F, .5F)
						.translate(side * .054F, .655F, -.18F)
						.rotateY(side * .95F).rotateX(-1.78F).scale(.82F));
			}
		}
		state.appendModelIdentityElement(this);
		state.appendModelIdentityElement(on);
		var casing = state.newLayer();
		properties.applyToLayer(casing, display);
		casing.setQuads(frame);
		casing.setLocalTransform(pose);
		if (stack.hasFoil()) casing.setFoilType(ItemStackRenderState.FoilType.STANDARD);
		var core = state.newLayer();
		properties.applyToLayer(core, display);
		core.setQuads(on ? bright : dark);
		core.setLocalTransform(pose);
		if (on && held && entity instanceof net.minecraft.world.entity.player.Player
				&& display.firstPerson() == (entity == mc.getCameraEntity() && mc.options.getCameraType().isFirstPerson())) {
			var emitter = state.newLayer();
			properties.applyToLayer(emitter, display);
			emitter.setupSpecialModel(LanternLight.Emitter.INSTANCE, new LanternLight.Holder(entity.getId(), display.leftHand()));
			emitter.setLocalTransform(pose);
		}
	}
}
