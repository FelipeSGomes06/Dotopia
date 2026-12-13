#!/usr/bin/env bash
# Phase 4 · T01 — REPRESENTATIVE small-size validation (Breno's decision, option B, 2026-12-11) + final regression.
# Replaces step 6 of run_phase4_t01.sh for this delivery; finished renders are NOT repeated (--remeasure).
#   scripts/run_phase4_t01_sample.sh [from_step]      steps: 1 remeasure finished runs · 2 style renders redone
#   (beauty, runtime, expr, gaze: the CRLF lists broke them on 2026-12-11) + face regression of the style matrix ·
#   3 remaining oval bodies · 4 style sample · 5 final regression + seals (run_phase4_t01.sh 7)
# Style sample (16 of 33): {sphere, heart, triangle, frog} x {round, dot, vertical_pupil} (12 representative) +
# the combinations with a provisional-float (> 1.5 mm) gate failure or a triangle-centroid clearance < 0.5 mm that are
# not in the 12: round/VP bunny, round/VP diamond. The other 17 combinations are documented as NOT tested here
# (coverage resumes in the cosmetics consolidation and Phase 6 — Customization & QA).
cd "$(dirname "$0")/.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
P=$(C:/Python314/python.exe -c "import os,sys;sys.path.insert(0,\"scripts/lib/dotopia\");import outputs;print(os.path.relpath(outputs.PREVIEWS).replace(os.sep,\"/\"))")
W=$(pwd -W)
L=$P/logs
mkdir -p $L
FROM=${1:-1}
s() { [ "$1" -ge "$FROM" ]; }
log() { echo "STEP $1 $(date +%H:%M:%S) $2"; }
M=scripts/validate/face_small_size_mask.py
run() {   # run COMP OUTDIR LOGNAME [extra args]
  local c=$1 o=$2 n=$3; shift 3
  "$BL" -b --factory-startup source/composites/$c.blend --python $M -- "$W/$P/small_size_mask/$o" "$@" > $L/$n.log 2>&1
  grep -E "^SMALL_SIZE_MASK|REMEASURE_MISSING|Traceback" $L/$n.log | cut -c1-220
}
s 1 && { log 1 remeasure
  for ctl in none missing flicker fragmented; do run avatar_sphere_white_smooth controls/sphere_$ctl smallm_ctl_$ctl --control $ctl --remeasure; done
  for c in avatar_polygon_white_smooth avatar_bunny_lime_smooth avatar_capsule_white_smooth; do run $c $c smallm_$c --remeasure; done; }
s 2 && { log 2 style_renders_and_face_regression
  for part in beauty runtime expr gaze; do bash scripts/render/render_t01.sh $part > $L/s4_renders_$part.log 2>&1
    echo "$part $(grep -c RENDERED $L/s4_renders_$part.log) $(grep -cE 'MISSING_COMPOSITE|Traceback|Error' $L/s4_renders_$part.log)"; done
  SKIP=1,2,3,4,6,7,8 bash scripts/run_phase4_t01.sh 5 | grep -v PHASE4_T01_CHAIN_DONE; }
s 3 && { log 3 oval_bodies
  for c in avatar_triangle_white_smooth avatar_flower_white_smooth avatar_frog_white_smooth avatar_heart_white_smooth \
           avatar_butterfly_white_smooth avatar_rosette_white_smooth avatar_diamond_white_smooth; do run $c $c smallm_$c; done; }
s 4 && { log 4 style_sample
  for c in eyes_round__sphere_white_smooth eyes_dot__sphere_yellow_smooth eyes_vertical_pupil__sphere_coral_smooth \
           eyes_round__heart_coral_smooth eyes_dot__heart_magenta_smooth eyes_vertical_pupil__heart_pink_smooth \
           eyes_round__triangle_yellow_smooth eyes_dot__triangle_coral_smooth eyes_vertical_pupil__triangle_magenta_smooth \
           eyes_round__frog_teal_smooth eyes_dot__frog_cyan_smooth eyes_vertical_pupil__frog_white_smooth \
           eyes_round__bunny_pink_smooth eyes_vertical_pupil__bunny_purple_smooth \
           eyes_round__diamond_white_smooth eyes_vertical_pupil__diamond_teal_smooth; do run $c $c smallm_$c; done; }
s 5 && bash scripts/run_phase4_t01.sh 7
echo PHASE4_T01_SAMPLE_DONE
