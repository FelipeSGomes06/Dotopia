#!/usr/bin/env bash
# DOTOPIA V1 release candidate chain (2026-12-12). One Blender process at a time (sequential).
#   bash scripts/run_release_v1.sh [from_step]   steps: 1 compose · 2 export · 3 render · 4 sheets · 5 assemble · 6 QA
# Prerequisite: scripts/generate/acc_v1.py already built source/accessories/acc_{crown,bow_tie}.blend.
cd "$(dirname "$0")/.."
export DOTOPIA_TASK=release/v1-rc DOTOPIA_CYCLES_DEVICE=CPU PYTHONIOENCODING=utf-8
BL=/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe
PY=C:/Python314/python.exe
L=previews/release-v1-rc/logs
FROM=${1:-1}
st() { $PY scripts/lib/dotopia/stagetime.py "$@" > /dev/null; }
id() { tail -1 $L/stage_times.csv | cut -d, -f1; }
if [ "$FROM" -le 1 ]; then st start v1_compose composition "30 composições v1_"; "$BL" -b --factory-startup --python scripts/compose/compose_dotopia.py -- --combo prefix:v1_ > $L/compose_v1.log 2>&1; echo "COMPOSE exit $? composed=$(grep -c '^COMPOSED' $L/compose_v1.log)"; st end $(id) "compose"; fi
if [ "$FROM" -le 2 ]; then st start v1_export export "GLBs coroa/gravata ×22 + 8 amostras"; "$BL" -b --factory-startup --python scripts/export/export_avatar_glb.py -- --v1 > $L/export_v1.log 2>&1; echo "EXPORT exit $? glb=$(ls exports/experimental/release-v1-rc/*.glb 2>/dev/null | wc -l)"; st end $(id) "export"; fi
if [ "$FROM" -le 3 ]; then st start v1_render render "30 renders 384 px 24 spp"; S=24 bash scripts/render/render_v1.sh all > $L/render_v1.log 2>&1; echo "RENDER rendered=$(grep -c '^RENDERED' $L/render_v1.log) errors=$(grep -c 'Traceback\|Error' $L/render_v1.log)"; st end $(id) "render"; fi
if [ "$FROM" -le 4 ]; then powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/render/make_v1_sheets.ps1 2>&1 | tail -1; fi
if [ "$FROM" -le 5 ]; then $PY scripts/package/assemble_release_v1.py | tail -1; fi
if [ "$FROM" -le 6 ]; then st start v1_qa validation "QA essencial (reimport GLB)"; "$BL" -b --factory-startup --python scripts/validate/qa_release_v1.py > $L/qa_v1.log 2>&1; grep -E "QA_SUMMARY|FAIL|Traceback" $L/qa_v1.log | head -20; st end $(id) "qa"; fi
echo RELEASE_V1_CHAIN_DONE
