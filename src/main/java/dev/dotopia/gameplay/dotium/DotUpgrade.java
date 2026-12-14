package dev.dotopia.gameplay.dotium;

import dev.dotopia.network.DotLevel;
import dev.dotopia.network.DotSync;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;

/** The server charges the held stack once per upgrade. Ordinary use and block placement stay vanilla. */
final class DotUpgrade {
	private DotUpgrade() {}

	static void register(Item ingot) {
		UseItemCallback.EVENT.register((player, world, hand) -> {
			var stack = player.getItemInHand(hand);
			if (!player.isShiftKeyDown() || player.isSpectator() || !player.isAlive()
					|| !(stack.is(ingot) || stack.is(Items.WITHER_SKELETON_SKULL))) return InteractionResult.PASS;
			if (player instanceof ServerPlayer owner && !owner.getCooldowns().isOnCooldown(stack)
					&& owner.containerMenu == owner.inventoryMenu) {
				DotLevel level = DotSync.level(owner);
				Item payment = level == DotLevel.FOUR ? Items.WITHER_SKELETON_SKULL : ingot;
				if (!DotSync.vitals(owner).alive()) {
					owner.sendOverlayMessage(Component.translatable("dotopia.life.dead"));
				} else if (level == DotLevel.FIVE) {
					owner.sendOverlayMessage(Component.translatable("dotopia.level.max"));
				} else if (!stack.is(payment) || stack.getCount() < level.cost) {
					owner.sendOverlayMessage(Component.translatable("dotopia.level.need", level.cost, payment.getDefaultInstance().getHoverName()));
				} else {
					owner.getCooldowns().addCooldown(stack, 20);
					stack.shrink(level.cost);
					DotSync.upgrade(owner);
					owner.sendOverlayMessage(Component.translatable("dotopia.level.up", level.next().number()));
				}
			}
			return InteractionResult.SUCCESS;
		});
	}
}
