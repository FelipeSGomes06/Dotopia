#!/usr/bin/env bash
# Phase 4 · T01 renders (eye styles). One Blender at a time (render_avatar takes the job lock).
#   scripts/render/render_t01.sh [beauty|runtime|expr|gaze|div|videos|all]
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
P=$(C:/Python314/python.exe -c "import os,sys;sys.path.insert(0,\"scripts/lib/dotopia\");import outputs;print(os.path.relpath(outputs.PREVIEWS).replace(os.sep,\"/\"))")
W=$(pwd -W)
R() { [ -f "source/composites/$1.blend" ] || { echo "MISSING_COMPOSITE $1"; return; }; "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/render/render_avatar.py -- "${@:2}" 2>&1 | grep -E "Traceback|Error" | head -2; echo "RENDERED $1 $2 $3"; }
WHAT=${1:-all}
w() { [ "$WHAT" = all ] || [ "$WHAT" = "$1" ]; }
OVAL="avatar_sphere_white_smooth avatar_bunny_lime_smooth avatar_capsule_white_smooth avatar_triangle_white_smooth avatar_flower_white_smooth avatar_frog_white_smooth avatar_heart_white_smooth avatar_butterfly_white_smooth avatar_rosette_white_smooth avatar_polygon_white_smooth avatar_diamond_white_smooth"
if w oval; then for c in $OVAL; do R $c --out "$W/$P/final" --res 512 --views front,three_quarter --prefix oval__${c}_; done; fi
if w beauty; then for c in $(tr -d "\r" < scripts/render/style_comps.txt); do R $c --out "$W/$P/final" --res 512 --views front,three_quarter --prefix ${c}_; done; fi
if w runtime; then for c in $(tr -d "\r" < scripts/render/style_comps.txt); do R $c --out "$W/$P/runtime" --variant B --res 512 --views front,three_quarter --prefix ${c}_; done; fi
if w expr; then for c in $(tr -d "\r" < scripts/render/style_matrix.txt); do
  for st in "half:blink=0.5,blink_bulge=1" "closed:blink=1,blink_bulge=0" "line:blink=1,hide=0,relax_line=1,relax_vanish=0" \
            "mid:blink=1,hide=1,relax_line=0.5,relax_mid=0.5,relax_vanish=0" "relaxed:blink=1,hide=1,relax_line=0,relax_vanish=0"; do
    R $c --out "$W/$P/expr" --res 384 --views front --zoom 0.8,0.08 --shapes ${st#*:} --prefix ${c}_${st%%:*}_; done; done; fi
if w gaze; then for c in $(tr -d "\r" < scripts/render/style_matrix.txt); do
  L=$(C:/Python314/python.exe -c "import json,sys;d=json.load(open('$P/eye_styles.json',encoding='utf-8'));c='$c';k=c.split('__')[0]+'__'+{'triangle':'rounded_triangle','polygon':'rounded_polygon','diamond':'rounded_diamond'}.get(c.split('__')[1].split('_')[0],c.split('__')[1].split('_')[0]);l=d[k]['limits_deg'];print(l[0],l[1])")
  set -- $L
  for g in "yl:$1,0" "yr:-$1,0" "pu:0,$2" "pd:0,-$2" "corner:$1,$2"; do
    R $c --out "$W/$P/gaze" --res 384 --views front --zoom 0.8,0.08 --gaze ${g#*:} --prefix ${c}_${g%%:*}_; done
  R $c --out "$W/$P/gaze" --res 384 --views front --zoom 0.8,0.08 --gaze $1,$2 --shapes blink=0.5,blink_bulge=1 --prefix ${c}_cornerhalf_
  R $c --out "$W/$P/gaze" --res 384 --views front --zoom 0.8,0.08 --gaze $1,$2 --expr expr_relaxed_closed --prefix ${c}_cornerrelaxed_
done; fi
if w div; then for c in div_round__bunny_purple_fuzzy_hp div_dot__heart_pink_fuzzy div_vertical_pupil__capsule_teal_fuzzy_hp \
                       div_round__frog_lime_fuzzy_relaxed div_dot__rosette_yellow_smooth_hp div_vertical_pupil__diamond_magenta_fuzzy; do
  R $c --out "$W/$P/diversity" --res 512 --views front,three_quarter --prefix ${c}_; done; fi
if w videos; then for c in eyes_round__heart_coral_smooth eyes_dot__flower_purple_smooth eyes_vertical_pupil__rosette_yellow_smooth; do
  R $c --out "$W/$P/videos" --res 384 --anim 1:360:2 --video ${c%%__*}_showcase.mp4 --prefix ${c%%__*}_; done; fi
echo RENDER_T01_DONE
