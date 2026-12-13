package dev.dotopia.core;

import com.google.gson.JsonObject;
import dev.dotopia.network.DotVitals;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.UUID;

/** One world entry. A fresh id every time a world is opened, even the same save. */
public final class Session {
	public record Snapshot(String dimension, double x, double y, double z, boolean paused) {
		Snapshot withPaused(boolean p) {
			return p == paused ? this : new Snapshot(dimension, x, y, z, p);
		}
	}

	record Accepted(String fingerprint, JsonObject body) {}

	public final String id = UUID.randomUUID().toString();
	public final UUID playerUuid;
	public final String levelName;
	volatile boolean active = true;
	/** Position from the server tick, paused flag from the client tick; read by HTTP threads. */
	volatile Snapshot snapshot;
	volatile DotVitals vitals = DotVitals.FED;
	/** Mirrors the activity tracker: configured identity or the first agent accepted in this session. */
	volatile String companion = CompanionActivity.preferredDot();

	boolean blocked(Actions.Dot dot) {
		return !vitals.alive() && (companion == null || companion.equals(dot.id()));
	}

	JsonObject hunger() {
		DotVitals v = vitals;
		JsonObject h = new JsonObject();
		h.addProperty("seconds_since_meal", v.seconds());
		h.addProperty("seconds_remaining", DotVitals.LIMIT - v.seconds());
		h.addProperty("status", v.status());
		return h;
	}

	// Logical cursor (no entity): written on creation, then only on the integrated server thread.
	volatile String cursorDimension;
	volatile int cursorX, cursorY, cursorZ;

	/** request_id -> first acceptance. Guarded by synchronized(this). */
	final Map<String, Accepted> accepted = new LinkedHashMap<>(64, 0.75f, false) {
		@Override
		protected boolean removeEldestEntry(Map.Entry<String, Accepted> eldest) {
			// shortcut: only the last 1024 request_ids are de-duplicated; raise if agents replay older ids.
			return size() > 1024;
		}
	};

	public Session(UUID playerUuid, String levelName, Snapshot start) {
		this.playerUuid = playerUuid;
		this.levelName = levelName;
		this.snapshot = start;
		moveCursor(start.dimension(), (int) Math.floor(start.x()), (int) Math.floor(start.y()), (int) Math.floor(start.z()));
	}

	public boolean isActive() {
		return active;
	}

	void moveCursor(String dimension, int x, int y, int z) {
		cursorDimension = dimension;
		cursorX = x;
		cursorY = y;
		cursorZ = z;
	}

	JsonObject cursorJson() {
		JsonObject c = new JsonObject();
		c.addProperty("dimension", cursorDimension);
		c.addProperty("x", cursorX);
		c.addProperty("y", cursorY);
		c.addProperty("z", cursorZ);
		return c;
	}

	JsonObject toJson() {
		Snapshot s = snapshot;
		JsonObject o = new JsonObject();
		o.addProperty("session_id", id);
		o.addProperty("level_name", levelName);
		o.addProperty("dimension", s.dimension());
		JsonObject p = new JsonObject();
		p.addProperty("x", s.x());
		p.addProperty("y", s.y());
		p.addProperty("z", s.z());
		p.addProperty("block_x", (int) Math.floor(s.x()));
		p.addProperty("block_y", (int) Math.floor(s.y()));
		p.addProperty("block_z", (int) Math.floor(s.z()));
		o.add("position", p);
		o.add("cursor", cursorJson());
		o.addProperty("paused", s.paused());
		o.add("hunger", hunger());
		return o;
	}
}
