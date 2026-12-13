#!/usr/bin/env bash
# Phase 4 · T02 production chain (complete eye collection + targeted facial refinement). One Blender at a time.
# Outputs: ACTIVE task folders (DOTOPIA_TASK, default phase-04/task-02). Stage times: <PREVIEWS>/logs/stage_times.csv.
#   scripts/run_phase4_t02.sh [from_step]     SKIP=4,5 skips steps
# Incremental (dependency-aware): eyes_dot is NOT rebuilt (its builder path — one-tone eye_patch/oval_patch, no outline,
# no closed depth, no half shape — is unchanged since T01; its T01 face files and records are reused). Round and VP are
# rebuilt (two-tone closed-state fix, split rim, boundary band, half shape) at their T01 limits (--reuse-limits).
# Steps: 1 rebuild Round/VP · 2 build winged/starry/ringed/half_lidded · 3 negative controls (T01 closed mapping) ·
#        4 compose (styles + diversity + controls) · 5 GLB (7 styles) · 6 validate styles (+GLB) · 7 renders ·
#        8 face regression (T02 matrix + T01 failing set + controls) · 9 small sizes (representative + controls) ·
#        10 final regression (face, phase 1, contracts, silhouette, validate_avatar LAST) · 11 seals
cd "$(dirname "$0")/.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
PY=/c/Python314/python.exe
P=$($PY -c "import os,sys;sys.path.insert(0,\"scripts/lib/dotopia\");import outputs;print(os.path.relpath(outputs.PREVIEWS).replace(os.sep,\"/\"))")
W=$(pwd -W)
L=$P/logs
mkdir -p $L
FROM=${1:-1}
TAG=${TAG:-all}   # log suffix for partial runs (BODIES=...)
ORDER=${BODIES:-sphere,frog,heart,rounded_triangle,butterfly,bunny,capsule,flower,rosette,rounded_polygon,rounded_diamond}
s() { [ "$1" -ge "$FROM" ] && [[ ",${SKIP:-}," != *",$1,"* ]]; }
T() { $PY scripts/lib/dotopia/stagetime.py "$@"; }
log() { echo "STEP $1 $(date +%H:%M:%S) $2"; }
AC=scripts/generate/avatar_components.py
# T02 recovery: done (style, body) builds are skipped (face file newer than the task start); one failing combination
# is logged + queued (logs/retry_queue.json) without aborting the batch; checkpoint after every build
SD=${SKIP_DONE---skip-done}
export DOTOPIA_PROGRESS_CMD="C:/Python314/python.exe scripts/validate/p4t02_progress.py"
P() { $PY scripts/validate/p4t02_progress.py > /dev/null; }
s 1 && { log 1 rebuild_two_tone; i=$(T start s1_rebuild_round_vp rebuild "Round+VP, reuse limits: $ORDER")
  "$BL" -b --factory-startup --python $AC -- --eye-styles round,vertical_pupil --bodies $ORDER --reuse-limits $SD > $L/s1_build_$TAG.log 2>&1
  T end $i "$(grep -c STYLE_BUILT $L/s1_build_$TAG.log) built"; grep -cE "^STYLE_BUILT" $L/s1_build_$TAG.log; grep -E "^STYLE_FAILED" $L/s1_build_$TAG.log; grep -E "Traceback|Error" $L/s1_build_$TAG.log | head -3; }
s 2 && { log 2 build_new_styles; i=$(T start s2_build_new generation "winged,starry,ringed,half_lidded: $ORDER")
  "$BL" -b --factory-startup --python $AC -- --eye-styles winged,starry,ringed,half_lidded --bodies $ORDER $SD > $L/s2_build_$TAG.log 2>&1
  T end $i "$(grep -c STYLE_BUILT $L/s2_build_$TAG.log) built"; grep -cE "^STYLE_BUILT" $L/s2_build_$TAG.log; grep -E "^STYLE_FAILED" $L/s2_build_$TAG.log; grep -E "Traceback|Error" $L/s2_build_$TAG.log | head -3; }
s 3 && { log 3 controls; i=$(T start s3_controls validation "negative controls: T01 closed mapping")
  "$BL" -b --factory-startup --python $AC -- --eye-styles round --bodies sphere --reuse-limits --face-variant t01closed > $L/s3_ctl_round.log 2>&1
  "$BL" -b --factory-startup --python $AC -- --eye-styles vertical_pupil --bodies capsule --reuse-limits --face-variant t01closed > $L/s3_ctl_vp.log 2>&1
  T end $i; grep -hE "^STYLE_BUILT|Traceback" $L/s3_ctl_*.log | cut -c1-120; }
