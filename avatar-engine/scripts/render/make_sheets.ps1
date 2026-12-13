# Golden Sphere — folhas comparativas da Phase 1 (System.Drawing; sem dependências).
# Entrada: previews/phase-01-golden-sphere/final/{A,B}/ + references/original/ref_02.
# Saída:   previews/phase-01-golden-sphere/sheets/*.png
# Uso: .\scripts\render\make_sheets.ps1
Add-Type -AssemblyName System.Drawing
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location $root
$F = "previews/phase-01-golden-sphere/final"
$OUT = "previews/phase-01-golden-sphere/sheets"
New-Item -ItemType Directory -Force $OUT | Out-Null
$BG = [System.Drawing.Color]::FromArgb(30, 30, 46)
$PANEL = [System.Drawing.Color]::FromArgb(22, 22, 34)
$FG = [System.Drawing.Color]::FromArgb(235, 236, 245)
$DIM = [System.Drawing.Color]::FromArgb(150, 152, 175)
$fontT = New-Object System.Drawing.Font("Segoe UI Semibold", 20)
$fontL = New-Object System.Drawing.Font("Segoe UI Semibold", 13)
$fontS = New-Object System.Drawing.Font("Segoe UI", 11)
# ref_02: sphere centre/radius (px) — reference_sphere_analysis.json, aligned visually (+5.5 px x)
$REF = "references/original/ref_02_editor_shape_tab_sphere_white.png"
$RCX = 242.3; $RCY = 84.6; $RR = 56.02
$EXT = 1.4   # renders: ortho 1.4 m -> +-1.4 R

function New-Sheet($w, $h) {
  $bmp = New-Object System.Drawing.Bitmap $w, $h
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.Clear($BG)
  $g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic
  $g.PixelOffsetMode = [System.Drawing.Drawing2D.PixelOffsetMode]::Half
  $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
  $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
  return @($bmp, $g)
}
function Draw-Text($g, $text, $font, $color, $x, $y) {
  $b = New-Object System.Drawing.SolidBrush $color; $g.DrawString($text, $font, $b, [float]$x, [float]$y); $b.Dispose()
}
function Draw-Img($g, $path, $x, $y, $w, $h, $src = $null) {
  if (-not (Test-Path $path)) { $b = New-Object System.Drawing.SolidBrush $PANEL; $g.FillRectangle($b, $x, $y, $w, $h); Draw-Text $g "missing" $fontS $DIM ($x + 8) ($y + 8); return }
  $img = [System.Drawing.Image]::FromFile((Resolve-Path $path))
  if ($null -eq $src) { $src = New-Object System.Drawing.RectangleF 0, 0, $img.Width, $img.Height }
  $g.DrawImage($img, (New-Object System.Drawing.RectangleF $x, $y, $w, $h), $src, [System.Drawing.GraphicsUnit]::Pixel)
  $img.Dispose()
}
function Ref-Rect($ext = $EXT) { $s = $ext * $RR; return New-Object System.Drawing.RectangleF ($RCX - $s), ($RCY - $s), (2 * $s), (2 * $s) }
function Render-Quadrant($res) { # upper-left quadrant of a render (same area as Ref-Quadrant)
  $c = $res / 2; $r = $res / 2 / $EXT; $s = 1.1 * $r
  return New-Object System.Drawing.RectangleF ($c - $s), ($c - $s), $s, $s
}
function Ref-Quadrant { $s = 1.1 * $RR; return New-Object System.Drawing.RectangleF ($RCX - $s), ($RCY - $s), $s, $s }
function View-Path($v, $view) { if ($v -eq "A" -and $view -ne "front" -and $view -ne "presentation") { return "$F/A/A_${view}_camstudio.png" } return "$F/$v/${v}_$view.png" }
function Save-Sheet($pair, $name) { $pair[0].Save("$OUT/$name"); $pair[1].Dispose(); $pair[0].Dispose(); Write-Output "SHEET $OUT/$name" }

$mA = Get-Content -Raw "$F/A/metrics_A.json" | ConvertFrom-Json
$mB = Get-Content -Raw "$F/B/metrics_B.json" | ConvertFrom-Json
function MetricLine($m) { "IoU {0:N4} · erro olho {1:N4} R · ΔE 8 pts {2:N2} · ΔE denso {3:N2}" -f $m.silhouette_iou, $m.eyes_gaze_vs_ref02.position_error_R_max, $m.colour_neutral.points_dE2000_mean, $m.colour_neutral.dense_dE2000_mean }

