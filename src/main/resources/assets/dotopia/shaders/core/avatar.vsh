#version 330
#extension GL_ARB_separate_shader_objects : require

// DOTOPIA avatar: matcap shading (runtime integration handoff, sections 7 and 19.6).
// Same vertex layout as Minecraft's entities (DefaultVertexFormat.ENTITY):
//   Color.rgb = surface colour (sRGB), Color.a = highlight weight (spec level), UV0 = detail UV, UV2 = light.

#include <minecraft:fog.glsl>
#include <minecraft:dynamictransforms.glsl>
#include <minecraft:projection.glsl>
#include <minecraft:sample_lightmap.glsl>

layout(location = 0) in vec3 Position;
layout(location = 1) in vec4 Color;
layout(location = 2) in vec2 UV0;
layout(location = 3) in ivec2 UV1;
layout(location = 4) in ivec2 UV2;
layout(location = 5) in vec3 Normal;

uniform sampler2D Sampler2;

layout(location = 0) out float sphericalVertexDistance;
layout(location = 1) out float cylindricalVertexDistance;
layout(location = 2) out vec4 vertexColor;
layout(location = 3) out vec4 lightMapColor;
layout(location = 4) out vec2 texCoord0;
layout(location = 5) out vec3 viewNormal;

void main() {
    gl_Position = ProjMat * ModelViewMat * vec4(Position, 1.0);

    sphericalVertexDistance = fog_spherical_distance(Position);
    cylindricalVertexDistance = fog_cylindrical_distance(Position);

    vertexColor = Color;
    lightMapColor = sample_lightmap(Sampler2, UV2);
    texCoord0 = UV0;
    // Position is camera-relative in world axes; ModelViewMat holds the camera rotation, so this is the
    // camera-space normal a matcap is indexed by (x right, y up, z towards the viewer).
    viewNormal = mat3(ModelViewMat) * Normal;
}
