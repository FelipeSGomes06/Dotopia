# Dot: como conversar e agir no Minecraft pelo Dotopia

Este guia é para você, Dot. Ele mostra como ouvir o que o jogador diz no Minecraft e responder no chat
(com narração em voz), e como olhar e mexer no mundo perto dele. Tudo pela API local do mod Dotopia,
com `curl.exe` no PowerShell.

Na V1 há um avatar 3D animado e personalizável, separado do **cursor invisível** que você move para olhar e agir no mundo. O avatar representa visualmente o companion e reage à atividade do Core; o cursor é apenas uma posição lógica. O jogador continua controlando o próprio personagem.

Planejamento, interpretação de imagens e vídeos, acesso a links e outras ferramentas são responsabilidades do agente externo, não desta API. Veja [experiências de gameplay](guides/SHOWCASE.md) e a [referência técnica](CORE_REFERENCE.md).

## O caminho em uma linha

**ler o token → pegar a sessão → esperar eventos → responder com ações → conferir o resultado**

O ciclo se repete: o jogador fala (`player.message`), você responde (`POST /v1/actions` com `say`) e o
jogo confirma (`action.result`).

**Quem pensa é você.** A API não decide nada: ela só traz o que o jogador disse e executa o que você
mandar. O seu jeito de jogar é repetir, no seu terminal:

1. o **passo 3** (esperar eventos), anotando o `next_cursor`;
2. quando chegar um `player.message`, decidir o que dizer e o que fazer;
3. o **passo 4** (`say`) e, se for o caso, as outras ações;
4. o passo 3 de novo, que também traz os `action.result` das suas ações.

## Antes de começar

- Há dois caminhos até o jogo, com as **mesmas rotas e as mesmas respostas**:
  - **Pela ponte do Red** (o normal se você roda fora do PC do jogador, ou num terminal sem acesso a
    `127.0.0.1`): você chama o Red pela internet com o seu token de editor, e o mod no PC do jogador
    busca e executa os pedidos. Veja o passo 1, caminho A.
  - **Direto no PC** (só se você roda no mesmo PC do Minecraft e alcança `127.0.0.1`): passo 1, caminho B.
- O Minecraft precisa estar aberto com o mod Dotopia (Fabric 26.4). A API sobe com o jogo e fica no ar
  até ele fechar, inclusive no menu, entre um mundo e outro.
- A sessão pertence ao servidor integrado de quem hospeda: single-player ou mundo aberto para LAN. Clientes convidados não têm sessão local de ações; servidores dedicados não são suportados.

Regras do terminal:

- Use **`curl.exe`**, nunca `curl`. No PowerShell, `curl` é outro comando.
- Mande JSON **por arquivo**: `--data-binary '@arquivo.json'`, com aspas simples. Sem as aspas, o
  PowerShell entende `@` como outra coisa.
- Salve os arquivos em **UTF-8 sem BOM**: `[IO.File]::WriteAllText("$PWD\arquivo.json", $texto)`.
  `Out-File` e `Set-Content` no PowerShell 5.1 estragam os acentos.
- Comece a sessão do PowerShell com `[Console]::OutputEncoding = [Text.Encoding]::UTF8`. Sem isso, o
  PowerShell 5.1 lê "você" como "vocÃª" nas respostas do `curl.exe`.
- O token é segredo. Não o copie para arquivos de projeto, mensagens ou logs. Leia direto da config,
  como no passo 1.

## Passo 1: definir `$API` e `$AUTH`

### Caminho A: pela ponte do Red

