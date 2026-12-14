package dev.dotopia.avatar;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.minecraft.client.Minecraft;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.minecraft.client.renderer.StagedVertexBuffer;
import net.minecraft.client.renderer.rendertype.PreparedRenderType;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Consumer;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.Identifier;
import dev.dotopia.client.DotiumRenderTypes;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.phys.Vec3;

import static java.lang.Math.*;

/** The DotLab study in the follower's local frame. Keep translucent backgrounds visible through the glow. */
final class DefenseEffect {
	private static final Identifier WHITE_TEXTURE = Identifier.fromNamespaceAndPath("dotopia", "textures/avatar/white.png");
	private static final int ICE = 0x54fff6, GOLD = 0xffbf49, VIOLET = 0xaf6aff, WHITE = 0xfffbea;
	private static final int[] COLORS = {ICE, GOLD, VIOLET, ICE, ICE};
	private static final Vec3 UP = new Vec3(0, 1, 0), EAST = new Vec3(1, 0, 0);
	private final PoseStack.Pose pose;
	private final VertexConsumer vertices;
	private final Vec3 view, target, axis, side, up, focus;
	private final double size, t, power, pixel;
	private final int rank, density;

	// Translucent terrain is composed after entity submissions. Batch all followers once,
	// then draw the glow over the water using the current stage and the scene depth.
	static void initialize() {
		var buffer = new StagedVertexBuffer(() -> "Dot defense", 262144);
		ClientLifecycleEvents.CLIENT_STOPPING.register(mc -> buffer.close());
		LevelRenderEvents.COLLECT_SUBMITS.register(ctx -> pending.clear());
		LevelRenderEvents.BEFORE_RENDER_PASS.register(ctx -> {
			if (pending.isEmpty()) return;
			var type = DotiumRenderTypes.additive();
			var draw = buffer.appendDraw(type.format(), type.primitiveTopology());
			var builder = buffer.getVertexBuilder(draw);
			for (var emit : pending) emit.accept(builder);
			pending.clear();
			buffer.upload(); // Finalizes the vertex count before isEmpty and index allocation.
			if (draw.isEmpty()) return;
			buffer.requestIndexCount(draw);
			prepared = type.prepare();
			info = buffer.getExecuteInfo(draw);
		});
		LevelRenderEvents.AFTER_TRANSLUCENT_TERRAIN.register(ctx -> {
			if (info == null) return;
			if (ctx.oitStage() == null) prepared.drawFromBuffer(info, ctx.renderPass());
			else prepared.drawFromBufferOit(info, ctx.oitStage(), ctx.renderPass());
		});
		LevelRenderEvents.AFTER_RENDER_PASS.register(ctx -> {
			info = null;
			prepared = null;
			buffer.endFrame();
		});
	}

	private static final List<Consumer<VertexConsumer>> pending = new ArrayList<>();
	private static PreparedRenderType prepared;
	private static StagedVertexBuffer.ExecuteInfo info;

	static void submit(LevelSubmitContext ctx, Vec3 offset, Vec3 target, float size, int rank, double time) {
		if (target.lengthSqr() < 1e-5 || offset.lengthSqr() > 96 * 96) return;
		var settings = Minecraft.getInstance().options.particles().get();
		int density = settings == ParticleStatus.MINIMAL ? 0 : settings == ParticleStatus.DECREASED ? 1 : 2;
		double pixel = 2.0 / (Minecraft.getInstance().gameRenderer.mainRenderTarget().height
				* abs(ctx.levelState().cameraRenderState.projectionMatrix.m11()));
		var stack = ctx.poseStack();
		stack.pushPose();
		try {
			stack.translate(offset.x, offset.y, offset.z);
			double fire = time - 1.88;
			if (fire > 0 && fire < .51)
				ctx.submitNodeCollector().submitCustomGeometry(stack, RenderTypes.entityCutout(WHITE_TEXTURE), (pose, vertices) ->
						new DefenseEffect(pose, vertices, offset, target, size, rank, time, density, pixel).beam(fire, true));
			var transform = stack.last().copy();
			pending.add(vertices -> new DefenseEffect(transform, vertices, offset, target, size, rank, time, density, pixel).draw());
		} finally {
			stack.popPose();
		}
	}

