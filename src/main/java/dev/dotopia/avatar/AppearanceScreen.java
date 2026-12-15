package dev.dotopia.avatar;

import dev.dotopia.avatar.EditorLayout.Box;
import dev.dotopia.network.DotSync;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import dev.dotopia.avatar.asset.AvatarCatalog.Slot;
import dev.dotopia.avatar.model.AvatarModel;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import static com.mojang.blaze3d.platform.InputConstants.*;

final class AppearanceScreen extends Screen {
	private static final int IVORY = 0xfffff4de, MINT = 0xff96efb2, INK = 0xff17261d;
	private static final Slot[] TABS = Slot.values();
	private static final String[] ACTIONS = {"cancel", "reset", "save", "chest"};
	private final AvatarClient owner;
	private final AvatarPreview hero = new AvatarPreview();
	private final Map<String, AvatarModel> gallery = new HashMap<>();
	private final Map<String, AvatarPreview> cameras = new HashMap<>();
	private AppearanceEditor editor;
	private Slot slot = Slot.BODY;
	private List<String> options = List.of();
	private boolean started, disposed, dragging, keyboard;
	private int focus;
	private String error;
	private static final String[] CAMERA = {"left", "out", "center", "in", "right"};
	private static final String[] SYMBOLS = {"<", "-", "\u25ce", "+", ">"};
	private static final long TAB_SETTLE_NANOS = 90_000_000L;
	private long tabTime;
	private boolean galleryPending;

	AppearanceScreen(AvatarClient owner) {
		super(Component.translatable("key.dotopia.customize"));
		this.owner = owner;
	}

	@Override protected void init() {
		if (started) return;
		started = true;
		owner.openEditor(minecraft).whenCompleteAsync((session, failure) -> {
			if (disposed) {
				if (session != null) session.close();
			} else if (failure != null) {
				error = "error";
			} else {
				editor = session;
				show(Slot.BODY);
			}
		}, minecraft);
	}

	private void show(Slot next) {
		editor.cancelGallery();
		slot = next;
		options = editor.catalog().options(slot);
		gallery.clear();
		cameras.values().forEach(AvatarPreview::release);
		cameras.clear();
		tabTime = System.nanoTime();
		galleryPending = slot != Slot.COLOR;
	}

	@Override public void removed() {
		disposed = true;
		if (editor != null) editor.close();
		hero.release();
		gallery.clear();
		cameras.values().forEach(AvatarPreview::release);
		cameras.clear();
	}

	private int buttonCount() { return TABS.length + options.size() + ACTIONS.length; }
	private EditorLayout layout() { return EditorLayout.fit(width, height, options.size()); }
	private static String tr(String id) { return Component.translatable("dotopia.editor." + id).getString(); }

	@Override public void extractBackground(GuiGraphicsExtractor g) {
		extractBlurredBackground(g);
		g.fill(0, 0, width, height, 0x54211b19);
	}

	@Override public void extractRenderState(GuiGraphicsExtractor g) {
		EditorLayout layout = layout();
		Box stage = layout.stage();
		Box panel = layout.panel();
		float brand = Math.min(2.6f, Math.min(stage.w() / 76f, height / 155f));
		g.pose().pushMatrix().translate(stage.x(), 9).scale(brand);
		g.text(font, Component.literal("DOTOPIA").withStyle(net.minecraft.ChatFormatting.BOLD), 0, 0, IVORY, true);
		int mark = font.width(Component.literal("DOTOPIA").withStyle(net.minecraft.ChatFormatting.BOLD)) + 2;
		g.fill(mark, 0, mark + 3, 3, MINT);
		g.fill(mark + 3, 3, mark + 6, 6, MINT);
		g.pose().popMatrix();
		round(g, panel, 10, 0xf5221f1e);
		if (editor == null) {
			label(g, panel, tr(error == null ? "loading" : error), IVORY);
			return;
		}
		// Skip transient tabs during rapid keyboard or mouse navigation.
		if (galleryPending && System.nanoTime() - tabTime >= TAB_SETTLE_NANOS) {
			galleryPending = false;
			editor.gallery(slot, gallery::put);
		}
		int shadow = Math.min(stage.w(), stage.h()) / 4;
		for (int i = 0; i < 5; i++) {
			int half = shadow * (6 - i) / 6;
			int h = Math.max(1, shadow / 9 - i);
			round(g, new Box(stage.cx()-half, stage.cy()+shadow*8/5-h, half*2, 2*h), h, 0x2017090b);
		}
		hero.extract(g, editor.preview(), stage.x(), stage.y(), stage.w(), stage.h(), 0.68f);
		String status = error != null ? error : editor.error() != null ? "error" : editor.loading() ? "loading" : null;
		if (status != null) {
			int w = Math.min(stage.w(), 105);
			Box hint = new Box(stage.cx()-w/2, stage.y()+stage.h()-16, w, 14);
			round(g, hint, 6, 0xe5221f1e);
			label(g, hint, tr(status), MINT);
		}
		for (int i = 0; i < CAMERA.length; i++) {
			Box control = layout.camera(i);
			boolean hover = control.contains(g.mouseX(), g.mouseY());
			round(g, control, 6, hover ? MINT : 0xdd221f1e);
			label(g, control, SYMBOLS[i], hover ? INK : IVORY);
			if (hover && !keyboard) g.setTooltipForNextFrame(Component.literal(tr(CAMERA[i])), g.mouseX(), g.mouseY());
		}
		for (int i = 0; i < buttonCount(); i++) drawButton(g, layout.button(i), i);
	}

