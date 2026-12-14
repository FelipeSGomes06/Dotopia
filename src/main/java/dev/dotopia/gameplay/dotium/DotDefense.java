package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DefenseCast;
import dev.dotopia.network.DotLevel;
import dev.dotopia.network.DotSync;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.gamerules.GameRules;

/** No target search. Only the living cause of an actual hit can trigger this owner's Dot. */
final class DotDefense {
	private static final SoundEvent[] CHARGE = new SoundEvent[4], BEAM = new SoundEvent[4];

	private DotDefense() {}

	static int rank(DotLevel level) { return level.number() - 1; }
	static int damage(int rank) { return 1 + 2 * rank; }
	static int cooldown(int rank) { return 20 * (32 - 2 * rank); }

	static void register() {
		for (int i = 0; i < CHARGE.length; i++) {
			CHARGE[i] = sound("charge", i + 1);
			BEAM[i] = sound("beam", i + 1);
		}
		ServerLivingEntityEvents.AFTER_DAMAGE.register((victim, source, original, taken, blocked) -> {
			if (!(victim instanceof ServerPlayer owner) || blocked || taken <= 0
					|| !(source.getEntity() instanceof LivingEntity attacker)) return;
			// A Dot has an owner but no projectile. Do not start a chain of PvP counterattacks.
			if (source.is(DamageTypes.INDIRECT_MAGIC) && source.getDirectEntity() == null) return;
			int rank = rank(DotSync.level(owner));
			long now = owner.level().getGameTime();
			if (rank == 0 || now < DotSync.defenseReadyAt(owner) || !valid(owner, attacker)) return;
			var cast = new DefenseCast(attacker.getId(), now, rank, DefenseCast.contact(owner.getEyePosition(), attacker.getBoundingBox()));
			DotSync.startDefense(owner, cast, now + cooldown(rank));
			play(owner, CHARGE[rank - 1]);
		});
		ServerTickEvents.END_SERVER_TICK.register(server -> {
			if (server.isPaused() || !server.tickRateManager().runsNormally()) return;
			for (var player : server.getPlayerList().getPlayers()) {
				var cast = DotSync.defense(player);
				if (cast != null) tick(player, cast);
			}
		});
	}

	private static boolean valid(ServerPlayer owner, LivingEntity attacker) {
		if (!owner.isAlive() || owner.isSpectator() || !DotSync.vitals(owner).alive()
				|| attacker == owner || !attacker.isAlive() || attacker.isSpectator()
				|| attacker.level() != owner.level() || owner.isAlliedTo(attacker)) return false;
		if (attacker instanceof Player other && (!owner.level().getGameRules().get(GameRules.PVP)
				|| !owner.canHarmPlayer(other) || other.isCreative())) return false;
		return owner.hasLineOfSight(attacker);
	}

	private static void tick(ServerPlayer owner, DefenseCast cast) {
		long age = owner.level().getGameTime() - cast.start();
		if (age >= DefenseCast.DURATION || age < 0 || !owner.isAlive() || !DotSync.vitals(owner).alive()) {
			DotSync.syncDefense(owner, null);
			return;
		}
		if (age > DefenseCast.IMPACT) return;
		if (!(owner.level().getEntity(cast.target()) instanceof LivingEntity target)
				|| !valid(owner, target) || rank(DotSync.level(owner)) < cast.rank()) {
			DotSync.syncDefense(owner, null);
			return;
		}
		if (age == DefenseCast.RELEASE) play(owner, BEAM[cast.rank() - 1]);
		if (age == DefenseCast.IMPACT) {
			DotSync.syncDefense(owner, new DefenseCast(cast.target(), cast.start(), cast.rank(),
					DefenseCast.contact(owner.getEyePosition(), target.getBoundingBox())));
			target.hurtServer(owner.level(), owner.damageSources().indirectMagic(null, owner), damage(cast.rank()));
		}
	}

	private static SoundEvent sound(String phase, int rank) {
		var id = Identifier.fromNamespaceAndPath("dotopia", "dot.defense." + phase + "_" + rank);
		return Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
	}

	private static void play(ServerPlayer owner, SoundEvent sound) {
		owner.level().playSound(null, owner.getX(), owner.getEyeY(), owner.getZ(), sound, SoundSource.PLAYERS, .9f, 1);
	}
}
