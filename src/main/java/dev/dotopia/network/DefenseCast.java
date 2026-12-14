package dev.dotopia.network;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/** Short-lived visual state. At impact, freeze the endpoint even if the target dies or moves. */
public record DefenseCast(int target, long start, int rank, Vec3 endpoint) {
	public static final int RELEASE = 29;
	public static final int IMPACT = 33;
	public static final int DURATION = 53;
	/** Hit the near surface instead of burying the flash inside the target. */
	public static Vec3 contact(Vec3 eyes, AABB bounds) {
		var box = bounds.inflate(.045);
		return box.clip(eyes, box.getCenter()).orElse(box.getCenter());
	}

	static final Codec<DefenseCast> CODEC = RecordCodecBuilder.create(i -> i.group(
			Codec.INT.fieldOf("target").forGetter(DefenseCast::target),
			Codec.LONG.fieldOf("start").forGetter(DefenseCast::start),
			Codec.intRange(1, 4).fieldOf("rank").forGetter(DefenseCast::rank),
			Vec3.CODEC.fieldOf("endpoint").forGetter(DefenseCast::endpoint)
	).apply(i, DefenseCast::new));
}
