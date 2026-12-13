package dev.dotopia.core;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import java.util.regex.Pattern;

/**
 * The enumerated agent operations, validated at the HTTP boundary. Records give a stable
 * toString, used as the request fingerprint for request_id de-duplication.
 */
public sealed interface Action {
	int MAX_TEXT = 500;
	int MAX_INSPECT_RADIUS = 2;
	/** Same limit as a command typed in chat. */
	int MAX_COMMAND = 256;

	String type();

	record Inspect(int radius) implements Action {
		public String type() { return "inspect"; }
	}

	record Move(int x, int y, int z) implements Action {
		public String type() { return "move"; }
	}

	record PlaceBlock(int x, int y, int z, String blockId) implements Action {
		public String type() { return "place_block"; }
	}

	record BreakBlock(int x, int y, int z) implements Action {
		public String type() { return "break_block"; }
	}

	record Say(String text) implements Action {
		public String type() { return "say"; }
	}

	record Command(String command) implements Action {
		public String type() { return "command"; }
	}

	Pattern BLOCK_ID = Pattern.compile("(minecraft:)?[a-z0-9_]{1,64}");

	static Action parse(String type, JsonObject args) {
		if (args == null) args = new JsonObject();
		return switch (type) {
			case "inspect" -> {
				int r = args.has("radius") ? integer(args, "radius", 0, MAX_INSPECT_RADIUS) : 1;
				yield new Inspect(r);
			}
			case "move" -> new Move(coord(args, "x"), coord(args, "y"), coord(args, "z"));
			case "place_block" -> {
				String id = string(args, "block_id", 74);
				if (!BLOCK_ID.matcher(id).matches()) throw new IllegalArgumentException("block_id deve ser um id vanilla, ex.: minecraft:stone");
				if (!id.startsWith("minecraft:")) id = "minecraft:" + id;
				yield new PlaceBlock(coord(args, "x"), coord(args, "y"), coord(args, "z"), id);
			}
			case "break_block" -> new BreakBlock(coord(args, "x"), coord(args, "y"), coord(args, "z"));
			case "say" -> new Say(cleanText(string(args, "text", MAX_TEXT)));
			case "command" -> {
				String c = cleanText(string(args, "command", MAX_COMMAND + 1));
				if (c.startsWith("/")) c = c.substring(1).trim();
				if (c.isEmpty() || c.length() > MAX_COMMAND) throw new IllegalArgumentException("command deve ter 1 a " + MAX_COMMAND + " caracteres");
				yield new Command(c);
			}
			default -> throw new IllegalArgumentException("type desconhecido: use inspect, move, place_block, break_block, say ou command");
		};
	}

	/** Single line, no control chars or legacy section-sign formatting; rejects empty text. */
	static String cleanText(String s) {
		String out = s.replaceAll("§.?", "").replaceAll("[\\p{Cntrl}\\s]+", " ").trim();
		if (out.isEmpty()) throw new IllegalArgumentException("text vazio");
		return out;
	}

	private static int coord(JsonObject a, String key) {
		return integer(a, key, -30_000_000, 30_000_000);
	}

	private static int integer(JsonObject a, String key, int min, int max) {
		JsonElement e = a.get(key);
		if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber())
			throw new IllegalArgumentException(key + " deve ser um numero inteiro");
		double d = e.getAsDouble();
		if (d != Math.rint(d) || d < min || d > max)
			throw new IllegalArgumentException(key + " deve ser inteiro entre " + min + " e " + max);
		return (int) d;
	}

	private static String string(JsonObject a, String key, int maxLen) {
		JsonElement e = a.get(key);
		if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString())
			throw new IllegalArgumentException(key + " deve ser texto");
		String s = e.getAsString();
		if (s.length() > maxLen) throw new IllegalArgumentException(key + " excede " + maxLen + " caracteres");
		return s;
	}
}
