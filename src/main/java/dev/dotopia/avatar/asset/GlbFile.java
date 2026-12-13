package dev.dotopia.avatar.asset;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;

import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.charset.StandardCharsets;

/**
 * The two chunks of a binary glTF 2.0 file: the JSON document and the embedded binary buffer.
 * Only self-contained GLBs are accepted (no external buffer or image URIs).
 */
public record GlbFile(JsonObject json, ByteBuffer binary) {
	private static final int MAGIC = 0x46546C67; // "glTF"
	private static final int VERSION = 2;
	private static final int HEADER_BYTES = 12;
	private static final int CHUNK_HEADER_BYTES = 8;
	private static final int CHUNK_JSON = 0x4E4F534A;
	private static final int CHUNK_BIN = 0x004E4942;

	public static GlbFile parse(byte[] data) throws GlbFormatException {
		ByteBuffer buf = ByteBuffer.wrap(data).order(ByteOrder.LITTLE_ENDIAN);
		if (data.length < HEADER_BYTES + CHUNK_HEADER_BYTES) throw new GlbFormatException("file too short for a GLB header");
		if (buf.getInt(0) != MAGIC) throw new GlbFormatException("not a GLB file (bad magic)");
		if (buf.getInt(4) != VERSION) throw new GlbFormatException("unsupported GLB version " + buf.getInt(4));
		int declaredLength = buf.getInt(8);
		if (declaredLength < HEADER_BYTES || declaredLength > data.length) throw new GlbFormatException("declared length " + declaredLength + " does not match file size " + data.length);

		JsonObject json = null;
		ByteBuffer binary = null;
		int offset = HEADER_BYTES;
		while (offset + CHUNK_HEADER_BYTES <= declaredLength) {
			int chunkLength = buf.getInt(offset);
			int chunkType = buf.getInt(offset + 4);
			int start = offset + CHUNK_HEADER_BYTES;
			if (chunkLength < 0 || start + chunkLength > declaredLength) throw new GlbFormatException("chunk exceeds file bounds");
			if (json == null) {
				if (chunkType != CHUNK_JSON) throw new GlbFormatException("first chunk is not JSON");
				json = parseJson(new String(data, start, chunkLength, StandardCharsets.UTF_8));
			} else if (chunkType == CHUNK_BIN && binary == null) {
				binary = buf.slice(start, chunkLength).order(ByteOrder.LITTLE_ENDIAN);
			}
			// Chunks of unknown type are skipped, as the GLB specification requires.
			offset = start + chunkLength;
		}
		if (json == null) throw new GlbFormatException("missing JSON chunk");
		validateDocument(json);
		return new GlbFile(json, binary == null ? ByteBuffer.allocate(0).order(ByteOrder.LITTLE_ENDIAN) : binary);
	}

	private static JsonObject parseJson(String text) throws GlbFormatException {
		try {
			JsonElement root = JsonParser.parseString(text.trim());
			if (!root.isJsonObject()) throw new GlbFormatException("JSON chunk is not an object");
			return root.getAsJsonObject();
		} catch (JsonParseException e) {
			throw new GlbFormatException("invalid JSON chunk", e);
		}
	}

	private static void validateDocument(JsonObject json) throws GlbFormatException {
		JsonObject asset = json.getAsJsonObject("asset");
		if (asset == null || !asset.has("version") || !asset.get("version").getAsString().startsWith("2."))
			throw new GlbFormatException("missing or unsupported glTF asset.version");
		JsonArray required = json.getAsJsonArray("extensionsRequired");
		if (required != null && !required.isEmpty()) throw new GlbFormatException("required extensions are not supported: " + required);
		JsonArray buffers = json.getAsJsonArray("buffers");
		if (buffers != null) {
			for (JsonElement b : buffers) {
				if (b.getAsJsonObject().has("uri")) throw new GlbFormatException("external buffers are not supported");
			}
		}
	}
}
