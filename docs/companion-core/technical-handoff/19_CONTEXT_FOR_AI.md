# 19 — Contexto para agentes de IA (Claude Code, ChatGPT e outros)

> Documento autossuficiente. Cole-o como contexto inicial antes de trabalhar na integração do avatar 3D no mod Dotopia. Referência: repositório `Dotopia`, branch `main`, commit `f0c7447235e3f7e09898547c2f5ebdcd6bbe16e1`, analisado em 2026-12-10.

## 1. O que é o DOTOPIA

Projeto de Breno e Felipe: cada jogador cria e conversa com o próprio **companion inteligente** dentro do Minecraft ("Every companion is unique"). Pixie (Breno) e Red (Felipe) são exemplos de companions; nenhum é mascote oficial. Duas frentes:

- **Companion Core (Felipe)** — o mod Dotopia: integração com o Minecraft, chat, voz, ações, percepção, ponte com serviços externos.
- **Modular Avatar Engine (Breno)** — avatares 3D procedurais (Blender/Python), modulares (Body, Eyes, Expression, Eyewear, Accessory, Color, Material), rig semântico rígido, morph targets faciais, materiais matcap/matcap split, exportação GLB experimental. Breno integrará o visual ao mod.

## 2. O que já existe (fatos verificados)

- **Mod Fabric client-only** (`fabric.mod.json`: `environment: "client"`, entrypoint `dev.dotopia.DotopiaClient`) para **Minecraft Java 26.4**, Fabric Loader 0.20.1, Fabric API 0.169.2+26.4, Loom 1.19.7 **sem remapeamento (nomes oficiais Mojang)**, **Java 25**, Gradle 9.8.2. Versão 0.1.0. 12 classes Java (~1 860 linhas) em `src/main/java/dev/dotopia/`.
- **Sem IA no código.** O mod é uma ponte de I/O para um **agente externo chamado "Dot"** (implementação desconhecida) que decide tudo.
- **API REST local** `http://127.0.0.1:8765` (Bearer token de `config/dotopia.json`): `GET /v1/session`, `GET /v1/events?after&wait_ms` (long poll ≤ 25 s, ≤ 4 simultâneos, ≤ 100 eventos), `POST /v1/actions` (202 = enfileirado).
- **Eventos**: `world.opened`, `world.closed` (`reason`: disconnect, client_stopping, replaced), `player.message` (`source` text/voice, `text`, `player`, `host`, `surroundings`), `action.result` (`request_id`, `dot`, `type`, `ok`, `result`|`error`+`message`).
- **Ações**: `inspect` (raio 0–2 em volta do cursor), `move` (cursor lógico), `place_block` (vanilla, só em ar), `break_block` (sem drops), `say` (chat para todos + TTS no host), `command` (comando Minecraft como o host com permissão GAMEMASTER; desligável). Executadas no **server thread do servidor integrado**, até 4 por tick, com limites: altura, ≤ 32 blocos de algum jogador, chunk carregado, lista de negação.
- **Sessão** por entrada no mundo (novo `session_id`), **idempotência** por `(dot.id, request_id)`, fila de 64.
- **Entrada do jogador**: `/dotopia <mensagem>` (funciona para visitantes LAN **sem o mod**), push-to-talk **V** → Java Sound → `whisper-cli` local (pt).
- **TTS**: PowerShell + `System.Speech` (voz pt-BR do Windows), sem evento de fim de fala.
- **Percepção**: `Surroundings` anexado a cada `player.message` (vida, fome, item na mão, bioma, hora, clima, obstáculos em 8 direções, blocos comuns, perigos, entidades próximas, chunks).
- **Ponte com o servidor Red** (Rust/Axum, repositório `Dot_No_Android`): o mod faz long poll **de saída** em `/api/ponte/pedidos`, executa na API local e devolve em `/api/ponte/respostas`. Permite Dot fora do PC e **vários Dots no mesmo mundo** (`[Dot]`, `[Dot de <conta>]`), identificados por `dot.id` (`local`, `principal`, `cta_…`).
- **Multiplayer**: só mundo single-player do host aberto para LAN; servidor dedicado não suportado.
- **Mobile**: não há Minecraft no celular; "mobile" = o agente fora do PC usando a ponte.
- **Testes**: 7 testes JUnit do núcleo (última execução registrada: 7/7); roteiro manual `tools/dot-test.ps1 smoke` (17 checks). Sem CI.

## 3. O que NÃO existe

Entidade do companion, renderer, modelo, textura, shader, animação, estados emocionais, customização de aparência, persistência além da config, histórico de conversa, pathfinding, inventário como ação, cancelamento de ações, pacotes de rede customizados, suporte glTF/GLB/morph (nem no Minecraft 26.4, nem nas dependências), anti-aliasing (o Minecraft 26.4 não tem).

## 4. Como o renderer do Minecraft 26.4 funciona (para implementar o avatar)

