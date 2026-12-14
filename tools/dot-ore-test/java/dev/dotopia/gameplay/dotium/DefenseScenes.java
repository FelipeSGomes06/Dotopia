package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DotSync;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.client.sounds.SoundEventListener;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;

import java.util.ArrayList;
import java.util.List;

final class DefenseScenes {
	private record Arena(BlockPos base, int attacker, int bystander) {}

	static void run(ClientGameTestContext context) {
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			var arena = world.getServer().computeOnServer(server -> {
				server.setDifficulty(Difficulty.NORMAL, true);
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setGameMode(GameType.SURVIVAL);
				p.level().getGameRules().set(net.minecraft.world.level.gamerules.GameRules.SPAWN_MOBS, false, server);
				p.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.KNOCKBACK_RESISTANCE).setBaseValue(1);
				var base = p.blockPosition().atY(220);
				for (var pos : BlockPos.betweenClosed(base.offset(-8, -1, -4), base.offset(8, 7, 12))) {
					int x = Math.abs(pos.getX() - base.getX()), z = pos.getZ() - base.getZ();
					int y = pos.getY() - base.getY();
					var block = y == -1 ? Blocks.POLISHED_DEEPSLATE : Blocks.AIR;
					if (x == 8 || z == 12 || z == -4 || y == 7) block = Blocks.DEEPSLATE_TILES;
					if (y == 7 && x % 3 == 0 && z % 3 == 0) block = Blocks.SEA_LANTERN;
					if (x == 6 && (z == 0 || z == 6 || z == 10))
						block = y == 2 || y == 5 ? Blocks.SEA_LANTERN : Blocks.CHISELED_DEEPSLATE;
					p.level().setBlockAndUpdate(pos, block.defaultBlockState());
				}
				p.teleportTo(base.getX() + .5, base.getY(), base.getZ() + .5);
				return new Arena(base, spawn(p, base.offset(2, 0, 5)), spawn(p, base.offset(-4, 0, 6)));
			});
			world.getConnection().waitForChunksRender();
			faceForward(context);
			context.waitTicks(15);
			List<String> heard = new ArrayList<>();
			SoundEventListener listener = (sound, event, distance, audible) -> {
				String id = sound.getIdentifier().toString();
				if (id.startsWith("dotopia:dot.defense.")) heard.add(id);
			};
			context.runOnClient(mc -> {
				mc.getSoundManager().addListener(listener);
				mc.gui.hud.getChat().clearMessages(false);
			});
			try {
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					hit(p, (LivingEntity)p.level().getEntity(arena.attacker));
					if (DotSync.defense(p) != null) throw new AssertionError("Base defended");
					DotSync.upgrade(p);
				});
				context.waitTicks(22);
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					if (!p.hurtServer(p.level(), p.damageSources().fall(), 1)) throw new AssertionError("No fall damage");
					if (DotSync.defense(p) != null) throw new AssertionError("Fall triggered defense");
				});
				context.waitTicks(22);
				for (int rank : new int[]{1, 4}) {
					faceForward(context);
					context.waitTicks(10);
					world.getServer().runOnServer(server -> {
						var p = server.getPlayerList().getPlayers().getFirst();
						var mob = (LivingEntity)p.level().getEntity(arena.attacker);
						if (rank == 4) for (int i = 0; i < 3; i++) DotSync.upgrade(p);
						mob.setHealth(20);
						if (rank == 1) hit(p, mob);
						else {
							var arrow = EntityTypes.ARROW.create(p.level(), EntitySpawnReason.COMMAND);
							arrow.setOwner(mob);
							if (!p.hurtServer(p.level(), p.damageSources().arrow(arrow, mob), 1))
								throw new AssertionError("No projectile damage");
						}
						var cast = DotSync.defense(p);
						if (cast == null || cast.target() != arena.attacker || cast.rank() != rank
								|| DotSync.defenseReadyAt(p) - cast.start() != (rank == 1 ? 600 : 480))
							throw new AssertionError("Expected attacker " + arena.attacker + ", got " + cast);
					});
					context.waitFor(mc -> DotSync.defense(mc.player) != null);
					String prefix = "defense-" + rank;
					for (int tick = 0; tick < 73; tick++) {
						if (Boolean.getBoolean("dotium.preview")) {
							for (int sub = 0; sub < 3; sub++)
								HeldItemScenes.renderFrame(context, prefix, tick * 3 + sub);
						}
						String phase = switch (tick) {
							case 12 -> "aura";
							case 26 -> "focus";
							case 32 -> "beam";
							case 35 -> "impact";
							default -> null;
						};
						if (phase != null) HeldItemScenes.writeFrame(context, prefix + "-" + phase + ".png");
						context.waitTick();
					}
					world.getServer().runOnServer(server -> {
						var p = server.getPlayerList().getPlayers().getFirst();
						var mob = (LivingEntity)p.level().getEntity(arena.attacker);
						var other = (LivingEntity)p.level().getEntity(arena.bystander);
						if (mob.getHealth() != (rank == 1 ? 17 : 11) || other.getHealth() != 20)
							throw new AssertionError("Unexpected health " + mob.getHealth() + ", " + other.getHealth());
						hit(p, other);
						if (DotSync.defense(p) != null) throw new AssertionError("Ignored cooldown");
						System.out.println("DOT DEFENSE rank=" + rank + " hp=" + mob.getHealth() + " other=" + other.getHealth());
					});
					if (rank == 1) context.waitTicks(530);
				}
				System.out.println("DOT DEFENSE sounds=" + heard);
				if (!heard.equals(List.of("dotopia:dot.defense.charge_1", "dotopia:dot.defense.beam_1",
						"dotopia:dot.defense.charge_4", "dotopia:dot.defense.beam_4"))) throw new AssertionError(heard);
				context.waitTicks(410);
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					hit(p, (LivingEntity)p.level().getEntity(arena.attacker));
					if (DotSync.defense(p) == null) throw new AssertionError("Cooldown never expired");
				});
				context.waitTicks(8);
				world.getServer().runOnServer(server -> {
					for (var pos : BlockPos.betweenClosed(arena.base.offset(-3, 0, 2), arena.base.offset(3, 4, 2)))
						server.overworld().setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
				});
				context.waitTicks(33);
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					if (DotSync.defense(p) != null || ((LivingEntity)p.level().getEntity(arena.attacker)).getHealth() != 11)
						throw new AssertionError("Defense went through wall");
				});
				if (heard.size() != 5 || !heard.getLast().endsWith("charge_4")) throw new AssertionError(heard);
				System.out.println("DOT DEFENSE wall cancelled charge");
			} finally {
				context.runOnClient(mc -> mc.getSoundManager().removeListener(listener));
			}
		}
	}

	private static void faceForward(ClientGameTestContext context) {
		context.runOnClient(mc -> {
			mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
			mc.player.setYRot(0);
			mc.player.setXRot(0);
		});
	}

	private static int spawn(ServerPlayer owner, BlockPos pos) {
		var mob = EntityTypes.HUSK.create(owner.level(), EntitySpawnReason.COMMAND);
		mob.snapTo(pos, 180, 0);
		mob.setNoAi(true);
		mob.setPersistenceRequired();
		owner.level().addFreshEntity(mob);
		return mob.getId();
	}

	private static void hit(ServerPlayer player, LivingEntity mob) {
		if (!player.hurtServer(player.level(), player.damageSources().mobAttack(mob), 1))
			throw new AssertionError("Hit did not land");
	}
}