	private DefenseEffect(PoseStack.Pose pose, VertexConsumer vertices, Vec3 offset, Vec3 target,
			float size, int rank, double time, int density, double pixel) {
		this.pixel = pixel;
		this.pose = pose;
		this.vertices = vertices;
		this.view = offset.scale(-1);
		this.target = target;
		this.size = size;
		this.rank = rank;
		this.t = time;
		this.density = density;
		power = (rank - 1) / 3.;
		axis = target.normalize();
		side = axis.cross(abs(axis.y) > .98 ? EAST : UP).normalize();
		up = side.cross(axis);
		focus = axis.scale(min(.94 * size, target.length() * .72));
	}

	private void draw() {
		double fire = t - 1.88, hit = t - 2;
		if (fire < .13) aura();
		double orb = ease((t - 1.1) / .66) * (1 - ease((fire - .02) / (.21 + .19 * power)));
		if (orb > 0) crystal((.105 + .11 * power) * size * orb);
		if (fire > 0 && fire < .61) beam(fire, false);
		if (hit > 0) impact(hit);
	}

	private void aura() {
		double wake = ease((t - .39) / .42);
		for (int i = 0; i <= rank; i++) {
			double plane = .36 + i * 2.38;
			Vec3 u = axis.scale(cos(plane)).add(up.scale(sin(plane)));
			Vec3 v = up.scale(.56 * cos(plane)).add(axis.scale(-.56 * sin(plane))).add(side.scale(.828));
			Vec3 last = null;
			for (int j = 0; j <= 32; j++) {
				double f = j / 32., time = t - (1 - f) * (.32 + .07 * power);
				double angle = i * TAU / (rank + 1) + 4.5 * time + 1.2 * time * time;
				double radius = size * (.58 + (.16 + .18 * power) * ease((time - .42) / .36));
				double gather = ease((time - 1.028 - .043 * i) / .58);
				Vec3 point = radial(u, v, angle, radius).lerp(focus, gather)
						.add(up.scale(sin(PI * gather) * (i % 2 == 0 ? -.23 : .23) * size));
				double strength = wake * f * (1 - ease((time - 1.46 - .043 * i) / .22));
				if (last != null && strength > .01)
					line(last, point, size * (.014 + .011 * power) * strength, COLORS[i], strength);
				if (j == 32) star(point, .063 * size * strength, COLORS[i], strength);
				last = point;
			}
		}
		for (int i = 0; i < density * (9 + 9 * rank); i++) {
			double gather = ease((t - .98 - .43 * seed(i, 1)) / .49);
			Vec3 point = direction(i, t * 1.97).scale(size * (.59 + (.26 + .24 * power) * seed(i, 2)))
					.lerp(focus, gather);
			double alpha = wake * (1 - gather) * (.72 + .28 * sin(9 * t + i));
			star(point, size * (.009 + .027 * seed(i, 3)) * alpha, i % 3 == 0 ? GOLD : ICE, alpha);
		}
	}

	private void crystal(double radius) {
		for (int i = 0; i < 4; i++) {
			double a = i * PI / 2 + 7 * t;
			Vec3 p = focus.add(radial(axis, side, a, radius * .8));
			Vec3 q = focus.add(radial(axis, side, a + PI / 2, radius * .8));
			Vec3 top = focus.add(up.scale(1.32 * radius)), bottom = focus.subtract(up.scale(1.32 * radius));
			quad(top, p, bottom, q, i % 2 == 0 ? ICE : VIOLET, .46, .46);
			line(top, p, radius * .043, WHITE, .88);
			line(p, bottom, radius * .043, ICE, .85);
		}
		for (int i = 0; i < 1 + rank / 2; i++) {
			double a = t * 5 + i * TAU / 3;
			ring(focus, radial(up, side, a, 1), radial(up, side, a + PI / 2, .88).add(axis.scale(.48)),
					radius * (1.48 + .23 * i), .006 * size, COLORS[i], .73);
		}
		star(focus, radius * .78, WHITE, 1);
	}

