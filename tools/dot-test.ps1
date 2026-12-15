<#
Dotopia: roteiro de teste da API local com curl.exe (Windows PowerShell 5.1 ou PowerShell 7).

  .\tools\dot-test.ps1 smoke      # abre sessao, say, inspect, move, place/break, testes negativos
  .\tools\dot-test.ps1 echo       # agente simulado: responde cada player.message com say
  .\tools\dot-test.ps1 watch      # so imprime eventos (use para ver world.opened/closed)
  .\tools\dot-test.ps1 stale -OldSession <id>   # envia acao com sessao antiga (espera 409)

O token e a porta saem de config\dotopia.json (padrao: run\config no runClient).
Pela ponte do Red: -Base https://<red>/api/editor/minecraft -Token <token de editor do Dot>.
Os corpos JSON vao em arquivo UTF-8 sem BOM (--data-binary @arquivo) para preservar acentos.
#>
param(
    [ValidateSet('smoke', 'echo', 'watch', 'stale')][string]$Mode = 'smoke',
    [string]$Config = (Join-Path $PSScriptRoot '..\run\config\dotopia.json'),
    [string]$OldSession = '',
    [string]$Base = '',
    [string]$Token = ''
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
if (-not $Base -or -not $Token) {
    $cfg = Get-Content -Raw -Encoding UTF8 $Config | ConvertFrom-Json
    if (-not $Base) { $Base = "http://127.0.0.1:$($cfg.port)" }
    if (-not $Token) { $Token = $cfg.token }
}
$Base = $Base.TrimEnd('/')
$Tmp = Join-Path ([IO.Path]::GetTempPath()) "dotopia-test-$PID"
New-Item -ItemType Directory -Force $Tmp | Out-Null
$Utf8 = New-Object System.Text.UTF8Encoding($false)
$script:fail = 0

function Invoke-Dot([string]$Method, [string]$Path, $Body = $null, [string]$Tok = $Token) {
    $out = Join-Path $Tmp 'resp.json'
    $cargs = @('-s', '-o', $out, '-w', '%{http_code}', '-X', $Method, '-H', "Authorization: Bearer $Tok")
    if ($null -ne $Body) {
        $in = Join-Path $Tmp 'req.json'
        [IO.File]::WriteAllText($in, ($Body | ConvertTo-Json -Depth 10 -Compress), $Utf8)
        $cargs += @('-H', 'Content-Type: application/json; charset=utf-8', '--data-binary', "@$in")
    }
    $code = & curl.exe @cargs "$Base$Path"
    $text = if (Test-Path $out) { [IO.File]::ReadAllText($out, $Utf8) } else { '' }
    Remove-Item $out -ErrorAction SilentlyContinue
    $json = $null
    if ($text) { try { $json = $text | ConvertFrom-Json } catch {} }
    [pscustomobject]@{ Code = [int]$code; Json = $json; Text = $text }
}

function Check([string]$Name, [bool]$Ok, [string]$Detail = '') {
    if ($Ok) { Write-Host "[ OK ] $Name" -ForegroundColor Green }
    else { Write-Host "[FAIL] $Name $Detail" -ForegroundColor Red; $script:fail++ }
}

function Wait-Session {
    while ($true) {
        $r = Invoke-Dot GET '/v1/session'
        if ($r.Code -eq 200 -and $r.Json.session) { return $r.Json }
        Write-Host 'Aguardando um mundo single-player aberto...'
        Start-Sleep -Seconds 2
    }
}

$script:cursor = 0
function Sync-Cursor { $script:cursor = (Invoke-Dot GET '/v1/session').Json.latest_event_id }

# Long-poll ate achar o action.result do request_id.
function Wait-Result([string]$RequestId, [int]$TimeoutSec = 20) {
    $deadline = (Get-Date).AddSeconds($TimeoutSec)
    while ((Get-Date) -lt $deadline) {
        $r = Invoke-Dot GET "/v1/events?after=$($script:cursor)&wait_ms=5000"
        if ($r.Code -eq 410) { $script:cursor = $r.Json.resume_after; continue }
        foreach ($e in $r.Json.events) {
            $script:cursor = $e.id
            if ($e.type -eq 'action.result' -and $e.data.request_id -eq $RequestId) { return $e.data }
        }
    }
    throw "sem action.result para $RequestId"
}

function Send-Action($Sid, [string]$Type, $ArgsObj, [string]$Rid = ([guid]::NewGuid().ToString())) {
    $r = Invoke-Dot POST '/v1/actions' @{ session_id = $Sid; request_id = $Rid; type = $Type; args = $ArgsObj }
    [pscustomobject]@{ Rid = $Rid; Code = $r.Code; Json = $r.Json }
}

switch ($Mode) {
    'watch' {
        $c = 0
        while ($true) {
            $r = Invoke-Dot GET "/v1/events?after=$c&wait_ms=20000"
            if ($r.Code -eq 410) { Write-Host "cursor fora da janela, retomando de $($r.Json.resume_after)"; $c = $r.Json.resume_after; continue }
            if ($r.Code -ne 200) { Write-Host "HTTP $($r.Code) $($r.Text)"; Start-Sleep 2; continue }
            foreach ($e in $r.Json.events) { Write-Host ("#{0} {1} sessao={2} {3}" -f $e.id, $e.type, $e.session_id, ($e.data | ConvertTo-Json -Compress -Depth 6)) }
            $c = $r.Json.next_cursor
        }
    }
    'echo' {
        $s = Wait-Session
        $inst = $s.instance_id
        Sync-Cursor
        Write-Host "Agente simulado ativo. No jogo use /dotopia <mensagem> ou segure V para falar. Ctrl+C para sair."
        while ($true) {
            $r = Invoke-Dot GET "/v1/events?after=$($script:cursor)&wait_ms=20000"
            if ($r.Code -eq 410) { $script:cursor = $r.Json.resume_after; continue }
            if ($r.Code -ne 200) { Start-Sleep 2; continue }
            if ($r.Json.instance_id -ne $inst) { $inst = $r.Json.instance_id; $script:cursor = 0; continue }
            foreach ($e in $r.Json.events) {
                $script:cursor = $e.id
                if ($e.type -eq 'player.message') {
                    $t0 = Get-Date
                    $reply = "Oi! Recebi por $($e.data.source): $($e.data.text)"
                    $a = Send-Action $e.session_id 'say' @{ text = $reply }
                    Write-Host ("player.message ({0}) -> say HTTP {1} em {2:N0} ms" -f $e.data.source, $a.Code, ((Get-Date) - $t0).TotalMilliseconds)
                } elseif ($e.type -like 'world.*') { Write-Host "$($e.type) $($e.session_id)" }
            }
        }
    }
    'stale' {
        $s = Wait-Session
        $r = Send-Action $OldSession 'say' @{ text = 'nao deveria aparecer' }
        Check 'acao com sessao antiga -> 409' ($r.Code -eq 409) "HTTP $($r.Code)"
        Check 'resposta indica a sessao atual' ($r.Json.current_session_id -eq $s.session.session_id)
    }
    'smoke' {
        $bad = Invoke-Dot GET '/v1/session' $null 'token-errado'
        Check 'token incorreto -> 401' ($bad.Code -eq 401) "HTTP $($bad.Code)"

        $s = Wait-Session
        $sid = $s.session.session_id
        Write-Host "instance=$($s.instance_id) sessao=$sid mundo=$($s.session.level_name) dim=$($s.session.dimension) pausado=$($s.session.paused)"
        if ($s.session.paused) { Write-Host 'O jogo esta pausado: as acoes so rodam quando voce voltar ao jogo (Esc).' -ForegroundColor Yellow }

        $ev = Invoke-Dot GET '/v1/events?after=0&wait_ms=0'
        Check 'world.opened da sessao atual no buffer' ([bool]($ev.Json.events | Where-Object { $_.type -eq 'world.opened' -and $_.session_id -eq $sid }))
        Sync-Cursor

        $a = Send-Action $sid 'say' @{ text = 'Olá! Eu sou o Dot. Ação, coração e pão de queijo: acentos ok.' }
        Check 'say aceito (202)' ($a.Code -eq 202) "HTTP $($a.Code)"
        $res = Wait-Result $a.Rid
        Check "say exibido no chat (tts=$($res.result.tts))" ($res.ok -and $res.result.displayed)

        $a = Send-Action $sid 'inspect' @{ radius = 1 }
        $ins = Wait-Result $a.Rid
        Check 'inspect ok' $ins.ok
        $p = $ins.result.player
        Write-Host "jogador em $($p.block_x) $($p.block_y) $($p.block_z); cursor $($ins.result.cursor.x) $($ins.result.cursor.y) $($ins.result.cursor.z); $($ins.result.blocks.Count) blocos solidos lidos"

        # Alvo: 2 blocos acima da cabeca, deslocado 2 em X, e conferido como ar.
        $tx = $p.block_x + 2; $ty = $p.block_y + 3; $tz = $p.block_z
        $a = Send-Action $sid 'move' @{ x = $tx; y = $ty; z = $tz }
        $mv = Wait-Result $a.Rid
        Check 'move atualiza o cursor' ($mv.ok -and $mv.result.cursor.x -eq $tx -and $mv.result.cursor.y -eq $ty)

        $a = Send-Action $sid 'inspect' @{ radius = 0 }
        $look = Wait-Result $a.Rid
        if ($look.result.blocks.Count -gt 0) { Write-Host "Aviso: alvo nao esta vazio ($($look.result.blocks[0].block))" -ForegroundColor Yellow }

        $place = Send-Action $sid 'place_block' @{ x = $tx; y = $ty; z = $tz; block_id = 'minecraft:dirt' }
        $pr = Wait-Result $place.Rid
        $hasDirt = $ins.result.chest.items | Where-Object { $_.item -eq 'minecraft:dirt' -and -not $_.reserved }
        if ($ins.result.level -eq 1) {
            Check 'nivel 1 bloqueia place_block' ($pr.error -eq 'level_too_low')
        } elseif ($look.result.blocks.Count -gt 0) {
            Check 'alvo ocupado preservado' ($pr.error -eq 'not_empty')
        } elseif (-not $hasDirt) {
            Check 'bau sem terra -> missing_item' ($pr.error -eq 'missing_item')
        } else {
            Check "place_block dirt em $tx $ty $tz" $pr.ok ($pr | ConvertTo-Json -Compress)
        }

        $dup = Send-Action $sid 'place_block' @{ x = $tx; y = $ty; z = $tz; block_id = 'minecraft:dirt' } $place.Rid
        Check 'repetir request_id identico -> 202 sem duplicar' ($dup.Code -eq 202 -and $dup.Json.request_id -eq $place.Rid)
        $conf = Send-Action $sid 'place_block' @{ x = $tx; y = $ty; z = $tz; block_id = 'minecraft:stone' } $place.Rid
        Check 'reusar request_id com outro conteudo -> 409' ($conf.Code -eq 409)

        if ($pr.ok) {
            $a = Send-Action $sid 'break_block' @{ x = $tx; y = $ty; z = $tz }
            $br = Wait-Result $a.Rid
            Check 'break_block remove a terra colocada' ($br.ok -and $br.result.removed -eq 'minecraft:dirt')
        }

        $a = Send-Action $sid 'move' @{ x = 20000000; y = $p.block_y; z = 20000000 }
        $far = Wait-Result $a.Rid
        $expected = if ($ins.result.level -eq 5) { 'chunk_not_loaded' } else { 'out_of_range' }
        Check "alvo distante -> $expected" ((-not $far.ok) -and $far.error -eq $expected)
        $a = Send-Action $sid 'move' @{ x = $p.block_x; y = 10000; z = $p.block_z }
        $hi = Wait-Result $a.Rid
        Check 'y acima do mundo -> out_of_world_height' ((-not $hi.ok) -and $hi.error -eq 'out_of_world_height')
        $bad = Send-Action $sid 'move' @{ x = 1.5; y = 0; z = 0 }
        Check 'coordenada nao inteira -> 400' ($bad.Code -eq 400)
        $bad = Send-Action $sid 'place_block' @{ x = 0; y = 0; z = 0; block_id = 'outro_mod:bloco' }
        Check 'bloco nao vanilla -> 400' ($bad.Code -eq 400)
        $r = Invoke-Dot GET '/v1/events?after=999999999&wait_ms=0'
        Check 'cursor fora da janela -> 410 com resume_after' ($r.Code -eq 410 -and $null -ne $r.Json.resume_after)

        Write-Host ''
        Write-Host "Sessao testada: $sid  (guarde para: .\tools\dot-test.ps1 stale -OldSession $sid)"
        if ($script:fail -eq 0) { Write-Host 'Todos os testes passaram.' -ForegroundColor Green } else { Write-Host "$($script:fail) falha(s)." -ForegroundColor Red; exit 1 }
    }
}
Remove-Item -Recurse -Force $Tmp -ErrorAction SilentlyContinue
