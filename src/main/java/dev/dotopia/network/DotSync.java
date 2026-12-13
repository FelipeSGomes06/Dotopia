package dev.dotopia.network;

import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Pattern;

/**
 * Shares each player's Dot look through the world's server (the host's integrated server over LAN), so every
 * player sees everyone's Dot. Common code: no client classes. Clients without the mod simply never get the channel.
 */
public final class DotSync {
	private static final Pattern CATALOG_ID = Pattern.compile("[a-z0-9_]{1,64}");
	private static final int MAX_ID = 64;

	/** Catalog IDs and size of one Dot; ids outside the catalog are resolved to defaults by the receiving client. */
	public record Look(String body, String color, String eyes, String material, String accessory, float scale) {
		static Look read(FriendlyByteBuf b) {
			return new Look(b.readUtf(MAX_ID), b.readUtf(MAX_ID), b.readUtf(MAX_ID), b.readUtf(MAX_ID), b.readUtf(MAX_ID), b.readFloat());
		}

		void write(FriendlyByteBuf b) {
			for (String s : new String[] {body, color, eyes, material, accessory}) b.writeUtf(s, MAX_ID);
			b.writeFloat(scale);
		}

		/** Trust boundary: a friend's client chose these values. */
		public boolean valid() {
			for (String s : new String[] {body, color, eyes, material, accessory})
				if (s == null || !CATALOG_ID.matcher(s).matches()) return false;
			return Float.isFinite(scale) && scale >= 0.1f && scale <= 2.0f;
		}
	}

	/** Client → server: "this is my Dot". */
	public record Mine(Look look) implements CustomPacketPayload {
		public static final Type<Mine> TYPE = new Type<>(Identifier.fromNamespaceAndPath("dotopia", "dot_look"));
		static final StreamCodec<FriendlyByteBuf, Mine> CODEC =
				CustomPacketPayload.codec((p, b) -> p.look.write(b), b -> new Mine(Look.read(b)));

		@Override
		public Type<Mine> type() {
			return TYPE;
		}
	}

	/** Server → clients: "this player's Dot looks like this". */
	public record Theirs(UUID player, Look look) implements CustomPacketPayload {
		public static final Type<Theirs> TYPE = new Type<>(Identifier.fromNamespaceAndPath("dotopia", "player_dot_look"));
		static final StreamCodec<FriendlyByteBuf, Theirs> CODEC = CustomPacketPayload.codec(
				(p, b) -> {
					b.writeUUID(p.player);
					p.look.write(b);
				},
				b -> new Theirs(b.readUUID(), Look.read(b)));

		@Override
		public Type<Theirs> type() {
			return TYPE;
		}
	}

	/** Looks of the players connected to this server. Server thread only. */
	private static final Map<UUID, Look> LOOKS = new ConcurrentHashMap<>();

	private DotSync() {}

	public static void register() {
		PayloadTypeRegistry.serverboundPlay().register(Mine.TYPE, Mine.CODEC);
		PayloadTypeRegistry.clientboundPlay().register(Theirs.TYPE, Theirs.CODEC);

		ServerPlayNetworking.registerGlobalReceiver(Mine.TYPE, (payload, ctx) -> {
			ServerPlayer from = ctx.player();
			Look look = payload.look();
			if (!look.valid() || look.equals(LOOKS.get(from.getUUID()))) return;
			LOOKS.put(from.getUUID(), look);
			Theirs update = new Theirs(from.getUUID(), look);
			for (ServerPlayer p : PlayerLookup.all(ctx.server()))
				if (ServerPlayNetworking.canSend(p, Theirs.TYPE)) ServerPlayNetworking.send(p, update);
		});
		// A newcomer gets everyone already here; their own look arrives when their client sends it.
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
			if (!ServerPlayNetworking.canSend(handler.player, Theirs.TYPE)) return;
			LOOKS.forEach((id, look) -> sender.sendPacket(new Theirs(id, look)));
		});
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> LOOKS.remove(handler.player.getUUID()));
	}
}
