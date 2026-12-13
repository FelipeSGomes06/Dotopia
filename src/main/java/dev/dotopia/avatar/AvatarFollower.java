package dev.dotopia.avatar;

/**
 * Where the avatar floats, in world coordinates. Purely visual: the Companion Core's logical cursor and its
 * {@code move} action are not involved.
 *
 * <p>The companion keeps a spot ahead of the player and to their right, inside the first-person field of view but
 * clear of the crosshair and of the held item. The spot is held in polar form around a centre that trails the player:
 * azimuth, distance and height each follow their target with a critically damped spring (ease-in, ease-out, no
 * snapping), so a fast turn swings the companion around the player instead of through them. Small camera movements
 * inside a dead zone do not move it at all (no orbiting while the player looks around).
 *
 * <p><b>Obstacles.</b> Each tick the preferred spot is tested against the world's collision shapes with the avatar's
 * whole box, not its centre, and must be in sight of the player's eyes. When it is blocked, a fixed, ordered list of
 * nearby alternatives is tried (other angles, closer, higher, lower; at most {@link #CANDIDATES} tests), and a chosen
 * alternative is kept until the preferred spot has been free for a short while (no flicker at a wall's edge). On the
 * way, the companion never steps into a block: a blocked step is held, and only a long, impossible wait ends in a
 * single jump to the free spot. In a space too small for any spot it tucks in just behind the player's head.
 *
 * <p>Updated every client tick (20/s); {@link #placement(float)} interpolates between ticks for the render thread.
 */
final class AvatarFollower {
	/** Fraction of the remaining difference covered per tick by the trailing centre (horizontal, vertical) and the facing. */
	static final double POSITION_EASING = 0.45;
	static final double VERTICAL_EASING = 0.3;
	static final double YAW_EASING = 0.25;
	/** Natural frequencies (rad/s) of the polar springs: angle, distance, height. */
	static final double ANGLE_OMEGA = 6.0;
	static final double RADIUS_OMEGA = 7.0;
	static final double HEIGHT_OMEGA = 6.0;
	/** The player may turn this far (radians) before the companion re-centres in front of them. */
	static final double DEAD_ZONE = Math.toRadians(22);
	/** Farther than this (teleport, respawn, dimension change) the avatar jumps instead of flying. */
	static final double SNAP_DISTANCE = 8.0;
	/** Ticks the preferred spot must stay free before leaving an alternative spot for it. */
	static final int RETURN_TICKS = 8;
	/** Ticks of a blocked step, with a free goal, before jumping straight to the goal. */
	static final int STUCK_TICKS = 40;
	/** Gap kept between the avatar's box and any block, in blocks. */
	static final double MARGIN = 0.06;
	static final double TICK_SECONDS = 0.05;

	/**
	 * Alternatives to the preferred spot, in order of preference: bearing change (degrees, positive = further right;
	 * {@link #AHEAD} = straight ahead), distance factor, extra height. The straight-ahead spots sit well below the
	 * crosshair, for corridors and tunnels (lowered after the in-game check: tall ears must clear the crosshair).
	 */
	private static final double AHEAD = Double.NaN;
	private static final double[][] ALTERNATIVES = {
			{0, 1, 0}, {0, 1, 0.45}, {15, 1, 0}, {-12, 1, 0}, {0, 0.75, 0}, {30, 1, 0}, {0, 0.75, 0.45},
			{-25, 0.9, 0}, {0, 0.55, 0}, {50, 0.8, 0}, {0, 1, -0.45}, {-45, 0.8, 0}, {75, 0.7, 0}, {0, 0.55, 0.7},
			{-70, 0.7, 0}, {AHEAD, 1, -0.8}, {AHEAD, 0.7, -0.8}, {105, 0.6, 0}, {-100, 0.6, 0}, {0, 0.45, -0.3}};
	static final int CANDIDATES = ALTERNATIVES.length;
	/** Last resort: just behind the player's head, inside their own (necessarily free) space. */
	private static final double TUCK_RADIUS = 0.3, TUCK_HEIGHT = 1.25;

