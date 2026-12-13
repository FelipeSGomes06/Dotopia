# Assemble review-package/phase-02/task-01 from generated evidence (copies; sources stay in previews/ and reports/).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$P = "$root\review-package\phase-02\task-01"
New-Item -ItemType Directory -Force $P | Out-Null
$S = "$root\previews\phase-02-pixie\sheets"; $F = "$root\previews\phase-02-pixie\final"
$map = [ordered]@{
  "$root\reports\phase-02\task-01-report.md"                         = "task-01-report.md"
  "$S\contact_sheet.png"                                             = "contact_sheet.png"
  "$S\side_by_side_reference.png"                                    = "side_by_side_reference.png"
  "$S\fuzzy_material_comparison.png"                                 = "fuzzy_material_comparison.png"
  "$S\headphones_detail.png"                                         = "headphones_detail.png"
  "$S\modular_composition.png"                                       = "modular_composition.png"
  "$S\expressions.png"                                               = "expressions.png"
  "$S\turntable_strip.png"                                           = "turntable_strip.png"
  "$S\presentation.png"                                              = "presentation.png"
  "$S\smooth_vs_fuzzy.png"                                           = "smooth_vs_fuzzy.png"
  "$S\source_vs_runtime.png"                                         = "source_vs_runtime.png"
  "$S\animation_strip.png"                                           = "animation_strip.png"
  "$root\previews\phase-02-pixie\validation\validation_pixie.json"   = "validation_results.json"
  "$F\anim_B\showcase.mp4"                                           = "animation_showcase.mp4"
  "$F\turntable_A\turntable.mp4"                                     = "turntable.mp4"
  "$root\previews\phase-02-pixie\iterations.md"                      = "iterations.md"
  "$F\colour_test\colour_independence.json"                          = "colour_independence.json"
}
foreach ($k in $map.Keys) {
  if (Test-Path $k) { Copy-Item $k "$P\$($map[$k])" -Force; "copied $($map[$k])" } else { "MISSING SOURCE $k" }
}
