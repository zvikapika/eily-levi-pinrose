#!/bin/bash
# Pinrose v18 pipeline - BRACKET-ONLY grip update (covers unchanged; each bracket checked against the existing cover of its type):
#   9 types for the v17 covers -> out_v18 ; m40 test sample for the printed v16 cover_m40 -> out_v18_m40_for_v16_cover
# build -> checks -> CLOSURE.md -> renders -> STEP -> print/1_unit_v18 (brackets only) + zips.
# Stages: bash scripts/run_all_v18.sh [all|package]
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40 p45 p50"
S=out_v18_m40_for_v16_cover
mkdir -p out_v18 $S
if [ "${1:-all}" = "all" ]; then
  V18_BASE=v16 $PY pinrose_v18.py > $S/_build_stdout.txt
  V18_BASE=v16 $PY checks_v18.py > $S/_checks_stdout.txt
  V18_BASE=v16 $PY scripts/closure_v18.py > /dev/null
  $PY scripts/pair_check_v18_sample.py > $S/_pair_check_stdout.txt
  $PY pinrose_v18.py > out_v18/_build_stdout.txt
  $PY checks_v18.py > out_v18/_checks_stdout.txt
  $PY scripts/closure_v18.py > /dev/null
  $PY render_v18.py > out_v18/_render_stdout.txt
  $PY step_v18.py > out_v18/_step_stdout.txt
fi
grep '"ALL_OK": true' out_v18/checks.json
grep '"ALL_OK": true' $S/checks.json
grep '"ALL_OK": true' $S/pair_check_printed_v16_cover.json
P=../print/1_unit_v18
mkdir -p $P/common
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp out_v18/pinruswall_$t.stl $P/type_$t/
done
cp out_v18/CLOSURE.md $P/common/
cd $P
rm -f pinrose_v18_brackets.zip
zip -9 -q -r pinrose_v18_brackets.zip common $(for t in $TYPES; do echo type_$t; done)
mkdir -p sample_m40_for_v16_cover
cp ../../cad/$S/pinruswall_m40.stl sample_m40_for_v16_cover/pinruswall_m40_v16cover.stl
cp ../../cad/$S/CLOSURE.md sample_m40_for_v16_cover/
rm -f pinrose_v18_sample_m40.zip
zip -9 -q -r pinrose_v18_sample_m40.zip sample_m40_for_v16_cover
cd - > /dev/null
cd out_v18
rm -f pinrose_v18_step.zip
STEPS="pinrose_v18_assembly_m40.step"
for t in $TYPES; do STEPS="$STEPS pinruswall_$t.step"; done
zip -9 -q pinrose_v18_step.zip $STEPS
ls -la pinrose_v18_step.zip ../$P/pinrose_v18_brackets.zip ../$P/pinrose_v18_sample_m40.zip