	/** The world as the follower needs it; implemented with Minecraft's collision shapes in the client. */
	interface Space {
		/** No block collides with the box. */
		boolean isFree(double minX, double minY, double minZ, double maxX, double maxY, double maxZ);

		/** No block blocks the segment (the player's eyes to the companion). */
		boolean inSight(double ax, double ay, double az, double bx, double by, double bz);

		Space OPEN = new Space() {
			public boolean isFree(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
				return true;
			}

			public boolean inSight(double ax, double ay, double az, double bx, double by, double bz) {
				return true;
			}
		};
	}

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

	/**
	 * Half-size of the avatar's box around its body centre, in blocks.
	 *
	 * @param halfWidth horizontal half-size
	 * @param below     from the centre down to the lowest point
	 * @param above     from the centre up to the highest point (accessories included)
	 */
	record Extent(double halfWidth, double below, double above) {
		/** V1 bodies are about 1 unit wide and tall; the crown adds about 0.15 on top. */
		static Extent ofScale(double scale) {
			return new Extent(0.56 * scale, 0.5 * scale, 0.66 * scale);
		}
	}

	/**
	 * World position of the rig root (ground origin under the body), the facing yaw about +Y in radians, and the
	 * body's velocity in blocks per second (for the lean).
	 */
	record Placement(double x, double y, double z, float yaw, double velocityX, double velocityY, double velocityZ) {}

	private record State(double centreX, double centreY, double centreZ, double azimuth, double radius, double height, double yaw,
			double bodyX, double bodyY, double bodyZ) {}

	private final Offsets offsets;
	private final double hoverHeight;
	private final Extent extent;
	private State previous;
	private State current;
	private double anchorAzimuth;
	private double azimuthVelocity, radiusVelocity, heightVelocity;
	private int chosen;
	private int preferredFreeTicks;
	private int stuckTicks;

	/**
	 * @param offsets     where the body centre sits relative to the player
	 * @param hoverHeight height of the body centre above the rig root, in blocks, at the configured scale
	 */
	AvatarFollower(Offsets offsets, double hoverHeight) {
		this(offsets, hoverHeight, Extent.ofScale(hoverHeight / 0.75));
	}

	AvatarFollower(Offsets offsets, double hoverHeight, Extent extent) {
		this.offsets = offsets;
		this.hoverHeight = hoverHeight;
		this.extent = extent;
	}

	void reset() {
		previous = null;
		current = null;
		chosen = 0;
		preferredFreeTicks = 0;
		stuckTicks = 0;
		azimuthVelocity = radiusVelocity = heightVelocity = 0;
	}

	/** Open space, standing eye height (tests). */
	void tick(double px, double py, double pz, float playerYawDegrees) {
		tick(px, py, pz, playerYawDegrees, 1.62, Space.OPEN);
	}