	private void beam(double fire, boolean solid) {
		double width = ease(fire / .034) * (1 - ease((fire - .184 - .177 * power) / .142));
		Vec3 span = target.subtract(focus);
		if (width > .001) {
			double progress = ease(fire / .12);
			Vec3 tip = focus.add(span.scale(progress));
			double r = max((.033 + .04 * power) * size, .82 * pixel * view.distanceTo(focus)) * width;
			if (solid) {
				// Write depth only in the white centre so later water and clouds cannot paint over it.
				Vec3 w = view.subtract(focus).cross(span).normalize().scale(.72 * r);
				Vec3 start = focus.subtract(axis.scale(.52 * r));
				Vec3 end = tip.add(axis.scale(.52 * r));
				core(start, w, 0);
				core(focus, w, -1);
				core(tip, w, -1);
				core(end, w, 0);
				core(start, w, 0);
				core(end, w, 0);
				core(tip, w, 1);
				core(focus, w, 1);
				return;
			}
			beamProfile(tip, r);
			for (int i = 0; i < 1 + rank / 2; i++) {
				Vec3 prev = focus;
				for (int j = 1; j <= 72; j++) {
					double f = j * progress / 72;
					double radius = max((.082 + .122 * power) * size,
							2.1 * pixel * view.distanceTo(focus)) * width * sin(PI * f);
					Vec3 p = focus.add(span.scale(f)).add(radial(up, side, 17 * f - 32 * fire + TAU * i / 3, radius));
					line(prev, p, size * .017 * width, COLORS[i + 1], width);
					prev = p;
				}
			}
			star(focus, size * (.15 + .14 * power) * width, WHITE, 1);
		}
		if (solid) return;
		for (int i = 0; i < (rank >= 3 ? 2 : 1); i++) {
			double f = (fire - i * .082) / .42;
			if (f > 0 && f < 1) ring(focus.add(span.scale(f * .28)), up, side,
					size * (.18 + (.37 + .34 * power) * sqrt(f)), .014 * size, COLORS[i], 1 - f);
		}
	}

	private void core(Vec3 center, Vec3 across, int sign) {
		Vec3 p = center.add(across.scale(sign));
		vertices.addVertex(pose, (float)p.x, (float)p.y, (float)p.z)
				.setColor(0xffecffff).setUv(.5f, .5f).setOverlay(OverlayTexture.NO_OVERLAY)
				.setLight(0xf000f0).setNormal(pose, 0, 1, 0);
	}

	// A continuous cross-section instead of overlapping solid ribbons. Smooth both ends too.
	private void beamProfile(Vec3 tip, double r) {
		Vec3 span = tip.subtract(focus);
		Vec3 across = view.subtract(focus).cross(span).normalize().scale(r);
		double taper = min(.44, 5 * r / span.length());
		for (int i = 0; i < 9; i++) {
			double f = i < 5 ? i * taper / 4 : 1 - (9 - i) * taper / 4;
			double g = i < 4 ? (i + 1) * taper / 4 : 1 - (8 - i) * taper / 4;
			Vec3 a = focus.add(span.scale(f)), b = focus.add(span.scale(g));
			double start = ease(min(f, 1 - f) / taper), end = ease(min(g, 1 - g) / taper);
			for (int j = -16; j < 16; j++) {
				double x = j * .375, y = x + .375;
				beamVertex(a, across, x, start);
				beamVertex(b, across, x, end);
				beamVertex(b, across, y, end);
				beamVertex(a, across, y, start);
			}
		}
	}

	private void beamVertex(Vec3 origin, Vec3 across, double x, double strength) {
		double core = exp(-1.35 * x * x);
		double halo = .33 * exp(-.18 * x * x);
		int color = ((int)(90 + 165 * core) << 16) | 0xfaff;
		vertex(origin.add(across.scale(x)), color, min(1, 1.32 * core + halo) * strength);
	}

