#!/bin/bash
# Pinrose v13 pipeline (v7 logic per angle: open notches, channel ends 10 mm inside, v7 relief per type; screwed closure):
# build -> checks -> renders -> STEP -> print/1_unit_v13 (one folder per type + common) + zips.
# Stages: bash scripts/run_all_v13.sh [all|package]   (package = only zips + print copy, after the rest)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40"
mkdir -p out_v13
if [ "${1:-all}" = "all" ]; then
  $PY pinrose_v13.py > out_v13/_build_stdout.txt
  $PY checks_v13.py > out_v13/_checks_stdout.txt
  $PY scripts/screws_v13.py > /dev/null
  $PY render_v13.py > out_v13/_render_stdout.txt
  $PY step_v13.py > out_v13/_step_stdout.txt
fi
grep '"ALL_OK": true' out_v13/checks.json
P=../print/1_unit_v13
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp out_v13/cover_$t.stl out_v13/pinruswall_$t.stl $P/type_$t/
done
cp out_v13/motor_strap_v13.stl out_v13/pinruso.stl out_v13/SCREWS.md $P/common/
cd $P
rm -f pinrose_v13_printables.zip
zip -9 -q -r pinrose_v13_printables.zip common type_t0 type_p12 type_m14 type_p25 type_m27 type_p38 type_m40
cd - > /dev/null
cd out_v13
rm -f pinrose_v13_step.zip
STEPS="pinrose_v13_assembly_m40.step"
for t in $TYPES; do STEPS="$STEPS cover_$t.step pinruswall_$t.step"; done
zip -9 -q pinrose_v13_step.zip $STEPS
ls -la pinrose_v13_step.zip ../$P/pinrose_v13_printables.zip
