# 18 — Mapa do código-fonte e ordem de leitura

Commit `f0c7447`. Caminhos relativos à raiz do repositório.

## 1. Reading order para a integração visual (leia nesta ordem)

| # | Arquivo | Por quê | Foco |
|---|---|---|---|
| 1 | `src/main/resources/fabric.mod.json` | client-only, entrypoint, dependências | linhas 9-18 |
| 2 | `src/main/java/dev/dotopia/DotopiaClient.java` | hub de estado e ciclo de vida; onde registrar o avatar | 41-46, 54-100, 102-148, 150-155 |
| 3 | `src/main/java/dev/dotopia/Session.java` | posição do host, cursor, `session_id` | inteiro (84 l.) |
| 4 | `src/main/java/dev/dotopia/EventLog.java` | como observar eventos sem bloquear (`poll(after, 0)`) | 45-79 |
| 5 | `src/main/java/dev/dotopia/WorldOps.java` | quando ações começam/terminam (sinais de animação) | 45-84 |
| 6 | `src/main/java/dev/dotopia/Actions.java` | identidade do Dot (`Dot.id`, `name`) | 13-30 |
| 7 | `docs/DOT_MINECRAFT.md` | contrato de eventos visto pelo agente | 114-141, 175-217 |
| 8 | `src/main/java/dev/dotopia/Speech.java` / `VoiceInput.java` | estados speaking/listening (sem eventos hoje) | `Speech.speak:62-89`; `VoiceInput` 39-45, 64-73 |
| 9 | `build.gradle`, `gradle.properties` | versões | inteiro |
| 10 | `evidence/mc-26.4-render-api-surface.md` (deste pacote) | APIs de render disponíveis | inteiro |

Não é necessário ler em detalhe para o avatar: `ApiServer`, `Bridge`, `Action`, `Surroundings`, `Config` (a não ser para entender contratos).

## 2. Mapa de arquivos

Legenda: **CORE** preservar · **INTEGRATION** provável ponto de alteração · **RENDERING** visual · **CONFIGURATION** · **NETWORK** · **PERSISTENCE** · **TEST** · **OPTIONAL**.

