# 03 — Arquitetura do sistema

## 1. Visão geral

O DOTOPIA Companion Core atual é composto de **três peças**, das quais só uma está neste repositório:

1. **Mod Dotopia** (este repositório) — roda dentro do cliente Minecraft Java 26.4 do *host*. Expõe uma API REST local, executa ações no **servidor integrado** e faz I/O de voz/TTS. **Não pensa.**
2. **Agente Dot** (externo, implementação UNKNOWN) — lê eventos e envia ações. Pode rodar no mesmo PC (via `127.0.0.1`) ou fora dele (via ponte).
3. **Servidor Red** (repositório `Dot_No_Android`) — opcional; túnel HTTP de long poll entre Dots remotos e o mod. O PC do jogador só abre conexões de saída.

Padrões arquiteturais observados (VERIFIED):

- **Porta e adaptador mínimo**: `Action` (domínio validado, sem tipos do Minecraft) → `Actions` (fila/idempotência, sem tipos do Minecraft) → `WorldOps` (adaptador ao Minecraft). O comentário de `Actions.java:11` diz "No Minecraft types here", o que permite testes unitários puros.
- **Event sourcing leve / outbox em memória**: tudo que o agente observa é um evento no `EventLog` com ID monotônico; leitura por cursor e long poll.
- **Command queue com execução no tick**: HTTP só enfileira; o mundo só é lido/alterado na thread do servidor integrado, com orçamento por tick (`actions_per_tick`, padrão 4).
- **Sessões descartáveis**: cada entrada no mundo gera um `session_id`; tudo que pertence a uma sessão antiga é rejeitado ou descartado.
- **Idempotência por chave do cliente**: `request_id` por Dot por sessão.

## 2. Fontes de verdade e estado

| Estado | Onde vive | Fonte de verdade | Thread que escreve | Persistido? |
|---|---|---|---|---|
| Configuração | `Config` (`config/dotopia.json`) | arquivo | client thread, na inicialização | Sim (reescrito a cada início) |
| Instância do jogo | `DotopiaClient.INSTANCE_ID` (UUID) | memória | init | Não |
| Sessão ativa | `DotopiaClient.session` / `pending` (volatile) | memória | client thread (join/disconnect), server thread (`promote`) | Não |
| Posição do host | `Session.snapshot` (record imutável, volatile) | servidor integrado | server thread (posição), client thread (`paused`) | Não |
| Cursor do Dot | `Session.cursorDimension/X/Y/Z` (volatile) | memória | server thread (após criação) | Não |
| Idempotência | `Session.accepted` (LRU 1024) | memória | threads HTTP (sob `synchronized(session)`) | Não |
| Fila de ações | `Actions.queue` (`ArrayBlockingQueue`) | memória | HTTP (offer) / server thread (poll) | Não |
| Eventos | `EventLog.buffer` (cap. `event_buffer`, padrão 1024) | memória | qualquer thread (`synchronized`) | Não (sobrevive à troca de mundo, morre com o processo) |
| Mundo | servidor integrado do Minecraft | Minecraft | server thread | Sim (save do Minecraft) |
| Contas, pontes, compartilhamentos | SQLite do Red | Red | Red | Sim |
| Túnel da ponte | `Tuneis` no Red | Red (memória) | Red | Não |

## 3. Concorrência e threads (VERIFIED)

| Thread | Criada em | Faz |
|---|---|---|
| `Render thread` (client) | Minecraft | `onInitializeClient`, `JOIN/DISCONNECT`, `END_CLIENT_TICK` (`clientTick`, `VoiceInput.clientTick`), `DotopiaClient.say` (via `Minecraft.execute`) |
| `Server thread` (integrated) | Minecraft | `END_SERVER_TICK` → `WorldOps.onServerTick` (promoção de sessão, snapshot, execução de ações), comando `/dotopia`, `playerMessage`, `Surroundings.of` |
| `dotopia-http` ×8 | `ApiServer.start` | handlers HTTP, long polls (máx. 4 simultâneos) |
| `dotopia-ponte` ×1 | `Bridge.start` | loop de long poll ao Red |
| `dotopia-ponte-pedido` ×6 | `Bridge` | repassa pedidos à API local e devolve respostas |
| `dotopia-voice` ×1 | `VoiceInput` | gravação + `whisper-cli` |
| `dotopia-tts` ×1 | `Speech` | PowerShell `speak.ps1` (fila de 8) |

Pontos de sincronização: `DotopiaClient.promote/closeSession` são `static synchronized`; `EventLog` usa monitor próprio (`wait/notifyAll`); `Actions.submit` sincroniza na sessão; campos compartilhados são `volatile`.

## 4. Tratamento de erros (VERIFIED)

