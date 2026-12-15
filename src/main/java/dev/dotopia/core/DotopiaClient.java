package dev.dotopia.core;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import dev.dotopia.network.DotSync;
import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.server.IntegratedServer;
import net.minecraft.commands.Commands;
// 26.x server commands only accept Minecraft's serializable argument wrappers, not raw Brigadier types.
import net.minecraft.commands.arguments.StringArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.UUID;

/**
 * Dotopia prototype: the Dot is only a logical identity driven over a local REST API.
 * Client-only mod; world access happens on the integrated server thread.
 */
public final class DotopiaClient implements ClientModInitializer {
	public static final Logger LOG = LoggerFactory.getLogger("dotopia");
	static final Gson GSON = new GsonBuilder().disableHtmlEscaping().serializeNulls().create();
	static final String INSTANCE_ID = UUID.randomUUID().toString();

	static Config CONFIG;
	static EventLog EVENTS;
	static Actions ACTIONS;
	static volatile Session session;
	/** Created on join; becomes {@link #session} on the first server tick that sees the player. */
	static volatile Session pending;

	private static ApiServer api;
	private static String apiError;
	private static Speech speech;
	private static VoiceInput voice;
	private static Bridge bridge;

	@Override
	public void onInitializeClient() {
		CONFIG = Config.load(FabricLoader.getInstance().getConfigDir().resolve("dotopia.json"));
		EVENTS = new EventLog(CONFIG.event_buffer);
		ACTIONS = new Actions(CONFIG.queue_capacity);

		api = new ApiServer(CONFIG);
		apiError = api.start();
		if (apiError == null) LOG.info("Dotopia API em http://127.0.0.1:{} (token em config/dotopia.json)", CONFIG.port);
		else LOG.error("Dotopia API desligada: {}. O jogo segue normalmente.", apiError);

		bridge = new Bridge(CONFIG);
		// Without our own local API the bridge would forward to whatever else holds the port.
		if (apiError == null) bridge.start();

		speech = new Speech(CONFIG.tts);
		speech.init();

		KeyMapping.Category category = KeyMapping.Category.register(Identifier.fromNamespaceAndPath("dotopia", "main"));
		KeyMapping pushToTalk = KeyMappingHelper.registerKeyMapping(new KeyMapping("key.dotopia.push_to_talk", InputConstants.KEY_V, category));
		voice = new VoiceInput(CONFIG.voice, pushToTalk);

		// A server command on the host's integrated server, so LAN visitors (even without the mod) can talk to the Dot.
		CommandRegistrationCallback.EVENT.register((dispatcher, ctx, env) -> dispatcher.register(
				Commands.literal("dotopia").then(Commands.argument("mensagem", StringArgument.greedyString())
						.executes(c -> {
							ServerPlayer p = c.getSource().getPlayer();
							Session s = session;
							if (p == null || s == null || c.getSource().getServer() != Minecraft.getInstance().getSingleplayerServer()) {
								c.getSource().sendFailure(Component.literal("Dotopia: o Dot ainda nao esta pronto neste mundo."));
								return 0;
							}
							return playerMessage(c.getSource().getServer(), s, p, "text", StringArgument.getString(c, "mensagem")) ? 1 : 0;
						}))));

		ClientPlayConnectionEvents.JOIN.register((handler, sender, mc) -> openSession(mc));
		ClientPlayConnectionEvents.DISCONNECT.register((handler, mc) -> closeSession("disconnect"));
		ClientLifecycleEvents.CLIENT_STOPPING.register(mc -> {
			closeSession("client_stopping");
			bridge.stop();
			api.stop();
			voice.shutdown();
			speech.shutdown();
		});
		ClientTickEvents.END_CLIENT_TICK.register(DotopiaClient::clientTick);
		ServerTickEvents.END_SERVER_TICK.register(WorldOps::onServerTick);
	}

	private static void openSession(Minecraft mc) {
		// Only the local player's own single-player world; multiplayer servers never get a session.
		if (!mc.hasSingleplayerServer() || mc.player == null) return;
		closeSession("replaced");
		pending = new Session(mc.player.getUUID(), mc.getSingleplayerServer().getWorldData().getLevelName(),
				new Session.Snapshot(mc.player.level().dimension().identifier().toString(), mc.player.getX(), mc.player.getY(), mc.player.getZ(), false));

		if (apiError != null) mc.player.sendSystemMessage(Component.literal("Dotopia: API desligada: " + apiError).withStyle(ChatFormatting.RED));
		if (bridge.configured() && !"conectada".equals(bridge.status))
			mc.player.sendSystemMessage(Component.literal("Dotopia: ponte com o Red " + bridge.status + ".").withStyle(ChatFormatting.YELLOW));
		String v = voice.unavailableReason();
		if (v != null) mc.player.sendSystemMessage(Component.literal("Dotopia: voz indisponivel (" + v + "). Use /dotopia <mensagem>.").withStyle(ChatFormatting.YELLOW));
		if (Boolean.FALSE.equals(speech.available) && CONFIG.tts.enabled)
			mc.player.sendSystemMessage(Component.literal("Dotopia: narracao indisponivel (" + speech.status + "). As respostas aparecem no chat.").withStyle(ChatFormatting.YELLOW));
	}

