#!/usr/bin/env bash
# Phase 3 · T01 production chain after avatar_components (one Blender at a time; each process takes the job lock).
#   scripts/run_phase3_t01.sh [from_step]
# Steps: 1 compose · 2 reference crops · 3 silhouette metrics · 4 final renders · 5 face regression ·
#        6 Phase 1 regression · 7 contracts · 8 GLB export · 9 validate_avatar · 10 sheets
cd "$(dirname "$0")/.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
PY=/c/Python314/python.exe
L=previews/phase-03-bodies/logs
mkdir -p $L
FROM=${1:-1}
s() { [ "$1" -ge "$FROM" ]; }
log() { echo "STEP $1 $(date +%H:%M:%S) $2"; }
s 1 && { log 1 compose; "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo all > $L/s1_compose.log 2>&1; grep -cE "^CLEARANCE PASS" $L/s1_compose.log; grep -E "CLEARANCE FAIL|Traceback" $L/s1_compose.log | head -3; }
s 2 && { log 2 crops; "$BL" -b --factory-startup --python scripts/render/crop_references.py > $L/s2_crops.log 2>&1; grep -c CROPPED $L/s2_crops.log; }
s 3 && { log 3 silhouette; "$BL" -b --factory-startup --python scripts/validate/body_silhouette_metrics.py > $L/s3_silhouette.log 2>&1; grep -E "SILHOUETTE|Traceback|Error" $L/s3_silhouette.log | cut -c1-300; }
s 4 && { log 4 renders; bash scripts/render/render_bodies_final.sh all > $L/s4_renders.log 2>&1; grep -c RENDERED $L/s4_renders.log; grep -E "Traceback|Error" $L/s4_renders.log | head -3; }
s 5 && { log 5 face_regression; bash scripts/validate/run_face_regression.sh all > $L/s5_face.log 2>&1; grep -E "FACE_REGRESSION|Traceback" $L/s5_face.log | cut -c1-200; }
s 6 && { log 6 phase1; bash scripts/validate/run_phase1_regression.sh > $L/s6_phase1.log 2>&1; tail -2 $L/s6_phase1.log; }
s 7 && { log 7 contracts; $PY scripts/validate/validate_contracts.py > $L/s7_contracts.log 2>&1; cat $L/s7_contracts.log | cut -c1-160; }
s 8 && { log 8 glb; "$BL" -b --factory-startup --python scripts/export/export_avatar_glb.py > $L/s8_glb.log 2>&1; grep -c GLB_EXPORTED $L/s8_glb.log; grep -E "Traceback|Error" $L/s8_glb.log | head -3; }
s 9 && { log 9 validate; "$BL" -b --factory-startup --python scripts/validate/validate_avatar.py > $L/s9_validate.log 2>&1; grep -E "^FAIL|AVATAR_VALIDATION|Traceback" $L/s9_validate.log | cut -c1-250; }
s 10 && { log 10 sheets; powershell -NoProfile -ExecutionPolicy Bypass -File scripts/render/make_body_sheets.ps1 > $L/s10_sheets.log 2>&1; cat $L/s10_sheets.log | cut -c1-200; }
echo PHASE3_T01_CHAIN_DONE
