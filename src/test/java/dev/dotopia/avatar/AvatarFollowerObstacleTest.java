package dev.dotopia.avatar;

import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.*;

/** Obstacle avoidance with a voxel world: the whole avatar box stays out of blocks, in sight, without jitter. */
class AvatarFollowerObstacleTest {
	private static final AvatarFollower.Offsets OFFSETS = new AvatarSettings.Placement().toOffsets();
	private static final double SCALE = 0.5;
	private static final double HOVER = 0.75 * SCALE;
	private static final AvatarFollower.Extent EXTENT = AvatarFollower.Extent.ofScale(SCALE);

	/** Full cubes at integer coordinates; the minimal collision world. */
	static final class Voxels implements AvatarFollower.Space {
		final Set<Long> solid = new HashSet<>();

		Voxels fill(int x0, int y0, int z0, int x1, int y1, int z1) {
			for (int x = x0; x <= x1; x++)
				for (int y = y0; y <= y1; y++)
					for (int z = z0; z <= z1; z++) solid.add(key(x, y, z));
			return this;
		}

		boolean solid(int x, int y, int z) {
			return solid.contains(key(x, y, z));
		}

		private static long key(int x, int y, int z) {
			return ((long) (x & 0x1FFFFF) << 42) | ((long) (y & 0x1FFFFF) << 21) | (z & 0x1FFFFF);
		}

		@Override
		public boolean isFree(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
			for (int x = (int) Math.floor(minX); x < maxX; x++)
				for (int y = (int) Math.floor(minY); y < maxY; y++)
					for (int z = (int) Math.floor(minZ); z < maxZ; z++)
						if (solid(x, y, z)) return false;
			return true;
		}

		@Override
		public boolean inSight(double ax, double ay, double az, double bx, double by, double bz) {
			int steps = 64;
			for (int i = 1; i < steps; i++) {
				double t = (double) i / steps;
				if (solid((int) Math.floor(ax + (bx - ax) * t), (int) Math.floor(ay + (by - ay) * t), (int) Math.floor(az + (bz - az) * t))) return false;
			}
			return true;
		}
	}

	private static AvatarFollower follower() {
		return new AvatarFollower(OFFSETS, HOVER, EXTENT);
	}

	private static void tick(AvatarFollower f, double x, double y, double z, float yaw, Voxels world) {
		f.tick(x, y, z, yaw, 1.62, world);
	}

	/** The body box at a placement, as the follower tests it (centre = root + hover height). */
	private static boolean boxFree(AvatarFollower.Placement p, Voxels world) {
		double cy = p.y() + HOVER;
		double w = EXTENT.halfWidth();
		return world.isFree(p.x() - w, cy - EXTENT.below(), p.z() - w, p.x() + w, cy + EXTENT.above(), p.z() + w);
	}

	private static double speed(AvatarFollower f) {
		AvatarFollower.Placement p = f.placement(1f);
		return Math.sqrt(p.velocityX() * p.velocityX() + p.velocityY() * p.velocityY() + p.velocityZ() * p.velocityZ());
	}

	@Test
	void aWallOnThePreferredSpotMovesTheCompanionToAFreeVisibleSpot() {
		// Player at the origin facing +Z; preferred spot is ahead-right (x ≈ -1, z ≈ 1.7). A wall at z = 1 blocks it.
		Voxels world = new Voxels().fill(-6, 64, 1, 6, 70, 1);
		AvatarFollower f = follower();
		for (int i = 0; i < 60; i++) tick(f, 0.5, 64, 0.2, 0f, world);
		AvatarFollower.Placement p = f.placement(1f);
		assertTrue(boxFree(p, world), "whole box outside the wall: " + p);
		assertTrue(p.z() < 1.0 - EXTENT.halfWidth(), "on the player's side of the wall: " + p.z());
		assertTrue(world.inSight(0.5, 65.62, 0.2, p.x(), p.y() + HOVER, p.z()), "the player can see it");
		assertNotEquals(0, f.chosenSpot());
	}

	@Test
	void walkingPastATreeNeverEntersIt() {
		// A 1 × 1 trunk with a 3 × 3 crown, right where the companion floats while the player walks along +X.
		Voxels world = new Voxels().fill(3, 64, 2, 3, 68, 2).fill(2, 66, 1, 4, 68, 3);
		AvatarFollower f = follower();
		for (int i = 0; i <= 200; i++) {
			double x = -4 + i * 0.06; // walking speed 1.2 b/s... then faster
			tick(f, x, 64, 0.3, -90f, world); // facing +X
			for (float partial = 0; partial <= 1f; partial += 0.25f)
				assertTrue(boxFree(f.placement(partial), world), "tick " + i + " partial " + partial + ": " + f.placement(partial));
			assertTrue(speed(f) < 12, "flies round the tree, no jump: " + speed(f) + " b/s at tick " + i);
		}
	}

