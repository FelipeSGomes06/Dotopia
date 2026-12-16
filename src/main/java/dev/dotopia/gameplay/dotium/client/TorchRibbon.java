package dev.dotopia.gameplay.dotium.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import dev.dotopia.gameplay.dotium.client.TorchBeam.Edge;
import dev.dotopia.gameplay.dotium.client.TorchBeam.Node;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

import java.util.Arrays;

import static java.lang.Math.*;

/** Camera-facing additive strips. The two profiles store max(E) in alpha and E/max(E) in RGB. */
final class TorchRibbon {
	private static final int[] BEAM = {0xf7cff2ff, 0xd5ccf1ff, 0x6ab8e9ff, 0x279bbcff, 0x009bbcff};
	private static final int[] MOTE = {0xffd0f3ff, 0xe5cef2ff, 0x87c2edff, 0x1f97dcff, 0x0097dcff};
	private static final double[] U = {-1, -.6, -.3, -.12, 0, .12, .3, .6, 1};
	private static final double[] ENDS = {.1, .25, .4};
	private static final double[] RAYS = {.26, .06, 0, -.06, -.26, -.06, 0, .06};

	// Reuse one depth profile for the beam, spark and motes at the same camera angle.
	private final double[] depth = new double[98], column = new double[98], barrier = new double[98];
	private final double[] stops = new double[112];
	private final Vector3f right = new Vector3f(), up = new Vector3f();
	private final Row first = new Row(), second = new Row();
	private PoseStack.Pose pose;
	private VertexConsumer out, core;
	private Edge current;
	private Vec3 camera, start, axis, side;
	private double time, breath, length, lo, hi, pixel;

	private final BlockPos.MutableBlockPos sample = new BlockPos.MutableBlockPos();
	private ClientLevel level;

	void begin(ClientLevel level, CameraRenderState state, PoseStack.Pose pose, double time) {
		this.level = level;
		this.pose = pose;
		this.time = time;
		camera = state.pos;
		pixel = 2.0 / (net.minecraft.client.Minecraft.getInstance().gameRenderer.mainRenderTarget().height
				* abs(state.projectionMatrix.m11()));
		right.set(1, 0, 0).rotate(state.orientation);
		up.set(0, 1, 0).rotate(state.orientation);
		breath = .9 + .1 * cos(TAU * time / 48);
	}

	void emit(VertexConsumer vertices, VertexConsumer coreVertices, Edge[] edges) {
		core = coreVertices;
		out = vertices;
		for (Edge edge : edges) {
			if (edge == null) break;
			link(edge);
		}
		// Combine arrivals at a fork; emit its crystal only once.
		for (int i = 0; i < edges.length && edges[i] != null; i++) {
			star(edges[i].older);
			star(edges[i].newer);
			edges[i] = null;
		}
		out = core = null;
		level = null;
		current = null;
	}

	private void link(Edge edge) {
		current = edge;
		length = edge.length;
		start = edge.older.point.subtract(camera);
		axis = edge.axis;
		if (edge.wet) sampleDepth();
		// Reverse the lateral axis for the front-face winding of the additive pass.
		side = start.cross(axis).normalize();
		double age = max(0, time - edge.start);
		double fade = breath;
		boolean growing = edge.removed < 0 && age < 14;
		lo = growing ? length * remaining(age / 14) : 0;
		hi = length;
		if (edge.removed >= 0) {
			double left = remaining((time - edge.removed) / 10);
			if (edge.lostSource) hi = length * left;
			else lo = length * (1 - left);
			fade *= left;
		} else {
			edge.older.lit = edge.newer.lit = true;
			if (!growing) edge.older.arrival += 1.4 * exp(-(age - 14) / 5);
		}
		if (hi - lo < .05) return;

		int n = 0;
		stops[n++] = lo;
		stops[n++] = hi;
		double step = edge.wet ? .25 : 1;
		for (double s = ceil(lo / step) * step; s < hi; s += step) stops[n++] = s;
		for (double end : ENDS) {
			stops[n++] = end;
			stops[n++] = length - end;
		}
		if (lo > 0) {
			stops[n++] = lo + .15;
			stops[n++] = lo + .3;
		}
		if (hi < length) {
			stops[n++] = hi - .15;
			stops[n++] = hi - .3;
		}
		Arrays.sort(stops, 0, n);
		strip(n, fade, 0, 0);

		for (double s = length - (.12 * time + edge.phase) % 3.2; s > lo; s -= 3.2) {
			if (s >= hi) continue;
			mote(s, .22, fade);
			if (edge.removed < 0) edge.older.arrival += exp(-square(s / .45));
		}
		if (growing) {
			// Let the leading spark taper ahead of the strip instead of slicing it through its peak.
			double front = lo;
			lo = max(0, front - .3);
			mote(front, .3, 1);
		}
	}

