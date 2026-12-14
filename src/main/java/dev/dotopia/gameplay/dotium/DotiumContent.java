package dev.dotopia.gameplay.dotium;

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
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.material.MapColor;

/** Registers the Dotium block, items, sounds, recipes' results and ore generation. Common code. */
public final class DotiumContent {
	// Keep the existing block key so placed ore and stored stacks survive the rename.
	public static final Identifier ORE = Identifier.fromNamespaceAndPath("dotopia", "dot_ore");
	public static final Identifier RAW = Identifier.fromNamespaceAndPath("dotopia", "raw_dotium");
	public static final Identifier INGOT = Identifier.fromNamespaceAndPath("dotopia", "dotium_ingot");
	public static final Identifier TOTEM = Identifier.fromNamespaceAndPath("dotopia", "dotium_totem");

	private DotiumContent() {}

	public static void register() {
		Identifier id = ORE;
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

		Item raw = registerMaterial(RAW);
		Item ingot = registerMaterial(INGOT);
		DotiumSword.register();
		DotiumLantern.register();
		var totemKey = ResourceKey.create(Registries.ITEM, TOTEM);
		var totem = Registry.register(BuiltInRegistries.ITEM, totemKey,
				new Item(new Item.Properties().setId(totemKey).stacksTo(1).rarity(Rarity.EPIC)));
		DotHunger.register(item, raw, totem);
		DotUpgrade.register(ingot);
		DotDefense.register();
		CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.COMBAT)
				.register(output -> output.insertAfter(Items.TOTEM_OF_UNDYING, totem));
		CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.INGREDIENTS).register(output -> {
			output.insertAfter(Items.RAW_GOLD, raw);
			output.insertAfter(Items.GOLD_INGOT, ingot);
		});

		BiomeModifications.addFeature(BiomeSelectors.foundInOverworld(),
				GenerationStep.Decoration.UNDERGROUND_ORES, ResourceKey.create(Registries.PLACED_FEATURE, id));
	}

	private static Item registerMaterial(Identifier id) {
		var key = ResourceKey.create(Registries.ITEM, id);
		return Registry.register(BuiltInRegistries.ITEM, key, new Item(new Item.Properties().setId(key)));
	}

	private static SoundEvent registerOreSound(String action) {
		Identifier id = Identifier.fromNamespaceAndPath("dotopia", "block.dot_ore." + action);
		return Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
	}
}
