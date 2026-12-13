package dev.dotopia.gameplay.dotium;

import java.util.ArrayList;
import java.util.List;
import java.util.WeakHashMap;

import net.fabricmc.fabric.api.creativetab.v1.CreativeModeTabEvents;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.minecraft.core.Registry;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.core.component.DataComponents;
import net.fabricmc.fabric.api.particle.v1.FabricParticleTypes;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.ToolMaterial;
import net.minecraft.world.item.component.CustomModelData;
import net.minecraft.world.level.Level;

public final class DotiumSword extends Item {
	public static final SimpleParticleType WAVE = particle("wave");
	public static final SimpleParticleType SHARD = particle("shard");
	public static final SimpleParticleType GLINT = particle("glint");
	private static final SoundEvent CHARGE = sound("charge");
	private static final SoundEvent PULSE = sound("pulse");

	private static SimpleParticleType particle(String name) {
		return Registry.register(BuiltInRegistries.PARTICLE_TYPE,
				Identifier.fromNamespaceAndPath("dotopia", "dotium_" + name), FabricParticleTypes.simple());
	}

	private static SoundEvent sound(String name) {
		var id = Identifier.fromNamespaceAndPath("dotopia", "item.dotium." + name);
		return Registry.register(BuiltInRegistries.SOUND_EVENT, id, SoundEvent.createVariableRangeEvent(id));
	}

	private record Strike(int target, int tick) {}
	private final WeakHashMap<Player, Strike> pending = new WeakHashMap<>();

	private DotiumSword(Properties properties) {
		super(properties);
	}

	static void register() {
		var key = ResourceKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("dotopia", "dotium_sword"));
		var iron = ToolMaterial.IRON;
		var material = new ToolMaterial(iron.incorrectBlocksForDrops(), iron.durability(), iron.speed(),
				iron.attackDamageBonus(), iron.enchantmentValue(),
				TagKey.create(Registries.ITEM, Identifier.fromNamespaceAndPath("dotopia", "dotium_tool_materials")));
		var lore = new ItemLore(List.of(
				Component.translatable("dotopia.pulse.title"),
				Component.translatable("dotopia.pulse.charge"),
				Component.translatable("dotopia.pulse.use"),
				Component.translatable("dotopia.pulse.effect")));
		var properties = new Properties().setId(key).sword(material, 3, -2.4F).component(DataComponents.LORE, lore);
		var sword = Registry.register(BuiltInRegistries.ITEM, key, new DotiumSword(properties));
		CreativeModeTabEvents.modifyOutputEvent(CreativeModeTabs.COMBAT)
				.register(output -> output.insertAfter(Items.IRON_SWORD, sword));

		// Player.attack resets the strength ticker before it confirms a hit.
		AttackEntityCallback.EVENT.register((player, level, hand, target, hit) -> {
			if (level instanceof ServerLevel) {
				sword.pending.remove(player);
				if (target instanceof Mob && player.getMainHandItem().is(sword)
						&& player.getAttackStrengthScale(0.5F) > 0.9F) {
					sword.pending.put(player, new Strike(target.getId(), player.tickCount));
				}
			}
			return InteractionResult.PASS;
		});
	}

	public static int charge(ItemStack stack) {
		Float value = stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY).getFloat(0);
		return value == null ? 0 : Math.clamp(value.intValue(), 0, 3);
	}

	private static void setCharge(ItemStack stack, int charge) {
		var data = stack.getOrDefault(DataComponents.CUSTOM_MODEL_DATA, CustomModelData.EMPTY);
		var floats = new ArrayList<>(data.floats());
		if (floats.isEmpty()) floats.add(0F);
		floats.set(0, (float) charge);
		stack.set(DataComponents.CUSTOM_MODEL_DATA, new CustomModelData(floats, data.flags(), data.strings(), data.colors()));
	}

	@Override
	public void hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
		super.hurtEnemy(stack, target, attacker);
		if (!(attacker instanceof Player player) || !(player.level() instanceof ServerLevel level)) return;
		Strike strike = pending.remove(player);
		if (strike == null || strike.target != target.getId() || strike.tick != player.tickCount) return;
		int next = charge(stack) + 1;
		if (next > 3) return;
		setCharge(stack, next);
		level.playSound(null, player.blockPosition(), CHARGE,
				SoundSource.PLAYERS, 0.8F, next == 1 ? 0.8F : next == 2 ? 1F : 1.2F);
		level.sendParticles(GLINT, target.getX(), target.getY() + 1,
				target.getZ(), 3 * next, 0.22, 0.18, 0.22, 0.075);
	}

	@Override
	public InteractionResult use(Level world, Player player, InteractionHand hand) {
		ItemStack stack = player.getItemInHand(hand);
		if (!player.isShiftKeyDown() || charge(stack) != 3 || player.getCooldowns().isOnCooldown(stack))
			return InteractionResult.PASS;
		if (world instanceof ServerLevel level) {
			setCharge(stack, 0);
			player.getCooldowns().addCooldown(stack, 200);
			for (Mob mob : level.getEntitiesOfClass(Mob.class, player.getBoundingBox().inflate(3),
					m -> m.isAlive() && m.distanceToSqr(player) <= 9)) {
				double x = mob.getX() - player.getX(), z = mob.getZ() - player.getZ();
				double distance = Math.hypot(x, z);
				double dx = distance < 1e-6 ? 1 : x / distance;
				double dz = distance < 1e-6 ? 0 : z / distance;
				mob.push(0.95 * dx, 0.18, 0.95 * dz);
				// A zero count carries the exact outward vector to the client.
				level.sendParticles(SHARD, mob.getX(), mob.getY() + mob.getBbHeight() * 0.45,
						mob.getZ(), 0, dx, 0, dz, 1);
			}
			level.playSound(null, player.blockPosition(), PULSE, SoundSource.PLAYERS, 1, 1);
			level.sendParticles(WAVE, player.getX(), player.getY() + 0.16, player.getZ(), 1, 0, 0, 0, 0);
		}
		return InteractionResult.SUCCESS;
	}
}
