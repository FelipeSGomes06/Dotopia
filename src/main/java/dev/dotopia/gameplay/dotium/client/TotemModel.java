package dev.dotopia.gameplay.dotium.client;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.item.ItemModel;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.item.ModelRenderProperties;
import net.minecraft.client.resources.model.geometry.BakedQuad;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;

import java.util.List;

/** The model's four texture layers are the carved body, two wings and a faceted heart. */
record TotemModel(ModelRenderProperties properties, ItemQuads body, ItemQuads left, ItemQuads right,
		ItemQuads gem) implements ItemModel {
	private static final float HEART_Y = 11F / 32;

	static TotemModel bake(ModelRenderProperties properties, List<BakedQuad> faces) {
		return new TotemModel(properties, part(faces, 0), part(faces, 1), part(faces, 2), part(faces, 3));
	}

	private static ItemQuads part(List<BakedQuad> faces, int index) {
		return DotiumInHand.emissive(faces.stream().filter(q -> q.materialInfo().tintIndex() == index).toList());
	}

	@Override
	public void update(ItemStackRenderState state, ItemStack stack, ItemModelResolver resolver,
			ItemDisplayContext display, ClientLevel level, ItemOwner owner, int seed) {
		state.appendModelIdentityElement(this);
		var entity = owner == null ? null : owner.asLivingEntity();
		boolean held = entity != null && (display.firstPerson() || display == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
				|| display == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND);
		boolean moving = held || (display == ItemDisplayContext.GROUND && level != null);
		var mc = Minecraft.getInstance();
		float time = 0, lift = 0, flap = 0, flash = 0;
		var pose = new Matrix4f();
		if (moving) {
			state.setAnimated();
			time = (held ? entity.tickCount : level.getGameTime() % 24000)
					+ mc.getDeltaTracker().getGameTimeDeltaPartialTick(false);
			float age = held && entity == mc.player ? DotiumInHand.equipAge(display, stack, time) : 30;
			float rise = (float)Math.sin(Math.PI * Math.clamp((age - 4) / 18, 0, 1));
			flash = rise * rise;
			float breath = (float)Math.sin(time * .157);
			lift = .012F * breath + .041F * flash;
			flap = .19F * (float)Math.sin(time * .314) + .42F * flash;
			float side = display.leftHand() ? -1 : 1;
			float scale = Math.max(.01F, properties.transforms().getTransform(display).scale().y());
			pose.translate(.5F, .1F + lift / scale, .5F)
					.rotateY(side * (.08F * breath + .32F * flash))
					.rotateZ(side * .038F * (float)Math.cos(time * .157)).translate(-.5F, -.1F, -.5F);
			if (display.firstPerson() && entity == mc.player) DotiumGrip.append(state, mc, display.leftHand(), lift);
		}

		var base = layer(state, display, body, pose);
		if (stack.hasFoil()) base.setFoilType(ItemStackRenderState.FoilType.STANDARD);
		// Put the hinges behind the shoulders, clear of the face even at full extension.
		for (int side = -1; side <= 1; side += 2) {
			float hinge = .5F + side * 5F / 32;
			layer(state, display, side < 0 ? left : right, new Matrix4f(pose)
					.translate(hinge, .40F, .43F).rotateZ(side * flap).rotateY(side * Math.abs(flap) * .65F)
					.translate(-hinge, -.40F, -.5F));
		}
		float beat = moving ? .055F * (float)Math.cos(time * Math.PI / 12) + .16F * flash : 0;
		// Extend through the body so the heart also shows on the reverse of a spinning drop.
		layer(state, display, gem, new Matrix4f(pose).translate(.5F, HEART_Y, .5F)
				.scale(1 + beat, 1 + beat, 1.5F).translate(-.5F, -HEART_Y, -.5F));
		if (moving) particles(state, display, mc, pose, time, flash);
	}

	private ItemStackRenderState.LayerRenderState layer(ItemStackRenderState state, ItemDisplayContext display,
			ItemQuads quads, Matrix4f pose) {
		var layer = state.newLayer();
		properties.applyToLayer(layer, display);
		layer.setQuads(quads);
		layer.setLocalTransform(pose);
		return layer;
	}

	private void particles(ItemStackRenderState state, ItemDisplayContext display, Minecraft mc,
			Matrix4f pose, float time, float flash) {
		var setting = mc.options.particles().get();
		if (setting == ParticleStatus.MINIMAL) return;
		boolean reduced = setting == ParticleStatus.DECREASED;
		var star = mc.getModelManager().getModel(DotiumInHand.SPARK);
		float phase = time * .074F + (display.leftHand() ? .6F : 0);
		// Smaller copies of the heart follow a tilted ellipse. A short trail follows each facet.
		for (int i = 0; i < 4; i += reduced ? 2 : 1) {
			for (int j = 0; j < (reduced || star == null ? 1 : 3); j++) {
				float angle = phase + i * 1.5707964F - j * .12F;
				float x = (float)Math.cos(angle), y = (float)Math.sin(angle);
				float radius = .61F + flash * .11F;
				var orbit = new Matrix4f(pose).translate(.5F + x * radius, .53F + y * radius * .84F, .5F + y * .22F)
						.rotateZ(angle + .45F);
				if (j == 0) {
					float size = .39F + .09F * (float)Math.sin(angle * 3) + .13F * flash;
					layer(state, display, gem, orbit.scale(size * .7F, size, size).translate(-.5F, -HEART_Y, -.5F));
				} else {
					layer(state, display, star, orbit.scale(.055F / j).translate(-.5F, -.5F, -.5F));
				}
			}
		}
		if (star == null) return;
		for (int i = 0; i < (reduced ? 4 : 8); i++) {
			float age = (time / (24 + 4 * (i % 3)) + i * .38197F) % 1;
			float fade = (float)Math.sin(age * Math.PI);
			float size = (.09F + flash * .07F) * fade * fade;
			if (size < .014F) continue;
			float x = (i % 2 == 0 ? 1 : -1) * (.44F + .16F * (float)Math.sin(phase + i));
			layer(state, display, star, new Matrix4f(pose).translate(.5F + x, age + .06F, .66F)
					.scale(size).translate(-.5F, -.5F, -.5F));
		}
	}
}
