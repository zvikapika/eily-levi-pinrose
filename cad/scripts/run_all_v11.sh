#!/bin/bash
# Pinrose v11 pipeline (7 cover types with printed 3-sided channel stubs + necks, one bracket):
# build -> checks -> renders -> STEP -> print/1_unit_v11 + zips.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
mkdir -p out_v11
$PY pinrose_v11.py > out_v11/_build_stdout.txt
$PY checks_v11.py > out_v11/_checks_stdout.txt
grep '"ALL_OK": true' out_v11/checks.json
$PY render_v11.py
$PY step_v11.py
cd out_v11
rm -f pinrose_v11_printables.zip pinrose_v11_step.zip
STLS="cover_t0.stl cover_p12.stl cover_m14.stl cover_p25.stl cover_m27.stl cover_p38.stl cover_m40.stl pinruswall_v11.stl motor_strap_v11.stl pinruso.stl"
zip -9 -q pinrose_v11_printables.zip $STLS
zip -9 -q pinrose_v11_step.zip pinrose_v11_assembly_p25.step cover_t0.step cover_p12.step cover_m14.step cover_p25.step cover_m27.step cover_p38.step cover_m40.step pinruswall_v11.step
mkdir -p ../../print/1_unit_v11
cp $STLS pinrose_v11_printables.zip ../../print/1_unit_v11/
ls -la pinrose_v11_printables.zip pinrose_v11_step.zip ../../print/1_unit_v11