- Abstração de GPU `com.mojang.renderpearl` com backends **OpenGL e Vulkan** (`PreferredGraphicsApi`; Vulkan é "Experimental" nas opções; o dev local roda em Vulkan).
- Padrão **extract → submit**: `EntityRenderer.extractRenderState(T, S, partialTick)` e `submit(S, PoseStack, SubmitNodeCollector, CameraRenderState)`.
- **Geometria livre**: `submitNodeCollector.submitCustomGeometry(PoseStack, RenderType, (PoseStack.Pose pose, VertexConsumer vc) -> {...})`.
- **Eventos Fabric sem entidade**: `LevelRenderEvents.COLLECT_SUBMITS` (`LevelSubmitContext`: `submitNodeCollector()`, `poseStack()`), `LevelExtractionEvents.END_EXTRACTION` (`level()`, `camera()`, `deltaTracker()`).
- **Pipelines próprios**: `RenderPipeline.builder(...).withVertexShader(Identifier).withFragmentShader(Identifier).withDepthStencilState(new DepthStencilState(op, write, biasScale, biasConst)).withPrimitiveTopology(PrimitiveTopology.TRIANGLES)...build()`; `RenderType.create(String, RenderSetup)` é acessível graças aos transitive access wideners da Fabric API.
- **Vertex format de entidade**: Position, Color, UV0, UV1 (overlay), UV2 (lightmap), Normal. Sem tangentes.
- **Shader vanilla de entidade**: duas luzes direcionais fixas (0,6 + 0,4 ambiente), `color *= lightMapColor` (lightmap amostrado por UV2), overlay, fog no final. Matcap deve manter lightmap e fog.
- Luz por posição: `LightCoordsUtil.getLightCoords(level, pos)`; `OverlayTexture.NO_OVERLAY`.

## 5. Regras que devem ser preservadas

1. O mod continua **client-only** e visitantes LAN **sem o mod** continuam usando `/dotopia`.
2. O mundo só é lido/alterado no **server thread**; render só no **render thread**; nada de bloquear threads do jogo (I/O pesado fora).
3. Contratos públicos (API v1, eventos, ações, `config/dotopia.json`) **inalterados**.
4. Sessões antigas nunca afetam a nova; falhas de subsistemas opcionais **nunca derrubam o jogo** (padrão: avisar e seguir).
5. Segredos (`token`, `ponte.token`) nunca em log, chat ou arquivos versionados.
6. Avatar é **somente visual**: não influencia validação, ações nem eventos.

## 6. Arquivos a consultar

Ordem: `fabric.mod.json` → `DotopiaClient.java` (estado estático `session`, `EVENTS`; registro de eventos nas linhas 89-99) → `Session.java` → `EventLog.java` (`poll(after, 0)` não bloqueia) → `WorldOps.java:45-84` → `Actions.java:13-30` (identidade do Dot) → `Speech.java`/`VoiceInput.java` (sinais de fala/escuta) → `docs/DOT_MINECRAFT.md` (contrato de eventos).

## 7. Alterações proibidas sem revisão do Felipe

Mudar `Action`, `Actions.submit`, `ApiServer`, `Bridge`, `WorldOps`, `EventLog`, o formato dos eventos/config, `environment` do `fabric.mod.json`, versões de dependências; registrar `EntityType` ou conteúdo server-side; exigir o mod nos visitantes; adicionar dependências ao jar; fazer commit/push/deploy.

## 8. Decisões já tomadas (pelo código/docs)

Client-only; API local em loopback com Bearer; long polling (sem WebSocket); ações enumeradas e validadas; execução por tick com orçamento; sessão por entrada; idempotência por `request_id`; ponte de saída via Red com HTTPS obrigatório e rotas fixas; voz local (whisper.cpp) e TTS do Windows; chat como canal visível a todos.

## 9. Informações desconhecidas

Implementação do agente Dot (modelo, prompts, memória); requisito de shaderpacks; número-alvo de companions; tamanho físico desejado; formato/precisão do depth buffer; topologia das RenderTypes de entidade vanilla; comportamento de pipelines próprios no Vulkan; compatibilidade de `EntityType` customizada com visitantes vanilla (testar); desempenho real de morphs/fur no Minecraft.

## 10. Estratégia recomendada

1. **Avatar virtual client-side** em `dev.dotopia.avatar`, registrado com uma linha no entrypoint, atrás de flag `avatar.enabled`.
2. Estado lido de `DotopiaClient.session` e `DotopiaClient.EVENTS.poll(lastId, 0)` no client tick; spawn em `world.opened`, despawn em `world.closed`; follow suave do host.
3. Render via `LevelRenderEvents.COLLECT_SUBMITS` + `submitCustomGeometry`, RenderType próprio `TRIANGLES` com shader matcap (+lightmap, +fog) e **modo básico** de fallback com RenderType vanilla.
4. Loader GLB mínimo (subconjunto do pipeline do Breno), morphs em CPU (pesos negativos sem clamp), amostrador LINEAR/STEP/CUBICSPLINE, composição por anchors.
5. Mapear estados: `player.message`→atenção/thinking (heurística), `action.result say ok`→speaking (duração estimada), `action.result ok/erro`→success/error; eventos novos de fala/escuta só com aprovação.
6. PoC mínimo: esfera matcap que segue o host e reage a `action.result`, validada em OpenGL e Vulkan, sem regressões na matriz R1–R19 (`14_TESTING_AND_REGRESSION.md`).
