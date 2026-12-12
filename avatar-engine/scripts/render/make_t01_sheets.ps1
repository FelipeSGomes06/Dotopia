# Phase 4 · T01 — review sheets 00–11 (eye styles). powershell -NoProfile -ExecutionPolicy Bypass -File scripts/render/make_t01_sheets.ps1
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
. (Join-Path $PSScriptRoot 'sheetlib.ps1')
$P = Join-Path $root 'previews\phase-04-task-01'
$O = Join-Path $P 'sheets'
New-Item -ItemType Directory -Force $O | Out-Null
$styles = @('eyes_round', 'eyes_dot', 'eyes_vertical_pupil')
$bodies = @('sphere', 'bunny', 'capsule', 'triangle', 'flower', 'frog', 'heart', 'butterfly', 'rosette', 'polygon', 'diamond')
$ovalc = @{ sphere = 'avatar_sphere_white_smooth'; bunny = 'avatar_bunny_lime_smooth'; capsule = 'avatar_capsule_white_smooth';
    triangle = 'avatar_triangle_white_smooth'; flower = 'avatar_flower_white_smooth'; frog = 'avatar_frog_white_smooth';
    heart = 'avatar_heart_white_smooth'; butterfly = 'avatar_butterfly_white_smooth'; rosette = 'avatar_rosette_white_smooth';
    polygon = 'avatar_polygon_white_smooth'; diamond = 'avatar_diamond_white_smooth' }
$comps = Get-Content (Join-Path $root 'scripts\render\style_comps.txt') | Where-Object { $_ }
$matrix = Get-Content (Join-Path $root 'scripts\render\style_matrix.txt') | Where-Object { $_ }
function C($st, $b) { $comps | Where-Object { $_ -like "${st}__${b}_*" } | Select-Object -First 1 }
$ref = Join-Path $P 'reference'
$names = @{ eyes_round = 'Round'; eyes_dot = 'Dot'; eyes_vertical_pupil = 'Vertical Pupil'; eyes_oval = 'Oval (aprovado)' }

# 00 collection: oval + 3 styles on the sphere, front + 3/4, and the reference row
$s = New-Sheet 1680 1060 '00 · Coleção de estilos de olho — Batch I (4 de 8)' 'Oval (aprovado, Fases 1–3) + Round, Dot, Vertical Pupil (T01, aguardando aprovação) · esfera · render Cycles, view Standard'
Add-Img $s (Join-Path $ref 'ref03_eyes_tab_row_x3.png') 16 80 1648 300 'ref_03 · aba Eyes (ordem: winged, oval, starry, vertical pupil, dot · round, ringed, half-lidded)'
$x = 16
foreach ($st in @('eyes_oval') + $styles) {
    $c = if ($st -eq 'eyes_oval') { 'oval__avatar_sphere_white_smooth' } else { C $st 'sphere' }
    Add-Img $s (Join-Path $P "final\${c}_front.png") $x 400 410 320 "$($names[$st]) · frente"
    Add-Img $s (Join-Path $P "final\${c}_three_quarter.png") $x 724 410 320 "$($names[$st]) · 3/4"
    $x += 416
}
Save-Sheet $s (Join-Path $O '00_eye_style_collection.png')

# 01–03 reference comparisons
$i = 1
foreach ($st in $styles) {
    $tag = $st.Substring(5)
    $s = New-Sheet 1680 900 ("{0:00} · {1} — referência × render" -f $i, $names[$st]) 'Esquerda: ícone da ref_03 (8×, vizinho mais próximo; ícone de UI, não render) · centro: oval na mesma escala (calibração) · direita: render T01'
    Add-Img $s (Join-Path $ref "ref03_eyes_${tag}_x8.png") 16 84 400 400 'ref_03 · ícone' -nearest
    Add-Img $s (Join-Path $ref 'ref03_eyes_oval_x8.png') 16 490 400 400 'ref_03 · oval (calibração 1:1)' -nearest
    Add-Img $s (Join-Path $P ("final\{0}_front.png" -f (C $st 'sphere'))) 424 84 620 620 'T01 · esfera · frente'
    $mc = $matrix | Where-Object { $_ -like "${st}__*" } | Select-Object -First 1
    Add-Img $s (Join-Path $P "expr\${mc}_closed_front.png") 1052 84 300 300 'fechado (piscar = 1)'
    Add-Img $s (Join-Path $P "expr\${mc}_relaxed_front.png") 1360 84 300 300 'relaxado'
    Add-Img $s (Join-Path $P ("final\{0}_three_quarter.png" -f (C $st 'sphere'))) 1052 392 300 300 'esfera · 3/4'
    Add-Img $s (Join-Path $P "final\${mc}_front.png") 1360 392 300 300 ($mc -replace '_smooth$', '')
    Add-Text $s 'Medidas, interpretação e não-observáveis: docs/specifications/eyes/' 424 720 'S'
    Save-Sheet $s (Join-Path $O ("{0:00}_{1}_reference_comparison.png" -f $i, $tag))
    $i++
}