- API: toda falha vira JSON `{"error","message"}` com status HTTP (`ApiServer.handle:90-97`); exceção inesperada → 500 `internal_error` e log.
- Ações: falhas de validação de mundo são `WorldOps.Reject(code, message)` → `action.result {ok:false}`; exceções inesperadas → `internal_error` (`WorldOps.java:75-82`).
- API não sobe (porta ocupada) → jogo segue, aviso no chat ao entrar (`DotopiaClient.java:61-63,109`), ponte não inicia (`:67`).
- Voz/TTS indisponíveis → aviso amarelo; `/dotopia` e `say` (chat) continuam.
- Ponte: backoff exponencial 1 s → 30 s (rede) ou 60 s (HTTP/credencial) (`Bridge.java:110`).

---

## 5. Diagramas

### 5.1 Contexto geral do sistema

```mermaid
flowchart LR
    host["Jogador host<br/>(PC Windows)"]
    visitor["Visitante LAN<br/>(sem mod)"]
    mc["Minecraft Java 26.4<br/>+ mod Dotopia"]
    agent["Agente Dot<br/>(externo, UNKNOWN)"]
    red["Servidor Red<br/>(Rust, VPS HTTPS)"]
    whisper["whisper-cli local"]
    tts["Windows System.Speech"]

    host -- "chat /dotopia, tecla V" --> mc
    visitor -- "chat /dotopia" --> mc
    agent -- "HTTP 127.0.0.1 (mesmo PC)" --> mc
    agent -- "HTTPS /api/editor/minecraft" --> red
    mc -- "long poll de saida /api/ponte" --> red
    mc --> whisper
    mc --> tts
```

**Explicação.** O host joga normalmente; visitantes LAN usam `/dotopia` porque o comando é registrado no servidor integrado do host. O agente chega ao mod diretamente (mesmo PC) ou pelo Red. O mod nunca aceita conexões externas: a ponte é sempre iniciada por ele.

### 5.2 Containers e serviços

```mermaid
flowchart TB
    subgraph PC["PC do host"]
        subgraph JVM["Processo do Minecraft (JVM 25)"]
            client["Cliente Minecraft<br/>Render thread"]
            server["Servidor integrado<br/>Server thread"]
            api["ApiServer<br/>127.0.0.1:8765"]
            bridge["Bridge<br/>cliente HTTPS"]
            voice["VoiceInput"]
            speech["Speech"]
        end
        cfg[("config/dotopia.json")]
        wcli["whisper-cli.exe + modelo ggml"]
        ps["powershell.exe speak.ps1"]
        localAgent["Agente Dot local (opcional)"]
    end
    subgraph VPS["VPS"]
        proxy["Proxy HTTPS (Caddy/nginx)"]
        redbin["red (Axum)"]
        db[("SQLite red.db")]
    end
    remoteAgent["Agente Dot remoto"]

    client --- server
    api --> cfg
    voice --> wcli
    speech --> ps
    localAgent --> api
    bridge --> api
    bridge --> proxy
    proxy --> redbin
    redbin --> db
    remoteAgent --> proxy
```

**Explicação.** Todos os componentes do mod vivem no mesmo processo. O Red é um binário único atrás de proxy; o estado do túnel fica em memória e as credenciais no SQLite.

### 5.3 Arquitetura interna do mod

```mermaid
flowchart LR
    subgraph Entrada
        http["ApiServer.handle"]
        cmd["Comando /dotopia"]
        ptt["VoiceInput (tecla V)"]
        br["Bridge.handle"]
    end
    subgraph Nucleo["Nucleo sem tipos do Minecraft"]
        action["Action.parse<br/>validacao"]
        actions["Actions.submit<br/>fila + idempotencia"]
        events["EventLog<br/>buffer + long poll"]
        session["Session<br/>snapshot + cursor"]
    end
    subgraph Minecraft["Adaptadores Minecraft"]
        client["DotopiaClient<br/>ciclo de sessao"]
        world["WorldOps.onServerTick"]
        sur["Surroundings.of"]
    end
    speech["Speech (TTS)"]

    br --> http
    http --> action --> actions
    http --> events
    http --> session
    cmd --> client
    ptt --> client
    client --> sur
    client --> events
    client --> session
    actions --> world
    world --> events
    world --> session
    world --> client
    client --> speech
```

**Explicação.** O núcleo (`Action`, `Actions`, `EventLog`, `Session`) é testável sem o jogo. `DotopiaClient` orquestra o ciclo de vida; `WorldOps` é o único lugar que altera o mundo. `say` é a exceção: a linha de chat é enviada pelo servidor e o TTS roda via client thread (`WorldOps.java:69-74`).

### 5.4 Comunicação entre Minecraft, API e Dot

