package dev.dotopia;

import com.google.gson.JsonObject;

import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;

/** Bounded action queue with per-session request_id idempotency. No Minecraft types here. */
public final class Actions {
	public record Pending(Session session, String requestId, Action action) {}

	public record Outcome(int status, JsonObject body) {}

	private final ArrayBlockingQueue<Pending> queue;

	public Actions(int capacity) {
		queue = new ArrayBlockingQueue<>(capacity);
	}

	public Outcome submit(Session current, String sessionId, String requestId, Action action) {
		if (current == null || !current.active || !current.id.equals(sessionId)) {
			JsonObject b = error("stale_session", "session_id nao corresponde a sessao ativa");
			b.addProperty("current_session_id", current != null && current.active ? current.id : null);
			return new Outcome(409, b);
		}
		String fingerprint = action.toString();
		synchronized (current) {
			Session.Accepted prev = current.accepted.get(requestId);
			if (prev != null) {
				return prev.fingerprint().equals(fingerprint)
						? new Outcome(202, prev.body().deepCopy())
						: new Outcome(409, error("request_id_conflict", "request_id ja usado com outro conteudo nesta sessao"));
			}
			if (!queue.offer(new Pending(current, requestId, action)))
				return new Outcome(429, error("queue_full", "fila de acoes cheia, tente de novo"));
			boolean paused = current.snapshot.paused();
			JsonObject body = new JsonObject();
			body.addProperty("accepted", true);
			body.addProperty("session_id", current.id);
			body.addProperty("request_id", requestId);
			body.addProperty("type", action.type());
			body.addProperty("paused", paused);
			if (paused) body.addProperty("note", "jogo pausado: a acao roda no proximo tick do servidor integrado");
			current.accepted.put(requestId, new Session.Accepted(fingerprint, body));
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
