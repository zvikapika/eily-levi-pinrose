#!/bin/bash
# Pinrose v9 pipeline (42 mm knife-cut band, channel through the unit at tilt 0 / +-20): build -> checks -> renders -> STEP -> zips.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY pinrose_v9.py > out_v9/_build_stdout.txt
$PY checks_v9.py > out_v9/_checks_stdout.txt
grep '"ALL_OK": true' out_v9/checks.json
$PY render_v9.py
$PY step_v9.py
cd out_v9
rm -f pinrose_v9_printables.zip pinrose_v9_step.zip
zip -9 -q pinrose_v9_printables.zip pinrus_v9.stl pinruswall_v9.stl motor_strap_v9.stl pinruso.stl
zip -9 -q pinrose_v9_step.zip pinrose_v9_assembly.step pinrus_v9.step pinruswall_v9.step
ls -la pinrose_v9_printables.zip pinrose_v9_step.zip
