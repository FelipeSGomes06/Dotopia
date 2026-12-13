# V1 release sprint (2026-12-12) — the 4 compact review sheets (System.Drawing; JPEG, phone-readable).
#  01 Crown on the 11 bodies · 02 Bow Tie on the 11 bodies · 03 V1 catalog overview (reuses sealed renders)
#  04 representative modular combinations (both eye styles, both materials, all accessory options)
# Output: previews/release-v1-rc/sheets/
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
. "$root\scripts\render\sheetlib.ps1"
$P = "$root\previews\release-v1-rc"
$T1 = "$root\previews\phase-04-task-01\final"
$Out = "$P\sheets"
New-Item -ItemType Directory -Force $Out | Out-Null
$B = @(
  @("sphere", "esfera"), @("bunny", "bunny"), @("capsule", "cápsula"), @("triangle", "triângulo"), @("flower", "flor"),
  @("frog", "sapo"), @("heart", "coração"), @("butterfly", "borboleta"), @("rosette", "roseta"),
  @("polygon", "polígono"), @("diamond", "losango"))

function Grid($file, $title, $sub, $dir, $pat) {
  $c = 300; $cols = 4; $rows = 3
  $s = New-Sheet ($cols * $c + 20) ($rows * $c + 90) $title $sub
  for ($i = 0; $i -lt $B.Count; $i++) {
    $x = 10 + ($i % $cols) * $c; $y = 80 + [math]::Floor($i / $cols) * $c
    Add-Img $s ("$dir\" + ($pat -f $B[$i][0])) $x $y ($c - 6) ($c - 6) $B[$i][1]
  }
  Save-Sheet $s "$Out\$file" -jpeg
}

Grid "v1_01_crown_11_bodies.jpg" "V1 · Coroa (acc_crown) nos 11 corpos" "1 desenho canônico, escala/encaixe por corpo · Oval · Smooth · Cycles CPU 24 spp, 384 px · 3/4" "$P\crown" "v1_crown__{0}_three_quarter.png"
Grid "v1_02_bow_tie_11_bodies.jpg" "V1 · Gravata-borboleta (acc_bow_tie) nos 11 corpos" "1 desenho canônico, slot neck_front por corpo · Dot · Smooth · Cycles CPU 24 spp, 384 px · frente" "$P\bow_tie" "v1_bow_tie__{0}_front.png"

# 03 catalog overview: Oval row + Dot row (sealed Phase 4 · T01 renders, reused) + palette / materials / accessories
$c = 150
$s = New-Sheet (11 * $c + 20) 720 "DOTOPIA V1 · catálogo" "11 corpos × 10 cores × 2 olhos (Oval, Dot) × 2 materiais × 4 acessórios = 1.760 combinações (modulares, nada pré-gerado)"
Add-Text $s "Oval" 12 78 'S' 'White'
Add-Text $s "Dot" 12 (100 + $c) 'S' 'White'
$ovalFiles = Get-ChildItem -LiteralPath $T1 -Filter "oval__avatar_*_front.png"
for ($i = 0; $i -lt $B.Count; $i++) {
  $k = $B[$i][0]
  $o = $ovalFiles | Where-Object { $_.Name -like "oval__avatar_$($k)_*" } | Select-Object -First 1
  $d = Get-ChildItem -LiteralPath $T1 -Filter "eyes_dot__$($k)_*_front.png" | Select-Object -First 1
  $x = 10 + $i * $c
  if ($o) { Add-Img $s $o.FullName $x 100 ($c - 4) ($c - 4) $B[$i][1] }
  if ($d) { Add-Img $s $d.FullName $x (122 + $c) ($c - 4) ($c - 4) "" }
}
$y0 = 140 + 2 * $c
Add-Text $s "Cores (sRGB)" 12 $y0 'S' 'White'
$cat = Get-Content -LiteralPath "$root\catalog\catalog.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$i = 0
foreach ($col in $cat.colors) {
  $x = 14 + $i * 118
  $br = New-Object System.Drawing.SolidBrush ([System.Drawing.ColorTranslator]::FromHtml($col.srgb))
  $s.g.FillEllipse($br, $x, $y0 + 28, 44, 44)
  Add-Text $s ($col.id -replace "color_", "") ($x - 4) ($y0 + 76) 'X'
  $i++
}
$y1 = $y0 + 108
Add-Text $s "Materiais: mat_smooth (padrão / fallback) · mat_fuzzy" 12 $y1 'S' 'White'
Add-Text $s "Acessórios:" 12 ($y1 + 34) 'S' 'White'
$acc = @(@("$P\mix\v1_mix__sphere_white_smooth_oval_none_three_quarter.png", "nenhum"),
         @("$P\mix\v1_mix__bunny_purple_fuzzy_dot_hp_three_quarter.png", "fones"),
         @("$P\crown\v1_crown__sphere_three_quarter.png", "coroa"),
         @("$P\bow_tie\v1_bow_tie__sphere_front.png", "gravata"))
for ($j = 0; $j -lt 4; $j++) { Add-Img $s $acc[$j][0] (140 + $j * 150) ($y1 + 34) 140 140 $acc[$j][1] }
Add-Text $s "Fora do V1 (pós-V1, preservado): Round, Vertical Pupil, Winged, Starry, Ringed, Half-lidded; óculos; demais acessórios; avatares especiais." 760 ($y1 + 60) 'X'
Add-Text $s "Fileiras Oval/Dot: renders reaproveitados da Fase 4 · T01 (selada)." 760 ($y1 + 84) 'X'
Save-Sheet $s "$Out\v1_03_catalog_overview.jpg" -jpeg

# 04 modular combinations
$m = Get-ChildItem -LiteralPath "$P\mix" -Filter "v1_mix__*_three_quarter.png" | Sort-Object Name
$c = 300; $cols = 4
$s = New-Sheet ($cols * $c + 20) (2 * $c + 90) "V1 · combinações modulares representativas" "Oval/Dot × Smooth/Fuzzy × nenhum/fones/coroa/gravata · cores variadas · 3/4 · Cycles CPU 24 spp"
for ($i = 0; $i -lt $m.Count; $i++) {
  $lab = ($m[$i].BaseName -replace "v1_mix__", "" -replace "_three_quarter", "" -replace "_", " ")
  Add-Img $s $m[$i].FullName (10 + ($i % $cols) * $c) (80 + [math]::Floor($i / $cols) * $c) ($c - 6) ($c - 6) $lab
}
Save-Sheet $s "$Out\v1_04_modular_combinations.jpg" -jpeg
"SHEETS_DONE"
