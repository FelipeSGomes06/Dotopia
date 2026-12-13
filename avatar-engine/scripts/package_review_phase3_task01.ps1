# Assemble review-package/phase-03/task-01 from generated evidence (copies; sources stay in previews/, docs/, reports/).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$P = "$root\review-package\phase-03\task-01"
New-Item -ItemType Directory -Force $P, "$P\body-specs", "$P\turntables", "$P\animation" | Out-Null
$V = "$root\previews\phase-03-bodies"; $S = "$V\sheets"; $F = "$V\final"
$map = [ordered]@{ "$root\reports\phase-03\task-01-report.md" = "task-01-report.md" }
Get-ChildItem "$S\*.png" | ForEach-Object { $map[$_.FullName] = $_.Name }
foreach ($k in @("capsule", "rounded_triangle", "flower")) {
  $map["$root\docs\specifications\bodies\body_$k-spec.md"] = "body-specs\body_$k-spec.md"
  $map["$F\turntable\$k\turntable_${k}_A.mp4"] = "turntables\turntable_${k}_A.mp4"
}
$map["$F\anim\avatar_capsule_teal_smooth_hp\showcase_avatar_capsule_teal_smooth_hp_B.mp4"] = "animation\showcase_avatar_capsule_teal_smooth_hp_B.mp4"
$map["$F\anim\avatar_triangle_coral_smooth_hp\showcase_avatar_triangle_coral_smooth_hp_B.mp4"] = "animation\showcase_avatar_triangle_coral_smooth_hp_B.mp4"
$map["$F\anim\avatar_flower_purple_smooth_hp\showcase_avatar_flower_purple_smooth_hp_B.mp4"] = "animation\showcase_avatar_flower_purple_smooth_hp_B.mp4"
$map["$V\iterations.md"] = "iterations.md"
$map["$V\validation\validation_avatar.json"] = "validation_results.json"
$map["$V\validation\regression_results.json"] = "regression_results.json"
$map["$V\validation\contracts_validation.json"] = "contracts_validation.json"
$map["$V\validation\silhouette_metrics.json"] = "silhouette_metrics.json"
$map["$V\validation\blender_lock_test.json"] = "blender_lock_test.json"
$map["$V\validation\hashes_before_t03.json"] = "hashes_before_t03.json"
$map["$V\validation\hashes_after_t03.json"] = "hashes_after_t03.json"
$map["$V\validation\regression_validate_golden.json"] = "regression_validate_golden.json"
foreach ($k in @("capsule", "rounded_triangle", "flower")) { $map["$root\source\bodies\contracts\body_$k.contract.json"] = "body-specs\body_$k.contract.json" }
$map["$root\docs\specifications\data\body_batch1_analysis.json"] = "body-specs\body_batch1_analysis.json"
$map["$root\docs\architecture\runtime-integration-handoff.md"] = "runtime-integration-handoff.md"
foreach ($k in $map.Keys) {
  if (Test-Path $k) { Copy-Item $k "$P\$($map[$k])" -Force; "copied $($map[$k])" } else { "MISSING SOURCE $k" }
}
