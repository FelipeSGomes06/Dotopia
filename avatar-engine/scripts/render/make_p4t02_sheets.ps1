# Phase 4 · T02 — review sheets 00–12 (complete eye collection). powershell -NoProfile -ExecutionPolicy Bypass -File scripts/render/make_p4t02_sheets.ps1
# Dot renders come from the sealed T01 folder (face unchanged since T01, not rebuilt); every other style from T02.
$ErrorActionPreference = 'Stop'
$root = Resolve-Path (Join-Path $PSScriptRoot '..\..')
. (Join-Path $PSScriptRoot 'sheetlib.ps1')
$P = Join-Path $root 'previews\phase-04-task-02'
$P1 = Join-Path $root 'previews\phase-04-task-01'
$O = Join-Path $P 'sheets'
New-Item -ItemType Directory -Force $O | Out-Null
$new = @('eyes_winged', 'eyes_starry', 'eyes_ringed', 'eyes_half_lidded')
$all = @('eyes_oval', 'eyes_round', 'eyes_dot', 'eyes_vertical_pupil') + $new
$bodies = @('sphere', 'bunny', 'capsule', 'triangle', 'flower', 'frog', 'heart', 'butterfly', 'rosette', 'polygon', 'diamond')
$ovalc = @{ sphere = 'avatar_sphere_white_smooth'; bunny = 'avatar_bunny_lime_smooth'; capsule = 'avatar_capsule_white_smooth';
    triangle = 'avatar_triangle_white_smooth'; flower = 'avatar_flower_white_smooth'; frog = 'avatar_frog_white_smooth';
    heart = 'avatar_heart_white_smooth'; butterfly = 'avatar_butterfly_white_smooth'; rosette = 'avatar_rosette_white_smooth';
    polygon = 'avatar_polygon_white_smooth'; diamond = 'avatar_diamond_white_smooth' }
$comps = Get-Content (Join-Path $root 'scripts\render\style_comps_t02.txt') | Where-Object { $_ }
$matrix = Get-Content (Join-Path $root 'scripts\render\style_matrix_t02.txt') | Where-Object { $_ -and $_ -notlike 'eyes_dot__*' }
# lean strategy (2026-12-12): expressions rendered for the representative set only (render_t02.sh LEAN=1)
$exprset = @($comps | Where-Object { $_ -match '^eyes_(winged|starry|ringed|half_lidded)__(sphere|heart)_' }) + @('eyes_round__sphere_white_smooth', 'eyes_round__heart_coral_smooth', 'eyes_vertical_pupil__capsule_cyan_smooth')
function C($st, $b) { $comps | Where-Object { $_ -like "${st}__${b}_*" } | Select-Object -First 1 }
function Img($st, $c, $sub, $suffix) {   # final/runtime/expr image path: Dot -> sealed T01 renders, oval -> T01 reference renders
    if ($st -eq 'eyes_dot' -or $st -eq 'eyes_oval') { Join-Path $P1 "$sub\${c}_$suffix.png" } else { Join-Path $P "$sub\${c}_$suffix.png" }
}
function OvalC($b) { "oval__$($ovalc[$b])" }
$ref = Join-Path $P 'reference'
$ref1 = Join-Path $P1 'reference'
$names = @{ eyes_oval = 'Oval'; eyes_round = 'Round'; eyes_dot = 'Dot'; eyes_vertical_pupil = 'Vertical Pupil'; eyes_winged = 'Winged';
    eyes_starry = 'Starry'; eyes_ringed = 'Ringed'; eyes_half_lidded = 'Half-lidded' }
function J($path) { if (Test-Path -LiteralPath $path) { Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json } else { $null } }
function Verdict($js, $key) { if ($null -eq $js) { return 'sem dado' }; $r = $js.results.$key; if ($null -eq $r) { return 'sem dado' }; if ($r.pass) { 'PASS' } else { 'FAIL' } }

