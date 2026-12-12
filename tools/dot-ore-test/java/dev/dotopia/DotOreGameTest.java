package dev.dotopia;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.client.sounds.SoundEventListener;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.item.crafting.SingleRecipeInput;
import net.minecraft.world.item.enchantment.Enchantments;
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
		Item raw = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath("dotopia", "raw_dotium")).orElseThrow();
		Item ingot = BuiltInRegistries.ITEM.getOptional(Identifier.fromNamespaceAndPath("dotopia", "dotium_ingot")).orElseThrow();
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
				var input = new SingleRecipeInput(new ItemStack(raw));
				var recipes = server.getRecipeManager();
				var smelt = recipes.getRecipeFor(RecipeType.SMELTING, input, level).orElseThrow().value().assemble(input);
				var blast = recipes.getRecipeFor(RecipeType.BLASTING, input, level).orElseThrow().value().assemble(input);
				if (smelt.getItem() != ingot || blast.getItem() != ingot || smelt.getCount() != 1 || blast.getCount() != 1)
					throw new AssertionError("Incorrect Dotium cooking output");
				System.out.println("DOTIUM smelting + blasting OK");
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
							e -> e.getItem().getItem() == raw || e.getItem().getItem() == ore.asItem());
					if (drops.stream().anyMatch(e -> e.getItem().getItem() != raw)) throw new AssertionError("Expected raw");
					int total = drops.stream().mapToInt(e -> e.getItem().getCount()).sum();
					if (total != (valid ? 1 : 0)) throw new AssertionError(tool + " dropped " + total);
					System.out.println("DOT ORE " + tool + " -> " + total);
					drops.forEach(ItemEntity::discard);
				}

				var silk = new ItemStack(Items.IRON_PICKAXE);
				silk.enchant(level.registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getOrThrow(Enchantments.SILK_TOUCH), 1);
				player.setItemInHand(InteractionHand.MAIN_HAND, silk);
				var silkPos = player.blockPosition().offset(2, 2, 0);
				level.setBlockAndUpdate(silkPos, ore.defaultBlockState());
				if (!player.gameMode.destroyBlock(silkPos) || level.getEntitiesOfClass(ItemEntity.class,
						new AABB(silkPos).inflate(.5), e -> e.getItem().getItem() == ore.asItem()).size() != 1)
					throw new AssertionError("Silk Touch must preserve the ore");
				System.out.println("DOTIUM Silk Touch OK");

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

			context.runOnClient(mc -> { if (mc.gui.hud.isHidden()) mc.gui.hud.toggle(); });
			context.getInput().lookAt(center.offset(0, 1, 3));
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				server.overworld().getEntitiesOfClass(ItemEntity.class, new AABB(center).inflate(4),
						e -> e.getItem().getItem() == raw).forEach(ItemEntity::discard);
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ingot));
				p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(raw));
			});
			world.getConnection().waitForClientboundPackets();
			context.runOnClient(mc -> {
				mc.gui.toastManager().clear();
				mc.gui.hud.getChat().clearMessages(false);
			});
			context.waitFor(mc -> mc.player.getMainHandItem().getItem() == ingot && mc.player.getOffhandItem().getItem() == raw);
			context.waitTicks(7);
			context.takeScreenshot("dotium-equip");
			context.waitTicks(36);
			context.runOnClient(mc -> mc.gui.toastManager().clear());
			context.takeScreenshot("dotium-hands");
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(raw));
				p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(ore));
			});
			world.getConnection().waitForClientboundPackets();
			context.waitFor(mc -> mc.player.getMainHandItem().getItem() == raw && mc.player.getOffhandItem().getItem() == ore.asItem());
			context.waitTicks(24);
			context.takeScreenshot("dotium-ore-raw");
			context.runOnClient(mc -> mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT));
			context.waitTicks(9);
			context.takeScreenshot("dotium-third-person");
			context.runOnClient(mc -> mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ore));
				p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(ingot));
			});
			world.getConnection().waitForClientboundPackets();
			context.waitTicks(20);
			context.takeScreenshot("dotium-ore-ingot");
			System.out.println("DOTIUM held models OK");
			if (Boolean.getBoolean("dotium.preview")) {
				context.waitTicks(10);
				for (int i = 0; i < 125; i++) {
					if (i == 9 || i == 66) {
						boolean refined = i == 66;
						world.getServer().runOnServer(server -> {
							var p = server.getPlayerList().getPlayers().getFirst();
							p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(refined ? ingot : raw));
							p.setItemInHand(InteractionHand.OFF_HAND, refined ? new ItemStack(raw) : ItemStack.EMPTY);
						});
					}
					var frame = java.nio.file.Path.of("screenshots", "hand-%03d.png".formatted(i));
					context.runOnClient(mc -> net.minecraft.client.Screenshot.takeScreenshot(
							mc.gameRenderer.mainRenderTarget(), image -> {
								try (image) {
									image.writeToFile(frame);
								} catch (java.io.IOException e) {
									throw new java.io.UncheckedIOException(e);
								}
							}));
					context.waitTick();
				}
				context.waitTicks(5);
			}
			// Check opaque item depth against late translucent passes in the front camera.
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ingot));
				p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(raw));
				for (var pos : BlockPos.betweenClosed(center.offset(-4, 0, -5), center.offset(4, 3, 3))) {
					int z = pos.getZ() - center.getZ();
					var block = z == -5 ? Blocks.SEA_LANTERN : z == -4 ? Blocks.WATER : z == -3 ? Blocks.GLASS : Blocks.AIR;
					server.overworld().setBlockAndUpdate(pos, block.defaultBlockState());
				}
			});
			world.getConnection().waitForClientboundPackets();
			context.runOnClient(mc -> {
				mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT);
				if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle();
				mc.options.fov().set(36);
				mc.options.cloudStatus().set(net.minecraft.client.CloudStatus.FANCY);
				mc.player.setYRot(0);
				mc.player.setXRot(12);
			});
			context.waitTicks(35);
			world.getConnection().waitForChunksRender();
			context.takeScreenshot("dotium-water");
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				var sky = center.atY(145);
				server.overworld().setBlockAndUpdate(sky.below(), Blocks.GLASS.defaultBlockState());
				p.teleportTo(sky.getX() + .5, sky.getY(), sky.getZ() + .5);
			});
			world.getConnection().waitForClientboundPackets();
			context.runOnClient(mc -> mc.player.setXRot(28));
			context.waitTicks(40);
			context.takeScreenshot("dotium-sky");
			for (int yaw = 45; yaw < 360; yaw += 45) {
				int angle = yaw;
				context.runOnClient(mc -> mc.player.setYRot(angle));
				context.waitTicks(16);
				context.takeScreenshot("dotium-sky-" + angle);
			}
			context.runOnClient(mc -> {
				mc.gui.hud.toggle();
				mc.options.fov().set(70);
				mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
			});
		}
	}
}
