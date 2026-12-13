package dev.dotopia.gameplay.dotium.client;

import dev.dotopia.gameplay.dotium.DotiumSword;

import net.fabricmc.fabric.api.client.particle.v1.FabricSpriteSet;
import net.fabricmc.fabric.api.client.particle.v1.ParticleProviderRegistry;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.SingleQuadParticle;
import net.minecraft.client.renderer.state.level.QuadParticleRenderState;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.phys.Vec3;
import org.joml.Quaternionf;
import org.joml.Vector3f;

/** One particle per burst. All arcs and streaks share the same origin and clock. */
public final class DotiumParticles extends SingleQuadParticle {
	private enum Kind { WAVE, IMPACT, CHARGE }

	private final FabricSpriteSet sprites;
	private final Kind kind;
	private final double bearing;
	private final float phase;
	private float glintScale = 1;

	/** A short spiral following the confirmed pickup, even when the sword goes into a bag slot. */
	public static void pickup(Entity item, Entity collector) {
		if (!(item instanceof ItemEntity drop) || !(drop.getItem().getItem() instanceof DotiumSword)
				|| collector == null) return;
		var mc = Minecraft.getInstance();
		var setting = mc.options.particles().get();
		if (setting == ParticleStatus.MINIMAL) return;
		int count = setting == ParticleStatus.DECREASED ? 5 : 10;
		var start = drop.position().add(0, .18, 0);
		var end = collector.position().lerp(collector.getEyePosition(), .5);
		for (int i = 0; i < count; i++) {
			double t = (double)i / count;
			double angle = t * Math.TAU * 1.5;
			var offset = new Vec3(Math.cos(angle), 0, Math.sin(angle)).scale(.24 * (1 - t));
			var pos = start.lerp(end, t * .55).add(offset);
			var speed = end.subtract(pos).scale(.1);
			var particle = mc.particleEngine.createParticle(DotiumSword.GLINT, pos.x, pos.y, pos.z,
					speed.x, speed.y + .035, speed.z);
			if (particle instanceof DotiumParticles spark) {
				spark.glintScale = .38F;
				spark.setLifetime(7 + i % 4);
			}
		}
	}

	static void register() {
		var registry = ParticleProviderRegistry.getInstance();
		registry.register(DotiumSword.WAVE, sprites -> (type, level, x, y, z, dx, dy, dz, rng) ->
				new DotiumParticles(level, x, y, z, sprites, Kind.WAVE, 0));
		registry.register(DotiumSword.SHARD, sprites -> (type, level, x, y, z, dx, dy, dz, rng) ->
				new DotiumParticles(level, x, y, z, sprites, Kind.IMPACT, Math.atan2(dz, dx)));
		registry.register(DotiumSword.GLINT, sprites -> (type, level, x, y, z, dx, dy, dz, rng) -> {
			var glint = new DotiumParticles(level, x, y, z, sprites, Kind.CHARGE, 0);
			glint.setParticleSpeed(dx, dy + 0.05, dz);
			return glint;
		});
	}

	private DotiumParticles(ClientLevel level, double x, double y, double z,
			FabricSpriteSet sprites, Kind kind, double bearing) {
		super(level, x, y, z, sprites.first());
		this.sprites = sprites;
		this.kind = kind;
		this.bearing = bearing;
		phase = random.nextFloat() * 6.283185F;
		hasPhysics = false;
		lifetime = kind == Kind.WAVE ? 14 : 10;
		setSize(kind == Kind.CHARGE ? 0.25F : 7F, 2F);
	}

	@Override protected Layer getLayer() { return Layer.TRANSLUCENT; }
	@Override public int getLightCoords(float partial) { return 0xf000f0; }

	@Override
	public void extract(QuadParticleRenderState state, Camera camera, float partial) {
		float ticks = Math.max(0, age + partial - 1);
		float t = Math.min(1, ticks / lifetime);
		if (kind == Kind.CHARGE) {
			quadSize = glintScale * (0.13F + phase * 0.012F) * (1 - t);
			alpha = 1 - t * t;
			extractRotatedQuad(state, camera, new Quaternionf(camera.rotation()).rotateZ(phase + t * 2), partial);
			return;
		}

		Vec3 origin = new Vec3(x, y, z).subtract(camera.position());
		if (kind == Kind.WAVE) {
			ring(state, origin, ticks, 0.44F, 1F);
			if (ticks > 2) ring(state, origin, ticks - 2, 0.09F, 0.63F);
		}
		int count = kind == Kind.WAVE ? 40 : 7;
		for (int i = 0; i < count; i++) {
			boolean impact = kind == Kind.IMPACT;
			double angle = impact ? bearing + (i - 3) * 0.108 : phase + i * Math.TAU / count;
			float spread = (float) Math.sin(phase + i * 13.7);
			float f = Math.min(1, t * (1.17F + spread * 0.16F));
			if (f >= 1) continue;
			float radius = (impact ? 2.15F : 2.85F) * f * (2 - f) + 0.12F * spread;
			float rise = (impact ? 0.23F + spread * 0.64F : 0.74F + spread * 0.54F);
			double dx = Math.cos(angle), dz = Math.sin(angle);
			float height = 0.08F + rise * f * (2 - f) - 0.24F * f * f;
			// Project the radial direction into view space before rotating the streak.
			var dir = camera.rotation().transformInverse(new Vector3f((float) dx, rise * 0.32F, (float) dz));
			var rotation = new Quaternionf(camera.rotation()).rotateZ((float) Math.atan2(dir.y, dir.x));
			boolean glint = !impact && i % 3 == 0;
			setSprite(sprites.getSprites().get(impact ? 0 : glint ? 2 : 1));
			quadSize = (glint ? 0.16F : 0.36F + spread * 0.115F) * (1 - f * f);
			alpha = 1 - f * f;
			extractRotatedQuad(state, rotation, (float) (origin.x + dx * radius),
					(float) origin.y + height, (float) (origin.z + dz * radius), partial);
		}
	}

	private void ring(QuadParticleRenderState state, Vec3 origin, float ticks, float lift, float opacity) {
		float f = Math.min(1, ticks / 11);
		// The luminous crest is at 92% of the texture radius.
		quadSize = (0.28F + 2.72F * f * (2 - f)) / 0.92F;
		alpha = opacity * (1 - f * f * f);
		setSprite(sprites.first());
		float y = (float) origin.y + lift * f;
		var rotation = new Quaternionf().rotationX(y < 0 ? -1.5707964F : 1.5707964F).rotateZ(f * lift);
		extractRotatedQuad(state, rotation, (float) origin.x, y, (float) origin.z, 0);
	}
}
