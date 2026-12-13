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
				var level = s.overworld();
				double x = host.getX(), z = host.getZ();
				double y = level.getHeight(net.minecraft.world.level.levelgen.Heightmap.Types.MOTION_BLOCKING, (int) x, (int) z);
				host.teleportTo(level, x, y, z, java.util.Set.of(), 0, 0, true);
				guest.teleportTo(level, x, y, z + 5, java.util.Set.of(), 180, 0, true);
			});
			context.waitTicks(80);
			context.takeScreenshot("two-dots-host");
			System.out.println("TWO DOTS host screenshot");
			world.getServer().waitFor(s -> s.getPlayerList().getPlayers().size() == 1, TIMEOUT);
		}
	}

	private static void guest(ClientGameTestContext context) {
		context.runOnClient(mc -> ConnectScreen.startConnecting(new TitleScreen(), mc, ServerAddress.parseString("localhost:" + PORT),
				new ServerData("Dotopia host", "localhost:" + PORT, ServerData.Type.LAN), false, null));
		context.waitFor(mc -> mc.level != null && mc.player != null && mc.level.players().size() == 2, TIMEOUT);
		context.waitTicks(140);
		context.takeScreenshot("two-dots-guest");
		System.out.println("TWO DOTS guest screenshot");
		context.runOnClient(mc -> mc.disconnectWithProgressScreen());
		context.waitFor(mc -> mc.level == null, TIMEOUT);
		context.setScreen(TitleScreen::new);
	}
}
