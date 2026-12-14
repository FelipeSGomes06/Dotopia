package dev.dotopia.gameplay.dotium.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.dotopia.client.DotiumRenderTypes;
import dev.dotopia.network.DotSync;
import dev.dotopia.network.DotVitals;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.phys.Vec3;

import static java.lang.Math.*;

/** Additive, depth-tested geometry in world space. One draw per circle, independent of the avatar assets. */
final class RevivalCircle {
	private static final double TAU = PI * 2;
	private static final int ICE = 0x63fff4, GOLD = 0xffce62, VIOLET = 0x985aff, WHITE = 0xfffbe0;
	private static final int SEGMENTS = 192;
	private static final double[] X = new double[SEGMENTS + 1], Z = new double[SEGMENTS + 1];

	static {
		for (int i = 0; i <= SEGMENTS; i++) {
			X[i] = cos(TAU * i / SEGMENTS);
			Z[i] = sin(TAU * i / SEGMENTS);
		}
	}

	static void initialize() {
		LevelRenderEvents.COLLECT_SUBMITS.register(ctx -> {
			var mc = Minecraft.getInstance();
			if (mc.level == null) return;
			Vec3 camera = ctx.levelState().cameraRenderState.pos;
			for (var player : mc.level.players()) {
				DotVitals state = DotSync.visualState(player);
				if (!state.reviving()) continue;
				Vec3 centre = Vec3.atBottomCenterOf(BlockPos.of(state.centre()));
				if (camera.distanceToSqr(centre) > 48 * 48) continue;
				double t = DotSync.ritualTime(player, state, ctx.levelState().worldPartialTicks);
				// Vertical field of view and render resolution determine the footprint of a pixel.
				double pixel = 2.0 / (mc.gameRenderer.mainRenderTarget().height
						* abs(ctx.levelState().cameraRenderState.projectionMatrix.m11()));
				ParticleStatus particles = mc.options.particles().get();
				var stack = ctx.poseStack();
				stack.pushPose();
				stack.translate(centre.x - camera.x, centre.y - camera.y + .045, centre.z - camera.z);
				ctx.submitNodeCollector().submitCustomGeometry(stack, DotiumRenderTypes.additive(),
						(pose, vertices) -> new RevivalCircle(pose, vertices, t, camera.subtract(centre), pixel).draw(particles));
				stack.popPose();
			}
		});
	}

	private final PoseStack.Pose pose;
	private final VertexConsumer vertices;
	private final double t, fade, radius, rightX, rightZ;
	private final Vec3 view;
	private final double pixel;

	private RevivalCircle(PoseStack.Pose pose, VertexConsumer vertices, double t, Vec3 view, double pixel) {
		this.pose = pose;
		this.vertices = vertices;
		this.t = t;
		this.view = view;
		this.pixel = pixel;
		double bearing = atan2(view.z, view.x);
		rightX = sin(bearing);
		rightZ = -cos(bearing);
		fade = smooth(t / 10) * smooth((DotVitals.DURATION - t) / 24);
		radius = .15 + .85 * smooth(t / 22);
	}

	private static double smooth(double x) {
		x = clamp(x, 0, 1);
		return x * x * (3 - 2 * x);
	}

