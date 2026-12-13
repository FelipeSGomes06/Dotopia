# DOTOPIA

*Every companion is unique.*

Mod Fabric para **Minecraft Java 26.4** que dá a cada jogador um **companion inteligente**, o Dot, com um avatar 3D
modular, animado e customizável. Um agente externo conversa com o jogador por texto e voz e age no mundo por uma
**API REST local** autenticada. Também tem conteúdo próprio de gameplay (Dotium) e mostra os companions de todos os
jogadores numa **LAN**. Projeto de **Breno Redusino** e **Felipe Gomes**.

> Proposta técnica de README para a revisão final de Breno e ChatGPT. Os números e a compatibilidade são os
> verificados no código e nos testes; nada de badges ou métricas não comprovadas.

## Recursos da V1
- **Companion Core:**
  - conversa por texto (`/dotopia`) e voz (push-to-talk com Whisper.cpp);
  - narração das respostas (Windows);
  - API local com token para agentes externos e ponte remota HTTPS com o serviço Red;
  - percepção do entorno;
  - ações e comandos no mundo.
- **Avatar:**
  - 11 corpos, 10 cores, olhos Oval e Dot, materiais Smooth e Fuzzy;
  - acessórios: nenhum, fones, coroa e gravata borboleta (1.760 combinações), compostos em runtime a partir de
    modelos 3D modulares;
  - animação orgânica, expressões e reações à conversa e às ações, olhar dirigido, movimento com desvio de blocos;
  - editor com preview 3D interativo (tecla **B**) e aparência persistida.
- **LAN:** cada jogador vê o próprio Dot e os dos outros, com aparência e escala sincronizadas.
- **Dotium:** minério luminoso gerado no Overworld, Dotium bruto, barra, espada com carga e Pulso, lampião com feixe
  de luz e totem animado, com receitas, sons, partículas e animações próprias.

