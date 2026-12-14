#!/bin/bash
# Pinrose v17 pipeline (v16 + types +45 / +50, whole channel end >= 5 mm inside in all 9 types):
# build -> checks -> CLOSURE.md -> renders -> STEP -> print/1_unit_v17 (one folder per type + common) + zips.
# Stages: bash scripts/run_all_v17.sh [all|package]   (package = only zips + print copy, after the rest)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40 p45 p50"
mkdir -p out_v17
if [ "${1:-all}" = "all" ]; then
  $PY pinrose_v17.py > out_v17/_build_stdout.txt
  $PY checks_v17.py > out_v17/_checks_stdout.txt
  $PY scripts/closure_v17.py > /dev/null
  $PY render_v17.py > out_v17/_render_stdout.txt
  $PY step_v17.py > out_v17/_step_stdout.txt
fi
grep '"ALL_OK": true' out_v17/checks.json
P=../print/1_unit_v17
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp out_v17/cover_$t.stl out_v17/pinruswall_$t.stl $P/type_$t/
done
cp out_v17/motor_strap_v17.stl out_v17/pinruso.stl out_v17/CLOSURE.md $P/common/
cd $P
rm -f pinrose_v17_printables.zip
zip -9 -q -r pinrose_v17_printables.zip common $(for t in $TYPES; do echo type_$t; done)
mkdir -p sample_p50
cp type_p50/cover_p50.stl type_p50/pinruswall_p50.stl common/motor_strap_v17.stl common/pinruso.stl common/CLOSURE.md sample_p50/
rm -f pinrose_v17_sample_p50.zip
zip -9 -q -r pinrose_v17_sample_p50.zip sample_p50
cd - > /dev/null
cd out_v17
rm -f pinrose_v17_step.zip
STEPS="pinrose_v17_assembly_p50.step"
for t in $TYPES; do STEPS="$STEPS cover_$t.step pinruswall_$t.step"; done
zip -9 -q pinrose_v17_step.zip $STEPS
ls -la pinrose_v17_step.zip ../$P/pinrose_v17_printables.zip ../$P/pinrose_v17_sample_p50.zip
