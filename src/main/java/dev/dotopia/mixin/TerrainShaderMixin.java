package dev.dotopia.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import net.minecraft.client.renderer.ShaderManager;
import net.minecraft.resources.Identifier;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

/** Keep the game's sampling, tint, cutout, fog and transparency code in charge. */
@Mixin(ShaderManager.class)
abstract class TerrainShaderMixin {
	@ModifyExpressionValue(method = "loadShader", at = @At(value = "INVOKE",
			target = "Lnet/minecraft/server/packs/resources/Resource;readAllAsString()Ljava/lang/String;"))
	private static String dotopia$terrain(String source, Identifier location) {
		if (!location.getNamespace().equals("minecraft")) return source;
		boolean vertex = location.getPath().equals("shaders/core/terrain.vsh");
		if (!vertex && !location.getPath().equals("shaders/core/terrain.fsh")) return source;
		String globals = "#include <minecraft:terrainglobals.glsl>";
		if (!source.contains(globals)) return source;
		source = source.replace(globals, "#include <dotopia:lantern_uniforms.glsl>");
		if (vertex) {
			return source.replace("void main() {", """
					layout(location = 5) out vec3 lampPosition;
					layout(location = 6) out vec3 lampTint;
					void main() {""")
					.replace("gl_Position = ProjMat", """
							lampPosition = pos;
							lampTint = vertexData.color.rgb;
							gl_Position = ProjMat""");
		}
		return source.replace("void main() {", "#include <dotopia:lantern.glsl>\nvoid main() {")
				.replace("* vertexColor;", "* dotopiaLight(vertexColor);");
	}
}
