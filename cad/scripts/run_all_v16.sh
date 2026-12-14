#!/bin/bash
# Pinrose v16 pipeline (v15 + the v6 in-plane arc snaps restored at the round end: 2 side clips + 2 arc snaps per unit):
# build -> checks -> CLOSURE.md -> renders -> STEP -> print/1_unit_v16 (one folder per type + common) + zips.
# Stages: bash scripts/run_all_v16.sh [all|package]   (package = only zips + print copy, after the rest)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40"
mkdir -p out_v16
if [ "${1:-all}" = "all" ]; then
  $PY pinrose_v16.py > out_v16/_build_stdout.txt
  $PY checks_v16.py > out_v16/_checks_stdout.txt
  $PY scripts/closure_v16.py > /dev/null
  $PY render_v16.py > out_v16/_render_stdout.txt
  $PY step_v16.py > out_v16/_step_stdout.txt
fi
grep '"ALL_OK": true' out_v16/checks.json
P=../print/1_unit_v16
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp out_v16/cover_$t.stl out_v16/pinruswall_$t.stl $P/type_$t/
done
cp out_v16/motor_strap_v16.stl out_v16/pinruso.stl out_v16/CLOSURE.md $P/common/
cd $P
rm -f pinrose_v16_printables.zip
zip -9 -q -r pinrose_v16_printables.zip common type_t0 type_p12 type_m14 type_p25 type_m27 type_p38 type_m40
mkdir -p sample_m40
cp type_m40/cover_m40.stl type_m40/pinruswall_m40.stl common/motor_strap_v16.stl common/pinruso.stl common/CLOSURE.md sample_m40/
rm -f pinrose_v16_sample_m40.zip
zip -9 -q -r pinrose_v16_sample_m40.zip sample_m40
cd - > /dev/null
cd out_v16
rm -f pinrose_v16_step.zip
STEPS="pinrose_v16_assembly_m40.step"
for t in $TYPES; do STEPS="$STEPS cover_$t.step pinruswall_$t.step"; done
zip -9 -q pinrose_v16_step.zip $STEPS
ls -la pinrose_v16_step.zip ../$P/pinrose_v16_printables.zip
