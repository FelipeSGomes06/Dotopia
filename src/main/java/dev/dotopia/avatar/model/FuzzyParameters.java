package dev.dotopia.avatar.model;

/**
 * Runtime constants of the Fuzzy matcap split (handoff 7.2), read from {@code materials/mat_fuzzy.params.json}
 * so the asset pipeline stays their single source.
 *
 * @param albedoScale     {@code m}: Fuzzy albedo = m × linear(swatch)
 * @param specLevel       {@code rt_spec_level}: weight of the neutral highlight matcap
 * @param detailAmplitude {@code detail_amp_runtime}: diffuse multiplier 1 ± amplitude from the detail texture
 */
public record FuzzyParameters(float albedoScale, float specLevel, float detailAmplitude) {
	public FuzzyParameters {
		if (!(albedoScale > 0f && albedoScale <= 1f)) throw new IllegalArgumentException("albedoScale out of range: " + albedoScale);
		if (!(specLevel >= 0f && specLevel <= 1f)) throw new IllegalArgumentException("specLevel out of range: " + specLevel);
		if (!(detailAmplitude >= 0f && detailAmplitude < 1f)) throw new IllegalArgumentException("detailAmplitude out of range: " + detailAmplitude);
	}
}
