# 05 — Funcionalidades e regras de negócio

Status real por funcionalidade. "Testes" refere-se a `CoreLogicTest` (unitário) e ao roteiro manual `tools/dot-test.ps1` (E2E, DOCUMENTED como executado em 08/12/2026).

## Índice de status

| Funcionalidade | Status |
|---|---|
| Chat do jogador → Dot (`/dotopia`) | VERIFIED |
| Voz do jogador → Dot (push-to-talk + whisper) | VERIFIED no código; **não testado com microfone/whisper reais** (README:351) |
| Mensagens do Dot no chat (`say`) | VERIFIED |
| TTS do Dot | VERIFIED (testado com Microsoft Maria Desktop) |
| Percepção por mensagem (`surroundings`) | VERIFIED |
| `inspect` / `move` / `place_block` / `break_block` / `command` | VERIFIED |
| Sessões, idempotência, fila | VERIFIED + testes unitários |
| Ponte com o Red / vários Dots | VERIFIED (código dos dois lados) |
| Histórico de conversas / contexto conversacional / memória | **NOT IMPLEMENTED** no mod (o buffer de eventos é a única "memória", volátil) |
| Interrupção de respostas (cancelar fala) | **NOT IMPLEMENTED** |
| Navegação / pathfinding / movimento físico | **NOT IMPLEMENTED** (cursor lógico) |
| Inventário (ler/alterar) | **NOT IMPLEMENTED** como ação; só `held_item` na percepção; `command` permite `/give`, `/clear` |
| Interação com entidades | **NOT IMPLEMENTED** como ação; possível via `command` (`/summon`, `/kill`, `/tp`, `/effect`) |
| Planejamento / tarefas compostas / confirmações | **NOT IMPLEMENTED** no mod (responsabilidade do agente) |
| Cancelamento de ações enfileiradas | **NOT IMPLEMENTED** (só ao fechar a sessão) |
| Resumo de atividades | **NOT IMPLEMENTED** |
| Aparência / avatar / animações | **NOT IMPLEMENTED** |

---

## F1. Chat do jogador para o Dot (`/dotopia <mensagem>`)

- **Objetivo**: qualquer jogador no mundo do host fala com os Dots.
- **Entrada**: comando de servidor registrado em `DotopiaClient.java:77-87` (argumento `mensagem`, `StringArgument.greedyString()`).
- **Fluxo**: executor (server thread) valida `player != null`, `session != null` e que o servidor é o integrado do host (`:82`) → `playerMessage(server, s, p, "text", texto)` (`:171-195`): corta em 500 chars, `Action.cleanText` (remove `§x`, controla espaços/controles, rejeita vazio) → monta `data {source, text, player, host, surroundings}` → `EVENTS.publish(s.id, "player.message", d)` → broadcast `<nome> -> Dot: <texto>` em cinza.
- **Regras**: mensagem descartada se a sessão mudou (`s != session || !s.active`). Visitantes LAN **sem o mod** podem usar (o comando vive no servidor do host — README:114-115). `host` = `true` se quem falou é o dono da sessão.
- **Falhas**: sem sessão → `sendFailure("Dotopia: o Dot ainda nao esta pronto neste mundo.")`. Falha montando `surroundings` → mensagem é enviada sem ele (log de erro, `:185-190`).
- **Permissões**: nenhuma exigência de nível de permissão no comando (INFERRED: `Commands.literal` sem `.requires`).
- **Testes**: E2E manual (README:330).

## F2. Voz do jogador (push-to-talk)

- **Entrada**: tecla `key.dotopia.push_to_talk` (V) — `VoiceInput.clientTick:64-73`.
- **Fluxo**: pressionar → `begin` (exige sessão, `unavailableReason()==null`, nenhum job em curso) → worker `dotopia-voice`: `record()` (Java Sound, 16 kHz/16-bit/mono ou nativo 48/44,1/32/22,05 kHz convertido; leituras de 100 ms; até `max_record_seconds`=15) → descarta < 0,3 s → grava WAV temporário → `whisper-cli -m <modelo> -f <wav> -l pt -t <threads> -nt -np -otxt -of <base>` com `timeout_seconds`=60 → `cleanTranscript` remove `[BLANK_AUDIO]` e afins → `mc.execute → DotopiaClient.voiceMessage(s, text)` → `server.execute → playerMessage(..., "voice", ...)`.
- **HUD**: "● Gravando para o Dot Ns / 15s", "Transcrevendo...", "Gravacao curta demais", "Nao entendi o audio" (barra de ação).
- **Regras**: só o host (único com o mod e o whisper). Um job por vez (`AtomicBoolean busy`). Cancelado em `closeSession` (mata o processo, descarta resultado). WAV/TXT sempre apagados. Áudio/transcrição nunca logados (só durações).
- **Falhas**: whisper/modelo ausente, microfone sem formato compatível, timeout, exit ≠ 0 → aviso amarelo; `/dotopia` continua.
- **Testes**: unitário só de `cleanTranscript`. **Captura real e transcrição não testadas** (README:351-352).

