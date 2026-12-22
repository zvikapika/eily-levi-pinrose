#!/bin/bash
# Pinrose v20 pipeline - common channel gap G = 20 mm, option B (every type centred on the gap middle).
# build -> renders -> v18 suite on the v20 parts -> v20 checks -> print/1_unit_v20 + zips.
# Stages: bash scripts/run_all_v20.sh [all|package]
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
TYPES="t0 p12 m14 p25 m27 p38 m40 p45 p50"
O=out_v20
mkdir -p $O
if [ "${1:-all}" = "all" ]; then
  $PY -u pinrose_v20.py > $O/_build_stdout.txt
  $PY -u render_v20.py > $O/_render_stdout.txt
  $PY -u checks_v20_suite.py > $O/_checks_suite_stdout.txt
  $PY -u checks_v20.py > $O/_checks_stdout.txt
fi
grep '"ALL_OK": true' $O/checks_suite.json
grep '"ALL_OK": true' $O/checks.json
P=../print/1_unit_v20
mkdir -p $P/common $P/sample_m40
for t in $TYPES; do
  mkdir -p $P/type_$t
  cp $O/cover_$t.stl $O/pinruswall_$t.stl $P/type_$t/
done
cp $O/motor_strap.stl $O/pinruso.stl $P/common/
cp out_v18/CLOSURE.md $P/common/
cp $O/README_print.md $P/README.md
cp $O/pinrose_v20_wall_prep.png $P/common/
cp $O/cover_m40.stl $O/pinruswall_m40.stl $O/motor_strap.stl $O/pinruso.stl $O/README_print.md $O/pinrose_v20_wall_prep.png $P/sample_m40/
cp out_v18/CLOSURE.md $P/sample_m40/
cd $P
rm -f pinrose_v20_print_set.zip pinrose_v20_sample_m40.zip
zip -9 -q -r -X pinrose_v20_print_set.zip README.md common $(for t in $TYPES; do echo type_$t; done)
zip -9 -q -r -X pinrose_v20_sample_m40.zip sample_m40
ls -la pinrose_v20_print_set.zip pinrose_v20_sample_m40.zip
