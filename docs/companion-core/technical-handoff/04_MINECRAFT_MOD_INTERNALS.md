# 04 — Internals do mod: ciclo de vida, sessão e "entidade"

Todas as referências são ao commit `f0c7447`. Caminhos relativos a `src/main/java/dev/dotopia/`.

## 1. Entrypoints

| Tipo | Classe | Evidência |
|---|---|---|
| client | `dev.dotopia.DotopiaClient` (`ClientModInitializer`) | `fabric.mod.json:10-12` |
| main / server | **nenhum** (`environment: "client"`) | `fabric.mod.json:9` |

Consequência (VERIFIED/INFERRED): o mod só existe em clientes. A lógica "server-side" roda no **servidor integrado do próprio host** (mesma JVM), acessado com `Minecraft.getInstance().getSingleplayerServer()`. Em servidor dedicado o mod não carrega; em cliente conectado a servidor remoto, `openSession` retorna cedo (`DotopiaClient.java:104`).

## 2. Inicialização — `DotopiaClient.onInitializeClient()` (`DotopiaClient.java:54-100`)

Ordem exata (VERIFIED):

1. `Config.load(<configDir>/dotopia.json)` (`:56`) — cria/normaliza/regrava o arquivo; gera token de 48 hex se ausente ou < 16 chars (`Config.java:67-71`).
2. `EVENTS = new EventLog(CONFIG.event_buffer)`; `ACTIONS = new Actions(CONFIG.queue_capacity)` (`:57-58`).
3. `api = new ApiServer(CONFIG); apiError = api.start()` (`:60-63`) — bind em loopback; erro não derruba o jogo.
4. `bridge = new Bridge(CONFIG); if (apiError == null) bridge.start()` (`:65-67`) — a ponte só sobe se a API local subiu, para não repassar pedidos a outro programa que ocupe a porta.
5. `speech = new Speech(CONFIG.tts); speech.init()` (`:69-70`) — copia `speak.ps1` para arquivo temporário e checa voz pt-BR assíncronamente.
6. Registra categoria e tecla `key.dotopia.push_to_talk` (padrão **V**) com `KeyMappingHelper` (`:72-73`); cria `VoiceInput` (`:74`).
7. Registra o comando de servidor `/dotopia <mensagem>` (`StringArgument.greedyString()`) via `CommandRegistrationCallback` (`:77-87`).
8. Registra eventos (`:89-99`): `ClientPlayConnectionEvents.JOIN → openSession`, `DISCONNECT → closeSession("disconnect")`, `ClientLifecycleEvents.CLIENT_STOPPING → closeSession + stop de tudo`, `ClientTickEvents.END_CLIENT_TICK → clientTick`, `ServerTickEvents.END_SERVER_TICK → WorldOps::onServerTick`.

**Não há** (VERIFIED): registro de entidades, block entities, itens, renderers, model layers, shaders, resource reload listeners, pacotes de rede customizados, data attachments ou persistência no save.

Recursos carregados: apenas `assets/dotopia/lang/*.json` (nomes da tecla) e o script `dotopia/speak.ps1` lido via `getResourceAsStream` (`Speech.java:36`).

## 3. Ciclo de sessão

```mermaid
stateDiagram-v2
    [*] --> SemSessao
    SemSessao --> Pendente: JOIN em mundo single-player (openSession)
    Pendente --> Ativa: primeiro server tick que encontra o player (promote)
    Pendente --> SemSessao: DISCONNECT / CLIENT_STOPPING
    Ativa --> SemSessao: DISCONNECT / CLIENT_STOPPING (closeSession)
    Ativa --> Pendente: novo JOIN (closeSession replaced + nova sessao)
```

