# Phase 3 · T02 review sheets (System.Drawing). Reads T02 outputs (previews/phase-03-task-02) and, read-only, the
# sealed T01 renders that did not change (previews/phase-03-bodies). Output: previews/phase-03-task-02/sheets/
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$P = "$root\previews\phase-03-task-02"
$T1 = "$root\previews\phase-03-bodies"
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
function Heat($json, $mesh, $kind, $out, $title) {
  # values via the system Python (PS 5.1 ConvertFrom-Json mangles nested arrays): one line per row of yaw
  $py = "import json,sys;d=json.load(open(sys.argv[1]))['rounded_triangle@avatar_triangle_white_smooth'][sys.argv[2]]['float_map_m'];" +
        "print(abs(d['yaw_deg'][0]),abs(d['pitch_deg'][0]));[print(' '.join('%.6f'%x for x in r)) for r in d[sys.argv[3]]]"
  $lines = & C:/Python314/python.exe -c $py $json $mesh $kind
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

$LBL = @{ capsule = "cápsula"; rounded_triangle = "triângulo"; flower = "flor"; sphere = "esfera"; bunny = "bunny" }
function Contact($k, $v) { if ($k -eq "rounded_triangle") { "$F\contact\$k\$v.png" } else { "$T1\final\contact\$k\$v.png" } }

# 00 — collection contact sheet
$all = @("sphere", "bunny", "capsule", "rounded_triangle", "flower")
Sheet "00_body_collection_contact_sheet" "Coleção de corpos — 5 de 11 (branco, mat_smooth, estúdio A) · T02" @(
  , @($all | ForEach-Object { I (Contact $_ "front") "$($LBL[$_]) · frente" })
  , @($all | ForEach-Object { I (Contact $_ "three_quarter") "$($LBL[$_]) · 3/4" })) 300 "Triângulo: novo render (corpo suavizado na T02). Esfera, bunny, cápsula e flor: renders da T01 reutilizados (vista neutra inalterada)."

# 01 — triangle: reference + surface before/after
$SI0 = "$P\surface_inspection"; $SI1 = "$P\surface_inspection_after"
Sheet "01_triangle_reference_and_surface" "Triângulo — referência e superfície: T01 × T02 (corpo suavizado)" @(
  @((I "$T1\reference\icon_rounded_triangle.png" "ref_02 ícone"), (I "$T1\reference\gallery_rounded_triangle.png" "ref_01 galeria"), (I "$T1\final\contact\rounded_triangle\front.png" "T01 frente"), (I "$F\contact\rounded_triangle\front.png" "T02 frente"), (I "$P\silhouette\rounded_triangle_overlay.png" "T02 sobreposição ref")),
  @((I "$SI0\rounded_triangle_source_zebra_front.png" "T01 zebra frente"), (I "$SI0\rounded_triangle_source_zebra_three_quarter.png" "T01 zebra 3/4"), (I "$SI0\rounded_triangle_source_rake_front.png" "T01 luz rasante"), (I "$SI0\rounded_triangle_source_rake_three_quarter.png" "T01 rasante 3/4"), (I "$SI0\rounded_triangle_runtime_rake_front.png" "T01 runtime rasante")),
  @((I "$SI1\rounded_triangle_source_zebra_front.png" "T02 zebra frente"), (I "$SI1\rounded_triangle_source_zebra_three_quarter.png" "T02 zebra 3/4"), (I "$SI1\rounded_triangle_source_rake_front.png" "T02 luz rasante"), (I "$SI1\rounded_triangle_source_rake_three_quarter.png" "T02 rasante 3/4"), (I "$SI1\rounded_triangle_runtime_rake_front.png" "T02 runtime rasante"))
) 300 "T01: ondulações nas faixas zebra e na luz rasante (série de Fourier com lados côncavos). T02: contorno convexo suave, desvio máx. 2,3 mm da T01."

# 02 — corrective gaze comparison (renders + heat maps of the measured float)
$DJ = "$P\gaze_corrective\dense_t02.json"
if (Test-Path $DJ) {
  Heat $DJ "eyes_oval_left_rt" "rigid_only" "$OutDir\_heat_rt_rigid.png" "olho runtime · SEM corretivos"
  Heat $DJ "eyes_oval_left_rt" "with_correctives" "$OutDir\_heat_rt_corr.png" "olho runtime · COM corretivos"
  Heat $DJ "eyes_oval_left" "rigid_only" "$OutDir\_heat_src_rigid.png" "olho fonte · SEM corretivos"
  Heat $DJ "eyes_oval_left" "with_correctives" "$OutDir\_heat_src_corr.png" "olho fonte · COM corretivos"
}
$GZ = "$F\gaze\rounded_triangle"
Sheet "02_corrective_gaze_comparison" "Olhar do triângulo (±8° / ±6°): sem × com morphs corretivos" @(
  @((I "$GZ\B_rigid_ul_three_quarter.png" "sem · cima-esq."), (I "$GZ\B_rigid_dr_three_quarter.png" "sem · baixo-dir."), (I "$GZ\B_rigid_l_three_quarter.png" "sem · esquerda"), (I "$GZ\B_rigid_u_three_quarter.png" "sem · cima")),
  @((I "$GZ\B_gaze_ul_three_quarter.png" "com · cima-esq."), (I "$GZ\B_gaze_dr_three_quarter.png" "com · baixo-dir."), (I "$GZ\B_gaze_l_three_quarter.png" "com · esquerda"), (I "$GZ\B_gaze_u_three_quarter.png" "com · cima")),
  @((I "$OutDir\_heat_src_rigid.png" "fonte sem"), (I "$OutDir\_heat_src_corr.png" "fonte com"), (I "$OutDir\_heat_rt_rigid.png" "runtime sem"), (I "$OutDir\_heat_rt_corr.png" "runtime com"))
) 340 "Mapas: flutuação máxima acima do lift nominal (olho esquerdo, olho aberto), por direção do olhar. Escala: azul 0 · verde-água 0,5 · amarelo 1 mm (alvo) · laranja 1,5 · vermelho ≥ 2,5 mm."

# 03 — flower relaxed transition, 3/4 view, 512 px (frames 108-118): T01 vs T02 tip
$D0 = "$P\flower_diag\s8_seed0"; $D1 = "$P\flower_diag\tip_s8_seed0"
$fr = 109..117
Sheet "03_flower_transition_comparison" "Flor — transição relaxed (vista 3/4, 512 px, quadros 109–117): T01 × T02" @(
  , @($fr | ForEach-Object { I ("$D0\three_quarter_{0:D4}.png" -f $_) "T01 · $_" })
  , @($fr | ForEach-Object { I ("$D1\three_quarter_{0:D4}.png" -f $_) "T02 · $_" })
  , @((I "$P\flower_f113_zoom_t01.png" "T01 q113 (zoom)"), (I "$P\flower_f113_zoom_t02.png" "T02 q113 (zoom)"))
) 240 "T01: ponta da linha fechada com 1–2 px, partida pelo ruído (8 amostras, seed 0). T02: ponta arredondada, espessura mínima 0,8 mm; passa em 6 seeds."

# 04 — small sizes (anti-aliased vs point-sampled), 3/4 view
$SS = "$P\small_size"
Stack "04_small_size_validation" "Rosto em tamanhos pequenos (altura do corpo em px) — vista 3/4, quadros 38–293 (1 a cada 3)" @(
  (I "$SS\avatar_flower_white_smooth\strip_three_quarter_32_aa.png" "flor · 32 px · com AA"),
  (I "$SS\avatar_flower_white_smooth\strip_three_quarter_32_hard.png" "flor · 32 px · sem AA (1 amostra)"),
  (I "$SS\avatar_flower_white_smooth\strip_three_quarter_64_aa.png" "flor · 64 px · com AA"),
  (I "$SS\avatar_flower_white_smooth\strip_three_quarter_128_aa.png" "flor · 128 px · com AA"),
  (I "$SS\avatar_triangle_white_smooth\strip_three_quarter_32_aa.png" "triângulo · 32 px · com AA"),
  (I "$SS\avatar_capsule_white_smooth\strip_three_quarter_32_aa.png" "cápsula · 32 px · com AA"),
  (I "$SS\avatar_sphere_white_smooth\strip_three_quarter_32_aa.png" "esfera (aprovada) · 32 px · com AA"),
  (I "$SS\avatar_sphere_white_smooth\strip_three_quarter_32_hard.png" "esfera (aprovada) · 32 px · sem AA")
) 1800 "Ampliação sem suavização (cada pixel real vira um bloco). Critério: rosto visível, sem cintilação, olhos separados."

# 05 — surface inspection, all new bodies (zebra + raking light, source and runtime)
Stack "05_surface_inspection" "Inspeção de superfície — zebra (reflexo) e luz rasante · fonte e runtime" @(
  (I "$SI1\montage_rounded_triangle.png" "triângulo (T02) · linhas: zebra fonte, zebra runtime, rasante fonte, rasante runtime · colunas: frente, 3/4, lateral, topo, rasante"),
  (I "$SI1\montage_flower.png" "flor (inalterada)"),
  (I "$SI1\montage_capsule.png" "cápsula (inalterada)"),
  (I "$SI1\montage_sphere.png" "esfera (aprovada, inalterada)")
) 1100 "Zebra: dobras aparecem como quebras das faixas. Runtime low-poly mostra facetas no reflexo espelhado (esperado); no jogo o sombreamento é difuso."

# compact mobile sheet (JPEG, large labels)
$big = New-Object System.Drawing.Font("Segoe UI Semibold", 22)
$rowsM = @(
  , @($all | ForEach-Object { I (Contact $_ "three_quarter") "$($LBL[$_])" })
  , @((I "$T1\reference\gallery_rounded_triangle.png" "ref triângulo"), (I "$F\contact\rounded_triangle\front.png" "triângulo T02"), (I "$T1\reference\gallery_flower.png" "ref flor"), (I "$T1\final\contact\flower\front.png" "flor"), (I "$T1\reference\icon_capsule.png" "ref cápsula"))
  , @((I "$SI0\rounded_triangle_source_rake_front.png" "tri T01 ondas"), (I "$SI1\rounded_triangle_source_rake_front.png" "tri T02 suave"), (I "$GZ\B_rigid_ul_three_quarter.png" "olhar sem corr."), (I "$GZ\B_gaze_ul_three_quarter.png" "olhar com corr."), (I "$OutDir\_heat_rt_corr.png" "flutuação rt"))
  , @((I "$P\flower_f113_zoom_t01.png" "flor q113 T01"), (I "$P\flower_f113_zoom_t02.png" "flor q113 T02"), (I ("$D1\three_quarter_{0:D4}.png" -f 111) "T02 q111"), (I ("$D1\three_quarter_{0:D4}.png" -f 115) "T02 q115"), (I "$SS\avatar_flower_white_smooth\three_quarter_32_aa_0113.png" "32 px q113"))
)
Sheet "_compact_tmp" "DOTOPIA · Fase 3 · T02 — revisão rápida" $rowsM 320 "Linha 1: coleção · 2: referências · 3: superfície e olhar · 4: transição da flor e 32 px." $big
$img = [System.Drawing.Image]::FromFile("$OutDir\_compact_tmp.png")
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), ([long]85)
$img.Save("$OutDir\10_compact_mobile_review.jpg", $enc, $ep); $img.Dispose()
Remove-Item "$OutDir\_compact_tmp.png"
"sheet 10_compact_mobile_review.jpg ok"