	private void drawButton(GuiGraphicsExtractor g, Box b, int i) {
		boolean hover = b.contains(g.mouseX(), g.mouseY());
		boolean focused = keyboard && focus == i;
		int n = i - 5;
		boolean option = n >= 0 && n < options.size();
		String id = i < 5 ? TABS[i].name().toLowerCase(Locale.ROOT) :
				option ? options.get(n) : ACTIONS[n - options.size()];
		boolean selected = option && editor.catalog().select(editor.draft(), slot, id).equals(editor.draft());
		boolean chest = i == buttonCount() - 1;
		boolean primary = i == slot.ordinal() || (chest && (hover || focused))
				|| (i == buttonCount() - 2 && editor.canSave());
		if (focused || selected) round(g, b, 6, focused ? IVORY : MINT);
		Box inner = new Box(b.x()+1, b.y()+1, b.w()-2, b.h()-2);
		if (primary || hover || !option || selected || focused)
			round(g, inner, 5, primary ? MINT : hover ? 0xff534c47 : 0xff36312f);
		if (!option) {
			int ink = primary ? INK : chest ? MINT : IVORY;
			if (chest && inner.w() >= 38) {
				drawIcon(g, 5, inner.x()+4, inner.cy()-4, 1, ink);
				inner = new Box(inner.x()+12, inner.y(), inner.w()-12, inner.h());
			}
			if (i < 5 && inner.h() >= 22) {
				int unit = inner.h() >= 36 ? 2 : 1;
				int top = inner.y() + inner.h()/4 - 4*unit;
				drawIcon(g, i, inner.cx()-4*unit, top, unit, ink);
				label(g, new Box(inner.x(), inner.cy()-1, inner.w(), inner.h()/2), tr(id), ink);
			} else label(g, inner, tr(id), ink);
		} else if (slot == Slot.COLOR) {
			int r = Math.min(b.w(), b.h()) / 3;
			round(g, new Box(b.cx()-r, b.cy()-r, 2*r, 2*r), r, 0xff000000 | editor.catalog().colorSrgb(id));
		} else {
			var model = gallery.get(id);
			if (model == null) label(g, inner, tr(id), IVORY);
			else {
				boolean named = slot == Slot.EYES || slot == Slot.MATERIAL;
				int caption = named ? Math.clamp(inner.h()/5, 12, 20) : 0;
				// Move the viewport without resizing its GPU texture every animation frame.
				int offset = (int) (3 * Math.exp(-(System.nanoTime() - tabTime - TAB_SETTLE_NANOS) / 85000000.0));
				cameras.computeIfAbsent(id, k -> new AvatarPreview()).extract(g, model,
						inner.x(), inner.y()+offset, inner.w(), inner.h()-caption, named ? 0.66f : 0.60f);
				if (named) label(g, new Box(inner.x(), inner.y()+inner.h()-caption,
						inner.w(), caption), tr(id), selected ? MINT : IVORY);
			}
		}
		if (selected) {
			Box check = new Box(b.x()+b.w()-12, b.y()+b.h()-12, 11, 11);
			round(g, check, 5, MINT);
			label(g, check, "\u2713", INK);
		}
		if (chest && (keyboard ? focused : hover) && minecraft.player != null) {
			g.setTooltipForNextFrame(chestTitle(), focused ? b.cx() : g.mouseX(), focused ? b.y() : g.mouseY());
		} else if (keyboard ? focused : hover && option)
			g.setTooltipForNextFrame(Component.literal(tr(id)), focused ? b.cx() : g.mouseX(), focused ? b.y() : g.mouseY());
	}

	@Override public boolean isPauseScreen() {
		return false;
	}

	private static final int[][] ICONS = {
			{60,126,255,219,219,255,126,60},
			{0,102,102,102,102,102,102,0},
			{24,36,36,66,66,66,36,24},
			{24,102,129,102,24,129,102,24},
			{60,66,129,129,231,231,231,102},
			{0,255,129,255,153,129,255,0}
	};

	private static void drawIcon(GuiGraphicsExtractor g, int index, int x, int y, int unit, int ink) {
		for (int row = 0; row < 8; row++) {
			for (int col = 0; col < 8; col++) {
				if ((ICONS[index][row] & (1 << col)) != 0)
					g.fill(x+col*unit, y+row*unit, x+(col+1)*unit, y+(row+1)*unit, ink);
			}
		}
	}

	private void label(GuiGraphicsExtractor g, Box b, String text, int color) {
		float scale = Math.min(1.35f, Math.min((b.w()-4f) / Math.max(1, font.width(text)), b.h()/14f));
		if (scale <= 0) return;
		g.pose().pushMatrix().translate(b.cx(), b.cy()).scale(scale);
		g.text(font, text, -font.width(text)/2, -4, color, false);
		g.pose().popMatrix();
	}

