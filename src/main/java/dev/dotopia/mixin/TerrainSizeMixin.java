package dev.dotopia.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.mojang.blaze3d.buffers.Std140SizeCalculator;
import dev.dotopia.gameplay.dotium.client.LanternLight;
import net.minecraft.client.renderer.DynamicGpuData;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(DynamicGpuData.class)
abstract class TerrainSizeMixin {
	// The first ivec2 is the terrain texture size. The second belongs to chunk sections.
	@ModifyExpressionValue(method = "<clinit>", at = @At(value = "INVOKE", ordinal = 0,
			target = "Lcom/mojang/blaze3d/buffers/Std140SizeCalculator;putIVec2()Lcom/mojang/blaze3d/buffers/Std140SizeCalculator;"))
	private static Std140SizeCalculator dotopia$reserveLight(Std140SizeCalculator size) {
		for (int i = 0; i < LanternLight.UNIFORM_VECTORS; i++) size.putVec4();
		return size;
	}
}