	/**
	 * @param playerYawDegrees Minecraft yaw: 0 faces +Z (south), 90 faces -X
	 * @param eyeHeight        the player's eye height above their feet (lower when sneaking or swimming)
	 */
	void tick(double px, double py, double pz, float playerYawDegrees, double eyeHeight, Space space) {
		double heading = -Math.toRadians(playerYawDegrees);
		State now = current;
		if (now == null || Math.hypot(px - now.centreX(), pz - now.centreZ()) > SNAP_DISTANCE || Math.abs(py - now.centreY()) > SNAP_DISTANCE) {
			snap(px, py, pz, heading, eyeHeight, space);
			return;
		}
		double cx = ease(now.centreX(), px, POSITION_EASING);
		double cy = ease(now.centreY(), py, VERTICAL_EASING);
		double cz = ease(now.centreZ(), pz, POSITION_EASING);

		// Re-centre only when the player has turned well away from where the companion is anchored.
		double preferred = heading - offsets.bearing();
		if (Math.abs(wrap(preferred - anchorAzimuth)) > DEAD_ZONE) anchorAzimuth = preferred;
		double[] goal = resolve(px, py, pz, eyeHeight, space);

		double dt = TICK_SECONDS;
		azimuthVelocity += (ANGLE_OMEGA * ANGLE_OMEGA * wrap(goal[0] - now.azimuth()) - 2 * ANGLE_OMEGA * azimuthVelocity) * dt;
		double azimuth = now.azimuth() + azimuthVelocity * dt;
		radiusVelocity += (RADIUS_OMEGA * RADIUS_OMEGA * (goal[1] - now.radius()) - 2 * RADIUS_OMEGA * radiusVelocity) * dt;
		double radius = Math.max(0.1, now.radius() + radiusVelocity * dt);
		heightVelocity += (HEIGHT_OMEGA * HEIGHT_OMEGA * (goal[2] - now.height()) - 2 * HEIGHT_OMEGA * heightVelocity) * dt;
		double height = now.height() + heightVelocity * dt;

		boolean cut = false;
		if (!fits(space, cx + Math.sin(azimuth) * radius, cy + height, cz + Math.cos(azimuth) * radius)
				&& fits(space, now.bodyX(), now.bodyY(), now.bodyZ())) {
			// The step would enter a block. From where the body is (re-expressed around the new centre), take the one
			// component of the step that stays free (round the obstacle, closer, or over it); else hold and wait.
			double heldAzimuth = Math.atan2(now.bodyX() - cx, now.bodyZ() - cz);
			double heldRadius = Math.hypot(now.bodyX() - cx, now.bodyZ() - cz);
			double heldHeight = now.bodyY() - cy;
			if (fits(space, cx + Math.sin(azimuth) * heldRadius, cy + heldHeight, cz + Math.cos(azimuth) * heldRadius)) {
				radius = heldRadius;
				height = heldHeight;
				radiusVelocity = heightVelocity = 0;
			} else if (fits(space, cx + Math.sin(heldAzimuth) * radius, cy + heldHeight, cz + Math.cos(heldAzimuth) * radius)) {
				azimuth = heldAzimuth;
				height = heldHeight;
				azimuthVelocity = heightVelocity = 0;
			} else if (fits(space, cx + Math.sin(heldAzimuth) * heldRadius, cy + height, cz + Math.cos(heldAzimuth) * heldRadius)) {
				azimuth = heldAzimuth;
				radius = heldRadius;
				azimuthVelocity = radiusVelocity = 0;
			} else {
				azimuth = heldAzimuth;
				radius = heldRadius;
				height = heldHeight;
				azimuthVelocity = radiusVelocity = heightVelocity = 0;
				if (++stuckTicks > STUCK_TICKS) {
					// No way round for two seconds: one clean cut to the free spot (never swept through the obstacle).
					azimuth = goal[0];
					radius = goal[1];
					height = goal[2];
					stuckTicks = 0;
					cut = true;
				}
			}
		} else {
			stuckTicks = 0;
		}
		double bx = cx + Math.sin(azimuth) * radius, by = cy + height, bz = cz + Math.cos(azimuth) * radius;
		double targetYaw = faceTowards(bx, bz, px, pz);
		double yaw = now.yaw() + wrap(targetYaw - now.yaw()) * YAW_EASING;
		current = new State(cx, cy, cz, azimuth, radius, height, yaw, bx, by, bz);
		previous = cut ? current : now;
	}

