#!/usr/bin/env bash
# Accessory shading before/after (Phase 2 T02): identical camera/light, smooth purple bunny + headphones
# (body material unchanged -> only the accessory shading differs). Runtime (B) before = T01 golden smooth
# matcap x colour; after = shared matcap split (diffuse + neutral highlight). Source (A) after for reference.
set -e
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
O=previews/phase-02-avatar-system/accessory_shading
C=source/composites/avatar_bunny_purple_smooth_hp.blend
for state in before after; do
  L=""; [ "$state" = before ] && L="--legacy-before"
  "$BL" -b --factory-startup "$C" --python scripts/render/render_avatar.py -- --out $O/$state --variant B --res 768 --views three_quarter,front --mask acc_ $L | grep RENDERED
  "$BL" -b --factory-startup "$C" --python scripts/render/render_avatar.py -- --out $O/$state --variant B --res 768 --zoom 1.45,0.12 --prefix zoom_ --views front --mask acc_ $L | grep RENDERED
done
"$BL" -b --factory-startup "$C" --python scripts/render/render_avatar.py -- --out $O/after_source --variant A --res 768 --views three_quarter,front | grep RENDERED
"$BL" -b --factory-startup --python scripts/validate/accessory_metrics.py -- $O/accessory_metrics.json before=$O/before after=$O/after | grep ACC_METRICS
