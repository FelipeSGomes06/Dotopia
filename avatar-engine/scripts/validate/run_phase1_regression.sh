#!/usr/bin/env bash
# Phase 1 regression (Golden Sphere): fresh run of the UNCHANGED validate_golden.py. Its output path is
# Phase 1 evidence, so the original JSON is backed up and restored byte-for-byte; the fresh result is
# copied to the Phase 2 avatar-system validation folder.
set -e
cd "$(dirname "$0")/../.."
BL="${BLENDER:-/c/Tools/blender-5.2-lts/blender-5.2.5-windows-x64/blender.exe}"
P1=previews/phase-01-golden-sphere/validation/validation_golden.json
DST=${GOLDEN_REG_OUT:-$(C:/Python314/python.exe scripts/lib/dotopia/outputs.py previews)/validation/regression_validate_golden.json}
mkdir -p "$(dirname "$DST")"
BK="$(mktemp)"
cp "$P1" "$BK"
before=$(sha256sum "$P1" | cut -d' ' -f1)
"$BL" -b --factory-startup --python scripts/validate/validate_golden.py 2>&1 | grep -E "GOLDEN|PASS|FAIL" | tail -3 || true
cp "$P1" "$DST"
cp "$BK" "$P1"
rm -f "$BK"
after=$(sha256sum "$P1" | cut -d' ' -f1)
[ "$before" = "$after" ] && echo "PHASE1_JSON_RESTORED $after" || { echo "PHASE1_JSON_NOT_RESTORED"; exit 1; }
