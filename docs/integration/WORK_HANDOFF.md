# DOTOPIA — Work Handoff (Avatar Runtime, Integrations 01–03)

> **Documento histórico (Integrations 01–03).** O estado atual está em [`../ARCHITECTURE.md`](../ARCHITECTURE.md) e em [`integration-05-report.md`](integration-05-report.md).

Documento de passagem para continuar a implementação fora do Claude Code. É objetivo: aponta para os documentos
existentes em vez de repeti-los. Data: 2026-12-12.

## 1. Estado atual
- **Integrations 01, 02 e 03 concluídas** e aguardando revisão do Breno. A **Integration 04 não foi iniciada**.
- O mod roda no Minecraft Java 26.4 (Fabric, client), com o Companion Core do Felipe e o Avatar Runtime opcional:
  - os 11 corpos da V1, Smooth e Fuzzy, Vulkan e OpenGL;
  - os estados do companion (IDLE, LISTENING, WAITING_RESPONSE, SPEAKING, EXECUTING_ACTION, RELAXED);
  - olhar dirigido, seguidor com desvio de blocos e reações.
- **Testes:** `gradlew build` verde, **82 testes** (43 das Integrations 01–02 + 39 novos), smoke do Core verde.
- **Histórico sanitizado antes da publicação:**
  - e-mail dos commits trocado pelo noreply do GitHub do Breno;
  - caminho local com usuário removido de `avatar-engine/reports/phase-00/task-01-report.md` e de
    `docs/integration/integration-01-progress.md`.
  - O código ficou idêntico, e `main` e o histórico do Felipe não foram tocados. Detalhes no §12 de
    `integration-03-report.md`.

## 2. Branch e commit
- Repositório: https://github.com/FelipeSGomes06/Dotopia
- Branch: `feature/avatar-runtime-integration`, a partir de `main` em `f0c7447`. Não há merge na `main`.
- Commit publicado: o topo do branch, o commit que adiciona este arquivo. O SHA é informado na mensagem de entrega,
  e `git log -1` mostra o mesmo.

## 3. Arquitetura (onde ler)
| Parte | O que é | Ler |
|---|---|---|
| Companion Core (Felipe) | API REST local, ponte Red, voz, TTS, ações no mundo | `docs/companion-core/technical-handoff/00_START_HERE.md`, `03_SYSTEM_ARCHITECTURE.md`, `07_API_AND_NETWORK_CONTRACTS.md`, `18_SOURCE_CODE_MAP.md` |
| Avatar Engine (pipeline de assets, Blender) | Fonte dos GLB, catálogo, contratos; produção da V1 encerrada | `avatar-engine/CLAUDE.md`, `avatar-engine/docs/architecture/runtime-integration-handoff.md`, `renderer-integration-contract.md`, ADRs em `avatar-engine/docs/adr/` |
| Avatar Runtime (no mod) | Carrega os GLB da release V1, compõe, anima e desenha no cliente | `docs/integration/integration-01-report.md` (carga e render), `integration-02-report.md` (rig, animação, matcap), `integration-03-report.md` (estados, olhar, seguidor, fronteira com o Core) |

Fronteira Core → avatar: `src/main/java/dev/dotopia/CompanionActivity.java`. São sinais somente leitura, sem texto
de conversa, numa fila limitada. O Core não depende do avatar. A tabela de estados está no §5 de
`integration-03-report.md`.

## 4. Build e testes
```powershell
$env:JAVA_HOME = "<caminho do JDK 25>"
.\gradlew build                 # compila e roda os 82 testes
.\gradlew test                  # só testes (resultados em build/test-results/test/*.xml)
.\gradlew runClient --args="--quickPlaySingleplayer <mundo-de-teste>"
.\tools\dot-test.ps1 smoke      # smoke da API do Core, com o jogo aberto num mundo
```
JDK, Gradle e o resto do ambiente: `docs/companion-core/technical-handoff/13_DEVELOPMENT_SETUP.md`.

## 5. Classes relevantes para a customização
Todas em `src/main/java/dev/dotopia/avatar/`.

