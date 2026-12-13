package dev.dotopia.gameplay.dotium;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.ParticleUtils;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

final class DotOreBlock extends Block {
	private final SoundEvent harvestSound;

	DotOreBlock(Properties properties, SoundEvent harvestSound) {
		super(properties);
		this.harvestSound = harvestSound;
	}

	private static void sparkle(Level level, BlockPos pos, Direction face) {
		if (!level.getBlockState(pos.relative(face)).isSolidRender()) {
			ParticleUtils.spawnParticleOnFace(level, pos, face, ParticleTypes.END_ROD,
					new Vec3(0, 0.012, 0), 0.55);
		}
	}

	@Override
	public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
		sparkle(level, pos, Direction.getRandom(random));
	}

	@Override
	protected void attack(BlockState state, Level level, BlockPos pos, Player player) {
		if (level.isClientSide() && player.hasCorrectToolForDrops(state)) {
			for (Direction face : Direction.values()) sparkle(level, pos, face);
		}
	}

	@Override
	public void playerDestroy(ServerLevel level, ServerPlayer player, BlockPos pos, BlockState state,
			BlockEntity blockEntity, ItemStack tool) {
		super.playerDestroy(level, player, pos, state, blockEntity, tool);
		level.sendParticles(ParticleTypes.END_ROD, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5,
				16, 0.24, 0.24, 0.24, 0.045);
		level.playSound(null, pos, harvestSound, SoundSource.BLOCKS, 0.8F, 1.0F);
	}
}
