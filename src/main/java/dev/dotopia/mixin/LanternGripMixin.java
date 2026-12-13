package dev.dotopia.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import dev.dotopia.gameplay.dotium.DotiumLantern;
import net.minecraft.client.model.player.PlayerModel;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.world.entity.HumanoidArm;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(PlayerModel.class)
abstract class LanternGripMixin {
	@Inject(method = "translateToHand(Lnet/minecraft/client/renderer/entity/state/AvatarRenderState;Lnet/minecraft/world/entity/HumanoidArm;Lcom/mojang/blaze3d/vertex/PoseStack;)V",
			at = @At("RETURN"))
	private void dotopia$hangLantern(AvatarRenderState state, HumanoidArm side, PoseStack pose, CallbackInfo ci) {
		boolean right = side == HumanoidArm.RIGHT;
		var stack = right ? state.rightHandItemStack : state.leftHandItemStack;
		if (!(stack.getItem() instanceof DotiumLantern)) return;

		// Anchor at the palm after the slim-arm correction. Undo the arm pitch here so
		// the cage, crystal and beam emitter all inherit the same hanging transform.
		var arm = ((PlayerModel)(Object)this).getArm(side);
		float x = (right ? -1F : 1F) / 16;
		pose.translate(x, 9F / 16, 1F / 16);
		pose.rotate(Axis.XP, -arm.xRot);
		// ItemInHandLayer adds (x, 10, -2) in arm space. The model centers its grip there.
		pose.translate(-x, -10F / 16, 2F / 16);
	}
}
