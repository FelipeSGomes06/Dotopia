#!/usr/bin/env bash
# Phase 4 · T01 chain after the style build (avatar_components.py -- --eye-styles round,dot,vertical_pupil).
# One Blender at a time (job lock). Outputs: ACTIVE task folders (DOTOPIA_TASK, default phase-04/task-01).
#   scripts/run_phase4_t01.sh [from_step]     SKIP=4,5 skips steps
# Steps: 1 compose styles · 2 GLB (styles) · 3 validate styles (+GLB) · 4 renders · 5 face regression (style matrix) ·
#        6 small sizes mask (controls, 11 oval, style matrix) · 7 full regression (validate_avatar, face regression,
#        phase 1, contracts, dense gaze) · 8 seals
cd "$(dirname "$0")/.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
PY=/c/Python314/python.exe
P=$(C:/Python314/python.exe -c "import os,sys;sys.path.insert(0,\"scripts/lib/dotopia\");import outputs;print(os.path.relpath(outputs.PREVIEWS).replace(os.sep,\"/\"))")
W=$(pwd -W)
L=$P/logs
mkdir -p $L
FROM=${1:-1}
s() { [ "$1" -ge "$FROM" ] && [[ ",${SKIP:-}," != *",$1,"* ]]; }
log() { echo "STEP $1 $(date +%H:%M:%S) $2"; }
s 1 && { log 1 compose; "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo styles > $L/s1_compose.log 2>&1; grep -cE "^CLEARANCE PASS" $L/s1_compose.log; grep -E "CLEARANCE FAIL|Traceback" $L/s1_compose.log | head -3; }
s 2 && { log 2 glb; "$BL" -b --factory-startup --python scripts/export/export_avatar_glb.py -- --eye-styles > $L/s2_glb.log 2>&1; grep -c GLB_EXPORTED $L/s2_glb.log; grep -E "Traceback|Error" $L/s2_glb.log | head -3; }
s 3 && { log 3 validate_styles; "$BL" -b --factory-startup --python scripts/validate/validate_avatar.py -- --eye-styles all --glb > $L/s3_validate_styles.log 2>&1; grep -E "EYE_STYLE_VALIDATION|Traceback" $L/s3_validate_styles.log | cut -c1-250; }
s 4 && { log 4 renders; bash scripts/render/render_t01.sh all > $L/s4_renders.log 2>&1; grep -c RENDERED $L/s4_renders.log; grep -E "Traceback|Error" $L/s4_renders.log | head -3; }
s 5 && { log 5 face_regression_styles; for c in $(tr -d "\r" < scripts/render/style_matrix.txt); do
           "$BL" -b --factory-startup source/composites/$c.blend --python scripts/validate/face_regression.py -- "$W/$P/face_regression/${c}_B" --variant B 2>&1 | grep -E "FACE_REGRESSION|Traceback" | cut -c1-200; done; }
s 6 && { log 6 small_sizes_mask
         for ctl in none missing flicker fragmented; do
           "$BL" -b --factory-startup source/composites/avatar_sphere_white_smooth.blend --python scripts/validate/face_small_size_mask.py -- "$W/$P/small_size_mask/controls/sphere_$ctl" --control $ctl > $L/smallm_ctl_$ctl.log 2>&1
           grep -E "^SMALL_SIZE_MASK|Traceback" $L/smallm_ctl_$ctl.log; done
         for c in avatar_polygon_white_smooth avatar_sphere_white_smooth avatar_bunny_lime_smooth avatar_capsule_white_smooth avatar_triangle_white_smooth avatar_flower_white_smooth avatar_frog_white_smooth avatar_heart_white_smooth avatar_butterfly_white_smooth avatar_rosette_white_smooth avatar_diamond_white_smooth $(tr -d "\r" < scripts/render/style_matrix.txt); do
           [ "$c" = avatar_sphere_white_smooth ] && continue   # = control 'none' (positive control)
           "$BL" -b --factory-startup source/composites/$c.blend --python scripts/validate/face_small_size_mask.py -- "$W/$P/small_size_mask/$c" > $L/smallm_$c.log 2>&1
           grep -E "^SMALL_SIZE_MASK|Traceback" $L/smallm_$c.log; done; }
s 7 && { log 7 regression
         bash scripts/validate/run_face_regression.sh all > $L/s7_face.log 2>&1; grep -c "PASS" $L/s7_face.log
         bash scripts/validate/run_phase1_regression.sh > $L/s7_phase1.log 2>&1; tail -2 $L/s7_phase1.log
         $PY scripts/validate/validate_contracts.py > $L/s7_contracts.log 2>&1; tail -2 $L/s7_contracts.log
         # silhouette metrics + validate_avatar LAST: validate_avatar reads the outputs of the steps above
         # (fix 2026-12-11: running it first reported 32 "output missing" failures)
         "$BL" -b --factory-startup --python scripts/validate/body_silhouette_metrics.py -- --bodies capsule,rounded_triangle,flower,frog,heart,butterfly,rosette,rounded_polygon,rounded_diamond > $L/s7_silhouette.log 2>&1
         "$BL" -b --factory-startup --python scripts/validate/validate_avatar.py > $L/s7_validate.log 2>&1; grep -E "AVATAR_VALIDATION|Traceback" $L/s7_validate.log | cut -c1-250; }
s 8 && { log 8 seals; $PY scripts/lib/dotopia/outputs.py verify-all | tail -1; }
echo PHASE4_T01_CHAIN_DONE
