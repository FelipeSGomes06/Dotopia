package dev.dotopia.gameplay.dotium;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.client.renderer.block.dispatch.BlockStateModelPart;
import net.minecraft.client.renderer.chunk.ChunkSectionLayer;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.CraftingInput;
import net.minecraft.world.item.crafting.RecipeType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.WallTorchBlock;

import java.util.ArrayList;
import java.util.List;

final class TorchScenes {
	static void run(ClientGameTestContext context) {
		var floor = BuiltInRegistries.BLOCK.getOptional(DotiumContent.TORCH).orElseThrow().defaultBlockState();
		var wall = BuiltInRegistries.BLOCK.getOptional(DotiumContent.WALL_TORCH).orElseThrow()
				.defaultBlockState().setValue(WallTorchBlock.FACING, Direction.NORTH);
		if (wall.getBlock().asItem() != floor.getBlock().asItem()) throw new AssertionError("Wall item");
		var raw = BuiltInRegistries.ITEM.getOptional(DotiumContent.RAW).orElseThrow();
		try (var world = context.worldBuilder().setUseConsistentSettings(false)
				.adjustSettings(settings -> settings.setSeed("20261211")).create()) {
			world.getConnection().waitForChunksDownload();
			var base = world.getServer().computeOnServer(server -> {
				var level = server.overworld();
				var player = server.getPlayerList().getPlayers().getFirst();
				var input = CraftingInput.of(1, 2, List.of(new ItemStack(raw), new ItemStack(Items.STICK)));
				var output = server.getRecipeManager().getRecipeFor(RecipeType.CRAFTING, input, level)
						.orElseThrow().value().assemble(input);
				if (!output.is(floor.getBlock().asItem()) || output.getCount() != 4) throw new AssertionError("Recipe");
				player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(raw));
				var origin = player.blockPosition().atY(32);
				for (var pos : BlockPos.betweenClosed(origin.offset(-8, -1, -8), origin.offset(8, 5, 12))) {
					int x = pos.getX() - origin.getX(), y = pos.getY() - origin.getY(), z = pos.getZ() - origin.getZ();
					boolean shell = Math.abs(x) == 8 || y == 5 || z == -8 || z == 12;
					var block = y == -1 ? Blocks.DEEPSLATE_TILES : shell ? Blocks.DEEPSLATE : Blocks.AIR;
					if (x == 1 && z == 9 && y >= 0) block = Blocks.POLISHED_DEEPSLATE;
					level.setBlockAndUpdate(pos, block.defaultBlockState());
				}
				player.teleportTo(origin.getX() + .5, origin.getY(), origin.getZ() - 5.5);
				return origin;
			});
			var root = base.offset(5, 0, 9);
			var bracket = base.offset(1, 1, 8);
			var middle = base.offset(3, 0, 4);
			var near = base.offset(-2, 0, 2);
			var last = base.offset(-2, 0, -2);
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.waitTicks(6);
			world.getServer().runOnServer(server -> {
				var player = server.getPlayerList().getPlayers().getFirst();
				if (!player.getRecipeBook().contains(ResourceKey.create(Registries.RECIPE, DotiumContent.TORCH)))
					throw new AssertionError("Recipe not unlocked");
				var level = server.overworld();
				var stack = new ItemStack(floor.getBlock(), 2);
				player.setItemInHand(InteractionHand.MAIN_HAND, stack);
				for (var face : List.of(Direction.UP, Direction.NORTH)) {
					var target = face == Direction.UP ? root : bracket;
					var hit = new BlockHitResult(Vec3.atCenterOf(target).relative(face, -.5),
							face, target.relative(face.getOpposite()), false);
					stack.useOn(new UseOnContext(player, InteractionHand.MAIN_HAND, hit));
				}
				if (level.getBlockState(root) != floor || level.getBlockState(bracket) != wall)
					throw new AssertionError("Standing and wall placement");
				player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
				level.setBlockAndUpdate(middle, floor);
				level.setBlockAndUpdate(near, floor);
				check(level, bracket, root);
				check(level, middle, bracket);
				check(level, near, middle);
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.runOnClient(mc -> {
				mc.player.setYRot(0);
				mc.player.setXRot(8);
				mc.gui.toastManager().clear();
				if (!mc.gui.hud.isHidden()) mc.gui.hud.toggle();
				for (var state : List.of(floor, wall)) {
					var model = mc.getModelManager().getBlockStateModelSet().get(state);
					var parts = new ArrayList<BlockStateModelPart>();
					model.collectParts(RandomSource.create(0), parts);
					var layers = parts.stream().flatMap(part -> part.getQuads(null).stream())
							.map(q -> q.materialInfo().layer()).distinct().toList();
					if (!layers.contains(ChunkSectionLayer.CUTOUT) || layers.contains(ChunkSectionLayer.TRANSLUCENT)
							|| state.getLightEmission() != 14 || !state.getCollisionShape(mc.level, base).isEmpty())
						throw new AssertionError("Torch model/light/collision " + state + " " + layers);
				}
			});
			context.waitTicks(22);
			world.getServer().runOnServer(server -> server.overworld().setBlockAndUpdate(last, floor));
			context.waitFor(mc -> linked(mc.level, last, near));
			context.waitTicks(2);
			context.takeScreenshot("torch-connect");
			context.waitTicks(11);
			context.takeScreenshot("torch-arrival");
			context.waitTicks(12);
			context.takeScreenshot("torch-path");
			context.waitTicks(7);
			context.takeScreenshot("torch-motes");
			var particles = context.computeOnClient(mc -> mc.options.particles().get());
			try {
				context.runOnClient(mc -> mc.options.particles().set(ParticleStatus.MINIMAL));
				context.waitTicks(60);
				context.takeScreenshot("torch-minimal");
			} finally {
				context.runOnClient(mc -> mc.options.particles().set(particles));
			}
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				for (int y = 0; y <= 4; y++) for (int x = -6; x < 0; x++) {
					level.setBlockAndUpdate(base.offset(x, y, 6), Blocks.GLASS.defaultBlockState());
					level.setBlockAndUpdate(base.offset(x, y, 8), Blocks.DEEPSLATE.defaultBlockState());
					level.setBlockAndUpdate(base.offset(x, y, 7),
							(x == -6 || x == -1 ? Blocks.DEEPSLATE : Blocks.WATER).defaultBlockState());
				}
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.waitTicks(10);
			context.takeScreenshot("torch-water-glass");
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				level.destroyBlock(middle, true);
				if (level.getEntitiesOfClass(ItemEntity.class, new AABB(middle).inflate(.5),
						drop -> drop.getItem().is(floor.getBlock().asItem())).size() != 1)
					throw new AssertionError("Missing torch drop");
				check(level, near, bracket);
				check(level, last, near);
			});
			context.waitFor(mc -> mc.level.isEmptyBlock(middle));
			context.waitTick();
			context.takeScreenshot("torch-break");
			context.waitFor(mc -> linked(mc.level, near, bracket));
			context.waitTicks(22);
			context.takeScreenshot("torch-relinked");
			world.getServer().runOnServer(server -> server.getPlayerList().getPlayers().getFirst()
					.teleportTo(base.getX() - .45, base.getY(), base.getZ() + 1.1));
			world.getConnection().waitForClientboundPackets();
			context.runOnClient(mc -> {
				mc.player.setYRot(37);
				mc.player.setXRot(27);
			});
			context.waitTicks(8);
			context.takeScreenshot("torch-detail");
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				var isolated = base.offset(-5, 0, -2);
				for (Direction face : Direction.Plane.HORIZONTAL)
					level.setBlockAndUpdate(isolated.relative(face), Blocks.STONE.defaultBlockState());
				level.setBlockAndUpdate(isolated, floor);
				if (!(level.getBlockEntity(isolated) instanceof TorchLink link) || link.previous() != null)
					throw new AssertionError("Linked through stone");
				level.destroyBlock(bracket.south(), false);
				if (!level.isEmptyBlock(bracket) || level.getEntitiesOfClass(ItemEntity.class,
						new AABB(bracket).inflate(.5), item -> item.getItem().is(floor.getBlock().asItem())).size() != 1)
					throw new AssertionError("Missing wall torch drop");
				var drop = new ItemEntity(level, base.getX() + .5, base.getY() + .1, base.getZ() - .5,
						new ItemStack(floor.getBlock()), 0, 0, 0);
				drop.setNeverPickUp();
				level.addFreshEntity(drop);
				server.getPlayerList().getPlayers().getFirst().teleportTo(
						base.getX() + .5, base.getY(), base.getZ() - 2.3);
			});
			world.getConnection().waitForClientboundPackets();
			context.runOnClient(mc -> {
				mc.player.setYRot(0);
				mc.player.setXRot(34);
			});
			context.waitTicks(18);
			context.takeScreenshot("torch-ground");
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				for (int z = 0; z <= 5; z++) for (int x = -7; x <= 7; x++) {
					level.setBlockAndUpdate(base.offset(x, 0, z), floor);
				}
				server.getPlayerList().getPlayers().getFirst().teleportTo(
						base.getX() + .5, base.getY(), base.getZ() - 6.5);
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.runOnClient(mc -> mc.player.setXRot(7));
			context.waitTicks(24);
			context.takeScreenshot("torch-density");
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				for (var pos : BlockPos.betweenClosed(base.offset(-7, 0, -4), base.offset(7, 4, 11)))
					level.setBlockAndUpdate(pos, Blocks.AIR.defaultBlockState());
				for (int x : new int[]{-6, 6}) level.setBlockAndUpdate(base.offset(x, 0, 3), floor);
				for (int y = 0; y <= 4; y++) {
					for (int x = -2; x <= 2; x++)
						level.setBlockAndUpdate(base.offset(x, y, 3), Blocks.WATER.defaultBlockState());
					for (int x : new int[]{-3, 3})
						level.setBlockAndUpdate(base.offset(x, y, 3), Blocks.GLASS.defaultBlockState());
				}
				level.setBlockAndUpdate(base.offset(1, 0, 1), Blocks.STONE.defaultBlockState());
				level.setBlockAndUpdate(base.offset(1, 1, 1), Blocks.STONE.defaultBlockState());
				server.getPlayerList().getPlayers().getFirst().teleportTo(
						base.getX() + .5, base.getY(), base.getZ() - 3.5);
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.waitTicks(19);
			context.takeScreenshot("torch-waterfall");
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				level.destroyBlock(base.offset(-6, 0, 3), false);
				for (int y = 0; y <= 4; y++) {
					level.setBlockAndUpdate(base.offset(1, y, 1), Blocks.AIR.defaultBlockState());
					for (int x = -3; x <= 3; x++)
						level.setBlockAndUpdate(base.offset(x, y, 3),
								(y < 3 ? Blocks.WATER : Blocks.AIR).defaultBlockState());
				}
				level.setBlockAndUpdate(base.offset(-5, 3, 3), Blocks.STONE.defaultBlockState());
				level.setBlockAndUpdate(base.offset(-5, 4, 3), floor);
				check(level, base.offset(-5, 4, 3), base.offset(6, 0, 3));
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.runOnClient(mc -> mc.player.setXRot(-8));
			context.waitTicks(20);
			context.takeScreenshot("torch-water-diagonal");

			var clouds = context.computeOnClient(mc -> mc.options.cloudStatus().get());
			world.getServer().runOnServer(server -> {
				var level = server.overworld();
				var sky = base.atY(166);
				for (var pos : BlockPos.betweenClosed(sky.offset(-2, -1, -2), sky.offset(2, -1, 1)))
					level.setBlockAndUpdate(pos, Blocks.STONE.defaultBlockState());
				for (int x : new int[]{-4, 4}) {
					var pos = sky.offset(x, 2, 5);
					level.setBlockAndUpdate(pos.below(), Blocks.STONE.defaultBlockState());
					level.setBlockAndUpdate(pos, floor);
				}
				server.getPlayerList().getPlayers().getFirst().teleportTo(
						sky.getX() + .5, sky.getY(), sky.getZ() + .5);
			});
			world.getConnection().waitForClientboundPackets();
			world.getConnection().waitForChunksRender();
			context.runOnClient(mc -> {
				mc.options.cloudStatus().set(net.minecraft.client.CloudStatus.FANCY);
				mc.player.setXRot(-12);
			});
			for (String phase : List.of("noon", "midnight")) {
				world.getServer().runCommand("time set " + phase);
				context.waitTicks(35);
				context.takeScreenshot("torch-clouds-" + phase);
			}
			world.getServer().runOnServer(server -> {
				var sky = base.atY(166);
				server.getPlayerList().getPlayers().getFirst().teleportTo(
						sky.getX() + .5, sky.getY(), sky.getZ() + 1.5);
			});
			world.getConnection().waitForClientboundPackets();
			context.waitTicks(10);
			context.takeScreenshot("torch-clouds-close");
			context.runOnClient(mc -> mc.options.cloudStatus().set(clouds));
			context.runOnClient(mc -> { if (mc.gui.hud.isHidden()) mc.gui.hud.toggle(); });
		}
	}

	private static boolean linked(Level level, BlockPos pos, BlockPos parent) {
		return level.getBlockEntity(pos) instanceof TorchLink link && parent.equals(link.previous()) && link.linkedAt() >= 0;
	}

	private static void check(Level level, BlockPos pos, BlockPos parent) {
		if (!linked(level, pos, parent)) throw new AssertionError("Missing link " + pos + " -> " + parent);
	}
}
