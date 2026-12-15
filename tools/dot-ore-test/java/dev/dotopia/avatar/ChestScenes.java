package dev.dotopia.avatar;

import com.mojang.blaze3d.platform.InputConstants;
import dev.dotopia.core.ChestActions;
import dev.dotopia.gameplay.dotium.DotiumContent;
import dev.dotopia.network.DotLevel;
import dev.dotopia.network.DotSync;
import dev.dotopia.network.DotVitals;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.client.gui.screens.inventory.ContainerScreen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.input.MouseButtonInfo;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.ContainerInput;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;

public final class ChestScenes {
	public static void run(ClientGameTestContext context) {
		var input = context.getInput();
		var ingot = BuiltInRegistries.ITEM.getOptional(DotiumContent.INGOT).orElseThrow();
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			world.getServer().runOnServer(server -> {
				var p = server.getPlayerList().getPlayers().getFirst();
				p.setGameMode(GameType.SURVIVAL);
				DotSync.chest(p).deposit(DotLevel.ONE, new ItemStack(Items.OAK_PLANKS, 32));
			});
			world.getConnection().waitForChunksRender();
			var target = world.getServer().computeOnServer(server -> {
				var pos = server.getPlayerList().getPlayers().getFirst().blockPosition().offset(2, 3, 0);
				server.overworld().setBlockAndUpdate(pos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
				return pos;
			});
			for (var level : DotLevel.values()) {
				System.out.println("DOT CHEST level " + level);
				if (level != DotLevel.ONE) {
					var payment = level == DotLevel.FIVE ? Items.WITHER_SKELETON_SKULL : ingot;
					int cost = DotLevel.values()[level.ordinal()-1].cost;
					world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
							.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(payment, cost)));
					context.waitFor(mc -> mc.player.getMainHandItem().is(payment));
					input.lookAt(0, -89);
					context.waitTicks(22);
					input.holdKey(o -> o.keyShift);
					context.waitTicks(4);
					input.pressKey(o -> o.keyUse);
					context.waitTicks(3);
					input.releaseKey(o -> o.keyShift);
					context.waitFor(mc -> DotSync.level(mc.player) == level && mc.player.getMainHandItem().isEmpty());
				}
				ChestActions.check(context, level, target);
				if (level == DotLevel.TWO) {
					for (boolean full : new boolean[]{false, true}) {
						world.getServer().runOnServer(server -> ChestActions.prepare(server.getPlayerList().getPlayers().getFirst(), target, full));
						ChestActions.harvest(context, target);
						world.getServer().runOnServer(server -> ChestActions.verify(server.getPlayerList().getPlayers().getFirst(), target, full));
					}
				}
				input.lookAt(0, 0);
				input.pressKey(InputConstants.KEY_B);
				context.waitForScreen(AppearanceScreen.class);
				context.waitTicks(level == DotLevel.FIVE ? 130 : 35);
				if (level == DotLevel.ONE) {
					context.takeScreenshot("chest-editor");
					// Exercise the narrow GUI without recreating the Vulkan swapchain.
					context.runOnClient(mc -> mc.gui.screen().resize(218, 240));
					context.waitTicks(10);
					context.takeScreenshot("chest-stacked");
					input.pressKey(InputConstants.KEY_LEFT);
					context.waitTick();
					context.runOnClient(mc -> {
						var title = net.minecraft.network.chat.Component.translatable("dotopia.chest.title", 1);
						if (!mc.gui.screen().getNarrationMessage().getString().equals(title.getString()))
							throw new AssertionError("Chest focus/narration");
					});
				}
				context.runOnClient(mc -> {
					var screen = (AppearanceScreen) mc.gui.screen();
					var box = EditorLayout.fit(screen.width, screen.height, 11).chest();
					if (!screen.mouseClicked(new MouseButtonEvent(box.cx(), box.cy(),
							new MouseButtonInfo(InputConstants.MOUSE_BUTTON_LEFT, 0)), false))
						throw new AssertionError("Chest click");
				});
				context.waitForScreen(ContainerScreen.class);
				context.waitTicks(6);
				context.runOnClient(mc -> {
					var menu = (ChestMenu) mc.player.containerMenu;
					if (menu.getRowCount() != level.rows || menu.getSlot(0).getItem().getCount() != 32)
						throw new AssertionError("Wrong rows or missing planks");
				});
				context.takeScreenshot("chest-level-" + level.number());
				world.getServer().runOnServer(server -> {
					var p = server.getPlayerList().getPlayers().getFirst();
					var menu = (ChestMenu) p.containerMenu;
					for (var item : new net.minecraft.world.item.Item[]{Items.SHULKER_BOX, Items.DYED_BUNDLE.blue()}) {
						p.getInventory().setItem(0, new ItemStack(item));
						menu.clicked(1, 0, ContainerInput.SWAP, p);
						if (!p.getInventory().getItem(0).is(item) || menu.getSlot(1).hasItem())
							throw new AssertionError("Hotbar swap");
						p.getInventory().setItem(0, ItemStack.EMPTY);
						p.getInventory().setItem(9, new ItemStack(item));
						menu.clicked(level.slots(), 0, ContainerInput.QUICK_MOVE, p);
						if (!p.getInventory().getItem(9).is(item)) throw new AssertionError("Shift click");
						menu.clicked(level.slots(), 0, ContainerInput.PICKUP, p);
						menu.clicked(1, 0, ContainerInput.PICKUP, p);
						if (!menu.getCarried().is(item) || menu.getSlot(1).hasItem()) throw new AssertionError("Pickup");
						menu.clicked(level.slots(), 0, ContainerInput.PICKUP, p);
						p.getInventory().setItem(9, ItemStack.EMPTY);
					}
					if (level == DotLevel.FIVE) {
						menu.getSlot(53).set(new ItemStack(Items.DIAMOND));
						DotSync.syncVitals(p, new DotVitals(DotVitals.LIMIT, 0, 0));
						if (menu.stillValid(p) || p.containerMenu == menu || DotSync.level(p) != DotLevel.ONE)
							throw new AssertionError("Starvation did not lock chest");
						DotSync.syncVitals(p, new DotVitals(DotVitals.LIMIT, 80, 0));
						if (menu.stillValid(p) || !DotSync.chest(p).item(53).is(Items.DIAMOND))
							throw new AssertionError("Ritual exposed or lost items");
						DotSync.syncVitals(p, DotVitals.FED);
						if (!p.getInventory().contains(new ItemStack(Items.DIAMOND))
								|| !DotSync.chest(p).item(53).isEmpty()) throw new AssertionError("Recovery");
					}
				});
				if (level != DotLevel.FIVE) input.pressKey(InputConstants.KEY_ESCAPE);
				context.waitFor(mc -> mc.gui.screen() == null);
				if (level == DotLevel.THREE) {
					world.getServer().runOnServer(server -> {
						var p = server.getPlayerList().getPlayers().getFirst();
						p.kill(p.level());
					});
					context.waitForScreen(net.minecraft.client.gui.screens.DeathScreen.class);
					context.runOnClient(mc -> mc.player.respawn());
					context.waitFor(mc -> mc.gui.screen() == null && mc.player.isAlive()
							&& DotSync.level(mc.player) == DotLevel.THREE);
					world.getServer().runOnServer(server -> {
						var p = server.getPlayerList().getPlayers().getFirst();
						if (DotSync.chest(p).item(0).getCount() != 32) throw new AssertionError("Lost chest at respawn");
					});
				}
			}
		}
	}
}