# 00 complete collection: 8 styles on the sphere, front + 3/4
$s = New-Sheet 1700 1010 '00 · Coleção completa de olhos — 8 de 8 estilos' 'esfera · Cycles, view Standard · Oval (aprovado) · Round, Dot, VP (T01; Round/VP corrigidos na T02) · Winged, Starry, Ringed, Half-lidded (T02)'
Add-Img $s (Join-Path $ref1 'ref03_eyes_tab_row_x3.png') 16 80 1668 250 'ref_03 · aba Eyes (ordem da UI: winged, oval, starry, vertical pupil, dot · round, ringed, half-lidded)'
$x = 16; $y = 340
foreach ($st in $all) {
    $c = if ($st -eq 'eyes_oval') { OvalC 'sphere' } else { C $st 'sphere' }
    Add-Img $s (Img $st $c 'final' 'front') $x $y 205 205 "$($names[$st]) · frente"
    Add-Img $s (Img $st $c 'final' 'three_quarter') $x ($y + 330) 205 205 '3/4'
    $x += 210
}
Save-Sheet $s (Join-Path $O '00_complete_eye_collection.png')

# 01–04 reference comparisons for the new styles
$i = 1
foreach ($st in $new) {
    $tag = $st.Substring(5)
    $s = New-Sheet 1700 920 ("{0:00} · {1} — referência × render" -f $i, $names[$st]) 'Esquerda: ícone da ref_03 (10×, vizinho mais próximo; ícone de UI, não render) · centro: render T02 na esfera · direita: estados e outros corpos'
    Add-Img $s (Join-Path $ref "ref03_${st}_x10.png") 16 84 400 400 'ref_03 · ícone (10×)' -nearest
    Add-Img $s (Join-Path $ref 'ref03_eyes_oval_x10.png') 16 490 400 400 'ref_03 · oval (calibração)' -nearest
    $c = C $st 'sphere'
    Add-Img $s (Img $st $c 'final' 'front') 424 84 620 620 'T02 · esfera · frente'
    $mc = $matrix | Where-Object { $_ -like "${st}__*" }
    Add-Img $s (Join-Path $P "expr\$($mc[0])_half_front.png") 1052 84 205 205 'meio-piscar'
    Add-Img $s (Join-Path $P "expr\$($mc[0])_closed_front.png") 1262 84 205 205 'fechado'
    Add-Img $s (Join-Path $P "expr\$($mc[0])_relaxed_front.png") 1472 84 205 205 'relaxado'
    $xx = 1052; $yy = 300
    foreach ($m in $mc[1..4]) { Add-Img $s (Join-Path $P "final\${m}_front.png") $xx $yy 205 205 (($m -split '__')[1] -replace '_smooth$', ''); $xx += 210; if ($xx -gt 1500) { $xx = 1052; $yy += 210 } }
    Add-Text $s "Medidas, interpretação e não-observáveis: docs/specifications/eyes/$st.md" 424 720 'S'
    Save-Sheet $s (Join-Path $O ("{0:00}_{1}_reference_comparison.png" -f $i, $tag))
    $i++
}

# 05 all bodies × 8 styles
$cw = 140; $s = New-Sheet (16 + 140 + 11 * $cw + 16) (90 + 8 * ($cw + 6) + 20) '05 · Matriz 11 corpos × 8 estilos (frente)' 'Oval = composição branca aprovada · Dot = render T01 (rosto inalterado) · demais = T02 · cores rotativas do catálogo'
$y = 90
foreach ($st in $all) {
    Add-Text $s $names[$st] 16 ($y + 56) 'S' 'White'
    $x = 156
    foreach ($b in $bodies) {
        $c = if ($st -eq 'eyes_oval') { OvalC $b } else { C $st $b }
        Add-Img $s (Img $st $c 'final' 'front') $x $y $cw $cw $(if ($st -eq 'eyes_oval') { $b } else { '' })
        $x += $cw
    }
    $y += $cw + 6
}
Save-Sheet $s (Join-Path $O '05_all_bodies_eye_matrix.png')

