package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DotVitals;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class DotHungerTest {
	@Test
	void fortyMinutesAndNoAutomaticRevival() {
		DotVitals state = DotVitals.FED;
		for (int i = 0; i < 2400; i++) {
			assertEquals(i, state.seconds());
			assertEquals(i < 1800 ? "alive" : "hungry", state.status());
			assertTrue(state.alive());
			state = DotHunger.advance(state);
		}
		assertEquals("dead", state.status());
		assertFalse(state.alive());
		assertSame(state, DotHunger.advance(state));
	}

	@Test
	void staysAtCentreUntilRitualFinishes() {
		DotVitals state = new DotVitals(2400, 1, -42);
		for (int i = 1; i <= 120; i++) {
			assertEquals(-42, state.centre());
			assertEquals(i, state.ritualTicks());
			assertEquals("reviving", state.status());
			assertFalse(state.alive());
			state = DotHunger.advance(state);
		}
		assertEquals(DotVitals.FED, state);
	}
}
