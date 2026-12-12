# Phase 2 review sheets (System.Drawing). Inputs: previews/phase-02-pixie/final/**. Output: previews/phase-02-pixie/sheets/*.png
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Drawing
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$F = "$root\previews\phase-02-pixie\final"
$OutDir = "$root\previews\phase-02-pixie\sheets"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$BG = [System.Drawing.Color]::FromArgb(255, 30, 30, 46)
$fontT = New-Object System.Drawing.Font("Segoe UI Semibold", 20)
$fontL = New-Object System.Drawing.Font("Segoe UI", 13)
$fontS = New-Object System.Drawing.Font("Segoe UI", 11)
$white = [System.Drawing.Brushes]::White
$grey = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 170, 170, 190))

function RefCrop($size, $orthoR, $centreZR) {
  # ref_01 crop with the same framing as a render (ortho width in R, framing centre above the body centre in R)
  $m = [IO.File]::ReadAllText("$root\docs\specifications\data\pixie_analysis.json") | ConvertFrom-Json
  $R = $m.body.radius_px; $cx = 210 + $m.body.centre_px_in_crop[0]; $cy = 10 + $m.body.centre_px_in_crop[1]
  $ref = [System.Drawing.Bitmap]::FromFile("$root\references\original\ref_01_gallery_pixie_presets_customs.png")
  $bmp = New-Object System.Drawing.Bitmap $size, $size
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'
  $half = $orthoR / 2 * $R
  $g.DrawImage($ref, (New-Object System.Drawing.RectangleF 0, 0, $size, $size), (New-Object System.Drawing.RectangleF ($cx - $half), ($cy - $centreZR * $R - $half), (2 * $half), (2 * $half)), [System.Drawing.GraphicsUnit]::Pixel)
  $g.Dispose(); $ref.Dispose(); return $bmp
}

function Sheet($name, $title, $rows, $cell, $note) {
  # $rows: array of arrays of @{p=path or bitmap; l=label}
  $cols = ($rows | ForEach-Object { $_.Count } | Measure-Object -Maximum).Maximum
  $top = 56; $lab = 30; $foot = 34
  $W = $cols * $cell; $Hh = $top + $rows.Count * ($cell + $lab) + $foot
  Write-Host "  [$name] cols=$cols rows=$($rows.Count) W=$W H=$Hh"
  $bmp = New-Object System.Drawing.Bitmap ([int]$W), ([int]$Hh)
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear($BG); $g.InterpolationMode = 'HighQualityBicubic'
  $g.TextRenderingHint = 'AntiAlias'
  $g.DrawString($title, $fontT, $white, 12, 12)
  $missing = @()
  for ($r = 0; $r -lt $rows.Count; $r++) {
    for ($c = 0; $c -lt $rows[$r].Count; $c++) {
      $it = $rows[$r][$c]; $x = $c * $cell; $y = $top + $r * ($cell + $lab)
      $img = $null
      if ($it.p -is [System.Drawing.Image]) { $img = $it.p }
      elseif ($it.p -and (Test-Path $it.p)) { $img = [System.Drawing.Image]::FromFile($it.p) }
      else { $missing += $it.p }
      if ($img) {
        $s = [Math]::Min($cell / $img.Width, $cell / $img.Height)
        $w = $img.Width * $s; $h = $img.Height * $s
        $g.DrawImage($img, [float]($x + ($cell - $w) / 2), [float]($y + ($cell - $h) / 2), [float]$w, [float]$h)
        if (-not ($it.p -is [System.Drawing.Image])) { $img.Dispose() }
      }
      $g.DrawString($it.l, $fontL, $white, ($x + 8), ($y + $cell + 4))
    }
  }
  if ($note) { $g.DrawString($note, $fontS, $grey, 12, ($Hh - $foot + 8)) }
  $bmp.Save("$OutDir\$name.png"); $g.Dispose(); $bmp.Dispose()
  if ($missing.Count) { "MISSING in ${name}: $($missing -join ', ')" } else { "sheet $name ok" }
}

