package dev.dotopia.avatar;

import dev.dotopia.avatar.asset.AvatarCatalog;
import dev.dotopia.avatar.asset.AvatarModelLoader;
import dev.dotopia.avatar.model.AvatarAppearance;
import dev.dotopia.avatar.model.AvatarModel;

import java.io.IOException;
import java.nio.file.Path;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.CompletionException;
import java.util.concurrent.Executor;
import java.util.function.Consumer;

/** Client-thread edit session. Coalesces changes into at most one active and one pending load. */
final class AppearanceEditor implements AutoCloseable {
	private final AvatarCatalog catalog;
	private final AvatarModelLoader loader;
	private final Executor worker;
	private final Executor client;
	private final AvatarAppearance original;
	private AvatarAppearance draft;
	private AvatarModel preview;
	private Throwable error;
	private boolean loading;
	private volatile boolean closed;
	private volatile int galleryGeneration;

	void cancelGallery() {
		galleryGeneration++;
	}

	void gallery(AvatarCatalog.Slot slot, java.util.function.BiConsumer<String, AvatarModel> receive) {
		int generation = ++galleryGeneration;
		if (slot == AvatarCatalog.Slot.COLOR) return;
		var base = slot == AvatarCatalog.Slot.BODY
				? draft.withAccessory(catalog.defaultAppearance().accessory()) : draft;
		worker.execute(() -> {
			for (String id : catalog.options(slot)) {
				if (closed || generation != galleryGeneration) return;
				try {
					var model = loader.load(catalog.select(base, slot, id));
					client.execute(() -> {
						if (!closed && generation == galleryGeneration) receive.accept(id, model);
					});
				} catch (IOException | dev.dotopia.avatar.asset.GlbFormatException e) {
					org.slf4j.LoggerFactory.getLogger("dotopia/avatar").warn("Thumbnail unavailable: {}", id, e);
				}
			}
		});
	}

	AppearanceEditor(AvatarCatalog catalog, AvatarModelLoader loader, AvatarAppearance current,
			Executor worker, Executor client) {
		this.catalog = catalog;
		this.loader = loader;
		this.worker = worker;
		this.client = client;
		original = catalog.resolve(current).appearance();
		request(original);
	}

	AvatarAppearance draft() { return draft; }
	AvatarModel preview() { return preview; }
	Throwable error() { return error; }
	boolean loading() { return loading; }
	boolean canSave() {
		return !closed && !loading && error == null && preview != null && draft.equals(preview.appearance());
	}
	boolean dirty() { return !original.equals(draft); }
	AvatarCatalog catalog() { return catalog; }

	void select(AvatarCatalog.Slot slot, String id) {
		request(catalog.select(draft, slot, id));
	}

	void reset() { request(catalog.defaultAppearance()); }

	private void request(AvatarAppearance requested) {
		if (closed) throw new IllegalStateException("Editor closed");
		draft = requested;
		error = null;
		if (loading || canSave()) return;
		loading = true;
		CompletableFuture.supplyAsync(() -> {
			try {
				return loader.load(requested);
			} catch (Exception e) {
				throw new CompletionException(e);
			}
		}, worker).whenCompleteAsync((model, failure) -> {
			loading = false;
			if (closed) return;
			if (!requested.equals(draft)) {
				request(draft);
				return;
			}
			if (failure == null) preview = model;
			error = failure;
		}, client);
	}

	void save(Path file, AvatarSettings settings, Consumer<AvatarModel> apply) throws IOException {
		if (!canSave())
			throw new IllegalStateException("Preview not ready");
		settings.saveAppearance(file, draft);
		apply.accept(preview);
		close();
	}

	@Override
	public void close() {
		closed = true;
		preview = null;
		draft = original;
	}
}