# 04 all bodies × 4 styles
$cw = 150; $s = New-Sheet (16 + 140 + 11 * $cw + 16) (90 + 4 * ($cw + 6) + 20) '04 · Matriz 11 corpos × 4 estilos (frente)' 'Oval = composição branca aprovada (render de referência T01); estilos novos em cores rotativas do catálogo'
$y = 90
foreach ($st in @('eyes_oval') + $styles) {
    Add-Text $s $names[$st] 16 ($y + 60) 'S' 'White'
    $x = 156
    foreach ($b in $bodies) {
        $c = if ($st -eq 'eyes_oval') { "oval__$($ovalc[$b])" } else { C $st $b }
        Add-Img $s (Join-Path $P "final\${c}_front.png") $x $y $cw $cw $(if ($st -eq 'eyes_oval') { $b } else { '' })
        $x += $cw
    }
    $y += $cw + 6
}
Save-Sheet $s (Join-Path $O '04_all_bodies_eye_matrix.png')

# 05 expressions (matrix)
$states = @('half', 'closed', 'line', 'mid', 'relaxed')
$cw = 170; $s = New-Sheet (16 + 300 + 5 * $cw + 16) (90 + $matrix.Count * ($cw + 4) + 10) '05 · Expressões — matriz representativa (11 combinações)' 'meio-piscar · fechado · linha (início do relaxar) · meio do traço · relaxado — morphs reais, frente'
$y = 90
foreach ($c in $matrix) {
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 70) 'X' 'White'
    $x = 316
    foreach ($st in $states) { Add-Img $s (Join-Path $P "expr\${c}_${st}_front.png") $x $y $cw $cw $(if ($y -eq 90) { $st } else { '' }); $x += $cw }
    $y += $cw + 4
}
Save-Sheet $s (Join-Path $O '05_expression_comparison.png')

# 06 gaze + blink
$gz = @('yl', 'yr', 'pu', 'pd', 'corner', 'cornerhalf', 'cornerrelaxed')
$gl = @{ yl = 'yaw +'; yr = 'yaw −'; pu = 'pitch +'; pd = 'pitch −'; corner = 'canto'; cornerhalf = 'canto + meio-piscar'; cornerrelaxed = 'canto + relaxado' }
$cw = 150; $s = New-Sheet (16 + 300 + 7 * $cw + 16) (90 + $matrix.Count * ($cw + 4) + 10) '06 · Olhar e piscar — limites por combinação' 'olhar no limite do contrato (yaw/pitch), canto combinado, canto + meio-piscar, canto + relaxado · frente'
$y = 90
foreach ($c in $matrix) {
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 60) 'X' 'White'
    $x = 316
    foreach ($g in $gz) { Add-Img $s (Join-Path $P "gaze\${c}_${g}_front.png") $x $y $cw $cw $(if ($y -eq 90) { $gl[$g] } else { '' }); $x += $cw }
    $y += $cw + 4
}
Save-Sheet $s (Join-Path $O '06_gaze_and_blink_validation.png')

