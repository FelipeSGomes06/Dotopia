#!/usr/bin/env bash
# Phase 3 · T04 evidence renders (one Blender at a time; each process takes the job lock). Outputs: active task folder.
#   scripts/render/render_t04.sh [stills|frog|faces|anim|all]
# New in T04: body_rosette, body_rounded_polygon, body_rounded_diamond (full evidence set per body, same as T03) +
# the corrected frog (runtime body refined under the eyes; face rebuilt): contact, gaze, turntable, showcase.
# Unchanged bodies (sphere, bunny, capsule, triangle, flower, heart, butterfly): renders reused from sealed folders.
# --- T03 header (kept for history) ---
# New in T03: body_frog, body_heart, body_butterfly (full Batch I evidence set per body) + facial changes on existing
# bodies (capsule / flower: corrective gaze morphs and wider limits; sphere / bunny: dense clearance + closed-line tip —
# their before/after frames come from the face regression of T02 (sealed) and T03). Unchanged renders (sphere, bunny,
# capsule, triangle, flower neutral views) are reused from the sealed T01/T02 folders by the sheet script.
set -e
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
O=$(C:/Python314/python.exe -c "import os,sys;sys.path.insert(0,\"scripts/lib/dotopia\");import outputs;print(os.path.relpath(outputs.PREVIEWS).replace(os.sep,\"/\"))")/final
r() { "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/render/render_avatar.py -- "${@:2}" 2>&1 | grep -E "RENDERED|Error|Traceback" | cut -c1-200; }
MODE=${1:-all}
KEYS=${KEYS:-rosette rounded_polygon rounded_diamond}
declare -A WHITE=([frog]=avatar_frog_white_smooth [rosette]=avatar_rosette_white_smooth [rounded_polygon]=avatar_polygon_white_smooth [rounded_diamond]=avatar_diamond_white_smooth)
declare -A HP=([frog]=avatar_frog_lime_smooth_hp [rosette]=avatar_rosette_teal_smooth_hp [rounded_polygon]=avatar_polygon_yellow_smooth_hp [rounded_diamond]=avatar_diamond_magenta_smooth_hp)
declare -A FZ=([frog]=avatar_frog_teal_fuzzy [rosette]=avatar_rosette_coral_fuzzy [rounded_polygon]=avatar_polygon_blue_fuzzy [rounded_diamond]=avatar_diamond_yellow_fuzzy)
declare -A RX=([frog]=avatar_frog_yellow_fuzzy_relaxed [rosette]=avatar_rosette_purple_fuzzy_relaxed [rounded_polygon]=avatar_polygon_lime_fuzzy_relaxed [rounded_diamond]=avatar_diamond_cyan_fuzzy_relaxed)
if [ "$MODE" = stills ] || [ "$MODE" = all ]; then
  for k in $KEYS; do
    r ${WHITE[$k]} --out $O/contact/$k --variant A --res 640 --views front,three_quarter,left,back
    r ${WHITE[$k]} --out $O/contact/$k --variant B --res 640 --views front,three_quarter,left --prefix B_
    r ${WHITE[$k]} --out $O/topology/$k --variant A --res 640 --views front,three_quarter --wire --prefix A_wire_
    r ${WHITE[$k]} --out $O/topology/$k --variant B --res 640 --views front,three_quarter --wire --prefix B_wire_
    for c in ${WHITE[$k]} ${HP[$k]} ${FZ[$k]} ${RX[$k]}; do
      F=""; case $c in *fuzzy*) F="--fibres";; esac
      r $c --out $O/materials/$c --variant A --res 512 --views front,three_quarter $F
      r $c --out $O/materials/$c --variant B --res 512 --views front,three_quarter --prefix B_
    done
    r ${WHITE[$k]} --out $O/modular/$k --variant B --res 384 --views front --recolors color_coral,color_blue,color_lime,color_purple,color_yellow --prefix B_
    r ${HP[$k]} --out $O/attach/$k --variant A --res 512 --views front,left,back,three_quarter
    r ${HP[$k]} --out $O/attach/$k --variant B --res 512 --views front,left,three_quarter --prefix B_
    # gaze: values beyond the body limits clamp to its table; with vs without the corrective morphs
    for g in "ul:-20,20" "dr:20,-20" "l:-20,0" "u:0,20"; do
      n=${g%%:*}; v=${g#*:}
      r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --gaze $v --prefix B_gaze_${n}_
    done
    r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --gaze -20,20 --prefix B_rigid_ul_ --no-correctives
    r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --prefix B_rest_
  done
fi
if [ "$MODE" = frog ] || [ "$MODE" = all ]; then
  # corrected frog: neutral views, gaze extremes with/without correctives, relaxed fuzzy
  k=frog
  r ${WHITE[$k]} --out $O/contact/$k --variant A --res 640 --views front,three_quarter,left,back
  r ${WHITE[$k]} --out $O/contact/$k --variant B --res 640 --views front,three_quarter,left --prefix B_
  for g in "ul:-20,20" "dr:20,-20" "l:-20,0" "u:0,20"; do
    n=${g%%:*}; v=${g#*:}
    r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --gaze $v --prefix B_gaze_${n}_
  done
  r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --prefix B_rest_
  r ${RX[$k]} --out $O/materials/${RX[$k]} --variant A --res 512 --views front,three_quarter --fibres
fi
if [ "$MODE" = anim ] || [ "$MODE" = all ]; then
  for k in $KEYS frog; do
    r ${WHITE[$k]} --out $O/turntable/$k --variant A --res 384 --turntable 36 --fps 12 --video turntable_${k}_A.mp4
    r ${HP[$k]} --out $O/anim/${HP[$k]} --variant B --res 448 --anim 1:360:2 --video showcase_${HP[$k]}_B.mp4
  done
fi
echo T04_RENDERS_DONE
