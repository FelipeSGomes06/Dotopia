package dev.dotopia.gameplay.dotium.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.item.ItemModel;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.item.ModelRenderProperties;
import net.minecraft.client.resources.model.cuboid.ItemTransform;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;

/** Each charge variant shares one pose for the metal, the lit bands and their sparks. */
record SwordModel(ModelRenderProperties properties, ItemQuads blade, ItemQuads litBlade,
		ItemQuads bands, int charge) implements ItemModel {
	// Grip centre in the 32 px sprite, measured from the lower left.
	private static final float GRIP = 3.5F / 32;

	@Override
	public void update(ItemStackRenderState state, ItemStack stack, ItemModelResolver resolver,
			ItemDisplayContext display, ClientLevel level, ItemOwner owner, int seed) {
		state.appendModelIdentityElement(blade);
		var entity = owner == null ? null : owner.asLivingEntity();
		boolean held = entity != null && (display.firstPerson() || display == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
				|| display == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND);
		boolean ground = display == ItemDisplayContext.GROUND && level != null;
		if (!held && !ground) {
			draw(state, stack, display, null);
			return;
		}

		state.setAnimated();
		var mc = Minecraft.getInstance();
		float partial = mc.getDeltaTracker().getGameTimeDeltaPartialTick(false);
		float time = held ? entity.tickCount + partial : level.getGameTime() % 24000 + partial;
		float age = held && entity == mc.player ? DotiumInHand.equipAge(display, stack, time) : 30;
		// Let the vanilla hand lower the previous item before the wrist turns.
		float t = Math.clamp((age - 4) / 18, 0, 1);
		float rise = (float)Math.sin(Math.PI * t);
		float flash = rise * rise;
		float breath = (float)Math.sin(time * .145F);
		var pose = new Matrix4f();
		if (display.firstPerson()) {
			float side = display.leftHand() ? -1 : 1;
			float draw = 1 - Math.min(1, age / 10);
			draw *= draw;
			float step = entity.walkAnimation.speed(partial) * (float)Math.sin(entity.walkAnimation.position(partial) * .67);
			var swing = entity.getCurrentSwing();
			boolean main = display.leftHand() == (entity.getMainArm() == HumanoidArm.LEFT);
			float arc = swing != null && main == (swing.hand() == InteractionHand.MAIN_HAND)
					? (float)Math.sin(Math.PI * Math.sqrt(entity.getSwingAnimation(partial))) : 0;
			// Vanilla pitches the item about an axis turned 45 degrees. Bend the wrist
			// back on that axis so the sleeve stays below the camera during the cut.
			var wrist = new Matrix4f().translation(.5F, .5F + .085F * arc, .5F);
			if (arc > 0) wrist.rotateY(side * .7853982F).rotateX(.9F * arc)
					.rotateZ(side * .6F * arc).rotateY(-side * .7853982F);
			wrist.translate(-side * (.15F + .06F * flash),
					.17F + .009F * breath + .038F * flash - .13F * draw, -.01F)
					.rotateZ(side * (.016F * breath + .043F * step + .31F * flash - .48F * draw));
			if (entity == mc.player) {
				DotiumGrip.appendAt(state, mc, display.leftHand(), new Matrix4f(wrist)
						.rotateY(side * .38F).rotateX(-1.12F + .58F * arc).scale(.78F));
			}
			pose.set(wrist).rotateY(-1.5707964F + side * (.36F + .48F * flash))
					.rotateZ(.46F + .02F * breath - .3F * draw)
					.scale(.48F).translate(-GRIP, -GRIP, -.5F);
		} else if (held) {
			pose.translate(GRIP, GRIP, .5F).rotateZ(.02F * breath + .22F * flash).translate(-GRIP, -GRIP, -.5F);
		}
		draw(state, stack, display, pose);
		sparks(state, display, mc, pose, time, flash);
	}

	private void draw(ItemStackRenderState state, ItemStack stack, ItemDisplayContext display, Matrix4f pose) {
		var metal = layer(state, display, pose == null ? blade : litBlade, pose);
		if (stack.hasFoil()) metal.setFoilType(ItemStackRenderState.FoilType.STANDARD);
		if (!bands.isEmpty()) layer(state, display, bands, pose);
	}

	private ItemStackRenderState.LayerRenderState layer(ItemStackRenderState state, ItemDisplayContext display,
			ItemQuads quads, Matrix4f pose) {
		var layer = state.newLayer();
		properties.applyToLayer(layer, display);
		layer.setQuads(quads);
		if (pose != null) {
			// First person uses the wrist origin shared with the skin arm.
			if (display.firstPerson()) layer.setItemTransform(ItemTransform.NO_TRANSFORM);
			layer.setLocalTransform(pose);
		}
		return layer;
	}

	private void sparks(ItemStackRenderState state, ItemDisplayContext display, Minecraft mc,
			Matrix4f pose, float time, float flash) {
		var setting = mc.options.particles().get();
		if (setting == ParticleStatus.MINIMAL) return;
		var star = mc.getModelManager().getModel(DotiumInHand.SPARK);
		if (star == null) return;
		int count = 12 + 2 * charge;
		if (setting == ParticleStatus.DECREASED) count /= 2;
		for (int i = 0; i < count; i++) {
			float phase = (time / (22 + 4 * (i % 4)) + .38197F * i + (display.leftHand() ? .35F : 0)) % 1;
			float fade = (float)Math.sin(Math.PI * phase);
			float size = (.052F + .018F * (i % 3) + .04F * flash) * fade * fade;
			if (size < .014F) continue;
			// Move from guard to tip, circling the diagonal in its perpendicular plane.
			double angle = 2.4 * i + .058 * time + phase * 2;
			float radius = .16F + .037F * (i % 3) + .065F * flash;
			float along = .205F + .82F * phase;
			float across = .7071F * radius * (float)Math.cos(angle);
			float depth = radius * (float)Math.sin(angle);
			layer(state, display, star, new Matrix4f(pose)
					.translate(along + across, along - across, .5F + depth)
					.scale(size).translate(-.5F, -.5F, -.5F));
		}
	}
}