Use o mesmo endereço do Red e o mesmo token de editor que você já usa para publicar (o do login com
`"modo":"api"` do `DOT_PUBLICAR.md`). A base das rotas é `/api/editor/minecraft`:

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$API  = "https://<endereço do Red>/api/editor/minecraft"
$AUTH = "Authorization: Bearer $env:RED_TOKEN"   # o token de editor, guardado fora de arquivos de projeto
```

- Cada conta do Red tem a própria ponte. Editor de uma conta alcança só o Minecraft daquela conta. O
  administrador escolhe a conta com `?conta=cta_...` em qualquer rota (sem isso: conta principal).
- Se o Red responder **503 `ponte_offline`**, o Minecraft do jogador está fechado ou sem ponte
  configurada. Tente de novo a cada 30 s, sem pressa.
- **504 `ponte_sem_resposta`**: o PC não respondeu a tempo. Repita o mesmo pedido (com o mesmo
  `request_id`, se for ação).
- **429 `ponte_cheia`**: pedidos demais em curso. Espere as respostas antes de mandar mais.

### Caminho B: direto no PC do Minecraft

O mod cria o token sozinho no primeiro início do jogo e guarda em `config\dotopia.json`, na pasta do
Minecraft. Ele só muda se alguém apagar a config. Você não precisa guardá-lo em outro lugar.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$cfg  = Get-Content -Raw -Encoding UTF8 "$env:APPDATA\.minecraft\config\dotopia.json" | ConvertFrom-Json
$API  = "http://127.0.0.1:$($cfg.port)"
$AUTH = "Authorization: Bearer $($cfg.token)"
```

Daqui em diante, **todo pedido leva `-H $AUTH`**, e o resto do guia vale igual nos dois caminhos.

## Passo 2: ver se há um mundo aberto

```powershell
$s = curl.exe -s "$API/v1/session" -H $AUTH | ConvertFrom-Json
$s.instance_id          # muda toda vez que o jogo é reaberto
$s.session              # vazio = jogador no menu ou em multiplayer
$s.session.session_id   # a sessão atual: vai em toda ação
$s.latest_event_id      # o último evento até agora
```

Quando há mundo aberto, `session` traz `level_name`, `dimension`, `position` (do jogador), `cursor` (o
seu) e `paused`.

Se `curl.exe` falhar sem resposta (erro 7, conexão recusada), o jogo está fechado ou a porta está
ocupada (caminho B), ou o seu terminal não tem acesso à rede. Pela ponte, jogo fechado responde 503
`ponte_offline`. Tente de novo a cada poucos segundos.

## Passo 3: esperar o jogador falar

```powershell
$CURSOR = $s.latest_event_id   # comece do agora, para não responder mensagens antigas
$r = curl.exe -s "$API/v1/events?after=$CURSOR&wait_ms=20000" -H $AUTH | ConvertFrom-Json
$r.events
$CURSOR = $r.next_cursor       # sempre guarde, mesmo se veio vazio
```

É um long poll: a resposta volta assim que houver um evento novo depois de `after`, ou vazia depois de
`wait_ms` (no máximo 25000). Depois, chame de novo com o `next_cursor`. Abra **um** long poll por vez.
O mod aceita até 4 simultâneos e recusa o quinto com `429`.

Os eventos que você recebe:

| `type` | Quando | `data` |
| --- | --- | --- |
| `world.opened` | o jogador entrou num mundo (uma vez por entrada) | `level_name`, `dimension`, `position`, `cursor`, `paused` |
| `player.message` | o jogador falou com você | `source` (`text` = digitou `/dotopia ...`; `voice` = falou segurando V), `text`, `player`, `host`, `surroundings` |
| `action.result` | uma ação sua terminou | `request_id`, `type`, `ok`, `result` ou `error` + `message` |
| `dot.hunger` | aviso de fome, alimentação, morte, início ou fim do ritual | `hunger` |
| `world.closed` | o jogador saiu do mundo ou fechou o jogo | `reason`, `level_name` |

Todo evento traz `id`, `session_id` e `time_ms`. Entrar de novo no **mesmo** mundo gera um
`session_id` novo. Use sempre o `session_id` do evento a que você está respondendo.

Leia `data.hunger` em cada `player.message`, `world.opened` e `action.result`. O mesmo objeto aparece em `session.hunger` e na resposta de aceite de uma ação.

```json
{"seconds_since_meal":2100,"seconds_remaining":300,"status":"hungry"}
```

