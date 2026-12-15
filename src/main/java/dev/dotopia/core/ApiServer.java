package dev.dotopia.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.io.InputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Semaphore;

/** Local REST API on 127.0.0.1. Lives for the whole client process, across worlds. */
final class ApiServer {
	static final int MAX_BODY = 16 * 1024;
	static final int MAX_WAIT_MS = 25_000;
	static final int MAX_LONG_POLLS = 4;
	static final int MAX_ID_LEN = 64;

	private final Config config;
	private final byte[] expectedAuth;
	private final Semaphore longPolls = new Semaphore(MAX_LONG_POLLS);
	private HttpServer server;
	private ExecutorService pool;

	ApiServer(Config config) {
		this.config = config;
		this.expectedAuth = ("Bearer " + config.token).getBytes(StandardCharsets.UTF_8);
	}

	/** @return null on success, or a human-readable reason (e.g. port in use). */
	String start() {
		try {
			server = HttpServer.create(new InetSocketAddress(InetAddress.getLoopbackAddress(), config.port), 16);
		} catch (IOException e) {
			return "porta " + config.port + " indisponivel (" + e.getMessage() + ")";
		}
		// Long polls hold a thread each, so the pool is the poll limit plus room for short requests.
		pool = Executors.newFixedThreadPool(MAX_LONG_POLLS + 4, r -> {
			Thread t = new Thread(r, "dotopia-http");
			t.setDaemon(true);
			return t;
		});
		server.setExecutor(pool);
		server.createContext("/", this::handle);
		server.start();
		return null;
	}

	void stop() {
		if (server != null) server.stop(0);
		if (pool != null) pool.shutdownNow();
	}

	private void handle(HttpExchange ex) {
		try (ex) {
			String auth = ex.getRequestHeaders().getFirst("Authorization");
			if (auth == null || !MessageDigest.isEqual(auth.getBytes(StandardCharsets.UTF_8), expectedAuth)) {
				send(ex, 401, Actions.error("unauthorized", "use Authorization: Bearer <token>"));
				return;
			}
			String path = ex.getRequestURI().getPath();
			String method = ex.getRequestMethod();
			switch (path) {
				case "/v1/session" -> {
					if (!method.equals("GET")) { send(ex, 405, Actions.error("method_not_allowed", "use GET")); return; }
					send(ex, 200, session());
				}
				case "/v1/events" -> {
					if (!method.equals("GET")) { send(ex, 405, Actions.error("method_not_allowed", "use GET")); return; }
					events(ex);
				}
				case "/v1/actions" -> {
					if (!method.equals("POST")) { send(ex, 405, Actions.error("method_not_allowed", "use POST")); return; }
					actions(ex);
				}
				default -> send(ex, 404, Actions.error("not_found", "rotas: GET /v1/session, GET /v1/events, POST /v1/actions"));
			}
		} catch (InterruptedException e) {
			// stop() interrupts waiting long polls when the game closes.
			Thread.currentThread().interrupt();
			try { send(ex, 503, Actions.error("shutting_down", "o jogo esta fechando")); } catch (IOException ignored) {}
		} catch (Exception e) {
			DotopiaClient.LOG.error("Erro na API", e);
			try { send(ex, 500, Actions.error("internal_error", "erro interno")); } catch (IOException ignored) {}
		}
	}

	private JsonObject session() {
		JsonObject o = new JsonObject();
		o.addProperty("instance_id", DotopiaClient.INSTANCE_ID);
		Session s = DotopiaClient.session;
		o.add("session", s != null && s.active ? s.toJson() : null);
		o.addProperty("latest_event_id", DotopiaClient.EVENTS.latest());
		return o;
	}

