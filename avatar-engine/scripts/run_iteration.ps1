# Golden Sphere refinement iteration: render front (neutral + gaze_ref02) for both variants, then metrics.
# Usage: .\scripts\run_iteration.ps1 -Iter 1 [-Rebuild]
param([int]$Iter = 1, [switch]$Rebuild)
$ErrorActionPreference = "Continue"
$B = "C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$out = "previews/phase-01-golden-sphere/iterations/iter-{0:D2}" -f $Iter
if ($Rebuild) { & $B -b --factory-startup --python scripts/generate/golden_sphere.py 2>&1 | Select-String 'GOLDEN_BUILT|Error' | ForEach-Object { $_.Line } }
foreach ($v in "A", "B") {
  foreach ($pose in "neutral", "gaze_ref02") {
    & $B -b --factory-startup --python scripts/render/render_golden.py -- --variant $v --out $out --views front --pose $pose 2>&1 |
      Select-String 'RENDER_DONE|Error|Traceback' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(220, $_.Line.Length)) }
  }
  & $B -b --factory-startup --python scripts/validate/metrics_golden.py -- --neutral "$out/${v}_front.png" --gaze "$out/${v}_front_gaze_ref02.png" --out "$out/metrics_$v.json" 2>&1 |
    Select-String 'METRICS|Error|Traceback' | ForEach-Object { "[$v] " + $_.Line }
}
