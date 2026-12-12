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
		AvatarFollower.Offsets offsets = new AvatarFollower.Offsets(1.0, 1.7, 1.72);
		AvatarFollower f = new AvatarFollower(offsets, 0.375);
		assertNull(f.placement(0f));
		f.tick(0, 64, 0, 0f); // player faces +Z; their right is -X
		AvatarFollower.Placement p = f.placement(1f);
		assertEquals(-1.0, p.x(), 1e-9, "to the player's right");
		assertEquals(1.7, p.z(), 1e-9, "ahead of the player");
		assertEquals(64 + 1.72 - 0.375, p.y(), 1e-9, "body centre at the configured height");
		assertEquals(AvatarFollower.faceTowards(p.x(), p.z(), 0, 0), p.yaw(), 1e-6, "faces the player");

		f.tick(100, 64, 0, 0f); // teleport: snaps instead of flying
		assertEquals(99.0, f.placement(0.5f).x(), 1e-9);

		f.tick(101, 64, 0, 0f); // small move: eases
		double x = f.placement(1f).x();
		assertTrue(x > 99.0 && x < 100.0);
		f.reset();
		assertNull(f.placement(1f));
	}
}
