package dev.dotopia.avatar.asset;

import java.io.IOException;

/**
 * Read access to the packaged avatar resources ({@code assets/dotopia/avatar/...}).
 * Paths are relative to that folder, e.g. {@code models/bodies/body_sphere.glb}.
 */
@FunctionalInterface
public interface AvatarResources {
	/** @throws IOException when the resource is missing or unreadable */
	byte[] read(String relativePath) throws IOException;

	/** Resources found on a class loader under {@code assets/dotopia/avatar/} (used by tests and as a fallback). */
	static AvatarResources classpath(ClassLoader loader) {
		return path -> {
			try (var in = loader.getResourceAsStream(AvatarAssetPaths.RESOURCE_ROOT + path)) {
				if (in == null) throw new IOException("avatar resource not found: " + path);
				return in.readAllBytes();
			}
		};
	}
}