	private void mote(double center, double sigma, double amplitude) {
		for (int i = 0; i <= 12; i++) stops[i] = clamp(center + (i - 6) * .5 * sigma, lo, hi);
		strip(13, amplitude, center, sigma);
	}

	private void strip(int count, double amplitude, double center, double sigma) {
		boolean mote = sigma > 0;
		int[] profile = mote ? MOTE : BEAM;
		Row prev = first, next = second;
		double last = -1;
		for (int i = 0; i < count; i++) {
			double s = stops[i];
			if (s < lo || s > hi || s == last) continue;
			double alpha = amplitude * smooth((s - .1) / .3) * smooth((length - s - .1) / .3);
			if (mote) alpha *= exp(-square((s - center) / sigma)) * (lo > 0 ? smooth((s - lo) / .3) : 1);
			else {
				if (lo > 0) alpha *= smooth((s - lo) / .3);
				if (hi < length) alpha *= smooth((hi - s) / .3);
			}
			next.set(s, alpha, mote);
			if (last >= 0) {
				if (!mote && !current.wet && (prev.coreWidth() > 0 || next.coreWidth() > 0)) {
					prev.coreVertex(-1);
					prev.coreVertex(1);
					next.coreVertex(1);
					next.coreVertex(-1);
				}
				for (int j = 0; j < 8; j++) {
					prev.vertex(j, profile);
					prev.vertex(j + 1, profile);
					next.vertex(j + 1, profile);
					next.vertex(j, profile);
				}
			}
			last = s;
			Row swap = prev;
			prev = next;
			next = swap;
		}
	}

	// Sample on a fixed grid so moving motes never choose a different surface from the beam.
	private void sampleDepth() {
		for (int i = 0; i <= ceil(length * 4); i++) {
			double s = min(length, i * .25);
			depth[i] = column[i] = 0;
			barrier[i] = Double.POSITIVE_INFINITY;
			long cell = Long.MIN_VALUE;
			boolean inWater = false;
			double x = start.x + axis.x * s, y = start.y + axis.y * s, z = start.z + axis.z * s;
			double distance = sqrt(x*x + y*y + z*z);
			for (double d = 0; d < min(12, distance - .25); d += .125) {
				double f = 1 - d / distance;
				sample.set(camera.x + x*f, camera.y + y*f, camera.z + z*f);
				// A dry point just beyond the surface can still be viewed through the cascade.
				if (sample.asLong() != cell) {
					cell = sample.asLong();
					var state = level.getBlockState(sample);
					if (state.isSolidRender()) {
						barrier[i] = d;
						break;
					}
					inWater = state.getFluidState().is(FluidTags.WATER);
				}
				if (inWater) {
					depth[i] = d + .125;
					column[i] += .125;
				}
			}
		}
	}

	private final class Row {
		double x, y, z, radius, strength, water;

