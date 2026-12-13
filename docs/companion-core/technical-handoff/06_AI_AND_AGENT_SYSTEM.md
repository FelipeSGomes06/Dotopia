# 06 — Inteligência artificial e sistema de agente

## 1. Constatação principal

**Não existe camada de IA no repositório Dotopia nem no servidor Red.** VERIFIED:

- README:8-9: "MCP, conta do Dot, modelos de linguagem e nuvem ficam fora desta entrega."
- `docs/DOT_MINECRAFT.md:18`: "**Quem pensa é você.** A API não decide nada: ela só traz o que o jogador disse e executa o que você mandar."
- Nenhuma dependência, import, URL ou string de provedor de IA (Anthropic, OpenAI, Gemini, MCP, LLM) no Dotopia ou no backend/Android/painel do Red (busca textual executada).

O "Dot" é um **agente externo** que consome a API. Sua implementação (provedor, modelo, prompts, memória, ferramentas, retries) é **UNKNOWN** — nenhum repositório acessível a contém. Os documentos do projeto indicam que ele opera a partir de um **terminal** com PowerShell e `curl.exe` (`docs/DOT_MINECRAFT.md:1-5, 37-47`), e que o mesmo Dot publica notícias no Red com token de editor (`docs/DOT_MINECRAFT.md:53-54`, `Dot_No_Android/docs/DOT_PUBLICAR.md`). **Fonte necessária para confirmar**: repositório/configuração do agente Dot (Felipe).

| Item do briefing | Situação |
|---|---|
| Provedor / modelos / SDKs | UNKNOWN (externo) |
| Prompts / system instructions | UNKNOWN. O que existe é o **guia em linguagem natural** `docs/DOT_MINECRAFT.md`, escrito em 2ª pessoa para o agente ("Este guia é para você, Dot") — funciona como instrução de uso de ferramentas (DOCUMENTED) |
| Contexto enviado | O mod envia `player.message` com `surroundings`; o agente pode pedir `inspect`. O que o agente coloca no contexto do modelo é UNKNOWN |
| Ferramentas | As **seis ações** da API + leitura de eventos/sessão (seção 2) |
| Function/tool calling, MCP | NOT IMPLEMENTED no projeto; a API é REST pura. Um MCP server é uma possibilidade futura (README:8) |
| Structured outputs / parsing | O mod faz parsing estrito do JSON de ações (`Action.parse`) |
| Memória / histórico | NOT IMPLEMENTED no mod (buffer de eventos volátil, 1024) |
| Planejamento | NOT IMPLEMENTED no mod (exemplo de plano em `docs/DOT_MINECRAFT.md:229-241`) |
| Timeouts | long poll ≤ 25 s; whisper 60 s; TTS 30 s; ponte 45 s/request, Red `wait_ms`+15 s |
| Retries | Do lado do agente: reenviar com o mesmo `request_id` é seguro (idempotência). Do lado do mod: só a ponte reconecta com backoff |
| Rate limits | fila de 64 ações (429), 4 long polls (429), 4 ações/tick, ponte 64 pedidos em curso (429 no Red) |
| Streaming / cancelamento | NOT IMPLEMENTED |
| Fallbacks | voz → `/dotopia`; TTS → só chat |

## 2. Ferramentas disponíveis ao agente (schemas)

Schemas JSON completos em `schemas/action-request.schema.json`. Resumo:

| Ferramenta | Request | Resposta imediata | Resultado assíncrono (`action.result.data.result`) | Permissão / proteção | Implementação |
|---|---|---|---|---|---|
| `GET /v1/session` | — | `{instance_id, session|null, latest_event_id}` | — | Bearer | `ApiServer.session:100-107` |
| `GET /v1/events` | `after`, `wait_ms` | `{instance_id, events[], next_cursor}` / 410 | — | Bearer, ≤4 long polls | `ApiServer.events:109-147`, `EventLog.poll` |
| `inspect` | `{radius?:0..2}` | 202 | blocos em volta do cursor + jogadores | raio fixo pequeno | `WorldOps.inspect:181-228` |
| `move` | `{x,y,z}` int | 202 | `{cursor, note}` | `target()` | `WorldOps.run:89-96` |
| `place_block` | `{x,y,z,block_id}` | 202 | `{x,y,z,placed}` | só ar, vanilla, negação, raio, chunk carregado | `WorldOps.run:97-109` |
| `break_block` | `{x,y,z}` | 202 | `{x,y,z,removed}` | negação, raio, sem drops | `WorldOps.run:110-120` |
| `say` | `{text}` ≤500 | 202 | `{displayed:true, tts}` | texto limpo, 1 linha | `WorldOps.onServerTick:69-74`, `DotopiaClient.say` |
| `command` | `{command}` ≤256 | 202 | `{command, result, output[]}` | `commands_enabled`, nível GAMEMASTER (sem `/stop /op /ban /kick`), broadcast visível | `WorldOps.command:132-160` |

