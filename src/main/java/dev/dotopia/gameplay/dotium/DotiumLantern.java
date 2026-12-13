package dev.dotopia.gameplay.dotium;

import java.util.ArrayList;
import java.util.List;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.Level;

public final class DotiumLantern extends Item {
	public static final Identifier ID = Identifier.fromNamespaceAndPath("dotopia", "dotium_lantern");

	private DotiumLantern(Properties properties) {
		super(properties);
	}

	static void register() {
		var key = ResourceKey.create(Registries.ITEM, ID);
		var lore = new ItemLore(List.of(Component.translatable("dotopia.lantern.use")));
		var item = Registry.register(BuiltInRegistries.ITEM, key, new DotiumLantern(
				new Properties().setId(key).stacksTo(1).component(DataComponents.LORE, lore)));
		CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.TOOLS_AND_UTILITIES)
				.register(output -> output.accept(item));
	}

	// The first flag means shutter closed. Fresh stacks start with the shutter open.
	public static boolean lit(ItemStack stack) {
		return stack.getItem() instanceof DotiumLantern && !Boolean.TRUE.equals(
				stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY).getBoolean(0));
	}

	@Override
	public InteractionResult use(Level world, Player player, InteractionHand hand) {
		if (!world.isClientSide()) {
			var stack = player.getItemInHand(hand);
			boolean closing = lit(stack);
			var data = stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY);
			var flags = new ArrayList<>(data.flags());
			if (flags.isEmpty()) flags.add(closing);
			else flags.set(0, closing);
			stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(data.floats(), flags, data.strings(), data.colors()));
			world.playSound(null, player.blockPosition(), SoundEvents.LEVER_CLICK, SoundSource.PLAYERS,
					.38F, closing ? .72F : 1.2F);
		}
		return InteractionResult.SUCCESS;
	}
}
