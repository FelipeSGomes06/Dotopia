# 07 — APIs e contratos de rede

Não existe OpenAPI no projeto. Os arquivos `contracts/openapi-dotopia-local-api.yaml` e `contracts/openapi-red-bridge.yaml` foram **derivados do código nesta análise** (status: VERIFIED contra o código; não publicados pelo projeto). Nenhuma requisição real foi feita.

## A. API local do mod (versão de caminho `v1`)

| Propriedade | Valor | Evidência |
|---|---|---|
| Base | `http://127.0.0.1:<port>` (padrão 8765; clamp 1024–65535) | `ApiServer.java:45`, `Config.java:15,72` |
| Serviço | `ApiServer` (JDK `HttpServer`) | |
| Consumidores | Agente Dot local, `Bridge` (em nome de Dots remotos), `tools/dot-test.ps1` | |
| Autenticação | `Authorization: Bearer <config.token>` em **todas** as rotas, comparação em tempo constante; ausente/errado → `401 unauthorized` | `ApiServer.java:68-72` |
| Headers de resposta | `Content-Type: application/json; charset=utf-8`, `Cache-Control: no-store` | `:199-205` |
| Headers opcionais de request | `X-Dotopia-Dot-Id` (`[A-Za-z0-9_-]{1,64}`), `X-Dotopia-Dot-Nome` (URL-encoded) — usados só em `POST /v1/actions` | `:175`, `Actions.Dot.of` |
| Erros | `{"error": "<code>", "message": "<texto pt-BR>"}` — **atenção:** erros gerados pelo próprio Red (ex.: `503 ponte_offline`) usam outro formato, `{"erro", "mensagem", "campos": []}` (`Dot_No_Android/backend/src/main.rs:71-72`). Um cliente remoto via ponte precisa tratar os dois. | `Actions.error` |
| Rotas inexistentes | `404 not_found` | `:88` |
| Método errado | `405 method_not_allowed` | `:77,81,85` |
| Exceção | `500 internal_error`; durante shutdown `503 shutting_down` | `:90-97` |
| Versionamento | prefixo `/v1`; sem header de versão; sem negociação | |
| Correlation IDs | `request_id` (cliente) ecoado em `202` e em `action.result`; `session_id`; `instance_id`; `event.id` | |

### A1. `GET /v1/session`

- **200**: `{ "instance_id": uuid, "session": Session|null, "latest_event_id": int64 }`
- `Session`: `{session_id, level_name, dimension, position{x,y,z,block_x,block_y,block_z}, cursor{dimension,x,y,z}, paused}` (`Session.toJson:66-83`).
- `session` é `null` no menu, em multiplayer remoto ou antes da promoção.
- Sem efeitos colaterais; idempotente.

```http
GET /v1/session HTTP/1.1
Host: 127.0.0.1:8765
Authorization: Bearer EXAMPLE_TOKEN
```
```json
{"instance_id":"00000000-0000-4000-8000-000000000001","session":{"session_id":"00000000-0000-4000-8000-0000000000aa","level_name":"EXAMPLE_WORLD","dimension":"minecraft:overworld","position":{"x":-2.28,"y":63.0,"z":74.42,"block_x":-3,"block_y":63,"block_z":74},"cursor":{"dimension":"minecraft:overworld","x":-3,"y":63,"z":74},"paused":false},"latest_event_id":14}
```

### A2. `GET /v1/events?after=<id>&wait_ms=<ms>`

| Parâmetro | Regra |
|---|---|
| `after` | inteiro ≥ 0 (padrão 0); último ID já consumido |
| `wait_ms` | inteiro ≥ 0 (padrão 0), truncado em 25 000 |

| Status | Quando | Corpo |
|---|---|---|
| 200 | eventos com id > after (até 100) ou vazio após timeout | `{instance_id, events[], next_cursor}` (`next_cursor = after` se vazio) |
| 400 `bad_request` | parâmetros não inteiros/negativos | erro |
| 410 `cursor_out_of_window` | `after > latest` (outra instância) ou `after < oldest-1` | erro + `instance_id, oldest_available, latest, resume_after` |
| 429 `too_many_waiters` | > 4 long polls simultâneos (`wait_ms>0`) | erro |

Evento: `{id, session_id, type, time_ms, data}` (`EventLog.Event.toJson`). Tipos e `data`:

| `type` | Publicado em | `data` |
|---|---|---|
| `world.opened` | `DotopiaClient.promote:132` | `level_name, dimension, position, cursor, paused` |
| `world.closed` | `DotopiaClient.closeSession:147` | `reason` (`disconnect`, `client_stopping`, `replaced`), `level_name` |
| `player.message` | `DotopiaClient.playerMessage:191` | `source` (`text`/`voice`), `text`, `player`, `host`, `surroundings?` |
| `action.result` | `DotopiaClient.publishResult:216` | `request_id, dot, type, ok, result` ou `error, message` |

