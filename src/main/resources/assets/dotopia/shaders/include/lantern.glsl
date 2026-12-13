layout(location = 5) in vec3 lampPosition;
layout(location = 6) in vec3 lampTint;

float dotopiaVisible(int k, ivec2 cell, float z) {
    int i = cell.y * 9 + cell.x;
    float depth = lamps[k].LampDepth[i / 4][i % 4];
    return 1.0 - smoothstep(depth + 0.12, depth + 0.45 + z * 0.018, z);
}

vec4 applyLamp(int k, vec4 ambient) {
    if (lamps[k].LampOriginRange.w <= 0.0) return ambient;
    vec3 delta = lampPosition - lamps[k].LampOriginRange.xyz;
    vec3 axis = lamps[k].LampAxisShadow.xyz;
    float z = dot(delta, axis);
    if (z <= 0.0 || z >= lamps[k].LampOriginRange.w) return ambient;

    vec3 offset = delta - axis * z;
    float radius = 0.48 + z * 0.098;
    float r = length(offset) / radius;
    if (r >= 1.12) return ambient;

    // First person already has exact visibility from the depth test. A detached
    // camera needs visibility from the player's eye, sampled on a 9 x 9 grid.
    float visible = 1.0;
    if (lamps[k].LampAxisShadow.w > 0.0) {
        vec3 right = lamps[k].LampRight.xyz;
        vec2 uv = vec2(dot(offset, right), dot(offset, cross(right, axis)));
        vec2 cell = clamp(4.0 + uv * (4.0 / (0.11 * z)), 0.0, 7.999);
        ivec2 a = ivec2(cell);
        vec2 t = fract(cell);
        visible = mix(mix(dotopiaVisible(k, a, z), dotopiaVisible(k, a + ivec2(1, 0), z), t.x),
                      mix(dotopiaVisible(k, a + ivec2(0, 1), z), dotopiaVisible(k, a + ivec2(1, 1), z), t.x), t.y);
    }
    float focus = 1.0 - smoothstep(0.81, 1.0, r);
    float spill = 1.0 - smoothstep(0.65, 1.12, r);
    float intensity = (0.85 * focus + 0.15 * spill) * (1.0 - 0.21 * r * r)
                    * (1.0 - smoothstep(80.0, lamps[k].LampOriginRange.w, z)) * visible;
    vec3 illuminated = lampTint * vec3(1.06, 1.23, 1.31);
    return vec4(mix(ambient.rgb, max(ambient.rgb, illuminated), intensity), ambient.a);
}


vec4 dotopiaLight(vec4 ambient) {
    vec4 result = ambient;
    for (int k = 0; k < 8; ++k) {
        if (lamps[k].LampOriginRange.w <= 0.0) break;
        result = max(result, applyLamp(k, ambient));
    }
    return result;
}
