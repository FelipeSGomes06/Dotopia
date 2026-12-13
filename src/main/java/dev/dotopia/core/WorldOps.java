package dev.dotopia.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import dev.dotopia.network.DotSync;
import dev.dotopia.network.DotVitals;
import net.minecraft.ChatFormatting;
import net.minecraft.client.Minecraft;
import net.minecraft.client.server.IntegratedServer;
import net.minecraft.commands.CommandSource;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.permissions.LevelBasedPermissionSet;
import net.minecraft.world.level.block.BaseFireBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.GameMasterBlock;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockState;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Executes queued actions on the integrated server thread, a few per tick. */
final class WorldOps {
	private static final Set<String> DENY = Set.of(
			"minecraft:bedrock", "minecraft:barrier", "minecraft:light", "minecraft:structure_void",
			"minecraft:end_portal", "minecraft:end_portal_frame", "minecraft:end_gateway", "minecraft:nether_portal",
			"minecraft:reinforced_deepslate", "minecraft:moving_piston", "minecraft:piston_head");

	/** A validation failure reported back as action.result {ok:false}. */
	static final class Reject extends RuntimeException {
		final String code;

		Reject(String code, String message) {
			super(message, null, false, false);
			this.code = code;
		}
	}

	static void onServerTick(MinecraftServer server) {
		if (!(server instanceof IntegratedServer) || server != Minecraft.getInstance().getSingleplayerServer()) return;
		Session pending = DotopiaClient.pending;
		if (pending != null) {
			ServerPlayer pp = server.getPlayerList().getPlayer(pending.playerUuid);
			if (pp != null) DotopiaClient.promote(pending, pp);
		}
		Session s = DotopiaClient.session;
		ServerPlayer player = s != null && s.active ? server.getPlayerList().getPlayer(s.playerUuid) : null;
		if (player != null) {
			DotVitals previous = s.vitals;
			DotVitals current = DotSync.vitals(player);
			if (previous != current) {
				s.vitals = current;
				if (!previous.status().equals(current.status()) || current.seconds() < previous.seconds()
						|| current.seconds() == 35 * 60 || current.seconds() == 39 * 60) {
					JsonObject data = new JsonObject();
					data.add("hunger", s.hunger());
					DotopiaClient.EVENTS.publish(s.id, "dot.hunger", data);
				}
			}
			String dim = player.level().dimension().identifier().toString();
			s.snapshot = new Session.Snapshot(dim, player.getX(), player.getY(), player.getZ(), s.snapshot.paused());
			if (!dim.equals(s.cursorDimension)) {
				BlockPos p = player.blockPosition();
				s.moveCursor(dim, p.getX(), p.getY(), p.getZ());
			}
		}
		for (int i = 0; i < DotopiaClient.CONFIG.actions_per_tick; i++) {
			Actions.Pending a = DotopiaClient.ACTIONS.poll();
			if (a == null) return;
			if (a.session() != s || player == null) {
				DotopiaClient.publishResult(a, null, "session_closed", "a sessao desta acao foi encerrada");
				continue;
			}
			if (s.blocked(a.dot())) {
				DotopiaClient.publishResult(a, null, "dot_unavailable", "o Dot morreu de fome ou esta em reanimacao");
				continue;
			}
			if (a.action() instanceof Action.Say say) {
				// Everyone in the world sees the line; TTS belongs to the host's client thread, which publishes the result.
				server.getPlayerList().broadcastSystemMessage(dotLine(a.dot().name(), say.text()), false);
				Minecraft.getInstance().execute(() -> DotopiaClient.say(a, say.text()));
				continue;
			}
			try {
				DotopiaClient.publishResult(a, run(a.action(), player.level(), player, s, a.dot().name()), null, null);
			} catch (Reject r) {
				DotopiaClient.publishResult(a, null, r.code, r.getMessage());
			} catch (RuntimeException e) {
				DotopiaClient.LOG.error("Falha ao executar acao {}", a.action().type(), e);
				DotopiaClient.publishResult(a, null, "internal_error", "erro ao executar a acao");
			}
		}
	}