# 06 expressions + blink (matrix)
$states = @('half', 'closed', 'line', 'mid', 'relaxed')
$cw = 150; $s = New-Sheet (16 + 300 + 5 * $cw + 16) (90 + $exprset.Count * ($cw + 4) + 10) '06 · Expressões e piscar — conjunto representativo' 'meio-piscar · fechado · linha (início do relaxar) · meio do traço · relaxado — morphs reais, frente'
$y = 90
foreach ($c in $exprset) {
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 64) 'X' 'White'
    $x = 316
    foreach ($st in $states) { Add-Img $s (Join-Path $P "expr\${c}_${st}_front.png") $x $y $cw $cw $(if ($y -eq 90) { $st } else { '' }); $x += $cw }
    $y += $cw + 4
}
Save-Sheet $s (Join-Path $O '06_expression_and_blink_comparison.png')

# 07 two-tone correction before / after: negative control (same T02 face, T01 closed mapping) vs T02
$tt = @(@('control_t01closed__round__sphere_white', 'eyes_round__sphere_white_smooth'),
        @('control_t01closed__vertical_pupil__capsule_cyan', 'eyes_vertical_pupil__capsule_cyan_smooth'))
$s = New-Sheet 1700 (100 + 2 * $tt.Count * 250) '07 · Olho de 2 tons — antes (mapeamento T01) × depois (T02)' 'antes = controle negativo: mesma face T02 com o fechamento da T01 (esclera colapsada na linha) · depois = esclera atrás da linha + borda dividida + meio-piscar squash'
$y = 90
foreach ($pr in $tt) {
    foreach ($k in 0, 1) {
        $c = $pr[$k]; $tag = if ($k -eq 0) { 'ANTES' } else { 'DEPOIS' }
        Add-Text $s ("{0} · {1}" -f $tag, ($c -replace '_smooth$', '')) 16 ($y + 100) 'X' 'White'
        $x = 300
        foreach ($stt in 'half', 'closed', 'line') {
            foreach ($v in 'front', 'three_quarter') {
                Add-Img $s (Join-Path $P "expr\${c}_${stt}_$v.png") $x $y 230 230 ("{0} · {1}" -f $stt, $(if ($v -eq 'front') { 'frente' } else { '3/4' })); $x += 234
            }
        }
        $y += 250
    }
}
Save-Sheet $s (Join-Path $O '07_two_tone_correction_before_after.png')

# 08 light-body contrast: source (A) and runtime (B), with the boundary band
$cs = @('eyes_round__sphere_white_smooth', 'div_starry__heart_white_smooth', 'eyes_ringed__heart_white_smooth', 'eyes_round__capsule_blue_smooth')   # lean set
$s = New-Sheet 1700 (150 + 1 * 560) '08 · Contraste em corpos claros — faixa de borda da esclera' 'corpos brancos (luminância ≥ 0,8): faixa #D0D0CC substitui o anel externo da esclera · corpos coloridos: sem mudança (controle) · A = fonte, B = runtime'
Add-Img $s (Join-Path $P 'proto\contrast_strip_A.png') 16 84 1668 60 ''
$x = 16; $y = 150
foreach ($c in $cs) {
    Add-Img $s (Join-Path $P "contrast\${c}_A_front.png") $x $y 270 270 (($c -replace '_smooth$', '') + ' · A')
    Add-Img $s (Join-Path $P "contrast\${c}_B_front.png") $x ($y + 274) 270 270 'B'
    $x += 280; if ($x -gt 1500) { $x = 16; $y += 560 }
}
Save-Sheet $s (Join-Path $O '08_light_body_contrast_comparison.png')

