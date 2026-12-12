// TerrainTransform followed by the camera-relative spotlight and packed blocker depths.
struct DotopiaLamp {
    vec4 LampOriginRange;
    vec4 LampAxisShadow;
    vec4 LampRight;
    vec4 LampDepth[21];
};
layout(std140) uniform TerrainUniform {
    mat4 ModelViewMat;
    ivec2 TextureSize;
    DotopiaLamp lamps[8];
};
