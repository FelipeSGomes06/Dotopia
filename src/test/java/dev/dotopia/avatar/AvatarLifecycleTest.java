package dev.dotopia.avatar;

import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class AvatarLifecycleTest {
	@Test
	void rendersOnlyInWorldAfterLoad() {
		AvatarLifecycle l = new AvatarLifecycle(true);
		assertFalse(l.shouldStartLoading());
		l.worldEntered();
		assertTrue(l.shouldStartLoading());
		l.loadStarted();
		assertFalse(l.shouldStartLoading(), "one load at a time");
		assertFalse(l.shouldRender());
		l.loadSucceeded();
		assertTrue(l.shouldRender());
		l.worldLeft();
		assertFalse(l.shouldRender(), "hidden after leaving the world");
		l.worldEntered();
		assertTrue(l.shouldRender(), "model is reused in the next world");
		assertFalse(l.shouldStartLoading());
	}

	@Test
	void sessionReplacementStartsANewEntry() {
		AvatarLifecycle l = new AvatarLifecycle(true);
		l.worldEntered();
		int first = l.worldEntry();
		l.worldEntered();
		assertNotEquals(first, l.worldEntry());
	}

	@Test
	void failureAndDisabledNeverRender() {
		AvatarLifecycle failed = new AvatarLifecycle(true);
		failed.worldEntered();
		failed.loadStarted();
		failed.loadFailed();
		assertFalse(failed.shouldRender());
		assertFalse(failed.shouldStartLoading(), "no retry loop after a failed load");

		AvatarLifecycle disabled = new AvatarLifecycle(false);
		disabled.worldEntered();
		assertFalse(disabled.shouldStartLoading());
		disabled.loadSucceeded();
		assertFalse(disabled.shouldRender());

		AvatarLifecycle broken = new AvatarLifecycle(true);
		broken.worldEntered();
		broken.loadSucceeded();
		broken.renderFailed();
		assertFalse(broken.shouldRender());
	}

	@Test
	void followerStaysBesideThePlayer() {
		AvatarFollower f = new AvatarFollower(0.375);
		assertNull(f.placement(0f));
		f.tick(0, 64, 0, 0f); // player faces +Z
		AvatarFollower.Placement p = f.placement(1f);
		assertEquals(-AvatarFollower.SIDE_OFFSET, p.x(), 1e-9, "player's right is -X when facing +Z");
		assertEquals(64 + AvatarFollower.BODY_CENTRE_HEIGHT - 0.375, p.y(), 1e-9);
		// Facing: model +Z turned from (-1.1, 0.4) towards (0, 0); +Z itself maps to yaw 0.
		assertEquals(Math.atan2(1.1, -0.4), AvatarFollower.faceTowards(p.x(), p.z(), 0, 0), 1e-6);
		assertEquals(0f, AvatarFollower.faceTowards(0, 0, 0, 5), 1e-6);

		f.tick(100, 64, 0, 0f); // teleport: snaps instead of flying
		assertEquals(100 - AvatarFollower.SIDE_OFFSET, f.placement(0.5f).x(), 1e-9);

		f.tick(101, 64, 0, 0f); // small move: eases
		double x = f.placement(1f).x();
		assertTrue(x > 100 - AvatarFollower.SIDE_OFFSET && x < 101 - AvatarFollower.SIDE_OFFSET);
		f.reset();
		assertNull(f.placement(1f));
	}
}
