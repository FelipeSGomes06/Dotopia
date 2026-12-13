# Phase 3 · T03 review sheets (System.Drawing). Reads T03 outputs (previews/phase-03-task-03) and, read-only, sealed
# renders of earlier tasks that did not change (triangle: T02). Output: previews/phase-03-task-03/sheets/
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$P = "$root\previews\phase-03-task-03"
$T1 = "$root\previews\phase-03-bodies"
$T2 = "$root\previews\phase-03-task-02"
$F = "$P\final"
$OutDir = "$P\sheets"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$BG = [System.Drawing.Color]::FromArgb(255, 30, 30, 46)
$fontT = New-Object System.Drawing.Font("Segoe UI Semibold", 20)
$fontL = New-Object System.Drawing.Font("Segoe UI", 12)
$fontS = New-Object System.Drawing.Font("Segoe UI", 11)
$white = [System.Drawing.Brushes]::White
$grey = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 170, 170, 190))
$cellBg = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 44, 44, 62))

function Draw-Fit($g, $path, $x, $y, $w, $h) {
  $img = [System.Drawing.Image]::FromFile($path)
  $s = [Math]::Min($w / $img.Width, $h / $img.Height)
  $dw = $img.Width * $s; $dh = $img.Height * $s
  $g.DrawImage($img, [float]($x + ($w - $dw) / 2), [float]($y + ($h - $dh) / 2), [float]$dw, [float]$dh)
  $img.Dispose()
}

function Sheet($name, $title, $rows, $cell, $note, $fontLab) {
  if (-not $fontLab) { $fontLab = $fontL }
  $cols = ($rows | ForEach-Object { $_.Count } | Measure-Object -Maximum).Maximum
  $top = 56; $lab = [int]($fontLab.Size * 2.3); $foot = 34
  $W = [Math]::Max($cols * $cell, 900); $Hh = $top + $rows.Count * ($cell + $lab) + $foot
  $bmp = New-Object System.Drawing.Bitmap ([int]$W), ([int]$Hh)
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear($BG); $g.InterpolationMode = 'HighQualityBicubic'
  $g.TextRenderingHint = 'AntiAlias'
  $g.DrawString($title, $fontT, $white, 12, 12)
  $missing = @()
  for ($r = 0; $r -lt $rows.Count; $r++) {
    for ($c = 0; $c -lt $rows[$r].Count; $c++) {
      $it = $rows[$r][$c]; $x = $c * $cell; $y = $top + $r * ($cell + $lab)
      $g.FillRectangle($cellBg, ($x + 2), ($y + 2), ($cell - 4), ($cell - 4))
      if ($it.p -and (Test-Path $it.p)) { Draw-Fit $g $it.p $x $y $cell $cell }
      elseif ($it.p) { $missing += $it.p }
      $g.DrawString($it.l, $fontLab, $white, ($x + 6), ($y + $cell + 4))
    }
  }
  if ($note) { $g.DrawString($note, $fontS, $grey, 12, ($Hh - $foot + 8)) }
  $bmp.Save("$OutDir\$name.png"); $g.Dispose(); $bmp.Dispose()
  if ($missing.Count) { "MISSING in ${name}: $($missing -join ', ')" } else { "sheet $name ok" }
}

