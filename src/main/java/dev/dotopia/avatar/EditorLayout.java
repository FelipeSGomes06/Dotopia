package dev.dotopia.avatar;

/** Coordinates in scaled GUI pixels. Shared by drawing, pointer input and focus. */
record EditorLayout(Box panel, Box stage, int tabHeight, int footerHeight, int count) {
	record Box(int x, int y, int w, int h) {
		boolean contains(double px, double py) {
			return px >= x && px < x + w && py >= y && py < y + h;
		}
		int cx() { return x + w / 2; }
		int cy() { return y + h / 2; }
	}

	static EditorLayout fit(int width, int height, int count) {
		int margin = Math.max(5, Math.min(width, height) / 24);
		boolean stacked = width < 300 || height > width;
		int w = stacked ? width - 2 * margin : Math.min(width * 3 / 5, Math.max(192, width * 47 / 100));
		int h = stacked ? height * 53 / 100 : Math.min(height - 2 * margin, w * 11 / 10);
		int x = width - margin - w;
		// Leave room for the first vanilla tutorial toast above the category icons.
		if (!stacked) h = Math.min(h, height - 34 - margin);
		int y = stacked ? height - margin - h : Math.max(34, (height - h) / 2);
		Box stage = new Box(margin, 22, stacked ? w : x - 2 * margin, (stacked ? y : height) - 51);
		return new EditorLayout(new Box(x, y, w, h), stage, Math.clamp(h / 7, 17, 44), Math.clamp(h / 9, 14, 32), count);
	}

	private int cameraStep() { return Math.min(23, (stage.w - 5) / 7); }

	Box camera(int index) {
		int step = cameraStep();
		return new Box(stage.cx() - (7 * step + 5) / 2 + index * step, stage.y + stage.h + 1, step - 1, 16);
	}

	Box chest() {
		Box last = camera(4);
		return new Box(last.x + last.w + 6, last.y, 2 * cameraStep(), last.h);
	}

	int columns() { return count == 4 ? 2 : Math.min(4, count); }

	Box button(int index) {
		if (index == count + 8) return chest();
		int w = panel.w - 12;
		int x = panel.x + 6;
		if (index < 5) return new Box(x + index * w / 5, panel.y + 6, w / 5 - 2, tabHeight);
		int n = index - 5;
		int bottom = panel.y + panel.h - footerHeight - 6;
		if (n >= count) {
			int i = n - count;
			int start = i == 0 ? 0 : i == 1 ? w * 27 / 100 : w * 73 / 100;
			int end = i == 0 ? w * 27 / 100 : i == 1 ? w * 73 / 100 : w;
			return new Box(x + start, bottom, end - start - 2, footerHeight);
		}
		int top = panel.y + tabHeight + 10;
		int rows = Math.ceilDiv(count, columns());
		int available = bottom - top - 4;
		int rowHeight = Math.min(available / rows, w / columns() + 8);
		top += (available - rowHeight * rows) / 2;
		return new Box(x + n % columns() * w / columns(), top + n / columns() * rowHeight,
				w / columns() - 2, rowHeight - 2);
	}
}
