package dev.dotopia.core;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.level.block.state.BlockState;

import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

/**
 * Server thread. A bounded snapshot of what is around a player, attached to each player.message so the Dot
 * knows the scene without an extra inspect. Reads only already-loaded chunks; never loads one.
 */
final class Surroundings {
	private static final int BLOCK_RADIUS = 6;
	private static final int TOP_BLOCKS = 15;
	private static final int HAZARD_RADIUS = 8;
	private static final int ENTITY_RADIUS = 24;
	private static final int MAX_ENTITIES = 16;
	private static final int OBSTACLE_REACH = 16;
	private static final int DROP_DEPTH = 3;
	private static final int CHUNK_RADIUS = 2;
	private static final Set<String> HAZARDS = Set.of(
			"minecraft:lava", "minecraft:fire", "minecraft:soul_fire", "minecraft:magma_block", "minecraft:cactus",
			"minecraft:sweet_berry_bush", "minecraft:powder_snow", "minecraft:wither_rose", "minecraft:campfire",
			"minecraft:soul_campfire", "minecraft:pointed_dripstone", "minecraft:tnt");
	private static final String[] DIR_NAMES = {"north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest"};
	private static final int[][] DIRS = {{0, -1}, {1, -1}, {1, 0}, {1, 1}, {0, 1}, {-1, 1}, {-1, 0}, {-1, -1}};

	static JsonObject of(ServerPlayer player) {
		ServerLevel level = player.level();
		BlockPos feet = player.blockPosition();
		JsonObject r = new JsonObject();

		JsonObject p = new JsonObject();
		p.addProperty("x", round(player.getX()));
		p.addProperty("y", round(player.getY()));
		p.addProperty("z", round(player.getZ()));
		p.addProperty("facing", player.getDirection().getSerializedName());
		p.addProperty("yaw", round(player.getYRot()));
		p.addProperty("health", round(player.getHealth()));
		p.addProperty("max_health", round(player.getMaxHealth()));
		p.addProperty("food", player.getFoodData().getFoodLevel());
		p.addProperty("on_ground", player.onGround());
		p.addProperty("in_water", player.isInWater());
		p.addProperty("creative", player.isCreative());
		p.addProperty("held_item", BuiltInRegistries.ITEM.getKey(player.getMainHandItem().getItem()).toString());
		r.add("player", p);

		r.addProperty("dimension", level.dimension().identifier().toString());
		r.addProperty("biome", level.getBiome(feet).unwrapKey().map(k -> k.identifier().toString()).orElse("unknown"));
		long time = Math.floorMod(level.getOverworldClockTime(), 24000L);
		r.addProperty("time_of_day", time);
		r.addProperty("is_day", time < 12300 || time > 23850);
		r.addProperty("raining", level.isRaining());
		r.addProperty("thundering", level.isThundering());
		r.addProperty("standing_on", blockId(level, feet.below()));

		r.add("obstacles", obstacles(level, feet));
		blocks(level, feet, r);
		r.add("entities", entities(level, player));
		r.add("chunks", chunks(level, feet));
		return r;
	}

	/** First wall or drop walking from the player's feet in each of 8 compass directions. */
	private static JsonArray obstacles(ServerLevel level, BlockPos feet) {
		JsonArray out = new JsonArray();
		BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
		for (int d = 0; d < DIRS.length; d++) {
			JsonObject o = new JsonObject();
			o.addProperty("direction", DIR_NAMES[d]);
			o.addProperty("kind", "clear");
			for (int step = 1; step <= OBSTACLE_REACH; step++) {
				int x = feet.getX() + DIRS[d][0] * step, z = feet.getZ() + DIRS[d][1] * step;
				m.set(x, feet.getY(), z);
				if (!level.isLoaded(m)) { o.addProperty("kind", "unloaded"); o.addProperty("distance", step); break; }
				boolean feetBlocked = solid(level, m.set(x, feet.getY(), z));
				boolean headBlocked = solid(level, m.set(x, feet.getY() + 1, z));
				if (feetBlocked || headBlocked) {
					o.addProperty("kind", "wall");
					o.addProperty("distance", step);
					o.addProperty("block", blockId(level, m.set(x, feetBlocked ? feet.getY() : feet.getY() + 1, z)));
					// One block at the feet with room above can be jumped onto.
					o.addProperty("climbable", feetBlocked && !headBlocked && !solid(level, m.set(x, feet.getY() + 2, z)));
					break;
				}
				if (level.getFluidState(m.set(x, feet.getY(), z)).is(Fluids.LAVA) || level.getFluidState(m.set(x, feet.getY() - 1, z)).is(Fluids.LAVA)) {
					o.addProperty("kind", "lava");
					o.addProperty("distance", step);
					break;
				}
				int depth = 0;
				while (depth < DROP_DEPTH && !level.isOutsideBuildHeight(feet.getY() - 1 - depth) && !solid(level, m.set(x, feet.getY() - 1 - depth, z))) depth++;
				if (depth == DROP_DEPTH) {
					o.addProperty("kind", "drop");
					o.addProperty("distance", step);
					o.addProperty("depth_at_least", DROP_DEPTH);
					break;
				}
			}
			out.add(o);
		}
		return out;
	}

