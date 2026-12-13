package dev.dotopia.avatar;

/**
 * When the avatar may be drawn. Pure state, driven by the client thread; read by the render thread.
 * The avatar is shown only while the player is in a supported (single-player) world, the subsystem is
 * enabled and the model has loaded. A failed load disables drawing until the next game start.
 */
final class AvatarLifecycle {
	enum ModelState { NOT_LOADED, LOADING, LOADED, FAILED }

	private final boolean enabled;
	private volatile boolean inWorld;
	private volatile ModelState model = ModelState.NOT_LOADED;
	/** Incremented on every world entry so follow state from a previous session is never reused. */
	private volatile int worldEntry;

	AvatarLifecycle(boolean enabled) {
		this.enabled = enabled;
	}

	/** Also covers session replacement: a new entry while already in a world starts afresh. */
	void worldEntered() {
		inWorld = true;
		worldEntry++;
	}

	void worldLeft() {
		inWorld = false;
	}

	boolean shouldStartLoading() {
		return enabled && inWorld && model == ModelState.NOT_LOADED;
	}

	void loadStarted() {
		if (model == ModelState.NOT_LOADED) model = ModelState.LOADING;
	}

	void loadSucceeded() {
		model = ModelState.LOADED;
	}

	void loadFailed() {
		model = ModelState.FAILED;
	}

	/** Rendering errors stop drawing for the rest of the run; the Companion Core is unaffected. */
	void renderFailed() {
		model = ModelState.FAILED;
	}

	boolean shouldRender() {
		return enabled && inWorld && model == ModelState.LOADED;
	}

	boolean enabled() {
		return enabled;
	}

	boolean inWorld() {
		return inWorld;
	}

	ModelState modelState() {
		return model;
	}

	int worldEntry() {
		return worldEntry;
	}
}
