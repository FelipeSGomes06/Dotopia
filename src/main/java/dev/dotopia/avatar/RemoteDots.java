package dev.dotopia.avatar;

import dev.dotopia.network.DotSync;
import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.animation.CompanionBehavior;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.render.AvatarRenderTypes;
import dev.dotopia.avatar.render.AvatarRenderer;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

/**
 * The other players' Dots, as their owners configured them ({@link DotSync}). Each follows its owner with the same
 * follower as the local Dot and idles; the Core's activity (speech, actions) only drives the local Dot. Client thread.
 */
final class RemoteDots {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	/** Ids from another client only pass a format check, so bound the cache instead of trusting the catalog. */
	private static final int MAX_CACHED_MODELS = 32;

	private final Map<UUID, DotSync.Look> looks = new HashMap<>();
	private final Map<UUID, Remote> shown = new HashMap<>();
	/** Few combinations exist (catalog-bound), so models are loaded once per look and shared. */
	private final Map<AvatarAppearance, CompletableFuture<AvatarModel>> models = new HashMap<>();
	private final AvatarClient.WorldSpace space = new AvatarClient.WorldSpace();
	private final AvatarFollower.Offsets offsets;

	private static final class Remote {
		final DotSync.Look look;
		final AvatarFollower follower;
		final CompletableFuture<AvatarModel> model;
		final CompanionBehavior.Input input = new CompanionBehavior.Input();
		Player owner;
		AvatarRenderer renderer;
		AvatarPose pose;
		AvatarAnimator animator;

		Remote(DotSync.Look look, AvatarFollower follower, CompletableFuture<AvatarModel> model) {
			this.look = look;
			this.follower = follower;
			this.model = model;
		}
	}

	RemoteDots(AvatarFollower.Offsets offsets) {
		this.offsets = offsets;
	}

	void update(UUID player, DotSync.Look look) {
		if (look.valid()) looks.put(player, look);
	}

	void clear() {
		looks.clear();
		shown.clear();
		models.clear();
	}

	void tick(Minecraft mc) {
		space.level = mc.level;
		Map<UUID, Player> present = new HashMap<>();
		for (Player p : mc.level.players())
			if (p != mc.player && !p.isSpectator() && looks.containsKey(p.getUUID())) present.put(p.getUUID(), p);
		shown.keySet().retainAll(present.keySet());
		present.forEach((id, p) -> {
			DotSync.Look look = looks.get(id);
			Remote r = shown.get(id);
			if (r == null || !r.look.equals(look)) {
				r = new Remote(look, new AvatarFollower(offsets, AvatarClient.RIG_HOVER_HEIGHT * look.scale(),
						AvatarFollower.Extent.ofScale(look.scale())), model(look));
				shown.put(id, r);
			}
			if (r.owner != p) {
				r.follower.reset();
				r.owner = p;
			}
			r.follower.tick(p.getX(), p.getY(), p.getZ(), p.getYRot(), p.getEyeHeight(), space);
		});
	}

	void submit(Minecraft mc, LevelSubmitContext ctx) {
		float partial = ctx.levelState().worldPartialTicks;
		double seconds = (ctx.levelState().gameTime + partial) / PlayerStillness.TICKS_PER_SECOND;
		Vec3 camera = ctx.levelState().cameraRenderState.pos;
		for (Remote r : shown.values()) {
			AvatarModel m = r.model.getNow(null);
			if (m == null) continue;
			if (r.renderer == null || r.renderer.model() != m) {
				r.renderer = new AvatarRenderer(m, AvatarRenderTypes.create(m.fuzzy()));
				r.pose = new AvatarPose(m);
				r.animator = new AvatarAnimator(m, new Random());
			}
			AvatarFollower.Placement p = r.follower.placement(partial);
			if (p == null) continue;
			if (RevivalPose.submit(r.owner, ctx, p, r.look.scale(), r.animator, r.pose, r.renderer, seconds)) continue;
			if (DefensePose.submit(r.owner, ctx, p, r.look.scale(), r.animator, r.pose, r.renderer, seconds)) continue;
			double centreY = p.y() + AvatarClient.RIG_HOVER_HEIGHT * r.look.scale();
			CompanionBehavior.Input in = r.input;
			in.state = ActivityState.IDLE;
			double cos = Math.cos(p.yaw()), sin = Math.sin(p.yaw());
			Vec3 eyes = r.owner.getEyePosition(partial);
			float[] look = AvatarClient.direction(eyes.x - p.x(), eyes.y - centreY, eyes.z - p.z(), cos, sin);
			in.playerYaw = look[0];
			in.playerPitch = look[1];
			in.speedForward = (float) (p.velocityX() * sin + p.velocityZ() * cos);
			in.speedSide = (float) (p.velocityX() * cos - p.velocityZ() * sin);
			r.animator.update(seconds, r.pose, in);
			int light = LightCoordsUtil.getLightCoords(mc.level, BlockPos.containing(p.x(), centreY, p.z()));
			r.renderer.submit(ctx.submitNodeCollector(), ctx.poseStack(), r.pose,
					p.x() - camera.x, p.y() - camera.y, p.z() - camera.z, p.yaw(), r.look.scale(), light);
		}
	}

	private CompletableFuture<AvatarModel> model(DotSync.Look look) {
		AvatarAppearance a = new AvatarAppearance(look.body(), look.color(), look.eyes(), look.material(), look.accessory());
		if (models.size() >= MAX_CACHED_MODELS && !models.containsKey(a))
			models.values().removeIf(f -> shown.values().stream().noneMatch(r -> r.model == f));
		return models.computeIfAbsent(a, k -> CompletableFuture
				.supplyAsync(() -> AvatarClient.loadModel(AvatarClient.modResources(), k))
				.whenComplete((m, e) -> {
					if (e != null) LOG.warn("Avatar: Dot de outro jogador indisponivel ({})", e.getMessage());
				}));
	}
}
