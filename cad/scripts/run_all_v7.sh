#!/bin/bash
# Pinrose v7 pipeline (channel openings): build -> checks -> renders -> STEP -> zips.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY pinrose_v7.py
$PY checks_v7.py > out_v7/_checks_stdout.txt
grep '"ALL_OK": true' out_v7/checks.json
$PY render_v7.py
$PY step_v7.py
cd out_v7
rm -f pinrose_v7_printables.zip pinrose_v7_step.zip
zip -9 -q pinrose_v7_printables.zip pinrus_v7.stl pinruswall_v7.stl motor_strap_v7.stl pinruso.stl \
  alt_open_sides/pinrus_v7_open_left.stl alt_open_sides/pinrus_v7_open_right.stl
zip -9 -q pinrose_v7_step.zip pinrose_v7_assembly.step alt_open_sides/pinrus_v7_open_left.step alt_open_sides/pinrus_v7_open_right.step
ls -la pinrose_v7_printables.zip pinrose_v7_step.zip
