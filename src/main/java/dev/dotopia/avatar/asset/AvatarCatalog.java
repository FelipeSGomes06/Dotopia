package dev.dotopia.avatar.asset;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import dev.dotopia.avatar.model.AvatarAppearance;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.BiFunction;
import java.util.function.Function;

/**
 * The V1 subset of the asset catalog ({@code catalog/catalog.v1.json}): which IDs belong to the release,
 * the fallback for each slot, the default configuration and the sRGB colour swatches.
 */
public final class AvatarCatalog {
	/** A resolved appearance plus a note for every requested ID that was replaced by its fallback. */
	public record Resolution(AvatarAppearance appearance, List<String> substitutions) {}

	private final Map<String, Set<String>> releaseIds;
	private final Map<String, String> fallbacks;
	private final AvatarAppearance defaultAppearance;
	private final Map<String, Integer> colorsSrgb;

	private AvatarCatalog(Map<String, Set<String>> releaseIds, Map<String, String> fallbacks, AvatarAppearance defaultAppearance, Map<String, Integer> colorsSrgb) {
		this.releaseIds = releaseIds;
		this.fallbacks = fallbacks;
		this.defaultAppearance = defaultAppearance;
		this.colorsSrgb = colorsSrgb;
	}

	public static AvatarCatalog load(AvatarResources resources) throws IOException, GlbFormatException {
		return parse(new String(resources.read(AvatarAssetPaths.CATALOG), StandardCharsets.UTF_8));
	}

	static AvatarCatalog parse(String text) throws GlbFormatException {
		try {
			JsonObject root = JsonParser.parseString(text).getAsJsonObject();
			JsonObject release = root.getAsJsonObject("release_v1");
			Map<String, Set<String>> ids = new HashMap<>();
			for (Slot slot : Slot.values()) {
				List<String> entries = strings(release.getAsJsonArray(slot.key));
				Set<String> unique = new java.util.LinkedHashSet<>(entries);
				if (unique.size() != entries.size() || unique.stream().anyMatch(String::isBlank))
					throw new GlbFormatException("Invalid or duplicate V1 option in " + slot.key);
				ids.put(slot.key, java.util.Collections.unmodifiableSet(unique));
			}
			Map<String, String> fallbacks = new HashMap<>();
			for (Map.Entry<String, JsonElement> e : release.getAsJsonObject("fallbacks").entrySet())
				if (e.getValue().isJsonPrimitive() && !e.getKey().startsWith("_")) fallbacks.put(e.getKey(), e.getValue().getAsString());
			JsonObject d = release.getAsJsonObject("default_config");
			AvatarAppearance defaults = new AvatarAppearance(d.get("body").getAsString(), d.get("color").getAsString(),
					d.get("eyes").getAsString(), d.get("material").getAsString(), d.get("accessory").getAsString());
			Map<String, Integer> colors = new HashMap<>();
			for (JsonElement c : root.getAsJsonArray("colors")) {
				JsonObject o = c.getAsJsonObject();
				String id = o.get("id").getAsString();
				if (!ids.get("colors").contains(id)) continue;
				String rgb = o.get("srgb").getAsString();
				if (!rgb.matches("#[0-9A-Fa-f]{6}") || colors.put(id, Integer.parseInt(rgb.substring(1), 16)) != null)
					throw new GlbFormatException("Invalid or duplicate V1 colour");
			}
			if (!colors.keySet().equals(ids.get("colors"))) throw new GlbFormatException("Missing V1 colour");
			for (Slot slot : Slot.values()) {
				String key = slot.name().toLowerCase(java.util.Locale.ROOT);
				String initial = d.get(key).getAsString();
				Set<String> options = ids.get(slot.key);
				if (!options.contains(initial) || !options.contains(fallbacks.getOrDefault(key, initial)))
					throw new GlbFormatException("Default or fallback outside V1: " + key);
			}
			return new AvatarCatalog(Map.copyOf(ids), Map.copyOf(fallbacks), defaults, Map.copyOf(colors));
		} catch (JsonParseException | IllegalStateException | NullPointerException | NumberFormatException | ClassCastException | UnsupportedOperationException e) {
			throw new GlbFormatException("catalog.v1.json is not a valid V1 catalog", e);
		}
	}

	public enum Slot {
		BODY("bodies", AvatarAppearance::withBody), EYES("eyes", AvatarAppearance::withEyes),
		COLOR("colors", AvatarAppearance::withColor), MATERIAL("materials", AvatarAppearance::withMaterial),
		ACCESSORY("accessories", AvatarAppearance::withAccessory);

		private final String key;
		private final BiFunction<AvatarAppearance, String, AvatarAppearance> replace;

		Slot(String key, BiFunction<AvatarAppearance, String, AvatarAppearance> replace) {
			this.key = key;
			this.replace = replace;
		}
	}

	public List<String> options(Slot slot) {
		return List.copyOf(releaseIds.get(slot.key));
	}

	public AvatarAppearance select(AvatarAppearance current, Slot slot, String id) {
		if (!releaseIds.get(slot.key).contains(id)) throw new IllegalArgumentException("Unknown V1 option: " + id);
		return slot.replace.apply(current, id);
	}

	public AvatarAppearance defaultAppearance() {
		return defaultAppearance;
	}

	/** Replaces every ID outside the V1 release with its catalog fallback (handoff 19.8). A null request yields the default. */
	public Resolution resolve(AvatarAppearance requested) {
		if (requested == null) return new Resolution(defaultAppearance, List.of());
		List<String> notes = new ArrayList<>();
		AvatarAppearance a = requested;
		a = check(a, "bodies", "body", AvatarAppearance::body, AvatarAppearance::withBody, notes);
		a = check(a, "colors", "color", AvatarAppearance::color, AvatarAppearance::withColor, notes);
		a = check(a, "eyes", "eyes", AvatarAppearance::eyes, AvatarAppearance::withEyes, notes);
		a = check(a, "materials", "material", AvatarAppearance::material, AvatarAppearance::withMaterial, notes);
		a = check(a, "accessories", "accessory", AvatarAppearance::accessory, AvatarAppearance::withAccessory, notes);
		return new Resolution(a, List.copyOf(notes));
	}

	/** sRGB swatch as 0xRRGGBB, falling back to the catalog's colour fallback. */
	public int colorSrgb(String colorId) {
		Integer c = colorsSrgb.get(colorId);
		return c != null ? c : colorsSrgb.getOrDefault(fallbacks.get("color"), 0xFFFFFF);
	}

	private AvatarAppearance check(AvatarAppearance a, String slot, String fallbackKey, Function<AvatarAppearance, String> get,
			BiFunction<AvatarAppearance, String, AvatarAppearance> with, List<String> notes) {
		String id = get.apply(a);
		if (id != null && releaseIds.get(slot).contains(id)) return a;
		String replacement = fallbacks.getOrDefault(fallbackKey, get.apply(defaultAppearance));
		notes.add(fallbackKey + " '" + id + "' is not in the V1 release; using " + replacement);
		return with.apply(a, replacement);
	}

	private static List<String> strings(JsonArray a) {
		List<String> out = new ArrayList<>();
		for (JsonElement e : a) out.add(e.getAsString());
		return out;
	}
}
