#!/bin/bash
# Pinrose v19 pipeline - square strap bosses + wider nut slot on the 9 v17 covers; v18 brackets, common strap + ring unchanged.
# build -> renders -> checks (v19 + full v18 bracket suite on the v19 covers) -> STEP -> print/1_unit_v19 + zips.
# Stages: bash scripts/run_all_v19.sh [all|package]
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40 p45 p50"
O=out_v19
mkdir -p $O
if [ "${1:-all}" = "all" ]; then
  $PY pinrose_v19.py > $O/_build_stdout.txt
  $PY render_v19.py m40 > $O/_render_stdout.txt
  $PY -u checks_v19_brackets.py > $O/_checks_brackets_stdout.txt
  $PY -u checks_v19.py > $O/_checks_stdout.txt
  $PY -u step_v19.py > $O/_step_stdout.txt
fi
grep '"ALL_OK": true' $O/checks.json
grep '"ALL_OK": true' $O/v18_bracket_recheck/checks.json
cp $O/v18_bracket_recheck/checks.json $O/checks_v18_suite_on_v19_covers.json
P=../print/1_unit_v19
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp $O/cover_$t.stl $O/pinruswall_$t.stl $P/type_$t/
done
cp $O/motor_strap.stl $O/pinruso.stl $P/common/
cp out_v18/CLOSURE.md $P/common/
cp $O/README_print.md $P/README.md
mkdir -p $P/sample_m40
cp $O/cover_m40.stl $O/pinruswall_m40.stl $O/motor_strap.stl $O/pinruso.stl $O/README_print.md $P/sample_m40/
cp out_v18/CLOSURE.md $P/sample_m40/
cd $P
rm -f pinrose_v19_print_set.zip pinrose_v19_sample_m40.zip
zip -9 -q -r pinrose_v19_print_set.zip README.md common $(for t in $TYPES; do echo type_$t; done)
zip -9 -q -r pinrose_v19_sample_m40.zip sample_m40
cd - > /dev/null
cd $O
rm -f pinrose_v19_step.zip
STEPS="pinrose_v19_assembly_m40.step"
for t in $TYPES; do STEPS="$STEPS cover_$t.step pinruswall_$t.step"; done
zip -9 -q pinrose_v19_step.zip $STEPS
ls -la pinrose_v19_step.zip ../$P/pinrose_v19_print_set.zip ../$P/pinrose_v19_sample_m40.zip
