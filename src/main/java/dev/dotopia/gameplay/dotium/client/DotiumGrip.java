package dev.dotopia.gameplay.dotium.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.entity.player.AvatarRenderer;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.special.SpecialModelRenderer;
import net.minecraft.resources.Identifier;
import net.minecraft.util.LightCoordsUtil;
import net.minecraft.world.entity.player.PlayerModelPart;
import net.minecraft.world.entity.player.PlayerModelType;
import net.minecraft.world.item.ItemStack;
import org.joml.Matrix4f;
import org.joml.Vector3fc;

import java.util.function.Consumer;

/** First-person arm drawn in the same equipment and swing space as the held item. */
enum DotiumGrip implements SpecialModelRenderer<DotiumGrip.Arm> {
	INSTANCE;

	record Arm(AvatarRenderer<?> renderer, Identifier texture, boolean left, boolean sleeve) {}

	static void append(ItemStackRenderState state, Minecraft mc, boolean left, float lift) {
		float side = left ? -1 : 1;
		appendAt(state, mc, left, new Matrix4f().translation(.5F, .5F, .5F)
				.translate(-side * .135F, .214F + lift, .025F)
				.rotateY(side * .38F).rotateX(-1.12F).scale(.84F));
	}

	static void appendAt(ItemStackRenderState state, Minecraft mc, boolean left, Matrix4f pose) {
		var player = mc.player;
		if (player == null || player.isInvisible() || player.isSpectator()) return;
		if (!(mc.getEntityRenderDispatcher().getRenderer(player) instanceof AvatarRenderer<?> renderer)) return;
		var skin = player.getSkin();
		boolean sleeve = player.isModelPartShown(left ? PlayerModelPart.LEFT_SLEEVE : PlayerModelPart.RIGHT_SLEEVE);
		float side = left ? -1 : 1;
		// Center the end of the arm on the grip, accounting for the model's shoulder offset.
		float knuckle = skin.model() == PlayerModelType.SLIM ? 6.5F : 7F;
		var layer = state.newLayer();
		layer.setupSpecialModel(INSTANCE, new Arm(renderer, skin.body().texturePath(), left, sleeve));
		layer.setLocalTransform(pose.translate(side * knuckle / 16, -11.85F / 16, 0));
	}

	@Override
	public void submit(Arm arm, PoseStack pose, SubmitNodeCollector collector, int light, int overlay, boolean foil, int outline) {
		int handLight = LightCoordsUtil.lightCoordsWithEmission(light, 12);
		if (arm.left()) arm.renderer().submitLeftHand(pose, collector, handLight, arm.texture(), arm.sleeve());
		else arm.renderer().submitRightHand(pose, collector, handLight, arm.texture(), arm.sleeve());
	}

	// The arm is an auxiliary first-person layer, excluded from item bounds.
	@Override public void getExtents(Consumer<Vector3fc> output) {}
	@Override public Arm extractArgument(ItemStack stack) { return null; }
}