## 3. Como sugestões viram ações reais

1. Agente envia JSON → `ApiServer.actions` lê até 16 KB, exige `session_id`, `request_id`, `type` (1–64 chars), `args` objeto (`:149-174`).
2. `Action.parse(type, args)` converte em record imutável validado (tipos, limites, regex) — 400 se inválido.
3. Headers `X-Dotopia-Dot-*` → `Actions.Dot.of` (inválido = Dot local).
4. `Actions.submit` checa sessão, idempotência, capacidade → `202`.
5. No próximo tick do servidor integrado, `WorldOps` revalida contra o mundo (`target`, `denied`, `canSurvive`) e executa.
6. Resultado vira evento `action.result` com `request_id`, `dot`, `type`, `ok`, `result|error+message`.

## 4. Mecanismos contra ações inválidas, não autorizadas ou perigosas (VERIFIED)

| Mecanismo | Onde |
|---|---|
| Autenticação Bearer em tempo constante; só loopback | `ApiServer.java:45,69` |
| Corpo ≤ 16 KB; IDs ≤ 64; texto ≤ 500; comando ≤ 256 | `ApiServer.java:26-29`, `Action.java:13-16` |
| Enum fechado de ações (sealed interface) | `Action.java:12` |
| Coordenadas inteiras em ±30 M; altura do mundo; raio 32 de algum jogador; nunca carrega chunks | `Action.coord`, `WorldOps.target` |
| Só blocos vanilla; lista de negação; sem block entities; só coloca em ar; sem drops | `Action.BLOCK_ID`, `WorldOps.denied`, `run` |
| Sessão obrigatória e atual; idempotência | `Actions.submit` |
| Ritmo: 4 ações/tick, fila 64 | `Config`, `WorldOps` |
| Texto sem códigos `§`/controle | `Action.cleanText` |
| Comandos: desligáveis, nível 2, visíveis no chat | `Config.commands_enabled`, `WorldOps.command` |
| Ponte: HTTPS obrigatório, lista fixa de rotas nos dois lados, token local não sai | `Bridge.java:24,58-64,124`, `ponte.rs:165-167` |

**Lacunas** (ver `17_RISKS`): `command` contorna raio/negação (ex.: `/fill` grande, `/kill @e`); não há confirmação humana; qualquer Dot com acesso à ponte compartilhada pode executar comandos no mundo do host.

## 5. Exemplo sanitizado de interação completa (fluxo real)

Payloads completos em `examples/payloads/`. IDs fictícios.

1. **Jogador solicita**: digita `/dotopia faz uma torre de pedra do meu lado`.
2. **Companion recebe**: comando no server thread → `playerMessage` (`DotopiaClient.java:171`).
3. **Contexto coletado**: `Surroundings.of(player)`.
4. **Evento publicado e entregue** ao long poll do agente:
   ```json
   {"instance_id":"EXAMPLE_INSTANCE","events":[{"id":42,"session_id":"EXAMPLE_SESSION","type":"player.message","time_ms":1765400000000,
    "data":{"source":"text","text":"faz uma torre de pedra do meu lado","player":"EXAMPLE_PLAYER","host":true,
    "surroundings":{"player":{"x":10.5,"y":64.0,"z":-3.2,"facing":"north","health":20.0,"food":20,"held_item":"minecraft:air"},
    "dimension":"minecraft:overworld","biome":"minecraft:plains","time_of_day":6000,"is_day":true,"standing_on":"minecraft:grass_block",
    "obstacles":[{"direction":"east","kind":"clear"}],"nearby_blocks":{"minecraft:dirt":300},"hazards":[],"entities":[],"chunks":{"loaded":25}}}}],
    "next_cursor":42}
   ```
5. **Inteligência decide** — *fora do mod, UNKNOWN*.
6. **Comandos enviados** (um por requisição): `say` "Beleza, vou levantar uma torre!" → `inspect {radius:1}` → `place_block {x:12,y:64,z:-4,block_id:"minecraft:stone"}` ×4 (y..y+3).
7. **Execução**: `WorldOps.onServerTick` executa até 4 por tick.
8. **Resultado** volta como eventos:
   ```json
   {"id":47,"session_id":"EXAMPLE_SESSION","type":"action.result","time_ms":1765400000310,
    "data":{"request_id":"place-0001","dot":"local","type":"place_block","ok":true,"result":{"x":12,"y":64,"z":-4,"placed":"minecraft:stone"}}}
   ```
9. **Disponível ao Dot externo**: o mesmo evento é lido por todos os Dots (local e pela ponte). **Não há** resumo/histórico de atividades persistido nem envio ativo a outro serviço (NOT IMPLEMENTED).

## 6. Implicações para o avatar

O avatar não precisa (nem deve) conhecer a IA. Os sinais úteis já trafegam pelo `EventLog` e pelo estado local; ver mapeamento de estados em `10_AVATAR_AND_ANIMATION_INTEGRATION.md` §6.