| Classe | Papel |
|---|---|
| `model/AvatarAppearance` | Record imutável `(body, color, eyes, material, accessory)` com `withX(...)`. É a aparência inteira |
| `asset/AvatarCatalog` | Lê o catálogo da release. `resolve(appearance)` devolve uma combinação válida e a lista de substituições; também tem `defaultAppearance()` e `colorSrgb(id)` (swatch da UI) |
| `asset/AvatarModelLoader` | `load(appearance)` → `AvatarModel` (GLB do corpo + rosto + acessório, materiais, clipes, olhar). Faz I/O: rodar fora da thread de render |
| `asset/AvatarResources`, `AvatarAssetPaths` | Acesso aos arquivos da release dentro do jar (`classpath`) |
| `AvatarSettings` | `config/dotopia-avatar.json`: `enabled`, `scale` (0,1–2,0; padrão 0,5), `placement`, `appearance`, `companion_dot` |
| `AvatarClient` | Ciclo de vida: carrega na entrada do mundo, tick (sinais, seguidor), render (`COLLECT_SUBMITS`) |
| `render/AvatarRenderer` + `AvatarRenderTypes` | Desenha um `AvatarModel` numa `PoseStack`, com uma `AvatarPose` |
| `animation/AvatarAnimator` + `AvatarPose` | Pose do frame: clipe idle, comportamento, rosto e olhar |

## 6. Reutilizar o renderer numa interface (proposta)
O renderer não depende do mundo:
`AvatarRenderer.submit(collector, poseStack, pose, offsetX, offsetY, offsetZ, yaw, scale, packedLight)`.

Para uma prévia na UI:
1. Criar um `AvatarRenderer` próprio da tela com o `AvatarModel` carregado, além de `AvatarPose` e `AvatarAnimator`.
2. A cada frame, chamar `animator.update(segundos, pose, input)` com `input.state = IDLE` e o olhar apontado para a
   câmera da prévia (`playerYaw` / `playerPitch`).
3. Chamar `submit` com luz máxima (o valor empacotado de luz cheia; confirmar o nome da constante no 26.4, hoje o
   mundo usa `LightCoordsUtil.getLightCoords`) e a `PoseStack` da tela.

Ainda não verificado: o caminho de submissão da GUI no 26.4. A Integration 01 usou `COLLECT_SUBMITS` do mundo,
então a primeira tarefa é confirmar a API de render de GUI.

## 7. Carregar e atualizar a aparência
- **Hoje:** a aparência vem de `config/dotopia-avatar.json` e é carregada uma vez, na entrada do mundo
  (`AvatarClient.startLoading`, com `CompletableFuture` e troca na thread do cliente). Uma combinação inválida cai no
  padrão do catálogo, com aviso no log; o jogo nunca cai.
- **Proposta para trocar em tempo real:**
  1. carregar o novo `AvatarModel` em worker, como em `startLoading`;
  2. na thread do cliente, trocar `loadedModel` (o render já recria `AvatarRenderer` e `AvatarAnimator` quando o
     modelo muda: `prepare(m)`);
  3. gravar o JSON com `AvatarSettings`.
  - A persistência por `Dot.id` está proposta em `docs/companion-core/technical-handoff/11_CUSTOMIZATION_AND_STATE.md`.

## 8. Contratos e schemas
- **Assets V1 (canônicos):** `avatar-engine/exports/release-v1-rc/`, com:
  - `RELEASE_MANIFEST.json`;
  - `catalog/`;
  - `contracts/face_fitting.v1.json` (limites de olhar por combinação);
  - `contracts/expressions.v1.json`;
  - `contracts/bodies/`, `contracts/accessories/`, `body-attachment-contract.schema.json`;
  - `models/`, `materials/`, `textures/`, `samples/`.
- **Olhar:** `avatar-engine/docs/specifications/gaze-interpolation-contract.md`.
- **Schemas do engine:** `avatar-engine/schemas/` (catálogo, attachment profile, contrato de corpo, configuração do
  companion).
- **Core:**
  - `docs/companion-core/technical-handoff/contracts/` (OpenAPI da API local e da ponte Red);
  - `schemas/` (ação, evento, `appearance-config.PROPOSED`);
  - `21_INTEGRATION_CONTRACT.json`.