# 09 targeted geometry validation (text + gaze corners of the priority cases)
$vs = J (Join-Path $P 'validation\validation_eye_styles.json')
$geo = J (Join-Path $P 'validation\geometry_targets.json')
$s = New-Sheet 1700 1500 '09 · Validação geométrica dirigida' 'flutuação fonte ≤ 1 mm · runtime ≤ 1,5 mm (provisório) · folga ≥ 0,6 mm · casos prioritários da T01'
$y = 84
if ($geo) {
    foreach ($r in $geo.rows) { Add-Text $s $r 16 $y 'X'; $y += 22 }
} else { Add-Text $s 'geometry_targets.json ausente' 16 $y 'X'; $y += 22 }
$y += 10
$pc = @('eyes_round__sphere_white_smooth', 'eyes_round__heart_coral_smooth', 'eyes_round__triangle_yellow_smooth', 'eyes_vertical_pupil__heart_pink_smooth')
foreach ($c in $pc) {
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 60) 'X' 'White'
    $x = 300
    foreach ($g in 'corner', 'cornerhalf') { Add-Img $s (Join-Path $P "gaze\${c}_${g}_front.png") $x $y 150 150 $g; $x += 154 }
    $y += 156
}
Save-Sheet $s (Join-Path $O '09_targeted_geometry_validation.png')

# 10 small sizes (representative + controls)
$list = Get-Content (Join-Path $root 'scripts\render\small_size_t02.txt') | Where-Object { $_ }
function MaskDir($c) { if ($c -eq 'avatar_sphere_white_smooth') { 'controls\sphere_none' } else { $c } }
$s = New-Sheet 1900 (90 + ($list.Count + 4) * 150 + 10) '10 · Tamanhos pequenos — AA 32 / 64 / 128 px (3/4), métrica v2 por máscara' 'controles (positivo + 3 negativos) + amostra representativa · beauty runtime em cima, máscara embaixo'
$y = 90
foreach ($ctl in 'none', 'missing', 'flicker', 'fragmented') {
    $js = J (Join-Path $P "small_size_mask\controls\sphere_$ctl\small_size_mask.json")
    $sz = if ($ctl -eq 'fragmented') { 128 } else { 64 }
    $exp = if ($ctl -eq 'none') { 'esperado PASS' } else { 'esperado FAIL' }
    Add-Text $s "controle $ctl" 16 ($y + 40) 'X' 'White'; Add-Text $s ("$sz px: " + (Verdict $js "three_quarter:${sz}:aa") + " ($exp)") 16 ($y + 66) 'X'
    Add-Img $s (Join-Path $P "small_size_mask\controls\sphere_$ctl\strip_three_quarter_${sz}_aa.png") 300 $y 1590 146 '' -nearest
    $y += 150
}
foreach ($c in $list) {
    if ($c -eq 'avatar_sphere_white_smooth') { continue }
    $jm = J (Join-Path $P ("small_size_mask\{0}\small_size_mask.json" -f (MaskDir $c)))
    $vv = (32, 64, 128 | ForEach-Object { "{0}:{1}" -f $_, (Verdict $jm "three_quarter:${_}:aa") }) -join ' '
    Add-Text $s ($c -replace '_smooth$', '') 16 ($y + 40) 'X' 'White'
    Add-Text $s $vv 16 ($y + 66) 'X'
    $x = 300
    foreach ($px in 32, 64, 128) { Add-Img $s (Join-Path $P ("small_size_mask\{0}\strip_three_quarter_${px}_aa.png" -f (MaskDir $c))) $x $y 530 146 "$px px" -nearest; $x += 534 }
    $y += 150
}
Save-Sheet $s (Join-Path $O '10_small_size_comparison.png')

# 11 diversity
$div = @('div_winged__frog_pink_fuzzy_hp', 'div_starry__heart_white_smooth', 'div_ringed__butterfly_teal_fuzzy',
    'div_half_lidded__bunny_lime_fuzzy_hp', 'div_starry__rosette_purple_fuzzy_relaxed', 'div_ringed__triangle_yellow_smooth_hp',
    'div_round__bunny_purple_fuzzy_hp', 'div_vertical_pupil__capsule_teal_fuzzy_hp', 'div_round__frog_lime_fuzzy_relaxed', 'div_vertical_pupil__diamond_magenta_fuzzy')
