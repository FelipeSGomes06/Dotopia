package dev.dotopia.core;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import dev.dotopia.network.DotVitals;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

class CoreLogicTest {
	private static JsonObject json(String s) {
		return JsonParser.parseString(s).getAsJsonObject();
	}

	private static Session session() {
		return new Session(UUID.randomUUID(), "teste", new Session.Snapshot("minecraft:overworld", 0.5, 64, -3.2, false));
	}

	private static void linkGuest(Session session, String account) {
		UUID id = UUID.randomUUID();
		session.bindings.players.put(account, id.toString());
		session.guests = java.util.Map.of(id, DotVitals.FED);
	}

	@Test
	void hungerTravelsWithMessagesWithoutChangingReplaysOrOtherAgents() {
		var s = session();
		var actions = new Actions(4);
		var say = new Action.Say("Oi");
		s.vitals = new DotVitals(2300, 0, 0);
		var accepted = actions.submit(s, s.id, Actions.Dot.LOCAL, "one", say);
		assertEquals(s.toJson().get("hunger"), accepted.body().get("hunger"));
		assertEquals(100, s.hunger().get("seconds_remaining").getAsInt());
		s.vitals = new DotVitals(2400, 0, 0);
		assertTrue(s.blocked(actions.poll().dot()));
		assertEquals(accepted.body(), actions.submit(s, s.id, Actions.Dot.LOCAL, "one", say).body());
		var denied = actions.submit(s, s.id, Actions.Dot.LOCAL, "two", say);
		assertEquals(409, denied.status());
		assertEquals("dead", denied.body().getAsJsonObject("hunger").get("status").getAsString());
		assertNull(actions.poll());
		s.vitals = new DotVitals(2400, 80, 1);
		assertEquals(409, actions.submit(s, s.id, Actions.Dot.LOCAL, "two", say).status());
		linkGuest(s, "other");
		assertEquals(202, actions.submit(s, s.id, new Actions.Dot("other", "Other"), "two", say).status());
		s.vitals = DotVitals.FED;
		assertEquals(202, actions.submit(s, s.id, Actions.Dot.LOCAL, "two", say).status());
	}

	@Test
	void eventsAreOrderedAndWindowed() throws Exception {
		EventLog log = new EventLog(3);
		assertTrue(log.poll(0, 0).isEmpty());
		for (int i = 0; i < 5; i++) log.publish("s", "t", new JsonObject());
		// ids 3..5 remain; after=2 is the oldest valid cursor
		assertEquals(3, log.poll(2, 0).getFirst().id());
		assertEquals(5, log.poll(2, 0).getLast().id());
		EventLog.Gone g = assertThrows(EventLog.Gone.class, () -> log.poll(1, 0));
		assertEquals(3, g.oldest);
		assertEquals(5, g.latest);
		assertThrows(EventLog.Gone.class, () -> log.poll(99, 0)); // cursor from another instance
	}

	@Test
	void longPollWakesOnPublishAndTimesOut() throws Exception {
		EventLog log = new EventLog(10);
		long t0 = System.nanoTime();
		assertTrue(log.poll(0, 100).isEmpty());
		assertTrue((System.nanoTime() - t0) / 1_000_000 >= 90);
		new Thread(() -> {
			try { Thread.sleep(50); } catch (InterruptedException ignored) {}
			log.publish("s", "x", new JsonObject());
		}).start();
		assertEquals(1, log.poll(0, 5000).size());
	}

