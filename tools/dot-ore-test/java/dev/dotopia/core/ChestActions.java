package dev.dotopia.core;

import com.google.gson.JsonObject;
import dev.dotopia.network.DotLevel;
import dev.dotopia.network.DotSync;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.AABB;

import java.util.UUID;

/** Only packaged by the opt-in client test. Exercises the normal queue and result events. */
public final class ChestActions {
	public static void check(ClientGameTestContext context, DotLevel level, BlockPos pos) {
		var result = execute(context, new Action.Inspect(1), null);
		if (result.get("level").getAsInt() != level.number() || result.get("max_radius").getAsInt() != level.radius
				|| result.getAsJsonObject("chest").get("capacity").getAsInt() != level.slots())
			throw new AssertionError(result);
		var place = new Action.PlaceBlock(pos.getX(), pos.getY(), pos.getZ(), "minecraft:oak_planks");
		var remove = new Action.BreakBlock(pos.getX(), pos.getY(), pos.getZ());
		if (level == DotLevel.ONE) {
			execute(context, place, "level_too_low");
			execute(context, remove, "level_too_low");
			execute(context, new Action.Move(pos.getX()+100, pos.getY(), pos.getZ()), "out_of_range");
		} else if (level == DotLevel.TWO) {
			execute(context, new Action.PlaceBlock(pos.getX(), pos.getY(), pos.getZ(), "minecraft:dirt"), "missing_item");
			execute(context, place, null);
			var items = execute(context, new Action.Inspect(0), null).getAsJsonObject("chest").getAsJsonArray("items");
			if (items.get(0).getAsJsonObject().get("count").getAsInt() != 31) throw new AssertionError(items);
			execute(context, remove, null);
		} else if (level == DotLevel.FIVE) {
			execute(context, new Action.Move(20_000_000, pos.getY(), 20_000_000), "chunk_not_loaded");
		}
	}

	public static void prepare(ServerPlayer player, BlockPos pos, boolean full) {
		player.level().setBlockAndUpdate(pos, (full ? Blocks.DIRT : Blocks.STONE).defaultBlockState());
		if (full) {
			var chest = DotSync.chest(player);
			for (int i = 1; i < DotLevel.TWO.slots(); i++) chest.deposit(DotLevel.TWO, new ItemStack(Items.DIRT, 64));
		}
	}

	public static void harvest(ClientGameTestContext context, BlockPos pos) {
		execute(context, new Action.BreakBlock(pos.getX(), pos.getY(), pos.getZ()), null);
	}

	public static void verify(ServerPlayer player, BlockPos pos, boolean full) {
		var chest = DotSync.chest(player);
		if (chest.item(0).getCount() != 32 || !full && !chest.item(1).isEmpty()) throw new AssertionError("Hand drops");
		if (full) {
			if (player.level().getEntitiesOfClass(ItemEntity.class, new AABB(pos).inflate(1),
					entity -> entity.getItem().is(Items.DIRT)).size() != 1) throw new AssertionError("Overflow");
			for (int i = 0; i < 17 * 64; i++) chest.place(DotLevel.TWO, Items.DIRT, () -> {});
		}
	}

	private static JsonObject execute(ClientGameTestContext context, Action action, String expectedError) {
		var session = DotopiaClient.session;
		long after = DotopiaClient.EVENTS.latest();
		String id = UUID.randomUUID().toString();
		var accepted = DotopiaClient.ACTIONS.submit(session, session.id, Actions.Dot.LOCAL, id, action);
		if (accepted.status() != 202) throw new AssertionError(accepted.body());
		for (int i = 0; i < 40; i++) {
			context.waitTick();
			try {
				for (var event : DotopiaClient.EVENTS.poll(after, 0)) {
					if (!event.type().equals("action.result") || !id.equals(event.data().get("request_id").getAsString())) continue;
					var data = event.data();
					if (expectedError == null ? !data.get("ok").getAsBoolean()
							: !data.has("error") || !expectedError.equals(data.get("error").getAsString()))
						throw new AssertionError(data);
					return data.getAsJsonObject("result");
				}
			} catch (EventLog.Gone | InterruptedException e) {
				throw new AssertionError(e);
			}
		}
		throw new AssertionError("Missing action result for " + action);
	}
}
