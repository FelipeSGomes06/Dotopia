package dev.dotopia.avatar.animation;

import dev.dotopia.avatar.model.AnimationClip;
import dev.dotopia.avatar.model.AvatarModel;
import org.joml.Quaternionf;

import java.util.ArrayList;
import java.util.List;
import java.util.OptionalInt;

/**
 * An {@link AnimationClip} bound to one composed avatar: node tracks resolved to rig indices, weight tracks to
 * the parts of the targeted mesh. Tracks whose target the avatar lacks are dropped at bind time. Sampling follows
 * glTF: LINEAR interpolates (rotations by slerp), STEP holds the previous key. Not thread-safe (scratch state).
 */
public final class BoundClip {
	private record Binding(AnimationClip.Track track, int node, int[] parts) {}

	private final String name;
	private final float duration;
	private final List<Binding> bindings;
	private final Quaternionf a = new Quaternionf();
	private final Quaternionf b = new Quaternionf();

	private BoundClip(String name, float duration, List<Binding> bindings) {
		this.name = name;
		this.duration = duration;
		this.bindings = bindings;
	}

	public static BoundClip bind(AnimationClip clip, AvatarModel model) {
		List<Binding> bindings = new ArrayList<>();
		for (AnimationClip.Track track : clip.tracks()) {
			if (track.property() == AnimationClip.Property.WEIGHTS) {
				int[] parts = partsNamed(model, track.target());
				if (parts.length > 0) bindings.add(new Binding(track, -1, parts));
			} else {
				OptionalInt node = model.rig().indexOf(track.target());
				if (node.isPresent()) bindings.add(new Binding(track, node.getAsInt(), new int[0]));
			}
		}
		return new BoundClip(clip.name(), clip.duration(), List.copyOf(bindings));
	}

	public String name() {
		return name;
	}

	public float duration() {
		return duration;
	}

	/** Writes the clip's values at {@code time} (clamped to the clip) into the pose. */
	public void apply(float time, AvatarPose pose) {
		for (Binding binding : bindings) {
			AnimationClip.Track track = binding.track();
			float[] times = track.times();
			float t = Math.max(times[0], Math.min(time, times[times.length - 1]));
			int k = keyBefore(times, t);
			int next = Math.min(k + 1, times.length - 1);
			float span = times[next] - times[k];
			float f = track.interpolation() == AnimationClip.Interpolation.STEP || span <= 0f ? 0f : (t - times[k]) / span;
			float[] v = track.values();
			int w = track.width();
			int o0 = k * w, o1 = next * w;
			int node = binding.node();
			switch (track.property()) {
				case TRANSLATION -> pose.setTranslation(node, lerp(v[o0], v[o1], f), lerp(v[o0 + 1], v[o1 + 1], f), lerp(v[o0 + 2], v[o1 + 2], f));
				case SCALE -> pose.setScale(node, lerp(v[o0], v[o1], f), lerp(v[o0 + 1], v[o1 + 1], f), lerp(v[o0 + 2], v[o1 + 2], f));
				case ROTATION -> {
					a.set(v[o0], v[o0 + 1], v[o0 + 2], v[o0 + 3]);
					b.set(v[o1], v[o1 + 1], v[o1 + 2], v[o1 + 3]);
					a.slerp(b, f).normalize();
					pose.setRotation(node, a.x, a.y, a.z, a.w);
				}
				case WEIGHTS -> {
					for (int part : binding.parts()) {
						float[] weights = pose.weights(part);
						for (int i = 0; i < weights.length && i < w; i++) weights[i] = lerp(v[o0 + i], v[o1 + i], f);
					}
				}
			}
		}
	}

	/** Index of the last key at or before {@code t} (binary search; keys are ascending). */
	static int keyBefore(float[] times, float t) {
		int lo = 0, hi = times.length - 1;
		while (lo < hi) {
			int mid = (lo + hi + 1) >>> 1;
			if (times[mid] <= t) lo = mid;
			else hi = mid - 1;
		}
		return lo;
	}

	private static float lerp(float x, float y, float f) {
		return x + (y - x) * f;
	}

	private static int[] partsNamed(AvatarModel model, String name) {
		return java.util.stream.IntStream.range(0, model.parts().size()).filter(i -> model.parts().get(i).name().equals(name)).toArray();
	}
}