# ---------------------------------------------------------------- 1. contact sheet
$W = 1616; $S = 512; $s4 = 384; $gap = 16
$p = New-Sheet $W 1630; $g = $p[1]
Draw-Text $g "DOTOPIA · Phase 1 · Golden Model Sphere — contact sheet" $fontT $FG 16 12
Draw-Text $g "body_sphere · color_white · eyes_oval · mat_smooth · sem eyewear/acessório · Blender 5.2.5 LTS · Cycles CPU · view transform Standard · 2026-12-08" $fontS $DIM 18 48
$y = 84
$cols = @(@($REF, "Referência original (ref_02, pose de olhar)", (Ref-Rect)), @("$F/A/A_front_gaze_ref02.png", "Variante A · High-Key Studio (Cycles)", $null), @("$F/B/B_front_gaze_ref02.png", "Variante B · Matcap", $null))
for ($i = 0; $i -lt 3; $i++) { $x = $gap + $i * ($S + 24); Draw-Text $g $cols[$i][1] $fontL $FG $x $y; Draw-Img $g $cols[$i][0] $x ($y + 28) $S $S $cols[$i][2] }
Draw-Text $g ("A: " + (MetricLine $mA)) $fontS $DIM (16 + $S + 24) ($y + 32 + $S)
Draw-Text $g ("B: " + (MetricLine $mB)) $fontS $DIM (16 + 2 * ($S + 24)) ($y + 32 + $S)
$y = $y + 28 + $S + 40
$views = @(@("front", "Frente"), @("left", "Lateral esquerda (do personagem)"), @("back", "Costas"), @("three_quarter", "Três-quartos (35°, 12°)"))
foreach ($v in "A", "B") {
  Draw-Text $g ($(if ($v -eq "A") { "Variante A · High-Key Studio (estúdio relativo à câmera)" } else { "Variante B · Matcap" })) $fontL $FG 16 $y
  for ($i = 0; $i -lt 4; $i++) { $x = $gap + $i * ($s4 + 16); Draw-Text $g $views[$i][1] $fontS $DIM $x ($y + 26); Draw-Img $g (View-Path $v $views[$i][0]) $x ($y + 48) $s4 $s4 }
  $y = $y + 48 + $s4 + 18
}
Draw-Text $g "Renders de comparação com fundo #1E1E2E (amostrado da UI de referência). Pose da linha 1 = olhar com yaw de 6,19° (reproduz ref_02); linhas 2–3 = pose neutra. Nenhum asset é declarado aprovado sem revisão do Breno." $fontS $DIM 16 ($y)
Save-Sheet $p "contact_sheet.png"

# ---------------------------------------------------------------- 2. side by side with the reference (+ highlight zoom)
$S = 600; $p = New-Sheet (3 * $S + 4 * $gap) (2 * $S + 150); $g = $p[1]
Draw-Text $g "Golden Sphere vs referência — mesma escala, enquadramento e pose (yaw 6,19°)" $fontT $FG 16 12
$heads = @("Referência ref_02 (ampliada ~4,9×, bicúbica)", "Variante A · High-Key Studio", "Variante B · Matcap")
$imgs = @($REF, "$F/A/A_front_gaze_ref02.png", "$F/B/B_front_gaze_ref02.png")
for ($i = 0; $i -lt 3; $i++) {
  $x = $gap + $i * ($S + $gap)
  Draw-Text $g $heads[$i] $fontL $FG $x 56
  Draw-Img $g $imgs[$i] $x 84 $S $S $(if ($i -eq 0) { Ref-Rect } else { $null })
  Draw-Img $g $imgs[$i] $x (84 + $S + 30) $S ($S - 40) $(if ($i -eq 0) { Ref-Quadrant } else { Render-Quadrant 768 })
}
Draw-Text $g "Linha 2: detalhe do quadrante superior esquerdo (reflexo alongado, transição de sombra, borda)." $fontS $DIM 16 (84 + 2 * $S + 2)
Save-Sheet $p "side_by_side_reference.png"