function J($path) { if (Test-Path -LiteralPath $path) { Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json } else { $null } }
function Verdict($js, $key) { if ($null -eq $js) { return 'sem dado' }; $r = $js.results.$key; if ($null -eq $r) { return 'sem dado' }; if ($r.pass) { 'PASS' } else { 'FAIL' } }
# 07 small sizes (mask v2): AA strips 32/64/128, 3/4 view, matrix + polygon oval
# amostra representativa (decisão do Breno, opção B, 2026-12-11): 11 corpos com oval + 16 combinações de estilo
$sample = @('eyes_round__sphere_white_smooth', 'eyes_dot__sphere_yellow_smooth', 'eyes_vertical_pupil__sphere_coral_smooth',
    'eyes_round__heart_coral_smooth', 'eyes_dot__heart_magenta_smooth', 'eyes_vertical_pupil__heart_pink_smooth',
    'eyes_round__triangle_yellow_smooth', 'eyes_dot__triangle_coral_smooth', 'eyes_vertical_pupil__triangle_magenta_smooth',
    'eyes_round__frog_teal_smooth', 'eyes_dot__frog_cyan_smooth', 'eyes_vertical_pupil__frog_white_smooth',
    'eyes_round__bunny_pink_smooth', 'eyes_vertical_pupil__bunny_purple_smooth',
    'eyes_round__diamond_white_smooth', 'eyes_vertical_pupil__diamond_teal_smooth')
function MaskDir($c) { if ($c -eq 'avatar_sphere_white_smooth') { 'controls\sphere_none' } else { $c } }
$list = @($bodies | ForEach-Object { $ovalc[$_] }) + $sample
$s = New-Sheet 1900 (90 + $list.Count * 150 + 10) '07 · Tamanhos pequenos — AA 32 / 64 / 128 px (3/4), métrica v2 por máscara' 'amostra: 11 corpos com oval + 16 combinações de estilo · cada tira: beauty (runtime) em cima, máscara de superfície visível embaixo (R esq., G dir., B pupila) · a cada 3 quadros'
$y = 90
foreach ($c in $list) {
    $jm = J (Join-Path $P ("small_size_mask\{0}\small_size_mask.json" -f (MaskDir $c)))
    $vv = (32, 64, 128 | ForEach-Object { "{0}:{1}" -f $_, (Verdict $jm "three_quarter:${_}:aa") }) -join ' '
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 40) 'X' 'White'
    Add-Text $s $vv 16 ($y + 66) 'X'
    $x = 300
    foreach ($px in 32, 64, 128) { Add-Img $s (Join-Path $P ("small_size_mask\{0}\strip_three_quarter_${px}_aa.png" -f (MaskDir $c))) $x $y 530 146 "$px px" -nearest; $x += 534 }
    $y += 150
}
Save-Sheet $s (Join-Path $O '07_small_size_comparison.png')

# 08 source vs runtime
$cw = 200; $s = New-Sheet (16 + 300 + 4 * $cw + 16) (90 + $matrix.Count * ($cw + 4) + 10) '08 · Fonte × runtime' 'A = malhas fonte + Cycles estúdio · B = malhas runtime + matcap (prévia do runtime) · frente e 3/4'
$y = 90
foreach ($c in $matrix) {
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 80) 'X' 'White'
    Add-Img $s (Join-Path $P "final\${c}_front.png") 316 $y $cw $cw $(if ($y -eq 90) { 'fonte · frente' } else { '' })
    Add-Img $s (Join-Path $P "runtime\${c}_front.png") (316 + $cw) $y $cw $cw $(if ($y -eq 90) { 'runtime · frente' } else { '' })
    Add-Img $s (Join-Path $P "final\${c}_three_quarter.png") (316 + 2 * $cw) $y $cw $cw $(if ($y -eq 90) { 'fonte · 3/4' } else { '' })
    Add-Img $s (Join-Path $P "runtime\${c}_three_quarter.png") (316 + 3 * $cw) $y $cw $cw $(if ($y -eq 90) { 'runtime · 3/4' } else { '' })
    $y += $cw + 4
}
Save-Sheet $s (Join-Path $O '08_source_runtime_comparison.png')

# 09 diversity
$div = @('div_round__bunny_purple_fuzzy_hp', 'div_dot__heart_pink_fuzzy', 'div_vertical_pupil__capsule_teal_fuzzy_hp',
    'div_round__frog_lime_fuzzy_relaxed', 'div_dot__rosette_yellow_smooth_hp', 'div_vertical_pupil__diamond_magenta_fuzzy')
