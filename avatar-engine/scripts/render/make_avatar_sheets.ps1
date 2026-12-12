# Phase 2 · T02 review sheets (System.Drawing). Inputs: previews/phase-02-avatar-system/**. Output: .../sheets/*.png
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$P = "$root\previews\phase-02-avatar-system"
$OutDir = "$P\sheets"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$BG = [System.Drawing.Color]::FromArgb(255, 30, 30, 46)
$fontT = New-Object System.Drawing.Font("Segoe UI Semibold", 20)
$fontL = New-Object System.Drawing.Font("Segoe UI", 12)
$fontS = New-Object System.Drawing.Font("Segoe UI", 11)
$white = [System.Drawing.Brushes]::White
$grey = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 170, 170, 190))

function Sheet($name, $title, $rows, $cell, $note) {
  # $rows: array of arrays of @{p=path; l=label}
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

$cols6 = @("white", "pink", "coral", "blue", "purple", "lime")
function Row($dir, $prefix, $tag) { , @($cols6 | ForEach-Object { @{ p = "$P\material\$dir\${prefix}_color_${_}_front.png"; l = "$tag $_" } }) }

# 1. shared material comparison (same camera / light; only the material changes)
Sheet "01_material_shared_comparison" "mat_fuzzy compartilhado vs mat_smooth — mesma câmera/luz, 6 cores do catálogo" @(
  (Row "smooth_ref" "A_bunny" "smooth A"), (Row "final" "A_bunny" "fuzzy A"), (Row "final" "B_bunny" "fuzzy B"),
  (Row "smooth_ref" "B_bunny" "smooth B")) 300 "A = fonte (Cycles; fuzzy com fibras promo); B = runtime proposto (matcap split). Nenhum ajuste por cor."

# 2. before / after fuzzy (T01 vs T02)
Sheet "02_fuzzy_before_after_bunny" "mat_fuzzy antes (T01) / depois (T02) — bunny, 6 cores" @(
  (Row "before" "B_bunny" "B T01"), (Row "final" "B_bunny" "B T02"), (Row "before" "A_bunny" "A T01"), (Row "final" "A_bunny" "A T02")) 300 "A com fibras promo (T01: 30k x7, 11 mm; T02: 24k x5, 7 mm). Runtime T02: grão -75 %, volume maior."
Sheet "03_fuzzy_before_after_sphere" "mat_fuzzy antes (T01) / depois (T02) — esfera, 6 cores" @(
  (Row "before" "B_sphere" "B T01"), (Row "final" "B_sphere" "B T02"), (Row "before" "A_sphere" "A T01"), (Row "final" "A_sphere" "A T02")) 300 "Mesma câmera e luz em todas as células."

# 3. multi-colour validation (final)
Sheet "04_multicolour_validation" "Validação multi-cor do material final — esfera e bunny, fonte (A) e runtime (B)" @(
  (Row "final" "A_sphere" "A esfera"), (Row "final" "B_sphere" "B esfera"), (Row "final" "A_bunny" "A bunny"), (Row "final" "B_bunny" "B bunny")) 300 "Fidelidade de cor contra referências NÃO confirmada (referências de cor indisponíveis)."

# 4. accessory shading
$AS = "$P\accessory_shading"
Sheet "05_accessory_shading_comparison" "Shading de acessórios escuros — antes (T01) / depois (T02), runtime B, corpo inalterado" @(
  @(@{p = "$AS\before\zoom_front.png"; l = "B antes (frente)" }, @{p = "$AS\after\zoom_front.png"; l = "B depois (frente)" },
    @{p = "$AS\before\three_quarter.png"; l = "B antes (3/4)" }, @{p = "$AS\after\three_quarter.png"; l = "B depois (3/4)" }),
  @(@{p = "$AS\after_source\front.png"; l = "A fonte (frente)" }, @{p = "$AS\after_source\three_quarter.png"; l = "A fonte (3/4)" },
    @{p = "$AS\after\zoom_front_mask.png"; l = "máscara da métrica" })) 420 "Depois: matcap split (difuso x cor própria + highlight neutro). Preto não clareado globalmente; fones simétricos."

# 5. facial transition comparison (T01 vs T02), relax_in frames
$FR = "$P\face_regression"
$frames = @(105, 107, 109, 111, 113, 115, 119, 126)
function FRow($dir, $view, $tag) { , @($frames | ForEach-Object { @{ p = "$FR\$dir\${view}_$('{0:D4}' -f $_).png"; l = "$tag f$_" } }) }
Sheet "06_facial_transition_comparison" "relax_in quadro a quadro — T01 (afundamento) vs T02 (sem afundamento), runtime B" @(
  (FRow "task01_pixie_golden_B" "front" "T01 frente"), (FRow "preset_pixie_B" "front" "T02 frente"),
  (FRow "task01_pixie_golden_B" "three_quarter" "T01 3/4"), (FRow "preset_pixie_B" "three_quarter" "T02 3/4"),
  (FRow "task01_pixie_golden_B" "grazing" "T01 rasante"), (FRow "preset_pixie_B" "grazing" "T02 rasante")) 230 "Acessórios ocultos neste teste. Mesma câmera e frames; relax_out = inversão temporal (frames 268-289)."
Sheet "07_facial_transition_source_and_sphere" "relax_in T02 — fonte (A, bunny) e runtime (B, esfera)" @(
  (FRow "preset_pixie_A" "three_quarter" "A 3/4"), (FRow "preset_pixie_A" "grazing" "A rasante"),
  (FRow "avatar_sphere_white_smooth_B" "three_quarter" "esfera 3/4"), (FRow "avatar_sphere_white_smooth_B" "grazing" "esfera rasante")) 230 "Mesmo contrato de expressão para todos os corpos."

# 6. diversity contact sheet (main presentation)
$D = "$P\final\diversity"
$avs = @("avatar_sphere_white_smooth", "preset_pixie", "avatar_sphere_coral_smooth", "avatar_sphere_blue_fuzzy", "avatar_bunny_purple_smooth_hp", "avatar_bunny_lime_smooth")
$lab = @{ "avatar_sphere_white_smooth" = "esfera white smooth"; "preset_pixie" = "bunny pink fuzzy + fones"; "avatar_sphere_coral_smooth" = "esfera coral smooth";
  "avatar_sphere_blue_fuzzy" = "esfera blue fuzzy"; "avatar_bunny_purple_smooth_hp" = "bunny purple smooth + fones"; "avatar_bunny_lime_smooth" = "bunny lime smooth" }
Sheet "00_avatar_diversity_contact_sheet" "DOTOPIA — Every companion is unique · presets de validação do sistema modular" @(
  @($avs | ForEach-Object { @{ p = "$D\$_\front.png"; l = $lab[$_] } }),
  @($avs | ForEach-Object { @{ p = "$D\$_\three_quarter.png"; l = "3/4" } }),
  @($avs | ForEach-Object { @{ p = "$D\$_\B_front.png"; l = "runtime B" } })) 360 "Configurações técnicas do sistema (2 corpos, 2 materiais, 6 cores, fones opcionais), não personagens. Fonte A (Cycles) nas 2 primeiras linhas; runtime proposto na 3a."