# ---------------------------------------------------------------- 3. A vs B, all views
$S = 300; $views = @("front", "left", "right", "back", "three_quarter", "presentation")
$p = New-Sheet (6 * $S + 7 * 12) (3 * $S + 200); $g = $p[1]
Draw-Text $g "High-Key Studio (A) vs Matcap (B) — mesma geometria, mesmas câmeras" $fontT $FG 16 12
for ($i = 0; $i -lt 6; $i++) { Draw-Text $g $views[$i] $fontS $DIM (12 + $i * ($S + 12)) 56 }
$y = 80
$rows = @(@("A", "A · estúdio relativo à câmera", $true), @("A", "A · luz fixa no mundo (câmera orbita)", $false), @("B", "B · matcap", $false))
foreach ($row in $rows) {
  $v = $row[0]
  for ($i = 0; $i -lt 6; $i++) { $pth = $(if ($row[2]) { View-Path $v $views[$i] } else { "$F/$v/${v}_$($views[$i]).png" }); Draw-Img $g $pth (12 + $i * ($S + 12)) $y $S $S }
  Draw-Text $g $row[1] $fontL $FG 18 ($y + 4)
  $y += $S + 12
}
Draw-Text $g "A: Cycles CPU 128 spp + denoise, ~12 s/vista 768². B: emissão matcap, 16 spp, ~0,5 s/vista 768² (custo de runtime ≈ 1 amostra de textura por pixel)." $fontS $DIM 16 ($y + 6)
Save-Sheet $p "compare_A_vs_B.png"

# ---------------------------------------------------------------- 4. animation filmstrip (showcase)
$frames = @(@(1, "f1 neutro"), @(43, "f43 blink fechado"), @(101, "f101 olhar →"), @(143, "f143 blink"), @(165, "f165 olhar ←"), @(221, "f221 olhar ↑"), @(301, "f301 neutro + idle"))
$S = 256; $p = New-Sheet (7 * $S + 8 * 10) (2 * $S + 150); $g = $p[1]
Draw-Text $g "Animação showcase (interpretação original: idle + gaze + blink) — câmera frontal" $fontT $FG 16 12
for ($i = 0; $i -lt 7; $i++) { Draw-Text $g $frames[$i][1] $fontS $DIM (10 + $i * ($S + 10)) 56 }
$y = 80
foreach ($v in "A", "B") {
  for ($i = 0; $i -lt 7; $i++) { Draw-Img $g ("$F/$v/anim/${v}_showcase_{0:D4}.png" -f $frames[$i][0]) (10 + $i * ($S + 10)) $y $S $S }
  Draw-Text $g $v $fontL $FG 14 ($y + 4); $y += $S + 10
}
Draw-Text $g "Idle: período 4 s, flutuação 1,2 % do diâmetro, roll 1,2°, pitch 0,6°. Blink: fecha em 100 ms, abre em 167 ms (morph target). Olhar: yaw ≤ 7°, tilt acoplado 2,8°/°." $fontS $DIM 16 ($y + 6)
Save-Sheet $p "animation_filmstrip.png"

# ---------------------------------------------------------------- 5. palette
$ids = @("white", "pink", "magenta", "purple", "blue", "cyan", "teal", "lime", "yellow", "coral")
$S = 160; $p = New-Sheet (10 * $S + 11 * 8) (2 * $S + 140); $g = $p[1]
Draw-Text $g "Independência material/cor — 10 cores do catálogo (luz idêntica, só o albedo muda)" $fontT $FG 16 12
for ($i = 0; $i -lt 10; $i++) { Draw-Text $g $ids[$i] $fontS $DIM (8 + $i * ($S + 8)) 56 }
$y = 80
foreach ($v in "A", "B") {
  for ($i = 0; $i -lt 10; $i++) { Draw-Img $g "$F/$v/palette/${v}_color_$($ids[$i]).png" (8 + $i * ($S + 8)) $y $S $S }
  Draw-Text $g $v $fontL $FG 12 ($y + 2); $y += $S + 8
}
Save-Sheet $p "palette_A_B.png"

# ---------------------------------------------------------------- 6. turntable strip
$S = 150; $p = New-Sheet (12 * $S + 13 * 6) (3 * $S + 130); $g = $p[1]
Draw-Text $g "Turntable 360° (36 quadros; mostrados 12, a cada 30°) — câmera ortográfica, elevação 8°" $fontT $FG 16 12
$y = 64
foreach ($row in @(@("A", "turntable_camstudio", "A cam"), @("A", "turntable", "A mundo"), @("B", "turntable", "B"))) {
  $v = $row[0]
  for ($i = 0; $i -lt 12; $i++) { Draw-Img $g ("$F/$v/$($row[1])/${v}_tt_{0:D3}.png" -f (3 * $i)) (6 + $i * ($S + 6)) $y $S $S }
  Draw-Text $g $row[2] $fontS $FG 10 ($y + 2); $y += $S + 8
}
Save-Sheet $p "turntable_strip.png"