$s = New-Sheet 1680 1150 '09 · Diversidade modular — corpo × cor × material × acessório × estilo de olho' 'combinações genéricas do sistema (nenhuma identidade de personagem) · frente e 3/4'
$x = 16; $y = 84
foreach ($c in $div) {
    Add-Img $s (Join-Path $P "diversity\${c}_front.png") $x $y 270 270 ($c -replace '^div_', '')
    Add-Img $s (Join-Path $P "diversity\${c}_three_quarter.png") $x ($y + 274) 270 270 ''
    $x += 276
    if ($x -gt 1500) { $x = 16; $y += 556 }
}
Save-Sheet $s (Join-Path $O '09_modular_avatar_diversity.png')

# 10 Phase 3 follow-up: mask controls, polygon small size, interpolation contract, open issues
$s = New-Sheet 1900 1500 '10 · Seguimento da Fase 3 — validador do losango, métrica de tamanho pequeno, pendências' 'controles da métrica v2 (máscara de superfície visível) + polígono (falha AA 32 px da T04) + contrato de interpolação'
$y = 84
Add-Text $s 'Controles da métrica v2 (esfera, 3/4, AA 64 px): o positivo deve passar; os negativos devem falhar' 16 $y 'S' 'White'; $y += 28
foreach ($ctl in 'none', 'missing', 'flicker', 'fragmented') {
    $js = J (Join-Path $P "small_size_mask\controls\sphere_$ctl\small_size_mask.json")
    $sz = if ($ctl -eq 'fragmented') { 128 } else { 64 }
    $v = Verdict $js "three_quarter:${sz}:aa"
    $exp = if ($ctl -eq 'none') { 'esperado PASS' } else { 'esperado FAIL' }
    Add-Img $s (Join-Path $P "small_size_mask\controls\sphere_$ctl\strip_three_quarter_${sz}_aa.png") 16 $y 1868 150 "controle '$ctl' · $sz px · resultado $v ($exp)" -nearest
    $y += 156
}
$js = J (Join-Path $P 'small_size_mask\avatar_polygon_white_smooth\small_size_mask.json')
foreach ($px in 32, 64) {
    Add-Img $s (Join-Path $P "small_size_mask\avatar_polygon_white_smooth\strip_three_quarter_${px}_aa.png") 16 $y 1868 150 ("polígono · 3/4 · AA $px px · métrica v2: " + (Verdict $js "three_quarter:${px}:aa") + ' (T04, métrica de contraste: FAIL em 32 px)') -nearest
    $y += 156
}
$ie = J (Join-Path $P 'validation\interp_equivalence.json')
$lines = @('Contrato de interpolação do olhar (docs/specifications/gaze-interpolation-contract.md):',
    '· build, validador e contrato usam facefit.lookup (nlerp bilinear de quaternions + translação bilinear + pesos bilineares com sinal, clamp nas bordas)',
    '· estados de validação = facefit.contract_states (sub 4); o teste diagonal (média de 2 cantos) fica separado como diagnóstico')
if ($ie) {
    $mx = 0.0; $un = 0; $tot = 0
    foreach ($b in $ie.bodies.PSObject.Properties) { foreach ($e in $b.Value.PSObject.Properties) {
            if ($e.Value.max_vertex_displacement_mm -gt $mx) { $mx = $e.Value.max_vertex_displacement_mm }
            $tot += 1; if ($e.Value.diagonal_state_proven_unreachable) { $un += 1 } } }
    $lines += ('· legado × contrato: deslocamento máx. {0:N4} mm · estado diagonal inalcançável em {1}/{2} olhos (prova por busca densa por célula)' -f $mx, $un, $tot)
}
$lines += @('· losango: folga mínima dos olhos fonte nos estados do contrato 0,611 / 0,612 mm (meta 0,6) → PASS (na T04, FAIL só no estado diagonal)',
    '· nova pendência revelada pelos estados densos: triângulo, centróide do olho runtime esquerdo 0,476 mm (< 0,6; > 0, sem penetração)',
    '· sapo: exceções aceitas no fechamento da Fase 3 (orçamento 4.432 tris; continuidade 13,8°; runtime 0,95 mm)')
