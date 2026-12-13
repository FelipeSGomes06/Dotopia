package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DotSync;
import dev.dotopia.network.DotVitals;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.minecraft.commands.Commands;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.Item;
import net.minecraft.world.phys.Vec3;

/** The integrated server owns the clock, inventory transactions and ritual timeline. */
final class DotHunger {
	private DotHunger() {}

	static void register(Item ore, Item raw, Item totem) {
		CommandRegistrationCallback.EVENT.register((dispatcher, context, environment) ->
				dispatcher.register(Commands.literal("dotrevive").executes(command -> {
					ServerPlayer player = command.getSource().getPlayerOrException();
					return start(player, true) ? 1 : 0;
				})));
		ServerTickEvents.END_SERVER_TICK.register(server -> {
			if (server.isPaused() || !server.tickRateManager().runsNormally()) return;
			for (ServerPlayer player : server.getPlayerList().getPlayers()) {
				DotVitals state = DotSync.vitals(player);
				if (state.reviving()) ritual(player, state, false);
				else if (state.alive() && player.isAlive() && !player.isSpectator() && player.tickCount % 20 == 0)
					hunger(player, state);
				if (!state.reviving()) {
					DotVitals visual = DotSync.visualState(player);
					if (visual.reviving()) ritual(player, visual, true);
				}
			}
		});
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
			var state = DotSync.vitals(handler.player);
			if (!state.alive() && !state.reviving()) message(handler.player, "dead", ChatFormatting.RED);
		});
		// Air use leaves ordinary block placement, crafting and interactions intact.
		UseItemCallback.EVENT.register((player, level, hand) -> {
			var stack = player.getItemInHand(hand);
			boolean revive = stack.is(totem);
			if (player.isSpectator() || !player.isAlive() || player.getCooldowns().isOnCooldown(stack)
					|| !(revive || stack.is(raw) || stack.is(ore))) return InteractionResult.PASS;
			if (player instanceof ServerPlayer owner) {
				var state = DotSync.vitals(owner);
				boolean used = revive ? start(owner, false) : feed(owner, state);
				if (used) {
					player.getCooldowns().addCooldown(stack, 20);
					stack.consume(1, player);
				}
			}
			return InteractionResult.SUCCESS;
		});
	}

	static DotVitals advance(DotVitals state) {
		if (state.reviving()) {
			if (state.ritualTicks() == DotVitals.DURATION) return DotVitals.FED;
			return new DotVitals(DotVitals.LIMIT, state.ritualTicks() + 1, state.centre());
		}
		return state.alive() ? new DotVitals(state.seconds() + 1, 0, 0) : state;
	}

	private static void hunger(ServerPlayer player, DotVitals before) {
		DotVitals state = advance(before);
		DotSync.syncVitals(player, state);
		int left = DotVitals.LIMIT - state.seconds();
		if (left == 600 || left == 300 || left == 60) {
			player.sendSystemMessage(Component.translatable("dotopia.life.hungry", left / 60)
					.withStyle(ChatFormatting.GOLD));
			sound(player.level(), player.blockPosition(), SoundEvents.ALLAY_ITEM_TAKEN, .7f, .7f);
		} else if (!state.alive()) {
			message(player, "dead", ChatFormatting.RED);
			sound(player.level(), player.blockPosition(), SoundEvents.ALLAY_DEATH, 1, .8f);
			player.level().sendParticles(ParticleTypes.SOUL, player.getX(), player.getEyeY(), player.getZ(),
					15, .5, .25, .5, .045);
		}
	}

	private static boolean feed(ServerPlayer player, DotVitals state) {
		// Holding use should not drain a whole stack immediately after a meal.
		if (!state.alive() || state.seconds() < 60) {
			hint(player, state.alive() ? "full" : state.reviving() ? "busy" : "dead");
			return false;
		}
		DotSync.syncVitals(player, DotVitals.FED);
		hint(player, "fed");
		sound(player.level(), player.blockPosition(), SoundEvents.ALLAY_ITEM_GIVEN, .9f, 1.2f);
		player.level().sendParticles(ParticleTypes.HEART, player.getX(), player.getEyeY(), player.getZ(),
				5, .45, .15, .45, 0);
		return true;
	}

	private static boolean start(ServerPlayer player, boolean preview) {
		DotVitals state = DotSync.vitals(player);
		if (DotSync.visualState(player).reviving() || (!preview && state.alive())) {
			hint(player, !preview && state.alive() ? "alive" : "busy");
			return false;
		}
		// Place the circle in view, on a clear patch just ahead, even when looking straight down.
		Vec3 front = Vec3.directionFromRotation(0, player.getYRot()).scale(3);
		BlockPos target = BlockPos.containing(player.position().add(front));
		var level = player.level();
		for (int dy = 1; dy >= -2; dy--) {
			BlockPos base = target.above(dy);
			if (!level.getBlockState(base.below()).isCollisionShapeFullBlock(level, base.below())
					|| !level.isEmptyBlock(base) || !level.isEmptyBlock(base.above())) continue;
			var first = new DotVitals(DotVitals.LIMIT, 1, base.asLong());
			if (preview) DotSync.preview(player, first);
			else DotSync.syncVitals(player, first);
			sound(level, base, SoundEvents.BEACON_ACTIVATE, 1, .65f);
			sound(level, base, SoundEvents.ENCHANTMENT_TABLE_USE, 1, .8f);
			return true;
		}
		hint(player, "space");
		return false;
	}

	private static void ritual(ServerPlayer player, DotVitals state, boolean preview) {
		BlockPos pos = BlockPos.of(state.centre());
		ServerLevel level = player.level();
		int t = state.ritualTicks();
		// The totem was paid for at the start. Finish even if the owner teleports or respawns.
		if (preview) DotSync.preview(player, t == DotVitals.DURATION ? null : advance(state));
		else {
			DotSync.syncVitals(player, advance(state));
			if (t == DotVitals.DURATION) message(player, "revived", ChatFormatting.AQUA);
		}
		if (!pos.closerToCenterThan(player.position(), 48)) return;
		double x = pos.getX() + .5, y = pos.getY(), z = pos.getZ() + .5;
		if (t <= 60 && t % 10 == 0) {
			sound(level, pos, SoundEvents.AMETHYST_BLOCK_RESONATE, 1, .55f + t * .018f);
			level.sendParticles(ParticleTypes.ENCHANT, x, y + .3, z, 24, .75, .65, .75, .8);
		}
		switch (t) {
			case 30 -> sound(level, pos, SoundEvents.RESPAWN_ANCHOR_CHARGE, 1, .75f);
			case 54 -> sound(level, pos, SoundEvents.EVOKER_CAST_SPELL, 1, 1.15f);
			case DotVitals.IMPACT -> {
				sound(level, pos, SoundEvents.WARDEN_SONIC_BOOM, 1, .8f);
				sound(level, pos, SoundEvents.TOTEM_USE, 1, 1.12f);
				level.sendParticles(DotiumSword.GLINT, x, y + .18, z, 52, .7, .1, .7, .15);
				level.sendParticles(ParticleTypes.END_ROD, x, y + .15, z, 24, .8, .1, .8, .12);
			}
			case 88 -> sound(level, pos, SoundEvents.BELL_RESONATE, .9f, 1.3f);
			case 104 -> sound(level, pos, SoundEvents.ALLAY_AMBIENT_WITH_ITEM, .8f, 1.25f);
			case DotVitals.DURATION -> level.sendParticles(ParticleTypes.HEART, x, y + 1.4, z, 6, .3, .2, .3, 0);
		}
	}

	private static void sound(ServerLevel level, BlockPos pos, SoundEvent sound, float volume, float pitch) {
		level.playSound(null, pos, sound, SoundSource.PLAYERS, volume, pitch);
	}

	private static void hint(ServerPlayer player, String key) {
		player.sendOverlayMessage(Component.translatable("dotopia.life." + key));
	}

	private static void message(ServerPlayer player, String key, ChatFormatting color) {
		player.sendSystemMessage(Component.translatable("dotopia.life." + key).withStyle(color));
	}
}
