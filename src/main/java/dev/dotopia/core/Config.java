package dev.dotopia.core;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.SecureRandom;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

/** config/dotopia.json. Field names are the JSON keys. Changes apply on the next game start. */
public final class Config {
	public int port = 8765;
	public String token = "";
	/** Retain existing JSON on rewrite. Action range is determined solely by DotLevel. */
	@Deprecated public Integer max_radius;
	public int actions_per_tick = 4;
	public int queue_capacity = 64;
	public int event_buffer = 1024;
	/** The Dot's "command" action, run with gamemaster permission (level 2: no /stop, /op, /ban, /kick). */
	public boolean commands_enabled = true;
	public Voice voice = new Voice();
	public Tts tts = new Tts();
	public Ponte ponte = new Ponte();

	public static final class Voice {
		public boolean enabled = true;
		/** Relative paths resolve against the game directory (.minecraft). */
		public String whisper_cli = "dotopia/whisper/whisper-cli.exe";
		public String model = "dotopia/whisper/ggml-base-q5_1.bin";
		public String language = "pt";
		public int threads = 2;
		public int max_record_seconds = 15;
		public int timeout_seconds = 60;
	}

	/** Optional bridge to the Red server so a remote Dot can reach this world. Empty url = off. */
	public static final class Ponte {
		public String url = "";
		public String token = "";
		public Map<String, String> players = new LinkedHashMap<>();

		/** Never infer a Minecraft identity from a display name or the first request. */
		UUID owner(String id, UUID host) {
			if ("local".equals(id)) return host;
			String value = players.get(id);
			if (value == null || value.length() != 36) return null;
			try {
				UUID uuid = UUID.fromString(value);
				return uuid.toString().equalsIgnoreCase(value) ? uuid : null;
			} catch (IllegalArgumentException invalid) {
				return null;
			}
		}
	}

	public static final class Tts {
		public boolean enabled = true;
		public int timeout_seconds = 30;
	}

	private static final Gson GSON = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();

	static Config load(Path file) {
		Config cfg = new Config();
		boolean write = true;
		if (Files.exists(file)) {
			try {
				Config read = GSON.fromJson(Files.readString(file, StandardCharsets.UTF_8), Config.class);
				if (read != null) cfg = read;
			} catch (Exception e) {
				// Keep the user's broken file for them to fix; run with defaults and a one-off token.
				DotopiaClient.LOG.error("config/dotopia.json invalido, usando padroes nesta execucao: {}", e.getClass().getSimpleName());
				write = false;
			}
		}
		if (cfg.voice == null) cfg.voice = new Voice();
		if (cfg.tts == null) cfg.tts = new Tts();
		if (cfg.ponte == null) cfg.ponte = new Ponte();
		if (cfg.token == null || cfg.token.length() < 16) {
			byte[] b = new byte[24];
			new SecureRandom().nextBytes(b);
			cfg.token = HexFormat.of().formatHex(b);
		}
		cfg.port = clamp(cfg.port, 1024, 65535);
		if (cfg.ponte.players == null) cfg.ponte.players = new LinkedHashMap<>();
		cfg.actions_per_tick = clamp(cfg.actions_per_tick, 1, 64);
		cfg.queue_capacity = clamp(cfg.queue_capacity, 1, 1024);
		cfg.event_buffer = clamp(cfg.event_buffer, 16, 65536);
		cfg.voice.threads = clamp(cfg.voice.threads, 1, 16);
		cfg.voice.max_record_seconds = clamp(cfg.voice.max_record_seconds, 1, 60);
		cfg.voice.timeout_seconds = clamp(cfg.voice.timeout_seconds, 5, 600);
		cfg.tts.timeout_seconds = clamp(cfg.tts.timeout_seconds, 5, 300);
		if (write) {
			try {
				Files.createDirectories(file.getParent());
				Files.writeString(file, GSON.toJson(cfg), StandardCharsets.UTF_8);
			} catch (IOException e) {
				DotopiaClient.LOG.error("Nao foi possivel gravar {}: {}", file, e.getMessage());
			}
		}
		return cfg;
	}

	private static int clamp(int v, int lo, int hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
