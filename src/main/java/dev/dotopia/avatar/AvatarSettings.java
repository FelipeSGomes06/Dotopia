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
		if (settings.placement == null) settings.placement = new Placement();
		if (settings.companionDot == null || settings.companionDot.isBlank()) settings.companionDot = "auto";
		settings.placement.clamp();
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
