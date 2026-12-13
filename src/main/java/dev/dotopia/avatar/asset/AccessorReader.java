package dev.dotopia.avatar.asset;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;

import java.nio.ByteBuffer;

/**
 * Decodes glTF accessors (including sparse ones) from a {@link GlbFile}.
 * Supports the subset the V1 avatar assets use: float vectors and unsigned integer indices.
 */
final class AccessorReader {
	private static final int UNSIGNED_BYTE = 5121;
	private static final int UNSIGNED_SHORT = 5123;
	private static final int UNSIGNED_INT = 5125;
	private static final int FLOAT = 5126;

	private final GlbFile file;
	private final JsonArray accessors;
	private final JsonArray bufferViews;

	AccessorReader(GlbFile file) {
		this.file = file;
		this.accessors = arrayOrEmpty(file.json(), "accessors");
		this.bufferViews = arrayOrEmpty(file.json(), "bufferViews");
	}

	/** Reads a float accessor whose element type has {@code components} components (e.g. 3 for VEC3). */
	float[] readFloats(int accessorIndex, int components) throws GlbFormatException {
		JsonObject accessor = accessor(accessorIndex);
		int declared = componentsOf(accessor.get("type").getAsString());
		if (declared != components) throw new GlbFormatException("accessor " + accessorIndex + " has " + declared + " components, expected " + components);
		if (accessor.get("componentType").getAsInt() != FLOAT) throw new GlbFormatException("accessor " + accessorIndex + " is not FLOAT");
		int count = accessor.get("count").getAsInt();
		float[] out = new float[count * components];
		if (accessor.has("bufferView")) {
			View view = view(accessor.get("bufferView").getAsInt(), offsetOf(accessor), count, components * 4);
			for (int i = 0; i < count; i++) {
				int base = view.offset + i * view.stride;
				for (int c = 0; c < components; c++) out[i * components + c] = view.data.getFloat(base + c * 4);
			}
		}
		if (accessor.has("sparse")) applySparse(accessorIndex, accessor.getAsJsonObject("sparse"), out, count, components);
		return out;
	}

	/** Reads a SCALAR index accessor (unsigned byte, short or int). */
	int[] readIndices(int accessorIndex) throws GlbFormatException {
		JsonObject accessor = accessor(accessorIndex);
		if (componentsOf(accessor.get("type").getAsString()) != 1) throw new GlbFormatException("index accessor " + accessorIndex + " is not SCALAR");
		if (accessor.has("sparse")) throw new GlbFormatException("sparse index accessors are not supported");
		if (!accessor.has("bufferView")) throw new GlbFormatException("index accessor " + accessorIndex + " has no bufferView");
		int componentType = accessor.get("componentType").getAsInt();
		int count = accessor.get("count").getAsInt();
		View view = view(accessor.get("bufferView").getAsInt(), offsetOf(accessor), count, sizeOf(componentType));
		int[] out = new int[count];
		for (int i = 0; i < count; i++) out[i] = readUnsigned(view.data, view.offset + i * view.stride, componentType);
		return out;
	}

	private void applySparse(int accessorIndex, JsonObject sparse, float[] out, int count, int components) throws GlbFormatException {
		int sparseCount = sparse.get("count").getAsInt();
		JsonObject indices = sparse.getAsJsonObject("indices");
		JsonObject values = sparse.getAsJsonObject("values");
		int indexType = indices.get("componentType").getAsInt();
		View indexView = view(indices.get("bufferView").getAsInt(), offsetOf(indices), sparseCount, sizeOf(indexType));
		View valueView = view(values.get("bufferView").getAsInt(), offsetOf(values), sparseCount, components * 4);
		for (int i = 0; i < sparseCount; i++) {
			int target = readUnsigned(indexView.data, indexView.offset + i * sizeOf(indexType), indexType);
			if (target >= count) throw new GlbFormatException("sparse index " + target + " out of range in accessor " + accessorIndex);
			int base = valueView.offset + i * components * 4;
			for (int c = 0; c < components; c++) out[target * components + c] = valueView.data.getFloat(base + c * 4);
		}
	}

	private record View(ByteBuffer data, int offset, int stride) {}

	/** Resolves a buffer view and checks that {@code count} elements of {@code elementBytes} fit inside it. */
	private View view(int viewIndex, int accessorOffset, int count, int elementBytes) throws GlbFormatException {
		if (viewIndex < 0 || viewIndex >= bufferViews.size()) throw new GlbFormatException("bufferView " + viewIndex + " does not exist");
		JsonObject v = bufferViews.get(viewIndex).getAsJsonObject();
		if (v.has("buffer") && v.get("buffer").getAsInt() != 0) throw new GlbFormatException("only the embedded GLB buffer is supported");
		int viewOffset = v.has("byteOffset") ? v.get("byteOffset").getAsInt() : 0;
		int viewLength = v.get("byteLength").getAsInt();
		int stride = v.has("byteStride") ? v.get("byteStride").getAsInt() : elementBytes;
		ByteBuffer bin = file.binary();
		if (viewOffset < 0 || viewLength < 0 || (long) viewOffset + viewLength > bin.capacity()) throw new GlbFormatException("bufferView " + viewIndex + " exceeds the binary chunk");
		long needed = count == 0 ? 0 : (long) accessorOffset + (long) (count - 1) * stride + elementBytes;
		if (stride < elementBytes || needed > viewLength) throw new GlbFormatException("accessor data exceeds bufferView " + viewIndex);
		return new View(bin, viewOffset + accessorOffset, stride);
	}

	private JsonObject accessor(int index) throws GlbFormatException {
		if (index < 0 || index >= accessors.size()) throw new GlbFormatException("accessor " + index + " does not exist");
		return accessors.get(index).getAsJsonObject();
	}

	private static int offsetOf(JsonObject o) {
		return o.has("byteOffset") ? o.get("byteOffset").getAsInt() : 0;
	}

	private static int readUnsigned(ByteBuffer data, int at, int componentType) throws GlbFormatException {
		return switch (componentType) {
			case UNSIGNED_BYTE -> data.get(at) & 0xFF;
			case UNSIGNED_SHORT -> data.getShort(at) & 0xFFFF;
			case UNSIGNED_INT -> {
				int v = data.getInt(at);
				if (v < 0) throw new GlbFormatException("index exceeds supported range");
				yield v;
			}
			default -> throw new GlbFormatException("unsupported index component type " + componentType);
		};
	}

	private static int sizeOf(int componentType) throws GlbFormatException {
		return switch (componentType) {
			case UNSIGNED_BYTE -> 1;
			case UNSIGNED_SHORT -> 2;
			case UNSIGNED_INT, FLOAT -> 4;
			default -> throw new GlbFormatException("unsupported component type " + componentType);
		};
	}

	private static int componentsOf(String type) throws GlbFormatException {
		return switch (type) {
			case "SCALAR" -> 1;
			case "VEC2" -> 2;
			case "VEC3" -> 3;
			case "VEC4" -> 4;
			case "MAT4" -> 16;
			default -> throw new GlbFormatException("unsupported accessor type " + type);
		};
	}

	static JsonArray arrayOrEmpty(JsonObject json, String key) {
		JsonArray a = json.getAsJsonArray(key);
		return a == null ? new JsonArray() : a;
	}
}