	private void impact(double hit) {
		star(target, size * (.34 + .36 * power) * exp(-hit * 6), WHITE, 1);
		for (int i = 0; i < (rank >= 3 ? 2 : 1); i++) {
			double f = (hit - i * .064) / .38;
			if (f > 0 && f < 1) ring(target, up, side, size * (.63 + .68 * power) * sqrt(f),
					.023 * size * (1 - f), i == 0 ? GOLD : ICE, 1 - f);
		}
		for (int i = 0; i < density * (6 + 11 * rank); i++) {
			double strength = ease((.22 + .61 * seed(i, 4) - hit) / .23);
			if (strength == 0) continue;
			Vec3 dir = direction(i, 0);
			Vec3 p = target.add(dir.scale((.55 + seed(i, 5)) * (.79 + .62 * power) * size * (1 - exp(-hit * 5.6))))
					.add(0, -size * hit * hit * 1.82, 0);
			int color = i % 2 == 0 ? GOLD : ICE;
			line(p, p.subtract(dir.scale(.19 * size * exp(-5 * hit))), .006 * size, color, strength);
			star(p, (.024 + .065 * seed(i, 6)) * size * strength, color, strength);
		}
	}

	private static double ease(double x) {
		x = clamp(x, 0, 1);
		return x * x * (3 - 2 * x);
	}

	private static double seed(int i, int salt) {
		double value = sin(i * 127.1 + salt * 311.7) * 43758.5453;
		return value - floor(value);
	}

	private Vec3 direction(int i, double spin) {
		double y = 2 * seed(i, 7) - 1;
		return radial(axis, side, i * 2.39996 + spin, sqrt(1 - y * y)).add(up.scale(y));
	}

	private static Vec3 radial(Vec3 u, Vec3 v, double angle, double r) {
		return u.scale(r * cos(angle)).add(v.scale(r * sin(angle)));
	}

	private void ring(Vec3 centre, Vec3 u, Vec3 v, double r, double w, int color, double alpha) {
		Vec3 last = centre.add(u.scale(r));
		for (int i = 1; i <= 48; i++) {
			Vec3 p = centre.add(radial(u, v, TAU * i / 48, r));
			line(last, p, w, color, alpha);
			last = p;
		}
	}

	private void star(Vec3 p, double r, int color, double alpha) {
		if (r < .0001) return;
		double minimum = 1.5 * pixel * view.distanceTo(p);
		if (r < minimum) {
			alpha *= sqrt(r / minimum);
			r = minimum;
		}
		Vec3 toEye = view.subtract(p).normalize();
		Vec3 x = toEye.cross(abs(toEye.y) > .98 ? EAST : UP).normalize().scale(r);
		Vec3 y = x.cross(toEye);
		quad(p.add(y), p.add(x.scale(.22)), p.subtract(y), p.subtract(x.scale(.22)), color, alpha, alpha);
		quad(p.add(x.scale(.8)), p.subtract(y.scale(.2)), p.subtract(x.scale(.8)), p.add(y.scale(.2)), color, alpha, alpha);
	}

	private void line(Vec3 a, Vec3 b, double r, int color, double alpha) {
		double halfPixel = .58 * pixel * view.distanceTo(a);
		if (r < halfPixel) {
			alpha *= sqrt(r / halfPixel);
			r = halfPixel;
		}
		Vec3 w = view.subtract(a).cross(b.subtract(a)).normalize().scale(r);
		Vec3 left = a.subtract(w), right = a.add(w), endLeft = b.subtract(w), endRight = b.add(w);
		quad(left, endLeft, endRight, right, color, alpha, alpha);
		Vec3 outer = w.scale(4);
		quad(a.subtract(outer), b.subtract(outer), endLeft, left, color, 0, alpha * .31);
		quad(right, endRight, b.add(outer), a.add(outer), color, alpha * .31, 0);
	}

	private void quad(Vec3 a, Vec3 b, Vec3 c, Vec3 d, int color, double start, double end) {
		vertex(a, color, start);
		vertex(b, color, start);
		vertex(c, color, end);
		vertex(d, color, end);
	}

	private void vertex(Vec3 p, int color, double alpha) {
		vertices.addVertex(pose, (float)p.x, (float)p.y, (float)p.z).setColor(color | (int)(alpha * 255) << 24);
	}
}
