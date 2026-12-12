package dev.dotopia.avatar;

import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.asset.AvatarAssetPaths;
import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.asset.AvatarResources;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.render.AvatarRenderTypes;
import dev.dotopia.avatar.render.AvatarRenderer;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Random;
import java.util.concurrent.CompletableFuture;

/**
 * Optional visual subsystem: shows the companion's 3D avatar beside the host player in a single-player world.
 * A second client entrypoint, independent of {@code DotopiaClient}: any failure here is logged and switches the
 * avatar off, while the Companion Core (API, session, voice, actions) keeps running untouched.
 *
 * <p>Threads: assets load on a worker; everything else (tick, pose, submit) runs on the client thread, which in
 * Minecraft is also the render thread.
 */
public final class AvatarClient implements ClientModInitializer {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	private static final String MOD_ID = "dotopia";
	/** Hover node height in the V1 rig (body centre above the ground origin), in asset units. */
	private static final double RIG_HOVER_HEIGHT = 0.75;
	/** A companion left alone this long relaxes (closes its eyes) until the player moves again. */
	private static final double RELAX_AFTER_STILL_SECONDS = 15.0;
	/** {@code -Ddotopia.avatar.profile=true}: logs the avatar's CPU cost per frame every {@value #PROFILE_FRAMES} frames. */
	private static final boolean PROFILE = Boolean.getBoolean("dotopia.avatar.profile");
	private static final int PROFILE_FRAMES = 1200;

	private AvatarSettings settings;
	private AvatarLifecycle lifecycle;
	private AvatarFollower follower;
	private final PlayerStillness stillness = new PlayerStillness();
	private volatile AvatarModel loadedModel;
	private AvatarRenderer renderer;
	private AvatarPose pose;
	private AvatarAnimator animator;
	private volatile String failure;
	private int followedEntry = -1;
	private ClientLevel followedLevel;
	private long profileNanos, profileMaxNanos;
	private int profileFrames;

	@Override
	public void onInitializeClient() {
		try {
			settings = AvatarSettings.load(FabricLoader.getInstance().getConfigDir().resolve("dotopia-avatar.json"));
			lifecycle = new AvatarLifecycle(settings.enabled);
			follower = new AvatarFollower(settings.placement.toOffsets(), RIG_HOVER_HEIGHT * settings.scale);
			if (!settings.enabled) {
				LOG.info("Avatar desligado em config/dotopia-avatar.json");
				return;
			}
			ClientPlayConnectionEvents.JOIN.register((handler, sender, mc) -> onJoin(mc));
			ClientPlayConnectionEvents.DISCONNECT.register((handler, mc) -> lifecycle.worldLeft());
			ClientTickEvents.END_CLIENT_TICK.register(this::onClientTick);
			LevelRenderEvents.COLLECT_SUBMITS.register(this::onCollectSubmits);
			LOG.info("Avatar ativo (escala {}, posicao {})", settings.scale, settings.placement.toOffsets());
		} catch (RuntimeException | LinkageError e) {
			LOG.error("Avatar desativado: falha ao iniciar o renderer. O Dotopia segue normalmente.", e);
		}
	}

	/** Same rule as the Core's sessions: only the local player's own single-player world. */
	private void onJoin(Minecraft mc) {
		if (!mc.hasSingleplayerServer()) {
			lifecycle.worldLeft();
			return;
		}
		lifecycle.worldEntered();
		String f = failure;
		if (f != null && mc.player != null)
			mc.player.sendSystemMessage(Component.literal("Dotopia: avatar indisponivel (" + f + ").").withStyle(ChatFormatting.YELLOW));
	}

	private void onClientTick(Minecraft mc) {
		if (lifecycle.shouldStartLoading()) startLoading(mc);
		if (!lifecycle.inWorld() || mc.player == null || mc.level == null) return;
		// A new world entry or a dimension change (new level instance) never reuses the previous follow state.
		if (followedEntry != lifecycle.worldEntry() || followedLevel != mc.level) {
			follower.reset();
			stillness.reset();
			followedEntry = lifecycle.worldEntry();
			followedLevel = mc.level;
		}
		if (mc.isPaused()) return;
		follower.tick(mc.player.getX(), mc.player.getY(), mc.player.getZ(), mc.player.getYRot());
		stillness.tick(mc.player.getX(), mc.player.getY(), mc.player.getZ(), mc.player.getYRot(), mc.player.getXRot());
		if (animator != null)
			animator.setTargetExpression(stillness.stillSeconds() >= RELAX_AFTER_STILL_SECONDS ? AvatarAnimator.Expression.RELAXED : AvatarAnimator.Expression.NEUTRAL);
	}