## Documentação
| Para | Leia |
|---|---|
| Jogar | [`docs/guides/`](docs/guides/README.md): instalação, configuração, uso, Whisper, LAN, Dotium, problemas, limitações |
| Integrar um agente | [`docs/DOT_MINECRAFT.md`](docs/DOT_MINECRAFT.md) e a seção [API local](#api-local) abaixo |
| Desenvolver | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/CONTRIBUTING.md`](docs/CONTRIBUTING.md), [`docs/REPOSITORY_MIGRATION.md`](docs/REPOSITORY_MIGRATION.md) |
| Histórico | [`CHANGELOG.md`](CHANGELOG.md), [`docs/integration/`](docs/integration/) |

O agente controla um **cursor invisível** (posição para a API, sem caminhada) e age perto dele. O jogador continua
controlando o próprio personagem; o avatar é a presença visual do companion, separada do cursor.

## Versões fixadas

| Item | Versão |
| --- | --- |
| Minecraft | 26.4 (final) |
| Fabric Loader | 0.20.1 |
| Fabric API | 0.169.2+26.4 (rotulada "26.4-rc-1" no GitHub; validada no 26.4 final com build, runClient e testes) |
| Fabric Loom | 1.19.7 (`net.fabricmc.fabric-loom`, sem remapeamento, nomes oficiais) |
| Gradle | 9.8.2 (wrapper) |
| Java | JDK 25 (testado com Temurin 25.0.5.1+2) |

## Instalação (jogador)

1. Instale o **Fabric Loader 0.20.1** para o Minecraft 26.4 com o [instalador oficial](https://fabricmc.net/use/installer/).
2. Coloque em `%APPDATA%\.minecraft\mods\`:
   - `dotopia-0.1.0.jar` (gerado em `build\libs\`);
   - o Fabric API `fabric-api-0.169.2+26.4.jar` ([Modrinth](https://modrinth.com/mod/fabric-api) ou [Maven](https://maven.fabricmc.net/net/fabricmc/fabric-api/fabric-api/0.169.2+26.4/)).
3. Abra o perfil Fabric no launcher. O primeiro início cria `%APPDATA%\.minecraft\config\dotopia.json`. Guia completo (LAN, remoção segura do mod): [docs/guides/INSTALL.md](docs/guides/INSTALL.md).

### Configuração e token

`config\dotopia.json` (no `runClient`: `run\config\dotopia.json`). As mudanças valem no próximo início do jogo.

```json
{
  "port": 8765,
  "token": "<gerado na primeira execucao>",
  "max_radius": 32,
  "actions_per_tick": 4,
  "queue_capacity": 64,
  "event_buffer": 1024,
  "commands_enabled": true,
  "voice": {
    "enabled": true,
    "whisper_cli": "dotopia/whisper/whisper-cli.exe",
    "model": "dotopia/whisper/ggml-base-q5_1.bin",
    "language": "pt",
    "threads": 2,
    "max_record_seconds": 15,
    "timeout_seconds": 60
  },
  "tts": { "enabled": true, "timeout_seconds": 30 },
  "ponte": { "url": "", "token": "" }
}
```

Ler o token no PowerShell:

```powershell
(Get-Content -Raw "$env:APPDATA\.minecraft\config\dotopia.json" | ConvertFrom-Json).token
```

O token só serve para esta instalação. Caminhos relativos de `voice` são resolvidos a partir da pasta do jogo (`.minecraft`).

### Ponte com o Red (Dot fora deste PC)

Para um Dot que roda em outra máquina, na nuvem ou num terminal sem acesso a `127.0.0.1`. O mod abre só uma conexão **de saída** para o servidor Red (repositório Dot_No_Android): busca os pedidos do Dot por long poll, executa cada um na API local e devolve a resposta. Nenhuma porta do PC fica aberta e o token local não sai daqui.

1. No servidor do Red, crie a credencial de ponte da conta (o token aparece uma vez só):
   `red ponte criar pc-do-jogador` (conta principal) ou `red ponte criar pc-do-amigo cta_...`.
   Um editor também pode criar pela API: `POST /api/editor/pontes {"nome": "..."}`.
2. No `dotopia.json`: `"ponte": { "url": "https://<endereço do Red>", "token": "redp_..." }`, e reinicie o jogo.
3. O Dot chama `https://<endereço do Red>/api/editor/minecraft/v1/session` (e `/v1/events`, `/v1/actions`) com o token de editor dele. Respostas iguais às da API local; veja [docs/DOT_MINECRAFT.md](docs/DOT_MINECRAFT.md), caminho A.

- `ponte.url` precisa ser `https://`; `http://` só é aceito para `127.0.0.1`/`localhost` (testes).
- Ponte configurada mas sem conexão: aviso amarelo no chat ao entrar no mundo e linha `Ponte:` no log. O mod tenta de novo sozinho (1 s a 60 s).
- Só passam `GET v1/session`, `GET v1/events` e `POST v1/actions`, conferido no Red e de novo no mod.
- Revogar: `red ponte revogar pon_...`. Com o jogo fechado, o Dot recebe `503 ponte_offline`.
- Amigo jogando no seu mundo: `red ponte compartilhar pon_... cta_...` deixa o Dot da conta do amigo usar a
  sua ponte; `red ponte descompartilhar pon_... cta_...` corta. O Dot dele aparece no chat como
  `[Dot de <nome da conta>]` e tem `request_id` próprios. Ele descobre os mundos que alcança em
  `GET /api/editor/minecraft/pontes`.

### Voz (opcional)

**Transcrição: whisper.cpp local.** Os binários e os pesos não vêm no JAR. Instalação, microfone e uso do push-to-talk (**V**): [docs/guides/WHISPER.md](docs/guides/WHISPER.md).

O mod captura com Java Sound em WAV PCM mono de 16 bits a 16 kHz. Se o microfone não aceitar esse formato,
ele captura num formato nativo (48/44,1 kHz) e converte. Depois chama
`whisper-cli -m <modelo> -f <wav> -l pt -t <threads> -nt -np -otxt -of <tmp>` via `ProcessBuilder`, com
timeout. O WAV e o TXT temporários são apagados sempre, inclusive em falhas ou na troca de mundo.
Áudio e transcrições não vão para o log.

**Síntese: Windows `System.Speech`.** O mod usa a primeira voz `pt-BR` habilitada em `GetInstalledVoices()`
(ex.: *Microsoft Maria Desktop*). Para instalar uma voz: Configurações → Hora e idioma → Fala → Adicionar
vozes → Português (Brasil). A fala é chamada por um script PowerShell fixo, recebe o texto como UTF-8 pela
stdin e lê o texto literalmente (sem SSML).

Se faltarem o whisper, o modelo, o microfone ou a voz pt-BR, o mod mostra um aviso no chat e a API e o
`/dotopia` continuam funcionando. A resposta do Dot sempre aparece no chat, mesmo se a narração falhar.
[Piper](https://github.com/rhasspy/piper) é a alternativa documentada para uma próxima etapa.

## Conversa no jogo

- `/dotopia <mensagem>`: envia texto aos Dots. É um comando do mundo de quem hospeda, então quem entra
  pelo **Abrir para LAN** também pode usar, mesmo sem o mod.
- Segurar **V**: envia fala transcrita (só quem hospeda, que tem o mod e o whisper).

Os dois geram o mesmo evento `player.message`, com `data.source` igual a `text` ou `voice`, e aparecem para
todos no chat como `<jogador> -> Dot: ...`. As respostas (`say`) aparecem para todos como `[Dot] ...` ou,
para o Dot de um amigo vindo pela ponte, `[Dot de <conta>] ...`. A narração toca só no PC de quem hospeda.

### Jogando com amigos

Quem hospeda o mundo (single-player aberto para LAN) é quem tem a sessão, a API e a ponte. Os outros
jogadores entram normalmente. Vários Dots podem agir no mesmo mundo: o seu, pela API local ou pela ponte, e
o de cada amigo, pela ponte do Red, depois que você liberar a conta dele (`red ponte compartilhar`, veja
abaixo). Cada Dot age perto de **qualquer jogador** da dimensão de quem hospeda, até `max_radius`.
Servidor dedicado não é suportado. Todos os participantes precisam do mod (ele registra bloco e itens), e cada um vê
o avatar dos outros: ver [docs/guides/LAN.md](docs/guides/LAN.md).

## API local

Guia de integração para o agente, passo a passo e com um ciclo pronto em PowerShell: [docs/DOT_MINECRAFT.md](docs/DOT_MINECRAFT.md).

- Endereço: `http://127.0.0.1:<port>` (só loopback). Fica ativa enquanto o cliente estiver aberto, inclusive entre mundos.
- Em todas as rotas: cabeçalho `Authorization: Bearer <token>`. Sem ele, a resposta é `401`.
- JSON em UTF-8. Corpo máximo de 16 KB.
- Se a porta estiver ocupada, a API não sobe, o jogo segue normal e um aviso aparece no chat ao entrar num mundo.
- Ações só existem no **mundo single-player do jogador local**. Em servidores multiplayer não há sessão.

### `GET /v1/session`

```json
{
  "instance_id": "af67b49c-...",
  "session": {
    "session_id": "ada7e434-...",
    "level_name": "New World",
    "dimension": "minecraft:overworld",
    "position": {"x": -2.28, "y": 63.0, "z": 74.42, "block_x": -3, "block_y": 63, "block_z": 74},
    "cursor": {"dimension": "minecraft:overworld", "x": -3, "y": 63, "z": 74},
    "paused": false
  },
  "latest_event_id": 14
}
```

`session` é `null` no menu ou em multiplayer. `instance_id` muda a cada abertura do jogo.

### `GET /v1/events?after=<id>&wait_ms=<ms>`

Long poll: `after` é o último ID já consumido (0 no início). `wait_ms=0` responde na hora, e o máximo é
25000 ms. No máximo 4 long polls simultâneos (acima disso a resposta é `429`). Cada resposta traz até 100 eventos.

```json
{"instance_id": "...", "events": [{"id": 13, "session_id": "...", "type": "player.message", "time_ms": 1765240000000,
  "data": {"source": "text", "text": "Olá Dot", "player": "Player527"}}], "next_cursor": 13}
```

- O buffer é do processo (padrão de 1024 eventos) e sobrevive ao fechamento do mundo.
- Se o cursor saiu da janela do buffer (ou veio de outra instância), a resposta é `410` com
  `oldest_available`, `latest` e `resume_after`. Continue de `after=resume_after`.
- Se `instance_id` mudar, o jogo foi reiniciado: recomece com `after=0`.

| Evento | Quando | `data` |
| --- | --- | --- |
| `world.opened` | uma vez por entrada no mundo, quando o jogador já está no servidor integrado e as ações podem rodar | `level_name`, `dimension`, `position`, `cursor`, `paused` |
| `world.closed` | ao sair do mundo ou fechar o jogo | `reason` (`disconnect`, `client_stopping`), `level_name` |
| `player.message` | `/dotopia` ou fala transcrita | `source` (`text`/`voice`), `text`, `player` (nome), `host` (`true` se foi quem hospeda), `surroundings` (o entorno de quem falou; ver `docs/DOT_MINECRAFT.md`) |
| `action.result` | ao terminar cada ação | `request_id`, `dot` (quem pediu: `local`, `principal` ou `cta_...`), `type`, `ok`, `result` ou `error`+`message` |

Cada entrada gera um `session_id` novo, mesmo quando o mesmo save é reaberto. Mensagens de voz e
resultados atrasados ficam presos à sessão original: se o mundo fechou, a transcrição é descartada e as
ações pendentes recebem `action.result` com `error: "session_closed"`.

### `POST /v1/actions`

```json
{"session_id": "...", "request_id": "id-unico-do-agente", "type": "place_block",
 "args": {"x": 11, "y": 66, "z": 90, "block_id": "minecraft:gold_block"}}
```

| Resposta | Significado |
| --- | --- |
| `202` | ação enfileirada. O resultado real chega em `action.result` com o mesmo `request_id`. Se o jogo estiver pausado, a resposta traz `"paused": true` e a ação roda no próximo tick. |
| `202` (repetição) | mesmo `request_id` e mesmo conteúdo na sessão: devolve a aceitação anterior sem executar de novo |
| `400` | JSON, tipo ou argumentos inválidos |
| `409` | `stale_session` (sessão antiga ou nenhuma; traz `current_session_id`) ou `request_id_conflict` (ID reutilizado com outro conteúdo) |
| `429` | fila cheia (`queue_capacity`) |

`request_id` e `session_id` aceitam de 1 a 64 caracteres. Uma operação por requisição.

| `type` | `args` | Resultado |
| --- | --- | --- |
| `inspect` | `radius` opcional, de 0 a 2 (padrão 1) | posição de quem hospeda (`player`), todos os jogadores (`players`: `name`, `x`/`y`/`z`, `dimension`, `host`), dimensão, cursor, `paused`, limites de altura e os blocos não-ar num cubo em volta do cursor |
| `move` | `x`, `y`, `z` inteiros | novo cursor. É só uma posição lógica para a API, sem simulação de caminhada. Se o jogador mudar de dimensão, o cursor vai junto para a posição dele. |
| `place_block` | `x`, `y`, `z`, `block_id` vanilla (`stone` ou `minecraft:stone`) | coloca o bloco **só em ar** |
| `break_block` | `x`, `y`, `z` | remove o bloco (sem drops) |
| `say` | `text` (até 500 caracteres) | mostra `[Dot] texto` (ou `[Dot de <conta>]`) no chat de todos e narra no PC de quem hospeda. `result.tts` vale `queued`, `disabled`, `unavailable` ou `busy`. |
| `command` | `command` (até 256 caracteres, com ou sem `/`) | roda um comando do Minecraft como quem hospeda (`@s` e `~` são o jogador), com permissão de *gamemaster* (nível 2) mesmo sem cheats: `/give`, `/tp`, `/fill`, `/time`, `/summon`... Comandos de admin (`/stop`, `/op`, `/ban`, `/kick`) ficam de fora. Todos veem `[Dot] /comando` no chat. Resultado: `command`, `result` (o número que o comando devolve) e `output` (até 20 linhas de resposta). Desligue com `commands_enabled: false`. |

Erros de `action.result`: `out_of_world_height`, `out_of_range` (a mais de `max_radius` de qualquer jogador na dimensão),
`chunk_not_loaded` (o mod nunca força o carregamento de chunks), `not_empty`, `already_empty`,
`unknown_block`, `block_not_allowed`, `cannot_survive`, `session_closed`, `command_failed` (a mensagem traz a resposta do jogo),
`commands_disabled`.

Blocos bloqueados para o agente: bedrock, barreira, luz, structure void, portais e molduras,
deepslate reforçado, blocos administrativos (comando, estrutura, jigsaw...), qualquer bloco com
*block entity* (baús, fornalhas, placas, spawners...), blocos inquebráveis, líquidos e fogo.

### Threads e limites

- Os handlers HTTP rodam num pool próprio. Leitura e mutação do mundo acontecem só na thread do servidor
  integrado, no fim de cada tick, com orçamento de `actions_per_tick`.
- Gravação, whisper e síntese rodam em threads próprias, fora das threads do jogo.
- Com o jogo pausado, a API continua respondendo e as ações válidas esperam o próximo tick.
- Ao sair do mundo, a fila é esvaziada (com `session_closed`) e a gravação/transcrição em curso é cancelada.
  Ao fechar o jogo, o servidor HTTP e os workers são encerrados.

## Exemplos com `curl.exe`

No PowerShell, use `curl.exe` (e não o alias `curl`). Para preservar acentos, grave o corpo em arquivo
UTF-8 e envie com `--data-binary @arquivo`.

```powershell
$T = (Get-Content -Raw "$env:APPDATA\.minecraft\config\dotopia.json" | ConvertFrom-Json).token
```

```powershell
curl.exe -s -H "Authorization: Bearer $T" http://127.0.0.1:8765/v1/session
```

```powershell
curl.exe -s -H "Authorization: Bearer $T" "http://127.0.0.1:8765/v1/events?after=0&wait_ms=10000"
```

```powershell
$S = (curl.exe -s -H "Authorization: Bearer $T" http://127.0.0.1:8765/v1/session | ConvertFrom-Json).session.session_id
```

```powershell
[IO.File]::WriteAllText("$PWD\say.json", (@{ session_id = $S; request_id = "say-1"; type = "say"; args = @{ text = "Olá! Eu sou o Dot." } } | ConvertTo-Json -Compress), (New-Object Text.UTF8Encoding $false))
```

```powershell
curl.exe -s -X POST -H "Authorization: Bearer $T" -H "Content-Type: application/json; charset=utf-8" --data-binary "@say.json" http://127.0.0.1:8765/v1/actions
```

Outros corpos (troque `session_id` e use um `request_id` novo por ação):

```json
{"session_id": "<S>", "request_id": "insp-1", "type": "inspect", "args": {"radius": 1}}
{"session_id": "<S>", "request_id": "move-1", "type": "move", "args": {"x": 11, "y": 66, "z": 90}}
{"session_id": "<S>", "request_id": "place-1", "type": "place_block", "args": {"x": 11, "y": 66, "z": 90, "block_id": "minecraft:gold_block"}}
{"session_id": "<S>", "request_id": "break-1", "type": "break_block", "args": {"x": 11, "y": 66, "z": 90}}
```

## Roteiro de teste (`tools\dot-test.ps1`)

O script usa `curl.exe` e lê porta e token da config (padrão `run\config\dotopia.json`; use `-Config` para
apontar para a `.minecraft`).

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\dot-test.ps1 smoke
```

O modo `smoke` testa token incorreto, `world.opened`, `say` com acentos, `inspect`, `move`, colocação e quebra
do mesmo bloco (ouro 3 blocos acima, 2 para o lado), `request_id` repetido e em conflito, raio, altura,
bloco não vanilla, coordenada não inteira e cursor fora da janela (`410`). No fim ele imprime o `session_id`.

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\dot-test.ps1 echo
```

O modo `echo` simula o agente: a cada `player.message` (texto ou voz) responde com `say`.

```powershell
powershell -ExecutionPolicy Bypass -File .\tools\dot-test.ps1 stale -OldSession <session_id_anterior>
```

Use o modo `stale` depois de sair e voltar ao mundo: a ação com a sessão antiga deve dar `409`.
O modo `watch` só imprime os eventos.

## Desenvolvimento

Requer o JDK 25 (`JAVA_HOME` apontando para ele).

```powershell
.\gradlew.bat build
```

```powershell
.\gradlew.bat runClient
```

O `build` gera `build\libs\dotopia-<versão>.jar` e roda a suíte JUnit (`src\test`: Core, rede e avatar).
Testes de cliente opt-in, arquitetura e padrões: [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) e
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

Código em `src\main\java\dev\dotopia` (pacotes descritos em [docs/REPOSITORY_MIGRATION.md](docs/REPOSITORY_MIGRATION.md)):

| Arquivo | Papel |
| --- | --- |
| `core/DotopiaClient` | entrada do Core, ciclo de sessão, `/dotopia`, eventos do Fabric |
| `core/ApiServer` | `HttpServer` do JDK, autenticação e rotas |
| `core/EventLog` | buffer limitado de eventos com IDs monotônicos e long poll |
| `core/Action` / `Actions` | validação das ações, fila limitada e idempotência |
| `core/Session` | sessão, snapshot de posição e cursor lógico |
| `core/WorldOps` | execução no servidor integrado, limites e bloqueios |
| `core/VoiceInput` | push-to-talk, Java Sound, whisper-cli |
| `core/Speech` | System.Speech via script PowerShell fixo (`resources/dotopia/speak.ps1`) |
| `core/Bridge` | ponte opcional com o Red: long poll de saída, repassa à API local |
| `avatar/` | Avatar Runtime opcional: carrega os GLB da release V1 (`avatar-engine/`), compõe, anima e desenha o avatar, editor de customização, Dots remotos; config `config/dotopia-avatar.json` |
| `network/DotSync` | sincronização da aparência dos Dots em LAN |
| `Dotopia` (entrypoint `main`), `gameplay/dotium/` (lógica) e `gameplay/dotium/client/` (render) | conteúdo de gameplay (ver [docs/guides/DOTIUM.md](docs/guides/DOTIUM.md)) |

## Validação histórica do Core (08/12/2026, Windows 11, `runClient`, mundo descartável)

Registro do protótipo original do Core, preservado como histórico. A validação da V1 consolidada está em
[`docs/integration/integration-05-report.md`](docs/integration/integration-05-report.md).

Executado com `curl.exe` real contra o cliente aberto:

- `tools\dot-test.ps1 smoke`: 17/17. Inclui token incorreto (`401`), `world.opened`, `say` com acentos
  exibido no chat e narrado pela Microsoft Maria Desktop, `inspect`, `move`, colocação e quebra do mesmo
  bloco de ouro (conferido no jogo), `request_id` repetido (`202` sem duplicar) e em conflito (`409`),
  raio, altura, bloco não vanilla, coordenada não inteira e cursor fora da janela (`410`).
- Turno completo: `/dotopia` com acentos → `player.message` → agente `echo` → `say` em 62 ms → chat e voz.
- Salvar e sair → `world.closed`. Reabrir o mesmo save → sessão nova. Ação com a sessão antiga → `409`.
- Reinício do jogo → `instance_id` novo. `world.opened` com a posição real do jogador e o cursor nela.
- `voice.enabled=false`: aviso no chat, e o texto por `/dotopia` segue funcionando.
- Jogo pausado: a ação recebe `202` com `paused: true` e só roda ao despausar.
- Tempo da síntese, do início do PowerShell até o fim da fala: 6,3 s para 48 caracteres e 8,8 s para 61.
- Ponte com o Red (branch `ponte-minecraft` do Dot_No_Android, servidor local em Docker com `http://127.0.0.1:8787`):
  `dot-test.ps1 smoke -Base http://127.0.0.1:8787/api/editor/minecraft -Token <editor>`: 17/17 pelo túnel.
  Turno `/dotopia` → agente `echo` pelo Red → `say` em 55 ms. Token de editor errado → `401`; rota fora
  da lista → `404`.
- Produção (09/12/2026): Red atualizado na VPS, atrás do proxy HTTPS, com credencial de ponte compartilhada
  com a conta de um amigo. Minecraft do launcher (perfil Fabric Loader 0.20.1 + 26.4, Fabric API
  0.169.2+26.4): `Ponte conectada a https://...` no log. Não testado ainda: o Dot (agente) chamando pela
  internet e um amigo de verdade no mesmo mundo.
- Dois Dots no mesmo mundo (conta principal e conta "João" com a ponte compartilhada): antes de
  compartilhar, o Dot do João recebe `503`/`404` e não consegue se liberar (`404`); depois, `/dotopia` →
  `[Dot]` e `[Dot de João]` respondem em 88 ms cada. `smoke` como o Dot do João: 16/17, com a falha em
  `break_block`, que recebeu `out_of_range` porque o jogador se afastou durante a espera de 3 s.
  Não testado: um segundo jogador de verdade entrando por LAN (o `/dotopia` de visitante e o chat para
  todos foram testados só com quem hospeda).

Ainda não testado: captura de microfone e transcrição com whisper.cpp (o binário e o modelo não estavam
instalados nesta máquina), e portanto o tempo de transcrição.