## F3. Mensagens do Dot (`say`) e TTS

- **Entrada**: `POST /v1/actions {type:"say", args:{text}}` (≤ 500 chars, limpo).
- **Fluxo**: `WorldOps.onServerTick:69-74`: broadcast `[<nome do Dot>] texto` (aqua/branco, `dotLine`) para todos → `Minecraft.execute(() -> DotopiaClient.say(a, text))` → `speech.speak(text)` retorna `queued|disabled|unavailable|busy` → `publishResult(a, {displayed:true, tts}, ...)`.
- **TTS**: `Speech` (worker único, fila 8): `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy Bypass -File <tmp>/dotopia-speak-*.ps1`, texto via stdin UTF-8, `SpeechSynthesizer.Speak(string)` (texto literal, nunca SSML), voz = primeira pt-BR habilitada; timeout 30 s.
- **Regras**: o chat aparece mesmo se o TTS falhar; TTS só no PC do host. Medido: 6,3–8,8 s por frase de 48–61 caracteres (README:335; log local confirma 7,2–8,8 s).
- **Limitação importante para animação**: **não há evento de início/fim da fala**. `action.result` do `say` é publicado quando a fala é *enfileirada*, não quando termina (`DotopiaClient.java:198-203`).

## F4. Percepção (`surroundings` em cada `player.message`)

`Surroundings.of(ServerPlayer)` (`Surroundings.java:43-77`), só chunks já carregados, nunca força carregamento:

| Campo | Conteúdo | Limites |
|---|---|---|
| `player` | x/y/z (1 casa), `facing`, `yaw`, `health`, `max_health`, `food`, `on_ground`, `in_water`, `creative`, `held_item` | — |
| `dimension`, `biome` | ids | — |
| `time_of_day`, `is_day`, `raining`, `thundering` | relógio do overworld mod 24000; dia = `<12300 || >23850` | — |
| `standing_on` | bloco sob os pés | — |
| `obstacles` | 8 direções: `clear` / `wall` (+`block`, `climbable`) / `drop` (≥3) / `lava` / `unloaded`, com `distance` | alcance 16 |
| `nearby_blocks` | 15 blocos não-ar mais comuns | cubo raio 6 |
| `hazards` | mais próximo de cada perigo (lava, fogo, magma, cacto, TNT, ...) | raio 8 |
| `entities` | até 16 mais próximas: `type`, `name` (jogadores/nomeadas), posição, `distance`, `hostile` (`instanceof Enemy`), `health` | raio 24 |
| `chunks` | 5×5 chunks: `loaded`, `surface_min_y/max_y`, `surface_block` | raio 2 |

**Não percebe**: inventário completo, armadura/equipamentos, XP, efeitos, eventos (dano, morte, conquistas), sons. Percepção sob demanda adicional: ação `inspect` (blocos ao redor do cursor, raio 0–2, + todos os jogadores).

## F5. Ações no mundo

Validação na fronteira HTTP (`Action.parse`, `Action.java:46-70`) e no mundo (`WorldOps.run`, `:86-124`). Execução só no server thread, até 4 por tick.

