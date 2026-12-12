#!/usr/bin/env bash
# Phase 2 T02 final evidence renders (one Blender at a time). Material, accessory and facial comparisons are
# produced by run_material_iteration.ps1, run_accessory_shading.sh and run_face_regression.sh.
set -e
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
O=previews/phase-02-avatar-system/final
r() { "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/render/render_avatar.py -- "${@:2}" 2>&1 | grep -E "RENDERED|Error|Traceback" | cut -c1-200; }
SHOW="avatar_sphere_white_smooth preset_pixie avatar_sphere_coral_smooth avatar_sphere_blue_fuzzy avatar_bunny_purple_smooth_hp avatar_bunny_lime_smooth"
for c in $SHOW; do
  F=""; case $c in *fuzzy*|preset_pixie) F="--fibres";; esac
  r $c --out $O/diversity/$c --variant A --res 768 --views front,three_quarter $F
  r $c --out $O/diversity/$c --variant B --res 768 --views front,three_quarter --prefix B_
done
# updated animation showcase (12 s, every 2nd frame -> 15 fps video), runtime look
r preset_pixie --out $O/anim/preset_pixie --variant B --res 512 --anim 1:360:2 --video showcase_preset_pixie_B.mp4
r avatar_sphere_coral_smooth --out $O/anim/avatar_sphere_coral_smooth --variant B --res 512 --anim 1:360:2 --video showcase_avatar_sphere_coral_smooth_B.mp4
r avatar_bunny_purple_smooth_hp --out $O/anim/avatar_bunny_purple_smooth_hp --variant B --res 512 --anim 1:360:2 --cam cam_three_quarter --video showcase_avatar_bunny_purple_smooth_hp_B_3q.mp4
echo FINAL_RENDERS_DONE
