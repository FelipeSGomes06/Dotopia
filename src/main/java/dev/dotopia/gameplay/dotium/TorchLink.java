package dev.dotopia.gameplay.dotium;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerBlockEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderGetter;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.WallTorchBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.storage.ValueInput;
import net.minecraft.world.level.storage.ValueOutput;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.CollisionContext;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;

/** One persistent, server-owned edge per torch. Clients only read it. */
public final class TorchLink extends BlockEntity {
	private BlockPos previous;
	private long linkedAt = -1;

	TorchLink(BlockPos pos, BlockState state) {
		super(DotiumContent.torchType, pos, state);
	}

	public BlockPos previous() { return previous; }
	public long linkedAt() { return linkedAt; }
	public Vec3 crystal() { return anchor(worldPosition, getBlockState()); }

	static Vec3 anchor(BlockPos pos, BlockState state) {
		var center = Vec3.atBottomCenterOf(pos);
		if (!state.hasProperty(WallTorchBlock.FACING)) return center.add(0, .6875, 0);
		var facing = state.getValue(WallTorchBlock.FACING);
		return center.add(-.2369 * facing.getStepX(), .8539, -.2369 * facing.getStepZ());
	}

	static void initialize() {
		// A saved child may load before the chunk where its parent was broken.
		var pending = new HashSet<TorchLink>();
		ServerBlockEntityEvents.BLOCK_ENTITY_LOAD.register((entity, server) -> {
			if (!(entity instanceof TorchLink torch)) return;
			if (torch.linkedAt < 0) torch.connect(server, null);
			else if (torch.previous != null) pending.add(torch);
		});
		ServerBlockEntityEvents.BLOCK_ENTITY_UNLOAD.register((entity, server) -> {
			if (entity instanceof TorchLink torch) pending.remove(torch);
		});
		ServerTickEvents.END_LEVEL_TICK.register(server -> {
			if (pending.isEmpty() || server.getGameTime() % 20 != 0) return;
			for (var torch : List.copyOf(pending)) {
				if (torch.level != server) continue;
				var parent = torch.previous;
				if (parent != null && !server.isLoaded(parent)) continue;
				pending.remove(torch);
				if (parent != null && !(server.getBlockEntity(parent) instanceof TorchLink)) {
					torch.connect(server, parent);
				}
			}
		});
	}

	// Search loaded block entities, not every block in a 49-cube. Include the wall anchor offset.
	private static List<TorchLink> nearby(ServerLevel server, BlockPos pos) {
		var result = new ArrayList<TorchLink>();
		int reach = TorchLinks.RANGE + 1;
		for (int x = (pos.getX() - reach) >> 4; x <= (pos.getX() + reach) >> 4; x++) {
			for (int z = (pos.getZ() - reach) >> 4; z <= (pos.getZ() + reach) >> 4; z++) {
				var chunk = server.getChunkSource().getChunkNow(x, z);
				if (chunk == null) continue;
				for (var entity : chunk.getBlockEntities().values()) {
					if (entity instanceof TorchLink torch && !torch.isRemoved()
							&& Math.abs(pos.getY() - torch.worldPosition.getY()) <= reach) result.add(torch);
				}
			}
		}
		return result;
	}

	private TorchLinks.Candidate candidate() {
		return new TorchLinks.Candidate(worldPosition, crystal());
	}

	private void connect(ServerLevel server, BlockPos broken) {
		var source = candidate();
		var choices = nearby(server, worldPosition).stream()
				.filter(t -> !t.worldPosition.equals(broken)).map(TorchLink::candidate).toList();
		previous = TorchLinks.nearest(source, choices, c -> (broken == null || safeParent(server, c.pos()))
				&& server.clip(new ClipContext(source.crystal(), c.crystal(), ClipContext.Block.COLLIDER,
						ClipContext.Fluid.NONE, CollisionContext.empty())).getType() == HitResult.Type.MISS);
		linkedAt = server.getGameTime();
		setChanged();
		server.sendBlockUpdated(worldPosition, getBlockState(), getBlockState(), Block.UPDATE_CLIENTS);
	}

	// Reconnecting to a descendant would create a cycle. Never load a distant chunk to prove ancestry.
	private boolean safeParent(ServerLevel server, BlockPos pos) {
		var seen = new HashSet<BlockPos>();
		while (pos != null) {
			if (pos.equals(worldPosition) || !seen.add(pos) || !server.isLoaded(pos)) return false;
			if (!(server.getBlockEntity(pos) instanceof TorchLink torch)) return false;
			pos = torch.previous;
		}
		return true;
	}

	@Override
	public void preRemoveSideEffects(BlockPos pos, BlockState state) {
		super.preRemoveSideEffects(pos, state);
		if (!(level instanceof ServerLevel server)) return;
		var children = nearby(server, worldPosition).stream().filter(t -> worldPosition.equals(t.previous))
				.sorted(Comparator.comparing(TorchLink::getBlockPos)).toList();
		for (var child : children) child.previous = null;
		for (var child : children) child.connect(server, worldPosition);
	}

	@Override
	protected void saveAdditional(ValueOutput output) {
		super.saveAdditional(output);
		if (previous != null) output.putLong("previous", previous.asLong());
		output.putLong("linked_at", linkedAt);
	}

	@Override
	protected void loadAdditional(ValueInput input) {
		super.loadAdditional(input);
		previous = input.getLong("previous").map(BlockPos::of).orElse(null);
		linkedAt = input.getLongOr("linked_at", -1);
	}

	@Override
	public CompoundTag getUpdateTag(HolderGetter.Provider registries) {
		return saveCustomOnly(registries);
	}

	@Override
	public ClientboundBlockEntityDataPacket getUpdatePacket() {
		return ClientboundBlockEntityDataPacket.create(this);
	}
}