	private void draw(ParticleStatus particles) {
		double spin = .018 * t + .00032 * t * t;
		double hit = t - DotVitals.IMPACT;
		double pulse = exp(-abs(hit) * .12);
		halo(1.5, .23, VIOLET, .36);
		halo(.54, .18, ICE, .32);
		ring(1.46, .15, 0, VIOLET, .25);
		ring(1.52, .023, .005, ICE, .95);
		ring(1.40, .012, .008, GOLD, .95);
		ring(1.06, .018, .01, ICE, .8);
		ring(.57, .03, .015, GOLD, .85);
		ring(.52, .06, .01, VIOLET, .45);

		// Eight interlocking petals. The outer dial runs backwards, with a diamond every third mark.
		for (int i = 0; i < 8; i++) {
			double a = spin + TAU * i / 8;
			for (int sign = -1; sign <= 1; sign += 2) {
				stroke(a, .28, a + sign * .38, .74, .022, ICE);
				stroke(a + sign * .38, .74, a, 1.31, .022, ICE);
				stroke(a, 1.31, a + sign * .09, 1.17, .023, GOLD);
			}
		}
		for (int i = 0; i < 48; i++) {
			double a = TAU * i / 48 - spin * .6;
			if (i % 3 != 0) {
				stroke(a, 1.43, a, 1.50, .022, WHITE);
				continue;
			}
			for (int sign = -1; sign <= 1; sign += 2) {
				stroke(a, 1.29, a + sign * .065, 1.48, .024, GOLD);
				stroke(a + sign * .065, 1.48, a, i % 6 == 0 ? 1.83 : 1.66, .024, GOLD);
			}
		}

		// The outer light reaches the floor while the core dissolves around the crown.
		if (t > 52) {
			double floor = 12 * (1 - smooth((t - 52) / 20));
			double light = smooth((t - 52) / 14) * smooth((107 - t) / 22);
			column(floor, pulse, light);
			double contact = light * smooth(1 - floor);
			if (contact > 0) {
				for (int i = 0; i < SEGMENTS; i++) {
					band(i, 0, .85 + .22 * pulse, .012, ICE, .42 * contact, 0);
					band(i, 0, .33, .013, WHITE, .52 * contact, 0);
				}
			}
			for (int i = 0; i < 8; i++) {
				double angle = TAU * i / 8 + t * .048;
				double r = .78 + .16 * sin(t * .15 + i);
				ray(angle, r, .016, floor, floor + 3.6 + sin(i + t * .2), GOLD, .85 * light);
			}
		}
		if (hit >= 0 && hit < 26) {
			double wave = 1 - pow(1 - hit / 26, 3);
			ring(.4 + 3.1 * wave, .17, .12 + .3 * wave, GOLD, 1 - hit / 26);
			ring(.3 + 2.8 * wave, .055, .15 + .55 * wave, ICE, 1 - hit / 26);
		}
		if (particles == ParticleStatus.MINIMAL) return;
		// Three ascending comet trails and drifting sparks, deterministic across clients.
		for (int i = 0; i < 3; i++) {
			for (int j = 0; j < 32; j++) {
				double age = t - j * .4;
				double a = i * TAU / 3 + age * .115;
				double y = .1 + (1.28 + .38 * sin(age * .08)) * smooth(age / 52) + 1.1 * smooth((age - 48) / 23);
				double r = (1.29 - .38 * smooth(age / 55)) * radius;
				double size = .046 * (1 - j / 32.);
				spark(a, r, y, size, i == 1 ? GOLD : ICE, 1 - j / 32.);
			}
		}
		int count = particles == ParticleStatus.DECREASED ? 18 : 54;
		for (int i = 0; i < count; i++) {
			double life = (t * .017 + i * .618034) % 1;
			spark(i * 2.4 + life, (.7 + .7 * cos(i * 17)) * radius, life * (2.6 + pulse),
					.018 + .025 * pow(sin(i + life * PI), 6), i % 2 == 0 ? GOLD : WHITE, sin(life * PI));
		}
	}

	// Project a pixel onto the floor along the line normal. At grazing angles even a
	// full-width stroke can be subpixel, so widen its soft edge and conserve its brightness.
	private double feather(double x, double y, double z, double nx, double nz) {
		double dx = view.x - x, dy = view.y - y - .045, dz = view.z - z;
		double slope = (dx * nx + dz * nz) / max(.05, abs(dy));
		return clamp(.85 * pixel * sqrt((dx * dx + dy * dy + dz * dz) * (1 + slope * slope)), .003, .08);
	}

	private void halo(double r, double spread, int color, double alpha) {
		for (int i = 0; i < SEGMENTS; i++) {
			band(i, (r - spread) * radius, r * radius, 0, color, 0, alpha);
			band(i, r * radius, (r + spread) * radius, 0, color, alpha, 0);
		}
	}

	private void ring(double r, double width, double y, int color, double alpha) {
		double mid = radius * r, half = radius * width / 2;
		for (int i = 0; i < SEGMENTS; i++) {
			double edge = feather(mid * X[i], y, mid * Z[i], X[i], Z[i]);
			double core = max(0, half - edge), rim = min(mid, half + edge);
			double power = alpha * min(1, 2 * half / (rim + core));
			band(i, mid - rim, mid - core, y, color, 0, power);
			if (core > 0) band(i, mid - core, mid + core, y, color, power, power);
			band(i, mid + core, mid + rim, y, color, power, 0);
		}
	}

	private void band(int i, double inner, double outer, double y, int color, double low, double high) {
		vertex(X[i] * inner, y, Z[i] * inner, color, low);
		vertex(X[i + 1] * inner, y, Z[i + 1] * inner, color, low);
		vertex(X[i + 1] * outer, y, Z[i + 1] * outer, color, high);
		vertex(X[i] * outer, y, Z[i] * outer, color, high);
	}

