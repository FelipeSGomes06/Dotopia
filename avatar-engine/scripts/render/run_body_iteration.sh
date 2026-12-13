#!/usr/bin/env bash
# Phase 3 · T01 artistic iteration loop for ONE or more new bodies (no full-catalog renders):
#   compose the white smooth composition of each body, render A (studio) front/left/back/three_quarter.
#   scripts/render/run_body_iteration.sh iter-01 capsule,rounded_triangle,flower
set -e
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
IT=$1; KEYS=${2:-capsule,rounded_triangle,flower}
declare -A COMP=([capsule]=avatar_capsule_white_smooth [rounded_triangle]=avatar_triangle_white_smooth [flower]=avatar_flower_white_smooth)
for k in ${KEYS//,/ }; do
  c=${COMP[$k]}
  "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo $c 2>&1 | grep -E "COMPOSED|CLEARANCE|Error|Traceback" | cut -c1-200
  "$BL" -b --factory-startup source/composites/$c.blend --python scripts/render/render_avatar.py -- \
      --out previews/phase-03-bodies/$IT/$k --variant A --res 512 --views front,left,back,three_quarter 2>&1 | grep -E "RENDERED|Error|Traceback" | cut -c1-200
done
echo ITERATION_DONE $IT
