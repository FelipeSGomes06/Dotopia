package dev.dotopia.avatar;

import com.mojang.blaze3d.vertex.PoseStack;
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


/** One camera per editor. Fabric owns the offscreen textures and closes the renderer. */
final class AvatarPreview {
	private float yaw;
	private float zoom = 1;
	private Scene scene;

	void resetCamera() { yaw = 0; zoom = 1; }
	void release() { scene = null; }

	// The last submitted frame retains its scene until Fabric finishes drawing it.
	private static final class Scene {
		final PreviewMotion motion;
		private AvatarRenderer renderer;

		Scene(AvatarModel model, Scene previous, long now) {
			motion = new PreviewMotion(model, previous == null ? null : previous.motion, now);
		}

		AvatarRenderer renderer() {
			if (renderer == null) {
				var model = motion.pose.model();
				renderer = new AvatarRenderer(model, AvatarRenderTypes.create(model.fuzzy()));
			}
			return renderer;
		}
	}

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
		if (scene == null || scene.motion.pose.model() != model) scene = new Scene(model, scene, now);
		float scale = Math.min(width, height) * scene.motion.scale(framing, zoom);
		gui.guiRenderState.addPicturesInPictureState(new Frame(x, y, x + width, y + height, scale, scene, yaw, now));
	}

	private record Frame(int x0, int y0, int x1, int y1, float scale, Scene scene,
			float yaw, long now) implements PictureInPictureRenderState {
		public ScreenRectangle scissorArea() { return null; }
		public ScreenRectangle bounds() { return new ScreenRectangle(x0, y0, x1 - x0, y1 - y0); }
	}

	private static final class Surface extends PictureInPictureRenderer<Frame> {

		@Override public Class<Frame> getRenderStateClass() { return Frame.class; }
		@Override protected String getTextureLabel() { return "dotopia_avatar"; }
		@Override protected float getTranslateY(int height, int guiScale) { return height * 0.5f; }

		@Override
		protected void renderToTexture(Frame frame, PoseStack stack, SubmitNodeCollector collector) {
			PreviewMotion motion = frame.scene().motion;
			motion.animator.update((frame.now() - motion.started) * 1e-9, motion.pose);
			double t = (frame.now() - motion.changed) * 1e-9;
			float bounce = (float) (0.055 * Math.sin(13 * t) * Math.exp(-5 * t));
			stack.pushPose();
			try {
				stack.rotate(new Quaternionf().rotationX((float) Math.PI));
				frame.scene().renderer().submit(collector, stack, motion.pose, 0, -0.75 + bounce, 0, frame.yaw(), 1, LightCoordsUtil.FULL_BRIGHT);
			} finally {
				stack.popPose();
			}
		}
	}
}