	/**
	 * Server thread. The client join fires before the player's position arrives, so world.opened waits
	 * until the integrated server has the player: its position is real and actions can run.
	 */
	static synchronized void promote(Session s, ServerPlayer player) {
		if (pending != s) return;
		pending = null;
		BlockPos bp = player.blockPosition();
		String dim = player.level().dimension().identifier().toString();
		s.moveCursor(dim, bp.getX(), bp.getY(), bp.getZ());
		s.snapshot = new Session.Snapshot(dim, player.getX(), player.getY(), player.getZ(), false);
		s.vitals = DotSync.vitals(player);
		s.level = DotSync.level(player);
		s.bindings = CONFIG.ponte;
		session = s;
		JsonObject d = s.toJson();
		d.remove("session_id");
		EVENTS.publish(s.id, "world.opened", d);
		CompanionActivity.publish(CompanionActivity.Kind.SESSION_STARTED, s.id);
	}

	/** Invalidates the session, fails its queued actions and drops any in-flight voice job. */
	private static synchronized void closeSession(String reason) {
		pending = null;
		Session s = session;
		if (s == null) return;
		s.active = false;
		session = null;
		voice.cancel();
		for (Actions.Pending p : ACTIONS.drain()) publishResult(p, null, "session_closed", "a sessao desta acao foi encerrada");
		JsonObject d = new JsonObject();
		d.addProperty("reason", reason);
		d.addProperty("level_name", s.levelName);
		EVENTS.publish(s.id, "world.closed", d);
		CompanionActivity.publish(CompanionActivity.Kind.SESSION_ENDED, s.id);
	}

	private static void clientTick(Minecraft mc) {
		Session s = session;
		// Position comes from the server tick; only the client knows it is paused (the server then stops ticking).
		if (s != null) s.snapshot = s.snapshot.withPaused(mc.isPaused());
		voice.clientTick(mc);
	}

	/** Client thread: the host's transcribed speech goes through the same server-side path as /dotopia. */
	static void voiceMessage(Session s, String text) {
		IntegratedServer server = Minecraft.getInstance().getSingleplayerServer();
		if (server == null) return;
		server.execute(() -> {
			ServerPlayer p = server.getPlayerList().getPlayer(s.playerUuid);
			if (p != null) playerMessage(server, s, p, "voice", text);
		});
	}

	/**
	 * Server thread. Typed (/dotopia, from any player in the world) and transcribed text share one event,
	 * echoed to everyone. Dropped if its session has ended.
	 */
	static boolean playerMessage(MinecraftServer server, Session s, ServerPlayer player, String source, String raw) {
		if (s != session || !s.active) return false;
		String text;
		try {
			text = Action.cleanText(raw.length() > Action.MAX_TEXT ? raw.substring(0, Action.MAX_TEXT) : raw);
		} catch (IllegalArgumentException e) {
			return false;
		}
		JsonObject d = new JsonObject();
		d.addProperty("source", source);
		d.addProperty("text", text);
		String name = player.getName().getString();
		d.addProperty("player", name);
		d.addProperty("host", player.getUUID().equals(s.playerUuid));
		d.add("hunger", s.hunger());
		try {
			d.add("surroundings", Surroundings.of(player));
		} catch (RuntimeException e) {
			// The message matters more than the scene: send it without surroundings.
			LOG.error("Falha ao montar surroundings", e);
		}
		EVENTS.publish(s.id, "player.message", d);
		CompanionActivity.publish(CompanionActivity.Kind.PLAYER_MESSAGE, s.id);
		server.getPlayerList().broadcastSystemMessage(
				Component.literal((source.equals("voice") ? "🎙 " : "") + name + " -> Dot: " + text).withStyle(ChatFormatting.GRAY), false);
		return true;
	}

	/** Client thread: the server already showed the line to everyone; TTS plays only on this PC. */
	static void say(Actions.Pending a, String text) {
		JsonObject r = new JsonObject();
		r.addProperty("displayed", true);
		String tts = speech.speak(text);
		r.addProperty("tts", tts);
		CompanionActivity.publish(CompanionActivity.Kind.LINE_SHOWN, a.session().id, a.dot().id(), a.action().type(), "queued".equals(tts), null, text.length());
		publishResult(a, r, null, null);
	}

	static void publishResult(Actions.Pending a, JsonObject result, String error, String message) {
		JsonObject d = new JsonObject();
		d.addProperty("request_id", a.requestId());
		d.addProperty("dot", a.dot().id());
		d.addProperty("type", a.action().type());
		d.addProperty("ok", error == null);
		d.add("hunger", a.session().hunger(a.dot()));
		if (error == null) d.add("result", result);
		else {
			d.addProperty("error", error);
			d.addProperty("message", message);
		}
		EVENTS.publish(a.session().id, "action.result", d);
		CompanionActivity.publish(CompanionActivity.Kind.ACTION_FINISHED, a.session().id, a.dot().id(), a.action().type(), error == null,
				CompanionActivity.targetOf(a.action(), a.session().snapshot.dimension()), 0);
	}
}
