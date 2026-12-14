package dev.dotopia.avatar;

import net.minecraft.client.KeyMapping;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import com.mojang.blaze3d.platform.InputConstants;
import java.util.concurrent.CompletionException;
import java.util.concurrent.ForkJoinPool;
import dev.dotopia.core.CompanionActivity;
import dev.dotopia.network.DotSync;
import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.activity.ActivityTracker;
import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.animation.CompanionBehavior;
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
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelRenderEvents;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Random;
import java.util.concurrent.CompletableFuture;

/**
 * Optional visual subsystem: shows the companion's 3D avatar beside the player, and other players' Dots in a shared
 * world ({@link RemoteDots}, looks shared through {@link DotSync}).
 * A second client entrypoint, independent of {@code DotopiaClient}: any failure here is logged and switches the
 * avatar off, while the Companion Core (API, session, voice, actions) keeps running untouched.
 *
 * <p>Behaviour comes from the Core's observable activity ({@link CompanionActivity}: signals only, no conversation
 * text) through {@link ActivityTracker}; this class never calls into the Core otherwise.
 *
 * <p>Threads: assets load on a worker; everything else (signals, tick, pose, submit) runs on the client thread, which
 * in Minecraft is also the render thread. Collision checks run per tick (20/s), never per frame.
 */
public final class AvatarClient implements ClientModInitializer {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	private static final String MOD_ID = "dotopia";
	/** Hover node height in the V1 rig (body centre above the ground origin), in asset units. */
	static final double RIG_HOVER_HEIGHT = 0.75;
	/** {@code -Ddotopia.avatar.profile=true}: logs the avatar's CPU cost per frame every {@value #PROFILE_FRAMES} frames. */
	private static final boolean PROFILE = Boolean.getBoolean("dotopia.avatar.profile");
	private static final int PROFILE_FRAMES = 1200;
	/**
	 * {@code -Ddotopia.avatar.preview=LISTENING} (any {@link ActivityState}): a test fixture that holds that visual state
	 * whatever the Core does, to inspect a posture the current machine cannot trigger (no voice model installed, for
	 * instance). Simulated by definition; logged as such; never set in normal play.
	 */
	private static final ActivityState PREVIEW = previewState();

