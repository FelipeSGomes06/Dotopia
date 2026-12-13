# 08 — Identidade, segurança, ownership e persistência

## 1. Identidades

| Identidade | Como é identificada | Onde | Status |
|---|---|---|---|
| Usuário (pessoa) | Não há conta no mod. No Red: editor/conta (`cta_…`, principal = `conta_id NULL`) | Red | VERIFIED |
| Jogador Minecraft (host) | `mc.player.getUUID()` → `Session.playerUuid` | `DotopiaClient.java:106` | VERIFIED |
| Outros jogadores | `ServerPlayer.getName()` (nome) e `getUUID()` só para comparar com o host (`host` flag) | `playerMessage:182-184` | VERIFIED |
| Instalação/processo do mod | `INSTANCE_ID` (UUID aleatório por execução) | `DotopiaClient.java:39` | VERIFIED |
| Mundo/entrada | `Session.id` (UUID por entrada) + `levelName` | `Session.java:19-21` | VERIFIED |
| Dot | `Actions.Dot.id`: `local` (sem header) ou id da conta do Red (`principal`, `cta_…`) | `Actions.java:16-30`; `ponte.rs:227-237` | VERIFIED |
| PC na ponte | credencial `pon_<16 hex>` com token `redp_<64 hex>` | `ponte.rs:387-388` | VERIFIED |
| Dispositivo Android | credencial de leitura do Red (não relacionada ao Minecraft) | Red | VERIFIED |

**Relação entre identidades**: Conta do Red → (editor token) → Dot → (ponte permitida: própria ou compartilhada) → PC do host → sessão atual → mundo. O mod não conhece contas; recebe só `dot.id`/`dot.nome` do Red **e confia neles** (qualquer cliente local com o token local pode forjar esses headers — INFERRED, baixo impacto: só muda o nome no chat e o espaço de `request_id`).

## 2. Autenticação e sessões

| Fluxo | Mecanismo |
|---|---|
| Agente → API local | Bearer estático `config.token` (48 hex por padrão, gerado com `SecureRandom`, `Config.java:67-71`). Sem expiração/rotação automática; muda se o arquivo for apagado ou o token encurtado (< 16) |
| Mod → Red | Bearer `ponte.token` (`redp_…`), revogável no Red; armazenado no Red como SHA-256 |
| Agente → Red | Bearer de editor (criado no Red; login `modo: api`) — DOCUMENTED |
| Sessão de jogo | criada no JOIN/promoção, encerrada no DISCONNECT/STOP; não renovável |

## 3. Autorização de comandos

- Toda ação exige token válido + sessão ativa correspondente (`Actions.submit`).
- Não há papéis no mod: qualquer portador do token local (ou Dot com acesso à ponte) pode executar todas as ações, incluindo `command` com permissão de GAMEMASTER. A única chave de desligar é `commands_enabled=false`.
- `/dotopia` não exige permissão (qualquer jogador no mundo).
- No Red: editor de conta restrita só alcança pontes da própria conta ou compartilhadas (`ponte.rs:198-225`); outras respondem 404.

## 4. Isolamento de dados

- Um mundo por vez; dados de sessão antiga nunca vazam para a nova (`playerMessage` e `WorldOps` checam identidade da sessão; voz cancelada).
- Eventos são **compartilhados por todos os Dots** do mesmo PC (todo `player.message` e `action.result` vai para todos — `docs/DOT_MINECRAFT.md:369-373`). Não há isolamento por Dot na leitura.
- `surroundings` inclui nomes de jogadores próximos e posições — dado pessoal leve que segue para o Red/Dot.

## 5. Armazenamento de segredos (VERIFIED)

| Segredo | Onde | Proteção |
|---|---|---|
| Token local | `config/dotopia.json` em texto puro | só permissões do sistema de arquivos; reescrito a cada início |
| Token da ponte | `config/dotopia.json` (`ponte.token`) em texto puro | idem |
| Token de editor do Dot | fora do projeto (`$env:RED_TOKEN` sugerido) | DOCUMENTED |
| Logs | o mod loga URL da API e da ponte, nunca tokens; voz loga só durações | `DotopiaClient.java:62`, `Bridge.java:90` |

Este pacote **não** contém nenhum valor real de token (o arquivo `run/config/dotopia.json` não foi lido nem copiado).

## 6. Riscos de segurança identificados

