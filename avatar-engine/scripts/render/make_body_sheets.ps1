# Phase 3 · T01 review sheets (System.Drawing). Inputs: previews/phase-03-bodies/**. Output: previews/phase-03-bodies/sheets/*.png
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$P = "$root\previews\phase-03-bodies"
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

function Sheet($name, $title, $rows, $cell, $note) {
  $cols = ($rows | ForEach-Object { $_.Count } | Measure-Object -Maximum).Maximum
  $top = 56; $lab = 28; $foot = 34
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
      if ($it.p -and (Test-Path $it.p)) {
        $img = [System.Drawing.Image]::FromFile($it.p)
        $s = [Math]::Min($cell / $img.Width, $cell / $img.Height)
        $w = $img.Width * $s; $h = $img.Height * $s
        $g.DrawImage($img, [float]($x + ($cell - $w) / 2), [float]($y + ($cell - $h) / 2), [float]$w, [float]$h)
        $img.Dispose()
      } elseif ($it.p) { $missing += $it.p }
      $g.DrawString($it.l, $fontL, $white, ($x + 6), ($y + $cell + 4))
    }
  }
  if ($note) { $g.DrawString($note, $fontS, $grey, 12, ($Hh - $foot + 8)) }
  $bmp.Save("$OutDir\$name.png"); $g.Dispose(); $bmp.Dispose()
  if ($missing.Count) { "MISSING in ${name}: $($missing -join ', ')" } else { "sheet $name ok" }
}
function I($p, $l) { @{ p = $p; l = $l } }

$BODIES = @("capsule", "rounded_triangle", "flower")
$LBL = @{ capsule = "cápsula"; rounded_triangle = "triângulo"; flower = "flor"; sphere = "esfera"; bunny = "bunny" }
$CW = @{ capsule = "avatar_capsule_white_smooth"; rounded_triangle = "avatar_triangle_white_smooth"; flower = "avatar_flower_white_smooth" }
$HP = @{ capsule = "avatar_capsule_teal_smooth_hp"; rounded_triangle = "avatar_triangle_coral_smooth_hp"; flower = "avatar_flower_purple_smooth_hp" }
$FZ = @{ capsule = "avatar_capsule_cyan_fuzzy"; rounded_triangle = "avatar_triangle_yellow_fuzzy"; flower = "avatar_flower_lime_fuzzy" }
$RX = @{ capsule = "avatar_capsule_magenta_fuzzy_relaxed"; rounded_triangle = "avatar_triangle_blue_fuzzy_relaxed"; flower = "avatar_flower_pink_fuzzy_relaxed" }
$REF = "$P\reference"

# 00 — collection contact sheet (5 bodies, white smooth, studio A)
$all = @("sphere", "bunny", "capsule", "rounded_triangle", "flower")
Sheet "00_body_collection_contact_sheet" "Coleção de corpos — 5 de 11 (branco, mat_smooth, estúdio A)" @(
  , @($all | ForEach-Object { I "$F\contact\$_\front.png" "$($LBL[$_]) · frente" })
  , @($all | ForEach-Object { I "$F\contact\$_\three_quarter.png" "$($LBL[$_]) · 3/4" })) 300 "Esfera e bunny: aprovados (Fase 1/2), inalterados (hash). Cápsula, triângulo e flor: Batch I, aguardando aprovação. Bunny = composição lime recolorida para branco."

# 01–03 — reference comparisons
$refs = @{
  capsule          = @((I "$REF\icon_capsule.png" "ref_02 ícone (Forma)"), (I $null "sem render 3D na referência"))
  rounded_triangle = @((I "$REF\icon_rounded_triangle.png" "ref_02 ícone (Forma)"), (I "$REF\gallery_rounded_triangle.png" "ref_01 preset (galeria)"))
  flower           = @((I "$REF\icon_flower.png" "ref_02 ícone (borda da tela)"), (I "$REF\gallery_flower.png" "ref_01 preset (galeria)"))
}
$n = 1
foreach ($k in $BODIES) {
  $row1 = @($refs[$k][0], $refs[$k][1], (I "$P\silhouette\${k}_overlay.png" "sobreposição: ref cinza · fonte verde · rt vermelho"))
  $row2 = @((I "$F\contact\$k\front.png" "fonte A · frente"), (I "$F\contact\$k\three_quarter.png" "fonte A · 3/4"), (I "$F\contact\$k\left.png" "fonte A · lateral"))
  Sheet ("0{0}_{1}_reference_comparison" -f $n, ($k -replace "rounded_", "")) "$($LBL[$k]) — comparação com a referência" @($row1, $row2) 380 "Silhueta frontal medida nas referências; profundidade, lateral e traseira são suposições documentadas na spec (docs/specifications/bodies/)."
  $n++
}