	private static JsonObject run(Action action, ServerLevel level, ServerPlayer player, Session s, String dotName) {
		return switch (action) {
			case Action.Inspect in -> inspect(level, player, s, in.radius());
			case Action.Move m -> {
				BlockPos pos = target(level, m.x(), m.y(), m.z());
				s.moveCursor(level.dimension().identifier().toString(), pos.getX(), pos.getY(), pos.getZ());
				JsonObject r = new JsonObject();
				r.add("cursor", s.cursorJson());
				r.addProperty("note", "cursor logico: posicao para a API, sem entidade ou caminhada");
				yield r;
			}
			case Action.PlaceBlock p -> {
				BlockPos pos = target(level, p.x(), p.y(), p.z());
				if (!level.getBlockState(pos).isAir()) throw new Reject("not_empty", "o prototipo so coloca blocos em espaco vazio (ar)");
				Block block = BuiltInRegistries.BLOCK.getOptional(Identifier.parse(p.blockId()))
						.orElseThrow(() -> new Reject("unknown_block", "bloco inexistente: " + p.blockId()));
				BlockState state = block.defaultBlockState();
				if (state.isAir() || denied(p.blockId(), state, level, pos)) throw new Reject("block_not_allowed", "bloco nao permitido: " + p.blockId());
				if (!state.canSurvive(level, pos)) throw new Reject("cannot_survive", "o bloco nao se sustenta nessa posicao");
				if (!level.setBlock(pos, state, Block.UPDATE_ALL)) throw new Reject("place_failed", "o mundo recusou a colocacao");
				JsonObject r = posJson(pos);
				r.addProperty("placed", p.blockId());
				yield r;
			}
			case Action.BreakBlock b -> {
				BlockPos pos = target(level, b.x(), b.y(), b.z());
				BlockState state = level.getBlockState(pos);
				if (state.isAir()) throw new Reject("already_empty", "nao ha bloco nessa posicao");
				String id = BuiltInRegistries.BLOCK.getKey(state.getBlock()).toString();
				if (denied(id, state, level, pos)) throw new Reject("block_not_allowed", "bloco protegido no prototipo: " + id);
				if (!level.destroyBlock(pos, false)) throw new Reject("break_failed", "o mundo recusou a remocao");
				JsonObject r = posJson(pos);
				r.addProperty("removed", id);
				yield r;
			}
			case Action.Command c -> command(level.getServer(), player, c.command(), dotName);
			case Action.Say say -> throw new IllegalStateException("say e tratado na thread do cliente");
		};
	}

	private static final int MAX_OUTPUT_LINES = 20;

	/**
	 * Runs as the host (so @s and ~ are the host) with gamemaster permission, whatever the world's cheats
	 * setting. Everyone sees the command in chat; its feedback comes back in the result, not the chat.
	 */
	private static JsonObject command(MinecraftServer server, ServerPlayer player, String cmd, String dotName) {
		if (!DotopiaClient.CONFIG.commands_enabled) throw new Reject("commands_disabled", "comandos desligados em config/dotopia.json (commands_enabled)");
		List<String> output = new ArrayList<>();
		CommandSource capture = new CommandSource() {
			public void sendSystemMessage(Component c) {
				if (output.size() < MAX_OUTPUT_LINES) output.add(c.getString());
			}
			public boolean acceptsSuccess() { return true; }
			public boolean acceptsFailure() { return true; }
			public boolean shouldInformAdmins() { return false; }
		};
		boolean[] ok = {false};
		int[] value = {0};
		CommandSourceStack source = player.createCommandSourceStack()
				.withSource(capture)
				.withPermission(LevelBasedPermissionSet.GAMEMASTER)
				.withCallback((success, result) -> { ok[0] = success; value[0] = result; });
		server.getPlayerList().broadcastSystemMessage(Component.literal("[" + dotName + "] /" + cmd).withStyle(ChatFormatting.DARK_GRAY), false);
		// Synchronous on the server thread: parse errors and failures arrive through capture, the outcome through the callback.
		server.getCommands().performPrefixedCommand(source, cmd);
		if (!ok[0]) throw new Reject("command_failed", output.isEmpty() ? "o comando falhou" : String.join(" | ", output));
		JsonObject r = new JsonObject();
		r.addProperty("command", cmd);
		r.addProperty("result", value[0]);
		JsonArray lines = new JsonArray();
		output.forEach(lines::add);
		r.add("output", lines);
		return r;
	}

