package dev.dotopia.avatar;

import com.mojang.blaze3d.vertex.PoseStack;
import dev.dotopia.avatar.animation.AvatarAnimator;
import dev.dotopia.avatar.animation.AvatarPose;
import dev.dotopia.avatar.model.AvatarModel;
import dev.dotopia.avatar.render.AvatarRenderTypes;
import dev.dotopia.avatar.render.AvatarRenderer;
import net.fabricmc.fabric.api.client.rendering.v1.PictureInPictureRendererRegistry;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.navigation.ScreenRectangle;
import net.minecraft.client.gui.render.pip.PictureInPictureRenderer;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.state.gui.pip.PictureInPictureRenderState;
import net.minecraft.util.LightCoordsUtil;
import org.joml.Quaternionf;

import java.util.Random;

/** One camera per editor. Fabric owns the offscreen textures and closes the renderer. */
final class AvatarPreview {
	private float yaw;
	private float zoom = 1;
	private AvatarModel last;
	private long changedAt;

	static void register() {
		PictureInPictureRendererRegistry.register(context -> new Surface());
	}

	void rotate(double pixels) {
		yaw = (float) Math.IEEEremainder(yaw + pixels * 0.018, Math.TAU);
	}

	void zoom(double steps) {
		zoom = Math.clamp(zoom + (float) steps * 0.06f, 0.65f, 1.18f);
	}

	void extract(GuiGraphicsExtractor gui, AvatarModel model, int x, int y, int width, int height, float framing) {
		if (model == null || width <= 0 || height <= 0) return;
		long now = System.nanoTime();
		if (last != model) {
			last = model;
			changedAt = now;
		}
		double elapsed = (now - changedAt) * 1e-9;
		float scale = Math.min(width, height) * framing * zoom;
		gui.guiRenderState.addPicturesInPictureState(new Frame(x, y, x + width, y + height, scale, model, yaw, elapsed));
	}

	private record Frame(int x0, int y0, int x1, int y1, float scale, AvatarModel model,
			float yaw, double seconds) implements PictureInPictureRenderState {
		public ScreenRectangle scissorArea() { return null; }
		public ScreenRectangle bounds() { return new ScreenRectangle(x0, y0, x1 - x0, y1 - y0); }
	}

	private static final class Surface extends PictureInPictureRenderer<Frame> {
		private AvatarRenderer renderer;
		private AvatarPose pose;
		private AvatarAnimator animator;

		@Override public Class<Frame> getRenderStateClass() { return Frame.class; }
		@Override protected String getTextureLabel() { return "dotopia_avatar"; }
		@Override protected float getTranslateY(int height, int guiScale) { return height * 0.5f; }

		@Override
		protected void renderToTexture(Frame frame, PoseStack stack, SubmitNodeCollector collector) {
			AvatarModel model = frame.model();
			if (renderer == null || renderer.model() != model) {
				renderer = new AvatarRenderer(model, AvatarRenderTypes.create(model.fuzzy()));
				pose = new AvatarPose(model);
				animator = new AvatarAnimator(model, new Random());
			}
			double t = frame.seconds();
			animator.update(t, pose);
			float bounce = (float) (0.055 * Math.sin(13 * t) * Math.exp(-5 * t));
			stack.pushPose();
			try {
				stack.rotate(new Quaternionf().rotationX((float) Math.PI));
				renderer.submit(collector, stack, pose, 0, -0.75 + bounce, 0, frame.yaw(), 1, LightCoordsUtil.FULL_BRIGHT);
			} finally {
				stack.popPose();
			}
		}
	}
}
