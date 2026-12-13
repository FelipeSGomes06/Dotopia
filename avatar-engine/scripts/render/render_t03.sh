#!/usr/bin/env bash
# Phase 3 · T03 evidence renders (one Blender at a time; each process takes the job lock). Outputs: active task folder.
#   scripts/render/render_t03.sh [stills|faces|anim|all]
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
KEYS=${KEYS:-frog heart butterfly}
declare -A WHITE=([frog]=avatar_frog_white_smooth [heart]=avatar_heart_white_smooth [butterfly]=avatar_butterfly_white_smooth)
declare -A HP=([frog]=avatar_frog_lime_smooth_hp [heart]=avatar_heart_pink_smooth_hp [butterfly]=avatar_butterfly_blue_smooth_hp)
declare -A FZ=([frog]=avatar_frog_teal_fuzzy [heart]=avatar_heart_magenta_fuzzy [butterfly]=avatar_butterfly_purple_fuzzy)
declare -A RX=([frog]=avatar_frog_yellow_fuzzy_relaxed [heart]=avatar_heart_coral_fuzzy_relaxed [butterfly]=avatar_butterfly_cyan_fuzzy_relaxed)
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
if [ "$MODE" = faces ] || [ "$MODE" = all ]; then
  # existing bodies whose faces changed in T03 (sub-mm lift / correctives): fresh neutral views for the collection sheet
  r avatar_sphere_white_smooth --out $O/contact/sphere --variant A --res 640 --views front,three_quarter
  r avatar_bunny_lime_smooth --out $O/contact/bunny --variant A --res 640 --views front,three_quarter --recolor color_white
  r avatar_capsule_white_smooth --out $O/contact/capsule --variant A --res 640 --views front,three_quarter
  r avatar_flower_white_smooth --out $O/contact/flower --variant A --res 640 --views front,three_quarter
  # existing bodies whose faces changed: capsule / flower now carry corrective morphs (wider limits)
  for c in capsule:avatar_capsule_white_smooth flower:avatar_flower_white_smooth; do
    k=${c%%:*}; n=${c#*:}
    for g in "ul:-20,20" "dr:20,-20"; do
      gn=${g%%:*}; v=${g#*:}
      r $n --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --gaze $v --prefix B_gaze_${gn}_
    done
  done
fi
if [ "$MODE" = anim ] || [ "$MODE" = all ]; then
  for k in $KEYS; do
    r ${WHITE[$k]} --out $O/turntable/$k --variant A --res 384 --turntable 36 --fps 12 --video turntable_${k}_A.mp4
    r ${HP[$k]} --out $O/anim/${HP[$k]} --variant B --res 448 --anim 1:360:2 --video showcase_${HP[$k]}_B.mp4
  done
fi
echo T03_RENDERS_DONE
