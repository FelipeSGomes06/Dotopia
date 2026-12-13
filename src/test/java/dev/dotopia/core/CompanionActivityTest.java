package dev.dotopia.core;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.stream.Stream;

import static org.junit.jupiter.api.Assertions.*;

/** The Core → avatar boundary: signals only, bounded, inert without a consumer, and one-way. */
class CompanionActivityTest {
	@AfterEach
	void clean() {
		CompanionActivity.resetForTests();
	}

	private static List<CompanionActivity.Signal> drained() {
		List<CompanionActivity.Signal> out = new ArrayList<>();
		CompanionActivity.drain(out::add);
		return out;
	}

	@Test
	void recordsNothingUntilAConsumerAttaches() {
		CompanionActivity.publish(CompanionActivity.Kind.PLAYER_MESSAGE, "s");
		assertTrue(drained().isEmpty(), "no avatar: the Core pays nothing and keeps nothing");
		CompanionActivity.attach();
		CompanionActivity.publish(CompanionActivity.Kind.PLAYER_MESSAGE, "s");
		assertEquals(1, drained().size());
	}

	@Test
	void staysBoundedAndKeepsTheNewestSignals() {
		CompanionActivity.attach();
		for (int i = 0; i < CompanionActivity.CAPACITY + 50; i++)
			CompanionActivity.publish(CompanionActivity.Kind.ACTION_FINISHED, "s", "local", "move", true, null, i);
		List<CompanionActivity.Signal> all = drained();
		assertEquals(CompanionActivity.CAPACITY, all.size());
		assertEquals(CompanionActivity.CAPACITY + 49, all.getLast().textLength(), "newest kept");
		assertEquals(50, all.getFirst().textLength(), "oldest dropped");
	}

	@Test
	void signalsCarryNoConversationText() {
		for (var c : CompanionActivity.Signal.class.getRecordComponents())
			assertFalse(c.getType() == String.class && c.getName().toLowerCase().contains("text"), c.getName() + " would carry conversation text");
		CompanionActivity.attach();
		CompanionActivity.publish(CompanionActivity.Kind.LINE_SHOWN, "s", "local", "say", true, null, "Ola, tudo bem?".length());
		CompanionActivity.Signal s = drained().getFirst();
		assertEquals(14, s.textLength(), "only the length, for the reading time");
	}

	@Test
	void namesTheBlockOfBlockActionsOnly() {
		assertEquals(new CompanionActivity.Target("minecraft:overworld", 1, 2, 3),
				CompanionActivity.targetOf(new Action.PlaceBlock(1, 2, 3, "minecraft:stone"), "minecraft:overworld"));
		assertEquals(new CompanionActivity.Target("d", 4, 5, 6), CompanionActivity.targetOf(new Action.BreakBlock(4, 5, 6), "d"));
		assertEquals(new CompanionActivity.Target("d", 7, 8, 9), CompanionActivity.targetOf(new Action.Move(7, 8, 9), "d"));
		assertNull(CompanionActivity.targetOf(new Action.Say("oi"), "d"));
		assertNull(CompanionActivity.targetOf(new Action.Inspect(4), "d"));
	}

	@Test
	void acceptanceIsSignalledOnceAndIdempotencyIsUnchanged() {
		CompanionActivity.attach();
		Session s = new Session(UUID.randomUUID(), "w", new Session.Snapshot("minecraft:overworld", 0, 64, 0, false));
		Actions actions = new Actions(8);
		Action place = new Action.PlaceBlock(1, 64, 1, "minecraft:stone");
		Actions.Outcome first = actions.submit(s, s.id, Actions.Dot.LOCAL, "r1", place);
		Actions.Outcome replay = actions.submit(s, s.id, Actions.Dot.LOCAL, "r1", place);
		assertEquals(202, first.status());
		assertEquals(202, replay.status());
		assertEquals(first.body(), replay.body(), "same 202 body as before the integration");
		assertEquals(1, actions.drain().size(), "one queued action");
		List<CompanionActivity.Signal> signals = drained();
		assertEquals(1, signals.size(), "a replayed request_id is not a new activity");
		CompanionActivity.Signal a = signals.getFirst();
		assertEquals(CompanionActivity.Kind.ACTION_ACCEPTED, a.kind());
		assertEquals(s.id, a.sessionId());
		assertEquals("local", a.dotId());
		assertEquals("place_block", a.actionType());
		assertEquals(new CompanionActivity.Target("minecraft:overworld", 1, 64, 1), a.target());
		Actions.Outcome stale = actions.submit(s, "other-session", Actions.Dot.LOCAL, "r2", place);
		assertEquals(409, stale.status());
		assertTrue(drained().isEmpty(), "rejected requests are not activity");
	}

	@Test
	void theCoreNeverDependsOnTheAvatar() throws IOException {
		Path core = Path.of("src/main/java/dev/dotopia/core");
		try (Stream<Path> files = Files.list(core)) {
			List<Path> sources = files.filter(p -> p.toString().endsWith(".java")).toList();
			assertFalse(sources.isEmpty(), "Core sources not found in " + core);
			for (Path f : sources) {
				String code = Files.readString(f);
				assertFalse(code.contains("dev.dotopia.avatar"), f.getFileName() + " must not import the avatar runtime");
				assertFalse(code.contains("dev.dotopia.gameplay"), f.getFileName() + " must not import gameplay content");
			}
		}
	}
}