	private static void round(GuiGraphicsExtractor g, Box b, int radius, int color) {
		int r = Math.min(radius, Math.min(b.w(), b.h()) / 2);
		g.fill(b.x(), b.y()+r, b.x()+b.w(), b.y()+b.h()-r, color);
		for (int i = 0; i < r; i++) {
			double dy = r - i - 0.5;
			int inset = (int) Math.round(r - Math.sqrt(r*r - dy*dy));
			int x = b.x()+inset, end = b.x()+b.w()-inset, bottom = b.y()+b.h()-i;
			g.fill(x, b.y()+i, end, b.y()+i+1, color);
			g.fill(x, bottom-1, end, bottom, color);
		}
	}

	private Component chestTitle() {
		return Component.translatable("dotopia.chest.title", DotSync.level(minecraft.player).number());
	}

	@Override public Component getNarrationMessage() {
		if (editor == null || options.isEmpty()) return super.getNarrationMessage();
		if (focus == buttonCount() - 1 && minecraft.player != null) return chestTitle();
		int n = focus - TABS.length;
		String id = n < 0 ? TABS[focus].name().toLowerCase(Locale.ROOT) :
				n < options.size() ? options.get(n) : ACTIONS[n - options.size()];
		String category = slot.name().toLowerCase(Locale.ROOT);
		return Component.literal(category.equals(id) ? tr(id) : tr(category) + ", " + tr(id));
	}

	private void camera(int i) {
		switch (i) {
			case 0 -> hero.rotate(-22);
			case 1 -> hero.zoom(-1);
			case 2 -> hero.resetCamera();
			case 3 -> hero.zoom(1);
			case 4 -> hero.rotate(22);
		}
	}

	private void activate(int i) {
		error = null;
		focus = i;
		if (i < 5) {
			if (TABS[i] != slot) show(TABS[i]);
		}
		else if (i < 5 + options.size()) editor.select(slot, options.get(i-5));
		else switch (i - 5 - options.size()) {
			case 0 -> onClose();
			case 3 -> {
				if (editor.dirty()) {
					error = "saveFirst";
					return;
				}
				if (!ClientPlayNetworking.canSend(DotSync.OpenChest.TYPE)) {
					error = "unavailable";
					return;
				}
				onClose();
				ClientPlayNetworking.send(new DotSync.OpenChest());
			}
			case 1 -> { editor.reset(); show(slot); }
			case 2 -> {
				if (!editor.canSave()) return;
				try {
					owner.saveEditor(editor);
					if (minecraft.player != null) minecraft.player.sendSystemMessage(Component.literal(tr("saved")));
					onClose();
				} catch (IOException e) {
					error = "savingError";
					org.slf4j.LoggerFactory.getLogger("dotopia/avatar").error("Cannot save appearance", e);
				}
			}
		}
	}

	@Override public void mouseMoved(double x, double y) {
		keyboard = false;
	}

	@Override public boolean mouseClicked(MouseButtonEvent e, boolean twice) {
		if (!e.isLeftMouse() || editor == null) return false;
		keyboard = false;
		EditorLayout layout = layout();
		for (int i = 0; i < CAMERA.length; i++) {
			if (layout.camera(i).contains(e.x(), e.y())) {
				camera(i);
				return true;
			}
		}
		if (layout.stage().contains(e.x(), e.y())) {
			dragging = true;
			return true;
		}
		for (int i = 0; i < buttonCount(); i++) {
			if (layout.button(i).contains(e.x(), e.y())) {
				activate(i);
				return true;
			}
		}
		return false;
	}

	@Override public boolean mouseDragged(MouseButtonEvent e, double dx, double dy) {
		if (dragging) hero.rotate(dx);
		return dragging;
	}

	@Override public boolean mouseReleased(MouseButtonEvent e) {
		dragging = false;
		return true;
	}

	@Override public boolean mouseScrolled(double x, double y, double dx, double dy) {
		if (!layout().stage().contains(x, y)) return false;
		hero.zoom(dy);
		return true;
	}

	@Override public boolean keyPressed(KeyEvent e) {
		if (editor == null) return super.keyPressed(e);
		keyboard = true;
		int step = switch (e.key()) {
			case KEY_TAB -> e.hasShiftDown() ? -1 : 1;
			case KEY_LEFT -> -1;
			case KEY_RIGHT -> 1;
			case KEY_UP -> -layout().columns();
			case KEY_DOWN -> layout().columns();
			default -> 0;
		};
		if (step != 0) focus = Math.floorMod(focus + step, buttonCount());
		else switch (e.key()) {
			case KEY_RETURN, KEY_SPACE -> { if (!e.repeat()) activate(focus); }
			case KEY_R -> camera(2);
			case KEY_MINUS -> camera(1);
			case KEY_EQUALS -> camera(3);
			case KEY_A -> hero.rotate(-10);
			case KEY_D -> hero.rotate(10);
			default -> { return super.keyPressed(e); }
		}
		return true;
	}
}
