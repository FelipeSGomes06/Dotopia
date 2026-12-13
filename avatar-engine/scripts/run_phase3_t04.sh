#!/usr/bin/env bash
# Phase 3 · T04 production chain after avatar_components (one Blender at a time; each process takes the job lock).
# All outputs go to the ACTIVE task folders (scripts/lib/dotopia/outputs.py; sealed folders are refused).
#   scripts/run_phase3_t04.sh [from_step]          SKIP=3,10 skips steps
# Steps: 1 compose · 2 hashes · 3 renders · 4 face regression 512 px · 5 Phase 1 regression · 6 contracts ·
#        7 GLB export · 8 silhouette metrics · 9 dense gaze · 10 small sizes · 11 surface inspection ·
#        12 validate_avatar · 13 collect regression · 14 seal verification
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
HT=$(cat $P/validation/hash_targets.txt)
s 1 && { log 1 compose; "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo all > $L/s1_compose.log 2>&1; grep -cE "^CLEARANCE PASS" $L/s1_compose.log; grep -E "CLEARANCE FAIL|Traceback" $L/s1_compose.log | head -3; }
s 2 && { log 2 hashes; "$BL" -b --factory-startup --python scripts/validate/hash_components.py -- "$W/$P/validation/hashes_after_p3t04.json" $HT \
           source/bodies/body_frog.blend source/bodies/body_rosette.blend source/bodies/body_rounded_polygon.blend \
           source/bodies/body_rounded_diamond.blend source/faces/face__frog.blend source/faces/face__rosette.blend \
           source/faces/face__rounded_polygon.blend source/faces/face__rounded_diamond.blend > $L/s2_hashes.log 2>&1; grep HASHED $L/s2_hashes.log; }
s 3 && { log 3 renders; bash scripts/render/render_t04.sh all > $L/s3_renders.log 2>&1; grep -c RENDERED $L/s3_renders.log; grep -E "Traceback|Error" $L/s3_renders.log | head -3; }
s 4 && { log 4 face_regression; bash scripts/validate/run_face_regression.sh all > $L/s4_face.log 2>&1; grep -E "FACE_REGRESSION|Traceback" $L/s4_face.log | cut -c1-200; }
s 5 && { log 5 phase1; bash scripts/validate/run_phase1_regression.sh > $L/s5_phase1.log 2>&1; tail -2 $L/s5_phase1.log; }
s 6 && { log 6 contracts; $PY scripts/validate/validate_contracts.py > $L/s6_contracts.log 2>&1; cut -c1-160 $L/s6_contracts.log; }
s 7 && { log 7 glb; "$BL" -b --factory-startup --python scripts/export/export_avatar_glb.py > $L/s7_glb.log 2>&1; grep -c GLB_EXPORTED $L/s7_glb.log; grep -E "Traceback|Error" $L/s7_glb.log | head -3; }
s 8 && { log 8 silhouette; "$BL" -b --factory-startup --python scripts/validate/body_silhouette_metrics.py -- --bodies capsule,rounded_triangle,flower,frog,heart,butterfly,rosette,rounded_polygon,rounded_diamond > $L/s8_silhouette.log 2>&1; grep -E "^SILHOUETTE|Traceback" $L/s8_silhouette.log | cut -c1-200; }
s 9 && { log 9 dense_gaze; "$BL" -b --factory-startup --python scripts/validate/validate_gaze_correctives.py -- "$W/$P/gaze/dense_t04.json" \
           rosette@avatar_rosette_white_smooth rounded_polygon@avatar_polygon_white_smooth rounded_diamond@avatar_diamond_white_smooth \
           frog@avatar_frog_white_smooth heart@avatar_heart_white_smooth butterfly@avatar_butterfly_white_smooth \
           capsule@avatar_capsule_white_smooth flower@avatar_flower_white_smooth rounded_triangle@avatar_triangle_white_smooth \
           sphere@avatar_sphere_white_smooth bunny@avatar_bunny_lime_smooth > $L/s9_dense.log 2>&1; grep -E "GAZEVAL|Traceback" $L/s9_dense.log | cut -c1-300; }
s 10 && { log 10 small_sizes; for c in avatar_rosette_white_smooth avatar_polygon_white_smooth avatar_diamond_white_smooth avatar_frog_white_smooth avatar_sphere_white_smooth; do
           "$BL" -b --factory-startup source/composites/$c.blend --python scripts/validate/face_small_size.py -- "$W/$P/small_size/$c" > $L/small_$c.log 2>&1
           grep -E "^SMALL_SIZE|Traceback" $L/small_$c.log; done; $PY scripts/validate/summarise_small_size.py; }
s 11 && { log 11 surface; "$BL" -b --factory-startup --python scripts/render/render_surface_inspection.py -- "$W/$P/surface_inspection" rosette rounded_polygon rounded_diamond frog > $L/s11_surface.log 2>&1; grep -c SURFACE_INSPECTION $L/s11_surface.log; }
s 12 && { log 12 validate; "$BL" -b --factory-startup --python scripts/validate/validate_avatar.py > $L/s12_validate.log 2>&1; grep -E "^FAIL|AVATAR_VALIDATION|Traceback" $L/s12_validate.log | cut -c1-250; }
s 13 && { log 13 regression; $PY scripts/validate/collect_regression.py; }
s 14 && { log 14 seals; $PY scripts/lib/dotopia/outputs.py verify-all | tail -1; }
echo PHASE3_T04_CHAIN_DONE
