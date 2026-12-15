package dev.dotopia.gameplay.dotium;

import net.minecraft.core.BlockPos;
import net.minecraft.world.phys.Vec3;

import java.util.Comparator;
import java.util.List;
import java.util.function.Predicate;

/** Selection is independent of chunk iteration order and of the source of visibility information. */
final class TorchLinks {
	static final int RANGE = 24;

	record Candidate(BlockPos pos, Vec3 crystal) {}

	static BlockPos nearest(Candidate source, List<Candidate> candidates, Predicate<Candidate> reachable) {
		return candidates.stream()
				.filter(c -> !source.pos.equals(c.pos))
				.filter(c -> source.crystal.distanceToSqr(c.crystal) <= RANGE * RANGE)
				.sorted(Comparator.comparingDouble((Candidate c) -> source.crystal.distanceToSqr(c.crystal))
						.thenComparing(Candidate::pos))
				.filter(reachable)
				.map(Candidate::pos).findFirst().orElse(null);
	}
}
