package dev.dotopia.mixin;

import dev.dotopia.gameplay.dotium.client.DotiumParticles;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.protocol.game.ClientboundTakeItemEntityPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ClientPacketListener.class)
abstract class SwordPickupMixin {
	@Shadow private ClientLevel level;

	// On the client thread, before vanilla shrinks the stack and removes the drop.
	@Inject(method = "handleTakeItemEntity", at = @At(value = "NEW", target = "net/minecraft/client/particle/ItemPickupParticle"))
	private void dotopia$pickup(ClientboundTakeItemEntityPacket packet, CallbackInfo ci) {
		DotiumParticles.pickup(level.getEntity(packet.itemId()), level.getEntity(packet.playerId()));
	}
}
