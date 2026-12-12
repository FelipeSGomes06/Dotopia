# Shared material iteration (Phase 2 · T02): sphere + bunny, 6 catalog colours, identical cameras/light.
#   powershell -File scripts\run_material_iteration.ps1 -Name iter-01 [-Before] [-SkipSource] [-SkipBuild]
# -Before renders the archived Phase 2 T01 mat_fuzzy (legacy mode) for before/after evidence.
param([string]$Name = "iter-01", [switch]$Before, [switch]$SkipSource, [switch]$SkipBuild)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
$BL = "C:\Tools\blender-5.2-lts\blender-5.2.5-windows-x64\blender.exe"
$out = "$root\previews\phase-02-avatar-system\material\$Name"
$ref = "$root\previews\phase-02-avatar-system\material\smooth_ref"
$cols = "color_white,color_pink,color_coral,color_blue,color_purple,color_lime"
New-Item -ItemType Directory -Force $out, $ref | Out-Null
function Invoke-AvatarRender([string]$comp, [string[]]$a) {
  $t0 = Get-Date
  $r = & $BL -b --factory-startup "$root\source\composites\$comp.blend" --python "$root\scripts\render\render_avatar.py" -- @a 2>&1 |
       ForEach-Object { "$_" } | Select-String 'RENDERED|Error|Traceback' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(160, $_.Line.Length)) }
  "{0} [{1:N0} s] {2}" -f $comp, ((Get-Date) - $t0).TotalSeconds, ($r -join " | ")
}
if (-not $SkipBuild -and -not $Before) {
  & $BL -b --factory-startup --python "$root\scripts\generate\build_materials.py" 2>&1 | ForEach-Object { "$_" } | Select-String 'MATERIALS_BUILT|Error|Traceback' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(120, $_.Line.Length)) }
}
$leg = @(); if ($Before) { $leg = @("--legacy-before") }
# smooth references (mat_smooth is approved and unchanged): rendered once
if (-not (Test-Path "$ref\B_sphere_color_lime_front.png")) {
  Invoke-AvatarRender "avatar_sphere_coral_smooth" @("--out", $ref, "--variant", "B", "--recolors", $cols, "--res", "512", "--prefix", "B_sphere_")
  Invoke-AvatarRender "avatar_bunny_lime_smooth" @("--out", $ref, "--variant", "B", "--recolors", $cols, "--res", "512", "--prefix", "B_bunny_")
  Invoke-AvatarRender "avatar_sphere_coral_smooth" @("--out", $ref, "--variant", "A", "--recolors", $cols, "--res", "512", "--samples", "48", "--prefix", "A_sphere_")
  Invoke-AvatarRender "avatar_bunny_lime_smooth" @("--out", $ref, "--variant", "A", "--recolors", $cols, "--res", "512", "--samples", "48", "--prefix", "A_bunny_")
}
Invoke-AvatarRender "avatar_sphere_blue_fuzzy" (@("--out", $out, "--variant", "B", "--recolors", $cols, "--res", "512", "--prefix", "B_sphere_") + $leg)
Invoke-AvatarRender "preset_pixie" (@("--out", $out, "--variant", "B", "--recolors", $cols, "--res", "512", "--prefix", "B_bunny_") + $leg)
if (-not $SkipSource) {
  Invoke-AvatarRender "avatar_sphere_blue_fuzzy" (@("--out", $out, "--variant", "A", "--fibres", "--recolors", $cols, "--res", "512", "--samples", "48", "--prefix", "A_sphere_") + $leg)
  Invoke-AvatarRender "preset_pixie" (@("--out", $out, "--variant", "A", "--fibres", "--recolors", $cols, "--res", "512", "--samples", "48", "--prefix", "A_bunny_") + $leg)
}
# metrics
$sets = [ordered]@{}
foreach ($v in "A", "B") { foreach ($b in "sphere", "bunny") {
  $fr = @{ sphere = "sphere_bare"; bunny = "bunny" }[$b]
  $imgs = [ordered]@{}; $refs = [ordered]@{}
  foreach ($c in $cols.Split(",")) { $imgs[$c] = "$out\${v}_${b}_${c}_front.png"; $refs[$c] = "$ref\${v}_${b}_${c}_front.png" }
  $sets["${v}_${b}_fuzzy"] = @{ framing = $fr; images = $imgs; reference = "${v}_${b}_smooth" }
  $sets["${v}_${b}_smooth"] = @{ framing = $fr; images = $refs }
} }
$spec = @{ sets = $sets } | ConvertTo-Json -Depth 6
[IO.File]::WriteAllText("$out\metrics_spec.json", $spec, (New-Object Text.UTF8Encoding($false)))
& $BL -b --factory-startup --python "$root\scripts\validate\material_metrics.py" -- "$out\metrics_spec.json" "$out\material_metrics.json" 2>&1 |
  ForEach-Object { "$_" } | Select-String 'MATMETRIC|Error|Traceback' | ForEach-Object { $_.Line }