# vertical stack of wide images (strips / montages), each with a label line above
function Stack($name, $title, $items, $width, $note) {
  $top = 56; $lab = 26; $foot = 34; $hs = @()
  foreach ($it in $items) {
    if (Test-Path $it.p) { $img = [System.Drawing.Image]::FromFile($it.p); $hs += [int]($img.Height * $width / $img.Width); $img.Dispose() } else { $hs += 40 }
  }
  $Hh = $top + ($hs | Measure-Object -Sum).Sum + $items.Count * $lab + $foot
  $bmp = New-Object System.Drawing.Bitmap ([int]$width), ([int]$Hh)
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear($BG); $g.InterpolationMode = 'NearestNeighbor'
  $g.TextRenderingHint = 'AntiAlias'
  $g.DrawString($title, $fontT, $white, 12, 12)
  $y = $top; $missing = @()
  for ($i = 0; $i -lt $items.Count; $i++) {
    $g.DrawString($items[$i].l, $fontL, $white, 8, $y + 2); $y += $lab
    if (Test-Path $items[$i].p) { Draw-Fit $g $items[$i].p 0 $y $width $hs[$i] } else { $missing += $items[$i].p }
    $y += $hs[$i]
  }
  if ($note) { $g.DrawString($note, $fontS, $grey, 12, ($Hh - $foot + 8)) }
  $bmp.Save("$OutDir\$name.png"); $g.Dispose(); $bmp.Dispose()
  if ($missing.Count) { "MISSING in ${name}: $($missing -join ', ')" } else { "sheet $name ok" }
}

# heat map of the gaze float (mm) over yaw x pitch, from the dense validation JSON
function Heat($json, $mesh, $kind, $out, $title, $body) {
  # values via the system Python (PS 5.1 ConvertFrom-Json mangles nested arrays): one line per row of yaw
  $py = "import json,sys;D=json.load(open(sys.argv[1]));d=D[[k for k in D if k.startswith(sys.argv[4]+'@')][0]][sys.argv[2]]['float_map_m'];" +
        "print(abs(d['yaw_deg'][0]),abs(d['pitch_deg'][0]));[print(' '.join('%.6f'%x for x in r)) for r in d[sys.argv[3]]]"
  $lines = & C:/Python314/python.exe -c $py $json $mesh $kind $body
  $lim = $lines[0].Split(" ")
  $grid = @($lines[1..($lines.Count - 1)] | ForEach-Object { , ([double[]]($_.Split(" "))) })
  $nx = $grid.Count; $ny = $grid[0].Count; $c = 18; $ox = 60; $oy = 40
  $bmp = New-Object System.Drawing.Bitmap ([int]($ox + $nx * $c + 20)), ([int]($oy + $ny * $c + 50))
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear($BG); $g.TextRenderingHint = 'AntiAlias'
  $g.DrawString($title, $fontL, $white, 6, 6)
  $mx = 0.0
  for ($i = 0; $i -lt $nx; $i++) { for ($j = 0; $j -lt $ny; $j++) {
    $v = [double]$grid[$i][$j] * 1000.0; if ($v -gt $mx) { $mx = $v }
    # piecewise scale: 0 mm dark blue · 0.5 teal · 1.0 yellow (target) · 1.5 orange · >= 2.5 red
    $stops = @(@(0.0, 30, 50, 140), @(0.5, 40, 160, 160), @(1.0, 240, 220, 40), @(1.5, 245, 140, 30), @(2.5, 220, 30, 30))
    $vv = [Math]::Max(0.0, [Math]::Min(2.5, [double]$v)); $k = 0
    while ($k -lt 3 -and $vv -gt $stops[$k + 1][0]) { $k++ }
    $a0 = $stops[$k]; $a1 = $stops[$k + 1]; $u = ($vv - $a0[0]) / ($a1[0] - $a0[0])
    $col = [System.Drawing.Color]::FromArgb(255, [int]($a0[1] + ($a1[1] - $a0[1]) * $u), [int]($a0[2] + ($a1[2] - $a0[2]) * $u), [int]($a0[3] + ($a1[3] - $a0[3]) * $u))
    $b = New-Object System.Drawing.SolidBrush $col
    $g.FillRectangle($b, $ox + $i * $c, $oy + ($ny - 1 - $j) * $c, $c - 1, $c - 1); $b.Dispose()
  } }
  $g.DrawString("yaw ±$($lim[0])°  ·  pitch ±$($lim[1])°  ·  máx $([Math]::Round($mx, 2)) mm", $fontS, $grey, 6, $oy + $ny * $c + 8)
  $bmp.Save($out); $g.Dispose(); $bmp.Dispose()
}
function I($p, $l) { @{ p = $p; l = $l } }


