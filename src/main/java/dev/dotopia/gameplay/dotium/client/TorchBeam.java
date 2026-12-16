package dev.dotopia.gameplay.dotium.client;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.dotopia.client.DotiumRenderTypes;
import dev.dotopia.gameplay.dotium.TorchLink;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientBlockEntityEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.StagedVertexBuffer;
import net.minecraft.client.renderer.rendertype.PreparedRenderType;
import net.minecraft.client.renderer.state.level.CameraRenderState;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.core.BlockPos;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** Track synchronized edges on ticks. Only the closest visible ribbons enter the translucent pass. */
final class TorchBeam {
	private static final int LIMIT = 64;
	private final Map<BlockPos, Node> nodes = new HashMap<>();
	private final List<Edge> edges = new ArrayList<>();
	private final Edge[] visible = new Edge[LIMIT];
	private final TorchRibbon ribbon = new TorchRibbon();
	private final StagedVertexBuffer buffer = new StagedVertexBuffer(() -> "Dotium torches", 262144);
	private static final Identifier WHITE = Identifier.fromNamespaceAndPath("dotopia", "textures/avatar/white.png");
	private final StagedVertexBuffer core = new StagedVertexBuffer(() -> "Dotium torch cores", 65536);
	private PreparedRenderType coreType;
	private StagedVertexBuffer.ExecuteInfo coreInfo;
	private ClientLevel level;
	private boolean oit;
	private PreparedRenderType prepared;
	private StagedVertexBuffer.ExecuteInfo info;

	static void initialize() {
		new TorchBeam().register();
	}

	private void register() {
		ClientBlockEntityEvents.BLOCK_ENTITY_LOAD.register((entity, world) -> {
			if (entity instanceof TorchLink link) {
				switchLevel(world);
				nodes.put(link.getBlockPos(), new Node(link));
			}
		});
		ClientBlockEntityEvents.BLOCK_ENTITY_UNLOAD.register((entity, world) -> {
			if (world == level && entity instanceof TorchLink link) {
				Node node = nodes.get(link.getBlockPos());
				if (node != null && node.link == link) nodes.remove(link.getBlockPos());
			}
		});
		ClientTickEvents.END_CLIENT_TICK.register(mc -> {
			switchLevel(mc.level);
			if (level != null && !mc.isPaused()) update();
		});
		ClientLifecycleEvents.CLIENT_STOPPING.register(mc -> {
			core.close();
			buffer.close();
		});
		LevelRenderEvents.COLLECT_SUBMITS.register(ctx -> {
			if (edges.isEmpty()) return;
			var state = ctx.levelState();
			collect(state.cameraRenderState, ctx.poseStack().last(), level.getGameTime() + (double)state.worldPartialTicks);
		});
		// Keep dry sections in front of translucent backgrounds, as for the lantern.
		LevelRenderEvents.BEFORE_RENDER_PASS.register(ctx -> {
			if (visible[0] == null) return;
			var type = DotiumRenderTypes.additive();
			var draw = buffer.appendDraw(type.format(), type.primitiveTopology());
			var solid = RenderTypes.entityCutout(WHITE);
			var center = core.appendDraw(solid.format(), solid.primitiveTopology());
			ribbon.emit(buffer.getVertexBuilder(draw), core.getVertexBuilder(center), visible);
			core.upload();
			if (!center.isEmpty()) {
				core.requestIndexCount(center);
				coreType = solid.prepare();
				coreInfo = core.getExecuteInfo(center);
			}
			buffer.upload();
			if (draw.isEmpty()) return;
			buffer.requestIndexCount(draw);
			prepared = type.prepare();
			info = buffer.getExecuteInfo(draw);
		});
		// Write depth before clouds are composed. The wider glow must never occlude the scene.
		LevelRenderEvents.AFTER_OPAQUE_TERRAIN.register(ctx -> {
			if (coreInfo != null) coreType.drawFromBuffer(coreInfo, ctx.renderPass());
		});
		LevelRenderEvents.AFTER_TRANSLUCENT_TERRAIN.register(ctx -> {
			if (info == null || ctx.oitStage() == null) return;
			oit = true;
			prepared.drawFromBufferOit(info, ctx.oitStage(), ctx.renderPass());
		});
		// Without OIT the game composites clouds after translucent terrain. Draw once after that blit.
		LevelRenderEvents.END_MAIN.register(ctx -> {
			if (info != null && !oit) prepared.drawFromBuffer(info, ctx.renderPass());
		});
		LevelRenderEvents.AFTER_RENDER_PASS.register(ctx -> {
			oit = false;
			info = null;
			prepared = null;
			buffer.endFrame();
			coreInfo = null;
			coreType = null;
			core.endFrame();
		});
	}

