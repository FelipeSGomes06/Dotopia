package dev.dotopia.network;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Container;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.SimpleMenuProvider;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.inventory.ChestMenu;
import net.minecraft.world.inventory.MenuType;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.BundleItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.block.ShulkerBoxBlock;

/** Server-thread inventory. The vanilla menu and world actions always use the same stacks. */
public final class DotChest {
	static final Codec<DotChest> CODEC = ItemContainerContents.CODEC.validate(data ->
			data.size() <= DotLevel.FIVE.slots() && data.nonEmptyItemCopyStream().allMatch(DotChest::allowed)
					? DataResult.success(data) : DataResult.error(() -> "Invalid Dot chest"))
			.xmap(data -> {
				var chest = new DotChest();
				data.copyInto(chest.storage.getItems());
				return chest;
			}, chest -> ItemContainerContents.fromItems(chest.storage.getItems()));

	// Locked rows survive starvation. Neither drops nor player clicks can fill them.
	private final SimpleContainer storage = new SimpleContainer(DotLevel.FIVE.slots()) {
		@Override public boolean canPlaceItem(int slot, ItemStack stack) { return allowed(stack); }
		@Override public void setItem(int slot, ItemStack stack) {
			if (allowed(stack)) super.setItem(slot, stack);
		}
	};

	DotChest() {}

	static boolean allowed(ItemStack stack) {
		return !(stack.getItem() instanceof BundleItem)
				&& !(stack.getItem() instanceof BlockItem item && item.getBlock() instanceof ShulkerBoxBlock);
	}

	public ItemStack item(int slot) { return storage.getItem(slot).copy(); }

	/** Charge only when the placement succeeds, including when the menu is open. */
	public boolean place(DotLevel level, Item item, Runnable place) {
		for (int i = 0; i < level.slots(); i++) {
			ItemStack stack = storage.getItem(i);
			if (stack.isEmpty() || !stack.is(item)) continue;
			place.run();
			storage.removeItem(i, 1);
			return true;
		}
		return false;
	}

	public ItemStack deposit(DotLevel level, ItemStack drop) {
		return allowed(drop) ? insert(storage, level.slots(), drop.copy()) : drop;
	}

	// Inventory.add discards excess in creative. Always preserve the remainder, in every game mode.
	private static ItemStack insert(Container target, int limit, ItemStack stack) {
		for (int pass = 0; pass < 2 && !stack.isEmpty(); pass++) {
			for (int i = 0; i < limit && !stack.isEmpty(); i++) {
				ItemStack current = target.getItem(i);
				if (pass == 0 ? current.isEmpty() || !ItemStack.isSameItemSameComponents(current, stack)
						: !current.isEmpty()) continue;
				int count = Math.min(stack.getCount(), target.getMaxStackSize(stack) - current.getCount());
				if (count <= 0) continue;
				target.setItem(i, stack.copyWithCount(current.getCount() + count));
				stack.shrink(count);
			}
		}
		return stack;
	}

	int returnExcess(DotLevel level, Container inventory) {
		int pending = 0;
		for (int i = level.slots(); i < storage.getContainerSize(); i++) {
			ItemStack surplus = storage.getItem(i);
			if (surplus.isEmpty()) continue;
			if (!insert(inventory, Math.min(Inventory.INVENTORY_SIZE, inventory.getContainerSize()), surplus).isEmpty())
				pending++;
		}
		return pending;
	}

	void recover(ServerPlayer owner) {
		int pending = returnExcess(DotSync.level(owner), owner.getInventory());
		if (pending > 0) owner.sendOverlayMessage(Component.translatable("dotopia.chest.pending", pending));
	}

	static void open(ServerPlayer owner) {
		if (!owner.isAlive() || owner.isSpectator() || owner.containerMenu != owner.inventoryMenu) return;
		if (!DotSync.vitals(owner).alive()) {
			owner.sendOverlayMessage(Component.translatable("dotopia.chest.locked"));
			return;
		}
		var chest = DotSync.chest(owner);
		chest.recover(owner);
		DotLevel level = DotSync.level(owner);
		owner.openMenu(new SimpleMenuProvider((id, inventory, player) -> new Menu(id, inventory, chest.storage, level),
				Component.translatable("dotopia.chest.title", level.number())));
	}

	static final class Menu extends ChestMenu {
		private final Player owner;
		private final DotLevel level;

		Menu(int id, Inventory inventory, Container storage, DotLevel level) {
			super(switch (level) {
				case ONE -> MenuType.GENERIC_9x1;
				case TWO -> MenuType.GENERIC_9x2;
				case THREE -> MenuType.GENERIC_9x3;
				case FOUR -> MenuType.GENERIC_9x4;
				case FIVE -> MenuType.GENERIC_9x6;
			}, id, inventory, storage, level.rows);
			this.owner = inventory.player;
			this.level = level;
		}

		// Vanilla Slot.mayPlace always returns true, even for a restricted container.
		@Override protected Slot addSlot(Slot slot) {
			if (slot.container instanceof Inventory) return super.addSlot(slot);
			return super.addSlot(new Slot(slot.container, slot.getContainerSlot(), slot.x, slot.y, slot.getSection()) {
				@Override public boolean mayPlace(ItemStack stack) { return allowed(stack); }
				@Override public boolean mayPickup(Player player) { return Menu.this.stillValid(player); }
			});
		}

		@Override public boolean stillValid(Player player) {
			return player == owner && player.isAlive() && !player.isSpectator()
					&& DotSync.vitals(player).alive() && DotSync.level(player) == level;
		}

		@Override public ItemStack quickMoveStack(Player player, int index) {
			if (!stillValid(player) || index >= level.slots() && !allowed(getSlot(index).getItem()))
				return ItemStack.EMPTY;
			return super.quickMoveStack(player, index);
		}
	}
}
