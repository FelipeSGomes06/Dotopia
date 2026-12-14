package dev.dotopia.network;

import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.client.gui.screens.ConnectScreen;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.multiplayer.ServerData;
import net.minecraft.client.multiplayer.resolver.ServerAddress;
import net.minecraft.client.server.IntegratedServer;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;

import java.util.List;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.EntityTypes;
import net.minecraft.world.entity.EntitySpawnReason;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;

/**
 * Two real clients in one world: {@code -Ptwo=host} opens a LAN world, {@code -Ptwo=guest} joins it. Each takes a
 * screenshot facing the other player, whose Dot must show with the look that player chose.
 */
public class TwoDotsGameTest implements FabricClientGameTest {
	private static final int PORT = 25599;
	private static final int TIMEOUT = 20 * 240;

	@Override
	public void runTest(ClientGameTestContext context) {
		if ("guest".equals(System.getProperty("test.two"))) guest(context);
		else host(context);
	}

	private static void host(ClientGameTestContext context) {
		try (var world = context.worldBuilder().create()) {
			world.getConnection().waitForChunksDownload();
			world.getServer().runOnServer(s -> {
				IntegratedServer server = (IntegratedServer) s;
				server.setUsesAuthentication(false); // dev accounts are offline
				if (!server.publishServer(MinecraftServer.MultiplayerScope.LAN, PORT)) throw new AssertionError("LAN");
			});
			world.getServer().runCommand("time set noon");
			System.out.println("TWO DOTS host open on " + PORT);
			world.getServer().waitFor(s -> s.getPlayerList().getPlayers().size() == 2, TIMEOUT);
			world.getServer().runOnServer(s -> {
				List<ServerPlayer> players = s.getPlayerList().getPlayers();
				ServerPlayer host = players.get(0), guest = players.get(1);
				s.setDifficulty(net.minecraft.world.Difficulty.NORMAL, true);
				var level = s.overworld();
				double x = host.getX(), z = host.getZ();
				double y = 190;
				boolean far = Boolean.getBoolean("test.defenseFar");
				var base = BlockPos.containing(x, y, z);
				for (var pos : BlockPos.betweenClosed(base.offset(-6,-1,-5), base.offset(5,-1,far ? 15 : 7)))
					if (pos.getZ() > base.getZ() - 3) level.setBlockAndUpdate(pos, Blocks.DEEPSLATE_TILES.defaultBlockState());
				for (var pos : BlockPos.betweenClosed(base.offset(-6,4,-4), base.offset(-2,4,-4)))
					level.setBlockAndUpdate(pos, Blocks.WATER.defaultBlockState());
				if (far) {
					for (int h = 0; h < 3; h++)
						level.setBlockAndUpdate(base.offset(-2, h, 4), Blocks.CHISELED_DEEPSLATE.defaultBlockState());
				}
				host.setGameMode(GameType.SURVIVAL);
				guest.setGameMode(GameType.CREATIVE);
				host.teleportTo(level, x, y, z, java.util.Set.of(), 0, 0, true);
				guest.teleportTo(level, x, y, z + (far ? 14 : 6), java.util.Set.of(), 180, -2, true);
			});
			context.waitTicks(80);
			context.takeScreenshot("two-dots-host");
			System.out.println("TWO DOTS host screenshot");
			world.getServer().runOnServer(s -> {
				var owner = s.getPlayerList().getPlayers().getFirst();
				var mob = EntityTypes.HUSK.create(owner.level(), EntitySpawnReason.COMMAND);
				mob.snapTo(owner.getX() - 3.8, owner.getY(), owner.getZ() + 1, 0, 0);
				mob.setNoAi(true);
				owner.level().addFreshEntity(mob);
				for (int i = 0; i < 4; i++) DotSync.upgrade(owner);
				owner.hurtServer(owner.level(), owner.damageSources().mobAttack(mob), 1);
				if (DotSync.defense(owner) == null) throw new AssertionError("No defense");
			});
			world.getServer().waitFor(s -> s.getPlayerList().getPlayers().size() == 1, TIMEOUT);
		}
	}

	private static void guest(ClientGameTestContext context) {
		context.runOnClient(mc -> ConnectScreen.startConnecting(new TitleScreen(), mc, ServerAddress.parseString("localhost:" + PORT),
				new ServerData("Dotopia host", "localhost:" + PORT, ServerData.Type.LAN), false, null));
		context.waitFor(mc -> mc.level != null && mc.player != null && mc.level.players().size() == 2, TIMEOUT);
		context.runOnClient(mc -> {
			mc.options.cloudStatus().set(net.minecraft.client.CloudStatus.FANCY);
			mc.gui.toastManager().clear();
		});
		context.waitFor(mc -> mc.level.players().stream().anyMatch(p -> p != mc.player && DotSync.defense(p) != null), TIMEOUT);
		context.waitTicks(12);
		context.takeScreenshot("friend-aura");
		context.waitTicks(19);
		context.takeScreenshot("friend-beam");
		context.waitTicks(2);
		context.takeScreenshot("friend-impact");
		context.waitTicks(27);
		context.takeScreenshot("two-dots-guest");
		System.out.println("TWO DOTS guest screenshot");
		context.runOnClient(mc -> mc.disconnectWithProgressScreen());
		context.waitFor(mc -> mc.level == null, TIMEOUT);
		context.setScreen(TitleScreen::new);
	}
}
