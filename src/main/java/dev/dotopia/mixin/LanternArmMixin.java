package dev.dotopia.mixin;

import dev.dotopia.gameplay.dotium.DotiumLantern;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.entity.state.AvatarRenderState;
import net.minecraft.client.renderer.entity.state.HumanoidRenderState;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(HumanoidModel.class)
abstract class LanternArmMixin {
	@Shadow @Final public ModelPart rightArm;
	@Shadow @Final public ModelPart leftArm;

	// Player and armor share this step. Vanilla adds swing, breathing and swimming afterwards.
	@Inject(method = "setupAttackAnimation", at = @At("HEAD"))
	private void dotopia$carryLantern(HumanoidRenderState state, CallbackInfo ci) {
		if (!(state instanceof AvatarRenderState) || state.isFallFlying
				|| state.rightArmPose.isTwoHanded() || state.leftArmPose.isTwoHanded()) return;
		if (state.rightHandItemStack.getItem() instanceof DotiumLantern) dotopia$raise(rightArm, state, 1);
		if (state.leftHandItemStack.getItem() instanceof DotiumLantern) dotopia$raise(leftArm, state, -1);
	}

	@Unique
	private static void dotopia$raise(ModelPart arm, HumanoidRenderState state, float side) {
		// Keep a little of the walking motion and follow the gaze without covering the face.
		float aim = Math.clamp(state.xRot, -45F, 45F) * .005F;
		arm.xRot = -2.08F + aim + .12F * arm.xRot - (state.isCrouching ? .4F : 0);
		arm.yRot = side * .18F;
	}
}
