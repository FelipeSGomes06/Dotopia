package dev.dotopia;

import dev.dotopia.gameplay.dotium.DotiumContent;
import dev.dotopia.network.DotSync;
import net.fabricmc.api.ModInitializer;

/** Common entrypoint ({@code main}): gameplay content and the multiplayer channel. Client parts have their own entrypoints. */
public final class Dotopia implements ModInitializer {
	@Override
	public void onInitialize() {
		DotiumContent.register();
		DotSync.register();
	}
}
