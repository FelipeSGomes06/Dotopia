package dev.dotopia.network;

import com.mojang.serialization.JsonOps;
import net.minecraft.SharedConstants;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.*;

class DotChestTest {
	@BeforeAll static void bootstrap() {
		SharedConstants.tryDetectVersion();
		Bootstrap.bootStrap();
		var lookup = net.minecraft.data.registries.VanillaRegistries.createWorldLookup();
		BuiltInRegistries.DATA_COMPONENT_INITIALIZERS.build(lookup).forEach(pending -> pending.apply());
	}

	@Test void levelsAreBoundedAndCumulative() {
		int[] radius = {8, 16, 32, 64, 0}, slots = {9, 18, 27, 36, 54}, costs = {4, 8, 16, 1, 0};
		for (DotLevel level : DotLevel.values()) {
			int i = level.ordinal();
			assertEquals(slots[i], level.slots());
			assertEquals(costs[i], level.cost);
			assertEquals(radius[i], level.radius);
			assertTrue(level.inRange(radius[i] * radius[i]));
			assertEquals(i == 4, level.inRange(radius[i] * radius[i] + 0.01));
			assertEquals(level, DotLevel.CODEC.parse(JsonOps.INSTANCE, JsonOps.INSTANCE.createInt(i+1)).getOrThrow());
		}
		assertTrue(DotLevel.FIVE.inRange(1e15));
		for (int invalid : new int[]{0, 6})
			assertTrue(DotLevel.CODEC.parse(JsonOps.INSTANCE, JsonOps.INSTANCE.createInt(invalid)).isError());
	}

	@Test void allShulkersAndBundlesAreRefused() {
		var chest = new DotChest();
		var items = new java.util.ArrayList<>(Items.DYED_SHULKER_BOX.asList());
		items.addAll(Items.DYED_BUNDLE.asList());
		items.add(Items.BUNDLE);
		items.add(Items.SHULKER_BOX);
		assertEquals(34, items.size());
		for (var item : items) {
			assertTrue(chest.deposit(DotLevel.FIVE, new ItemStack(item)).is(item));
			assertTrue(chest.item(0).isEmpty());
		}
	}

	@Test void failedPlacementNeverChargesAndOverflowIsExact() {
		var chest = new DotChest();
		assertFalse(chest.place(DotLevel.TWO, Items.DIRT, () -> fail("Missing item")));
		for (int i = 0; i < 18; i++)
			assertTrue(chest.deposit(DotLevel.TWO, new ItemStack(Items.DIRT, 64)).isEmpty());
		assertTrue(chest.place(DotLevel.TWO, Items.DIRT, () -> {}));
		assertThrows(IllegalStateException.class, () -> chest.place(DotLevel.TWO, Items.DIRT,
				() -> { throw new IllegalStateException(); }));
		assertEquals(63, chest.item(0).getCount());
		assertEquals(6, chest.deposit(DotLevel.TWO, new ItemStack(Items.DIRT, 7)).getCount());
		assertEquals(64, chest.item(0).getCount());
		assertTrue(chest.item(18).isEmpty());
	}

	@Test void codecRejectsOversizedAndForbiddenContents() {
		var ops = RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY)
				.createSerializationContext(JsonOps.INSTANCE);
		var invalid = new SimpleContainer(55);
		for (var item : new net.minecraft.world.item.Item[]{Items.BUNDLE, Items.SHULKER_BOX, Items.DIRT}) {
			invalid.clearContent();
			invalid.setItem(item == Items.DIRT ? 54 : 0, new ItemStack(item));
			var data = net.minecraft.world.item.component.ItemContainerContents.fromItems(invalid.getItems());
			var saved = net.minecraft.world.item.component.ItemContainerContents.CODEC.encodeStart(ops, data).getOrThrow();
			assertTrue(DotChest.CODEC.parse(ops, saved).isError());
		}
	}

	@Test void codecKeepsLockedSlotsUntilInventoryHasRoom() {
		var ops = RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY)
				.createSerializationContext(JsonOps.INSTANCE);
		var chest = new DotChest();
		for (int i = 0; i < 9; i++) chest.deposit(DotLevel.FIVE, new ItemStack(Items.STONE, 64));
		chest.deposit(DotLevel.FIVE, new ItemStack(Items.DIAMOND, 4));
		var saved = DotChest.CODEC.encodeStart(ops, chest).getOrThrow();
		var restored = DotChest.CODEC.parse(ops, saved).getOrThrow();
		assertFalse(restored.place(DotLevel.ONE, Items.DIAMOND, () -> fail("Locked slot")));
		var bag = new SimpleContainer(1);
		bag.setItem(0, new ItemStack(Items.DIAMOND, 62));
		assertEquals(1, restored.returnExcess(DotLevel.ONE, bag));
		assertEquals(64, bag.getItem(0).getCount());
		assertEquals(2, restored.item(9).getCount());
		bag.clearContent();
		assertEquals(0, restored.returnExcess(DotLevel.ONE, bag));
		assertEquals(2, bag.getItem(0).getCount());
		assertTrue(restored.item(9).isEmpty());
		assertEquals(64, restored.item(8).getCount());
	}
}