$LBL = @{ sphere = "esfera"; bunny = "bunny"; capsule = "cápsula"; rounded_triangle = "triângulo"; flower = "flor"; frog = "sapo"; heart = "coração"; butterfly = "borboleta" }
$NEWB = @("frog", "heart", "butterfly")
$WH = @{ frog = "avatar_frog_white_smooth"; heart = "avatar_heart_white_smooth"; butterfly = "avatar_butterfly_white_smooth" }
$HP = @{ frog = "avatar_frog_lime_smooth_hp"; heart = "avatar_heart_pink_smooth_hp"; butterfly = "avatar_butterfly_blue_smooth_hp" }
$FZ = @{ frog = "avatar_frog_teal_fuzzy"; heart = "avatar_heart_magenta_fuzzy"; butterfly = "avatar_butterfly_purple_fuzzy" }
$RX = @{ frog = "avatar_frog_yellow_fuzzy_relaxed"; heart = "avatar_heart_coral_fuzzy_relaxed"; butterfly = "avatar_butterfly_cyan_fuzzy_relaxed" }
function Contact($k, $v) { if ($k -eq "rounded_triangle") { "$T2\final\contact\$k\$v.png" } else { "$F\contact\$k\$v.png" } }
$SI = "$P\surface_inspection"; $REF = "$P\reference"; $SIL = "$P\silhouette"

# 00 — collection: 8 bodies, white smooth, front + 3/4 (two rows of 4 per view for phone readability)
$all = @("sphere", "bunny", "capsule", "rounded_triangle", "flower", "frog", "heart", "butterfly")
Sheet "00_body_collection_contact_sheet" "Coleção de corpos — 8 de 11 (branco, mat_smooth, estúdio A) · T03" @(
  , @($all[0..3] | ForEach-Object { I (Contact $_ "front") "$($LBL[$_]) · frente" })
  , @($all[0..3] | ForEach-Object { I (Contact $_ "three_quarter") "$($LBL[$_]) · 3/4" })
  , @($all[4..7] | ForEach-Object { I (Contact $_ "front") "$($LBL[$_]) · frente" })
  , @($all[4..7] | ForEach-Object { I (Contact $_ "three_quarter") "$($LBL[$_]) · 3/4" })) 330 "Novos na T03: sapo, coração, borboleta. Esfera, bunny, cápsula, flor: re-renderizados (rostos ajustados na T03). Triângulo: render da T02 (inalterado)."

# 01-03 — reference comparisons (original crops, overlay, source renders, runtime)
$n = 1
foreach ($k in $NEWB) {
  $C = "$F\contact\$k"
  $refRow = @((I "$REF\icon_$k.png" "ref_02 ícone (Forma)"))
  if (Test-Path "$REF\gallery_$k.png") { $refRow += (I "$REF\gallery_$k.png" "ref_01 preset (galeria)") }
  $refRow += (I "$SIL\${k}_overlay.png" "sobreposição: ref cinza · fonte verde · runtime vermelho")
  $refRow += (I "$C\front.png" "T03 frente (estúdio A)")
  Sheet ("{0:D2}_{1}_reference_comparison" -f $n, $k) "$($LBL[$k]) — referências originais × modelo (T03)" @(
    $refRow,
    @((I "$C\three_quarter.png" "3/4"), (I "$C\left.png" "lateral"), (I "$C\back.png" "costas"), (I "$C\B_front.png" "runtime (B) frente"))
  ) 330 "Ref = capturas originais ampliadas sem retoque. Vista lateral/costas: sem referência (interpretação; ver spec)."
  $n++
}

# 04 — multiview of the three new bodies
$rows = @()
foreach ($k in $NEWB) { $C = "$F\contact\$k"; $rows += , @((I "$C\front.png" "$($LBL[$k]) frente"), (I "$C\three_quarter.png" "3/4"), (I "$C\left.png" "lateral"), (I "$C\back.png" "costas"), (I "$SI\${k}_source_zebra_top.png" "topo (zebra)")) }
Sheet "04_body_multiview" "Corpos novos — várias vistas (branco, estúdio A; topo = inspeção zebra)" $rows 300 ""

