# Golden Sphere — renders finais da Phase 1 (as duas variantes), a partir do .blend já gerado.
# Uso: .\scripts\render\render_final.ps1
$ErrorActionPreference = "Continue"
$B = "C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"
$root = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
Set-Location $root
$R = "scripts/render/render_golden.py"
foreach ($v in "B", "A") {
  $o = "previews/phase-01-golden-sphere/final/$v"
  $tt_s = if ($v -eq "A") { 64 } else { 16 }
  $an_s = if ($v -eq "A") { 48 } else { 16 }
  & $B -b --factory-startup --python $R -- --variant $v --out $o --views front,left,right,back,three_quarter,presentation --palette 2>&1 | Select-String 'RENDER_DONE|Error|Traceback' | ForEach-Object { $_.Line }
  & $B -b --factory-startup --python $R -- --variant $v --out $o --views front --pose gaze_ref02 2>&1 | Select-String 'RENDER_DONE|Error|Traceback' | ForEach-Object { $_.Line }
  & $B -b --factory-startup --python $R -- --variant $v --out $o --res 512 --samples $tt_s --turntable 36 --video 2>&1 | Select-String 'RENDER_DONE|Error|Traceback' | ForEach-Object { $_.Line }
  & $B -b --factory-startup --python $R -- --variant $v --out $o --res 512 --samples $an_s --anim 1:360:2 --video 2>&1 | Select-String 'RENDER_DONE|Error|Traceback' | ForEach-Object { $_.Line }
}
Write-Output "FINAL_RENDERS_DONE"
