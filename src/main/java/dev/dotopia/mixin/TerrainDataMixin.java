package dev.dotopia.mixin;

import com.llamalad7.mixinextras.injector.ModifyExpressionValue;
import com.mojang.blaze3d.buffers.Std140Builder;
import dev.dotopia.gameplay.dotium.client.LanternLight;
import net.minecraft.client.renderer.DynamicGpuData;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;

@Mixin(DynamicGpuData.TerrainTransform.class)
abstract class TerrainDataMixin {
	@ModifyExpressionValue(method = "write", at = @At(value = "INVOKE",
			target = "Lcom/mojang/blaze3d/buffers/Std140Builder;putIVec2(II)Lcom/mojang/blaze3d/buffers/Std140Builder;"))
	private Std140Builder dotopia$lightData(Std140Builder data) {
		LanternLight.write(data);
		return data;
	}
}