| `type` | args (validação) | Efeito | Regras de mundo | `result` |
|---|---|---|---|---|
| `inspect` | `radius` 0–2 (padrão 1) | lê cubo em volta do cursor | blocos fora da altura/não carregados contados à parte | `dimension, player, players[], cursor, paused, max_radius, min_y, max_y, radius, blocks[], air, unloaded, outside_height` |
| `move` | `x,y,z` inteiros em ±30 000 000 | move o cursor | `target()`: altura, raio ≤ `max_radius` de algum jogador na dimensão, chunk carregado | `cursor, note` |
| `place_block` | `x,y,z`, `block_id` vanilla `(minecraft:)?[a-z0-9_]{1,64}` | `setBlock(UPDATE_ALL)` | só em ar; bloco existe; não negado; `canSurvive` | `x,y,z, placed` |
| `break_block` | `x,y,z` | `destroyBlock(pos, false)` (sem drops) | não ar; não negado | `x,y,z, removed` |
| `say` | `text` ≤ 500 | chat + TTS | — | `displayed, tts` |
| `command` | `command` ≤ 256 (com ou sem `/`) | `performPrefixedCommand` como o host, permissão **GAMEMASTER** (nível 2), mesmo sem cheats | `commands_enabled`; broadcast `[Dot] /cmd`; saída capturada (≤ 20 linhas) | `command, result, output[]` |

**Lista de negação** (`WorldOps.denied:163-167`): ids em `DENY` (bedrock, barrier, light, structure_void, portais e molduras, end_gateway, reinforced_deepslate, moving_piston, piston_head) + `GameMasterBlock` + qualquer bloco com block entity + dureza < 0 + `LiquidBlock` + `BaseFireBlock`.

**Erros de mundo** (`action.result.error`): `out_of_world_height`, `out_of_range`, `chunk_not_loaded`, `not_empty`, `already_empty`, `unknown_block`, `block_not_allowed`, `cannot_survive`, `place_failed`, `break_failed`, `command_failed`, `commands_disabled`, `session_closed`, `internal_error`.

**Construção**: não existe ação de estrutura; o agente compõe com vários `place_block` (um por pedido) ou usa `command` (`/fill`, `/setblock`) — esta última **sem** os limites de raio/negação (`docs/DOT_MINECRAFT.md:203-204`).

## F6. Sessões, fila e idempotência

- `POST /v1/actions` → `Actions.submit` (`Actions.java:40-69`): sessão ativa e igual a `session_id` senão `409 stale_session` (+`current_session_id`); chave `dot.id|request_id`; repetição idêntica → mesmo `202` sem reenfileirar; conteúdo diferente → `409 request_id_conflict`; fila cheia → `429 queue_full` (sem memorizar o `request_id`).
- Fingerprint = `action.toString()` do record (`Action.java:9-11`).
- LRU de 1024 chaves por sessão (`Session.java:31-37`, marcado `shortcut`).
- **Testes unitários**: `requestIdIsIdempotentPerSession`, `twoDotsHaveSeparateRequestIds`, `fullQueueIsRejectedWithoutRemembering`, `eventsAreOrderedAndWindowed`, `longPollWakesOnPublishAndTimesOut`, `parsesAndValidatesActions`.

## F7. Integração externa: ponte com o Red e vários Dots

- **Objetivo**: Dot fora do PC (nuvem/outra máquina/terminal sem loopback) e Dots de amigos no mundo do host.
- **Fluxo**: `Bridge.run` faz `GET <red>/api/ponte/pedidos?wait_ms=0|25000` com `Bearer redp_…` → para cada pedido `{id, metodo, caminho, consulta, corpo, dot}` um worker valida a rota (lista fixa), chama `http://127.0.0.1:<port>/<caminho>` com o token local e headers `X-Dotopia-Dot-Id`/`-Nome`, e devolve `POST <red>/api/ponte/respostas {id, status, corpo}`.
- **Regras**: `ponte.url` precisa ser `https://` (exceto `http://127.0.0.1|localhost`); token local nunca sai do PC; rota fora da lista → 404; falha local → 502 `bridge_error`. No Red: o Dot usa seu Bearer de editor; cada conta alcança as próprias pontes e as compartilhadas; `?ponte=`/`?conta=` escolhem.
- **Identidade no chat**: `[Dot]` (conta principal) / `[Dot de <conta>]`; `request_id` separados por Dot.
- **Testes**: E2E pela ponte local Docker 17/17 e produção com conexão estabelecida; **agente real pela internet e amigo real por LAN não testados** (README:342-349).

## F8. Configuração

`config/dotopia.json` — ver `08_IDENTITY_SECURITY_AND_PERSISTENCE.md` e `examples/dotopia.example.json`.
