#!/bin/bash
# Pinrose v15 pipeline (v14 + screw-free closure: 1 printed in-plane PETG clip per straight side + a window in the cover):
# build -> checks -> CLOSURE.md -> renders -> STEP -> print/1_unit_v15 (one folder per type + common) + zips.
# Stages: bash scripts/run_all_v15.sh [all|package]   (package = only zips + print copy, after the rest)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40"
mkdir -p out_v15
if [ "${1:-all}" = "all" ]; then
  $PY pinrose_v15.py > out_v15/_build_stdout.txt
  $PY checks_v15.py > out_v15/_checks_stdout.txt
  $PY scripts/closure_v15.py > /dev/null
  $PY render_v15.py > out_v15/_render_stdout.txt
  $PY step_v15.py > out_v15/_step_stdout.txt
fi
grep '"ALL_OK": true' out_v15/checks.json
P=../print/1_unit_v15
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp out_v15/cover_$t.stl out_v15/pinruswall_$t.stl $P/type_$t/
done
cp out_v15/motor_strap_v15.stl out_v15/pinruso.stl out_v15/CLOSURE.md $P/common/
cd $P
rm -f pinrose_v15_printables.zip
zip -9 -q -r pinrose_v15_printables.zip common type_t0 type_p12 type_m14 type_p25 type_m27 type_p38 type_m40
cd - > /dev/null
cd out_v15
rm -f pinrose_v15_step.zip
STEPS="pinrose_v15_assembly_m40.step"
for t in $TYPES; do STEPS="$STEPS cover_$t.step pinruswall_$t.step"; done
zip -9 -q pinrose_v15_step.zip $STEPS
ls -la pinrose_v15_step.zip ../$P/pinrose_v15_printables.zip