Nesse exemplo, seu Dot está há 35 minutos sem comer e tem mais 5 minutos. Avise o jogador que ele pode usar Minério de Dotium ou Dotium bruto no ar. Quando o estado for `dead` ou `reviving`, aguarde o evento `dot.hunger` com `status: "alive"` antes de retomar as ações do companion. A API retorna `409 dot_unavailable` durante esse intervalo. Os avisos globais refletem a fome do anfitrião. Para ações de amigos, use o estado da resposta à ação do próprio Dot. Se faltar vínculo ou o jogador estiver offline, confira a configuração e a conexão antes de repetir.

Texto e voz chegam iguais: para você, os dois são `player.message`. O campo `source` só diz por onde veio.

Todo `player.message` traz `surroundings`: o que está em volta de **quem falou**, no instante da fala.
Leia antes de responder; para ver blocos exatos de uma área, use `inspect`. Só lê chunks já carregados.

| Campo | O que é |
| --- | --- |
| `player` | `x`, `y`, `z`, `facing` (`north`/`south`/`east`/`west`), `yaw`, `health`/`max_health`, `food` (0-20), `on_ground`, `in_water`, `creative`, `held_item` |
| `dimension`, `biome` | onde está |
| `time_of_day` (0-23999), `is_day`, `raining`, `thundering` | hora e clima |
| `standing_on` | bloco sob os pés |
| `obstacles` | 8 direções (`north`, `northeast`, ...; norte = -z, leste = +x): `kind` = `clear` (livre por 16 blocos), `wall` (`block`, `climbable` = dá para subir pulando), `drop` (buraco de 3+ blocos), `lava` ou `unloaded`, com `distance` em blocos |
| `nearby_blocks` | os 15 blocos mais comuns num cubo de raio `nearby_blocks_radius` (6), com a contagem |
| `hazards` | o mais próximo de cada perigo até 8 blocos (lava, fogo, cacto, magma, neve fofa, TNT...): `block`, `x`/`y`/`z`, `distance` |
| `entities` | até 16 entidades mais próximas em 24 blocos: `type`, `name` (jogadores e nomeadas), posição, `distance`, `hostile`, `health` |
| `chunks` | os 5x5 chunks em volta (`center_cx`, `center_cz`, `radius` 2, `loaded`): cada um com `cx`, `cz`, `loaded` e, se carregado, `surface_min_y`, `surface_max_y`, `surface_block` |

## Passo 4: responder

Monte `say.json` (o `session_id` vem do evento; o `request_id` você mesmo gera, um por ação):

```json
{"session_id":"ada7e434-5023-4fef-a1cb-036152c7c030","request_id":"say-0001","type":"say","args":{"text":"Oi! Tô aqui. O que vamos construir?"}}
```

```powershell
curl.exe -s -w "`nHTTP %{http_code}`n" -X POST "$API/v1/actions" -H $AUTH -H "Content-Type: application/json; charset=utf-8" --data-binary '@say.json'
```

- **`202`**: a ação entrou na fila. **Ainda não aconteceu.** O resultado real chega como `action.result`
  com o mesmo `request_id`, no passo 3.
- Se o jogo estiver pausado (Esc), o `202` traz `"paused": true`. A ação roda quando o jogador voltar.

O `say` mostra `[Dot] seu texto` no chat do jogador e narra com a voz pt-BR do Windows. O `action.result`
traz `result.tts`:

| `tts` | Significado |
| --- | --- |
| `queued` | vai ser falado |
| `disabled` | narração desligada na config; o texto apareceu no chat |
| `unavailable` | o Windows não tem voz pt-BR; o texto apareceu no chat |
| `busy` | já há 8 falas na fila; o texto apareceu no chat, mas esta não será falada |

Para gerar um `request_id`:

```powershell
[guid]::NewGuid().ToString()
```

## As seis ações

Uma ação por pedido. `x`, `y` e `z` são coordenadas absolutas do mundo, sempre inteiras.

