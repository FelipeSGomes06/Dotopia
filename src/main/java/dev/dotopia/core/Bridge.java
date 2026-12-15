package dev.dotopia.core;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Set;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * Optional bridge to the Red server: an outbound long poll fetches the Dot's requests, runs them against
 * this mod's own local API and posts the responses back. No inbound port is opened on the PC, and the
 * local token never leaves it.
 */
final class Bridge {
	private static final Set<String> ROUTES = Set.of("GET v1/session", "GET v1/events", "POST v1/actions");
	private static final Duration TIMEOUT = Duration.ofSeconds(45);

	private final Config config;
	private final String base;
	private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(10)).build();
	private final ExecutorService workers = Executors.newFixedThreadPool(6, r -> {
		Thread t = new Thread(r, "dotopia-ponte-pedido");
		t.setDaemon(true);
		return t;
	});
	private volatile boolean running;
	private Thread loop;
	volatile String status = "desligada";

	Bridge(Config config) {
		this.config = config;
		String url = config.ponte.url == null ? "" : config.ponte.url.trim();
		this.base = url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
	}

	boolean configured() {
		return !base.isEmpty() && config.ponte.token != null && !config.ponte.token.isBlank();
	}

	void start() {
		if (!configured()) return;
		URI uri;
		try {
			uri = URI.create(base);
		} catch (IllegalArgumentException e) {
			status = "ponte.url invalida";
			return;
		}
		boolean local = "127.0.0.1".equals(uri.getHost()) || "localhost".equals(uri.getHost());
		// The Dot's token gives control of the world, so only HTTPS leaves the machine.
		if (!"https".equals(uri.getScheme()) && !("http".equals(uri.getScheme()) && local)) {
			status = "ponte.url precisa ser https://";
			DotopiaClient.LOG.error("Ponte desligada: {}", status);
			return;
		}
		status = "conectando";
		running = true;
		loop = new Thread(this::run, "dotopia-ponte");
		loop.setDaemon(true);
		loop.start();
	}

	void stop() {
		running = false;
		if (loop != null) loop.interrupt();
		workers.shutdownNow();
	}

	private void run() {
		long backoff = 1000;
		String lastProblem = null;
		while (running) {
			try {
				// Return at once until connected, so the status is known right away; then long poll.
				int waitMs = "conectada".equals(status) ? 25_000 : 0;
				HttpResponse<String> r = http.send(HttpRequest.newBuilder(URI.create(base + "/api/ponte/pedidos?wait_ms=" + waitMs))
						.header("Authorization", "Bearer " + config.ponte.token.trim()).timeout(TIMEOUT).GET().build(),
						HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
				if (r.statusCode() == 401) throw new IllegalStateException("credencial de ponte recusada pelo Red");
				if (r.statusCode() != 200) throw new IllegalStateException("Red respondeu HTTP " + r.statusCode());
				if (!"conectada".equals(status)) DotopiaClient.LOG.info("Ponte conectada a {}", base);
				status = "conectada";
				lastProblem = null;
				backoff = 1000;
				for (JsonElement e : JsonParser.parseString(r.body()).getAsJsonObject().getAsJsonArray("pedidos")) {
					JsonObject p = e.getAsJsonObject();
					workers.execute(() -> handle(p));
				}
			} catch (InterruptedException e) {
				return;
			} catch (Exception e) {
				String problem = e.getMessage() == null ? e.getClass().getSimpleName() : e.getMessage();
				status = "sem conexao com o Red: " + problem;
				if (!problem.equals(lastProblem)) DotopiaClient.LOG.warn("Ponte: {}", status);
				lastProblem = problem;
				try {
					Thread.sleep(backoff);
				} catch (InterruptedException ie) {
					return;
				}
				backoff = Math.min(backoff * 2, e instanceof IllegalStateException ? 60_000 : 30_000);
			}
		}
	}

	/** Runs one tunneled request against the local API and returns the response to the Red. */
	private void handle(JsonObject p) {
		long id = p.get("id").getAsLong();
		int code;
		JsonElement body;
		try {
			String method = p.get("metodo").getAsString();
			String path = p.get("caminho").getAsString();
			String query = p.has("consulta") ? p.get("consulta").getAsString() : "";
			JsonObject identity = p.has("dot") && p.get("dot").isJsonObject() ? p.getAsJsonObject("dot") : null;
			String account = identity != null && identity.has("id") ? identity.get("id").getAsString() : "";
			if (method.equals("POST") && (!account.matches("[A-Za-z0-9_-]{1,64}") || account.equals("local")
					|| config.ponte.owner(account, null) == null)) {
				code = 409;
				body = Actions.error("dot_unavailable", "conta da ponte sem vinculo com jogador");
			} else if (!ROUTES.contains(method + " " + path)) {
				code = 404;
				body = Actions.error("not_found", "rota nao permitida pela ponte");
			} else {
				DotopiaClient.LOG.info("Ponte #{}: {} {}", id, method, path);
				HttpRequest.Builder b = HttpRequest.newBuilder(URI.create("http://127.0.0.1:" + config.port + "/" + path + (query.isEmpty() ? "" : "?" + query)))
						.header("Authorization", "Bearer " + config.token).timeout(TIMEOUT);
				// Which Dot (Red account) sent it, so the chat names it and its request_ids stay its own.
				if (identity != null) {
					b.header("X-Dotopia-Dot-Id", account);
					if (identity.has("nome")) b.header("X-Dotopia-Dot-Nome",
							URLEncoder.encode(identity.get("nome").getAsString(), StandardCharsets.UTF_8));
				}
				if (method.equals("POST")) {
					JsonElement c = p.get("corpo");
					b.header("Content-Type", "application/json; charset=utf-8")
							.POST(HttpRequest.BodyPublishers.ofString(c == null ? "" : c.toString(), StandardCharsets.UTF_8));
				} else {
					b.GET();
				}
				HttpResponse<String> r = http.send(b.build(), HttpResponse.BodyHandlers.ofString(StandardCharsets.UTF_8));
				code = r.statusCode();
				body = JsonParser.parseString(r.body());
				if ("v1/events".equals(path) && code == 200 && body.isJsonObject() && body.getAsJsonObject().has("events")) {
					for (JsonElement event : body.getAsJsonObject().getAsJsonArray("events")) {
						JsonObject data = event.getAsJsonObject().getAsJsonObject("data");
						if (data.has("dot") && !account.equals(data.get("dot").getAsString()) && data.has("result"))
							data.getAsJsonObject("result").remove("chest");
						if ("player.message".equals(event.getAsJsonObject().get("type").getAsString()))
							DotopiaClient.LOG.info("Ponte #{}: player.message id={}", id, event.getAsJsonObject().get("id"));
					}
				}
			}
		} catch (InterruptedException e) {
			return;
		} catch (Exception e) {
			code = 502;
			body = Actions.error("bridge_error", "a ponte nao conseguiu falar com a API local");
		}
		JsonObject out = new JsonObject();
		out.addProperty("id", id);
		out.addProperty("status", code);
		out.add("corpo", body);
		try {
			// 404 here just means the Dot gave up waiting; nothing to do.
			var ack = http.send(HttpRequest.newBuilder(URI.create(base + "/api/ponte/respostas"))
					.header("Authorization", "Bearer " + config.ponte.token.trim())
					.header("Content-Type", "application/json; charset=utf-8").timeout(TIMEOUT)
					.POST(HttpRequest.BodyPublishers.ofString(DotopiaClient.GSON.toJson(out), StandardCharsets.UTF_8)).build(),
					HttpResponse.BodyHandlers.discarding());
			DotopiaClient.LOG.info("Ponte #{}: API local HTTP {}, Red HTTP {}", id, code, ack.statusCode());
		} catch (Exception e) {
			DotopiaClient.LOG.warn("Ponte: falha ao devolver resposta: {}", e.getMessage());
		}
	}
}
