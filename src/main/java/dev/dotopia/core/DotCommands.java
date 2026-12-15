package dev.dotopia.core;

import dev.dotopia.network.DotLevel;

import java.util.Locale;
import java.util.regex.Pattern;

/** Authorize the exact text that will be dispatched. Unknown roots and subcommands fail closed. */
final class DotCommands {
	private static final String COORD = "(?:~(?:-?\\d+(?:\\.\\d+)?)?|-?\\d+(?:\\.\\d+)?)";
	private static final Pattern SELF_TP = Pattern.compile("(?:@s )?" + COORD + " " + COORD + " " + COORD);
	private static final Pattern LIGHT_EFFECT = Pattern.compile(
			"give @s (?:minecraft:)?(?:speed|haste|jump_boost|night_vision|water_breathing|slow_falling)"
					+ "(?: (?:[1-9]|[1-5][0-9]|60)(?: 0(?: (?:true|false))?)?)?");

	private DotCommands() {}

	static void require(DotLevel level, int minimum) {
		if (level.number() < minimum)
			throw new WorldOps.Reject("level_too_low", "esta acao requer nivel " + minimum);
	}

	static String authorize(String input, DotLevel level, boolean enabled, boolean cheats) {
		if (!enabled) throw new WorldOps.Reject("commands_disabled", "comandos desligados em config/dotopia.json");
		String text = input.trim();
		if (text.startsWith("/")) text = text.substring(1).trim();
		String[] parts = text.split(" +", 2);
		String root = parts[0].toLowerCase(Locale.ROOT);
		String args = parts.length == 2 ? parts[1] : "";
		if (root.startsWith("minecraft:")) root = root.substring("minecraft:".length());
		if (root.equals("teleport")) root = "tp";
		if (root.equals("time") || root.equals("effect")) args = args.toLowerCase(Locale.ROOT);
		int minimum = switch (root) {
			case "locate" -> 3;
			case "seed" -> args.isEmpty() ? 3 : 0;
			case "time" -> args.startsWith("query ") ? 3 : args.startsWith("set ") ? 4 : 0;
			case "tp" -> SELF_TP.matcher(args).matches() ? 4 : 0;
			case "effect" -> LIGHT_EFFECT.matcher(args).matches() ? 4 : 0;
			case "weather", "kill" -> 5;
			default -> 0;
		};
		if (minimum == 0) {
			if (!cheats || root.equals("tp") || root.equals("effect"))
				throw new WorldOps.Reject("command_not_allowed", "comando ou argumentos fora da lista");
			minimum = 5;
		}
		require(level, minimum);
		return root + (args.isEmpty() ? "" : " " + args);
	}
}
