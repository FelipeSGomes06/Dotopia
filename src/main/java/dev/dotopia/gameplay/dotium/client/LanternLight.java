package dev.dotopia.gameplay.dotium.client;

import dev.dotopia.gameplay.dotium.DotiumLantern;

import com.mojang.blaze3d.buffers.Std140Builder;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelExtractionEvents;
import net.minecraft.client.renderer.special.SpecialModelRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.state.EntityRenderState;
import net.minecraft.world.phys.AABB;
import net.minecraft.util.LightCoordsUtil;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.WeakHashMap;
import com.mojang.blaze3d.pipeline.RenderPipeline;
import com.mojang.blaze3d.vertex.VertexFormat;
import com.mojang.renderpearl.api.pipeline.ColorTargetState;
import com.mojang.renderpearl.api.pipeline.DepthStencilState;
import com.mojang.renderpearl.api.pipeline.PrimitiveTopology;
import net.minecraft.client.renderer.pipeline.RenderPipelines;
import net.minecraft.client.renderer.rendertype.RenderSetup;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.resources.Identifier;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.Vec3;

/** A direct light, in camera-relative world coordinates. No world edits or light-engine updates. */
public final class LanternLight {
	private static final int RANGE = 96;
	private static final int MAX_LIGHTS = 8;
	public static final int UNIFORM_VECTORS = MAX_LIGHTS * 24;
	private static volatile Map<Integer, Beam> current = Map.of();
	private static RenderType shaft;

	/** Shared depth-tested additive pass for shafts and the totem circle. */
	static RenderType additive() {
		return shaft;
	}
	private record Sample(int tick, Vec3 origin, Vec3 axis, float[] depths) {}
	private static final Map<Player, Sample> shadows = new WeakHashMap<>();

	private record Beam(Vec3 eye, Vec3 axis, Vec3 right, Vec3 start, Vec3 end, float[] depths, boolean left) {
		void draw(PoseStack.Pose pose, VertexConsumer vertices) {
			Vec3 width = start.cross(end).normalize();
			if (width.lengthSqr() < .5) return;
			double distance = end.distanceTo(start);
			// Fade the shaft into the spot before its flat end can bisect the lit surface.
			// Space the fade in projected coordinates so it stays soft even at long range.
			double near = start.length(), far = end.length();
			double span = Math.min(.9, 1.45 * (.48 + .098 * distance) / far
					/ Math.max(.001, start.normalize().cross(end.normalize()).length()));
			double previous = 0, opacity = 78;
			for (int step = 0; step <= 10; step++) {
				double f = step / 10.0;
				double remaining = span * (1 - f);
				double t = near * (1 - remaining) / (near * (1 - remaining) + far * remaining);
				double alpha = (78 - 40 * t) * (1 - f * f * (3 - 2 * f));
				for (int i = -16; i < 16; i++) {
					edge(pose, vertices, width, i, previous, distance, opacity);
					edge(pose, vertices, width, i + 1, previous, distance, opacity);
					edge(pose, vertices, width, i + 1, t, distance, alpha);
					edge(pose, vertices, width, i, t, distance, alpha);
				}
				previous = t;
				opacity = alpha;
			}
		}

		private void edge(PoseStack.Pose pose, VertexConsumer out, Vec3 width, int index, double t, double distance, double alpha) {
			double u = index / 16.0;
			// Spread the luminous core across the cone, fading at the rim of the spot.
			double weight = .68 * Math.pow(1 - u * u, 2) + .32 * Math.exp(-10 * u * u)
					+ .045 * Math.exp(-180 * Math.pow(Math.abs(u) - .44, 2));
			double radius = .082 + t * (.48 + .098 * distance - .082);
			Vec3 p = start.lerp(end, t).add(width.scale(u * radius));
			out.addVertex(pose, (float)p.x, (float)p.y, (float)p.z)
					.setColor(123, 209, 255, (int)(alpha * weight));
		}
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

	static void initialize() {
		var passes = new java.util.HashMap<net.minecraft.client.renderer.oit.OitStage, RenderPipeline>();
		shaft = RenderType.create("dotopia_lantern", RenderSetup.builder(pass -> passes.computeIfAbsent(pass, stage -> new ShaftPipeline(
				RenderPipelines.additiveVisualEffect(new RenderPipelines.AdditiveVisualEffectParameters(
						PrimitiveTopology.QUADS, stage)), stage == null ? "main" : stage.name().toLowerCase(java.util.Locale.ROOT))))
				.sortOnUpload().createRenderSetup());
		LevelExtractionEvents.END_EXTRACTION.register(ctx -> {
			var lights = new LinkedHashMap<Integer, Beam>();
			var camera = ctx.camera();
			// Equipment and the shutter flag arrive through vanilla equipment updates.
			for (var player : ctx.level().players().stream()
					.filter(p -> !p.isSpectator() && (DotiumLantern.lit(p.getMainHandItem()) || DotiumLantern.lit(p.getOffhandItem())))
					.sorted(java.util.Comparator.comparingDouble(p -> p == camera.entity() ? -1 : p.distanceToSqr(camera.position())))
					.limit(MAX_LIGHTS).toList()) {
				boolean main = DotiumLantern.lit(player.getMainHandItem());
				float side = (player.getMainArm() == HumanoidArm.RIGHT) == main ? 1 : -1;
				float partial = camera.getCameraEntityPartialTicks(ctx.deltaTracker());
				boolean first = player == camera.entity() && ctx.levelState().cameraRenderState.isFirstPerson;
				Vec3 origin = first ? camera.position() : player.getEyePosition(partial);
				Vec3 eye = origin.subtract(camera.position());
				Vec3 axis = first ? new Vec3(camera.forwardVector()).normalize() : player.getViewVector(partial);
				Vec3 right = Vec3.directionFromRotation(0, player.getViewYRot(partial) + 90);
				Vec3 up = right.cross(axis);
				Vec3 hit = trace(player, origin, axis);
				double length = illuminate(player, ctx.levelState().entityRenderStates, origin, axis, hit);
				float[] depths = first ? null : visibility(player, origin, axis, right, up);
				lights.put(player.getId(), new Beam(eye, axis, right, Vec3.ZERO, eye.add(axis.scale(length)), depths, side < 0));
			}
			current = lights;
		});
	}

