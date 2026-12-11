package dev.dotopia;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.biome.v1.BiomeModifications;
import net.fabricmc.fabric.api.biome.v1.BiomeSelectors;
import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.material.MapColor;

public final class Dotopia implements ModInitializer {
	@Override
	public void onInitialize() {
		Identifier id = Identifier.fromNamespaceAndPath("dotopia", "dot_ore");
		registerOreSound("hit");
		registerOreSound("break");
		SoundEvent harvest = registerOreSound("harvest");
		var blockKey = ResourceKey.create(Registries.BLOCK, id);
		var ore = Registry.register(BuiltInRegistries.BLOCK, blockKey, new DotOreBlock(
				BlockBehaviour.Properties.of().setId(blockKey).mapColor(MapColor.QUARTZ)
						.strength(3.0F, 3.0F).requiresCorrectToolForDrops()
						.sound(ResourceKey.create(Registries.BLOCK_SOUND_SET, id))
						.lightLevel(state -> 9), harvest));

		var itemKey = ResourceKey.create(Registries.ITEM, id);
		var item = Registry.register(BuiltInRegistries.ITEM, itemKey, new BlockItem(ore,
				new Item.Properties().setId(itemKey).useBlockDescriptionPrefix()));
		CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.NATURAL_BLOCKS)
				.register(output -> output.insertAfter(Items.DEEPSLATE_DIAMOND_ORE, item));

		BiomeModifications.addFeature(BiomeSelectors.foundInOverworld(),
				GenerationStep.Decoration.UNDERGROUND_ORES, ResourceKey.create(Registries.PLACED_FEATURE, id));
	}

	private static SoundEvent registerOreSound(String action) {
		Identifier id = Identifier.fromNamespaceAndPath("dotopia", "block.dot_ore." + action);
		return Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
	}
}
