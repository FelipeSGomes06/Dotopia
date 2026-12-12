#!/usr/bin/env bash
# Render-based facial regression (Phase 2 T02; Phase 3 T01 adds the Batch I bodies). One Blender at a time.
#   FACE_REG_OUT=<dir> scripts/validate/run_face_regression.sh [all|t02]
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
O=${FACE_REG_OUT:-$(C:/Python314/python.exe scripts/lib/dotopia/outputs.py previews)/face_regression}
run() { "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/validate/face_regression.py -- "$O/$2" "${@:3}" 2>&1 | grep -E "FACE_REGRESSION|Error|Traceback"; }
run preset_pixie preset_pixie_B --variant B
run avatar_sphere_white_smooth avatar_sphere_white_smooth_B --variant B
run preset_pixie preset_pixie_A --variant A --frames 105:128,268:291 --res 384
# archived Phase 2 T01 composition: the test must FAIL here (it reproduces the reported fragmentation)
run pixie_golden task01_pixie_golden_B --variant B
if [ "${1:-all}" = "all" ]; then
  for c in avatar_capsule_white_smooth avatar_triangle_white_smooth avatar_flower_white_smooth \
           avatar_capsule_magenta_fuzzy_relaxed avatar_triangle_blue_fuzzy_relaxed avatar_flower_pink_fuzzy_relaxed \
           avatar_frog_white_smooth avatar_heart_white_smooth avatar_butterfly_white_smooth \
           avatar_frog_yellow_fuzzy_relaxed avatar_heart_coral_fuzzy_relaxed avatar_butterfly_cyan_fuzzy_relaxed \
           avatar_rosette_white_smooth avatar_polygon_white_smooth avatar_diamond_white_smooth \
           avatar_rosette_purple_fuzzy_relaxed avatar_polygon_lime_fuzzy_relaxed avatar_diamond_cyan_fuzzy_relaxed; do
    run $c ${c}_B --variant B
  done
fi
echo FACE_REGRESSION_DONE
