package dev.dotopia.avatar;

/**
 * Proof-of-concept follow behaviour, in world coordinates: the avatar hovers beside the host player, a little
 * ahead and to their right, and eases towards that spot every tick. It is purely visual; the Companion Core's
 * logical cursor is not involved. Updated on the client tick; {@link #placement(float)} interpolates between
 * ticks for the render thread. Facing is decided per frame by the caller ({@link #faceTowards}).
 */
final class AvatarFollower {
	/** Where the avatar sits relative to the player, in blocks. */
	static final double SIDE_OFFSET = 1.1;
	static final double FORWARD_OFFSET = 0.4;
	/** Height of the body centre above the player's feet, in blocks (around shoulder height). */
	static final double BODY_CENTRE_HEIGHT = 1.45;
	/** Fraction of the remaining distance covered per tick (20 ticks/s). */
	static final double EASING = 0.2;
	/** Farther than this (teleport, respawn, dimension change) the avatar jumps instead of flying. */
	static final double SNAP_DISTANCE = 8.0;

	/** World position of the rig root (ground origin); immutable. */
	record Placement(double x, double y, double z) {}

	private final double hoverHeight;
	private volatile Placement previous;
	private volatile Placement current;

	/** @param hoverHeight height of the body centre above the rig root, in blocks, at the configured scale */
	AvatarFollower(double hoverHeight) {
		this.hoverHeight = hoverHeight;
	}

	void reset() {
		previous = null;
		current = null;
	}

	/** @param playerYawDegrees Minecraft yaw: 0 faces +Z (south), 90 faces -X */
	void tick(double px, double py, double pz, float playerYawDegrees) {
		double yawRad = Math.toRadians(playerYawDegrees);
		double forwardX = -Math.sin(yawRad), forwardZ = Math.cos(yawRad);
		double rightX = -forwardZ, rightZ = forwardX;
		Placement target = new Placement(
				px + rightX * SIDE_OFFSET + forwardX * FORWARD_OFFSET,
				py + BODY_CENTRE_HEIGHT - hoverHeight,
				pz + rightZ * SIDE_OFFSET + forwardZ * FORWARD_OFFSET);

		Placement now = current;
		if (now == null || distance(now, target) > SNAP_DISTANCE) {
			previous = target;
			current = target;
			return;
		}
		previous = now;
		current = new Placement(now.x() + (target.x() - now.x()) * EASING, now.y() + (target.y() - now.y()) * EASING,
				now.z() + (target.z() - now.z()) * EASING);
	}

	/** Null until the first tick of a world. */
	Placement placement(float partialTick) {
		Placement a = previous, b = current;
		if (a == null || b == null) return b;
		float t = Math.max(0f, Math.min(1f, partialTick));
		return new Placement(a.x() + (b.x() - a.x()) * t, a.y() + (b.y() - a.y()) * t, a.z() + (b.z() - a.z()) * t);
	}

	/** Yaw in radians that turns the model's +Z (its front) towards the target, about +Y. */
	static float faceTowards(double fromX, double fromZ, double toX, double toZ) {
		return (float) Math.atan2(toX - fromX, toZ - fromZ);
	}

	private static double distance(Placement p, Placement q) {
		double dx = p.x() - q.x(), dy = p.y() - q.y(), dz = p.z() - q.z();
		return Math.sqrt(dx * dx + dy * dy + dz * dz);
	}
}
