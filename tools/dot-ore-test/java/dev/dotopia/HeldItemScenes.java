package dev.dotopia;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;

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
			capture(context, world, center, primary, secondary, Items.AIR, prefix);
		}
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
				var frame = java.nio.file.Path.of("screenshots", (prefix.equals("dotium") ? "hand-%03d.png" : prefix + "-hand-%03d.png").formatted(i));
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
