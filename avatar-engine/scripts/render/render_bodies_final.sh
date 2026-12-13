#!/usr/bin/env bash
# Phase 3 · T01 final evidence renders for the Batch I bodies. ONE Blender at a time (each process takes the job lock).
#   scripts/render/render_bodies_final.sh [stills|anim|all]
set -e
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
O=previews/phase-03-bodies/final
r() { "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/render/render_avatar.py -- "${@:2}" 2>&1 | grep -E "RENDERED|Error|Traceback" | cut -c1-200; }
MODE=${1:-all}
declare -A WHITE=([capsule]=avatar_capsule_white_smooth [rounded_triangle]=avatar_triangle_white_smooth [flower]=avatar_flower_white_smooth)
declare -A HP=([capsule]=avatar_capsule_teal_smooth_hp [rounded_triangle]=avatar_triangle_coral_smooth_hp [flower]=avatar_flower_purple_smooth_hp)
declare -A FZ=([capsule]=avatar_capsule_cyan_fuzzy [rounded_triangle]=avatar_triangle_yellow_fuzzy [flower]=avatar_flower_lime_fuzzy)
declare -A RX=([capsule]=avatar_capsule_magenta_fuzzy_relaxed [rounded_triangle]=avatar_triangle_blue_fuzzy_relaxed [flower]=avatar_flower_pink_fuzzy_relaxed)
if [ "$MODE" != anim ]; then
  # 00 contact sheet: 5 bodies, white smooth (bunny = lime smooth composition recoloured to white)
  r avatar_sphere_white_smooth --out $O/contact/sphere --variant A --res 640 --views front,three_quarter
  r avatar_bunny_lime_smooth --out $O/contact/bunny --variant A --res 640 --views front,three_quarter --recolor color_white
  for k in capsule rounded_triangle flower; do
    r ${WHITE[$k]} --out $O/contact/$k --variant A --res 640 --views front,three_quarter,left,back
    r ${WHITE[$k]} --out $O/contact/$k --variant B --res 640 --views front,three_quarter,left --prefix B_
    # 06 topology: source (A) and runtime (B) wireframes
    r ${WHITE[$k]} --out $O/topology/$k --variant A --res 640 --views front,three_quarter --wire --prefix A_wire_
    r ${WHITE[$k]} --out $O/topology/$k --variant B --res 640 --views front,three_quarter --wire --prefix B_wire_
    # 07 materials: 4 compositions, studio A (fuzzy with promo fibres) and runtime B
    for c in ${WHITE[$k]} ${HP[$k]} ${FZ[$k]} ${RX[$k]}; do
      F=""; case $c in *fuzzy*) F="--fibres";; esac
      r $c --out $O/materials/$c --variant A --res 512 --views front,three_quarter $F
      r $c --out $O/materials/$c --variant B --res 512 --views front,three_quarter --prefix B_
    done
    # 08 modular: same body, same material definition, other catalog colours
    r ${WHITE[$k]} --out $O/modular/$k --variant B --res 384 --views front --recolors color_coral,color_blue,color_lime,color_purple,color_yellow --prefix B_
    # 09 attachments: headphones from 4 views, studio and runtime
    r ${HP[$k]} --out $O/attach/$k --variant A --res 512 --views front,left,back,three_quarter
    r ${HP[$k]} --out $O/attach/$k --variant B --res 512 --views front,left,three_quarter --prefix B_
    # gaze extremes (values beyond the limits clamp to the body table: capsule/triangle 4°/3°, flower 6°/4°) — runtime close-up, front + grazing
    r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --gaze -20,20 --prefix B_gaze_ul_
    r ${WHITE[$k]} --out $O/gaze/$k --variant B --res 512 --views front,three_quarter --gaze 20,-20 --prefix B_gaze_dr_
  done
fi
if [ "$MODE" != stills ]; then
  for k in capsule rounded_triangle flower; do
    r ${WHITE[$k]} --out $O/turntable/$k --variant A --res 384 --turntable 36 --fps 12 --video turntable_${k}_A.mp4
    r ${HP[$k]} --out $O/anim/${HP[$k]} --variant B --res 448 --anim 1:360:2 --video showcase_${HP[$k]}_B.mp4
  done
fi
echo BODY_FINAL_RENDERS_DONE
