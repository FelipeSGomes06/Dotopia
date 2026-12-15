package dev.dotopia.network;

import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.world.entity.player.Player;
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
import java.util.WeakHashMap;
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

	private static AttachmentType<DotLevel> level;
	private static AttachmentType<DotChest> chest;
	private static AttachmentType<DotVitals> vitals;
	private static AttachmentType<DotVitals> preview;
	private static AttachmentType<DefenseCast> defense;
	private static AttachmentType<Long> readyAt;

	public static DefenseCast defense(Player player) {
		return player.getAttached(defense);
	}

	public static long defenseReadyAt(ServerPlayer player) {
		return player.getAttachedOrElse(readyAt, 0L);
	}

	public static void startDefense(ServerPlayer player, DefenseCast cast, long next) {
		player.setAttached(readyAt, next);
		player.setAttached(defense, cast);
	}

	public static void syncDefense(ServerPlayer player, DefenseCast cast) {
		if (cast == null) player.removeAttached(defense);
		else player.setAttached(defense, cast);
	}

	/** Visual override only. Never persisted, copied on death or read by the Core. */
	public static DotVitals visualState(Player player) {
		return player.getAttachedOrElse(preview, vitals(player));
	}

	public static void preview(ServerPlayer player, DotVitals frame) {
		if (frame == null) player.removeAttached(preview);
		else player.setAttached(preview, frame);
	}

	public static DotVitals vitals(Player player) {
		return player.getAttachedOrElse(vitals, DotVitals.FED);
	}

	// Render thread only. Both the pose and the circle sample the same continuous
	// timeline even when two server updates arrive together or one arrives late.
	private static final Map<Player, RitualClock> CLOCKS = new WeakHashMap<>();

	public static double ritualTime(Player player, DotVitals state, float partial) {
		return CLOCKS.computeIfAbsent(player, ignored -> new RitualClock()).sample(player.tickCount, state, partial);
	}

	static final class RitualClock {
		private int tick;
		private int lastServerTick;
		private long centre;
		private double age;
		private double rate;

		double sample(int now, DotVitals state, float partial) {
			int elapsed = now - tick;
			if (age == 0 || centre != state.centre() || state.ritualTicks() < lastServerTick
					|| elapsed < 0 || elapsed >= DotVitals.DURATION) {
				age = state.ritualTicks();
				centre = state.centre();
				rate = 1;
			} else if (elapsed > 0) {
				age += rate * elapsed;
				double drift = state.ritualTicks() - age;
				// Adjust the speed rather than snapping to the last packet.
				rate = 1 + Math.clamp(drift * .12, -.35, .35);
			}
			tick = now;
			lastServerTick = state.ritualTicks();
			return Math.min(DotVitals.DURATION, age + rate * partial);
		}
	}

	public static void syncVitals(ServerPlayer player, DotVitals state) {
		boolean wasAlive = vitals(player).alive();
		player.setAttached(vitals, state);
		if (wasAlive && !state.alive()) {
			if (player.containerMenu instanceof DotChest.Menu) player.closeContainer();
			player.setAttached(level, DotLevel.ONE);
		} else if (!wasAlive && state.alive()) {
			chest(player).recover(player);
		}
	}

	public static DotLevel level(Player player) {
		return player.getAttachedOrElse(level, DotLevel.ONE);
	}

	public static void upgrade(ServerPlayer player) {
		player.setAttached(level, level(player).next());
	}

	public static DotChest chest(ServerPlayer player) {
		return player.getAttachedOrCreate(chest);
	}

	/** Empty request: owner, level and inventory come exclusively from the server. */
	public record OpenChest() implements CustomPacketPayload {
		public static final Type<OpenChest> TYPE = new Type<>(Identifier.fromNamespaceAndPath("dotopia", "open_chest"));
		@Override public Type<OpenChest> type() { return TYPE; }
	}

	public static void register() {
		defense = AttachmentRegistry.<DefenseCast>builder()
				.syncWith(ByteBufCodecs.fromCodecWithRegistries(DefenseCast.CODEC), AttachmentSyncPredicate.all())
				.buildAndRegister(Identifier.fromNamespaceAndPath("dotopia", "defense"));
		readyAt = AttachmentRegistry.<Long>builder().persistent(com.mojang.serialization.Codec.LONG).copyOnDeath()
				.buildAndRegister(Identifier.fromNamespaceAndPath("dotopia", "defense_ready"));
		level = AttachmentRegistry.<DotLevel>builder().persistent(DotLevel.CODEC).copyOnDeath()
				.syncWith(ByteBufCodecs.fromCodecWithRegistries(DotLevel.CODEC), AttachmentSyncPredicate.targetOnly())
				.buildAndRegister(Identifier.fromNamespaceAndPath("dotopia", "level"));
		// Vanilla slot packets synchronize only the active rows with the owner, never with tracking clients.
		chest = AttachmentRegistry.<DotChest>builder().initializer(DotChest::new).persistent(DotChest.CODEC).copyOnDeath()
				.buildAndRegister(Identifier.fromNamespaceAndPath("dotopia", "chest"));
		PayloadTypeRegistry.serverboundPlay().register(OpenChest.TYPE, StreamCodec.unit(new OpenChest()));
		ServerPlayNetworking.registerGlobalReceiver(OpenChest.TYPE, (payload, ctx) -> DotChest.open(ctx.player()));
		preview = AttachmentRegistry.<DotVitals>builder()
				.syncWith(ByteBufCodecs.fromCodecWithRegistries(DotVitals.CODEC), AttachmentSyncPredicate.all())
				.buildAndRegister(Identifier.fromNamespaceAndPath("dotopia", "revival_preview"));
		vitals = AttachmentRegistry.<DotVitals>builder().persistent(DotVitals.CODEC).copyOnDeath()
				.syncWith(ByteBufCodecs.fromCodecWithRegistries(DotVitals.CODEC), AttachmentSyncPredicate.all())
				.buildAndRegister(Identifier.fromNamespaceAndPath("dotopia", "vitals"));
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