$s = New-Sheet 1700 1200 '11 · Diversidade modular — corpo × cor × material × acessório × estilo de olho' 'combinações genéricas do sistema (nenhuma identidade de personagem) · frente e 3/4'
$x = 16; $y = 84
foreach ($c in $div) {
    Add-Img $s (Join-Path $P "diversity\${c}_front.png") $x $y 330 270 ($c -replace '^div_', '')
    Add-Img $s (Join-Path $P "diversity\${c}_three_quarter.png") $x ($y + 274) 330 270 ''
    $x += 336
    if ($x -gt 1600) { $x = 16; $y += 556 }
}
Save-Sheet $s (Join-Path $O '11_modular_avatar_diversity.png')

# 12 compact mobile review (JPEG)
$s = New-Sheet 1600 2150 'DOTOPIA · Fase 4 · T02 — Coleção completa de olhos (8/8)' 'Winged · Starry · Ringed · Half-lidded + correção do 2 tons · aguardando aprovação do Breno'
Add-Img $s (Join-Path $ref1 'ref03_eyes_tab_row_x3.png') 16 80 1568 240 'referência (aba Eyes)'
$x = 16
foreach ($st in $all) {
    $c = if ($st -eq 'eyes_oval') { OvalC 'sphere' } else { C $st 'sphere' }
    Add-Img $s (Img $st $c 'final' 'front') $x 330 192 192 $names[$st]; $x += 197
}
$cw = 88; $y = 590
Add-Text $s 'Matriz 11 corpos × 8 estilos (frente)' 16 ($y - 28) 'S' 'White'
$x = 130; foreach ($st in $all) { Add-Text $s $names[$st] ($x + 2) $y 'X' 'White'; $x += $cw + 4 }
$y += 22
foreach ($b in $bodies) {
    Add-Text $s $b 16 ($y + 30) 'X' 'White'
    $x = 130
    foreach ($st in $all) {
        $c = if ($st -eq 'eyes_oval') { OvalC $b } else { C $st $b }
        Add-Img $s (Img $st $c 'final' 'front') $x $y $cw $cw ''; $x += $cw + 4
    }
    $y += $cw + 4
}
# right column: two-tone before/after + contrast
Add-Text $s '2 tons: antes (T01) × depois (T02), fechado 3/4' 900 562 'S' 'White'
$yy = 590
foreach ($c in 'eyes_round__sphere_white_smooth', 'eyes_vertical_pupil__sphere_coral_smooth') {
    Add-Img $s (Join-Path $P1 "expr\${c}_closed_three_quarter.png") 900 $yy 220 220 'T01'
    Add-Img $s (Join-Path $P "expr\${c}_closed_three_quarter.png") 1124 $yy 220 220 'T02'
    Add-Img $s (Join-Path $P "expr\${c}_half_front.png") 1348 $yy 220 220 'T02 meio-piscar'
    $yy += 226
}
Add-Text $s 'Contraste em corpo branco (fonte | runtime)' 900 ($yy + 6) 'S' 'White'; $yy += 34
Add-Img $s (Join-Path $P 'contrast\eyes_round__sphere_white_smooth_A_front.png') 900 $yy 220 220 'A'
Add-Img $s (Join-Path $P 'contrast\eyes_round__sphere_white_smooth_B_front.png') 1124 $yy 220 220 'B'
Add-Img $s (Join-Path $P 'contrast\eyes_round__capsule_blue_smooth_A_front.png') 1348 $yy 220 220 'controle colorido'
$y += 16
Add-Text $s 'Resumo' 16 $y 'S' 'White'; $y += 28
$sumf = Join-Path $P 'validation\compact_summary.txt'
if (Test-Path -LiteralPath $sumf) { foreach ($l in (Get-Content -LiteralPath $sumf -Encoding UTF8)) { Add-Text $s $l 16 $y 'X'; $y += 22 } }
Save-Sheet $s (Join-Path $O '12_compact_mobile_review.jpg') -jpeg

Write-Output 'SHEETS_00_12_DONE'