	// The hand renderer has already applied camera bob, equip, attack and pendulum motion.
	record Holder(int id, boolean left) {}
	enum Emitter implements SpecialModelRenderer<Holder> {
		INSTANCE;
		@Override public void submit(Holder holder, PoseStack pose, SubmitNodeCollector collector,
				int light, int overlay, boolean foil, int outline) {
			Beam b = current.get(holder.id());
			boolean left = holder.left();
			if (b == null || left != b.left || b.end.distanceTo(b.eye) < .55) return;
			Vec3 start = new Vec3(pose.last().pose().transformPosition(.5F, .365F, .5F, new org.joml.Vector3f()));
			var beam = new Beam(b.eye, b.axis, b.right, start, b.end, b.depths, left);
			collector.submitCustomGeometry(new PoseStack(), shaft, beam::draw);
		}
		@Override public void getExtents(java.util.function.Consumer<org.joml.Vector3fc> output) {}
		@Override public Holder extractArgument(net.minecraft.world.item.ItemStack stack) { return null; }
	}

	private static double illuminate(Player player, java.util.List<EntityRenderState> entities,
			Vec3 origin, Vec3 axis, Vec3 hit) {
		double nearest = origin.distanceTo(hit);
		for (var entity : entities) {
			double w = entity.boundingBoxWidth * .5, h = entity.boundingBoxHeight * .5;
			var center = new Vec3(entity.x, entity.y + h, entity.z);
			var delta = center.subtract(origin);
			double z = delta.dot(axis);
			if (z <= 0 || z > RANGE + h) continue;
			var offset = delta.subtract(axis.scale(z));
			double radius = .48 + .098 * z;
			if (offset.lengthSqr() > Math.pow(radius + Math.max(w, h) * 1.75, 2)) continue;
			var box = new AABB(entity.x-w, entity.y, entity.z-w, entity.x+w, entity.y+2*h, entity.z+w);
			if (box.contains(origin)) continue;
			var contact = box.clip(origin, hit);
			if (contact.isPresent()) nearest = Math.min(nearest, origin.distanceTo(contact.get()));
			double x = Math.max(0, Math.abs(offset.x)-w);
			double y = Math.max(0, Math.abs(offset.y)-h);
			double dz = Math.max(0, Math.abs(offset.z)-w);
			double r = Math.sqrt(x*x+y*y+dz*dz) / radius;
			if (r >= 1.12 || z >= RANGE) continue;
			if (contact.isEmpty() && trace(player, origin, delta.scale(1.0 / RANGE)).distanceTo(center) > .05) continue;
			double fade = Math.min(1, (1.12-r)/.31) * Math.min(1, (RANGE-z)/16);
			entity.lightCoords = LightCoordsUtil.lightCoordsWithEmission(entity.lightCoords, (int)Math.round(15*fade));
		}
		return nearest;
	}

	// In third person the camera can see behind a blocker. Sample its shadow once per
	// game tick, refreshing early on a fast turn. First person only casts the central ray.
	private static float[] visibility(Player player, Vec3 origin, Vec3 axis, Vec3 right, Vec3 up) {
		Sample sample = shadows.get(player);
		if (sample != null && sample.tick == player.tickCount && origin.distanceToSqr(sample.origin) < .01
				&& axis.dot(sample.axis) > .99995) return sample.depths;
		float[] shadow = new float[84]; // 81 samples padded to 21 std140 vec4s
		for (int y = -4; y <= 4; y++) {
			for (int x = -4; x <= 4; x++) {
				Vec3 ray = axis.add(right.scale(x * .0275)).add(up.scale(y * .0275));
				Vec3 point = trace(player, origin, ray);
				shadow[(y + 4) * 9 + x + 4] = (float)point.subtract(origin).dot(axis);
			}
		}
		shadows.put(player, new Sample(player.tickCount, origin, axis, shadow));
		return shadow;
	}

	private static Vec3 trace(Player player, Vec3 from, Vec3 ray) {
		return player.level().clip(new ClipContext(from, from.add(ray.scale(RANGE)),
				ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, player)).getLocation();
	}

	public static void write(Std140Builder data) {
		var lights = current;
		for (Beam beam : lights.values()) {
			put(data, beam.eye, RANGE);
			put(data, beam.axis, beam.depths == null ? 0 : 1);
			put(data, beam.right, 0);
			if (beam.depths != null) {
				for (float depth : beam.depths) data.putFloat(depth);
			} else {
				for (int i = 0; i < 21; i++) data.putVec4(0, 0, 0, 0);
			}
		}
		if (lights.size() < MAX_LIGHTS) data.putVec4(0, 0, 0, 0);
	}

	private static void put(Std140Builder data, Vec3 v, float w) {
		data.putVec4((float)v.x, (float)v.y, (float)v.z, w);
	}
}
