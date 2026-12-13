package dev.dotopia.core;

import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.ChatFormatting;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;

import javax.sound.sampled.AudioFileFormat;
import javax.sound.sampled.AudioFormat;
import javax.sound.sampled.AudioInputStream;
import javax.sound.sampled.AudioSystem;
import javax.sound.sampled.DataLine;
import javax.sound.sampled.TargetDataLine;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.lang.ProcessBuilder.Redirect;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/** Push-to-talk: Java Sound capture -> 16 kHz mono 16-bit WAV -> local whisper-cli (pt). One job at a time. */
final class VoiceInput {
	static final AudioFormat TARGET = new AudioFormat(16_000f, 16, 1, true, false);

	private final Config.Voice config;
	private final KeyMapping key;
	private final ExecutorService worker = Executors.newSingleThreadExecutor(r -> {
		Thread t = new Thread(r, "dotopia-voice");
		t.setDaemon(true);
		return t;
	});
	private final AtomicBoolean busy = new AtomicBoolean();
	private volatile boolean stopRecording;
	private volatile boolean cancelled;
	private volatile boolean recording;
	private volatile Process process;
	private boolean wasDown;
	private long recordStart;

	VoiceInput(Config.Voice config, KeyMapping key) {
		this.config = config;
		this.key = key;
	}

	Path cli() { return resolve(config.whisper_cli); }

	Path model() { return resolve(config.model); }

	/** Null when voice can be attempted, else the reason it cannot. */
	String unavailableReason() {
		if (!config.enabled) return "voz desativada na config";
		if (!Files.isRegularFile(cli())) return "whisper-cli nao encontrado; confira voice.whisper_cli";
		if (!Files.isRegularFile(model())) return "modelo nao encontrado; confira voice.model";
		return null;
	}

	void clientTick(Minecraft mc) {
		boolean down = key.isDown();
		if (down && !wasDown) begin(mc);
		if (!down && wasDown) stopRecording = true;
		wasDown = down;
		if (recording) {
			long s = (System.currentTimeMillis() - recordStart) / 1000;
			mc.gui.hud.setOverlayMessage(Component.literal("● Gravando para o Dot " + s + "s / " + config.max_record_seconds + "s").withStyle(ChatFormatting.RED), false);
		}
	}

	private void begin(Minecraft mc) {
		Session s = DotopiaClient.session;
		if (s == null || mc.player == null) return;
		String reason = unavailableReason();
		if (reason != null) {
			mc.player.sendSystemMessage(Component.literal("Dotopia: " + reason + ". Use /dotopia <mensagem>.").withStyle(ChatFormatting.YELLOW));
			return;
		}
		if (!busy.compareAndSet(false, true)) {
			mc.gui.hud.setOverlayMessage(Component.literal("Aguarde: transcricao em andamento").withStyle(ChatFormatting.GRAY), false);
			return;
		}
		stopRecording = false;
		cancelled = false;
		recordStart = System.currentTimeMillis();
		recording = true;
		CompanionActivity.publish(CompanionActivity.Kind.VOICE_STARTED, s.id);
		worker.execute(() -> job(mc, s));
	}

	/** World closed or game stopping: stop capture, kill whisper, drop the result. */
	void cancel() {
		cancelled = true;
		stopRecording = true;
		Process p = process;
		if (p != null) p.destroyForcibly();
	}

	void shutdown() {
		cancel();
		worker.shutdownNow();
	}

	private void job(Minecraft mc, Session s) {
		Path wav = null;
		Path txt = null;
		try {
			byte[] pcm = record();
			recording = false;
			if (cancelled) return;
			if (pcm.length < TARGET.getFrameSize() * 16_000 * 3 / 10) {
				mc.execute(() -> mc.gui.hud.setOverlayMessage(Component.literal("Gravacao curta demais").withStyle(ChatFormatting.GRAY), false));
				return;
			}
			mc.execute(() -> mc.gui.hud.setOverlayMessage(Component.literal("Transcrevendo...").withStyle(ChatFormatting.GRAY), false));
			wav = Files.createTempFile("dotopia-", ".wav");
			Path base = Path.of(wav.toString().replaceFirst("\\.wav$", ""));
			txt = Path.of(base + ".txt");
			AudioSystem.write(new AudioInputStream(new ByteArrayInputStream(pcm), TARGET, pcm.length / TARGET.getFrameSize()), AudioFileFormat.Type.WAVE, wav.toFile());
			long t0 = System.nanoTime();
			String text = transcribe(wav, base, txt);
			DotopiaClient.LOG.info("Transcricao: {} ms de audio em {} ms", pcm.length * 1000L / (16_000 * 2), (System.nanoTime() - t0) / 1_000_000);
			if (cancelled) return;
			mc.execute(() -> {
				if (text.isEmpty()) mc.gui.hud.setOverlayMessage(Component.literal("Nao entendi o audio").withStyle(ChatFormatting.GRAY), false);
				else DotopiaClient.voiceMessage(s, text);
			});
		} catch (Exception e) {
			if (!cancelled) {
				DotopiaClient.LOG.warn("Voz falhou: {}", e.getMessage());
				mc.execute(() -> {
					if (mc.player != null) mc.player.sendSystemMessage(Component.literal("Dotopia: voz falhou (" + e.getMessage() + "). O chat por /dotopia continua ativo.").withStyle(ChatFormatting.YELLOW));
				});
			}
		} finally {
			recording = false;
			process = null;
			deleteQuietly(wav);
			deleteQuietly(txt);
			busy.set(false);
			CompanionActivity.publish(CompanionActivity.Kind.VOICE_ENDED, s.id);
		}
	}

