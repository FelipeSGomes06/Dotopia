package dev.dotopia.gameplay.dotium.client;

import dev.dotopia.gameplay.dotium.DotiumSword;

import dev.dotopia.gameplay.dotium.DotiumContent;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.model.loading.v1.ExtraModelKey;
import net.fabricmc.fabric.api.client.model.loading.v1.ModelLoadingPlugin;
import net.fabricmc.fabric.api.client.model.loading.v1.SimpleUnbakedExtraModel;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.block.dispatch.BlockModelRotation;
import net.minecraft.client.renderer.item.CuboidItemModelWrapper;
import net.minecraft.client.renderer.item.ItemModel;
import net.minecraft.client.renderer.item.ItemModelResolver;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.item.ModelRenderProperties;
import net.minecraft.client.renderer.rendertype.RenderType;
import net.minecraft.client.renderer.rendertype.RenderTypes;
import net.minecraft.client.resources.model.geometry.BakedQuad;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ParticleStatus;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.ItemOwner;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/** Hand-local animation keeps the light flecks attached even during a swing or camera turn. */
final class DotiumInHand implements ItemModel {
	private static final Identifier SWORD = Identifier.fromNamespaceAndPath("dotopia", "dotium_sword");
	private static final Set<Identifier> MATERIALS = Set.of(DotiumContent.ORE, DotiumContent.RAW, DotiumContent.INGOT);
	static final ExtraModelKey<ItemQuads> SPARK = ExtraModelKey.create();
	private static final Hand LEFT = new Hand(), RIGHT = new Hand();

	private final ItemModel original;
	private final ItemQuads stone;
	private final ItemQuads glow;
	private final ModelRenderProperties properties;
	private final boolean ore;

	static void initialize() {
		ModelLoadingPlugin.register(context -> {
			context.addModel(SPARK, new SimpleUnbakedExtraModel<>(
					Identifier.fromNamespaceAndPath("dotopia", "item/dotium_spark"), (model, baker) ->
					emissive(model.bakeTopGeometry(model.getTopTextureSlots(), baker, BlockModelRotation.IDENTITY).getAll())));
			context.modifyItemModelAfterBake().register((original, ctx) -> {
				if (ctx.itemId().equals(SWORD)) {
					// The range-dispatch model already declares these four dependencies.
					var baker = ctx.bakingContext().blockModelBaker();
					var variants = new SwordModel[4];
					for (int i = 0; i < 4; i++) {
						var model = baker.getModel(Identifier.fromNamespaceAndPath("dotopia", "item/dotium_sword_" + i));
						var slots = model.getTopTextureSlots();
						var faces = model.bakeTopGeometry(slots, baker, BlockModelRotation.IDENTITY).getAll();
						var blade = faces.stream().filter(q -> q.materialInfo().tintIndex() != 1).toList();
						var bands = faces.stream().filter(q -> q.materialInfo().tintIndex() == 1).toList();
						variants[i] = new SwordModel(ModelRenderProperties.fromResolvedModel(baker, model, slots),
								ItemQuads.split(blade), emissive(blade), emissive(bands), i);
					}
					return (state, stack, resolver, display, level, owner, seed) ->
							variants[DotiumSword.charge(stack)].update(state, stack, resolver, display, level, owner, seed);
				}
				boolean totem = ctx.itemId().equals(DotiumContent.TOTEM);
				if ((!totem && !MATERIALS.contains(ctx.itemId())) || !(ctx.sourceModel() instanceof CuboidItemModelWrapper.Unbaked source))
					return original;
				var baker = ctx.bakingContext().blockModelBaker();
				var model = baker.getModel(source.model());
				var slots = model.getTopTextureSlots();
				var faces = model.bakeTopGeometry(slots, baker, BlockModelRotation.IDENTITY).getAll();
				var properties = ModelRenderProperties.fromResolvedModel(baker, model, slots);
				if (totem) return TotemModel.bake(properties, faces);
				boolean ore = ctx.itemId().equals(DotiumContent.ORE);
				var stone = ore ? ItemQuads.split(faces.stream().filter(q -> q.materialInfo().lightEmission() == 0).toList()) : ItemQuads.EMPTY;
				var lit = ore ? faces.stream().filter(q -> q.materialInfo().lightEmission() > 0).toList() : faces;
				return new DotiumInHand(original, stone, emissive(lit), properties, ore);
			});
		});
		ClientTickEvents.END_CLIENT_TICK.register(mc -> {
			if (mc.isPaused()) return;
			LEFT.tick(mc, HumanoidArm.LEFT);
			RIGHT.tick(mc, HumanoidArm.RIGHT);
		});
	}

	private DotiumInHand(ItemModel original, ItemQuads stone, ItemQuads glow, ModelRenderProperties properties, boolean ore) {
		this.original = original;
		this.stone = stone;
		this.glow = glow;
		this.properties = properties;
		this.ore = ore;
	}

	// The eyes overlay does not write depth. Keep a cutout base under every luminous
	// pixel so water and clouds behind it cannot blend over the held material.
	static ItemQuads emissive(List<BakedQuad> faces) {
		var quads = new ArrayList<BakedQuad>(faces.size() * 2);
		for (var face : faces) quads.add(withPass(face, RenderTypes.itemCutout(face.materialInfo().sprite().atlasLocation())));
		for (var face : faces) quads.add(withPass(face, RenderTypes.eyes(face.materialInfo().sprite().atlasLocation())));
		return ItemQuads.split(quads);
	}

