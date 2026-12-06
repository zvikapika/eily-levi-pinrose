#!/bin/bash
# Pinrose v10: renders -> STEP -> print/1_unit_v10 + zips (after pinrose_v10.py + checks_v10.py have run; run_all_v10.sh does all)
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
grep '"ALL_OK": true' out_v10/checks.json
$PY render_v10.py
$PY step_v10.py
cd out_v10
rm -f pinrose_v10_printables.zip pinrose_v10_step.zip
zip -9 -q pinrose_v10_printables.zip cover_t0.stl cover_p12.stl cover_m14.stl cover_p25.stl cover_m27.stl cover_p38.stl cover_m40.stl pinruswall_v10.stl motor_strap_v10.stl pinruso.stl
zip -9 -q pinrose_v10_step.zip pinrose_v10_assembly.step cover_t0.step cover_p12.step cover_m14.step cover_p25.step cover_m27.step cover_p38.step cover_m40.step pinruswall_v10.step
mkdir -p ../../print/1_unit_v10
cp cover_t0.stl cover_p12.stl cover_m14.stl cover_p25.stl cover_m27.stl cover_p38.stl cover_m40.stl pinruswall_v10.stl motor_strap_v10.stl pinruso.stl pinrose_v10_printables.zip ../../print/1_unit_v10/
ls -la pinrose_v10_printables.zip pinrose_v10_step.zip ../../print/1_unit_v10