$A = "$F\pixie_A"; $Bv = "$F\pixie_B"; $Bs = "$F\pixie_B_shells"
$cell = 420
# 1. side by side with the reference (same framing: ortho 3.7R, centre +0.3R)
Sheet "side_by_side_reference" "Pixie — referência ref_01 × Golden Composite (vista frontal, mesmo enquadramento)" @(
  , @(@{p = (RefCrop 640 3.7 0.3); l = "ref_01 (screenshot, baixa resolução)" }, @{p = "$A\front.png"; l = "A · source (Cycles, fibras)" }, @{p = "$Bv\front.png"; l = "B · runtime matcap (conservador)" }, @{p = "$Bs\front.png"; l = "B + fur shells (experimental)" })
) 480 "Mesma câmera ortográfica dos três renders; a referência é um recorte ampliado de ~84 px de diâmetro do corpo."
# 2. contact sheet
Sheet "contact_sheet" "Golden Composite Pixie — contact sheet (A source, High-Key Studio relativo à câmera)" @(
  @(@{p = "$A\front.png"; l = "front" }, @{p = "$A\three_quarter.png"; l = "three-quarter" }, @{p = "$A\left.png"; l = "left (lado esquerdo do personagem)" }, @{p = "$A\right.png"; l = "right" }),
  @(@{p = "$A\back.png"; l = "back" }, @{p = "$A\three_quarter_r.png"; l = "three-quarter (direita)" }, @{p = "$Bv\front.png"; l = "B runtime front" }, @{p = "$Bs\three_quarter.png"; l = "B + shells 3/4" })
) 400 "Vistas laterais/traseira: o rig gira em frente à câmera frontal (iluminação de estúdio constante)."
# 3. fuzzy material comparison
$ct = "$F\colour_test"
Sheet "fuzzy_material_comparison" "mat_fuzzy — source × runtime conservador × runtime experimental (shells), independência de cor" @(
  @(@{p = "$ct\A_pink_front.png"; l = "source+fibras · color_pink" }, @{p = "$ct\A_white_front.png"; l = "source+fibras · color_white" }, @{p = "$ct\A_blue_front.png"; l = "source+fibras · color_blue" }, @{p = "$F\closeups\A_closeup_fuzzy.png"; l = "source+fibras close-up" }),
  @(@{p = "$ct\N_pink_front.png"; l = "source sem fibras · pink" }, @{p = "$ct\N_white_front.png"; l = "source sem fibras · white" }, @{p = "$ct\N_blue_front.png"; l = "source sem fibras · blue" }, @{p = "$A\nofib_three_quarter.png"; l = "source sem fibras 3/4" }),
  @(@{p = "$ct\B_pink_front.png"; l = "runtime · pink" }, @{p = "$ct\B_white_front.png"; l = "runtime · white" }, @{p = "$ct\B_blue_front.png"; l = "runtime · blue" }, @{p = "$F\closeups\B_closeup_fuzzy.png"; l = "runtime close-up" }),
  @(@{p = "$ct\S_pink_front.png"; l = "shells · pink" }, @{p = "$ct\S_white_front.png"; l = "shells · white" }, @{p = "$ct\S_blue_front.png"; l = "shells · blue" }, @{p = "$F\closeups\S_closeup_fuzzy.png"; l = "shells close-up" })
) 360 "Mesmo material e parâmetros; só a cor do catálogo muda. Linha 1 com fibras curtas (promo). Shells exigem alpha test no renderer."
# 4. smooth vs fuzzy + source vs runtime
Sheet "smooth_vs_fuzzy" "mat_smooth × mat_fuzzy no body_bunny (mesma cor color_pink)" @(
  , @(@{p = "$F\combos\bunny_pink_smooth\A_front.png"; l = "mat_smooth · A" }, @{p = "$A\nofib_front.png"; l = "mat_fuzzy · A sem fibras" }, @{p = "$A\front.png"; l = "mat_fuzzy · A com fibras" }, @{p = "$F\combos\bunny_pink_smooth\B_front.png"; l = "mat_smooth · B" }, @{p = "$Bv\front.png"; l = "mat_fuzzy · B" })
) 360 ""
Sheet "source_vs_runtime" "Source × runtime (geometria e material)" @(
  @(@{p = "$A\front.png"; l = "source A" }, @{p = "$Bv\front.png"; l = "runtime B" }, @{p = "$Bs\front.png"; l = "runtime B + shells" }),
  @(@{p = "$F\wire\A_front.png"; l = "wire source (73k tris corpo)" }, @{p = "$F\wire\B_front.png"; l = "wire runtime" }, @{p = "$F\wire\B_three_quarter.png"; l = "wire runtime 3/4" })
) 420 ""
# 5. headphones detail
Sheet "headphones_detail" "acc_headphones — detalhe e adaptação por corpo" @(
  @(@{p = "$F\closeups\A_closeup_headphones.png"; l = "bunny · close-up (source)" }, @{p = "$F\combos\sphere_pink_fuzzy_hp\A_closeup_headphones.png"; l = "sphere · close-up (source)" }, @{p = "$F\combos\bunny_purple_smooth_hp\A_three_quarter.png"; l = "bunny purple smooth" }),
  @(@{p = "$F\combos\sphere_pink_fuzzy_hp\A_front.png"; l = "sphere · front" }, @{p = "$F\wire\hp_bunny_closeup_headphones.png"; l = "wire bunny (runtime)" }, @{p = "$F\wire\hp_sphere_closeup_headphones.png"; l = "wire sphere (runtime)" })
) 420 "Copo e almofada: definição compartilhada. Banda e face interna da almofada: específicas por corpo (perfil de attachment)."
# 6. modular composition
$cb = "$F\combos"
Sheet "modular_composition" "Composição modular — mesmos componentes, 6 combinações" @(
  @(@{p = "$A\front.png"; l = "1 Bunny·Pink·Fuzzy·Headphones" }, @{p = "$cb\bunny_pink_smooth\A_front.png"; l = "2 Bunny·Pink·Smooth·none" }, @{p = "$cb\bunny_white_fuzzy\A_front.png"; l = "3 Bunny·White·Fuzzy·none" }),
  @(@{p = "$cb\bunny_purple_smooth_hp\A_front.png"; l = "4 Bunny·Purple·Smooth·Headphones" }, @{p = "$cb\sphere_pink_fuzzy_hp\A_front.png"; l = "5 Sphere·Pink·Fuzzy·Headphones" }, @{p = "$root\previews\phase-01-golden-sphere\final\A\A_front.png"; l = "6 Golden Sphere original (Phase 1, inalterado)" })
) 440 "Expressões: 1 = expr_relaxed_closed; 2-5 = eyes_oval neutro provisório. 6 é o render final da Phase 1 (arquivos com hash verificado)."
# 7. expressions
$ex = "$F\expressions"
Sheet "expressions" "Expressões — eyes_oval (neutro provisório) e expr_relaxed_closed, transições" @(
  @(@{p = "$ex\neutral_front.png"; l = "neutro" }, @{p = "$ex\blink_half_front.png"; l = "blink 50%" }, @{p = "$ex\blink_front.png"; l = "blink 100%" }, @{p = "$ex\relaxed_front.png"; l = "relaxed closed" }),
  @(@{p = "$ex\gaze_left_front.png"; l = "gaze +12° (esq. do personagem)" }, @{p = "$ex\gaze_right_front.png"; l = "gaze −12° (dir. do personagem)" }, @{p = "$ex\gaze_up_front.png"; l = "gaze pitch +8°" }, @{p = "$ex\gaze_down_front.png"; l = "gaze pitch −8°" }),
  @(@{p = "$ex\trans_anim\0108.png"; l = "relax_in +3 f" }, @{p = "$ex\trans_anim\0111.png"; l = "relax_in +6 f" }, @{p = "$ex\trans_anim\0114.png"; l = "relax_in +9 f" }, @{p = "$ex\A_relaxed_front.png"; l = "relaxed · source+fibras" })
) 330 "Close-up do rosto (B runtime matcap para leitura limpa da forma). Timing das transições = interpretação original."
# 8. turntable strip
$tt = "$F\turntable_A\turntable"
$items = @(); foreach ($i in 0, 9, 18, 27, 36, 45, 54, 63) { $items += @{p = ("$tt\{0:D3}.png" -f $i); l = ("{0}°" -f [int]($i * 5)) } }
Sheet "turntable_strip" "Turntable 360° (A source, estúdio relativo à câmera) — 8 de 72 quadros" @(, $items) 300 ""
# 9. animation strip
$an = "$F\anim_B\anim"
$items = @(); foreach ($fr in 1, 40, 70, 107, 112, 150, 230, 272, 300) { $items += @{p = ("$an\{0:D4}.png" -f $fr); l = "f$fr" } }
Sheet "animation_strip" "Showcase (12 s): idle, gaze, blink, relax_in, relaxado + orelhas, relax_out" @(, $items) 260 ""

# 10. presentation (hero) copy with caption strip
Sheet "presentation" "DOTOPIA · Golden Composite Pixie" @(, @(@{p = "$F\presentation\presentation.png"; l = "body_bunny · color_pink · mat_fuzzy · acc_headphones · expr_relaxed_closed — Cycles CPU, fibras curtas (promo)" })) 1100 "Interpretação original a partir da ref_01; aprovação final pendente (Breno)."