$ty = $y + 8
foreach ($l in $lines) { Add-Text $s $l 16 $ty 'X' 'Gainsboro'; $ty += 22 }
Save-Sheet $s (Join-Path $O '10_phase3_validation_followup.png')

# 11 compact mobile review (JPEG)
$s = New-Sheet 1600 2050 'DOTOPIA · Fase 4 · T01 — Estilos de olho, Batch I' 'Round · Dot · Vertical Pupil em 11 corpos · aguardando aprovação do Breno'
Add-Img $s (Join-Path $ref 'ref03_eyes_tab_row_x3.png') 16 80 1568 260 'referência (aba Eyes)'
$x = 16
foreach ($st in @('eyes_oval') + $styles) {
    $c = if ($st -eq 'eyes_oval') { 'oval__avatar_sphere_white_smooth' } else { C $st 'sphere' }
    Add-Img $s (Join-Path $P "final\${c}_front.png") $x 350 388 300 $names[$st]; $x += 392
}
$cw = 128; $x0 = 230; $y = 670
Add-Text $s 'Matriz 11 corpos × 4 estilos (frente)' 16 ($y - 30) 'S' 'White'
$x = $x0; foreach ($st in @('eyes_oval') + $styles) { Add-Text $s $names[$st] ($x + 4) ($y - 2) 'X' 'White'; $x += $cw + 4 }
$y += 20
$col = 0
foreach ($b in $bodies) {
    $xx = if ($col -eq 0) { 0 } else { 800 }
    Add-Text $s $b ($xx + 16) ($y + 50) 'X' 'White'
    $x = $xx + 110
    foreach ($st in @('eyes_oval') + $styles) {
        $c = if ($st -eq 'eyes_oval') { "oval__$($ovalc[$b])" } else { C $st $b }
        Add-Img $s (Join-Path $P "final\${c}_front.png") $x $y $cw $cw ''; $x += $cw + 4
    }
    if ($col -eq 1) { $y += $cw + 6; $col = 0 } else { $col = 1 }
}
if ($col -eq 1) { $y += $cw + 6 }
$vs = J (Join-Path $P 'validation\validation_eye_styles.json')
$y += 14
Add-Text $s 'Validação (resumo)' 16 $y 'S' 'White'; $y += 28
if ($vs) {
    $sm = $vs.summary
    Add-Text $s ("Checks dos 33 estilos: {0}/{1} passam" -f $sm.passed, $sm.total) 16 $y 'X'; $y += 22
    $nf = @($sm.failed).Count
    if ($nf -gt 0) {
        $groups = @($sm.failed | ForEach-Object { ($_ -split '\.')[1] } | Group-Object | Sort-Object Count -Descending)
        foreach ($g in $groups) { Add-Text $s ("  falha: {0} × {1}" -f $g.Count, $g.Name) 16 $y 'X'; $y += 22 }
    }
    $np = @($vs.provisional_exceptions.PSObject.Properties).Count
    $ne = @($vs.exceptions.PSObject.Properties).Count
    Add-Text $s ("Exceções provisórias: {0} · exceções aceitas: {1}" -f $np, $ne) 16 $y 'X'; $y += 22
}
foreach ($l in @('Limites de olhar por estilo × corpo: eye_styles.json (Round reduz o olhar em corpos curvos: 3°/2° a 12°/8°)',
        'Regressão facial (matriz, variante B): Dot 4/4 PASS · Round/VP 0/7 — pontos claros da esclera na linha fechada; correção proposta, não aplicada',
        'Tamanhos pequenos (amostra, gate AA): 21/27 sem falha (ovais 9/11, estilos 12/16) · falhas só a 32 px · 17 combinações não testadas',
        'Regressão final: validate_avatar 1406/1427 (igual à T04) · Golden 66/66 · contratos 11/11 · sem penetração em nenhum estilo',
        'Exceções e pendências: ver relatório (bloco Pendências).', 'Nada aprovado visualmente sem o Breno.')) { Add-Text $s $l 16 $y 'X'; $y += 22 }
Save-Sheet $s (Join-Path $O '11_compact_mobile_review.jpg') -jpeg

Write-Output 'SHEETS_00_11_DONE'
