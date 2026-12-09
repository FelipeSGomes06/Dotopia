package dev.dotopia;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonObject;
import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.command.v2.ClientCommandRegistrationCallback;
import net.fabricmc.fabric.api.client.command.v2.ClientCommands;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientLifecycleEvents;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keymapping.v1.KeyMappingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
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

		ClientCommandRegistrationCallback.EVENT.register((dispatcher, ctx) -> dispatcher.register(
				ClientCommands.literal("dotopia").then(ClientCommands.argument("mensagem", StringArgumentType.greedyString())
						.executes(c -> {
							Session s = session;
							if (s == null) {
								c.getSource().sendError(Component.literal("Dotopia: so funciona em um mundo single-player."));
								return 0;
							}
							return playerMessage(s, "text", StringArgumentType.getString(c, "mensagem")) ? 1 : 0;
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
		session = s;
		JsonObject d = s.toJson();
		d.remove("session_id");
		EVENTS.publish(s.id, "world.opened", d);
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
	}

	private static void clientTick(Minecraft mc) {
		Session s = session;
		// Position comes from the server tick; only the client knows it is paused (the server then stops ticking).
		if (s != null) s.snapshot = s.snapshot.withPaused(mc.isPaused());
		voice.clientTick(mc);
	}

	/** Typed (/dotopia) and transcribed text share one event. Dropped if its session has ended. Client thread. */
	static boolean playerMessage(Session s, String source, String raw) {
		Minecraft mc = Minecraft.getInstance();
		if (s != session || !s.active || mc.player == null) return false;
		String text;
		try {
			text = Action.cleanText(raw.length() > Action.MAX_TEXT ? raw.substring(0, Action.MAX_TEXT) : raw);
		} catch (IllegalArgumentException e) {
			return false;
		}
		JsonObject d = new JsonObject();
		d.addProperty("source", source);
		d.addProperty("text", text);
		d.addProperty("player", mc.player.getName().getString());
		EVENTS.publish(s.id, "player.message", d);
		mc.player.sendSystemMessage(Component.literal((source.equals("voice") ? "🎙 Voce -> Dot: " : "Voce -> Dot: ") + text).withStyle(ChatFormatting.GRAY));
		return true;
	}

	/** Client thread: show the line first, then try TTS; an audio failure never hides the reply. */
	static void say(Actions.Pending a, String text) {
		Minecraft mc = Minecraft.getInstance();
		if (a.session() != session || mc.player == null) {
			publishResult(a, null, "session_closed", "a sessao desta acao foi encerrada");
			return;
		}
		mc.player.sendSystemMessage(WorldOps.dotLine(text));
		JsonObject r = new JsonObject();
		r.addProperty("displayed", true);
		r.addProperty("tts", speech.speak(text));
		publishResult(a, r, null, null);
	}

	static void publishResult(Actions.Pending a, JsonObject result, String error, String message) {
		JsonObject d = new JsonObject();
		d.addProperty("request_id", a.requestId());
		d.addProperty("type", a.action().type());
		d.addProperty("ok", error == null);
		if (error == null) d.add("result", result);
		else {
			d.addProperty("error", error);
			d.addProperty("message", message);
		}
		EVENTS.publish(a.session().id, "action.result", d);
	}
}
