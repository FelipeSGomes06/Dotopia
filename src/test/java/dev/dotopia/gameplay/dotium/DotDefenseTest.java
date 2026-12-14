package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DotLevel;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class DotDefenseTest {
	@Test void requiresFirstUpgradeAndScalesThroughFourth() {
		var level = DotLevel.ONE;
		assertEquals(0, DotDefense.rank(level));
		int[] damage = {3, 5, 7, 9};
		int[] seconds = {30, 28, 26, 24};
		for (int i = 0; i < damage.length; i++) {
			level = level.next();
			int rank = DotDefense.rank(level);
			assertEquals(i + 1, rank);
			assertEquals(damage[i], DotDefense.damage(rank));
			assertEquals(seconds[i] * 20, DotDefense.cooldown(rank));
		}
		assertEquals(DotLevel.FIVE, level);
	}
}