	private void startLoading(Minecraft mc) {
		lifecycle.loadStarted();
		AvatarResources resources = modResources();
		AvatarAppearance requested = settings.appearance.toAppearance();
		CompletableFuture.supplyAsync(() -> loadModel(resources, requested))
				.whenComplete((loaded, error) -> mc.execute(() -> {
					if (error == null) {
						loadedModel = loaded;
						lifecycle.loadSucceeded();
						LOG.info("Avatar carregado: {} ({} partes, {} triangulos, clipes {})", loaded.appearance(), loaded.parts().size(),
								loaded.triangleCount(), loaded.clips().keySet());
					} else {
						Throwable cause = error.getCause() != null ? error.getCause() : error;
						reportFailure(mc, cause.getMessage());
						lifecycle.loadFailed();
						LOG.error("Avatar desativado: nao foi possivel carregar os assets. O Dotopia segue normalmente.", cause);
					}
				}));
	}

	/**
	 * Worker thread. Loads the configured appearance; if it fails and differs from the catalog default,
	 * falls back to the default so one broken combination does not hide the companion.
	 */
	private static AvatarModel loadModel(AvatarResources resources, AvatarAppearance requested) {
		try {
			AvatarCatalog catalog = AvatarCatalog.load(resources);
			AvatarCatalog.Resolution resolution = catalog.resolve(requested);
			resolution.substitutions().forEach(note -> LOG.warn("Avatar: {}", note));
			AvatarModelLoader loader = new AvatarModelLoader(resources, catalog);
			try {
				return loader.load(resolution.appearance());
			} catch (Exception e) {
				if (resolution.appearance().equals(catalog.defaultAppearance())) throw e;
				LOG.warn("Avatar: falha em {} ({}); usando a configuracao padrao", resolution.appearance(), e.getMessage());
				return loader.load(catalog.defaultAppearance());
			}
		} catch (Exception e) {
			throw new IllegalStateException(e.getMessage(), e);
		}
	}

	private void onCollectSubmits(LevelSubmitContext ctx) {
		AvatarModel m = loadedModel;
		if (m == null || !lifecycle.shouldRender()) return;
		Minecraft mc = Minecraft.getInstance();
		if (mc.level == null) return;
		try {
			long start = PROFILE ? System.nanoTime() : 0;
			if (renderer == null || renderer.model() != m) prepare(m);
			AvatarFollower.Placement p = follower.placement(ctx.levelState().worldPartialTicks);
			if (p == null) return;
			double seconds = (ctx.levelState().gameTime + ctx.levelState().worldPartialTicks) / PlayerStillness.TICKS_PER_SECOND;
			animator.update(seconds, pose);
			Vec3 camera = ctx.levelState().cameraRenderState.pos;
			double centreY = p.y() + RIG_HOVER_HEIGHT * settings.scale;
			int light = LightCoordsUtil.getLightCoords(mc.level, BlockPos.containing(p.x(), centreY, p.z()));
			renderer.submit(ctx.submitNodeCollector(), ctx.poseStack(), pose,
					p.x() - camera.x, p.y() - camera.y, p.z() - camera.z, p.yaw(), settings.scale, light);
			if (PROFILE) profile(System.nanoTime() - start);
		} catch (RuntimeException e) {
			lifecycle.renderFailed();
			reportFailure(mc, "erro de renderizacao");
			LOG.error("Avatar desativado apos erro de renderizacao. O Dotopia segue normalmente.", e);
		}
	}

	/** Adds this frame's pose + submit time and the previous frame's vertex writing (its callbacks have run by now). */
	private void profile(long frameNanos) {
		long total = frameNanos + renderer.takeEmitNanos();
		profileNanos += total;
		profileMaxNanos = Math.max(profileMaxNanos, total);
		if (++profileFrames < PROFILE_FRAMES) return;
		LOG.info("Avatar perfil: {} frames, CPU media {} us, maxima {} us ({} triangulos)", profileFrames,
				profileNanos / profileFrames / 1000, profileMaxNanos / 1000, loadedModel.triangleCount());
		profileNanos = profileMaxNanos = 0;
		profileFrames = 0;
	}

	/** Render thread: GPU-side resources and per-model animation state, created once per loaded model. */
	private void prepare(AvatarModel m) {
		AvatarRenderTypes types = AvatarRenderTypes.create(m.fuzzy());
		renderer = new AvatarRenderer(m, types);
		pose = new AvatarPose(m);
		animator = new AvatarAnimator(m, new Random());
		LOG.info("Avatar: sombreamento {}", types.matcap() ? "matcap (Smooth/Fuzzy/acessorios)" : "padrao do Minecraft (fallback)");
	}

	private void reportFailure(Minecraft mc, String reason) {
		failure = reason;
		if (mc.player != null)
			mc.player.sendSystemMessage(Component.literal("Dotopia: avatar indisponivel (" + reason + ").").withStyle(ChatFormatting.YELLOW));
	}

	/** Resources inside this mod (development folder or jar). */
	private static AvatarResources modResources() {
		return path -> {
			Path file = FabricLoader.getInstance().getModContainer(MOD_ID)
					.flatMap(c -> c.findPath(AvatarAssetPaths.RESOURCE_ROOT + path))
					.orElseThrow(() -> new IOException("avatar resource not found: " + path));
			return Files.readAllBytes(file);
		};
	}
}