> Nota: README:177 lista `reason` só com `disconnect`/`client_stopping`; o código também emite `replaced` quando um JOIN substitui uma sessão ativa (`DotopiaClient.java:105`). VERIFIED.

### A3. `POST /v1/actions`

Request (≤ 16 KB):
```json
{"session_id":"<string 1..64>","request_id":"<string 1..64>","type":"inspect|move|place_block|break_block|say|command","args":{}}
```

| Status | `error` | Significado |
|---|---|---|
| 202 | — | `{accepted:true, session_id, request_id, type, paused, note?}` (repetição idêntica devolve a mesma aceitação) |
| 400 | `bad_request` | JSON inválido, campo ausente, tipo/args inválidos |
| 409 | `stale_session` | sessão diferente/ausente (+`current_session_id`) |
| 409 | `request_id_conflict` | mesmo `request_id` com conteúdo diferente |
| 413 | `body_too_large` | > 16 KB |
| 429 | `queue_full` | fila cheia |

Efeito colateral: enfileira; o efeito no mundo ocorre no próximo tick. Idempotência por `(dot.id, request_id)` dentro da sessão (últimos 1024).

## B. Ponte com o servidor Red

### B1. Lado do mod (cliente) — contrato consumido por `Bridge.java`

| Chamada | Detalhes |
|---|---|
| `GET {ponte.url}/api/ponte/pedidos?wait_ms=0` (até conectar) ou `25000` | `Authorization: Bearer <ponte.token>`; timeout 45 s; espera `200 {"pedidos":[Pedido]}`; 401 → "credencial recusada" |
| `POST {ponte.url}/api/ponte/respostas` | `Authorization: Bearer <ponte.token>`, JSON `{id, status, corpo}`; resposta descartada (204 esperado; 404 = Dot desistiu) |

`Pedido` (`ponte.rs:51-60`): `{id:u64, metodo:"GET"|"POST", caminho:"v1/session"|"v1/events"|"v1/actions", consulta:string, corpo:object|null, dot:{id, nome}}`.

### B2. Lado do Red (servidor) — VERIFIED em `Dot_No_Android/backend/src/ponte.rs`

| Rota | Auth | Comportamento |
|---|---|---|
| `GET /api/ponte/pedidos?wait_ms` | Bearer `redp_…` (SHA-256 no banco, não revogada); atualiza `ultimo_uso_em` | Long poll ≤ 25 s; lote ≤ 32; marca a ponte "vista" (online por 60 s) |
| `POST /api/ponte/respostas` | idem | `deny_unknown_fields`; `status` 100–599; 204 entregue / 404 `pedido_inexistente` |
| `ANY /api/editor/minecraft/{*caminho}` | Sessão de editor (Bearer do Dot ou cookie) | Só `GET v1/session`, `GET v1/events`, `POST v1/actions` (senão 404 `rota_inexistente`); `?conta=`/`?ponte=` consumidos pelo Red e removidos da query; corpo ≤ 16 KB (413 `corpo_grande`), JSON (400 `json_invalido`); 503 `ponte_offline`; 429 `ponte_cheia` (>64 em curso); 504 `ponte_sem_resposta` após `wait_ms`+15 s; 404 `ponte_inexistente` |
| `GET /api/editor/minecraft/pontes` | editor | `{"pontes":[{id, nome, conta, de_outra_conta, online}]}` |
| `GET/POST /api/editor/pontes`, `POST .../{id}/revogar|compartilhar|descompartilhar` | editor (dono ou admin) | gestão de credenciais de ponte |

Identidade injetada pelo Red em cada pedido (`ponte.rs:227-237`): `{"id": "principal"|"cta_…", "nome": "Dot"|"Dot de <conta>"}`.

### B3. Exemplo sanitizado de túnel

```json
// Red -> mod (GET /api/ponte/pedidos)
{"pedidos":[{"id":7,"metodo":"POST","caminho":"v1/actions","consulta":"","corpo":{"session_id":"EXAMPLE_SESSION","request_id":"say-0001","type":"say","args":{"text":"Oi!"}},"dot":{"id":"cta_0000000000000000","nome":"Dot de EXAMPLE_ACCOUNT"}}]}
// mod -> Red (POST /api/ponte/respostas)
{"id":7,"status":202,"corpo":{"accepted":true,"session_id":"EXAMPLE_SESSION","request_id":"say-0001","type":"say","paused":false}}
```

## C. Outros canais

| Canal | Existe? |
|---|---|
| WebSocket / SSE / webhooks / callbacks | **Não** |
| Pacotes de rede Minecraft customizados (S2C/C2S) | **Não** — só chat vanilla e comando |
| Comunicação entre dispositivos | Só via Red (HTTP) |
| Sincronização de sessões entre dispositivos | **Não** |
| Processo externo | `whisper-cli.exe` e `powershell.exe` via `ProcessBuilder` (stdin/arquivos temporários) |