	/** Bedrock, admin and unbreakable blocks, anything with a block entity (inventories/data), fluids and fire. */
	private static boolean denied(String id, BlockState state, ServerLevel level, BlockPos pos) {
		Block block = state.getBlock();
		return DENY.contains(id) || block instanceof GameMasterBlock || state.hasBlockEntity()
				|| state.getDestroySpeed(level, pos) < 0 || block instanceof LiquidBlock || block instanceof BaseFireBlock;
	}

	/** Shared bounds checks: build height, radius around any player in this dimension, already-loaded chunk (never force-loads). */
	private static BlockPos target(ServerLevel level, int x, int y, int z) {
		BlockPos pos = new BlockPos(x, y, z);
		if (level.isOutsideBuildHeight(y))
			throw new Reject("out_of_world_height", "y fora da altura do mundo (" + level.getMinY() + ".." + level.getMaxY() + ")");
		int r = DotopiaClient.CONFIG.max_radius;
		if (level.players().stream().noneMatch(pl -> pl.position().distanceToSqr(x + 0.5, y + 0.5, z + 0.5) <= (double) r * r))
			throw new Reject("out_of_range", "alvo a mais de " + r + " blocos de qualquer jogador nesta dimensao");
		if (!level.isLoaded(pos)) throw new Reject("chunk_not_loaded", "chunk nao carregado");
		return pos;
	}

	private static JsonObject inspect(ServerLevel level, ServerPlayer player, Session s, int radius) {
		JsonObject r = new JsonObject();
		r.addProperty("dimension", level.dimension().identifier().toString());
		JsonObject p = new JsonObject();
		p.addProperty("x", player.getX());
		p.addProperty("y", player.getY());
		p.addProperty("z", player.getZ());
		BlockPos bp = player.blockPosition();
		p.addProperty("block_x", bp.getX());
		p.addProperty("block_y", bp.getY());
		p.addProperty("block_z", bp.getZ());
		r.add("player", p);
		JsonArray players = new JsonArray();
		for (ServerPlayer o : level.getServer().getPlayerList().getPlayers()) {
			JsonObject j = posJson(o.blockPosition());
			j.addProperty("name", o.getName().getString());
			j.addProperty("dimension", o.level().dimension().identifier().toString());
			j.addProperty("host", o == player);
			players.add(j);
		}
		r.add("players", players);
		r.add("cursor", s.cursorJson());
		r.addProperty("paused", Minecraft.getInstance().isPaused());
		r.addProperty("max_radius", DotopiaClient.CONFIG.max_radius);
		r.addProperty("min_y", level.getMinY());
		r.addProperty("max_y", level.getMaxY());
		r.addProperty("radius", radius);
		JsonArray blocks = new JsonArray();
		int air = 0, unloaded = 0, outside = 0;
		BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
		for (int dx = -radius; dx <= radius; dx++)
			for (int dy = -radius; dy <= radius; dy++)
				for (int dz = -radius; dz <= radius; dz++) {
					m.set(s.cursorX + dx, s.cursorY + dy, s.cursorZ + dz);
					if (level.isOutsideBuildHeight(m.getY())) { outside++; continue; }
					if (!level.isLoaded(m)) { unloaded++; continue; }
					BlockState st = level.getBlockState(m);
					if (st.isAir()) { air++; continue; }
					JsonObject b = posJson(m);
					b.addProperty("block", BuiltInRegistries.BLOCK.getKey(st.getBlock()).toString());
					blocks.add(b);
				}
		r.add("blocks", blocks);
		r.addProperty("air", air);
		r.addProperty("unloaded", unloaded);
		r.addProperty("outside_height", outside);
		return r;
	}

	private static JsonObject posJson(BlockPos pos) {
		JsonObject o = new JsonObject();
		o.addProperty("x", pos.getX());
		o.addProperty("y", pos.getY());
		o.addProperty("z", pos.getZ());
		return o;
	}

	static Component dotLine(String name, String text) {
		return Component.literal("[" + name + "] ").withStyle(ChatFormatting.AQUA).append(Component.literal(text).withStyle(ChatFormatting.WHITE));
	}
}
