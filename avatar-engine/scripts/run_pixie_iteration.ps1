# Phase 2 artistic iteration: components -> Pixie composite -> renders -> metrics -> comparison sheet.
#   powershell -File scripts/run_pixie_iteration.ps1 -Iter 2 [-SkipComponents] [-Fibres]
param([int]$Iter = 1, [switch]$SkipComponents, [switch]$Fibres, [int]$Res = 640, [int]$Samples = 48)
$ErrorActionPreference = "Continue"
$B = "C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$o = "previews\phase-02-pixie\iterations\iter-{0:D2}" -f $Iter
New-Item -ItemType Directory -Force $o | Out-Null
function Run($label, [string[]]$a) {
  $t0 = Get-Date
  $log = & $B @a 2>&1 | ForEach-Object { "$_" }
  $log | Set-Content -Encoding utf8 "$o\log_$label.txt"
  $log | Select-String '^(COMPONENTS_BUILT|COMPOSED|RENDERED|PIXIE_METRICS)|Error|Traceback' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(300, $_.Line.Length)) }
  "{0}: {1:N0} s" -f $label, ((Get-Date) - $t0).TotalSeconds
}
if (-not $SkipComponents) { Run "components" @("-b", "--factory-startup", "--python", "scripts/generate/pixie_components.py") }
Run "compose" @("-b", "--factory-startup", "--python", "scripts/compose/compose_dotopia.py", "--", "--combo", "pixie_golden")
$fa = @(); if ($Fibres) { $fa = @("--fibres") }
Run "render_A" (@("-b", "--factory-startup", "source\composites\pixie_golden.blend", "--python", "scripts/render/render_pixie.py", "--",
  "--out", $o, "--variant", "A", "--views", "front,three_quarter,left,back", "--res", "$Res", "--samples", "$Samples", "--prefix", "A_") + $fa)
Run "render_B" @("-b", "--factory-startup", "source\composites\pixie_golden.blend", "--python", "scripts/render/render_pixie.py", "--",
  "--out", $o, "--variant", "B", "--views", "front", "--res", "$Res", "--prefix", "B_")
Run "metrics_A" @("-b", "--factory-startup", "--python", "scripts/validate/metrics_pixie.py", "--", "$o\A_front.png", "$o\metrics_A.json")
Run "metrics_B" @("-b", "--factory-startup", "--python", "scripts/validate/metrics_pixie.py", "--", "$o\B_front.png", "$o\metrics_B.json")
# comparison sheet: reference crop at the same framing | A front | A three-quarter | B front
Add-Type -AssemblyName System.Drawing
$m = [IO.File]::ReadAllText("$root\docs\specifications\data\pixie_analysis.json") | ConvertFrom-Json
$R = $m.body.radius_px; $cx = 210 + $m.body.centre_px_in_crop[0]; $cy = 10 + $m.body.centre_px_in_crop[1]
$ref = [System.Drawing.Bitmap]::FromFile("$root\references\original\ref_01_gallery_pixie_presets_customs.png")
$S = 480; $out = New-Object System.Drawing.Bitmap ($S * 4), $S
$g = [System.Drawing.Graphics]::FromImage($out); $g.InterpolationMode = 'HighQualityBicubic'
$half = 1.85 * $R
$g.DrawImage($ref, (New-Object System.Drawing.RectangleF 0, 0, $S, $S), (New-Object System.Drawing.RectangleF ($cx - $half), ($cy - 0.3 * $R - $half), (2 * $half), (2 * $half)), [System.Drawing.GraphicsUnit]::Pixel)
$i = 1
foreach ($n in 'A_front', 'A_three_quarter', 'B_front') {
  $im = [System.Drawing.Image]::FromFile("$root\$o\$n.png"); $g.DrawImage($im, $S * $i, 0, $S, $S); $im.Dispose(); $i++
}
$f = New-Object System.Drawing.Font("Segoe UI", 12)
$br = [System.Drawing.Brushes]::White
$labels = @("ref_01 (Pixie)", "A source front", "A source 3/4", "B runtime front")
for ($k = 0; $k -lt 4; $k++) { $g.DrawString($labels[$k], $f, $br, ($S * $k + 8), ($S - 26)) }
$out.Save("$root\$o\compare.png"); $g.Dispose(); $out.Dispose(); $ref.Dispose()
"sheet: $o\compare.png"
