package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DotSync;
import dev.dotopia.network.DotVitals;
import net.minecraft.client.sounds.SoundEventListener;
import net.minecraft.world.level.GameType;
import java.util.HashSet;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.DeltaTracker;
import net.minecraft.core.BlockPos;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.inventory.CraftingMenu;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.item.component.SwingAnimation;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.server.level.ParticleStatus;

import java.util.List;

/** Shared visual checks for ordinary held items in an isolated client world. */
final class HeldItemScenes {
	private static Item resolve(String name) {
		var id = Identifier.parse(name);
		return BuiltInRegistries.ITEM.getOptional(id).filter(item -> item != Items.AIR)
				.orElseThrow(() -> new IllegalArgumentException("Unknown or empty test item: " + name));
	}

	static void run(ClientGameTestContext context, String name, String other) {
		Item primary = resolve(name);
		Item secondary = resolve(other.isBlank() ? name : other);
		String prefix = ("held-" + name + "-" + (other.isBlank() ? "both" : other)).replaceAll("[^a-z0-9_.-]", "_");
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			BlockPos center = world.getServer().computeOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				var base = p.blockPosition().atY(32);
				for (var pos : BlockPos.betweenClosed(base.offset(-5, -1, -5), base.offset(5, 4, 4))) {
					int x = pos.getX() - base.getX(), y = pos.getY() - base.getY(), z = pos.getZ() - base.getZ();
					boolean wall = Math.abs(x) == 5 || y == -1 || y == 4 || z == 4 || z == -5;
					var block = y == 3 && x == 0 && z == 3 ? Blocks.SEA_LANTERN : wall ? Blocks.STONE : Blocks.AIR;
					server.overworld().setBlockAndUpdate(pos, block.defaultBlockState());
				}
				p.teleportTo(base.getX() + 1.65, base.getY(), base.getZ() - .75);
				return base;
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			if (primary instanceof DotiumSword) sword(context, world, primary);
			if (primary instanceof DotiumLantern) craftLantern(context, world, primary);
			if (DotiumContent.TOTEM.equals(BuiltInRegistries.ITEM.getKey(primary))) totem(context, world, primary);
			capture(context, world, center, primary, secondary, Items.AIR, prefix);
		}
	}

	private static void craftLantern(ClientGameTestContext context, TestSingleplayerContext world, Item lamp) {
		world.getServer().runOnServer(server -> {
			var level = server.overworld();
			var player = server.getPlayerList().getPlayers().getFirst();
			var pos = player.blockPosition().below();
			var table = Blocks.CRAFTING_TABLE.defaultBlockState();
			level.setBlockAndUpdate(pos, table);
			player.openMenu(table.getMenuProvider(level, pos));
			var menu = (CraftingMenu) player.containerMenu;
			var slots = menu.getInputGridSlots();
			for (int i : new int[]{1, 3, 5, 6, 7, 8}) slots.get(i).set(new ItemStack(Items.IRON_INGOT));
			if (menu.getResultSlot().hasItem()) throw new AssertionError("Expected raw Dotium");
			slots.get(4).set(new ItemStack(resolve("dotopia:raw_dotium")));
			var result = menu.getResultSlot().getItem();
			if (!result.is(lamp) || result.getCount() != 1 || !DotiumLantern.lit(result))
				throw new AssertionError("Expected one lit Dotium lantern");
		});
		context.waitFor(mc -> mc.player.containerMenu instanceof CraftingMenu menu && menu.getResultSlot().getItem().is(lamp));
		context.waitTicks(8);
		context.takeScreenshot("lantern-recipe");
		world.getServer().runOnServer(server -> {
			var player = server.getPlayerList().getPlayers().getFirst();
			var menu = (CraftingMenu) player.containerMenu;
			if (!menu.quickMoveStack(player, CraftingMenu.RESULT_SLOT).is(lamp)
					|| menu.getInputGridSlots().stream().anyMatch(slot -> slot.hasItem()))
				throw new AssertionError("Lantern ingredients not consumed");
			player.closeContainer();
			server.overworld().setBlockAndUpdate(player.blockPosition().below(), Blocks.STONE.defaultBlockState());
		});
	}

	private static void totem(ClientGameTestContext context, TestSingleplayerContext world, Item totem) {
		var raw = resolve("dotopia:raw_dotium");
		world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
				.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(raw)));
		context.waitFor(mc -> mc.player.getMainHandItem().is(raw));
		world.getServer().runOnServer(server -> {
			var level = server.overworld();
			var player = server.getPlayerList().getPlayers().getFirst();
			if (!player.getRecipeBook().contains(ResourceKey.create(Registries.RECIPE, DotiumContent.TOTEM)))
				throw new AssertionError("Raw Dotium should unlock the totem recipe");
			player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
			var pos = player.blockPosition().below();
			var table = Blocks.CRAFTING_TABLE.defaultBlockState();
			level.setBlockAndUpdate(pos, table);
			player.openMenu(table.getMenuProvider(level, pos));
			var menu = (CraftingMenu) player.containerMenu;
			var ore = resolve("dotopia:dot_ore");
			var grid = List.of(raw, ore, raw, ore, Items.DIAMOND, ore, raw, ore, raw);
			for (int i = 0; i < grid.size(); i++) menu.getInputGridSlots().get(i).set(new ItemStack(grid.get(i)));
			if (menu.getResultSlot().hasItem()) throw new AssertionError("Expected emerald");
			menu.getInputGridSlots().get(4).set(new ItemStack(Items.EMERALD));
			var result = menu.getResultSlot().getItem();
			if (!result.is(totem) || result.getCount() != 1) throw new AssertionError("Incorrect totem output");
		});
		context.waitFor(mc -> mc.player.containerMenu instanceof CraftingMenu menu && menu.getResultSlot().getItem().is(totem));
		context.runOnClient(mc -> {
			mc.gui.toastManager().clear();
			mc.gui.hud.getChat().clearMessages(false);
		});
		context.waitTicks(8);
		context.takeScreenshot("totem-recipe");
		int id = world.getServer().computeOnServer(server -> {
			var level = server.overworld();
			var player = server.getPlayerList().getPlayers().getFirst();
			var menu = (CraftingMenu) player.containerMenu;
			var crafted = menu.quickMoveStack(player, CraftingMenu.RESULT_SLOT);
			if (!crafted.is(totem) || menu.getInputGridSlots().stream().anyMatch(slot -> slot.hasItem()))
				throw new AssertionError("Totem ingredients not consumed");
			player.closeContainer();
			level.setBlockAndUpdate(player.blockPosition().below(), Blocks.STONE.defaultBlockState());
			var inventory = player.getInventory();
			var result = inventory.removeItem(inventory.findSlotMatchingItem(crafted), 1);
			System.out.println("DOTIUM totem crafting OK");
			var drop = new ItemEntity(level, player.getX(), player.getY() + .1, player.getZ() + 1.7, result, 0, 0, 0);
			drop.setNeverPickUp();
			level.addFreshEntity(drop);
			return drop.getId();
		});
		context.waitFor(mc -> mc.level.getEntity(id) instanceof ItemEntity);
		context.runOnClient(mc -> {
			mc.player.setYRot(0);
			mc.player.setXRot(42);
			mc.gui.toastManager().clear();
			mc.gui.hud.getChat().clearMessages(false);
		});
		context.waitTicks(10);
		boolean preview = Boolean.getBoolean("dotium.preview");
		if (preview) {
			for (int i = 0; i < 55; i++) {
				writeFrame(context, "totem-%03d.png".formatted(i));
				context.waitTick();
			}
		}
		context.takeScreenshot("totem-ground");
		world.getServer().runOnServer(server -> {
			var drop = (ItemEntity) server.overworld().getEntity(id);
			server.getPlayerList().getPlayers().getFirst().setItemInHand(InteractionHand.MAIN_HAND, drop.getItem().copy());
			drop.discard();
		});
		context.waitFor(mc -> mc.player.getMainHandItem().is(totem));
		for (int i = 0; i < (preview ? 105 : 30); i++) {
			float pitch = 24 + 18 * (float)Math.cos(Math.PI * Math.min(i, 20) / 20);
			context.runOnClient(mc -> mc.player.setXRot(pitch));
			if (preview) writeFrame(context, "totem-%03d.png".formatted(55 + i));
			context.waitTick();
		}
		var setting = context.computeOnClient(mc -> mc.options.particles().get());
		context.runOnClient(mc -> mc.options.particles().set(ParticleStatus.MINIMAL));
		context.waitTicks(5);
		context.takeScreenshot("totem-minimal");
		context.runOnClient(mc -> mc.options.particles().set(setting));
		world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
				.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY));
		context.waitFor(mc -> mc.player.getMainHandItem().isEmpty());
		context.waitTicks(10);
	}

	private static void sword(ClientGameTestContext context, TestSingleplayerContext world, Item sword) {
		int id = world.getServer().computeOnServer(server -> {
			var p = server.getPlayerList().getPlayers().getFirst();
			var drop = new ItemEntity(server.overworld(), p.getX(), p.getY() + .1, p.getZ() + 2,
					new ItemStack(sword), 0, 0, 0);
			drop.setNoPickUpDelay();
			server.overworld().addFreshEntity(drop);
			return drop.getId();
		});
		context.waitFor(mc -> mc.level.getEntity(id) instanceof ItemEntity);
		context.runOnClient(mc -> {
			mc.player.setYRot(0);
			mc.player.setXRot(48);
			mc.gui.toastManager().clear();
			mc.gui.hud.getChat().clearMessages(false);
		});
		context.waitTicks(15);
		context.takeScreenshot("sword-ground");
		boolean preview = Boolean.getBoolean("dotium.preview");
		try {
			for (int i = 0; i < 145; i++) {
				if (i == 19 || i == 25) {
					boolean walk = i == 19;
					context.runOnClient(mc -> mc.options.keyUp.setDown(walk));
				}
				if (i >= 29 && i <= 49) {
					float pitch = 27.5F + 20.5F * (float)Math.cos(Math.PI * (i - 29) / 20);
					context.runOnClient(mc -> mc.player.setXRot(pitch));
				}
				if (i == 55) {
					context.runOnClient(mc -> {
						if (mc.level.getEntity(id) != null || !mc.player.getMainHandItem().is(sword))
							throw new AssertionError("Sword was not collected");
					});
				}
				if (i == 64 || i == 84 || i == 104) {
					float charge = 1 + (i - 64) / 20;
					world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
							.getMainHandItem().set(DataComponents.CUSTOM_MODEL_DATA,
									new CustomModelData(List.of(charge), List.of(), List.of(), List.of())));
				}
				if (i == 58 || i == 78 || i == 98 || i == 118) {
					int expected = (i - 58) / 20;
					context.runOnClient(mc -> {
						if (DotiumSword.charge(mc.player.getMainHandItem()) != expected)
							throw new AssertionError("Expected charge " + expected);
					});
					context.takeScreenshot("sword-charge-" + expected);
				}
				if (i == 122) context.runOnClient(mc -> mc.player.swing(InteractionHand.MAIN_HAND, SwingAnimation.DEFAULT, false));
				if (preview) writeFrame(context, "sword-%03d.png".formatted(i));
				context.waitTick();
			}
		} finally {
			context.runOnClient(mc -> mc.options.keyUp.setDown(false));
		}
		var setting = context.computeOnClient(mc -> mc.options.particles().get());
		context.runOnClient(mc -> mc.options.particles().set(ParticleStatus.MINIMAL));
		context.waitTicks(10);
		context.takeScreenshot("sword-minimal");
		context.runOnClient(mc -> mc.options.particles().set(setting));
		world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
				.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY));
		context.waitFor(mc -> mc.player.getMainHandItem().isEmpty());
		context.waitTicks(15);
	}

	// Long, completely roofed gallery. Keep the floor below the entire circle of light.
	static void lantern(ClientGameTestContext context) {
		Item lamp = resolve("dotopia:dotium_lantern");
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			var base = world.getServer().computeOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				var center = p.blockPosition().atY(158);
				var level = server.overworld();
				for (var pos : BlockPos.betweenClosed(center.offset(-13,-11,-6), center.offset(13,14,68))) {
					int x = pos.getX() - center.getX(), y = pos.getY() - center.getY(), z = pos.getZ() - center.getZ();
					if (Math.abs(x) != 13 && y != -11 && y != 14 && z != -6 && z != 68) continue;
					var block = z == 68 ? ((Math.abs(x) == 4 || y == 6 || y == -3) ? Blocks.STONE_BRICKS :
							x == 2 && y == 2 ? Blocks.DIAMOND_ORE : Blocks.STONE) : Blocks.DEEPSLATE_BRICKS;
					level.setBlock(pos, block.defaultBlockState(), 2);
				}
				for (var pos : BlockPos.betweenClosed(center.offset(-2,-1,-3), center.offset(2,-1,3)))
					level.setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
				p.teleportTo(center.getX()+.5, center.getY(), center.getZ()+.5);
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(lamp));
				return center;
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.runOnClient(mc -> {
				mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
				mc.player.setYRot(0);
				mc.player.setXRot(0);
				mc.gui.toastManager().clear();
				mc.gui.hud.getChat().clearMessages(false);
			});
			context.waitFor(mc -> mc.player.getMainHandItem().getItem() == lamp);
			context.waitTicks(48);
			int frame = 0;
			context.takeScreenshot("lantern-focus");
			var remote = context.computeOnClient(mc -> {
				var guest = new net.minecraft.client.player.RemotePlayer(mc.level,
						new com.mojang.authlib.GameProfile(java.util.UUID.randomUUID(), "LanternGuest"));
				guest.setId(18000001);
				guest.snapTo(base.getX()+2, base.getY(), base.getZ()+3, 24, 0);
				guest.setYHeadRot(24);
				guest.setYBodyRot(24);
				guest.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(lamp));
				mc.level.addEntity(guest);
				return guest;
			});
			context.waitTicks(12);
			context.takeScreenshot("lantern-pair");
			world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
					.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY));
			context.waitFor(mc -> mc.player.getMainHandItem().isEmpty());
			context.waitTicks(10);
			context.takeScreenshot("lantern-guest");
			// A side view exposes gaps between the palm, handle, crystal and beam.
			world.getServer().runOnServer(server -> server.overworld().setBlockAndUpdate(
					base.offset(0, -1, 2), Blocks.SEA_LANTERN.defaultBlockState()));
			boolean hideHud = context.computeOnClient(mc -> !mc.gui.hud.isHidden());
			context.runOnClient(mc -> {
				if (hideHud) mc.gui.hud.toggle();
				remote.snapTo(base.getX()+2, base.getY(), base.getZ()+3, 72, 0);
				remote.setYHeadRot(72);
				remote.setYBodyRot(72);
			});
			context.waitTicks(12);
			context.takeScreenshot("lantern-guest-side");
			context.runOnClient(mc -> {
				remote.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
				remote.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(lamp));
				remote.snapTo(base.getX()-.25, base.getY(), base.getZ()+3, -72, -12);
				remote.setYHeadRot(-72);
				remote.setYBodyRot(-72);
			});
			context.waitTicks(12);
			context.takeScreenshot("lantern-guest-offhand");
			context.runOnClient(mc -> remote.getOffhandItem().set(DataComponents.CUSTOM_MODEL_DATA,
					new CustomModelData(List.of(), List.of(true), List.of(), List.of())));
			context.waitTicks(4);
			context.takeScreenshot("lantern-guest-off");
			context.runOnClient(mc -> { if (hideHud) mc.gui.hud.toggle(); });
			world.getServer().runOnServer(server -> server.overworld().setBlockAndUpdate(
					base.offset(0, -1, 2), Blocks.STONE.defaultBlockState()));
			context.runOnClient(mc -> mc.level.removeEntity(remote.getId(), net.minecraft.world.entity.Entity.RemovalReason.DISCARDED));
			world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
					.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(lamp)));
			context.waitFor(mc -> mc.player.getMainHandItem().getItem() == lamp);
			context.waitTicks(45);
			frame = preview(context, frame, 41);
			context.waitTicks(19);
			context.takeScreenshot("lantern-swing");
			for (boolean on : new boolean[] {false, true}) {
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					p.getMainHandItem().use(server.overworld(), p, InteractionHand.MAIN_HAND);
				});
				world.getConnection().waitForClientboundPackets();
				context.waitFor(mc -> DotiumLantern.lit(mc.player.getMainHandItem()) == on);
				context.waitTicks(10);
				context.takeScreenshot(on ? "lantern-on" : "lantern-off");
				frame = preview(context, frame, on ? 36 : 18);
			}
			world.getServer().runOnServer(server -> {
				for (var pos : BlockPos.betweenClosed(base.offset(-3,-2,10), base.offset(0,4,10)))
					server.overworld().setBlockAndUpdate(pos, Blocks.COBBLESTONE.defaultBlockState());
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.waitTicks(12);
			context.takeScreenshot("lantern-obstacle");
			preview(context, frame, 30);
			world.getServer().runOnServer(server -> {
				for (var pos : BlockPos.betweenClosed(base.offset(-6,-1,4), base.offset(6,2,6))) {
					int z = pos.getZ() - base.getZ();
					var block = z == 5 && pos.getY() >= base.getY() ? Blocks.WATER : Blocks.GLASS;
					server.overworld().setBlockAndUpdate(pos, block.defaultBlockState());
				}
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.waitTicks(15);
			context.takeScreenshot("lantern-water-glass");
			world.getServer().runOnServer(server -> {
				for (var pos : BlockPos.betweenClosed(base.offset(-8,-3,4), base.offset(8,2,18))) {
					int y = pos.getY() - base.getY();
					var block = y == -3 ? Blocks.STONE_BRICKS : y < 0 ? Blocks.WATER : Blocks.AIR;
					server.overworld().setBlockAndUpdate(pos, block.defaultBlockState());
				}
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.runOnClient(mc -> mc.player.setXRot(14));
			context.waitTicks(15);
			context.takeScreenshot("lantern-pool");
			world.getServer().runOnServer(server -> {
				var cow = BuiltInRegistries.ENTITY_TYPE.getOptional(Identifier.parse("minecraft:cow")).orElseThrow().spawn(server.overworld(), base.offset(0,0,3),
						net.minecraft.world.entity.EntitySpawnReason.COMMAND);
				if (cow == null) throw new AssertionError("cow");
				((net.minecraft.world.entity.Mob)cow).setNoAi(true);
			});
			world.getConnection().waitForClientboundPackets();
			context.waitTicks(15);
			context.takeScreenshot("lantern-cow");
			context.runOnClient(mc -> mc.player.setYRot(40));
			context.waitTick();
			context.takeScreenshot("lantern-turn");
			world.getServer().runOnServer(server -> {
				for (var pos : BlockPos.betweenClosed(base.offset(-12,-1,-2), base.offset(-2,-1,2)))
					server.overworld().setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
			});
			world.getConnection().waitForClientboundPackets();
			context.runOnClient(mc -> {
				mc.player.setYRot(90);
				mc.player.setXRot(0);
				mc.options.keyUp.setDown(true);
				mc.options.keySprint.setDown(true);
			});
			try {
				context.waitTicks(7);
				context.runOnClient(mc -> {
					if (!mc.player.isSprinting()) throw new AssertionError("Expected sprint");
				});
				context.takeScreenshot("lantern-sprint");
				for (int i = 0; i < 20; i++) {
					writeFrame(context, "sprint-%02d.png".formatted(i));
					context.waitTick();
				}
			} finally {
				context.runOnClient(mc -> {
					mc.options.keyUp.setDown(false);
					mc.options.keySprint.setDown(false);
				});
			}
		}
	}

	private static int preview(ClientGameTestContext context, int start, int count) {
		if (!Boolean.getBoolean("dotium.preview")) return start;
		for (int i = start; i < start + count; i++) {
			writeFrame(context, "lantern-%03d.png".formatted(i));
			context.waitTick();
		}
		return start + count;
	}

	static void revival(ClientGameTestContext context) {
		var raw = resolve("dotopia:raw_dotium");
		var totem = resolve("dotopia:dotium_totem");
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			var base = world.getServer().computeOnServer(server -> {
				server.setDifficulty(net.minecraft.world.Difficulty.PEACEFUL, true);
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setGameMode(GameType.SURVIVAL);
				var origin = p.blockPosition().atY(36);
				for (var pos : BlockPos.betweenClosed(origin.offset(-7, -1, -4), origin.offset(7, 9, 12))) {
					int x = Math.abs(pos.getX() - origin.getX()), z = pos.getZ() - origin.getZ();
					int y = pos.getY() - origin.getY();
					var block = y == -1 ? Blocks.POLISHED_DEEPSLATE : Blocks.AIR;
					if (x == 7 || z == 12 || z == -4 || y == 9) block = Blocks.DEEPSLATE_TILES;
					if (x == 4 && (z == 1 || z == 6 || z == 10))
						block = y == 2 || y == 7 ? Blocks.SEA_LANTERN : Blocks.CHISELED_DEEPSLATE;
					server.overworld().setBlockAndUpdate(pos, block.defaultBlockState());
				}
				p.teleportTo(origin.getX() + .5, origin.getY(), origin.getZ() + .5);
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(raw, 2));
				DotSync.syncVitals(p, new DotVitals(2100, 0, 0));
				return origin;
			});
			world.getConnection().waitForChunksRender();
			context.waitFor(mc -> mc.player.getMainHandItem().is(raw) && DotSync.vitals(mc.player).seconds() >= 2100);
			context.waitTicks(10);
			context.getInput().lookAt(base.offset(0, 0, 3));
			context.waitTicks(4);
			context.runOnClient(mc -> mc.player.connection.sendCommand("dotrevive"));
			context.waitFor(mc -> DotSync.visualState(mc.player).ritualTicks() >= 81);
			context.takeScreenshot("revival-command");
			context.waitFor(mc -> !DotSync.visualState(mc.player).reviving());
			context.runOnClient(mc -> {
				var state = DotSync.vitals(mc.player);
				if (!state.alive() || state.seconds() < 2105 || mc.player.getMainHandItem().getCount() != 2)
					throw new AssertionError("Preview changed hunger or inventory");
			});
			context.runOnClient(mc -> mc.player.connection.sendCommand("dotopia teste de fome"));
			context.waitTicks(6);
			context.getInput().pressKey(o -> o.keyUse);
			context.waitFor(mc -> mc.player.getMainHandItem().getCount() == 1 && DotSync.vitals(mc.player).seconds() < 2);
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(totem));
				DotSync.syncVitals(p, new DotVitals(DotVitals.LIMIT - 2, 0, 0));
			});
			context.waitFor(mc -> mc.player.getMainHandItem().is(totem));
			context.getInput().pressKey(o -> o.keyUse);
			context.waitTicks(5);
			if (!context.computeOnClient(mc -> mc.player.getMainHandItem().is(totem)))
				throw new AssertionError("Totem consumed while alive");
			context.waitFor(mc -> !DotSync.vitals(mc.player).alive());
			context.runOnClient(mc -> { if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle(); });
			context.takeScreenshot("revival-dead");
			var heard = new HashSet<String>();
			SoundEventListener listener = (sound, event, distance, audible) -> heard.add(sound.getIdentifier().getPath());
			context.runOnClient(mc -> mc.getSoundManager().addListener(listener));
			try {
				context.getInput().pressKey(o -> o.keyUse);
				context.waitFor(mc -> DotSync.vitals(mc.player).reviving() && mc.player.getMainHandItem().isEmpty());
				for (int i = 0; i < 135; i++) {
					if (i == 31 || i == 67 || i == 76 || i == 94 || i == 130)
						writeFrame(context, "revival-stage-" + i + ".png");
					if (Boolean.getBoolean("dotium.preview")) {
						for (int sub = 0; sub < 3; sub++) renderFrame(context, "ritual", i * 3 + sub);
					}
					context.waitTick();
				}
				context.runOnClient(mc -> {
					if (DotSync.vitals(mc.player).seconds() > 2) throw new AssertionError("Revival failed");
					for (String sound : List.of("block.beacon.activate", "entity.warden.sonic_boom", "item.totem.use"))
						if (!heard.contains(sound)) throw new AssertionError("Missing " + sound + " in " + heard);
				});
				System.out.println("DOT REVIVAL OK: food, starvation, totem, sounds, return");
			} finally {
				context.runOnClient(mc -> mc.getSoundManager().removeListener(listener));
			}
			var ore = resolve("dotopia:dot_ore");
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ore, 2));
				DotSync.syncVitals(p, new DotVitals(1800, 0, 0));
			});
			context.waitFor(mc -> mc.player.getMainHandItem().is(ore) && DotSync.vitals(mc.player).seconds() >= 1800);
			context.getInput().lookAt(base.offset(0, 1, 4));
			context.waitTicks(4);
			context.getInput().pressKey(o -> o.keyUse);
			context.waitFor(mc -> mc.player.getMainHandItem().getCount() == 1 && DotSync.vitals(mc.player).seconds() < 2);
			var setting = context.computeOnClient(mc -> mc.options.particles().get());
			try {
				context.runOnClient(mc -> mc.options.particles().set(ParticleStatus.MINIMAL));
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(totem));
					DotSync.syncVitals(p, new DotVitals(DotVitals.LIMIT, 0, 0));
				});
				context.waitFor(mc -> mc.player.getMainHandItem().is(totem) && !DotSync.vitals(mc.player).alive());
				context.getInput().lookAt(base.offset(0, 0, 3));
				context.getInput().pressKey(o -> o.keyUse);
				context.waitFor(mc -> DotSync.vitals(mc.player).ritualTicks() >= 81);
				context.runOnClient(mc -> {
					var state = DotSync.vitals(mc.player);
					if (Math.abs(DotSync.ritualTime(mc.player, state, 0) - state.ritualTicks()) > 3)
						throw new AssertionError("Second ritual did not restart its visual clock");
				});
				context.takeScreenshot("revival-minimal");
				context.waitFor(mc -> DotSync.vitals(mc.player).alive());
			} finally {
				context.runOnClient(mc -> mc.options.particles().set(setting));
			}
		}
	}

	private record FrameTime(float partial) implements DeltaTracker {
		@Override public float getGameTimeDeltaTicks() { return 1 / 3f; }
		@Override public float getGameTimeDeltaPartialTick(boolean paused) { return partial; }
		@Override public float getRealtimeDeltaTicks() { return 1 / 3f; }
	}

	// The synchronous screenshot helper advances game ticks waiting for GPU readback.
	// Submit all three renders asynchronously before letting the simulation advance.
	static void renderFrame(ClientGameTestContext context, String prefix, int frame) {
		context.runOnClient(mc -> {
			var time = new FrameTime((frame % 3) / 3f);
			mc.gameRenderer.update(time);
			mc.gameRenderer.extract(time, true);
			mc.gameRenderer.render();
			RenderSystem.getDevice().createCommandEncoder().submit();
		});
		writeFrame(context, "%s-%03d.png".formatted(prefix, frame));
	}

	static void writeFrame(ClientGameTestContext context, String name) {
		var frame = java.nio.file.Path.of("screenshots", name);
		context.runOnClient(mc -> net.minecraft.client.Screenshot.takeScreenshot(
				mc.gameRenderer.mainRenderTarget(), image -> {
					try (image) {
						java.nio.file.Files.createDirectories(frame.getParent());
						image.writeToFile(frame);
					} catch (java.io.IOException e) {
						throw new java.io.UncheckedIOException(e);
					}
				}));
	}

	static void capture(ClientGameTestContext context, TestSingleplayerContext world, BlockPos center,
			Item primary, Item secondary, Item third, String prefix) {
		context.runOnClient(mc -> { if (mc.gui.hud.isHidden()) mc.gui.hud.toggle(); });
		context.getInput().lookAt(center.offset(0, 1, 3));
		world.getServer().runOnServer(server -> {
			var p = server.getPlayerList().getPlayers().getFirst();
			p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(primary));
			p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(secondary));
		});
		world.getConnection().waitForClientboundPackets();
		context.runOnClient(mc -> {
			mc.gui.toastManager().clear();
			mc.gui.hud.getChat().clearMessages(false);
		});
		context.waitFor(mc -> mc.player.getMainHandItem().getItem() == primary && mc.player.getOffhandItem().getItem() == secondary);
		context.waitTicks(7);
		context.takeScreenshot(prefix + "-equip");
		context.waitTicks(36);
		context.runOnClient(mc -> mc.gui.toastManager().clear());
		context.takeScreenshot(prefix + "-hands");
		world.getServer().runOnServer(server -> {
			var p = server.getPlayerList().getPlayers().getFirst();
			p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(third == Items.AIR ? primary : secondary));
			p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(third));
		});
		world.getConnection().waitForClientboundPackets();
		context.waitFor(mc -> mc.player.getMainHandItem().getItem() == (third == Items.AIR ? primary : secondary) && mc.player.getOffhandItem().getItem() == third);
		context.waitTicks(24);
		context.takeScreenshot(prefix + (third == Items.AIR ? "-main-only" : "-ore-raw"));
		context.runOnClient(mc -> mc.options.setCameraType(net.minecraft.client.CameraType.THIRD_PERSON_FRONT));
		context.waitTicks(9);
		context.takeScreenshot(prefix + "-third-person");
		context.runOnClient(mc -> mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON));
		world.getServer().runOnServer(server -> {
			var p = server.getPlayerList().getPlayers().getFirst();
			p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(third));
			p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(primary));
		});
		world.getConnection().waitForClientboundPackets();
		context.waitTicks(20);
		context.takeScreenshot(prefix + (third == Items.AIR ? "-off-only" : "-ore-ingot"));
		System.out.println(prefix + " held items equipped");
		if (Boolean.getBoolean("dotium.preview")) {
			context.waitTicks(10);
			for (int i = 0; i < 125; i++) {
				if (i == 9 || i == 66) {
					boolean refined = i == 66;
					world.getServer().runOnServer(server -> {
						var p = server.getPlayerList().getPlayers().getFirst();
						p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(refined ? primary : secondary));
						p.setItemInHand(InteractionHand.OFF_HAND, refined ? new ItemStack(secondary) : ItemStack.EMPTY);
					});
				}
				writeFrame(context, (prefix.equals("dotium") ? "hand-%03d.png" : prefix + "-hand-%03d.png").formatted(i));
				context.waitTick();
			}
			context.waitTicks(5);
		}
		// Check opaque item depth against late translucent passes in the front camera.
		world.getServer().runOnServer(server -> {
			var p = server.getPlayerList().getPlayers().getFirst();
			p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(primary));
			p.setItemInHand(InteractionHand.OFF_HAND, new ItemStack(secondary));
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
		context.takeScreenshot(prefix + "-water");
		world.getServer().runOnServer(server -> {
			var p = server.getPlayerList().getPlayers().getFirst();
			var sky = center.atY(145);
			server.overworld().setBlockAndUpdate(sky.below(), Blocks.GLASS.defaultBlockState());
			p.teleportTo(sky.getX() + .5, sky.getY(), sky.getZ() + .5);
		});
		world.getConnection().waitForClientboundPackets();
		context.runOnClient(mc -> mc.player.setXRot(28));
		context.waitTicks(40);
		context.takeScreenshot(prefix + "-sky");
		for (int yaw = 45; yaw < 360; yaw += 45) {
			int angle = yaw;
			context.runOnClient(mc -> mc.player.setYRot(angle));
			context.waitTicks(16);
			context.takeScreenshot(prefix + "-sky-" + angle);
		}
		context.runOnClient(mc -> {
			mc.gui.hud.toggle();
			mc.options.fov().set(70);
			mc.options.setCameraType(net.minecraft.client.CameraType.FIRST_PERSON);
		});
	}
}
