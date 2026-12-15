package dev.dotopia.gameplay.dotium;

import net.minecraft.core.BlockPos;
import net.minecraft.world.phys.Vec3;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class TorchLinksTest {
	private static TorchLinks.Candidate torch(int x) {
		return new TorchLinks.Candidate(new BlockPos(x, 0, 0), new Vec3(x + .5, .6875, .5));
	}

	@Test
	void nearestVisibleWithinInclusiveCrystalRange() {
		var source = torch(0);
		var beyond = new TorchLinks.Candidate(torch(24).pos(), new Vec3(24.7369, .8539, .5));
		assertNull(TorchLinks.nearest(source, List.of(source, beyond), c -> true));
		var candidates = List.of(torch(24), torch(3), torch(1), source);
		assertEquals(torch(3).pos(), TorchLinks.nearest(source, candidates, c -> !c.equals(torch(1))));
		assertEquals(torch(24).pos(), TorchLinks.nearest(source, candidates, c -> c.equals(torch(24))));
		assertNull(TorchLinks.nearest(source, candidates, c -> false));
	}

	@Test
	void equidistantCandidatesHaveStableOrder() {
		var left = torch(-2);
		var right = torch(2);
		assertEquals(left.pos(), TorchLinks.nearest(torch(0), List.of(right, left), c -> true));
		assertEquals(left.pos(), TorchLinks.nearest(torch(0), List.of(left, right), c -> true));
	}
}
