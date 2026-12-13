package dev.dotopia.network;

import io.netty.buffer.Unpooled;
import net.minecraft.network.FriendlyByteBuf;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;

/** A friend's client chooses these bytes: the look must survive the wire and anything odd must be refused. */
class DotSyncTest {
	private static final DotSync.Look LOOK = new DotSync.Look("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none", 0.5f);

	@Test
	void lookSurvivesTheWire() {
		FriendlyByteBuf buf = new FriendlyByteBuf(Unpooled.buffer());
		UUID id = UUID.randomUUID();
		DotSync.Theirs.CODEC.encode(buf, new DotSync.Theirs(id, LOOK));
		DotSync.Theirs back = DotSync.Theirs.CODEC.decode(buf);
		assertEquals(id, back.player());
		assertEquals(LOOK, back.look());
		assertEquals(0, buf.readableBytes());
	}

	@Test
	void refusesOddLooks() {
		assertTrue(LOOK.valid());
		assertFalse(new DotSync.Look("../x", "color_white", "eyes_oval", "mat_smooth", "acc_none", 0.5f).valid());
		assertFalse(new DotSync.Look("body_sphere", "", "eyes_oval", "mat_smooth", "acc_none", 0.5f).valid());
		assertFalse(new DotSync.Look("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none", Float.NaN).valid());
		assertFalse(new DotSync.Look("body_sphere", "color_white", "eyes_oval", "mat_smooth", "acc_none", 50f).valid());
	}
}
