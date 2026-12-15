package dev.dotopia.core;

import com.google.gson.JsonObject;

import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;

/** Bounded action queue with per-session request_id idempotency. No Minecraft types here. */
public final class Actions {
	public record Pending(Session session, Dot dot, String requestId, Action action) {}

	/** Which Dot sent an action. Several can share one world (the host's and a friend's, via the Red bridge). */
	public record Dot(String id, String name) {
		public static final Dot LOCAL = new Dot("local", "Dot");

		/** From the bridge headers: account id and URL-encoded display name. Missing or invalid id = the local Dot. */
		public static Dot of(String id, String encodedName) {
			if (id == null || !id.matches("[A-Za-z0-9_-]{1,64}")) return LOCAL;
			String name;
			try {
				name = Action.cleanText(URLDecoder.decode(encodedName == null ? "" : encodedName, StandardCharsets.UTF_8));
			} catch (IllegalArgumentException e) {
				name = "Dot";
			}
			return new Dot(id, name.length() > 40 ? name.substring(0, 40) : name);
		}
	}

	public record Outcome(int status, JsonObject body) {}

	private final ArrayBlockingQueue<Pending> queue;

	public Actions(int capacity) {
		queue = new ArrayBlockingQueue<>(capacity);
	}

	public Outcome submit(Session current, String sessionId, Dot dot, String requestId, Action action) {
		if (current == null || !current.active || !current.id.equals(sessionId)) {
			JsonObject b = error("stale_session", "session_id nao corresponde a sessao ativa");
			b.addProperty("current_session_id", current != null && current.active ? current.id : null);
			return new Outcome(409, b);
		}
		String fingerprint = action.toString();
		// Each Dot has its own request_id space, so two Dots never collide.
		String key = dot.id() + "|" + requestId;
		synchronized (current) {
			Session.Accepted prev = current.accepted.get(key);
			if (prev != null) {
				return prev.fingerprint().equals(fingerprint)
						? new Outcome(202, prev.body().deepCopy())
						: new Outcome(409, error("request_id_conflict", "request_id ja usado com outro conteudo nesta sessao"));
			}
			if (current.vitals(dot) == null)
				return new Outcome(409, error("dot_unavailable", "jogador sem vinculo ou desconectado"));
			if (current.blocked(dot)) {
				JsonObject b = error("dot_unavailable", "o Dot morreu de fome ou esta em reanimacao");
				b.add("hunger", current.hunger(dot));
				return new Outcome(409, b);
			}
			if (!queue.offer(new Pending(current, dot, requestId, action)))
				return new Outcome(429, error("queue_full", "fila de acoes cheia, tente de novo"));
			boolean paused = current.snapshot.paused();
			JsonObject body = new JsonObject();
			body.addProperty("accepted", true);
			body.addProperty("session_id", current.id);
			body.addProperty("request_id", requestId);
			body.addProperty("type", action.type());
			body.addProperty("paused", paused);
			body.add("hunger", current.hunger(dot));
			if (paused) body.addProperty("note", "jogo pausado: a acao roda no proximo tick do servidor integrado");
			current.accepted.put(key, new Session.Accepted(fingerprint, body));
			CompanionActivity.publish(CompanionActivity.Kind.ACTION_ACCEPTED, current.id, dot.id(), action.type(), true,
					CompanionActivity.targetOf(action, current.snapshot.dimension()), 0);
			return new Outcome(202, body.deepCopy());
		}
	}

	public Pending poll() {
		return queue.poll();
	}

	public List<Pending> drain() {
		List<Pending> out = new ArrayList<>();
		queue.drainTo(out);
		return out;
	}

	static JsonObject error(String code, String message) {
		JsonObject o = new JsonObject();
		o.addProperty("error", code);
		o.addProperty("message", message);
		return o;
	}
}