	private static BakedQuad withPass(BakedQuad face, RenderType pass) {
		var m = face.materialInfo();
		var lit = new BakedQuad.MaterialInfo(m.sprite(), m.layer(), pass, m.itemGlintRenderType(),
				m.itemGlintSpecialRenderType(), m.tintIndex(), m.shadeDirectionOverride(), 15);
		return new BakedQuad(face.position0(), face.position1(), face.position2(), face.position3(),
				face.packedUV0(), face.packedUV1(), face.packedUV2(), face.packedUV3(), face.direction(), lit);
	}

	private static final class Hand {
		private Item item;
		private int equippedAt;

		void tick(Minecraft mc, HumanoidArm arm) {
			var player = mc.player;
			if (player == null || mc.level == null || player.isSpectator()) {
				item = null;
				return;
			}
			var stack = arm == player.getMainArm() ? player.getMainHandItem() : player.getOffhandItem();
			var id = BuiltInRegistries.ITEM.getKey(stack.getItem());
			boolean ownParticles = SWORD.equals(id) || DotiumContent.TOTEM.equals(id);
			if (stack.isEmpty() || (!ownParticles && !MATERIALS.contains(id))) {
				item = null;
				return;
			}
			boolean equipped = item != stack.getItem() || player.tickCount < equippedAt;
			if (equipped) {
				item = stack.getItem();
				equippedAt = player.tickCount;
			}
			if (ownParticles || mc.options.particles().get() == ParticleStatus.MINIMAL || !mc.options.getCameraType().isFirstPerson()
					|| (!equipped && player.getRandom().nextInt(10) != 0)) return;
			Vec3 forward = player.getViewVector(1);
			Vec3 right = Vec3.directionFromRotation(0, player.getYRot() + 90);
			Vec3 down = forward.cross(right);
			Vec3 pos = player.getEyePosition().add(forward.scale(.68)).add(right.scale(arm == HumanoidArm.LEFT ? -.41 : .41))
					.add(down.scale(.15));
			for (int i = 0; i < (equipped ? 3 : 1); i++) {
				Vec3 p = pos.offsetRandom(player.getRandom(), .21F);
				var mote = mc.particleEngine.createParticle(ParticleTypes.END_ROD, p.x, p.y, p.z, 0, .009, 0);
				if (mote != null) {
					mote.scale(.09F);
					mote.setLifetime(14);
				}
			}
		}
	}

	static float equipAge(ItemDisplayContext context, ItemStack stack, float time) {
		Hand hand = context.leftHand() ? LEFT : RIGHT;
		return hand.item == stack.getItem() ? Math.max(0, time - hand.equippedAt) : 30;
	}

	@Override
	public void update(ItemStackRenderState state, ItemStack stack, ItemModelResolver resolver, ItemDisplayContext context,
			ClientLevel level, ItemOwner owner, int seed) {
		boolean inHand = context.firstPerson() || context == ItemDisplayContext.THIRD_PERSON_LEFT_HAND
				|| context == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND;
		var entity = owner == null ? null : owner.asLivingEntity();
		if (!inHand || entity == null) {
			original.update(state, stack, resolver, context, level, owner, seed);
			return;
		}

		var mc = Minecraft.getInstance();
		float time = entity.tickCount + mc.getDeltaTracker().getGameTimeDeltaPartialTick(false);
		float age = entity == mc.player ? equipAge(context, stack, time) : 20;
		float flash = age >= 0 && age < 13 ? (float)Math.sin(age * Math.PI / 13) : 0;
		float side = context.leftHand() ? -1 : 1;
		float lift = .009F * (float)Math.sin(time * .145F) + .032F * flash;
		float pivot = context.firstPerson() ? .12F : .5F;
		float scale = properties.transforms().getTransform(context).scale().y();
		var pose = new Matrix4f().translation(.5F, pivot + lift / Math.max(.01F, scale), .5F)
				.rotateZ(side * .095F * flash)
				.rotateY(side * .18F * flash).translate(-.5F, -pivot, -.5F);

		state.setAnimated();
		state.appendModelIdentityElement(this);
		if (!stone.isEmpty()) {
			var rock = state.newLayer();
			properties.applyToLayer(rock, context);
			rock.setQuads(stone);
			rock.setLocalTransform(pose);
		}
		var layer = state.newLayer();
		properties.applyToLayer(layer, context);
		layer.setQuads(glow);
		layer.setLocalTransform(pose);
		if (stack.hasFoil()) layer.setFoilType(ItemStackRenderState.FoilType.STANDARD);

		if (context.firstPerson() && entity == mc.player) DotiumGrip.append(state, mc, context.leftHand(), lift);

		var sparks = mc.getModelManager().getModel(SPARK);
		if (sparks == null || mc.options.particles().get() == ParticleStatus.MINIMAL) return;
		int count = mc.options.particles().get() == ParticleStatus.DECREASED ? 6 : 12;
		for (int i = 0; i < count; i++) {
			float phase = (time / (22 + i % 4 * 4) + i * .38197F + (context.leftHand() ? .35F : 0)) % 1;
			float size = (.083F + .029F * (i % 3) + flash * .042F) * (float)Math.pow(Math.sin(phase * Math.PI), 2);
			if (size < .021F) continue;
			double angle = i * 2.4 + time * .033 + side;
			float radius = (ore ? .79F : .53F) + flash * .11F;
			float x = (float)Math.cos(angle) * radius;
			float z = (float)Math.sin(angle) * (ore ? radius : .30F);
			float y = (phase - .5F) * (ore ? 1.52F : 1.2F) + .18F;
			var star = state.newLayer();
			properties.applyToLayer(star, context);
			star.setQuads(sparks);
			star.setLocalTransform(new Matrix4f(pose).translate(.5F + x, .5F + y, .5F + z)
					.scale(size).translate(-.5F, -.5F, -.5F));
		}
	}
}
