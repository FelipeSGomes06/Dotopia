package dev.dotopia.avatar;

import dev.dotopia.avatar.activity.ActivityState;
import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.animation.CompanionBehavior;
import dev.dotopia.avatar.render.AvatarRenderer;
import dev.dotopia.network.DefenseCast;
import dev.dotopia.network.DotSync;
import net.fabricmc.fabric.api.client.rendering.v1.level.LevelSubmitContext;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

import static java.lang.Math.*;

/** Rotate the actual follower and anchor the charge to its body, including for remote players. */
final class DefensePose {
	private DefensePose() {}

	static boolean submit(Player owner, LevelSubmitContext ctx, AvatarFollower.Placement follow, float size,
			AvatarAnimator animator, AvatarPose pose, AvatarRenderer renderer, double seconds) {
		DefenseCast cast = DotSync.defense(owner);
		if (cast == null) return false;
		float partial = ctx.levelState().worldPartialTicks;
		double age = ctx.levelState().gameTime - cast.start() + partial;
		if (age < 0 || age >= DefenseCast.DURATION) return false;
		var target = owner.level().getEntity(cast.target());
		Vec3 hit = cast.endpoint();
		if (target != null && age < DefenseCast.IMPACT) {
			var box = target.getBoundingBox().move(target.getPosition(partial).subtract(target.position()));
			hit = DefenseCast.contact(owner.getEyePosition(partial), box);
		}
		double t = .35 + age / 20, fire = t - 1.88;
		double turn = ease((t - .39) / .43) * ease((2.94 - t) / .66);
		double recoil = ease(fire / .085) * exp(-max(0, fire - .085) * 6) * (.10 + .05 * cast.rank());
		double height = size * AvatarClient.RIG_HOVER_HEIGHT;
		Vec3 home = new Vec3(follow.x(), follow.y() + height + .19 * size * turn, follow.z());
		Vec3 axis = hit.subtract(home).normalize();
		Vec3 centre = home.subtract(axis.scale(size * recoil));
		double delta = atan2(axis.x, axis.z) - follow.yaw();
		double yaw = follow.yaw() + atan2(sin(delta), cos(delta)) * turn;
		double pitch = -asin(clamp(axis.y, -1, 1)) * turn;
		Vec3 offset = centre.subtract(ctx.levelState().cameraRenderState.pos);
		var input = new CompanionBehavior.Input();
		input.state = ActivityState.IDLE;
		animator.update(seconds, pose, input);
		var stack = ctx.poseStack();
		stack.pushPose();
		try {
			stack.translate(offset.x, offset.y, offset.z);
			stack.mulPose(new Matrix4f().rotateY((float)yaw).rotateX((float)pitch)
					.rotateZ((float)(-.09 * turn + .68 * recoil)));
			renderer.submit(ctx.submitNodeCollector(), stack, pose, 0, -height, 0, 0, size, 0xf000f0);
		} finally {
			stack.popPose();
		}
		DefenseEffect.submit(ctx, offset, hit.subtract(centre), size, cast.rank(), t);
		return true;
	}

	private static double ease(double x) {
		x = clamp(x, 0, 1);
		return x * x * (3 - 2 * x);
	}
}