| Etapa | Método | Thread | O que acontece |
|---|---|---|---|
| Entrada no mundo | `openSession(mc)` (`:102-116`) | client | Só se `mc.hasSingleplayerServer()` e `mc.player != null`. Fecha sessão anterior (`"replaced"`), cria `pending = new Session(uuid do player, levelName, snapshot inicial)`. Mostra avisos (API desligada, ponte não conectada, voz/TTS indisponíveis). |
| Promoção | `promote(s, player)` (`:122-133`), chamado por `WorldOps.onServerTick:47-51` | server | Quando o servidor integrado já tem o player: corrige posição/cursor reais, `session = s`, publica `world.opened` (sem `session_id` em `data`, pois o evento já o carrega). Motivo documentado no comentário `:118-121`: o JOIN do cliente chega antes da posição real. |
| Tick do cliente | `clientTick(mc)` (`:150-155`) | client | Atualiza `snapshot.paused` (só o cliente sabe que está pausado) e trata a tecla V. |
| Tick do servidor | `WorldOps.onServerTick` (`WorldOps.java:45-84`) | server | Ignora servidores que não sejam o integrado do host. Atualiza snapshot do host; se o host mudou de dimensão, move o cursor para a posição dele. Executa até `actions_per_tick` ações. |
| Saída / desconexão | `closeSession(reason)` (`:136-148`) | client | `active=false`, `session=null`, cancela voz, esvazia fila publicando `action.result` `session_closed` para cada ação, publica `world.closed {reason, level_name}`. |
| Encerramento do jogo | `CLIENT_STOPPING` (`:91-97`) | client | `closeSession("client_stopping")`, `bridge.stop()`, `api.stop()`, `voice.shutdown()`, `speech.shutdown()`. |

Comportamentos de borda (VERIFIED):

- **Mudança de dimensão**: não fecha sessão; `snapshot.dimension` muda e o cursor é teleportado para o host (`WorldOps.java:57-60`).
- **Reconexão / reabrir o mesmo save**: nova sessão com novo `session_id` (`Session.java:19`); ações com sessão antiga → `409 stale_session`.
- **Reinício do jogo**: novo `INSTANCE_ID`; IDs de eventos recomeçam em 1; cursores antigos → `410`.
- **Pausa**: o servidor integrado para de tickar; a API continua aceitando (202 com `paused: true`), e as ações executam ao despausar (`Actions.java:58-65`).
- **Morte do host**: **não tratada especificamente** (INFERRED: `getPlayer(uuid)` continua retornando o `ServerPlayer`; ações seguem). 
- **Salvamento**: o mod não salva nada no mundo. **Resource reload**: sem listeners.

## 4. Operações que exigem a main thread

| Operação | Thread exigida | Como o código garante |
|---|---|---|
| Ler/alterar blocos, rodar comandos, ler entidades | server thread | Só em `WorldOps.onServerTick` e no executor do comando `/dotopia`; `voiceMessage` usa `server.execute(...)` (`DotopiaClient.java:161`) |
| Montar `Surroundings` | server thread | chamado dentro de `playerMessage` (server) |
| HUD / mensagens ao player local | client (Render) thread | `mc.execute(...)` em `VoiceInput` (`:115,118,127,134`) |
| TTS | client thread → worker `dotopia-tts` | `Minecraft.getInstance().execute(() -> DotopiaClient.say(...))` (`WorldOps.java:72`) |
| **Renderização futura do avatar** | Render thread (extract + submit) | PROPOSED — ver `09_RENDERER_DEEP_DIVE.md` |

## 5. Como o companion é representado hoje

**Resposta curta: o companion não tem representação no mundo.** VERIFIED.