# 05 — source vs runtime
$rows = @()
foreach ($k in $NEWB) { $C = "$F\contact\$k"; $rows += , @((I "$C\front.png" "$($LBL[$k]) fonte A"), (I "$C\B_front.png" "runtime B"), (I "$C\three_quarter.png" "fonte 3/4"), (I "$C\B_three_quarter.png" "runtime 3/4"), (I "$SIL\${k}_overlay.png" "silhuetas fonte × runtime × ref")) }
Sheet "05_source_runtime_comparison" "Fonte (A, estúdio) × runtime (B, low-poly + matcap)" $rows 300 "IoU frontal fonte×runtime e fonte×referência: ver validation/silhouette_metrics.json e relatório §7."

# 06 — topology and surface inspection
$rows = @()
foreach ($k in $NEWB) {
  $T = "$F\topology\$k"
  $rows += , @((I "$T\A_wire_front.png" "$($LBL[$k]) fonte wire"), (I "$T\B_wire_front.png" "runtime wire"), (I "$SI\${k}_source_zebra_front.png" "zebra frente"), (I "$SI\${k}_source_zebra_three_quarter.png" "zebra 3/4"), (I "$SI\${k}_source_rake_grazing.png" "luz rasante"), (I "$SI\${k}_runtime_zebra_three_quarter.png" "runtime zebra 3/4"))
}
Sheet "06_topology_and_surface_inspection" "Topologia e superfície — wireframe, zebra (reflexo) e luz rasante" $rows 280 "Zebra: vincos aparecem como quebras/cantos nas faixas. Runtime: facetas no reflexo espelhado são esperadas (low-poly)."

# 07 — materials
$rows = @()
foreach ($k in $NEWB) {
  $r = @()
  foreach ($c in @($WH[$k], $HP[$k], $FZ[$k], $RX[$k])) { $r += (I "$F\materials\$c\three_quarter.png" ($c -replace "avatar_", "")) }
  foreach ($c in @($FZ[$k], $RX[$k])) { $r += (I "$F\materials\$c\B_three_quarter.png" ("B " + ($c -replace "avatar_", ""))) }
  $rows += , $r
}
Sheet "07_material_variations" "Materiais — smooth e fuzzy provisório (estúdio A; B = runtime)" $rows 280 "Paleta do catálogo inalterada; fuzzy = material provisório (não refinado nesta tarefa)."

# 08 — modular composition
$rows = @()
foreach ($k in $NEWB) {
  $M = "$F\modular\$k"
  $rows += , @((I "$M\B_color_coral_front.png" "$($LBL[$k]) coral"), (I "$M\B_color_blue_front.png" "azul"), (I "$M\B_color_lime_front.png" "lima"), (I "$M\B_color_purple_front.png" "roxo"), (I "$M\B_color_yellow_front.png" "amarelo"), (I "$F\materials\$($RX[$k])\front.png" "relaxed"))
}
Sheet "08_modular_composition" "Composição modular — mesmo corpo/rosto/material, cores do catálogo (runtime B) + expressão" $rows 260 ""

# 09 — attachments (headphones)
$rows = @()
foreach ($k in $NEWB) { $A = "$F\attach\$k"; $rows += , @((I "$A\front.png" "$($LBL[$k]) frente"), (I "$A\left.png" "lateral"), (I "$A\back.png" "costas"), (I "$A\three_quarter.png" "3/4"), (I "$A\B_three_quarter.png" "runtime 3/4")) }
Sheet "09_attachment_validation" "Encaixe — fones (ajuste genérico por contrato; sem lógica por personagem)" $rows 300 "Clearance verificado no gate de composição e no validate_avatar (fonte e runtime)."

