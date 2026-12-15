package dev.dotopia.gameplay.dotium;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.TorchBlock;
import net.minecraft.world.level.block.WallTorchBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import java.util.Map;

final class DotiumTorch extends TorchBlock implements EntityBlock {
	private static final VoxelShape POST = box(6, 0, 6, 10, 14.5, 10);

	DotiumTorch(Properties properties) {
		super(ParticleTypes.END_ROD, properties);
	}

	@Override
	public TorchLink newBlockEntity(BlockPos pos, BlockState state) {
		return new TorchLink(pos, state);
	}

	@Override
	protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
		return POST;
	}

	@Override
	public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
		spark(state, level, pos, random);
	}

	private static void spark(BlockState state, Level level, BlockPos pos, RandomSource random) {
		if (random.nextInt(4) != 0) return;
		var point = TorchLink.anchor(pos, state);
		level.addParticle(ParticleTypes.END_ROD, point.x, point.y + .12, point.z, 0, .018, 0);
	}

	static final class Wall extends WallTorchBlock implements EntityBlock {
		// North faces away from the support at z=16. Follow the tilted post in three steps.
		private static final Map<Direction, VoxelShape> OUTLINES = Shapes.rotateHorizontal(Shapes.or(
				box(6, 3.5, 12, 10, 8, 16), box(6, 8, 10, 10, 12, 14.5),
				box(6, 12, 8.5, 10, 17, 14)));

		Wall(Properties properties) {
			super(ParticleTypes.END_ROD, properties);
		}

		@Override
		public TorchLink newBlockEntity(BlockPos pos, BlockState state) {
			return new TorchLink(pos, state);
		}

		@Override
		protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
			return OUTLINES.get(state.getValue(FACING));
		}

		@Override
		public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
			spark(state, level, pos, random);
		}
	}
}
