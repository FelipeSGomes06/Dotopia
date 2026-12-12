package dev.dotopia.avatar;

import dev.dotopia.avatar.EditorLayout.Box;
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
	private static final String[] ACTIONS = {"cancel", "reset", "save"};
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
	private long tabTime;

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
		slot = next;
		options = editor.catalog().options(slot);
		gallery.clear();
		cameras.clear();
		tabTime = System.nanoTime();
		editor.gallery(slot, gallery::put);
	}

	@Override public void removed() {
		disposed = true;
		if (editor != null) editor.close();
		gallery.clear();
		cameras.clear();
	}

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
		int shadow = Math.min(stage.w(), stage.h()) / 4;
		for (int i = 0; i < 5; i++) {
			int half = shadow * (6 - i) / 6;
			int h = Math.max(1, shadow / 9 - i);
			round(g, new Box(stage.cx()-half, stage.cy()+shadow*8/5-h, half*2, 2*h), h, 0x2017090b);
		}
		hero.extract(g, editor.preview(), stage.x(), stage.y(), stage.w(), stage.h(), 0.68f);
		String status = error != null ? error : editor.error() != null ? "error" : editor.loading() ? "loading" : "rotate";
		Box hint = new Box(stage.cx() - Math.min(60, stage.w()/2), stage.y()+stage.h()+1, Math.min(120, stage.w()), 15);
		round(g, hint, 7, 0xcc211f1e);
		label(g, hint, tr(status), IVORY);
		for (int i = 0; i < options.size() + 8; i++) drawButton(g, layout.button(i), i);
	}

	private void drawButton(GuiGraphicsExtractor g, Box b, int i) {
		boolean hover = b.contains(g.mouseX(), g.mouseY());
		boolean focused = keyboard && focus == i;
		int n = i - 5;
		boolean option = n >= 0 && n < options.size();
		String id = i < 5 ? TABS[i].name().toLowerCase(Locale.ROOT) :
				option ? options.get(n) : ACTIONS[n - options.size()];
		boolean selected = option && editor.catalog().select(editor.draft(), slot, id).equals(editor.draft());
		boolean primary = i == slot.ordinal() || i == options.size() + 7 && editor.preview() != null;
		if (focused || selected) round(g, b, 6, focused ? IVORY : MINT);
		Box inner = new Box(b.x()+1, b.y()+1, b.w()-2, b.h()-2);
		if (primary || hover || !option || selected || focused)
			round(g, inner, 5, primary ? MINT : hover ? 0xff534c47 : 0xff36312f);
		if (!option) {
			int ink = primary ? INK : IVORY;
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
				int offset = (int) (5 * Math.exp(-(System.nanoTime() - tabTime) / 85000000.0));
				cameras.computeIfAbsent(id, k -> new AvatarPreview()).extract(g, model,
						inner.x(), inner.y()+offset, inner.w(), inner.h()-offset, 0.60f);
			}
		}
		if (selected) {
			Box check = new Box(b.x()+b.w()-12, b.y()+b.h()-12, 11, 11);
			round(g, check, 5, MINT);
			label(g, check, "\u2713", INK);
		}
		if (keyboard ? focused : hover && option)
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
			{60,66,129,129,231,231,231,102}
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

	private void activate(int i) {
		error = null;
		focus = i;
		if (i < 5) show(TABS[i]);
		else if (i < 5 + options.size()) editor.select(slot, options.get(i-5));
		else switch (i - 5 - options.size()) {
			case 0 -> onClose();
			case 1 -> { editor.reset(); show(slot); }
			case 2 -> {
				if (editor.preview() == null) return;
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

	@Override public boolean mouseClicked(MouseButtonEvent e, boolean twice) {
		if (!e.isLeftMouse() || editor == null) return false;
		keyboard = false;
		EditorLayout layout = layout();
		if (layout.stage().contains(e.x(), e.y())) {
			dragging = true;
			return true;
		}
		for (int i = 0; i < options.size()+8; i++) {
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
		if (step != 0) focus = Math.floorMod(focus + step, options.size()+8);
		else switch (e.key()) {
			case KEY_RETURN, KEY_SPACE -> { if (!e.repeat()) activate(focus); }
			case KEY_A -> hero.rotate(-10);
			case KEY_D -> hero.rotate(10);
			default -> { return super.keyPressed(e); }
		}
		return true;
	}
}