# 10 — facial animation: new bodies' gaze + changes on existing bodies
$DJ = "$P\gaze\dense_t03.json"
foreach ($k in $NEWB) {
  if (Test-Path $DJ) { Heat $DJ "eyes_oval_left_rt" "with_correctives" "$OutDir\_heat_${k}_rt.png" "$($LBL[$k]) · olho runtime" $k }
}
$rows = @()
foreach ($k in $NEWB) {
  $G = "$F\gaze\$k"
  $rows += , @((I "$G\B_rest_three_quarter.png" "$($LBL[$k]) repouso"), (I "$G\B_gaze_ul_three_quarter.png" "cima-esq."), (I "$G\B_gaze_dr_three_quarter.png" "baixo-dir."), (I "$G\B_gaze_l_front.png" "esquerda (frente)"), (I "$G\B_rigid_ul_three_quarter.png" "cima-esq. SEM corretivos"), (I "$OutDir\_heat_${k}_rt.png" "flutuação runtime"))
}
$FR2 = "$T2\face_regression"; $FR3 = "$P\face_regression"
$rows += , @((I "$T1\final\gaze\capsule\B_gaze_ul_three_quarter.png" "cápsula T01 (±4°/±3°)"), (I "$F\gaze\capsule\B_gaze_ul_three_quarter.png" "cápsula T03 (corretivos)"), (I "$T1\final\gaze\flower\B_gaze_ul_three_quarter.png" "flor T01 (±6°/±4°)"), (I "$F\gaze\flower\B_gaze_ul_three_quarter.png" "flor T03 (corretivos)"), (I "$FR2\avatar_sphere_white_smooth_B\three_quarter_0113.png" "esfera q113 T02"), (I "$FR3\avatar_sphere_white_smooth_B\three_quarter_0113.png" "esfera q113 T03"))
Sheet "10_facial_animation_comparison" "Animação facial — olhar dos corpos novos e mudanças nos rostos existentes" $rows 260 "Olhar fora do limite é limitado à tabela do corpo. Mapa: azul 0 · amarelo 1 mm · laranja 1,5 mm (teto provisório runtime) · vermelho ≥ 2,5 mm."

# 11 — compact mobile sheet (JPEG, large labels)
$big = New-Object System.Drawing.Font("Segoe UI Semibold", 22)
$rowsM = @(
  , @($all[0..3] | ForEach-Object { I (Contact $_ "three_quarter") "$($LBL[$_])" })
  , @($all[4..7] | ForEach-Object { I (Contact $_ "three_quarter") "$($LBL[$_])" })
  , @((I "$REF\gallery_frog.png" "ref sapo"), (I "$F\contact\frog\front.png" "sapo T03"), (I "$REF\gallery_heart.png" "ref coração"), (I "$F\contact\heart\front.png" "coração T03"))
  , @((I "$REF\icon_butterfly.png" "ref borboleta"), (I "$F\contact\butterfly\front.png" "borboleta T03"), (I "$F\contact\frog\left.png" "sapo lateral"), (I "$F\contact\heart\left.png" "coração lateral"))
  , @((I "$F\attach\frog\three_quarter.png" "sapo fones"), (I "$F\attach\heart\three_quarter.png" "coração fones"), (I "$F\attach\butterfly\three_quarter.png" "borboleta fones"), (I "$F\materials\$($RX['butterfly'])\three_quarter.png" "relaxed fuzzy"))
)
Sheet "_compact_tmp" "DOTOPIA · Fase 3 · T03 — revisão rápida" $rowsM 320 "Linhas 1–2: coleção (8) · 3–4: referências e vistas · 5: fones e expressão." $big
$img = [System.Drawing.Image]::FromFile("$OutDir\_compact_tmp.png")
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), ([long]85)
$img.Save("$OutDir\11_compact_mobile_review.jpg", $enc, $ep); $img.Dispose()
Remove-Item "$OutDir\_compact_tmp.png"
"sheet 11_compact_mobile_review.jpg ok"