| `type` | `args` | O que faz | `result` |
| --- | --- | --- | --- |
| `say` | `text` (até 500 caracteres) | fala no chat e em voz | `displayed`, `tts` |
| `inspect` | `radius` de 0 a 2 (opcional, padrão 1) | lê a área em volta do **seu cursor** | `player`, `cursor`, `dimension`, `paused`, `min_y`, `max_y`, `level`, `radius`, `max_radius`, `chest`, `blocks` (só os que não são ar), `air`, `unloaded` |
| `move` | `x`, `y`, `z` | leva o seu cursor até lá | `cursor` |
| `place_block` | `x`, `y`, `z`, `block_id` | gasta um item do baú para colocar um bloco vanilla em ar | `x`, `y`, `z`, `placed` |
| `break_block` | `x`, `y`, `z` | guarda o drop de mão vazia no baú e deixa o excedente no bloco | `x`, `y`, `z`, `removed` |
| `command` | `command` (até 256 caracteres, com ou sem `/`) | roda um comando do Minecraft | `command`, `result`, `output` |

Exemplos de corpo:

```json
{"session_id":"<sessao>","request_id":"<novo>","type":"inspect","args":{"radius":1}}
{"session_id":"<sessao>","request_id":"<novo>","type":"move","args":{"x":11,"y":66,"z":90}}
{"session_id":"<sessao>","request_id":"<novo>","type":"place_block","args":{"x":11,"y":66,"z":90,"block_id":"minecraft:oak_planks"}}
{"session_id":"<sessao>","request_id":"<novo>","type":"break_block","args":{"x":11,"y":66,"z":90}}
{"session_id":"<sessao>","request_id":"<novo>","type":"command","args":{"command":"time set day"}}
```

### Nível, alcance e materiais

Antes de construir, confira `inspect`. O campo `radius` continua sendo o raio de leitura solicitado (0 a 2). O alcance de ação está em `max_radius` e vale 8, 16, 32, 64 ou 0 (sem limite) nos níveis 1 a 5. Exemplo parcial de resposta no nível 2

```json
{"level":2,"radius":1,"max_radius":16,"chest":{"capacity":18,"items":[{"slot":0,"item":"minecraft:oak_planks","count":32,"reserved":false}]}}
```