	private void events(HttpExchange ex) throws IOException, InterruptedException {
		Map<String, String> q = query(ex.getRequestURI().getRawQuery());
		long after;
		long waitMs;
		try {
			after = Long.parseLong(q.getOrDefault("after", "0"));
			waitMs = Long.parseLong(q.getOrDefault("wait_ms", "0"));
			if (after < 0 || waitMs < 0) throw new NumberFormatException();
		} catch (NumberFormatException e) {
			send(ex, 400, Actions.error("bad_request", "after e wait_ms devem ser inteiros >= 0"));
			return;
		}
		waitMs = Math.min(waitMs, MAX_WAIT_MS);
		if (waitMs > 0 && !longPolls.tryAcquire()) {
			send(ex, 429, Actions.error("too_many_waiters", "limite de " + MAX_LONG_POLLS + " long polls simultaneos"));
			return;
		}
		List<EventLog.Event> list;
		try {
			list = DotopiaClient.EVENTS.poll(after, waitMs);
		} catch (EventLog.Gone g) {
			JsonObject b = Actions.error("cursor_out_of_window", "cursor fora do buffer; recomece de after=" + (g.oldest - 1));
			b.addProperty("instance_id", DotopiaClient.INSTANCE_ID);
			b.addProperty("oldest_available", g.oldest);
			b.addProperty("latest", g.latest);
			b.addProperty("resume_after", g.oldest - 1);
			send(ex, 410, b);
			return;
		} finally {
			if (waitMs > 0) longPolls.release();
		}
		JsonArray arr = new JsonArray();
		for (EventLog.Event e : list) arr.add(e.toJson());
		JsonObject o = new JsonObject();
		o.addProperty("instance_id", DotopiaClient.INSTANCE_ID);
		o.add("events", arr);
		o.addProperty("next_cursor", list.isEmpty() ? after : list.getLast().id());
		send(ex, 200, o);
	}

	private void actions(HttpExchange ex) throws IOException {
		byte[] raw;
		try (InputStream in = ex.getRequestBody()) {
			raw = in.readNBytes(MAX_BODY + 1);
		}
		if (raw.length > MAX_BODY) { send(ex, 413, Actions.error("body_too_large", "maximo " + MAX_BODY + " bytes")); return; }
		JsonObject req;
		String sessionId, requestId, type;
		Action action;
		try {
			JsonElement root = JsonParser.parseString(new String(raw, StandardCharsets.UTF_8));
			if (!root.isJsonObject()) throw new IllegalArgumentException("corpo deve ser um objeto JSON");
			req = root.getAsJsonObject();
			sessionId = str(req, "session_id");
			requestId = str(req, "request_id");
			type = str(req, "type");
			JsonElement args = req.get("args");
			if (args != null && !args.isJsonNull() && !args.isJsonObject()) throw new IllegalArgumentException("args deve ser um objeto");
			action = Action.parse(type, args == null || args.isJsonNull() ? null : args.getAsJsonObject());
		} catch (IllegalArgumentException | IllegalStateException e) {
			send(ex, 400, Actions.error("bad_request", e.getMessage()));
			return;
		} catch (RuntimeException e) {
			send(ex, 400, Actions.error("bad_request", "JSON invalido"));
			return;
		}
		String id = ex.getRequestHeaders().getFirst("X-Dotopia-Dot-Id");
		if (id != null && !id.matches("[A-Za-z0-9_-]{1,64}")) {
			send(ex, 400, Actions.error("bad_request", "identidade de Dot invalida"));
			return;
		}
		Actions.Dot dot = Actions.Dot.of(id, ex.getRequestHeaders().getFirst("X-Dotopia-Dot-Nome"));
		Actions.Outcome out = DotopiaClient.ACTIONS.submit(DotopiaClient.session, sessionId, dot, requestId, action);
		send(ex, out.status(), out.body());
	}

	private static String str(JsonObject o, String key) {
		JsonElement e = o.get(key);
		if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isString())
			throw new IllegalArgumentException(key + " e obrigatorio (texto)");
		String s = e.getAsString();
		if (s.isEmpty() || s.length() > MAX_ID_LEN) throw new IllegalArgumentException(key + " deve ter 1 a " + MAX_ID_LEN + " caracteres");
		return s;
	}

	private static Map<String, String> query(String raw) {
		Map<String, String> m = new HashMap<>();
		if (raw == null) return m;
		for (String part : raw.split("&")) {
			int i = part.indexOf('=');
			if (i > 0) m.put(URLDecoder.decode(part.substring(0, i), StandardCharsets.UTF_8), URLDecoder.decode(part.substring(i + 1), StandardCharsets.UTF_8));
		}
		return m;
	}

	private static void send(HttpExchange ex, int status, JsonObject body) throws IOException {
		byte[] b = DotopiaClient.GSON.toJson(body).getBytes(StandardCharsets.UTF_8);
		ex.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
		ex.getResponseHeaders().set("Cache-Control", "no-store");
		ex.sendResponseHeaders(status, b.length);
		ex.getResponseBody().write(b);
	}
}
