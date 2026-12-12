#!/usr/bin/env bash
# V1 release sprint (2026-12-12): ONLY the renders the 4 compact sheets need. Cycles CPU, low samples, 384 px.
# One Blender at a time (sequential). Usage: bash scripts/render/render_v1.sh [crown|bow|mix|all]
cd "$(dirname "$0")/../.."
export DOTOPIA_TASK=release/v1-rc DOTOPIA_CYCLES_DEVICE=CPU
BL=/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe
W=previews/release-v1-rc
S=${S:-24}
w() { [ "${1}" = all ] || [ "${1}" = "$STEP" ]; }
STEP=${1:-all}
R() { [ -f "source/composites/$1.blend" ] || { echo "MISSING_COMPOSITE $1"; return; }
      "$BL" -b --factory-startup "source/composites/$1.blend" --python scripts/render/render_avatar.py -- "${@:2}" 2>&1 \
        | grep -E "Traceback|Error" | head -2; echo "RENDERED $1"; }
B="sphere bunny capsule triangle flower frog heart butterfly rosette polygon diamond"
if w crown || [ "$STEP" = all ]; then for b in $B; do R v1_crown__$b --out $W/crown --res 384 --samples $S --views three_quarter --prefix v1_crown__${b}_; done; fi
if w bow || [ "$STEP" = all ]; then for b in $B; do R v1_bow_tie__$b --out $W/bow_tie --res 384 --samples $S --views front --prefix v1_bow_tie__${b}_; done; fi
if w mix || [ "$STEP" = all ]; then for c in $(ls source/composites | grep "^v1_mix__" | sed 's/\.blend$//'); do
  R $c --out $W/mix --res 384 --samples $S --views three_quarter --prefix ${c}_; done; fi
echo RENDER_V1_DONE
