package dev.dotopia.avatar;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import com.google.gson.annotations.SerializedName;
import dev.dotopia.avatar.model.AvatarAppearance;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.nio.file.AtomicMoveNotSupportedException;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * {@code config/dotopia-avatar.json}, separate from the Companion Core's {@code dotopia.json} so the optional
 * visual subsystem never affects Core configuration. Field names are the JSON keys; read once at game start.
 */
final class AvatarSettings {
	private static final Logger LOG = LoggerFactory.getLogger("dotopia/avatar");
	private static final Gson GSON = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();
	static final float MIN_SCALE = 0.1f;
	static final float MAX_SCALE = 2.0f;
	static final float DEFAULT_SCALE = 0.5f;

	/** false = the avatar subsystem stays idle; the Companion Core runs as before. */
	boolean enabled = true;
	/** World size of the avatar: 1.0 = body 1 block wide (the asset's native size). */
	float scale = DEFAULT_SCALE;
	/** Catalog IDs; anything outside the V1 release falls back per the catalog. Null = the catalog default. */
	Appearance appearance = new Appearance();
	/** Where the companion floats relative to the player, in blocks. */
	Placement placement = new Placement();
	/**
	 * Which Dot identity this avatar shows: the Core's Dot id ({@code local} for the local API, a Red account id over
	 * the bridge), or {@code auto} for the first Dot that acts in each session. Other Dots never drive this avatar.
	 */
	@SerializedName("companion_dot")
	String companionDot = "auto";

	/**
	 * Defaults keep the body inside the first-person view (about 30° right of the crosshair, slightly above eye
	 * level), clear of the crosshair and of the held item; see the Integration 02 report.
	 */
	static final class Placement {
		static final double MAX_SIDE = 3.0;
		static final double MIN_FORWARD = 0.5;
		static final double MAX_FORWARD = 4.0;
		static final double MAX_HEIGHT = 3.0;

		/** To the player's right (negative = left). */
		double side = 1.0;
		/** Ahead of the player. */
		double forward = 1.7;
		/** Body centre above the player's feet (player eyes are at 1.62). */
		double height = 1.72;

		AvatarFollower.Offsets toOffsets() {
			return new AvatarFollower.Offsets(side, forward, height);
		}

		void clamp() {
			side = finiteOr(side, 1.0, -MAX_SIDE, MAX_SIDE);
			forward = finiteOr(forward, 1.7, MIN_FORWARD, MAX_FORWARD);
			height = finiteOr(height, 1.72, 0.0, MAX_HEIGHT);
		}

		private static double finiteOr(double value, double fallback, double min, double max) {
			return Double.isFinite(value) ? Math.max(min, Math.min(max, value)) : fallback;
		}
	}

	static final class Appearance {
		String body = "body_sphere";
		String color = "color_white";
		String eyes = "eyes_oval";
		String material = "mat_smooth";
		String accessory = "acc_none";

		AvatarAppearance toAppearance() {
			return new AvatarAppearance(body, color, eyes, material, accessory);
		}
	}

	/** A malformed field must not discard unrelated settings such as the bound Dot. */
	private static JsonObject readDocument(String raw) {
		JsonObject document = JsonParser.parseString(raw).getAsJsonObject();
		JsonObject defaults = GSON.toJsonTree(new AvatarSettings()).getAsJsonObject();
		repair(document, defaults);
		return document;
	}

	private static void repair(JsonObject document, JsonObject defaults) {
		for (var field : defaults.entrySet()) {
			String key = field.getKey();
			var value = document.get(key);
			if (value == null) continue;
			var fallback = field.getValue();
			if (fallback.isJsonObject() && value.isJsonObject()) {
				repair(value.getAsJsonObject(), fallback.getAsJsonObject());
				continue;
			}
			if (value.isJsonPrimitive() && fallback.isJsonPrimitive()) {
				var expected = fallback.getAsJsonPrimitive();
				var actual = value.getAsJsonPrimitive();
				if (expected.isBoolean() && actual.isBoolean() || expected.isString() && actual.isString()
						|| expected.isNumber() && actual.isNumber() && Double.isFinite(actual.getAsDouble())) continue;
			}
			document.add(key, fallback);
		}
	}

	static AvatarSettings load(Path file) {
		AvatarSettings settings = new AvatarSettings();
		boolean write = Files.notExists(file);
		if (Files.exists(file)) {
			try {
				AvatarSettings read = GSON.fromJson(readDocument(Files.readString(file)), AvatarSettings.class);
				if (read != null) settings = read;
			} catch (IOException | JsonParseException | IllegalStateException e) {
				LOG.error("{} is invalid; using defaults for this run: {}", file.getFileName(), e.getMessage());
				write = false;
			}
		}
		if (settings.appearance == null) settings.appearance = new Appearance();
		if (settings.placement == null) settings.placement = new Placement();
		if (settings.companionDot == null || settings.companionDot.isBlank()) settings.companionDot = "auto";
		settings.placement.clamp();
		if (Float.isNaN(settings.scale)) settings.scale = DEFAULT_SCALE;
		settings.scale = Math.max(MIN_SCALE, Math.min(MAX_SCALE, settings.scale));
		if (write) {
			try {
				writeAtomic(file, GSON.toJsonTree(settings).getAsJsonObject());
			} catch (IOException e) {
				LOG.error("Could not write {}: {}", file, e.getMessage());
			}
		}
		return settings;
	}

	/** Only replace the appearance, retaining extension keys and newer edits to unrelated fields. */
	void saveAppearance(Path file, AvatarAppearance value) throws IOException {
		JsonObject document = GSON.toJsonTree(this).getAsJsonObject();
		if (Files.exists(file)) {
			String raw = Files.readString(file);
			try {
				JsonObject previous = readDocument(raw);
				GSON.fromJson(previous, AvatarSettings.class);
				document = previous;
			} catch (JsonParseException | IllegalStateException invalid) {
				Path backup = Files.createTempFile(file.toAbsolutePath().getParent(), "dotopia-avatar-invalid-", ".json");
				Files.writeString(backup, raw);
				LOG.warn("Preserved invalid settings in {}", backup.getFileName());
			}
		}
		JsonObject look = document.has("appearance") && document.get("appearance").isJsonObject()
				? document.getAsJsonObject("appearance") : new JsonObject();
		GSON.toJsonTree(value).getAsJsonObject().entrySet().forEach(e -> look.add(e.getKey(), e.getValue()));
		document.add("appearance", look);
		writeAtomic(file, document);
		appearance = GSON.fromJson(look, Appearance.class);
	}

	private static void writeAtomic(Path file, JsonObject document) throws IOException {
		Path directory = Files.createDirectories(file.toAbsolutePath().getParent());
		Path temporary = Files.createTempFile(directory, "dotopia-avatar-", ".tmp");
		try {
			Files.writeString(temporary, GSON.toJson(document), StandardCharsets.UTF_8);
			try {
				Files.move(temporary, file, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
			} catch (AtomicMoveNotSupportedException unsupported) {
				Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING);
			}
		} finally {
			Files.deleteIfExists(temporary);
		}
	}
}
