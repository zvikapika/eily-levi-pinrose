#!/bin/bash
# Pinrose v12 pipeline (7 unit sets: cover + own bracket per type, continuous channel through the unit):
# build -> checks -> renders -> STEP -> print/1_unit_v12 (one folder per type + common) + zips.
# Stages: bash scripts/run_all_v12.sh [all|package]   (package = only zips + print copy, after the rest)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40"
mkdir -p out_v12
if [ "${1:-all}" = "all" ]; then
  $PY pinrose_v12.py > out_v12/_build_stdout.txt
  $PY checks_v12.py > out_v12/_checks_stdout.txt
  $PY render_v12.py
  $PY step_v12.py > out_v12/_step_stdout.txt
fi
grep '"ALL_OK": true' out_v12/checks.json
P=../print/1_unit_v12
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp out_v12/cover_$t.stl out_v12/pinruswall_$t.stl $P/type_$t/
done
cp out_v12/motor_strap_v12.stl out_v12/pinruso.stl $P/common/
cd $P
rm -f pinrose_v12_printables.zip
zip -9 -q -r pinrose_v12_printables.zip common type_t0 type_p12 type_m14 type_p25 type_m27 type_p38 type_m40
cd - > /dev/null
cd out_v12
rm -f pinrose_v12_step.zip
STEPS="pinrose_v12_assembly_p25.step"
for t in $TYPES; do STEPS="$STEPS cover_$t.step pinruswall_$t.step"; done
zip -9 -q pinrose_v12_step.zip $STEPS
ls -la pinrose_v12_step.zip ../$P/pinrose_v12_printables.zip