```mermaid
sequenceDiagram
    autonumber
    participant P as Jogador
    participant S as Server thread
    participant L as EventLog
    participant A as ApiServer
    participant R as Red (opcional)
    participant D as Agente Dot

    D->>A: GET /v1/events?after=N&wait_ms=20000
    P->>S: /dotopia faz uma torre
    S->>S: Surroundings.of(player)
    S->>L: publish player.message
    L-->>A: notifyAll
    A-->>D: 200 events + next_cursor
    D->>A: POST /v1/actions type=say
    A-->>D: 202 accepted
    D->>A: POST /v1/actions type=place_block
    A-->>D: 202 accepted
    S->>S: WorldOps.onServerTick executa ate 4 acoes
    S->>L: publish action.result
    D->>A: GET /v1/events?after=M
    A-->>D: 200 action.result ok
    Note over D,R: Pelo Red o fluxo e identico, com o Red repassando cada pedido ao mod via long poll de saida
```

**Explicação.** O agente só tem dois verbos: ler eventos e enviar ações. O `202` significa "aceito na fila"; o resultado real chega depois como `action.result`.

### 5.5 Fluxo de dados

```mermaid
flowchart LR
    mic["Microfone"] --> pcm["PCM 16 kHz mono"] --> wav["WAV temporario"] --> wh["whisper-cli"] --> txt["texto"]
    chat["/dotopia texto"] --> clean["Action.cleanText<br/>max 500"]
    txt --> clean
    clean --> pm["evento player.message<br/>+ surroundings"]
    pm --> buf[("EventLog")]
    buf --> agent["Agente"]
    agent --> req["POST /v1/actions"]
    req --> q[("fila de acoes")]
    q --> tick["WorldOps (server tick)"]
    tick --> worldst[("Mundo")]
    tick --> ar["evento action.result"]
    ar --> buf
    tick --> chatout["Chat para todos"]
    tick --> ttsq["TTS (host)"]
```

**Explicação.** Áudio e transcrição nunca vão para log (README:101); arquivos temporários são apagados sempre (`VoiceInput.java:138-144`).

### 5.6 Dependências entre módulos (classes)

```mermaid
flowchart TD
    DC["DotopiaClient"] --> CFG["Config"]
    DC --> EL["EventLog"]
    DC --> ACS["Actions"]
    DC --> API["ApiServer"]
    DC --> BR["Bridge"]
    DC --> SP["Speech"]
    DC --> VI["VoiceInput"]
    DC --> SE["Session"]
    DC --> SU["Surroundings"]
    DC --> WO["WorldOps"]
    DC --> AC["Action"]
    API --> AC
    API --> ACS
    API --> EL
    API --> SE
    BR --> CFG
    BR --> ACS
    ACS --> AC
    ACS --> SE
    WO --> ACS
    WO --> AC
    WO --> SE
    WO --> DC
    VI --> DC
    VI --> SE
    SP --> CFG
```

**Explicação.** `DotopiaClient` é o hub com estado estático (`CONFIG`, `EVENTS`, `ACTIONS`, `session`). `WorldOps` e `VoiceInput` dependem de volta dele (acoplamento bidirecional por estáticos — ver `17_RISKS`).

### 5.7 Implantação e infraestrutura

```mermaid
flowchart LR
    subgraph Dev["Desenvolvimento"]
        gradle["gradlew build / runClient<br/>JDK 25"]
        jar["build/libs/dotopia-0.1.0.jar"]
        gradle --> jar
    end
    subgraph Jogador["PC do jogador (Windows)"]
        launcher["Launcher oficial<br/>perfil Fabric 0.20.1 + 26.4"]
        mods[".minecraft/mods<br/>dotopia + fabric-api"]
        cfgf[".minecraft/config/dotopia.json"]
        wdir[".minecraft/dotopia/whisper"]
        launcher --> mods
    end
    subgraph Producao["VPS"]
        caddy["Proxy HTTPS"]
        redsvc["red + painel + SQLite"]
        caddy --> redsvc
    end
    jar -- "copia manual" --> mods
    mods -- "HTTPS saida" --> caddy
```

**Explicação.** Não há CI, publicação automática nem auto-update. O jar é copiado manualmente; whisper e modelo também (README:84-101). O Red é implantado trocando binário + pasta (`OPERACAO.md`).

---

## 6. Contratos e acoplamentos

| Contrato | Produtor | Consumidor | Documento |
|---|---|---|---|
| API REST local v1 | `ApiServer` | Agente Dot, `Bridge`, `dot-test.ps1` | `07_API_AND_NETWORK_CONTRACTS.md`, `contracts/openapi-dotopia-local-api.yaml` |
| Protocolo da ponte (`/api/ponte/pedidos`, `/api/ponte/respostas`) | Red | `Bridge` | idem, `contracts/openapi-red-bridge.yaml` |
| `config/dotopia.json` | usuário/`Config` | `Config.load` | `08_IDENTITY_SECURITY_AND_PERSISTENCE.md` |
| Eventos (`world.opened`, `world.closed`, `player.message`, `action.result`) | `DotopiaClient`, `WorldOps` | Agente | `schemas/event.schema.json` |

Pontos de acoplamento relevantes para o avatar: estáticos públicos de pacote em `DotopiaClient` (`session`, `EVENTS`, `CONFIG`), `Session` com campos package-private, `Speech.speak` sem evento de término, `VoiceInput.recording` privado.