	private void switchLevel(ClientLevel world) {
		if (level == world) return;
		level = world;
		nodes.clear();
		edges.clear();
		java.util.Arrays.fill(visible, null);
	}

	private void update() {
		long now = level.getGameTime();
		for (var it = edges.iterator(); it.hasNext();) {
			Edge edge = it.next();
			if (edge.removed >= 0) {
				if (now - edge.removed >= 10) it.remove();
				continue;
			}
			var link = edge.newer.link;
			boolean lostSource = nodes.get(link.getBlockPos()) != edge.newer;
			if (lostSource || nodes.get(link.previous()) != edge.older || link.linkedAt() != edge.tick) {
				edge.newer.outgoing = null;
				edge.removed = now;
				edge.lostSource = lostSource;
				if (!level.isLoaded(link.getBlockPos()) || !level.isLoaded(edge.older.link.getBlockPos())) it.remove();
			}
		}
		for (Node node : nodes.values()) {
			if (node.outgoing != null) continue;
			Node parent = nodes.get(node.link.previous());
			if (parent == null || parent == node || parent.point.distanceToSqr(node.point) > 24 * 24) continue;
			node.outgoing = new Edge(parent, node, now);
			edges.add(node.outgoing);
		}
	}

	private void collect(CameraRenderState camera, PoseStack.Pose pose, double time) {
		int range = Minecraft.getInstance().options.getEffectiveRenderDistance() * 16;
		int count = 0;
		for (Edge edge : edges) {
			double distance = edge.bounds.distanceToSqr(camera.pos);
			if (distance > range * range || !camera.cullFrustum.isVisible(edge.bounds)) continue;
			int i = count;
			while (i > 0 && distance < visible[i - 1].distance) {
				if (i < LIMIT) visible[i] = visible[i - 1];
				i--;
			}
			if (i == LIMIT) continue;
			edge.distance = distance;
			visible[i] = edge;
			if (count < LIMIT) count++;
		}
		for (int i = 0; i < count; i++) visible[i].sampleWater(level);
		if (count > 0) ribbon.begin(level, camera, pose.copy(), time);
	}

	static final class Node {
		final TorchLink link;
		final Vec3 point;
		Edge outgoing;
		double arrival;
		boolean lit;

		Node(TorchLink link) {
			this.link = link;
			this.point = link.crystal();
		}
	}

	static final class Edge {
		final Node older, newer;
		final long tick, start;
		final Vec3 axis;
		final AABB bounds;
		final double length, phase;
		double distance;
		long removed = -1;
		boolean lostSource;

		// Quarter-block samples are shared by the strip and its moving highlights.
		private final boolean[] water = new boolean[98];
		private long sampled = Long.MIN_VALUE;
		boolean wet;

		void sampleWater(ClientLevel level) {
			if (sampled == level.getGameTime()) return;
			sampled = level.getGameTime();
			wet = false;
			var pos = new BlockPos.MutableBlockPos();
			for (int i = 0; i <= Math.ceil(length * 4); i++) {
				double s = Math.min(length, i * .25);
				double y = older.point.y + axis.y * s;
				pos.set(older.point.x + axis.x * s, y, older.point.z + axis.z * s);
				var fluid = level.getFluidState(pos);
				water[i] = fluid.is(net.minecraft.tags.FluidTags.WATER) && y < pos.getY() + fluid.getHeight(level, pos);
				wet |= water[i];
			}
		}

		double immersion(double s) {
			if (!wet) return 0;
			int i = (int)(s * 4);
			double t = s * 4 - i;
			return (water[i] ? 1 - t : 0) + (water[i + 1] ? t : 0);
		}

		Edge(Node older, Node newer, long now) {
			this.older = older;
			this.newer = newer;
			tick = newer.link.linkedAt();
			// Allow all 14 ticks of growth on a fresh packet, but don't replay an old chunk on load.
			start = Math.abs(now - tick) < 14 ? now : tick;
			axis = newer.point.subtract(older.point).normalize();
			length = newer.point.distanceTo(older.point);
			bounds = new AABB(older.point, newer.point).inflate(.3);
			long hash = older.link.getBlockPos().asLong() * 31 + newer.link.getBlockPos().asLong();
			phase = (it.unimi.dsi.fastutil.HashCommon.mix(hash) & 65535) * (3.2 / 65536);
		}
	}
}
