package dev.dotopia.avatar.asset;

/** A GLB file is malformed or uses glTF features the avatar runtime does not support. */
public final class GlbFormatException extends Exception {
	public GlbFormatException(String message) {
		super(message);
	}

	public GlbFormatException(String message, Throwable cause) {
		super(message, cause);
	}
}