| Pergunta do briefing | Situação atual |
|---|---|
| Entidade registrada? | **Não.** Nenhum `EntityType` é registrado. |
| Entidade virtual / client-side / overlay? | **Não.** Nada é desenhado. A única UI é texto de chat e a *overlay message* da barra de ação durante a gravação (`VoiceInput.java:71`). |
| Renderização vinculada ao jogador? | **Não.** |
| Classe principal | Identidade: `Actions.Dot` (record `id`, `name`) — `Actions.java:16-30`. Estado espacial: `Session` (cursor + snapshot). |
| Identificador | `Dot.id`: `"local"` (API local sem header) ou o `id` da conta do Red (`principal`, `cta_…`) vindo do header `X-Dotopia-Dot-Id` (regex `[A-Za-z0-9_-]{1,64}`). Nome: `"Dot"` ou `"Dot de <conta>"` (header `X-Dotopia-Dot-Nome`, URL-encoded, limpo, máx. 40 chars). |
| Registro / spawn / despawn | Não existem. O "nascimento" lógico é `world.opened`; o "fim" é `world.closed`. |
| Ownership / associação ao jogador | A sessão pertence ao host (`Session.playerUuid`). Todos os Dots compartilham **uma** sessão e **um** cursor por mundo (o cursor é por sessão, não por Dot — INFERRED do código: `Session` tem um único cursor). |
| Posição / rotação / movimento / seguimento / teleporte | Só o **cursor** (inteiros de bloco): nasce na posição do host, muda por `move`, segue o host em mudança de dimensão. Sem rotação, física, pathfinding ou caminhada (`WorldOps.java:89-96`: "cursor logico: posicao para a API, sem entidade ou caminhada"). |
| Distância do jogador | Ações de bloco exigem alvo a ≤ `max_radius` (32) de **qualquer** jogador na dimensão (`WorldOps.target:170-179`). O cursor em si não tem limite além da validação de `move`. |
| Hover, bounding box, hitbox, colisão, interação | Inexistentes. |
| Sincronização / visibilidade para outros jogadores | Só chat: linhas `[Dot] texto` e `[Dot] /comando` são broadcast pelo servidor integrado (`WorldOps.java:71,149`); visíveis a visitantes sem mod. |
| Persistência | Nenhuma. |
| Morte / dimensão / multiplayer | Ver seção 3 e `12_MOBILE_AND_MULTIPLAYER.md`. |

### Separação de estados (para a integração)

| Estado | Onde | Pode ser lido pelo avatar sem mudar a lógica? |
|---|---|---|
| Lógico do companion | `Actions.Dot` (por pedido), `Session.cursor*` | Sim: `DotopiaClient.session` é `volatile` e package-private; `cursorJson()` existe |
| Do jogador | `Session.snapshot` (posição/dimensão/pausa) e o próprio `LocalPlayer` no cliente | Sim |
| Recebido da API | Eventos no `EventLog` (`player.message`, `action.result`) | Sim: `EVENTS.poll(after, 0)` é não bloqueante com `waitMs=0` |
| Persistido | Só `Config` | — |
| Visual | **Inexistente** | Precisa ser criado (PROPOSED) |

**O que pode ser substituído visualmente sem alterar o comportamento lógico:** tudo, porque não há visual. Um avatar pode ser adicionado como **observador puro** de `Session` + `EventLog` + player local, sem tocar `Action`, `Actions`, `WorldOps`, `ApiServer` ou `Bridge` (PROPOSED, ver `16_INTEGRATION_ROADMAP.md`).

## 6. Trechos centrais

`DotopiaClient.java:122-133` — promoção da sessão (ponto natural para "spawn" do avatar):

```java
static synchronized void promote(Session s, ServerPlayer player) {
    if (pending != s) return;
    pending = null;
    BlockPos bp = player.blockPosition();
    String dim = player.level().dimension().identifier().toString();
    s.moveCursor(dim, bp.getX(), bp.getY(), bp.getZ());
    s.snapshot = new Session.Snapshot(dim, player.getX(), player.getY(), player.getZ(), false);
    session = s;
    JsonObject d = s.toJson();
    d.remove("session_id");
    EVENTS.publish(s.id, "world.opened", d);
}
```

`WorldOps.java:62-83` — execução por tick (ponto onde "executing/success/error" acontecem):

```java
for (int i = 0; i < DotopiaClient.CONFIG.actions_per_tick; i++) {
    Actions.Pending a = DotopiaClient.ACTIONS.poll();
    if (a == null) return;
    if (a.session() != s || player == null) {
        DotopiaClient.publishResult(a, null, "session_closed", "a sessao desta acao foi encerrada");
        continue;
    }
    if (a.action() instanceof Action.Say say) {
        server.getPlayerList().broadcastSystemMessage(dotLine(a.dot().name(), say.text()), false);
        Minecraft.getInstance().execute(() -> DotopiaClient.say(a, say.text()));
        continue;
    }
    try {
        DotopiaClient.publishResult(a, run(a.action(), player.level(), player, s, a.dot().name()), null, null);
    } catch (Reject r) { ... } catch (RuntimeException e) { ... }
}
```
