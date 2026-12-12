# Phase 2 final production renders (serial: one Blender at a time, RAM-limited machine).
#   powershell -File scripts/render/render_pixie_final.ps1 [-Only step,step]
param([string]$Only = "")
$ErrorActionPreference = "Continue"
$B = "C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root
$F = "previews\phase-02-pixie\final"
New-Item -ItemType Directory -Force $F | Out-Null
$logf = "$F\render_log.txt"
function Step($name) { return ($Only -eq "" -or ($Only.Split(",") -contains $name)) }
function Invoke-PixieRender($comp, [string[]]$a) {
  $t0 = Get-Date
  $out = & $B -b --factory-startup "source\composites\$comp.blend" --python scripts/render/render_pixie.py -- @a 2>&1 | ForEach-Object { "$_" }
  $sel = $out | Select-String '^RENDERED|Error|Traceback' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(240, $_.Line.Length)) }
  $line = "{0} {1} [{2:N0} s] {3}" -f $comp, ($a -join " "), ((Get-Date) - $t0).TotalSeconds, ($sel -join " | ")
  Add-Content -Encoding utf8 $logf $line; $line
}
if (Step "compose") {
  & $B -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo all 2>&1 | ForEach-Object { "$_" } | Select-String '^COMPOSED|Error|Traceback' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(160, $_.Line.Length)) }
}
$P = "pixie_golden"
if (Step "pixie") {
  Invoke-PixieRender $P @("--out", "$F\pixie_A", "--variant", "A", "--fibres", "--views", "front,three_quarter,three_quarter_r,left,right,back", "--res", "1024", "--samples", "64")
  Invoke-PixieRender $P @("--out", "$F\pixie_A", "--variant", "A", "--views", "front,three_quarter", "--res", "1024", "--samples", "64", "--prefix", "nofib_")
  Invoke-PixieRender $P @("--out", "$F\pixie_B", "--variant", "B", "--views", "front,three_quarter,left,back", "--res", "1024")
  Invoke-PixieRender $P @("--out", "$F\pixie_B_shells", "--variant", "B", "--shells", "--views", "front,three_quarter,left", "--res", "1024", "--samples", "32")
}
if (Step "presentation") {
  Invoke-PixieRender $P @("--out", "$F\presentation", "--variant", "A", "--fibres", "--views", "presentation", "--res", "1400", "--samples", "96")
}
if (Step "closeups") {
  Invoke-PixieRender $P @("--out", "$F\closeups", "--variant", "A", "--fibres", "--views", "closeup_fuzzy,closeup_headphones", "--res", "1024", "--samples", "64", "--prefix", "A_")
  Invoke-PixieRender $P @("--out", "$F\closeups", "--variant", "B", "--views", "closeup_fuzzy,closeup_headphones", "--res", "1024", "--prefix", "B_")
  Invoke-PixieRender $P @("--out", "$F\closeups", "--variant", "B", "--shells", "--views", "closeup_fuzzy", "--res", "1024", "--samples", "32", "--prefix", "S_")
}
if (Step "colour") {
  foreach ($c in "pink", "white", "blue") {
    Invoke-PixieRender $P @("--out", "$F\colour_test", "--variant", "A", "--fibres", "--recolor", "color_$c", "--views", "front", "--res", "512", "--samples", "48", "--prefix", "A_${c}_")
    Invoke-PixieRender $P @("--out", "$F\colour_test", "--variant", "A", "--recolor", "color_$c", "--views", "front", "--res", "512", "--samples", "48", "--prefix", "N_${c}_")
    Invoke-PixieRender $P @("--out", "$F\colour_test", "--variant", "B", "--recolor", "color_$c", "--views", "front", "--res", "512", "--prefix", "B_${c}_")
    Invoke-PixieRender $P @("--out", "$F\colour_test", "--variant", "B", "--shells", "--recolor", "color_$c", "--views", "front", "--res", "512", "--samples", "24", "--prefix", "S_${c}_")
  }
}
if (Step "expressions") {
  $z = @("--variant", "B", "--views", "front", "--res", "560", "--zoom", "0.8,0.13", "--out", "$F\expressions")
  Invoke-PixieRender $P ($z + @("--expr", "expr_neutral", "--prefix", "neutral_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_neutral", "--shapes", "blink=0.5", "--prefix", "blink_half_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_blink", "--prefix", "blink_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_relaxed_closed", "--prefix", "relaxed_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_neutral", "--gaze", "12,0", "--prefix", "gaze_left_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_neutral", "--gaze", "-12,0", "--prefix", "gaze_right_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_neutral", "--gaze", "0,8", "--prefix", "gaze_up_"))
  Invoke-PixieRender $P ($z + @("--expr", "expr_neutral", "--gaze", "0,-8", "--prefix", "gaze_down_"))
  Invoke-PixieRender $P @("--variant", "B", "--res", "560", "--zoom", "0.8,0.13", "--out", "$F\expressions", "--anim", "105:117:3", "--prefix", "trans_")
  Invoke-PixieRender $P @("--variant", "A", "--fibres", "--views", "front", "--res", "640", "--samples", "48", "--zoom", "0.8,0.13", "--out", "$F\expressions", "--expr", "expr_relaxed_closed", "--prefix", "A_relaxed_")
}
if (Step "turntable") {
  Invoke-PixieRender $P @("--out", "$F\turntable_A", "--variant", "A", "--fibres", "--turntable", "72", "--res", "512", "--samples", "32", "--video", "turntable.mp4", "--fps", "18")
}
if (Step "anim") {
  Invoke-PixieRender $P @("--out", "$F\anim_B", "--variant", "B", "--anim", "1:360:1", "--res", "640", "--video", "showcase.mp4")
}
if (Step "combos") {
  foreach ($c in "bunny_pink_smooth", "bunny_white_fuzzy", "bunny_purple_smooth_hp", "sphere_pink_fuzzy_hp") {
    Invoke-PixieRender $c @("--out", "$F\combos\$c", "--variant", "A", "--fibres", "--views", "front,three_quarter", "--res", "768", "--samples", "48", "--prefix", "A_")
    Invoke-PixieRender $c @("--out", "$F\combos\$c", "--variant", "B", "--views", "front", "--res", "768", "--prefix", "B_")
  }
  Invoke-PixieRender "sphere_pink_fuzzy_hp" @("--out", "$F\combos\sphere_pink_fuzzy_hp", "--variant", "A", "--fibres", "--views", "closeup_headphones", "--res", "1024", "--samples", "64", "--prefix", "A_")
}
if (Step "wire") {
  Invoke-PixieRender $P @("--out", "$F\wire", "--variant", "A", "--wire", "--views", "front,three_quarter", "--res", "1024", "--samples", "8", "--prefix", "A_")
  Invoke-PixieRender $P @("--out", "$F\wire", "--variant", "B", "--wire", "--views", "front,three_quarter", "--res", "1024", "--samples", "8", "--prefix", "B_")
  Invoke-PixieRender $P @("--out", "$F\wire", "--variant", "B", "--wire", "--views", "closeup_headphones", "--res", "900", "--samples", "8", "--prefix", "hp_bunny_")
  Invoke-PixieRender "sphere_pink_fuzzy_hp" @("--out", "$F\wire", "--variant", "B", "--wire", "--views", "closeup_headphones", "--res", "900", "--samples", "8", "--prefix", "hp_sphere_")
}
"FINAL_RENDERS_DONE"