	private void stroke(double a, double r, double b, double s, double width, int color) {
		double x = cos(a) * r * radius, z = sin(a) * r * radius;
		double u = cos(b) * s * radius, v = sin(b) * s * radius;
		double length = hypot(u - x, v - z);
		double nx = (v - z) / length, nz = (x - u) / length;
		double edge = feather((x + u) / 2, .02, (z + v) / 2, nx, nz);
		double half = width * radius / 2, core = max(0, half - edge), rim = half + edge;
		double power = .95 * min(1, 2 * half / (rim + core));
		strip(x, z, u, v, nx, nz, -rim, -core, color, 0, power);
		if (core > 0) strip(x, z, u, v, nx, nz, -core, core, color, power, power);
		strip(x, z, u, v, nx, nz, core, rim, color, power, 0);
	}

	private void strip(double x, double z, double u, double v, double nx, double nz,
			double left, double right, int color, double low, double high) {
		vertex(x + nx * left, .02, z + nz * left, color, low);
		vertex(u + nx * left, .02, v + nz * left, color, low);
		vertex(u + nx * right, .02, v + nz * right, color, high);
		vertex(x + nx * right, .02, z + nz * right, color, high);
	}

	// Concentric cylinders in world space. Each shell contributes the difference between
	// adjacent radial samples. The soft, curved lower end descends with the beam.
	private void column(double floor, double pulse, double light) {
		double previous = 0;
		for (int layer = 1; layer <= 16; layer++) {
			double r = pow(layer / 16., 1.7);
			double a = previous * previous, b = r * r;
			double glow = (.28 + .12 * pulse) * (exp(-6 * a) - exp(-6 * b));
			double core = 1.05 * (exp(-55 * a) - exp(-55 * b)) + .8 * (exp(-320 * a) - exp(-320 * b));
			int color = r < .09 ? WHITE : r < .47 ? ICE : VIOLET;
			double outer = r * (1.15 + .14 * pulse);
			double toe = floor + .65 * r;
			double base = light * glow, peak = light * (glow + core);
			for (int i = 0; i < SEGMENTS; i += 4) {
				shell(i, outer * .5, outer, toe - .7, toe + .4, color, 0, base);
				shell(i, outer, outer, toe + .4, toe + 1.04, color, base, base);
				shell(i, outer, outer, toe + 1.04, toe + 1.75, color, base, peak);
				shell(i, outer, outer, toe + 1.75, 22, color, peak, 0);
			}
			previous = r;
		}
	}

	private void shell(int i, double bottom, double top, double y0, double y1, int color, double low, double high) {
		// Fade each shell at its silhouette so the layers do not form vertical stripes.
		double a = abs(X[i] * rightZ - Z[i] * rightX);
		double b = abs(X[i + 4] * rightZ - Z[i + 4] * rightX);
		vertex(X[i] * bottom, y0, Z[i] * bottom, color, low * a);
		vertex(X[i + 4] * bottom, y0, Z[i + 4] * bottom, color, low * b);
		vertex(X[i + 4] * top, y1, Z[i + 4] * top, color, high * b);
		vertex(X[i] * top, y1, Z[i] * top, color, high * a);
	}

	private void ray(double a, double r, double halfAngle, double low, double high, int color, double alpha) {
		point(a - halfAngle, r, low, color, 0);
		point(a + halfAngle, r, low, color, 0);
		point(a + halfAngle, r, low + .45, color, alpha);
		point(a - halfAngle, r, low + .45, color, alpha);
		point(a - halfAngle, r, low + .45, color, alpha);
		point(a + halfAngle, r, low + .45, color, alpha);
		point(a + halfAngle, r, high, color, 0);
		point(a - halfAngle, r, high, color, 0);
	}

	private void spark(double angle, double r, double y, double size, int color, double alpha) {
		double x = r * cos(angle), z = r * sin(angle);
		for (int arm = 0; arm < 2; arm++) {
			double w = size * (arm == 0 ? .5 : 1.5), h = size * (arm == 0 ? 1.9 : .4);
			vertex(x, y - h, z, color, alpha);
			vertex(x + rightX * w, y, z + rightZ * w, color, alpha);
			vertex(x, y + h, z, color, alpha);
			vertex(x - rightX * w, y, z - rightZ * w, color, alpha);
		}
	}

	private void point(double a, double r, double y, int color, double alpha) {
		vertex(cos(a) * r, y, sin(a) * r, color, alpha);
	}

	private void vertex(double x, double y, double z, int color, double alpha) {
		vertices.addVertex(pose, (float)x, (float)y, (float)z).setColor(color | (int)(alpha * fade * 255) << 24);
	}
}
