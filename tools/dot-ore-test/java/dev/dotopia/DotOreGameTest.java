package dev.dotopia;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.client.sounds.SoundEventListener;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

public class DotOreGameTest implements FabricClientGameTest {
	@Override
	public void runTest(ClientGameTestContext context) {
		var id = Identifier.fromNamespaceAndPath("dotopia", "dot_ore");
		Block ore = BuiltInRegistries.BLOCK.getOptional(id).orElseThrow();
		if (ore.asItem() != BuiltInRegistries.ITEM.getOptional(id).orElseThrow()
				|| ore.defaultBlockState().getLightEmission() != 9) throw new AssertionError("Item or light");
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			BlockPos center = world.getServer().computeOnServer(server -> {
				ServerPlayer player = server.getPlayerList().getPlayers().getFirst();
				var level = server.overworld();
				BlockPos base = player.blockPosition().atY(32);
				long count = BlockPos.betweenClosedStream(base.offset(-16, -24, -16), base.offset(16, 16, 16))
						.filter(pos -> level.getBlockState(pos).getBlock() == ore).count();
				if (count == 0) throw new AssertionError("No natural Dot Ore");
				System.out.println("DOT ORE natural blocks: " + count);
				player.setGameMode(GameType.SURVIVAL);
				for (Item tool : new Item[]{Items.AIR, Items.WOODEN_PICKAXE, Items.STONE_PICKAXE,
						Items.COPPER_PICKAXE, Items.GOLDEN_PICKAXE, Items.IRON_AXE, Items.IRON_PICKAXE,
						Items.DIAMOND_PICKAXE, Items.NETHERITE_PICKAXE}) {
					boolean valid = tool == Items.IRON_PICKAXE || tool == Items.DIAMOND_PICKAXE
							|| tool == Items.NETHERITE_PICKAXE;
					BlockPos target = player.blockPosition().offset(2, 2, 0);
					level.setBlockAndUpdate(target, ore.defaultBlockState());
					player.setItemInHand(InteractionHand.MAIN_HAND, tool == Items.AIR ? ItemStack.EMPTY : new ItemStack(tool));
					if (player.hasCorrectToolForDrops(ore.defaultBlockState()) != valid
							|| !player.gameMode.destroyBlock(target)) throw new AssertionError(tool.toString());
					var drops = level.getEntitiesOfClass(ItemEntity.class, new AABB(target).inflate(0.5),
							e -> e.getItem().getItem() == ore.asItem());
					int total = drops.stream().mapToInt(e -> e.getItem().getCount()).sum();
					if (total != (valid ? 1 : 0)) throw new AssertionError(tool + " dropped " + total);
					System.out.println("DOT ORE " + tool + " -> " + total);
					drops.forEach(ItemEntity::discard);
				}

				// A small test alcove for checking the texture and block light without daylight.
				for (var pos : BlockPos.betweenClosed(base.offset(-5, -1, -5), base.offset(5, 4, 4))) {
					int x = pos.getX() - base.getX(), y = pos.getY() - base.getY(), z = pos.getZ() - base.getZ();
					boolean wall = Math.abs(x) == 5 || y == -1 || y == 4 || z == 4 || z == -5;
					Block block = wall ? Blocks.STONE : Blocks.AIR;
					if ((z >= 2 && y == 0) || (z >= 3 && x < 0 && y == 1) || (x == 2 && z == 2 && y == 1)) block = Blocks.STONE;
					if (z == 1 && y == 0 && x == 0 || z == 2 && y == 1 && x == -1
							|| z == 3 && y == 1 && x == 1) block = ore;
					level.setBlockAndUpdate(pos, block.defaultBlockState());
				}
				player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.IRON_PICKAXE));
				player.teleportTo(base.getX() + 1.65, base.getY(), base.getZ() - 0.75);
				return base;
			});
			world.getConnection().waitForClientboundPackets();
			context.getInput().lookAt(center.offset(0, 0, 1));
			context.runOnClient(mc -> { if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle(); });
			world.getConnection().waitForChunksRender();
			context.waitTicks(14);
			System.out.println("DOT ORE screenshot " + context.takeScreenshot("dot-ore"));

			// Mine through the client so the test also exercises sound selection and playback.
			List<String> heard = new ArrayList<>();
			SoundEventListener listener = (sound, event, distance, audible) -> {
				String name = sound.getIdentifier().toString();
				if (name.startsWith("dotopia:block.dot_ore.")) {
					heard.add(name);
					System.out.println("DOT AUDIO " + sound.getSound().getLocation()
							+ " pitch=" + sound.getPitch() + " volume=" + sound.getVolume());
				}
			};
			var variants = Map.of("hit", 4, "break", 3, "harvest", 2);
			context.runOnClient(mc -> {
				for (var entry : variants.entrySet()) {
					var soundId = Identifier.fromNamespaceAndPath("dotopia", "block.dot_ore." + entry.getKey());
					var event = mc.getSoundManager().getSoundEvent(soundId);
					if (event == null || event.getWeight() != entry.getValue()) throw new AssertionError(soundId);
				}
				mc.getSoundManager().addListener(listener);
			});
			try {
				context.getInput().holdKeyFor(options -> options.keyAttack, 17);
				context.waitTicks(30);
				context.runOnClient(mc -> {
					for (String action : variants.keySet()) {
						if (!heard.contains("dotopia:block.dot_ore." + action))
							throw new AssertionError("Missing " + action + " in " + heard);
					}
				});
			} finally {
				context.runOnClient(mc -> mc.getSoundManager().removeListener(listener));
			}
		}
	}
}
