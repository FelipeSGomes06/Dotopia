package dev.dotopia.avatar;

import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.animation.CompanionBehavior;
import dev.dotopia.avatar.render.AvatarRenderer;
import dev.dotopia.network.DotSync;
import dev.dotopia.network.DotVitals;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

/** Overrides the follower for both the local and LAN avatar while the totem brings it back. */
final class RevivalPose {
	private RevivalPose() {}

	static boolean submit(Player owner, LevelSubmitContext ctx, AvatarFollower.Placement follow, float size,
			AvatarAnimator animator, AvatarPose pose, AvatarRenderer renderer, double seconds) {
		DotVitals state = DotSync.visualState(owner);
		if (state.alive()) return false;
		if (!state.reviving()) return true;
		Vec3 centre = Vec3.atBottomCenterOf(BlockPos.of(state.centre()));
		Vec3 camera = ctx.levelState().cameraRenderState.pos;
		if (camera.distanceToSqr(centre) > 48 * 48) return true;
		double t = DotSync.ritualTime(owner, state, ctx.levelState().worldPartialTicks);
		double rise = ease((t - 8) / 60), wake = ease((t - DotVitals.IMPACT) / 14);
		double back = ease((t - 99) / (DotVitals.DURATION - 99));
		float scale = (float)(size * (.025 + .975 * ease(t / 18) + .15 * Math.sin(wake * Math.PI)));
		double height = scale * AvatarClient.RIG_HOVER_HEIGHT;
		Vec3 offset = centre.add(0, height + .08 + .72 * rise + .22 * Math.sin(wake * Math.PI), 0)
				.lerp(new Vec3(follow.x(), follow.y() + height, follow.z()), back).subtract(camera);
		double facing = Math.atan2(owner.getX() - centre.x, owner.getZ() - centre.z);
		double delta = follow.yaw() - facing;
		double yaw = facing + Math.atan2(Math.sin(delta), Math.cos(delta)) * back;
		var input = new CompanionBehavior.Input();
		input.state = t < DotVitals.IMPACT ? ActivityState.RELAXED : ActivityState.IDLE;
		animator.update(seconds, pose, input);
		var stack = ctx.poseStack();
		stack.pushPose();
		try {
			stack.translate(offset.x, offset.y, offset.z);
			stack.mulPose(new Matrix4f().rotateY((float)yaw).rotateZ((float)(1.32 * (1 - wake))));
			renderer.submit(ctx.submitNodeCollector(), stack, pose, 0, -height, 0, 0, scale, 0xf000f0);
		} finally {
			stack.popPose();
		}
		return true;
	}

	private static double ease(double value) {
		double x = Math.clamp(value, 0, 1);
		return x * x * (3 - 2 * x);
	}
}