## 9. Limitações conhecidas
Detalhe no §11 de `integration-03-report.md`.
- **Escala 0,5:** ainda não confirmada pelo Breno.
- **Hitch de shader:** pico de ~72 ms no primeiro bloco de frames depois de carregar.
- **Multiplayer:** cada jogador vê o próprio Dot e os Dots dos outros num mundo aberto por LAN, se todos tiverem o mod. A aparência e a escala vão pelo servidor do mundo (`DotSync`). Os Dots dos outros ficam em IDLE: a atividade do Core (fala, ações) só anima o Dot local. Teste: `tools/two-dots-test/`.
- **LISTENING:** não visto no jogo (whisper-cli não instalado na máquina de teste). Coberto por teste unitário.
- **Luz:** no escuro o avatar escurece, como as entidades.
- **Giro do corpo:** ao olhar um bloco atrás de si o corpo gira até 55° (3/4 de perfil).
- **Captura de vídeo:** com Vulkan, o PrintWindow deu quadros pretos; usar a captura da área da janela na tela.

## 10. Pendências para a Integration 04
Escopo oficial a confirmar com o Breno. Proposta alinhada ao §3 do roadmap
(`docs/companion-core/technical-handoff/16_INTEGRATION_ROADMAP.md`, etapas 11–12):
- interface de customização (tela in-game, comando ou Red: **decisão pendente**) com prévia usando o renderer (§6);
- troca de aparência em tempo real (§7) e persistência por `Dot.id`;
- seletores a partir do catálogo V1: 11 corpos, 10 cores, olhos Oval/Dot, Smooth/Fuzzy, acessórios
  nenhum/fones/coroa/gravata;
- confirmar a escala 0,5.

## 11. Pendências para a Integration 05
Proposta (etapas 13–15 do roadmap):
- regressão completa R1–R25 (`14_TESTING_AND_REGRESSION.md`) e desempenho em Vulkan e OpenGL;
- multiplayer e visibilidade para outros jogadores (`12_MOBILE_AND_MULTIPLAYER.md`);
- hitch de shader, LISTENING com voz real;
- empacotamento e release; avaliar Git LFS antes de crescer os binários (hoje ~20 MiB, maior arquivo 0,5 MB).

## 12. Relatórios e evidências
- Integrações: `docs/integration/integration-0{1,2,3}-report.md` e `-progress.md`.
- Evidências: `docs/integration/evidence/`, incluindo `int03-contact-sheet.jpg` e `int03-conversa-simulada.mp4`.
- Handoff do Felipe (Core): `docs/companion-core/technical-handoff/`.
- Engine: `avatar-engine/reports/` (fases 00–04) e `avatar-engine/docs/`.
- Instruções permanentes: `CLAUDE.md` (raiz) e `avatar-engine/CLAUDE.md`.

## 13. Validar alterações no Minecraft
1. Use um **mundo descartável**, nunca um mundo pessoal. `runClient --args="--quickPlaySingleplayer <mundo>"`
   abre direto.
2. Configure `run/config/dotopia-avatar.json` com `appearance` (ids do catálogo), `scale` e `enabled`.
3. Confira no log (`run/logs/latest.log`, logger `dotopia/avatar`):
   - "Avatar carregado: …";
   - "Avatar: sombreamento matcap";
   - mudanças "Avatar: atividade X -> Y" e "Avatar: reacao …".
4. Troque o backend em `run/options.txt` (`preferredGraphicsBackend:"opengl"` ou `"default"` para Vulkan) e teste
   os dois. Teste Smooth e Fuzzy.
5. Sem agente externo, simule chamando a API local (token em `run/config/dotopia.json`; contrato no OpenAPI) e
   **rotule como simulado**.
6. Medir CPU: `-Ddotopia.avatar.profile=true` (média e máxima a cada 1.200 frames no log).
7. Um estado específico pode ser fixado com `-Ddotopia.avatar.preview=<ESTADO>`. É só fixture de teste e aparece
   como simulado no log.
8. Antes de publicar: `gradlew build`, `tools/dot-test.ps1 smoke` e auditoria de dados pessoais (`git log -p`).
