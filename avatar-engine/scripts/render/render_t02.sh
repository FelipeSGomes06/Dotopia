#!/usr/bin/env bash
# Phase 4 · T02 renders. One Blender at a time (render_avatar takes the job lock).
#   scripts/render/render_t02.sh [beauty|runtime|expr|gaze|div|contrast|videos|all]
# Incremental: eyes_dot renders are NOT repeated (face unchanged since T01: the sealed T01 renders are the evidence).
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
P=$(C:/Python314/python.exe -c "import os,sys;sys.path.insert(0,\"scripts/lib/dotopia\");import outputs;print(os.path.relpath(outputs.PREVIEWS).replace(os.sep,\"/\"))")
W=$(pwd -W)
R() { [ -f "source/composites/$1.blend" ] || { echo "MISSING_COMPOSITE $1"; return; }; "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/render/render_avatar.py -- "${@:2}" 2>&1 | grep -E "Traceback|Error" | head -2; echo "RENDERED $1 $2 $3"; }
WHAT=${1:-all}
w() { [ "$WHAT" = all ] || [ "$WHAT" = "$1" ]; }
COMPS=$(tr -d "\r" < scripts/render/style_comps_t02.txt | grep -v "^eyes_dot__")
MATRIX=$(tr -d "\r" < scripts/render/style_matrix_t02.txt | grep -v "^eyes_dot__")
CONTROLS="control_t01closed__round__sphere_white control_t01closed__vertical_pupil__capsule_cyan eyes_vertical_pupil__capsule_cyan_smooth"
# LEAN=1 (default since the 2026-12-12 lean strategy): representative sets only. beauty stays complete (all-bodies matrix);
# runtime / expressions / gaze / contrast / diversity on representative bodies; videos at half the frames.
LEAN=${LEAN:-1}
NEWREP=$(tr -d "\r" < scripts/render/style_comps_t02.txt | grep -E "^eyes_(winged|starry|ringed|half_lidded)__(sphere|heart|frog)_")
NEWSH=$(echo "$NEWREP" | grep -vE "__frog_")
ANIM=1:360:2
if [ "$LEAN" = 1 ]; then
  RTSET="$NEWREP eyes_round__sphere_white_smooth eyes_round__heart_coral_smooth eyes_vertical_pupil__capsule_cyan_smooth eyes_vertical_pupil__frog_white_smooth"
  EXPRSET="$NEWSH eyes_round__sphere_white_smooth eyes_round__heart_coral_smooth eyes_vertical_pupil__capsule_cyan_smooth control_t01closed__round__sphere_white control_t01closed__vertical_pupil__capsule_cyan"
  TRANS="eyes_round__sphere_white_smooth eyes_vertical_pupil__capsule_cyan_smooth control_t01closed__round__sphere_white control_t01closed__vertical_pupil__capsule_cyan"
  GAZESET=$(echo "$NEWREP" | grep -E "__heart_"; tr -d "\r" < scripts/render/style_comps_t02.txt | grep -E "^eyes_(winged|starry|ringed|half_lidded)__triangle_"; echo eyes_round__sphere_white_smooth eyes_round__heart_coral_smooth eyes_round__triangle_yellow_smooth eyes_vertical_pupil__heart_pink_smooth)
  GAZEPOS="corner"
  DIVSET="div_winged__frog_pink_fuzzy_hp div_starry__heart_white_smooth div_ringed__butterfly_teal_fuzzy div_half_lidded__bunny_lime_fuzzy_hp div_starry__rosette_purple_fuzzy_relaxed div_ringed__triangle_yellow_smooth_hp"
  CONTRASTSET="eyes_round__sphere_white_smooth div_starry__heart_white_smooth eyes_ringed__heart_white_smooth eyes_round__capsule_blue_smooth"
  ANIM=1:360:4
fi

if w beauty; then for c in $COMPS; do R $c --out "$W/$P/final" --res 512 --views front,three_quarter --prefix ${c}_; done; fi
if w runtime; then for c in ${RTSET:-$COMPS}; do R $c --out "$W/$P/runtime" --variant B --res 512 --views front,three_quarter --prefix ${c}_; done; fi
if w expr; then for c in ${EXPRSET:-$MATRIX $CONTROLS}; do
  for st in "half:blink=0.5,blink_bulge=1" "closed:blink=1,blink_bulge=0" "line:blink=1,hide=0,relax_line=1,relax_vanish=0" \
            "mid:blink=1,hide=1,relax_line=0.5,relax_mid=0.5,relax_vanish=0" "relaxed:blink=1,hide=1,relax_line=0,relax_vanish=0"; do
    case "${st%%:*}" in line|mid) [ "$LEAN" = 1 ] && [[ " $TRANS " != *" $c "* ]] && continue;; esac
    R $c --out "$W/$P/expr" --res 384 --views front,three_quarter --zoom 0.8,0.08 --shapes ${st#*:} --prefix ${c}_${st%%:*}_; done; done; fi
if w gaze; then for c in ${GAZESET:-$MATRIX}; do
  L=$(C:/Python314/python.exe -c "import json,sys;d=json.load(open('$P/eye_styles.json',encoding='utf-8'));c='$c';k=c.split('__')[0]+'__'+{'triangle':'rounded_triangle','polygon':'rounded_polygon','diamond':'rounded_diamond'}.get(c.split('__')[1].split('_')[0],c.split('__')[1].split('_')[0]);l=d[k]['limits_deg'];print(l[0],l[1])")
  set -- $L
  for g in "yl:$1,0" "yr:-$1,0" "pu:0,$2" "pd:0,-$2" "corner:$1,$2"; do
    [ -n "$GAZEPOS" ] && [ "${g%%:*}" != "$GAZEPOS" ] && continue
    R $c --out "$W/$P/gaze" --res 384 --views front --zoom 0.8,0.08 --gaze ${g#*:} --prefix ${c}_${g%%:*}_; done
  R $c --out "$W/$P/gaze" --res 384 --views front --zoom 0.8,0.08 --gaze $1,$2 --shapes blink=0.5,blink_bulge=1 --prefix ${c}_cornerhalf_
  [ "$LEAN" = 1 ] || R $c --out "$W/$P/gaze" --res 384 --views front --zoom 0.8,0.08 --gaze $1,$2 --expr expr_relaxed_closed --prefix ${c}_cornerrelaxed_
done; fi
if w div; then for c in ${DIVSET:-div_round__bunny_purple_fuzzy_hp div_vertical_pupil__capsule_teal_fuzzy_hp div_round__frog_lime_fuzzy_relaxed div_vertical_pupil__diamond_magenta_fuzzy div_winged__frog_pink_fuzzy_hp div_starry__heart_white_smooth div_ringed__butterfly_teal_fuzzy div_half_lidded__bunny_lime_fuzzy_hp div_starry__rosette_purple_fuzzy_relaxed div_ringed__triangle_yellow_smooth_hp}; do
  R $c --out "$W/$P/diversity" --res 512 --views front,three_quarter --prefix ${c}_; done; fi
if w contrast; then for c in ${CONTRASTSET:-eyes_round__sphere_white_smooth eyes_round__diamond_white_smooth eyes_vertical_pupil__flower_white_smooth eyes_vertical_pupil__frog_white_smooth div_starry__heart_white_smooth eyes_ringed__heart_white_smooth eyes_starry__polygon_white_smooth eyes_round__capsule_blue_smooth eyes_ringed__sphere_lime_smooth}; do
  for v in A B; do R $c --out "$W/$P/contrast" --variant $v --res 512 --views front --zoom 0.8,0.08 --prefix ${c}_${v}_; done; done; fi
if w videos; then for c in eyes_winged__heart_lime_smooth eyes_starry__sphere_pink_smooth eyes_ringed__frog_magenta_smooth \
                          eyes_half_lidded__butterfly_yellow_smooth eyes_round__heart_coral_smooth; do
  R $c --out "$W/$P/videos" --res 384 --anim $ANIM --video ${c%%__*}_showcase.mp4 --prefix ${c%%__*}_; done; fi
echo RENDER_T02_DONE
