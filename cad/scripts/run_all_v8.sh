#!/bin/bash
# Pinrose v8 pipeline (27 mm knife-cut band, channel up to +-45 deg): build -> checks -> renders -> STEP -> zips.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
$PY pinrose_v8.py > out_v8/_build_stdout.txt
$PY checks_v8.py > out_v8/_checks_stdout.txt
grep '"ALL_OK": true' out_v8/checks.json
$PY render_v8.py
$PY step_v8.py
cd out_v8
rm -f pinrose_v8_printables.zip pinrose_v8_step.zip
zip -9 -q pinrose_v8_printables.zip pinrus_v8.stl pinruswall_v8.stl motor_strap_v8.stl pinruso.stl
zip -9 -q pinrose_v8_step.zip pinrose_v8_assembly.step pinrus_v8.step pinruswall_v8.step
ls -la pinrose_v8_printables.zip pinrose_v8_step.zip
