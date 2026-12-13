package dev.dotopia.network;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/** Immutable snapshot shared by the server, the API and tracking clients. The centre is a packed BlockPos. */
public record DotVitals(int seconds, int ritualTicks, long centre) {
	public static final int LIMIT = 40 * 60;
	public static final int DURATION = 120;
	public static final int IMPACT = 72;
	public static final DotVitals FED = new DotVitals(0, 0, 0);

	static final Codec<DotVitals> CODEC = RecordCodecBuilder.create(i -> i.group(
			Codec.intRange(0, LIMIT).fieldOf("seconds").forGetter(DotVitals::seconds),
			Codec.intRange(0, DURATION).fieldOf("ritual").forGetter(DotVitals::ritualTicks),
			Codec.LONG.fieldOf("centre").forGetter(DotVitals::centre)
	).apply(i, DotVitals::new));

	public boolean alive() {
		return seconds < LIMIT;
	}

	public boolean reviving() {
		return !alive() && ritualTicks > 0;
	}

	public String status() {
		if (!alive()) return reviving() ? "reviving" : "dead";
		return seconds >= 30 * 60 ? "hungry" : "alive";
	}
}