		void set(double s, double alpha, boolean mote) {
			x = start.x + axis.x * s;
			y = start.y + axis.y * s;
			z = start.z + axis.z * s;
			radius = max(.09, .0034 * sqrt(x*x + y*y + z*z)) * (mote ? 1.5 : 1);
			strength = alpha;
			water = 0;
			if (!current.wet) return;

			// Blend optical properties across the interface, independently of the depth correction.
			int end = (int)ceil(length * 4);
			double total = 0, thickness = 0, clearance = 0, limit = Double.POSITIVE_INFINITY;
			for (int i = max(0, (int)(s * 4) - 3); i <= min(end, (int)(s * 4) + 4); i++) {
				double offset = abs(s - i * .25);
				double weight = smooth(1 - offset / .75);
				total += weight;
				// Never borrow a neighboring sample's projection through an opaque foreground block.
				if (offset <= .3) limit = min(limit, barrier[i]);
				water += weight * max(current.immersion(i * .25), smooth(column[i] / 1.25));
				thickness += weight * column[i];
				// Cover both edges of the halo on sloping water, including the first dry row.
				clearance = max(clearance, depth[i] * smooth((.85 - offset) / .35));
			}
			water /= total;
			radius *= 1 + .32 * water;
			strength *= (1 - .44 * water) * (.45 + .55 * exp(-.22 * thickness / total));
			double distance = sqrt(x*x + y*y + z*z);
			if (clearance <= 0 || distance <= .35) return;
			double shift = min(clearance + .12, min(distance - .25, max(0, limit - .125)));
			double scale = 1 - shift / distance;
			x *= scale;
			y *= scale;
			z *= scale;
			radius *= scale;
		}

		// Only dry links have a depth-writing line. Keep it just behind
		// the additive strip to avoid self-occlusion when the two meshes round differently.
		double coreWidth() {
			double minimum = .65 * pixel * sqrt(x*x + y*y + z*z);
			return max(radius * .16, minimum) * smooth(strength / .7);
		}

		void coreVertex(int sign) {
			double offset = sign * coreWidth();
			core.addVertex(pose, (float)(x * 1.0002 + side.x * offset),
					(float)(y * 1.0002 + side.y * offset), (float)(z * 1.0002 + side.z * offset))
					.setColor(0xff7296ae).setUv(.5f, .5f)
					.setOverlay(net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY)
					.setLight(0xf000f0).setNormal(pose, 0, 1, 0);
		}

		void vertex(int i, int[] profile) {
			int color = profile[abs(i - 4)];
			if (water > 0) {
				int red = (int)((color >> 16 & 255) * (1 - .55 * water));
				int green = (int)((color >> 8 & 255) * (1 - .12 * water));
				color = (color & 0xff0000ff) | red << 16 | green << 8;
			}
			double offset = U[i] * radius;
			point(x + side.x * offset, y + side.y * offset, z + side.z * offset,
					(color & 0xffffff) | (int)round((color >>> 24) * strength) << 24);
		}
	}

	private void star(Node node) {
		if (!node.lit) return;
		int color = 0xe8fcff | (int)(255 * min(1, .3 * breath + .9 * node.arrival)) << 24;
		Vec3 p = node.point.subtract(camera);
		for (int i = 0; i < 8; i++) {
			point(p.x, p.y, p.z, color);
			ray(p, i);
			ray(p, (i + 1) % 8);
			point(p.x, p.y, p.z, color);
		}
		node.lit = false;
		node.arrival = 0;
	}

	private void ray(Vec3 p, int i) {
		double x = RAYS[i], y = RAYS[(i + 6) % 8];
		point(p.x + right.x*x + up.x*y, p.y + right.y*x + up.y*y, p.z + right.z*x + up.z*y, 0xe8fcff);
	}

	private void point(double x, double y, double z, int color) {
		out.addVertex(pose, (float)x, (float)y, (float)z).setColor(color);
	}

	private static double remaining(double t) {
		double x = 1 - clamp(t, 0, 1);
		return x*x*x;
	}

	private static double smooth(double t) {
		double x = clamp(t, 0, 1);
		return x*x*(3 - 2*x);
	}

	private static double square(double x) { return x*x; }
}
