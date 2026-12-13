package dev.dotopia.network;

import com.mojang.serialization.JsonOps;
import io.netty.buffer.Unpooled;
import net.minecraft.network.FriendlyByteBuf;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** A friend's client chooses these bytes: the look must survive the wire and anything odd must be refused. */
class DotSyncTest {
	private static final DotSync.Look LOOK = new DotSync.Look("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none", 0.5f);

	@Test
	void ritualInterpolatesBetweenPacketsWithoutRewindingOrDriftingWhilePaused() {
		var clock = new DotSync.RitualClock();
		var start = new DotVitals(2400, 24, 42);
		assertEquals(24, clock.sample(100, start, 0));
		assertEquals(24 + 1 / 3., clock.sample(100, start, 1 / 3f), 1e-6);
		assertEquals(24 + 2 / 3., clock.sample(100, start, 2 / 3f), 1e-6);
		assertEquals(25, clock.sample(101, start, 0));
		var burst = new DotVitals(2400, 27, 42);
		double paused = clock.sample(101, burst, .75f);
		assertEquals(paused, clock.sample(101, burst, .75f));
		assertTrue(paused > 25 && paused < 26);
		assertTrue(clock.sample(102, burst, 0) > paused);
		assertEquals(1, clock.sample(110, new DotVitals(2400, 1, 42), 0));
	}

	@Test
	void savedVitalsPreserveDeathAndRitualProgressAndRejectInvalidTimers() {
		for (var state : new DotVitals[]{DotVitals.FED, new DotVitals(2191, 0, 0),
				new DotVitals(2400, 0, 0), new DotVitals(2400, 71, -12345678901234L)}) {
			var saved = DotVitals.CODEC.encodeStart(JsonOps.INSTANCE, state).getOrThrow();
			assertEquals(state, DotVitals.CODEC.parse(JsonOps.INSTANCE, saved).getOrThrow());
			saved.getAsJsonObject().addProperty("ritual", 121);
			assertTrue(DotVitals.CODEC.parse(JsonOps.INSTANCE, saved).isError());
			saved.getAsJsonObject().addProperty("ritual", 0);
			saved.getAsJsonObject().addProperty("seconds", -1);
			assertTrue(DotVitals.CODEC.parse(JsonOps.INSTANCE, saved).isError());
		}
	}

	@Test
	void lookSurvivesTheWire() {
		FriendlyByteBuf buf = new FriendlyByteBuf(Unpooled.buffer());
		UUID id = UUID.randomUUID();
		DotSync.Theirs.CODEC.encode(buf, new DotSync.Theirs(id, LOOK));
		DotSync.Theirs back = DotSync.Theirs.CODEC.decode(buf);
		assertEquals(id, back.player());
		assertEquals(LOOK, back.look());
		assertEquals(0, buf.readableBytes());
	}

	@Test
	void refusesOddLooks() {
		assertTrue(LOOK.valid());
		assertFalse(new DotSync.Look("../x", "color_white", "eyes_oval", "mat_smooth", "acc_none", 0.5f).valid());
		assertFalse(new DotSync.Look("body_sphere", "", "eyes_oval", "mat_smooth", "acc_none", 0.5f).valid());
		assertFalse(new DotSync.Look("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none", Float.NaN).valid());
		assertFalse(new DotSync.Look("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none", 50f).valid());
	}
}