	/** Captures until release, cancel or the max duration. Returns PCM in {@link #TARGET}. */
	private byte[] record() throws Exception {
		AudioFormat capture = pickCaptureFormat();
		TargetDataLine line = (TargetDataLine) AudioSystem.getLine(new DataLine.Info(TargetDataLine.class, capture));
		ByteArrayOutputStream out = new ByteArrayOutputStream();
		long maxBytes = (long) capture.getFrameSize() * (long) capture.getFrameRate() * config.max_record_seconds;
		try {
			line.open(capture);
			line.start();
			byte[] buf = new byte[capture.getFrameSize() * (int) (capture.getFrameRate() / 10)]; // 100 ms reads
			while (!stopRecording && out.size() < maxBytes) {
				int n = line.read(buf, 0, buf.length);
				if (n > 0) out.write(buf, 0, n);
			}
		} finally {
			line.stop();
			line.close();
		}
		byte[] raw = out.toByteArray();
		if (capture.matches(TARGET)) return raw;
		AudioInputStream src = new AudioInputStream(new ByteArrayInputStream(raw), capture, raw.length / capture.getFrameSize());
		try (AudioInputStream conv = AudioSystem.getAudioInputStream(TARGET, src)) {
			return conv.readAllBytes();
		}
	}

	/** 16 kHz mono 16-bit if the device accepts it, else a common native PCM format Java Sound can convert from. */
	static AudioFormat pickCaptureFormat() {
		if (AudioSystem.isLineSupported(new DataLine.Info(TargetDataLine.class, TARGET))) return TARGET;
		for (float rate : new float[]{48_000f, 44_100f, 32_000f, 22_050f})
			for (int ch = 1; ch <= 2; ch++) {
				AudioFormat f = new AudioFormat(rate, 16, ch, true, false);
				if (AudioSystem.isLineSupported(new DataLine.Info(TargetDataLine.class, f)) && AudioSystem.isConversionSupported(TARGET, f)) return f;
			}
		throw new IllegalStateException("microfone indisponivel ou sem formato PCM 16-bit compativel");
	}

	private String transcribe(Path wav, Path base, Path txt) throws Exception {
		List<String> cmd = List.of(cli().toString(), "-m", model().toString(), "-f", wav.toString(),
				"-l", config.language, "-t", Integer.toString(config.threads), "-nt", "-np", "-otxt", "-of", base.toString());
		Process p = new ProcessBuilder(cmd).directory(cli().getParent().toFile())
				.redirectOutput(Redirect.DISCARD).redirectError(Redirect.DISCARD).start();
		process = p;
		if (cancelled) p.destroyForcibly();
		if (!p.waitFor(config.timeout_seconds, TimeUnit.SECONDS)) {
			p.destroyForcibly();
			throw new IOException("whisper-cli excedeu " + config.timeout_seconds + "s");
		}
		if (cancelled) return "";
		if (p.exitValue() != 0) throw new IOException("whisper-cli saiu com codigo " + p.exitValue());
		return cleanTranscript(Files.readString(txt, StandardCharsets.UTF_8));
	}

	/** Drops whisper markers like [BLANK_AUDIO] and joins lines. */
	static String cleanTranscript(String raw) {
		return raw.replaceAll("\\[[^\\]]*\\]", " ").replaceAll("\\s+", " ").trim();
	}

	private static Path resolve(String p) {
		Path path = Path.of(p);
		return path.isAbsolute() ? path : FabricLoader.getInstance().getGameDir().resolve(path).normalize();
	}

	private static void deleteQuietly(Path p) {
		if (p == null) return;
		try { Files.deleteIfExists(p); } catch (IOException e) { p.toFile().deleteOnExit(); }
	}
}