	/** Null until the first tick of a world. */
	Placement placement(float partialTick) {
		State a = previous, b = current;
		if (b == null) return null;
		double t = Math.max(0.0, Math.min(1.0, partialTick));
		double cx = a.centreX() + (b.centreX() - a.centreX()) * t;
		double cy = a.centreY() + (b.centreY() - a.centreY()) * t;
		double cz = a.centreZ() + (b.centreZ() - a.centreZ()) * t;
		double azimuth = a.azimuth() + wrap(b.azimuth() - a.azimuth()) * t;
		double radius = a.radius() + (b.radius() - a.radius()) * t;
		double height = a.height() + (b.height() - a.height()) * t;
		double yaw = a.yaw() + wrap(b.yaw() - a.yaw()) * t;
		return new Placement(cx + Math.sin(azimuth) * radius, cy + height - hoverHeight, cz + Math.cos(azimuth) * radius, (float) yaw,
				(b.bodyX() - a.bodyX()) / TICK_SECONDS, (b.bodyY() - a.bodyY()) / TICK_SECONDS, (b.bodyZ() - a.bodyZ()) / TICK_SECONDS);
	}

	/** Index of the spot in use: 0 = preferred, 1..{@link #CANDIDATES}-1 = alternatives, {@link #CANDIDATES} = tucked. */
	int chosenSpot() {
		return chosen;
	}

	private void snap(double px, double py, double pz, double heading, double eyeHeight, Space space) {
		anchorAzimuth = heading - offsets.bearing();
		chosen = 0;
		preferredFreeTicks = 0;
		stuckTicks = 0;
		azimuthVelocity = radiusVelocity = heightVelocity = 0;
		double[] goal = resolve(px, py, pz, eyeHeight, space);
		double bx = px + Math.sin(goal[0]) * goal[1], by = py + goal[2], bz = pz + Math.cos(goal[0]) * goal[1];
		current = new State(px, py, pz, goal[0], goal[1], goal[2], faceTowards(bx, bz, px, pz), bx, by, bz);
		previous = current;
	}

	/**
	 * The spot to head for, as {azimuth, radius, height above the player's feet}: the preferred one when it is free
	 * and in sight, else the current alternative while it still works, else the first alternative that works.
	 */
	private double[] resolve(double px, double py, double pz, double eyeHeight, Space space) {
		double eyeY = py + eyeHeight;
		boolean preferredOk = works(0, px, py, pz, eyeY, space);
		preferredFreeTicks = preferredOk ? preferredFreeTicks + 1 : 0;
		if (preferredOk && (chosen == 0 || preferredFreeTicks >= RETURN_TICKS)) {
			chosen = 0;
			return spot(0);
		}
		if (chosen != 0 && chosen < CANDIDATES && works(chosen, px, py, pz, eyeY, space)) return spot(chosen);
		for (int i = 1; i < CANDIDATES; i++) {
			if (works(i, px, py, pz, eyeY, space)) {
				chosen = i;
				return spot(i);
			}
		}
		if (preferredOk) {
			chosen = 0;
			return spot(0);
		}
		chosen = CANDIDATES;
		return spot(CANDIDATES);
	}

	private double[] spot(int i) {
		double heading = anchorAzimuth + offsets.bearing();
		if (i >= CANDIDATES) return new double[] {heading + Math.PI, TUCK_RADIUS, TUCK_HEIGHT};
		double[] alt = ALTERNATIVES[i];
		double azimuth = Double.isNaN(alt[0]) ? heading : anchorAzimuth - Math.toRadians(alt[0]);
		return new double[] {azimuth, offsets.radius() * alt[1], offsets.height() + alt[2]};
	}

	private boolean works(int i, double px, double py, double pz, double eyeY, Space space) {
		double[] s = spot(i);
		double bx = px + Math.sin(s[0]) * s[1], by = py + s[2], bz = pz + Math.cos(s[0]) * s[1];
		return fits(space, bx, by, bz) && space.inSight(px, eyeY, pz, bx, by, bz);
	}

	private boolean fits(Space space, double bx, double by, double bz) {
		double w = extent.halfWidth() + MARGIN;
		return space.isFree(bx - w, by - extent.below() - MARGIN, bz - w, bx + w, by + extent.above() + MARGIN, bz + w);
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
