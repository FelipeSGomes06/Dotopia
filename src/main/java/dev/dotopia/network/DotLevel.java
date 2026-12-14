package dev.dotopia.network;

import com.mojang.serialization.Codec;

/** Zero radius means unrestricted distance. Chunk and build height checks still apply. */
public enum DotLevel {
	ONE(8, 1, 4), TWO(16, 2, 8), THREE(32, 3, 16), FOUR(64, 4, 1), FIVE(0, 6, 0);

	private static final DotLevel[] LEVELS = values();
	static final Codec<DotLevel> CODEC = Codec.intRange(1, LEVELS.length)
			.xmap(number -> LEVELS[number - 1], DotLevel::number);

	public final int radius;
	public final int rows;
	public final int cost;

	DotLevel(int radius, int rows, int cost) {
		this.radius = radius;
		this.rows = rows;
		this.cost = cost;
	}

	public int number() { return ordinal() + 1; }
	public int slots() { return rows * 9; }
	public DotLevel next() { return this == FIVE ? FIVE : LEVELS[number()]; }
	public boolean inRange(double distanceSquared) { return radius == 0 || distanceSquared <= radius * radius; }
}
