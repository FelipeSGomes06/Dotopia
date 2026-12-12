# 02 — Stack tecnológica

## 1. Minecraft e mod

| Item | Valor | Status / evidência |
|---|---|---|
| Edição | **Minecraft Java Edition** (não Bedrock) | VERIFIED — Fabric só existe para Java; `fabric.mod.json:15` `"minecraft": "~26.4"` |
| Versão exata | **26.4** (final) | VERIFIED — `gradle.properties:8`; log `Loading Minecraft 26.4 with Fabric Loader 0.20.1` |
| Loader | **Fabric Loader 0.20.1** | VERIFIED — `gradle.properties:9`, `fabric.mod.json:14` |
| Fabric API | **0.169.2+26.4** (README:17 diz que no GitHub é rotulada "26.4-rc-1", validada no 26.4 final) | VERIFIED / DOCUMENTED |
| Módulos Fabric API efetivamente usados | `fabric-lifecycle-events-v1` (`ClientLifecycleEvents`, `ClientTickEvents`, `ServerTickEvents`), `fabric-networking-api-v1` (`ClientPlayConnectionEvents`), `fabric-command-api-v2` (`CommandRegistrationCallback`), `fabric-key-mapping-api-v1` (`KeyMappingHelper`) | VERIFIED — imports de `DotopiaClient.java:7-14` |
| Módulos Fabric API disponíveis e relevantes ao avatar (não usados) | `fabric-rendering-v1` 30.0.3 (`LevelRenderEvents`, `FeatureRendererRegistry`, `RenderStateDataKey`, `FabricRenderState`, `ModelLayerRegistry`), `fabric-renderer-api-v1` 18.0.1, `fabric-renderer-indigo` 10.0.1, `fabric-model-loading-api-v1` 8.1.2, `fabric-resource-loader-v1`, `fabric-transitive-access-wideners-v1` 9.0.8 | VERIFIED — listagem `META-INF/jars` do fabric-api e `javap` |
| Build plugin | **Fabric Loom 1.19.7** (`net.fabricmc.fabric-loom`) | VERIFIED — `build.gradle:2`, `gradle.properties:10` |
| Mappings | **Nomes oficiais da Mojang, sem remapeamento** (o jar no cache se chama `minecraft-merged-deobf-26.4.jar`; o código usa `net.minecraft.resources.Identifier`, `ServerLevel`, etc.). Não há Yarn nem Intermediary declarados | VERIFIED (build.gradle sem `mappings`; nomes nos imports) / DOCUMENTED (README:18) |
| Java | **25** (`options.release = 25`, `sourceCompatibility = 25`; `fabric.mod.json` exige `java >= 25`) | VERIFIED — `build.gradle:26-34`. Testado com Temurin 25.0.5.1+2 (README:20) |
| Gradle | **9.8.2** (wrapper) | VERIFIED — `gradle/wrapper/gradle-wrapper.properties:3` |
| Gradle flags | `-Xmx2G`, parallel, configuration-cache | VERIFIED — `gradle.properties:1-3` |
| Mixins | **nenhum** | VERIFIED |
| Access wideners / class tweakers | **nenhum** no mod. A Fabric API traz `fabric-transitive-access-wideners-v1`, que torna acessíveis `RenderType.create(String, RenderSetup)` e snippets privados de `RenderPipelines` | VERIFIED (arquivo `.classtweaker` do módulo) |
| Event hooks usados | `CommandRegistrationCallback`, `ClientPlayConnectionEvents.JOIN/DISCONNECT`, `ClientLifecycleEvents.CLIENT_STOPPING`, `ClientTickEvents.END_CLIENT_TICK`, `ServerTickEvents.END_SERVER_TICK` | VERIFIED — `DotopiaClient.java:77-99` |
| Renderização / animação | **nenhuma biblioteca** | VERIFIED |
| `environment` | `"client"` — o mod não carrega em servidor dedicado | VERIFIED — `fabric.mod.json:9` |

### Pipeline gráfico do Minecraft 26.4 (VERIFIED via `javap` e recursos do jar)

| Item | Valor |
|---|---|
| Abstração de GPU | `com.mojang.renderpearl` (API `api/*`, backends `backend/opengl` com 64 classes, `backend/vulkan` com 44 + `checkpoints`, utilitários `util/dx/d3d12`, `util/dx/dxgi`) |
| Escolha de backend | `net.minecraft.client.PreferredGraphicsApi { DEFAULT, OPENGL, VULKAN }`; opção de vídeo "Graphics API" ("Prefer Vulkan (Experimental)", exige reinício) — lang `options.graphicsApi.*` |
| Backend observado no `runClient` | **Vulkan**, driver NVIDIA, GPU RTX 3060 (log local de 2026-12-08) |
| Camada blaze3d | `com.mojang.blaze3d.pipeline.RenderPipeline` (+`Builder`, `Snippet`), `GlslCompiler`, `PipelineCache`, `vertex.{BufferBuilder, ByteBufferBuilder, MeshData, VertexConsumer, VertexFormat, DefaultVertexFormat, PoseStack, UberGpuBuffer, TlsfAllocator, StagingBuffer}` |
| Shaders | GLSL `#version 330` em `assets/minecraft/shaders/core/*.vsh|*.fsh` + includes (`light.glsl`, `fog.glsl`, `sample_lightmap.glsl`, `oit.glsl`, ...) |
| Render de entidades | padrão **extract → submit**: `EntityRenderer.extractRenderState(T, S, float)` e `EntityRenderer.submit(S, PoseStack, SubmitNodeCollector, CameraRenderState)`; registro em `BuiltInClientRegistries.ENTITY_RENDERER` |
| Transparência | OIT (`net.minecraft.client.renderer.oit`, `OIT_*_SNIPPET`) |
| Anti-aliasing | **Nenhuma classe/opção de MSAA/FXAA/SMAA/TAA** encontrada no jar ou nas strings de idioma |
| glTF/GLB/OBJ/morph | **Inexistente** no Minecraft e nas dependências |

