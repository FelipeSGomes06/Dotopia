package dev.dotopia.core;

import java.io.InputStream;
import java.io.OutputStream;
import java.lang.ProcessBuilder.Redirect;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.List;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;

/** Windows System.Speech (pt-BR voice) through a fixed PowerShell script; one utterance at a time, off the game threads. */
final class Speech {
	private final Config.Tts config;
	private final ThreadPoolExecutor worker = new ThreadPoolExecutor(1, 1, 0, TimeUnit.SECONDS, new ArrayBlockingQueue<>(8), r -> {
		Thread t = new Thread(r, "dotopia-tts");
		t.setDaemon(true);
		return t;
	});
	private Path script;
	/** null until the startup check finishes. */
	volatile Boolean available;
	volatile String status = "verificando";

	Speech(Config.Tts config) {
		this.config = config;
	}

	void init() {
		if (!config.enabled) { available = false; status = "desativada na config"; return; }
		if (!System.getProperty("os.name", "").toLowerCase().contains("win")) { available = false; status = "requer Windows"; return; }
		try (InputStream in = Speech.class.getResourceAsStream("/dotopia/speak.ps1")) {
			script = Files.createTempFile("dotopia-speak-", ".ps1");
			script.toFile().deleteOnExit();
			Files.copy(in, script, StandardCopyOption.REPLACE_EXISTING);
		} catch (Exception e) {
			available = false;
			status = "script indisponivel: " + e.getMessage();
			return;
		}
		worker.execute(() -> {
			try {
				Process p = start(List.of("-Check"), Redirect.PIPE);
				p.getOutputStream().close();
				String out = new String(p.getInputStream().readAllBytes(), StandardCharsets.UTF_8).trim();
				if (!p.waitFor(config.timeout_seconds, TimeUnit.SECONDS)) p.destroyForcibly();
				available = p.exitValue() == 0;
				status = available ? "voz " + out : "nenhuma voz pt-BR instalada no Windows";
			} catch (Exception e) {
				available = false;
				status = "falha ao consultar vozes: " + e.getMessage();
			}
			DotopiaClient.LOG.info("TTS: {}", status);
		});
	}

	/** @return queued, disabled, unavailable or busy. */
	String speak(String text) {
		if (!config.enabled) return "disabled";
		if (Boolean.FALSE.equals(available)) return "unavailable";
		try {
			worker.execute(() -> {
				long t0 = System.nanoTime();
				Process p = null;
				CompanionActivity.publish(CompanionActivity.Kind.SPEECH_STARTED, null);
				try {
					p = start(List.of(), Redirect.DISCARD);
					try (OutputStream os = p.getOutputStream()) {
						os.write(text.getBytes(StandardCharsets.UTF_8));
					}
					if (!p.waitFor(config.timeout_seconds, TimeUnit.SECONDS)) {
						p.destroyForcibly();
						DotopiaClient.LOG.warn("TTS excedeu {}s", config.timeout_seconds);
					} else {
						DotopiaClient.LOG.info("TTS: {} caracteres em {} ms (exit {})", text.length(), (System.nanoTime() - t0) / 1_000_000, p.exitValue());
					}
				} catch (Exception e) {
					if (p != null) p.destroyForcibly();
					DotopiaClient.LOG.warn("TTS falhou: {}", e.getMessage());
				} finally {
					CompanionActivity.publish(CompanionActivity.Kind.SPEECH_ENDED, null);
				}
			});
			return "queued";
		} catch (RejectedExecutionException e) {
			return "busy";
		}
	}

	private Process start(List<String> extra, Redirect stdout) throws java.io.IOException {
		List<String> cmd = new java.util.ArrayList<>(List.of("powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", script.toString()));
		cmd.addAll(extra);
		return new ProcessBuilder(cmd).redirectOutput(stdout).redirectError(Redirect.DISCARD).start();
	}

	void shutdown() {
		worker.shutdownNow();
	}
}