	/** Most common non-air blocks in a cube around the player, and the nearest block of each hazard type. */
	private static void blocks(ServerLevel level, BlockPos feet, JsonObject r) {
		Map<String, Integer> counts = new HashMap<>();
		Map<String, JsonObject> hazards = new HashMap<>();
		Map<String, Double> hazardDist = new HashMap<>();
		BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
		int reach = Math.max(BLOCK_RADIUS, HAZARD_RADIUS);
		for (int dx = -reach; dx <= reach; dx++)
			for (int dy = -reach; dy <= reach; dy++)
				for (int dz = -reach; dz <= reach; dz++) {
					m.set(feet.getX() + dx, feet.getY() + dy, feet.getZ() + dz);
					if (level.isOutsideBuildHeight(m.getY()) || !level.isLoaded(m)) continue;
					BlockState st = level.getBlockState(m);
					if (st.isAir()) continue;
					String id = BuiltInRegistries.BLOCK.getKey(st.getBlock()).toString();
					if (Math.abs(dx) <= BLOCK_RADIUS && Math.abs(dy) <= BLOCK_RADIUS && Math.abs(dz) <= BLOCK_RADIUS) counts.merge(id, 1, Integer::sum);
					if (HAZARDS.contains(id)) {
						double dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
						if (dist <= HAZARD_RADIUS && dist < hazardDist.getOrDefault(id, Double.MAX_VALUE)) {
							hazardDist.put(id, dist);
							JsonObject h = pos(m);
							h.addProperty("block", id);
							h.addProperty("distance", round(dist));
							hazards.put(id, h);
						}
					}
				}
		JsonObject top = new JsonObject();
		counts.entrySet().stream().sorted(Map.Entry.<String, Integer>comparingByValue().reversed()).limit(TOP_BLOCKS)
				.forEach(e -> top.addProperty(e.getKey(), e.getValue()));
		r.addProperty("nearby_blocks_radius", BLOCK_RADIUS);
		r.add("nearby_blocks", top);
		JsonArray hz = new JsonArray();
		hazards.values().stream().sorted(Comparator.comparingDouble(h -> h.get("distance").getAsDouble())).forEach(hz::add);
		r.add("hazards", hz);
	}

	private static JsonArray entities(ServerLevel level, ServerPlayer player) {
		List<Entity> list = level.getEntities(player, player.getBoundingBox().inflate(ENTITY_RADIUS));
		list.sort(Comparator.comparingDouble(e -> e.distanceToSqr(player)));
		JsonArray out = new JsonArray();
		for (Entity e : list) {
			if (out.size() == MAX_ENTITIES) break;
			JsonObject o = new JsonObject();
			o.addProperty("type", BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString());
			if (e.hasCustomName() || e instanceof ServerPlayer) o.addProperty("name", e.getName().getString());
			o.addProperty("x", round(e.getX()));
			o.addProperty("y", round(e.getY()));
			o.addProperty("z", round(e.getZ()));
			o.addProperty("distance", round(e.distanceTo(player)));
			o.addProperty("hostile", e instanceof Enemy);
			if (e instanceof LivingEntity le) o.addProperty("health", round(le.getHealth()));
			out.add(o);
		}
		return out;
	}

	/** Per loaded chunk in a square around the player: surface height range and most common top block. */
	private static JsonObject chunks(ServerLevel level, BlockPos feet) {
		ChunkPos center = ChunkPos.containing(feet);
		JsonArray list = new JsonArray();
		int loaded = 0;
		BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
		for (int cx = center.x() - CHUNK_RADIUS; cx <= center.x() + CHUNK_RADIUS; cx++)
			for (int cz = center.z() - CHUNK_RADIUS; cz <= center.z() + CHUNK_RADIUS; cz++) {
				JsonObject c = new JsonObject();
				c.addProperty("cx", cx);
				c.addProperty("cz", cz);
				boolean isLoaded = level.isLoaded(m.set(cx << 4, feet.getY(), cz << 4));
				c.addProperty("loaded", isLoaded);
				if (isLoaded) {
					loaded++;
					int min = Integer.MAX_VALUE, max = Integer.MIN_VALUE;
					Map<String, Integer> tops = new HashMap<>();
					for (int x = cx << 4; x < (cx << 4) + 16; x++)
						for (int z = cz << 4; z < (cz << 4) + 16; z++) {
							int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z) - 1;
							min = Math.min(min, y);
							max = Math.max(max, y);
							tops.merge(blockId(level, m.set(x, y, z)), 1, Integer::sum);
						}
					c.addProperty("surface_min_y", min);
					c.addProperty("surface_max_y", max);
					c.addProperty("surface_block", tops.entrySet().stream().max(Map.Entry.comparingByValue()).get().getKey());
				}
				list.add(c);
			}
		JsonObject r = new JsonObject();
		r.addProperty("center_cx", center.x());
		r.addProperty("center_cz", center.z());
		r.addProperty("radius", CHUNK_RADIUS);
		r.addProperty("loaded", loaded);
		r.add("list", list);
		return r;
	}

	private static boolean solid(ServerLevel level, BlockPos pos) {
		return !level.getBlockState(pos).getCollisionShape(level, pos).isEmpty();
	}

	private static String blockId(ServerLevel level, BlockPos pos) {
		return BuiltInRegistries.BLOCK.getKey(level.getBlockState(pos).getBlock()).toString();
	}

	private static JsonObject pos(BlockPos p) {
		JsonObject o = new JsonObject();
		o.addProperty("x", p.getX());
		o.addProperty("y", p.getY());
		o.addProperty("z", p.getZ());
		return o;
	}

	private static double round(double v) {
		return Math.round(v * 10) / 10.0;
	}
}