# 04 — multiview
Sheet "04_body_multiview" "Corpos novos — frente, lateral, traseira, 3/4 (estúdio A, sem acessórios)" @(
  $BODIES | ForEach-Object { $k = $_; , @(@("front", "left", "back", "three_quarter") | ForEach-Object { I "$F\contact\$k\$_.png" "$($LBL[$k]) · $_" }) }) 300 "Lateral = lado esquerdo do personagem."

# 05 — source vs runtime
Sheet "05_source_runtime_comparison" "Fonte (A, Cycles) × runtime (B, matcap) — mesma câmera" @(
  $BODIES | ForEach-Object { $k = $_; , @((I "$F\contact\$k\front.png" "$($LBL[$k]) A frente"), (I "$F\contact\$k\B_front.png" "B frente"),
      (I "$F\contact\$k\three_quarter.png" "A 3/4"), (I "$F\contact\$k\B_three_quarter.png" "B 3/4"), (I "$F\contact\$k\B_left.png" "B lateral")) }) 280 "IoU de silhueta fonte×runtime em validation/silhouette_metrics.json."

# 06 — topology
Sheet "06_topology_comparison" "Topologia — fonte (surface nets) × runtime (quadriflow)" @(
  $BODIES | ForEach-Object { $k = $_; , @((I "$F\topology\$k\A_wire_front.png" "$($LBL[$k]) fonte frente"), (I "$F\topology\$k\B_wire_front.png" "runtime frente"),
      (I "$F\topology\$k\A_wire_three_quarter.png" "fonte 3/4"), (I "$F\topology\$k\B_wire_three_quarter.png" "runtime 3/4")) }) 300 "Contagens no relatório (§5). Malhas fechadas, χ = 2."

# 07 — material variations
$rows7 = @()
foreach ($k in $BODIES) {
  $cs = @($CW[$k], $HP[$k], $FZ[$k], $RX[$k])
  $rows7 += , @($cs | ForEach-Object { I "$F\materials\$_\front.png" ("A " + ($_ -replace "avatar_", "")) })
  $rows7 += , @($cs | ForEach-Object { I "$F\materials\$_\B_front.png" ("B " + ($_ -replace "avatar_", "")) })
}
Sheet "07_material_variations" "Variações de material e cor — 4 composições por corpo, fonte (A) e runtime (B)" $rows7 260 "Mesmas definições compartilhadas (mat_smooth, mat_fuzzy); fuzzy A com fibras promocionais; nenhum ajuste por corpo."

# 08 — modular composition
$cols8 = @("color_coral", "color_blue", "color_lime", "color_purple", "color_yellow")
Sheet "08_modular_composition" "Composição modular — mesmo corpo/rosto, 5 cores do catálogo (runtime B)" @(
  $BODIES | ForEach-Object { $k = $_; , @($cols8 | ForEach-Object { I "$F\modular\$k\B_${_}_front.png" "$($LBL[$k]) $($_ -replace 'color_','')" }) }) 240 "Cor trocada sem reconstruir malhas; hashes de malha idênticos entre composições (validation_avatar.json)."

# 09 — attachment validation
Sheet "09_attachment_validation" "acc_headphones por corpo — gerado por contrato (shape_fit), gate de clearance" @(
  $BODIES | ForEach-Object { $k = $_; , @((I "$F\attach\$k\front.png" "$($LBL[$k]) A frente"), (I "$F\attach\$k\left.png" "A lateral"),
      (I "$F\attach\$k\back.png" "A traseira"), (I "$F\attach\$k\three_quarter.png" "A 3/4"), (I "$F\attach\$k\B_three_quarter.png" "B 3/4")) }) 260 "Almofadas a 2 mm do corpo; triângulo: copos inclinados pela lateral (cup_tilt_deg)."

# 10 — facial animation
$FR = "$P\face_regression"
$frames = @(105, 109, 113, 119, 126)
$rows10 = @()
foreach ($k in $BODIES) {
  $c = $RX[$k]
  $rows10 += , (@($frames | ForEach-Object { I "$FR\${c}_B\three_quarter_$('{0:D4}' -f $_).png" "$($LBL[$k]) 3/4 f$_" }) +
    @((I "$F\gaze\$k\B_gaze_ul_front.png" "olhar ↖ (limite)"), (I "$F\gaze\$k\B_gaze_dr_front.png" "olhar ↘ (limite)")))
  $rows10 += , (@($frames | ForEach-Object { I "$FR\${c}_B\grazing_$('{0:D4}' -f $_).png" "$($LBL[$k]) rasante f$_" }) +
    @((I "$F\gaze\$k\B_gaze_ul_three_quarter.png" "olhar ↖ 3/4"), (I "$F\gaze\$k\B_gaze_dr_three_quarter.png" "olhar ↘ 3/4")))
}
Sheet "10_facial_animation_comparison" "Rosto — relax_in quadro a quadro (runtime B) e olhar por deslizamento nos limites de cada corpo" $rows10 210 "Limites: cápsula/triângulo ±4°/±3°, flor ±6°/±4° (esfera/bunny ±12°/±8°). Acessórios ocultos no teste facial."
