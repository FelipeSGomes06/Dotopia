# Golden Sphere — etapa final da Phase 1 (serial: um Blender por vez; RAM livre é limitada).
# 1) completa quadros faltantes da animação A  2) encode MP4  3) A em estúdio relativo à câmera
# 4) regenera o .blend  5) export GLB experimental  6) validação técnica  7) métricas nos renders finais
$ErrorActionPreference = "Continue"
$B = "C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location $root
$R = "scripts/render/render_golden.py"
$F = "previews/phase-01-golden-sphere/final"
function Run($label, $argv) {
  Write-Output "== $label"
  & $B -b --factory-startup --python @argv 2>&1 | ForEach-Object { "$_" } | Select-String '^(RENDER_DONE|ENCODE_DONE|GOLDEN_BUILT|GLB_EXPORTED|VALIDATION|METRICS|FAIL )|Error|Traceback' | ForEach-Object { $_.Line }
}
$missing = 1..180 | ForEach-Object { 2 * $_ - 1 } | Where-Object { -not (Test-Path ("$F/A/anim/A_showcase_{0:D4}.png" -f $_)) }
if ($missing) { $first = ($missing | Measure-Object -Minimum).Minimum; Run "A anim from $first" @($R, "--", "--variant", "A", "--out", "$F/A", "--res", "512", "--samples", "48", "--anim", "${first}:360:2") }
Run "encode A" @($R, "--", "--variant", "A", "--out", "$F/A", "--encode-only", "--anim", "1:360:2")
Run "encode B" @($R, "--", "--variant", "B", "--out", "$F/B", "--encode-only", "--anim", "1:360:2")
Run "A camstudio views" @($R, "--", "--variant", "A", "--out", "$F/A", "--views", "left,right,back,three_quarter", "--studio", "camera")
Run "A camstudio turntable" @($R, "--", "--variant", "A", "--out", "$F/A", "--res", "512", "--samples", "64", "--turntable", "36", "--studio", "camera", "--video")
Run "regenerate blend" @("scripts/generate/golden_sphere.py")
Run "export glb" @("scripts/export/export_golden_glb.py")
Run "validate" @("scripts/validate/validate_golden.py")
foreach ($v in "A", "B") {
  Run "metrics $v" @("scripts/validate/metrics_golden.py", "--", "--neutral", "$F/$v/${v}_front.png", "--gaze", "$F/$v/${v}_front_gaze_ref02.png", "--out", "$F/$v/metrics_$v.json")
}
Write-Output "FINISH_DONE"