| Caminho | Classe/símbolos | Responsabilidade | Depende de | Usado por | Estado controlado | Risco de alteração | Extensão possível | Classe |
|---|---|---|---|---|---|---|---|---|
| `src/main/resources/fabric.mod.json` | — | metadados, entrypoint `client`, deps | — | Fabric Loader | — | Médio (mudar `environment` muda tudo) | adicionar 2º entrypoint client do avatar | CONFIGURATION / INTEGRATION |
| `DotopiaClient.java` | `DotopiaClient`, `onInitializeClient`, `openSession`, `promote`, `closeSession`, `clientTick`, `voiceMessage`, `playerMessage`, `say`, `publishResult`; estáticos `LOG, GSON, INSTANCE_ID, CONFIG, EVENTS, ACTIONS, session, pending` | entrypoint, ciclo de sessão, `/dotopia`, eventos | todos | `WorldOps`, `VoiceInput`, `ApiServer` | sessão ativa/pendente | **Alto** | 1 linha de registro do avatar após `:99` | CORE + INTEGRATION |
| `Session.java` | `Session`, `Snapshot`, `Accepted`, `moveCursor`, `cursorJson`, `toJson` | sessão, snapshot de posição, cursor, LRU de idempotência | Gson | todos | posição, cursor, aceitação | Médio | getters públicos se o avatar ficar em outro pacote | CORE |
| `EventLog.java` | `EventLog`, `Event`, `Gone`, `publish`, `latest`, `poll` | buffer de eventos + long poll | Gson | `ApiServer`, `DotopiaClient` | eventos | Médio | consumidor adicional (avatar) | CORE |
| `Actions.java` | `Actions`, `Pending`, `Dot`, `Outcome`, `submit`, `poll`, `drain`, `error` | fila, idempotência, identidade do Dot | `Action`, `Session` | `ApiServer`, `WorldOps`, `DotopiaClient` | fila | Médio | evento opcional `action.accepted` | CORE |
| `Action.java` | `Action` (sealed), `Inspect`, `Move`, `PlaceBlock`, `BreakBlock`, `Say`, `Command`, `parse`, `cleanText` | validação de ações | Gson | `ApiServer`, `Actions`, `WorldOps` | — | Alto (contrato público) | — | CORE |
| `WorldOps.java` | `WorldOps`, `onServerTick`, `run`, `command`, `denied`, `target`, `inspect`, `dotLine`, `Reject`, `DENY` | execução no mundo | Minecraft server, `Actions`, `Session` | Fabric `ServerTickEvents` | mundo | **Alto** | nenhuma para o avatar | CORE |
| `Surroundings.java` | `Surroundings.of` e auxiliares | percepção por mensagem | Minecraft server | `DotopiaClient.playerMessage` | — | Médio | — | CORE |
| `ApiServer.java` | `ApiServer`, `start`, `stop`, `handle`, `session`, `events`, `actions` | API REST local | JDK HttpServer, `Actions`, `EventLog` | agente, `Bridge` | — | Alto (contrato) | — | NETWORK |
| `Bridge.java` | `Bridge`, `start`, `stop`, `run`, `handle`, `ROUTES` | ponte com o Red | JDK HttpClient, `Config` | `DotopiaClient` | status da ponte | Médio | (futuro) aparência vinda do Red | NETWORK |
| `Config.java` | `Config`, `Voice`, `Tts`, `Ponte`, `load`, `clamp` | config JSON | Gson | todos | config | Médio | bloco opcional `avatar` | CONFIGURATION / PERSISTENCE |
| `Speech.java` | `Speech`, `init`, `speak`, `shutdown` | TTS | PowerShell, `speak.ps1` | `DotopiaClient` | `available`, `status` | Baixo | callback de fim de fala | OPTIONAL / INTEGRATION |
| `VoiceInput.java` | `VoiceInput`, `clientTick`, `begin`, `cancel`, `job`, `record`, `transcribe`, `cleanTranscript` | push-to-talk + whisper | Java Sound, whisper | `DotopiaClient` | `recording`, `busy` | Baixo | getter de `recording` para "listening" | OPTIONAL / INTEGRATION |
| `src/main/resources/dotopia/speak.ps1` | — | script TTS | System.Speech | `Speech` | — | Baixo | — | OPTIONAL |
| `src/main/resources/assets/dotopia/lang/*.json` | — | nomes da tecla | — | Minecraft | — | Baixo | strings de UI do avatar | CONFIGURATION |
| `src/test/java/dev/dotopia/CoreLogicTest.java` | 7 testes | testes do núcleo | JUnit | Gradle | — | Baixo | testes do loader GLB/amostrador (puros) | TEST |
| `tools/dot-test.ps1` | modos `smoke/echo/watch/stale` | E2E manual | curl.exe | dev | — | Baixo | — | TEST |
| `build.gradle`, `gradle.properties`, `settings.gradle` | — | build | Loom | Gradle | versões | Alto (upgrade) | não alterar versões na integração | CONFIGURATION |
| `README.md`, `docs/DOT_MINECRAFT.md` | — | documentação | — | humanos/agente | — | Baixo | documentar o avatar | — |
| *(novo, PROPOSED)* `src/main/java/dev/dotopia/avatar/*` | `AvatarSystem`, `AvatarController`, `AvatarAssets`, `GlbLoader`, `AvatarRenderer`, `AvatarPipelines`, `AvatarRenderState` | avatar | Fabric rendering, MC render | `DotopiaClient` (registro) | estado visual | — | — | RENDERING |
| *(novo, PROPOSED)* `src/main/resources/assets/dotopia/{avatar,shaders/core,textures}/*` | — | assets/shaders | — | avatar | — | — | — | RENDERING |

## 3. Símbolos-chave por linha

| Símbolo | Local |
|---|---|
| `DotopiaClient.session` / `pending` | `DotopiaClient.java:44-46` |
| Registro de eventos Fabric | `DotopiaClient.java:89-99` |
| Comando `/dotopia` | `DotopiaClient.java:77-87` |
| `promote` (world.opened) | `DotopiaClient.java:122-133` |
| `closeSession` (world.closed) | `DotopiaClient.java:136-148` |
| `playerMessage` (player.message) | `DotopiaClient.java:171-195` |
| `publishResult` (action.result) | `DotopiaClient.java:205-217` |
| `EventLog.poll` | `EventLog.java:58-79` |
| `Session.toJson` / `cursorJson` | `Session.java:57-83` |
| `Actions.Dot.of` | `Actions.java:20-29` |
| `Actions.submit` | `Actions.java:40-69` |
| `WorldOps.onServerTick` | `WorldOps.java:45-84` |
| `WorldOps.target` / `denied` | `WorldOps.java:163-179` |
| `Speech.speak` | `Speech.java:62-89` |
| `VoiceInput.recording` | `VoiceInput.java:42` |
| `ApiServer.handle` (rotas) | `ApiServer.java:66-98` |
| `Bridge.run` / `handle` | `Bridge.java:78-167` |
| `Config` campos/clamps | `Config.java:15-47, 72-80` |

## 4. Alterações proibidas sem revisão do Felipe

- Qualquer mudança em `Action`, `Actions.submit`, `ApiServer`, `Bridge`, `WorldOps`, `EventLog`, formato de eventos ou de `config/dotopia.json` existente.
- `fabric.mod.json` `environment`, versões de dependências, registro de `EntityType`/conteúdo server-side.
- Qualquer coisa que exija o mod nos clientes visitantes.
