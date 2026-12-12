package dev.dotopia.avatar;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import dev.dotopia.avatar.model.AvatarAppearance;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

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

	static AvatarSettings load(Path file) {
		AvatarSettings settings = new AvatarSettings();
		boolean write = true;
		if (Files.exists(file)) {
			try {
				AvatarSettings read = GSON.fromJson(Files.readString(file, StandardCharsets.UTF_8), AvatarSettings.class);
				if (read != null) settings = read;
			} catch (IOException | JsonParseException e) {
				LOG.error("{} is invalid; using defaults for this run: {}", file.getFileName(), e.getMessage());
				write = false;
			}
		}
		if (settings.appearance == null) settings.appearance = new Appearance();
		if (Float.isNaN(settings.scale)) settings.scale = DEFAULT_SCALE;
		settings.scale = Math.max(MIN_SCALE, Math.min(MAX_SCALE, settings.scale));
		if (write) {
			try {
				Files.createDirectories(file.getParent());
				Files.writeString(file, GSON.toJson(settings), StandardCharsets.UTF_8);
			} catch (IOException e) {
				LOG.error("Could not write {}: {}", file, e.getMessage());
			}
		}
		return settings;
	}
}