	private AvatarSettings settings;
	private Path settingsFile;
	private KeyMapping customize;
	private long modelRevision;
	private AvatarLifecycle lifecycle;
	private AvatarFollower follower;
	private RemoteDots remote;
	private final PlayerStillness stillness = new PlayerStillness();
	private ActivityTracker tracker;
	private final CompanionBehavior.Input behaviorInput = new CompanionBehavior.Input();
	private final WorldSpace space = new WorldSpace();
	/** Seconds of unpaused play in this game run: the clock of every activity timeout. */
	private double activitySeconds;
	private ActivityState shownState = ActivityState.IDLE;
	private ActivityTracker.Reaction pendingReaction;
	private LocalPlayer followedPlayer;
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
			settingsFile = FabricLoader.getInstance().getConfigDir().resolve("dotopia-avatar.json");
			settings = AvatarSettings.load(settingsFile);
			lifecycle = new AvatarLifecycle(settings.enabled);
			follower = new AvatarFollower(settings.placement.toOffsets(), RIG_HOVER_HEIGHT * settings.scale,
					AvatarFollower.Extent.ofScale(settings.scale));
		remote = new RemoteDots(settings.placement.toOffsets());
			tracker = new ActivityTracker(settings.companionDot);
			if (!settings.enabled) {
				LOG.info("Avatar desligado em config/dotopia-avatar.json");
				return;
			}
			CompanionActivity.attach(settings.companionDot);
			AvatarPreview.register();
			customize = KeyMappingHelper.registerKeyMapping(
					new KeyMapping("key.dotopia.customize", InputConstants.KEY_B,
							KeyMapping.Category.MISC));
			if (PREVIEW != null) LOG.warn("Avatar: PREVIA SIMULADA do estado {} (dotopia.avatar.preview); nao reflete o Core", PREVIEW);
			ClientPlayConnectionEvents.JOIN.register((handler, sender, mc) -> onJoin(mc));
			ClientPlayNetworking.registerGlobalReceiver(DotSync.Theirs.TYPE, (payload, ctx) -> remote.update(payload.player(), payload.look()));
			ClientPlayConnectionEvents.DISCONNECT.register((handler, mc) -> leaveWorld());
			ClientTickEvents.END_CLIENT_TICK.register(this::onClientTick);
			DefenseEffect.initialize();
			LevelRenderEvents.COLLECT_SUBMITS.register(this::onCollectSubmits);
			LOG.info("Avatar ativo (escala {}, posicao {})", settings.scale, settings.placement.toOffsets());
		} catch (RuntimeException | LinkageError e) {
			LOG.error("Avatar desativado: falha ao iniciar o renderer. O Dotopia segue normalmente.", e);
		}
	}

	/** Release the local world even if the player stays on the title screen indefinitely. */
	private void leaveWorld() {
		lifecycle.worldLeft();
		tracker.reset();
		follower.reset();
		remote.clear();
		stillness.reset();
		followedPlayer = null;
		followedLevel = null;
		space.level = null;
		pendingReaction = null;
		behaviorInput.reaction = null;
		shownState = ActivityState.IDLE;
		animator = null;
		renderer = null;
		pose = null;
	}

	/** Any world: the Dot is drawn locally; a server with the mod also shares it with the other players. */
	private void onJoin(Minecraft mc) {
		lifecycle.worldEntered();
		sendLook(settings.appearance.toAppearance());
		String f = failure;
		if (f != null && mc.player != null)
			mc.player.sendSystemMessage(Component.literal("Dotopia: avatar indisponivel (" + f + ").").withStyle(ChatFormatting.YELLOW));
	}

	private void onClientTick(Minecraft mc) {
		try {
			// Always drained, even paused or outside a world, so the bounded feed never holds stale facts.
			CompanionActivity.drain(s -> tracker.accept(s, activitySeconds));
			if (lifecycle.shouldStartLoading()) startLoading(mc);
			while (customize.consumeClick()) {
				if (lifecycle.inWorld() && mc.player != null && mc.gui.screen() == null)
					mc.gui.setScreen(new AppearanceScreen(this));
			}
			if (!lifecycle.inWorld() || mc.player == null || mc.level == null) return;
			// A new world entry, a dimension change (new level) or a respawn (new player) never reuses the follow state.
			if (followedEntry != lifecycle.worldEntry() || followedLevel != mc.level || followedPlayer != mc.player) {
				follower.reset();
				stillness.reset();
				followedEntry = lifecycle.worldEntry();
				followedLevel = mc.level;
				followedPlayer = mc.player;
			}
			if (mc.isPaused()) return;
			activitySeconds += 1.0 / PlayerStillness.TICKS_PER_SECOND;
			space.level = mc.level;
			follower.tick(mc.player.getX(), mc.player.getY(), mc.player.getZ(), mc.player.getYRot(), mc.player.getEyeHeight(), space);
			stillness.tick(mc.player.getX(), mc.player.getY(), mc.player.getZ(), mc.player.getYRot(), mc.player.getXRot());
			remote.tick(mc);
			ActivityState state = PREVIEW != null ? PREVIEW : tracker.state(activitySeconds, stillness.stillSeconds());
			if (state != shownState) {
				LOG.info("Avatar: atividade {} -> {}", shownState, state);
				shownState = state;
			}
			ActivityTracker.Reaction r = tracker.takeReaction();
			if (r != null) {
				pendingReaction = r;
				LOG.info("Avatar: reacao {}", r);
			}
		} catch (RuntimeException e) {
			// Behaviour is optional: drop it, keep the Core and the rest of the game running.
			lifecycle.renderFailed();
			LOG.error("Avatar desativado apos erro no comportamento. O Dotopia segue normalmente.", e);
		}
	}

	CompletableFuture<AppearanceEditor> openEditor(Minecraft mc) {
		AvatarResources resources = modResources();
		AvatarAppearance current = settings.appearance.toAppearance();
		return CompletableFuture.supplyAsync(() -> {
			try {
				return AvatarCatalog.load(resources);
			} catch (Exception e) {
				throw new CompletionException(e);
			}
		}).thenApplyAsync(catalog -> new AppearanceEditor(catalog, new AvatarModelLoader(resources, catalog),
				current, ForkJoinPool.commonPool(), mc), mc);
	}

	void saveEditor(AppearanceEditor editor) throws IOException {
		editor.save(settingsFile, settings, model -> {
			sendLook(model.appearance());
			modelRevision++;
			loadedModel = model;
			failure = null;
			lifecycle.loadSucceeded();
		});
	}

	/** Tells the world's server how this player's Dot looks; servers without the mod never get it. */
	private void sendLook(AvatarAppearance a) {
		if (!ClientPlayNetworking.canSend(DotSync.Mine.TYPE)) return;
		DotSync.Look look = new DotSync.Look(a.body(), a.color(), a.eyes(), a.material(), a.accessory(), settings.scale);
		if (look.valid()) ClientPlayNetworking.send(new DotSync.Mine(look));
	}

	private void startLoading(Minecraft mc) {
		lifecycle.loadStarted();
		long revision = modelRevision;
		AvatarResources resources = modResources();
		AvatarAppearance requested = settings.appearance.toAppearance();
		CompletableFuture.supplyAsync(() -> loadModel(resources, requested))
				.whenComplete((loaded, error) -> mc.execute(() -> {
					if (revision != modelRevision) return;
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
	static AvatarModel loadModel(AvatarResources resources, AvatarAppearance requested) {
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
		Minecraft mc = Minecraft.getInstance();
		if (mc.level == null || !lifecycle.inWorld() || mc.gui.screen() instanceof AppearanceScreen) return;
		try {
			remote.submit(mc, ctx);
		} catch (RuntimeException e) {
			remote.clear();
			LOG.error("Avatar: erro ao desenhar o Dot de outro jogador; ele some ate ser reenviado.", e);
		}
		AvatarModel m = loadedModel;
		if (m == null || !lifecycle.shouldRender()) return;
		try {
			long start = PROFILE ? System.nanoTime() : 0;
			if (renderer == null || renderer.model() != m) prepare(m);
			AvatarFollower.Placement p = follower.placement(ctx.levelState().worldPartialTicks);
			if (p == null) return;
			float partial = ctx.levelState().worldPartialTicks;
			double seconds = (ctx.levelState().gameTime + partial) / PlayerStillness.TICKS_PER_SECOND;
			if (mc.player == null || RevivalPose.submit(mc.player, ctx, p, settings.scale, animator, pose, renderer, seconds)
					|| DefensePose.submit(mc.player, ctx, p, settings.scale, animator, pose, renderer, seconds)) {
				pendingReaction = null;
				return;
			}
			double centreY = p.y() + RIG_HOVER_HEIGHT * settings.scale;
			fillBehaviorInput(mc, p, centreY, partial);
			animator.update(seconds, pose, behaviorInput);
			Vec3 camera = ctx.levelState().cameraRenderState.pos;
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

	/**
	 * What the behaviour layer needs this frame, in the avatar's model space (front +Z, its left +X): the activity
	 * state, where the player's eyes and the attended block are, and the companion's own velocity.
	 */
	private void fillBehaviorInput(Minecraft mc, AvatarFollower.Placement p, double centreY, float partial) {
		CompanionBehavior.Input in = behaviorInput;
		in.state = shownState;
		in.reaction = pendingReaction;
		pendingReaction = null;
		double cos = Math.cos(p.yaw()), sin = Math.sin(p.yaw());
		Vec3 eyes = mc.player != null ? mc.player.getEyePosition(partial) : new Vec3(p.x(), centreY, p.z());
		float[] look = direction(eyes.x - p.x(), eyes.y - centreY, eyes.z - p.z(), cos, sin);
		in.playerYaw = look[0];
		in.playerPitch = look[1];
		CompanionActivity.Target t = tracker.attention(activitySeconds);
		in.hasAttention = t != null && mc.level != null && t.dimension().equals(mc.level.dimension().identifier().toString());
		if (in.hasAttention) {
			float[] a = direction(t.x() + 0.5 - p.x(), t.y() + 0.5 - centreY, t.z() + 0.5 - p.z(), cos, sin);
			in.attentionYaw = a[0];
			in.attentionPitch = a[1];
		}
		in.speedForward = (float) (p.velocityX() * sin + p.velocityZ() * cos);
		in.speedSide = (float) (p.velocityX() * cos - p.velocityZ() * sin);
	}

	/** World direction → {yaw towards the model's +X, pitch up}, degrees, for a model turned by {@code yaw} about +Y. */
	static float[] direction(double dx, double dy, double dz, double cos, double sin) {
		double mx = dx * cos - dz * sin;
		double mz = dx * sin + dz * cos;
		return new float[] {(float) Math.toDegrees(Math.atan2(mx, mz)), (float) Math.toDegrees(Math.atan2(dy, Math.hypot(mx, mz)))};
	}

	/** Minecraft's own block collision shapes and ray casts, for {@link AvatarFollower}. Client thread. */
	static final class WorldSpace implements AvatarFollower.Space {
		ClientLevel level;

		@Override
		public boolean isFree(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
			return level.noBlockCollision(null, new AABB(minX, minY, minZ, maxX, maxY, maxZ));
		}

		@Override
		public boolean inSight(double ax, double ay, double az, double bx, double by, double bz) {
			return level.clip(new ClipContext(new Vec3(ax, ay, az), new Vec3(bx, by, bz), ClipContext.Block.COLLIDER,
					ClipContext.Fluid.NONE, CollisionContext.empty())).getType() == HitResult.Type.MISS;
		}
	}

	private static ActivityState previewState() {
		String v = System.getProperty("dotopia.avatar.preview");
		if (v == null || v.isBlank()) return null;
		try {
			return ActivityState.valueOf(v.trim().toUpperCase(java.util.Locale.ROOT));
		} catch (IllegalArgumentException e) {
			return null;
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
	static AvatarResources modResources() {
		return path -> {
			Path file = FabricLoader.getInstance().getModContainer(MOD_ID)
					.flatMap(c -> c.findPath(AvatarAssetPaths.RESOURCE_ROOT + path))
					.orElseThrow(() -> new IOException("avatar resource not found: " + path));
			return Files.readAllBytes(file);
		};
	}
}
