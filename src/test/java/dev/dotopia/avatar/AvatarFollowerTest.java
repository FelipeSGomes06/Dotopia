package dev.dotopia.avatar;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

/** Placement maths: visibility in first person, smooth swings, snapping and facing. */
class AvatarFollowerTest {
	private static final AvatarSettings.Placement DEFAULTS = new AvatarSettings.Placement();
	private static final double EYE_HEIGHT = 1.62;
	/** Half of Minecraft's default 70° vertical field of view, widened for 16:9: ≈ 51° to each side. */
	private static final double HALF_HORIZONTAL_FOV_DEG = Math.toDegrees(Math.atan(Math.tan(Math.toRadians(35)) * 16 / 9));

	@Test
	void defaultPlacementIsInsideTheFirstPersonViewAndOffTheCrosshair() {
		AvatarFollower.Offsets o = DEFAULTS.toOffsets();
		double bearing = Math.toDegrees(o.bearing());
		double bodyRadius = 0.5 * AvatarSettings.DEFAULT_SCALE;
		double angularRadius = Math.toDegrees(Math.asin(bodyRadius / o.radius()));
		assertTrue(bearing + angularRadius < HALF_HORIZONTAL_FOV_DEG - 10, "whole body inside the view with margin: " + bearing);
		assertTrue(bearing - angularRadius > 12, "clear of the crosshair: " + bearing);
		double elevation = Math.toDegrees(Math.atan2(o.height() - EYE_HEIGHT, o.forward()));
		assertTrue(elevation > -5 && elevation < 15, "about eye level, above the held item: " + elevation);
	}

	@Test
	void turningSwingsAroundThePlayerInsteadOfThroughThem() {
		AvatarFollower.Offsets o = DEFAULTS.toOffsets();
		AvatarFollower f = new AvatarFollower(o, 0.375);
		f.tick(0, 64, 0, 0f);
		f.tick(0, 64, 0, 180f); // instant about-face
		for (int i = 0; i < 40; i++) {
			AvatarFollower.Placement p = f.placement(1f);
			assertEquals(o.radius(), Math.hypot(p.x(), p.z()), 1e-6, "keeps its distance during the swing");
			f.tick(0, 64, 0, 180f);
		}
		AvatarFollower.Placement settled = f.placement(1f);
		assertEquals(1.0, settled.x(), 0.01, "now to the right of a player facing -Z");
		assertEquals(-1.7, settled.z(), 0.01);
	}

	@Test
	void interpolatesBetweenTicksAlongTheShortestArc() {
		AvatarFollower f = new AvatarFollower(new AvatarFollower.Offsets(0, 2, 1.7), 0.375);
		f.tick(0, 64, 0, 170f);
		f.tick(0, 64, 0, -170f); // across the ±180° seam
		AvatarFollower.Placement half = f.placement(0.5f);
		assertTrue(Math.hypot(half.x(), half.z()) > 1.99, "no shortcut through the player");
		assertTrue(Math.abs(AvatarFollower.wrap(half.yaw() - f.placement(0f).yaw())) < Math.toRadians(10), "facing turns a little, not the long way");
	}

	@Test
	void wrapsAngles() {
		assertEquals(0.0, AvatarFollower.wrap(2 * Math.PI), 1e-12);
		assertEquals(-Math.PI / 2, AvatarFollower.wrap(3 * Math.PI / 2), 1e-12);
		assertEquals(Math.PI, AvatarFollower.wrap(-Math.PI), 1e-12);
	}

	@Test
	void stillnessCountsOnlyWhileThePlayerIsMotionless() {
		PlayerStillness s = new PlayerStillness();
		for (int i = 0; i < 40; i++) s.tick(0, 64, 0, 0f, 0f);
		assertEquals(39 / PlayerStillness.TICKS_PER_SECOND, s.stillSeconds(), 1e-9);
		s.tick(0, 64, 0, 3f, 0f); // turning counts as activity
		assertEquals(0.0, s.stillSeconds());
		s.tick(0.5, 64, 0, 3f, 0f);
		assertEquals(0.0, s.stillSeconds());
		s.reset();
		s.tick(0.5, 64, 0, 3f, 0f);
		assertEquals(0.0, s.stillSeconds(), "first tick after a reset is not stillness");
	}
}
