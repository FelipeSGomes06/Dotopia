package dev.dotopia.core;

import dev.dotopia.network.DotLevel;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

class DotCommandsTest {
	@Test void commandProgression() {
		for (DotLevel rank : DotLevel.values()) {
			for (String cmd : new String[]{"/SEED", "/minecraft:locate biome plains", "time query day",
					"time set noon", "teleport @s ~ ~1 ~", "TP 1 2 3", "effect give @s speed 60 0",
					"weather clear", "/MiNeCrAfT:KiLL @e"}) {
				int minimum = switch (cmd.split(" ")[0]) {
					case "/SEED", "/minecraft:locate" -> 3;
					case "time" -> cmd.contains("query") ? 3 : 4;
					case "weather", "/MiNeCrAfT:KiLL" -> 5;
					default -> 4;
				};
				if (rank.number() >= minimum) assertDoesNotThrow(() -> DotCommands.authorize(cmd, rank, true, false));
				else assertEquals("level_too_low", assertThrows(WorldOps.Reject.class,
						() -> DotCommands.authorize(cmd, rank, true, false)).code, cmd);
			}
		}
		assertEquals("tp @s ~ ~ ~", DotCommands.authorize("/TELEPORT @s ~ ~ ~", DotLevel.FOUR, true, false));
	}

	@Test void noEscapeViaAliasesNamespacesOrArguments() {
		for (String cmd : new String[]{"give", "gamemode", "op", "deop", "summon", "fill", "setblock", "clone",
				"execute", "/EXECUTE run give @s stone", "minecraft:execute run kill @a", "other:seed",
				"teleport @a 1 2 3", "tp Player ~ ~ ~", "time add 1", "effect give @s speed 61",
				"effect give @s speed 20 1", "effect give @a speed", "effect give @s instant_damage", "function", "unknown"}) {
			assertEquals("command_not_allowed", assertThrows(WorldOps.Reject.class,
					() -> DotCommands.authorize(cmd, DotLevel.FIVE, true, false)).code, cmd);
			assertEquals("commands_disabled", assertThrows(WorldOps.Reject.class,
					() -> DotCommands.authorize(cmd, DotLevel.FIVE, false, true)).code);
		}
		assertEquals("give @s dirt", DotCommands.authorize("/give @s dirt", DotLevel.FIVE, true, true));
	}

	@Test void legacyRadiusSurvivesConfigRewriteWithoutCappingTheDot(@org.junit.jupiter.api.io.TempDir java.nio.file.Path dir)
			throws java.io.IOException {
		var file = dir.resolve("dotopia.json");
		java.nio.file.Files.writeString(file, "{\"max_radius\":3,\"commands_enabled\":false}");
		var config = Config.load(file);
		assertFalse(config.commands_enabled);
		assertEquals(3, com.google.gson.JsonParser.parseString(java.nio.file.Files.readString(file))
				.getAsJsonObject().get("max_radius").getAsInt());
		assertTrue(DotLevel.ONE.inRange(64));
	}

	@Test void bridgeDoesNotGuessTheOwner() {
		var bindings = new Config.Ponte();
		var host = UUID.randomUUID();
		var friend = UUID.randomUUID();
		assertEquals(host, bindings.owner("local", host));
		assertNull(bindings.owner("cta_guest", host));
		bindings.players.put("cta_guest", "invalid");
		assertNull(bindings.owner("cta_guest", host));
		bindings.players.put("cta_guest", friend.toString());
		assertEquals(friend, bindings.owner("cta_guest", host));
	}
}
