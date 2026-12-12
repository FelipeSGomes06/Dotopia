# Assemble review-package/phase-02/task-02 from generated evidence (copies; sources stay in previews/, docs/, reports/).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$P = "$root\review-package\phase-02\task-02"
New-Item -ItemType Directory -Force $P | Out-Null
$V = "$root\previews\phase-02-avatar-system"; $S = "$V\sheets"; $A = "$V\final\anim"
$map = [ordered]@{
  "$root\reports\phase-02\task-02-report.md"                                   = "task-02-report.md"
  "$S\00_avatar_diversity_contact_sheet.png"                                   = "00_avatar_diversity_contact_sheet.png"
  "$S\01_material_shared_comparison.png"                                       = "01_material_shared_comparison.png"
  "$S\02_fuzzy_before_after_bunny.png"                                         = "02_fuzzy_before_after_bunny.png"
  "$S\03_fuzzy_before_after_sphere.png"                                        = "03_fuzzy_before_after_sphere.png"
  "$S\04_multicolour_validation.png"                                           = "04_multicolour_validation.png"
  "$S\05_accessory_shading_comparison.png"                                     = "05_accessory_shading_comparison.png"
  "$S\06_facial_transition_comparison.png"                                     = "06_facial_transition_comparison.png"
  "$S\07_facial_transition_source_and_sphere.png"                              = "07_facial_transition_source_and_sphere.png"
  "$A\preset_pixie\showcase_preset_pixie_B.mp4"                                = "animation_showcase_preset_pixie_B.mp4"
  "$A\avatar_sphere_coral_smooth\showcase_avatar_sphere_coral_smooth_B.mp4"    = "animation_showcase_sphere_coral_B.mp4"
  "$A\avatar_bunny_purple_smooth_hp\showcase_avatar_bunny_purple_smooth_hp_B_3q.mp4" = "animation_showcase_bunny_purple_hp_B_3q.mp4"
  "$root\docs\architecture\runtime-integration-handoff.md"                     = "runtime-integration-handoff.md"
  "$root\docs\architecture\product-direction.md"                               = "product-direction.md"
  "$V\validation\validation_avatar.json"                                       = "validation_results.json"
  "$V\validation\regression_results.json"                                      = "regression_results.json"
  "$V\material\final\material_metrics.json"                                    = "material_metrics_final.json"
  "$V\material\before\material_metrics.json"                                   = "material_metrics_before_task01.json"
  "$V\accessory_shading\accessory_metrics.json"                                = "accessory_metrics.json"
  "$V\iterations.md"                                                           = "iterations.md"
}
foreach ($k in $map.Keys) {
  if (Test-Path $k) { Copy-Item $k "$P\$($map[$k])" -Force; "copied $($map[$k])" } else { "MISSING SOURCE $k" }
}