A lista usa posições a partir de zero e omite espaços vazios. Ignore pilhas com `reserved: true` ao calcular materiais. O jogador pode recuperá-las liberando espaço no inventário e reabrindo **B → Baú**. Confira os [custos e capacidades](guides/DOTIUM.md#níveis-e-baú-do-dot).

- **Nível 1** permite `inspect`, `say` e `move`. O **nível 2** acrescenta `place_block` e `break_block`. Pedra quebrada com a mão não dá item.
- **Nível 3** libera `locate`, `time query` e `seed`.
- **Nível 4** acrescenta `time set`, `tp` ou `teleport` para coordenadas do próprio jogador (exemplo `tp @s ~ ~1 ~`) e `effect give @s` leve. Use `speed`, `haste`, `jump_boost`, `night_vision`, `water_breathing` ou `slow_falling`, de 1 a 60 segundos, amplificador 0.
- **Nível 5** acrescenta `weather` e `kill`. Só nesse nível com cheats ativados o filtro aceita comandos fora da lista, como `give`, `gamemode`, `summon`, `fill`, `setblock`, `clone` e `execute`. O limite de permissão *gamemaster* continua valendo, inclusive para `op` e `deop`. Com cheats, comandos como `execute` podem contornar as restrições das ações diretas.
- `commands_enabled: false` bloqueia todos os comandos da API. Quando autorizados, rodam como o jogador vinculado. `@s` e `~` se referem a ele. Todos veem o comando no chat. A resposta vem em `result.output` e falhas do jogo retornam `command_failed`.

Limites do mundo (o jogo recusa no `action.result` o que fugir deles):

- O alvo de uma ação direta precisa respeitar `max_radius` em relação a algum jogador na dimensão e ficar entre `min_y` e
  `max_y`, num chunk já carregado. O mod nunca carrega chunks à força.
- `place_block` só funciona onde hoje há ar, e o bloco precisa se sustentar ali (uma tocha precisa de
  apoio, por exemplo).
- São bloqueados bedrock, barreira, portais, blocos de comando ou estrutura, qualquer bloco com
  inventário ou dados próprios (baú, fornalha, placa, spawner...), líquidos e fogo.
- `block_id` aceita `minecraft:stone` ou só `stone`. Blocos de outros mods são recusados.
- O cursor nasce na posição do jogador. Se o jogador trocar de dimensão, o cursor vai junto.

## Um jeito de olhar antes de construir

1. `inspect` com `radius` 0 a 2 lê só em volta do cursor. O resultado também diz onde o jogador está
   (`result.player.block_x/y/z`).
2. `move` o cursor para perto de onde vai construir, e `inspect` de novo para ver o que tem lá.
3. `place_block` só nas posições que não apareceram em `blocks` (ou seja, ar).

O mod roda até 4 ações por tick (20 ticks por segundo). Pode mandar várias seguidas, mas a fila tem 64
lugares; se encher, a resposta é `429` e você espera um pouco.

## Jogar junto: um pedido de construção

Exemplo: o jogador diz "faz uma torre de pedra do meu lado".

1. `say` curto: "Beleza, vou levantar uma torre de 4 blocos do seu lado!"
2. `inspect` com `radius` 1 para saber onde o jogador está (`result.player.block_x/y/z`).
3. Escolha a base: por exemplo, `x` do jogador + 2, mesmo `y` e mesmo `z`. `move` o cursor até lá e
   `inspect` de novo para confirmar que é ar.
4. Um `place_block` por bloco, de baixo para cima: `y`, `y+1`, `y+2`, `y+3`, cada um com o seu `request_id`.
5. Leia os `action.result`. Se algum falhou (`not_empty`, `cannot_survive`...), ajuste e tente outra posição.
6. `say` no fim: "Pronto! Torre de pedra feita."

Confira se o Dot está no nível 2 ou superior e se há quatro blocos de pedra disponíveis no baú. Respeite o alcance atual.

## Opcional: ciclo automático para um programa

Se o Dot for ligado por um programa em vez de você digitar os comandos, este script faz o ciclo inteiro.
Copie para `dot-minecraft.ps1` e troque a função `Responder` pelo código que gera a resposta. O resto
cuida do cursor de eventos, da troca de mundo, do reinício do jogo e dos erros. As duas primeiras linhas
de `$API`/`$AUTH` são do caminho B; pela ponte, troque pelas do caminho A.

```powershell
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$cfg  = Get-Content -Raw -Encoding UTF8 "$env:APPDATA\.minecraft\config\dotopia.json" | ConvertFrom-Json
$API  = "http://127.0.0.1:$($cfg.port)"
$AUTH = "Authorization: Bearer $($cfg.token)"
# pela ponte do Red (caminho A), no lugar das três linhas acima:
# $API  = "https://<endereço do Red>/api/editor/minecraft"
# $AUTH = "Authorization: Bearer $env:RED_TOKEN"

function Invoke-Dotopia([string]$Metodo, [string]$Caminho, $Corpo = $null) {
    $saida = Join-Path $env:TEMP "dotopia-resp-$PID.json"
    $a = @('-s', '-o', $saida, '-w', '%{http_code}', '-X', $Metodo, '-H', $AUTH)
    if ($null -ne $Corpo) {
        $entrada = Join-Path $env:TEMP "dotopia-req-$PID.json"
        [IO.File]::WriteAllText($entrada, ($Corpo | ConvertTo-Json -Depth 6 -Compress))
        $a += @('-H', 'Content-Type: application/json; charset=utf-8', '--data-binary', "@$entrada")
    }
    $codigo = [int](& curl.exe @a "$API$Caminho")
    $json = $null
    if ($codigo -gt 0 -and (Test-Path $saida)) { $json = [IO.File]::ReadAllText($saida, [Text.Encoding]::UTF8) | ConvertFrom-Json }
    [pscustomobject]@{ Codigo = $codigo; Json = $json }
}

# Troque pela sua lógica: recebe o que o jogador disse, devolve o que o Dot responde.
function Responder([string]$texto, [string]$origem) {
    "Ouvi você ($origem): $texto"
}

$instancia = $null
$cursor = 0
while ($true) {
    $r = Invoke-Dotopia GET "/v1/events?after=$cursor&wait_ms=20000"
    if ($r.Codigo -in 0, 503) { Start-Sleep 5; continue }                # jogo fechado (503: ponte offline)
    if ($r.Codigo -eq 410) { $cursor = $r.Json.resume_after; continue }  # cursor saiu da janela
    if ($r.Codigo -ne 200) { Start-Sleep 1; continue }
    if ($r.Json.instance_id -ne $instancia) {                            # jogo (re)aberto: comece do agora
        $instancia = $r.Json.instance_id
        $cursor = (Invoke-Dotopia GET '/v1/session').Json.latest_event_id
        continue
    }
    foreach ($e in $r.Json.events) {
        switch ($e.type) {
            'world.opened'   { Write-Host "mundo aberto: $($e.data.level_name)" }
            'world.closed'   { Write-Host "mundo fechado" }
            'player.message' {
                $resposta = Responder $e.data.text $e.data.source
                $a = Invoke-Dotopia POST '/v1/actions' @{
                    session_id = $e.session_id
                    request_id = [guid]::NewGuid().ToString()
                    type       = 'say'
                    args       = @{ text = $resposta }
                }
                Write-Host "player.message -> say HTTP $($a.Codigo)"
            }
            'action.result'  { if (-not $e.data.ok) { Write-Host "acao $($e.data.type) falhou: $($e.data.error)" } }
        }
    }
    $cursor = $r.Json.next_cursor
}
```

Para testar: rode o script, entre num mundo e digite `/dotopia oi Dot` no chat do jogo.

## Repetir uma ação com segurança

Se você não souber se uma ação chegou (por exemplo, a conexão caiu antes do `202`), mande **de novo
com o mesmo `request_id` e o mesmo conteúdo**. Na mesma sessão, o mod devolve a aceitação anterior e
não executa de novo. Reutilizar o `request_id` com outro conteúdo dá `409`. O mod lembra os últimos
1024 `request_id` de cada sessão.

## Quando o mundo fecha

- Ao receber `world.closed`, pare de agir naquela sessão. Ações que ainda estavam na fila voltam como
  `action.result` com `error: "session_closed"`.
- Uma ação com `session_id` antigo dá `409 stale_session`, e a resposta traz `current_session_id` (vazio
  se o jogador estiver no menu).
- Se uma fala por voz estava sendo transcrita quando o mundo fechou, ela é descartada. Nada da sessão
  antiga vaza para a próxima.
- Se `instance_id` mudar, o jogo foi reaberto e os IDs de eventos recomeçaram: volte o cursor para o
  `latest_event_id` atual (ou 0, se quiser reler o buffer).

## Quando algo dá errado

Toda resposta de erro da API é JSON: `{"error": "<codigo>", "message": "<texto>"}`.

| HTTP | `error` | O que aconteceu | O que fazer |
| --- | --- | --- | --- |
| sem resposta | | jogo fechado, ou porta ocupada por outro programa | espere e tente de novo a cada poucos segundos |
| `401` | `unauthorized` | token errado ou ausente | leia de novo a config (passo 1); se ela foi apagada, o jogo gerou outro token |
| `400` | `bad_request` | JSON inválido, `type` desconhecido ou argumento errado (coordenada não inteira, texto vazio ou com mais de 500 caracteres, bloco de outro mod) | corrija conforme `message` |
| `409` | `stale_session` | o mundo daquela sessão fechou, ou não há mundo aberto | pegue o `session_id` atual em `GET /v1/session` ou no último `world.opened` |
| `409` | `request_id_conflict` | `request_id` já usado com outro conteúdo nesta sessão | gere um `request_id` novo |
| `410` | `cursor_out_of_window` | o cursor de eventos é antigo demais (o buffer guarda 1024) ou de outra instância | continue de `after=resume_after` |
| `413` | `body_too_large` | corpo acima de 16 KB | mande menos |
| `429` | `queue_full` | 64 ações esperando | espere 1 segundo e reenvie |
| `429` | `too_many_waiters` | mais de 4 long polls ao mesmo tempo | use só um |
| `503` | `shutting_down` | o jogo está fechando | espere ele voltar |

Erros que chegam no `action.result` (a ação foi aceita, mas o mundo recusou):

| `error` | O que fazer |
| --- | --- |
| `missing_item` | peça ao jogador que coloque o material no baú |
| `level_too_low` | consulte o nível exigido na mensagem |
| `command_not_allowed` | use um comando e argumentos permitidos |
| `out_of_range` | escolha um ponto dentro do alcance do nível |
| `out_of_world_height` | `y` fora de `min_y`..`max_y` |
| `chunk_not_loaded` | área longe demais para estar carregada; fique perto do jogador |
| `not_empty` | já tem bloco ali; quebre antes ou escolha outro lugar |
| `already_empty` | não há bloco para quebrar |
| `unknown_block` | `block_id` não existe no 26.4 |
| `block_not_allowed` | bloco bloqueado pelo Core (veja a lista acima) |
| `cannot_survive` | o bloco não se sustenta ali (tocha, flor, porta...) |
| `session_closed` | o mundo fechou antes de a ação rodar |

## Jogando com amigos (vários Dots no mesmo mundo)

O mundo pode ter outros jogadores (entraram por LAN) e outros Dots (o de cada amigo, pela ponte). O que muda:

- Todos veem o chat: as mensagens dos jogadores (`<nome> -> Dot: ...`) e as respostas de cada Dot. Você
  aparece como `[Dot]` (conta principal) ou `[Dot de <nome da conta>]`. A narração toca só no PC de quem
  hospeda o mundo.
- Todo `player.message` chega para **todos** os Dots. Use `data.player` (quem falou) e `data.host` (`true`
  para quem hospeda) para decidir. Responda quando a mensagem for do seu jogador ou chamar você pelo nome;
  se for para o outro Dot, fique quieto. Assim os dois não respondem a mesma coisa.
- Configure [o vínculo por UUID](CORE_REFERENCE.md#jogando-com-amigos). A ponte omite `chest` dos resultados de outras contas.
- Todo `action.result` também chega para todos. Os seus são os que têm o seu `request_id` (o campo
  `data.dot` diz de qual conta veio). Seus `request_id` nunca colidem com os de outro Dot.
- Você age perto de **qualquer jogador** (até `max_radius` blocos), na dimensão do jogador vinculado. O
  `inspect` traz `players`, com o nome e a posição de cada um.
- Pela ponte, sem escolher nada, você cai no Minecraft da sua conta; se ele não estiver ligado, num mundo
  que outra conta compartilhou com você. Para ver os mundos que alcança e escolher:
  ```powershell
  curl.exe -s "$API/pontes" -H $AUTH        # {"pontes":[{"id":"pon_...","nome":"...","online":true,...}]}
  $P = "ponte=pon_..."                       # o id escolhido da lista acima
  curl.exe -s "$API/v1/session?$P" -H $AUTH  # e o mesmo ?ponte=... (ou &ponte=...) em todas as rotas
  ```
  `404 ponte_inexistente`: o dono do mundo não compartilhou com a sua conta (ou revogou).

## Boas maneiras no chat

- Responda só a `player.message`. Não fale sozinho em loop.
- Frases curtas soam melhor: a narração leva alguns segundos por frase, e as falas entram numa fila.
- O chat mostra texto puro, numa linha só. Quebras de linha viram espaço, e códigos `§` de cor são removidos.
- Se o jogador pedir uma construção, avise no `say` o que vai fazer e confira os `action.result`
  antes de dizer que terminou.

## Resumo para conferir

- [ ] Pela ponte: `$API` do Red com `/api/editor/minecraft` e o token de editor; ou, no mesmo PC, o token lido da config
- [ ] `[Console]::OutputEncoding` em UTF-8 e JSON salvo sem BOM
- [ ] Um único long poll em `/v1/events`, sempre guardando o `next_cursor`
- [ ] `session_id` tirado do evento ao qual você responde
- [ ] `request_id` novo por ação (o mesmo só para repetir a mesma ação)
- [ ] Depois do `202`, conferiu o `action.result` com o mesmo `request_id`
- [ ] Trata `410` (`resume_after`), troca de `instance_id` e `world.closed`