s 4 && { log 4 compose; i=$(T start s4_compose generation "compose styles + div + controls")
  "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo styles > $L/s4_compose.log 2>&1
  "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo prefix:control_ > $L/s4_compose_ctl.log 2>&1
  T end $i "$(grep -c '^CLEARANCE PASS' $L/s4_compose.log) pass"; grep -cE "^CLEARANCE PASS" $L/s4_compose.log; grep -hE "CLEARANCE FAIL|Traceback" $L/s4_compose*.log | head -3; }
s 5 && { log 5 glb; i=$(T start s5_glb generation "GLB 7 styles")
  "$BL" -b --factory-startup --python scripts/export/export_avatar_glb.py -- --eye-styles > $L/s5_glb.log 2>&1
  T end $i "$(grep -c GLB_EXPORTED $L/s5_glb.log) glb"; grep -c GLB_EXPORTED $L/s5_glb.log; grep -E "Traceback|Error" $L/s5_glb.log | head -3; }
s 6 && { log 6 validate_styles; i=$(T start s6_validate_styles validation "validate_avatar --eye-styles all --glb")
  "$BL" -b --factory-startup --python scripts/validate/validate_avatar.py -- --eye-styles all --glb > $L/s6_validate_styles.log 2>&1
  T end $i "$(grep -E EYE_STYLE_VALIDATION $L/s6_validate_styles.log | cut -c1-80)"; grep -E "EYE_STYLE_VALIDATION|Traceback" $L/s6_validate_styles.log | cut -c1-250; }
s 7 && { log 7 renders; i=$(T start s7_renders rendering "render_t02.sh all")
  bash scripts/render/render_t02.sh all > $L/s7_renders.log 2>&1
  T end $i "$(grep -c RENDERED $L/s7_renders.log) renders"; grep -c RENDERED $L/s7_renders.log; grep -E "MISSING|Traceback|Error" $L/s7_renders.log | head -3; }
s 8 && { log 8 face_regression; i=$(T start s8_face_regression validation "T02 face regression matrix + controls")
  for c in $(tr -d "\r" < scripts/render/style_matrix_t02.txt) control_t01closed__round__sphere_white control_t01closed__vertical_pupil__capsule_cyan; do
    "$BL" -b --factory-startup source/composites/$c.blend --python scripts/validate/face_regression.py -- "$W/$P/face_regression/${c}_B" --variant B 2>&1 | grep -E "FACE_REGRESSION|Traceback" | cut -c1-200; done
  T end $i; }
s 9 && { log 9 small_sizes; i=$(T start s9_small_sizes validation "representative small-size set + controls")
  for ctl in none missing flicker fragmented; do
    "$BL" -b --factory-startup source/composites/avatar_sphere_white_smooth.blend --python scripts/validate/face_small_size_mask.py -- "$W/$P/small_size_mask/controls/sphere_$ctl" --control $ctl > $L/smallm_ctl_$ctl.log 2>&1
    grep -E "^SMALL_SIZE_MASK|Traceback" $L/smallm_ctl_$ctl.log | cut -c1-200; done
  for c in $(tr -d "\r" < scripts/render/small_size_t02.txt); do
    "$BL" -b --factory-startup source/composites/$c.blend --python scripts/validate/face_small_size_mask.py -- "$W/$P/small_size_mask/$c" > $L/smallm_$c.log 2>&1
    grep -E "^SMALL_SIZE_MASK|Traceback" $L/smallm_$c.log | cut -c1-200; done
  T end $i; }
s 10 && { log 10 final_regression; i=$(T start s10_final_regression validation "face, phase1, contracts, silhouette, validate_avatar")
  bash scripts/validate/run_face_regression.sh all > $L/s10_face.log 2>&1; grep -c "PASS" $L/s10_face.log
  bash scripts/validate/run_phase1_regression.sh > $L/s10_phase1.log 2>&1; tail -2 $L/s10_phase1.log
  $PY scripts/validate/validate_contracts.py > $L/s10_contracts.log 2>&1; tail -2 $L/s10_contracts.log
  "$BL" -b --factory-startup --python scripts/validate/body_silhouette_metrics.py -- --bodies capsule,rounded_triangle,flower,frog,heart,butterfly,rosette,rounded_polygon,rounded_diamond > $L/s10_silhouette.log 2>&1
  "$BL" -b --factory-startup --python scripts/validate/validate_avatar.py > $L/s10_validate.log 2>&1; grep -E "AVATAR_VALIDATION|Traceback" $L/s10_validate.log | cut -c1-250
  T end $i; }
s 11 && { log 11 seals; $PY scripts/lib/dotopia/outputs.py verify-all | tail -1; }
P
echo PHASE4_T02_CHAIN_DONE
