package dev.dotopia.avatar;

/**
 * Where the avatar floats, in world coordinates. Purely visual: the Companion Core's logical cursor is not involved.
 *
 * <p>The companion keeps a spot ahead of the player and to their right, inside the first-person field of view
 * but clear of the crosshair and of the held item. The spot is followed in polar form around the player: the
 * angle eases towards the player's heading (so a fast turn swings the companion around the player instead of
 * through them), the height eases on its own, and the centre trails the player slightly for a sense of weight.
 * The avatar turns, smoothly, to face the player. Updated every client tick (20/s); {@link #placement(float)}
 * interpolates between ticks for the render thread.
 */
final class AvatarFollower {
	/** Fraction of the remaining difference covered per tick by the trailing centre, the angle, the height and the facing. */
	static final double POSITION_EASING = 0.45;
	static final double ANGLE_EASING = 0.22;
	static final double HEIGHT_EASING = 0.25;
	static final double YAW_EASING = 0.25;
	/** Farther than this (teleport, respawn, dimension change) the avatar jumps instead of flying. */
	static final double SNAP_DISTANCE = 8.0;

	/**
	 * Offsets relative to the player, in blocks.
	 *
	 * @param side    to the player's right
	 * @param forward ahead of the player
	 * @param height  of the body centre above the player's feet
	 */
	record Offsets(double side, double forward, double height) {
		double radius() {
			return Math.hypot(side, forward);
		}

		/** Angle between the player's heading and the companion, seen from above (radians, positive to the right). */
		double bearing() {
			return Math.atan2(side, forward);
		}
	}

	/** World position of the rig root (ground origin under the body) and the facing yaw about +Y, radians. */
	record Placement(double x, double y, double z, float yaw) {}

	private record State(double centreX, double centreY, double centreZ, double azimuth, double bodyY, double yaw) {}

	private final Offsets offsets;
	private final double hoverHeight;
	private State previous;
	private State current;

	/**
	 * @param offsets     where the body centre sits relative to the player
	 * @param hoverHeight height of the body centre above the rig root, in blocks, at the configured scale
	 */
	AvatarFollower(Offsets offsets, double hoverHeight) {
		this.offsets = offsets;
		this.hoverHeight = hoverHeight;
	}

	void reset() {
		previous = null;
		current = null;
	}

	/** @param playerYawDegrees Minecraft yaw: 0 faces +Z (south), 90 faces -X */
	void tick(double px, double py, double pz, float playerYawDegrees) {
		double targetAzimuth = -Math.toRadians(playerYawDegrees) - offsets.bearing();
		State now = current;
		if (now == null || Math.hypot(px - now.centreX(), pz - now.centreZ()) > SNAP_DISTANCE || Math.abs(py - now.centreY()) > SNAP_DISTANCE) {
			double yaw = faceTowards(px + Math.sin(targetAzimuth) * offsets.radius(), pz + Math.cos(targetAzimuth) * offsets.radius(), px, pz);
			current = new State(px, py, pz, targetAzimuth, py + offsets.height(), yaw);
			previous = current;
			return;
		}
		double cx = ease(now.centreX(), px, POSITION_EASING);
		double cy = ease(now.centreY(), py, POSITION_EASING);
		double cz = ease(now.centreZ(), pz, POSITION_EASING);
		double azimuth = now.azimuth() + wrap(targetAzimuth - now.azimuth()) * ANGLE_EASING;
		double bodyY = ease(now.bodyY(), cy + offsets.height(), HEIGHT_EASING);
		double targetYaw = faceTowards(cx + Math.sin(azimuth) * offsets.radius(), cz + Math.cos(azimuth) * offsets.radius(), px, pz);
		double yaw = now.yaw() + wrap(targetYaw - now.yaw()) * YAW_EASING;
		previous = now;
		current = new State(cx, cy, cz, azimuth, bodyY, yaw);
	}

	/** Null until the first tick of a world. */
	Placement placement(float partialTick) {
		State a = previous, b = current;
		if (b == null) return null;
		double t = Math.max(0.0, Math.min(1.0, partialTick));
		double cx = a.centreX() + (b.centreX() - a.centreX()) * t;
		double cz = a.centreZ() + (b.centreZ() - a.centreZ()) * t;
		double azimuth = a.azimuth() + wrap(b.azimuth() - a.azimuth()) * t;
		double bodyY = a.bodyY() + (b.bodyY() - a.bodyY()) * t;
		double yaw = a.yaw() + wrap(b.yaw() - a.yaw()) * t;
		return new Placement(cx + Math.sin(azimuth) * offsets.radius(), bodyY - hoverHeight,
				cz + Math.cos(azimuth) * offsets.radius(), (float) yaw);
	}

	/** Yaw in radians that turns the model's +Z (its front) towards the target, about +Y. */
	static float faceTowards(double fromX, double fromZ, double toX, double toZ) {
		return (float) Math.atan2(toX - fromX, toZ - fromZ);
	}

	/** Angle into (-π, π]. */
	static double wrap(double angle) {
		double a = angle % (2 * Math.PI);
		if (a > Math.PI) a -= 2 * Math.PI;
		else if (a <= -Math.PI) a += 2 * Math.PI;
		return a;
	}

	private static double ease(double from, double to, double k) {
		return from + (to - from) * k;
	}
}