| # | Risco | Severidade | Evidência | Mitigação proposta |
|---|---|---|---|---|
| S1 | `command` dá controle quase total do mundo (GAMEMASTER) a quem tiver o token local ou acesso à ponte (inclui Dots de amigos compartilhados) | Alta | `WorldOps.command:145-148` | Lista de comandos permitidos, confirmação do host para comandos destrutivos, permissão por Dot |
| S2 | Tokens em texto puro no disco | Média | `Config.load` | Aceitável para protótipo local; considerar Windows DPAPI |
| S3 | Headers `X-Dotopia-Dot-*` confiados sem autenticação própria | Baixa | `ApiServer.java:175` | Assinar/validar na ponte ou só aceitar quando vindo da `Bridge` |
| S4 | Script TTS com `-ExecutionPolicy Bypass` em arquivo temporário | Baixa | `Speech.java:37,92` | Texto vai por stdin (sem injeção de comando); risco é de substituição do arquivo temp por outro processo local |
| S5 | `surroundings` envia nomes/posições de visitantes ao Dot/Red | Baixa | `Surroundings.entities` | Documentar/consentimento |

## 7. Persistência e sincronização

| Mecanismo | Existe? | Detalhe |
|---|---|---|
| Arquivo JSON de config | **Sim** | `config/dotopia.json`; campos = nomes Java (`Config.java:13`); valores normalizados/clamp; arquivo inválido é preservado e o jogo usa padrões + token temporário (`:58-62`) |
| NBT / data components / data attachments | Não | |
| Banco de dados | Não (no mod). SQLite no Red | |
| Cache | Não | |
| Persistência de entidades | Não | |
| Estado sincronizado / packets | Não | |
| Versionamento / migrações de config | Não (Gson ignora campos desconhecidos; ausentes recebem padrão) — INFERRED do comportamento do Gson | |
| Replicação / conflitos / reconexão | Só a ponte reconecta; nenhum estado a reconciliar | |

### Campos de `config/dotopia.json` (VERIFIED, `Config.java:15-47,72-80`)

| Campo | Padrão | Faixa |
|---|---|---|
| `port` | 8765 | 1024–65535 |
| `token` | gerado | ≥ 16 chars |
| `max_radius` | 32 | 1–128 |
| `actions_per_tick` | 4 | 1–64 |
| `queue_capacity` | 64 | 1–1024 |
| `event_buffer` | 1024 | 16–65536 |
| `commands_enabled` | true | |
| `voice.enabled / whisper_cli / model / language / threads / max_record_seconds / timeout_seconds` | true / `dotopia/whisper/whisper-cli.exe` / `dotopia/whisper/ggml-base-q5_1.bin` / `pt` / 2 / 15 / 60 | threads 1–16, gravação 1–60 s, timeout 5–600 s |
| `tts.enabled / timeout_seconds` | true / 30 | 5–300 |
| `ponte.url / token` | "" / "" | url vazia = desligada |

## 8. Onde guardar uma futura configuração de aparência (análise, sem implementar)

Objeto conceitual do briefing: `avatarId, ownerId, bodyId, eyeStyleId, eyewearId, accessoryId, colorId, materialId, schemaVersion` — **PROPOSED**, não é schema atual. JSON Schema ilustrativo em `schemas/appearance-config.PROPOSED.schema.json`.

| Opção | Prós | Contras | Recomendação |
|---|---|---|---|
| A. Bloco `avatar` em `config/dotopia.json` (local do host) | Zero rede; segue o padrão atual; aplicado no próximo início | Só o host vê; um avatar por PC; sem sincronização | **PoC** |
| B. Arquivo próprio `config/dotopia-avatars.json` mapeando `dot.id → aparência` | Suporta vários Dots (local, principal, `cta_…`) no mesmo mundo; hot reload possível | Ainda só local | **Primeira versão real** |
| C. Campo de aparência por conta no Red, entregue ao mod via ponte (ex.: em `Pedido.dot`) | Fonte única por companion; acompanha o Dot entre PCs; amigos trazem a própria aparência | Exige mudança no Red e no contrato; **o Red hoje não fornece metadados de aparência** (VERIFIED: `identidade()` só envia `id` e `nome`) | Decisão do Felipe |
| D. Persistir no save (attachment/NBT) | Por mundo | Exige registro server-side; conflita com visitantes sem mod | Não recomendado |

Sincronização necessária: **outros jogadores** só veriam o avatar se tivessem o mod e recebessem o estado (hoje não há pacotes) — ver `12_MOBILE_AND_MULTIPLAYER.md`. **A aplicação externa** (Red/app Android) só precisa da aparência se for exibir o mesmo companion — hoje o app usa `Personagem` fixo (RED/DOT) e quadros WebP pré-renderizados.
