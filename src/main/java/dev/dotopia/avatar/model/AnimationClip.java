package dev.dotopia.avatar.model;

import java.util.List;

/**
 * A glTF animation as authored in the V1 GLBs ({@code idle}, {@code blink}, {@code relax_in}, {@code relax_out}...).
 * Tracks name their target node; binding to a composed avatar happens once, at load time.
 *
 * @param duration seconds, the latest key time of any track
 */
public record AnimationClip(String name, float duration, List<Track> tracks) {

	public enum Property { TRANSLATION, ROTATION, SCALE, WEIGHTS }

	public enum Interpolation { LINEAR, STEP }

	/**
	 * Keyframes of one property of one node.
	 *
	 * @param times  ascending key times in seconds
	 * @param values {@code width} floats per key (3 for translation/scale, 4 for rotation xyzw, morph count for weights)
	 */
	public record Track(String target, Property property, Interpolation interpolation, float[] times, float[] values, int width) {
		public Track {
			if (times.length == 0) throw new IllegalArgumentException("track for '" + target + "' has no keys");
			if (width <= 0 || values.length != times.length * width)
				throw new IllegalArgumentException("track for '" + target + "' has " + values.length + " values for " + times.length + " keys of width " + width);
			for (int i = 1; i < times.length; i++)
				if (times[i] < times[i - 1]) throw new IllegalArgumentException("key times of '" + target + "' are not ascending");
		}
	}

	public AnimationClip {
		tracks = List.copyOf(tracks);
	}
}