	@Test
	void sprintingAlongAWallStaysOutOfIt() {
		Voxels world = new Voxels().fill(-50, 64, 1, 50, 67, 1); // wall on the player's right... and ahead-right
		AvatarFollower f = follower();
		for (int i = 0; i <= 120; i++) {
			tick(f, i * 0.28, 64, 0.0, -90f, world); // 5.6 b/s along +X; the companion would sit in z < 1 ... or inside the wall
			assertTrue(boxFree(f.placement(1f), world), "tick " + i + ": " + f.placement(1f));
			if (i > 0) assertTrue(speed(f) < 15, "keeps up without jumps: " + speed(f) + " b/s at tick " + i);
		}
	}

	@Test
	void aOneByTwoTunnelTucksInWithoutJitter() {
		// Tunnel along +Z: only x = 0, y = 64..65 is open.
		Voxels world = new Voxels().fill(-3, 63, -10, 3, 67, 10);
		for (int z = -10; z <= 10; z++) {
			world.solid.remove(Voxels.key(0, 64, z));
			world.solid.remove(Voxels.key(0, 65, z));
		}
		AvatarFollower f = follower();
		int changes = 0;
		int last = -1;
		for (int i = 0; i < 100; i++) {
			tick(f, 0.5, 64, 0.5, 0f, world);
			if (f.chosenSpot() != last) changes++;
			last = f.chosenSpot();
		}
		assertTrue(changes <= 2, "settles on one spot instead of hopping between spots: " + changes);
		AvatarFollower.Placement p = f.placement(1f);
		assertTrue(boxFree(p, world) || f.chosenSpot() == AvatarFollower.CANDIDATES, "free, or tucked behind the player's head");
	}

	@Test
	void returnsToThePreferredSpotOnlyAfterItStaysFree() {
		Voxels world = new Voxels().fill(-6, 64, 1, 6, 70, 1);
		AvatarFollower f = follower();
		for (int i = 0; i < 40; i++) tick(f, 0.5, 64, 0.2, 0f, world);
		int alternative = f.chosenSpot();
		assertNotEquals(0, alternative);
		world.solid.clear();
		for (int i = 1; i < AvatarFollower.RETURN_TICKS; i++) {
			tick(f, 0.5, 64, 0.2, 0f, world);
			assertEquals(alternative, f.chosenSpot(), "keeps the alternative for a moment (no flicker)");
		}
		tick(f, 0.5, 64, 0.2, 0f, world);
		assertEquals(0, f.chosenSpot());
		for (int i = 0; i < 60; i++) tick(f, 0.5, 64, 0.2, 0f, world);
		AvatarFollower.Placement p = f.placement(1f);
		assertEquals(0.5 - 1.0, p.x(), 0.02, "eased back to the preferred spot");
		assertEquals(0.2 + 1.7, p.z(), 0.02);
	}

	@Test
	void teleportAndDimensionChangeLandInAFreeSpot() {
		Voxels world = new Voxels();
		AvatarFollower f = follower();
		for (int i = 0; i < 10; i++) tick(f, 0, 64, 0, 0f, world);
		// Teleport next to a pillar that covers the preferred spot: no flight across the world, no spot inside the pillar.
		world.fill(98, 64, 1, 99, 67, 3);
		tick(f, 100, 64, 0, 0f, world);
		AvatarFollower.Placement p = f.placement(0f);
		assertEquals(100, p.x(), 3.0, "already at the destination, even for the interpolated frame");
		assertTrue(boxFree(p, world));
		assertEquals(0, Math.hypot(p.velocityX(), p.velocityZ()), 1e-9, "a snap has no speed (no lean spike)");
		// A dimension change resets the follower (AvatarClient), the next tick snaps the same way.
		f.reset();
		assertNull(f.placement(0f));
		tick(f, -500, 30, 20, 90f, new Voxels());
		assertNotNull(f.placement(0f));
	}

	@Test
	void smallCameraMovementsDoNotMoveTheCompanion() {
		AvatarFollower f = follower();
		Voxels world = new Voxels();
		tick(f, 0, 64, 0, 0f, world);
		AvatarFollower.Placement start = f.placement(1f);
		for (int i = 0; i < 40; i++) tick(f, 0, 64, 0, (float) (15 * Math.sin(i * 0.4)), world); // looking around ±15°
		AvatarFollower.Placement after = f.placement(1f);
		assertEquals(start.x(), after.x(), 1e-9, "no orbiting inside the dead zone");
		assertEquals(start.z(), after.z(), 1e-9);
		for (int i = 0; i < 40; i++) tick(f, 0, 64, 0, 40f, world);
		assertTrue(Math.hypot(f.placement(1f).x() - start.x(), f.placement(1f).z() - start.z()) > 0.5, "a real turn re-centres it");
	}
}