## 2. Backend e serviços

### No mod (VERIFIED)

| Item | Valor |
|---|---|
| Servidor HTTP | `com.sun.net.httpserver.HttpServer` do JDK, bind `InetAddress.getLoopbackAddress()` (127.0.0.1), backlog 16, pool fixo de 8 threads daemon `dotopia-http` (`ApiServer.java:43-59`) |
| Cliente HTTP | `java.net.http.HttpClient`, connect timeout 10 s, request timeout 45 s (`Bridge.java:25,29`) |
| Serialização | Gson (`GsonBuilder().disableHtmlEscaping().serializeNulls()` — `DotopiaClient.java:38`; pretty print na config — `Config.java:49`) |
| Autenticação | `Authorization: Bearer <token>` comparado em tempo constante (`MessageDigest.isEqual`, `ApiServer.java:69`) |
| Persistência | Arquivo JSON `config/dotopia.json`; nenhum banco; estado em memória |
| Filas | `ArrayBlockingQueue` (ações, cap. 64), `ThreadPoolExecutor` (TTS, fila 8), `newSingleThreadExecutor` (voz), pool 6 (ponte) |
| WebSocket / SSE | **não** — long polling HTTP |
| Áudio | `javax.sound.sampled` (captura 16 kHz/16-bit/mono ou formato nativo convertido) |
| STT | `whisper-cli` (whisper.cpp) local via `ProcessBuilder` |
| TTS | PowerShell + `System.Speech.Synthesis.SpeechSynthesizer` (voz pt-BR instalada no Windows) |
| Provedores de IA / SDKs | **nenhum** |

### Servidor Red — outro repositório (VERIFIED por leitura de `Dot_No_Android/backend`)

| Item | Valor |
|---|---|
| Linguagem / runtime | Rust, Axum, Tokio |
| Banco | SQLite (rusqlite), WAL, migrações aditivas (`0003_ponte.sql` cria `credenciais_ponte`, `ponte_acessos`) |
| Estado da ponte | em memória (`Tuneis`: `HashMap<String, Tunel>` com fila e `oneshot` por pedido) |
| Autenticação | Bearer de editor (Dot) e Bearer de ponte `redp_…` guardado como SHA-256 |
| Build / deploy | Docker multi-stage → binário musl estático; HTTPS por proxy reverso (Caddy/nginx) — DOCUMENTED (`DECISOES.md` 2, 4) |
| Hospedagem | VPS (DOCUMENTED README:340); endereço não registrado |
| Observabilidade | `tracing` (logs de método/caminho/status/latência, sem cabeçalhos) — DOCUMENTED (`OPERACAO.md`) |

### Infraestrutura do mod

| Item | Valor |
|---|---|
| Docker | não (apenas no Red) |
| CI/CD | **inexistente** (nenhum `.github/`) — VERIFIED |
| DNS / reverse proxy / TLS | só no Red (exigido: `ponte.url` precisa ser `https://` — `Bridge.java:58-64`) |
| Observabilidade | SLF4J logger `"dotopia"`; logs do Minecraft (`logs/latest.log`) |

## 3. Clientes e dispositivos

| Plataforma | Situação | Evidência |
|---|---|---|
| Desktop Windows | **Única plataforma completa** (TTS e voz dependem de Windows/`.exe`) | VERIFIED — `Speech.java:35`, `Config.java:30` |
| Desktop Linux/macOS | Mod e API funcionariam (INFERRED); TTS retorna "requer Windows"; voz exigiria `whisper_cli` apontando para binário da plataforma | INFERRED |
| Android/iOS rodando Minecraft | **Nenhum mecanismo no projeto.** Nenhuma referência a launchers móveis | VERIFIED (ausência) |
| Android (app do Red) | Widget de notícias; não fala com o Minecraft | VERIFIED |
| Agente fora do PC (nuvem, outra máquina, celular) | Suportado pela **ponte do Red**: o agente chama `https://<red>/api/editor/minecraft/v1/...` | VERIFIED — `Bridge.java`, `ponte.rs` |
| Launcher | Launcher oficial com perfil Fabric Loader 0.20.1 + 26.4 (produção testada, README:341-342) e `gradlew runClient` (dev) | DOCUMENTED |