	@Test
	void parsesAndValidatesActions() {
		assertEquals(new Action.Move(1, -2, 3), Action.parse("move", json("{\"x\":1,\"y\":-2,\"z\":3.0}")));
		assertEquals(new Action.PlaceBlock(0, 0, 0, "minecraft:stone"), Action.parse("place_block", json("{\"x\":0,\"y\":0,\"z\":0,\"block_id\":\"stone\"}")));
		assertEquals(new Action.Inspect(1), Action.parse("inspect", null));
		assertEquals(new Action.Say("Olá, ação"), Action.parse("say", json("{\"text\":\"  Olá,\\n ação §c\"}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("move", json("{\"x\":1.5,\"y\":0,\"z\":0}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("move", json("{\"x\":\"1\",\"y\":0,\"z\":0}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("move", json("{\"x\":1e9,\"y\":0,\"z\":0}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("place_block", json("{\"x\":0,\"y\":0,\"z\":0,\"block_id\":\"mod:thing\"}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("inspect", json("{\"radius\":3}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("say", json("{\"text\":\"   \"}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("say", json("{\"text\":\"" + "a".repeat(501) + "\"}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("fly", null));
		assertEquals(new Action.Command("time set day"), Action.parse("command", json("{\"command\":\" /time set day\\n\"}")));
		assertEquals(new Action.Command("say oi"), Action.parse("command", json("{\"command\":\"say oi\"}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("command", json("{\"command\":\" / \"}")));
		assertThrows(IllegalArgumentException.class, () -> Action.parse("command", json("{\"command\":\"" + "a".repeat(258) + "\"}")));
	}

	@Test
	void requestIdIsIdempotentPerSession() {
		Actions actions = new Actions(2);
		Session s = session();
		Action say = new Action.Say("oi");
		assertEquals(202, actions.submit(s, s.id, Actions.Dot.LOCAL, "r1", say).status());
		Actions.Outcome again = actions.submit(s, s.id, Actions.Dot.LOCAL, "r1", new Action.Say("oi"));
		assertEquals(202, again.status());
		assertEquals("r1", again.body().get("request_id").getAsString());
		assertEquals(1, actions.drain().size(), "duplicate must not enqueue twice");
		assertEquals(409, actions.submit(s, s.id, Actions.Dot.LOCAL, "r1", new Action.Say("outra")).status());
		assertEquals(409, actions.submit(s, "sessao-velha", Actions.Dot.LOCAL, "r2", say).status());
		s.active = false;
		assertEquals(409, actions.submit(s, s.id, Actions.Dot.LOCAL, "r3", say).status());
	}

	@Test
	void twoDotsHaveSeparateRequestIds() {
		Actions actions = new Actions(4);
		Session s = session();
		Actions.Dot amigo = Actions.Dot.of("cta_0123456789abcdef", "Dot%20de%20Jo%C3%A3o");
		assertEquals("Dot de João", amigo.name());
		assertEquals(409, actions.submit(s, s.id, amigo, "r1", new Action.Say("outra")).status());
		s.bindings.players.put(amigo.id(), UUID.randomUUID().toString());
		assertEquals(409, actions.submit(s, s.id, amigo, "r1", new Action.Say("outra")).status());
		linkGuest(s, amigo.id());
		assertEquals(202, actions.submit(s, s.id, Actions.Dot.LOCAL, "r1", new Action.Say("oi")).status());
		assertEquals(202, actions.submit(s, s.id, amigo, "r1", new Action.Say("outra")).status(), "same request_id from another Dot is not a conflict");
		assertEquals(2, actions.drain().size());
		assertEquals(Actions.Dot.LOCAL, Actions.Dot.of("../x", "y"), "invalid id falls back to the local Dot");
		assertEquals("Dot", Actions.Dot.of("principal", "%C2%A7c%0A").name(), "control and color codes only = default name");
	}

	@Test
	void fullQueueIsRejectedWithoutRemembering() {
		Actions actions = new Actions(1);
		Session s = session();
		assertEquals(202, actions.submit(s, s.id, Actions.Dot.LOCAL, "a", new Action.Inspect(0)).status());
		assertEquals(429, actions.submit(s, s.id, Actions.Dot.LOCAL, "b", new Action.Inspect(0)).status());
		actions.drain();
		assertEquals(202, actions.submit(s, s.id, Actions.Dot.LOCAL, "b", new Action.Inspect(0)).status());
	}

	@Test
	void cleansWhisperMarkers() {
		assertEquals("olá Dot", VoiceInput.cleanTranscript(" [BLANK_AUDIO]\n olá\n Dot [Música]\n"));
	}
}
