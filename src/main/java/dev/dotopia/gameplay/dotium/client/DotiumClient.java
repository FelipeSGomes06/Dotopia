package dev.dotopia.gameplay.dotium.client;

import net.fabricmc.api.ClientModInitializer;

/** Client entrypoint for the Dotium items: held-item models, lantern light and particles. Rendering only. */
public final class DotiumClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		DotiumInHand.initialize();
		LanternModel.initialize();
		LanternLight.initialize();
		TorchBeam.initialize();
		DotiumParticles.register();
		RevivalCircle.initialize();
	}
}
