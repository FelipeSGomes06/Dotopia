package dev.dotopia.avatar;

import dev.dotopia.avatar.asset.AvatarAssetPaths;
import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.asset.AvatarResources;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.render.AvatarRenderer;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.phys.Vec3;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.concurrent.CompletableFuture;

/**
 * Optional visual subsystem: shows the companion's 3D avatar beside the host player in a single-player world.
 * A second client entrypoint, independent of {@code DotopiaClient}: any failure here is logged and switches the
 * avatar off, while the Companion Core (API, session, voice, actions) keeps running untouched.
 */
public final class AvatarClient implements ClientModInitializer {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	private static final String MOD_ID = "dotopia";
	/** Hover node height in the V1 rig (body centre above the ground origin), in asset units. */
	private static final double RIG_HOVER_HEIGHT = 0.75;
	private static final double BOB_AMPLITUDE = 0.04;
	private static final double BOB_SPEED = 0.08;

	private AvatarSettings settings;
	private AvatarLifecycle lifecycle;
	private AvatarFollower follower;
	private AvatarRenderer renderer;
	private volatile AvatarModel model;
	private volatile String failure;
	private int followedEntry = -1;

	@Override
	public void onInitializeClient() {
		try {
			settings = AvatarSettings.load(FabricLoader.getInstance().getConfigDir().resolve("dotopia-avatar.json"));
			lifecycle = new AvatarLifecycle(settings.enabled);
			follower = new AvatarFollower(RIG_HOVER_HEIGHT * settings.scale);
			if (!settings.enabled) {
				LOG.info("Avatar desligado em config/dotopia-avatar.json");
				return;
			}
			renderer = new AvatarRenderer();
			ClientPlayConnectionEvents.JOIN.register((handler, sender, mc) -> onJoin(mc));
			ClientPlayConnectionEvents.DISCONNECT.register((handler, mc) -> lifecycle.worldLeft());
			ClientTickEvents.END_CLIENT_TICK.register(this::onClientTick);
			LevelRenderEvents.COLLECT_SUBMITS.register(this::onCollectSubmits);
			LOG.info("Avatar ativo (escala {})", settings.scale);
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
		if (followedEntry != lifecycle.worldEntry()) {
			follower.reset();
			followedEntry = lifecycle.worldEntry();
		}
		if (mc.isPaused()) return;
		follower.tick(mc.player.getX(), mc.player.getY(), mc.player.getZ(), mc.player.getYRot());
	}

	private void startLoading(Minecraft mc) {
		lifecycle.loadStarted();
		AvatarResources resources = modResources();
		AvatarAppearance requested = settings.appearance.toAppearance();
		CompletableFuture.supplyAsync(() -> loadModel(resources, requested))
				.whenComplete((loaded, error) -> mc.execute(() -> {
					if (error == null) {
						model = loaded;
						lifecycle.loadSucceeded();
						LOG.info("Avatar carregado: {} ({} partes, {} triangulos)", loaded.appearance(), loaded.parts().size(), loaded.triangleCount());
					} else {
						Throwable cause = error.getCause() != null ? error.getCause() : error;
						failure = cause.getMessage();
						lifecycle.loadFailed();
						LOG.error("Avatar desativado: nao foi possivel carregar os assets. O Dotopia segue normalmente.", cause);
						if (mc.player != null)
							mc.player.sendSystemMessage(Component.literal("Dotopia: avatar indisponivel (" + failure + ").").withStyle(ChatFormatting.YELLOW));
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
		AvatarModel m = model;
		if (m == null || !lifecycle.shouldRender()) return;
		Minecraft mc = Minecraft.getInstance();
		if (mc.level == null) return;
		try {
			AvatarFollower.Placement p = follower.placement(ctx.levelState().worldPartialTicks);
			if (p == null) return;
			double bob = Math.sin((ctx.levelState().gameTime + ctx.levelState().worldPartialTicks) * BOB_SPEED) * BOB_AMPLITUDE;
			Vec3 camera = ctx.levelState().cameraRenderState.pos;
			double centreY = p.y() + RIG_HOVER_HEIGHT * settings.scale;
			int light = LightCoordsUtil.getLightCoords(mc.level, BlockPos.containing(p.x(), centreY, p.z()));
			// The companion turns to look at the camera, so its face reads in first and third person alike.
			float yaw = AvatarFollower.faceTowards(p.x(), p.z(), camera.x, camera.z);
			renderer.submit(ctx.submitNodeCollector(), ctx.poseStack(), m,
					p.x() - camera.x, p.y() + bob - camera.y, p.z() - camera.z, yaw, settings.scale, light);
		} catch (RuntimeException e) {
			lifecycle.renderFailed();
			failure = "erro de renderizacao";
			LOG.error("Avatar desativado apos erro de renderizacao. O Dotopia segue normalmente.", e);
		}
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
