#version 330
#extension GL_ARB_separate_shader_objects : require

// DOTOPIA avatar: matcap shading (runtime integration handoff, sections 7.1-7.3 and 19.6).
//   Smooth / eyes:  colour = matcap(n) * lin(albedo)
//   Split:          colour = D(n) * lin(albedo) [* detail] + S(n) * specLevel
// All shading in linear space; the result is converted back to sRGB, then Minecraft's lightmap and fog apply,
// as for any entity. Matcaps are sRGB images; the detail texture is non-colour data.

#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>

uniform sampler2D MatcapDiffuse;
#ifdef MATCAP_SPLIT
uniform sampler2D MatcapHighlight;
#endif
#ifdef DETAIL_AMPLITUDE
uniform sampler2D DetailSampler;
#endif

layout(location = 0) in float sphericalVertexDistance;
layout(location = 1) in float cylindricalVertexDistance;
layout(location = 2) in vec4 vertexColor;
layout(location = 3) in vec4 lightMapColor;
layout(location = 4) in vec2 texCoord0;
layout(location = 5) in vec3 viewNormal;

layout(location = 0) out vec4 fragColor;

vec3 srgbToLinear(vec3 c) {
    return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(vec3(0.04045), c));
}

vec3 linearToSrgb(vec3 c) {
    c = clamp(c, 0.0, 1.0);
    return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), c));
}

void main() {
    vec3 n = normalize(viewNormal);
    // Matcap images are discs with +y up; texture rows run top to bottom.
    vec2 matcapUv = vec2(n.x * 0.5 + 0.5, 0.5 - n.y * 0.5);
    vec3 albedo = srgbToLinear(vertexColor.rgb);
    vec3 color = srgbToLinear(texture(MatcapDiffuse, matcapUv).rgb) * albedo;
#ifdef DETAIL_AMPLITUDE
    color *= 1.0 + DETAIL_AMPLITUDE * (2.0 * texture(DetailSampler, texCoord0).r - 1.0);
#endif
#ifdef MATCAP_SPLIT
    color += srgbToLinear(texture(MatcapHighlight, matcapUv).rgb) * vertexColor.a;
#endif
    vec4 shaded = vec4(linearToSrgb(color), 1.0) * ColorModulator;
    shaded *= lightMapColor;
    fragColor = apply_fog(shaded, sphericalVertexDistance, cylindricalVertexDistance, FogEnvironmentalStart, FogEnvironmentalEnd, FogRenderDistanceStart, FogRenderDistanceEnd, FogColor);
}
