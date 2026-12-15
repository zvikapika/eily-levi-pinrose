#!/bin/bash
# plate-clearance test bracket (m40, pairs with the v16 cover): build at 0.25 (= v16 reproduction) and 0.10, run the checks
# (full checks_v16 suite on the pair + pair checks), copy the print file.  ~2 min.
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
CLR=0.25 $PY plateclr_test.py > /dev/null
CLR=0.10 $PY plateclr_test.py > out_test_plateclr010/_build_stdout.txt
CLR=0.10 $PY plateclr_test_checks.py > out_test_plateclr010/_checks_stdout.txt
grep '"ALL_OK": true' out_test_plateclr010/checks.json
grep '"ALL_OK": true' out_test_plateclr010/pair_checks.json
mkdir -p ../print/test_plateclr010
cp out_test_plateclr010/pinruswall_m40.stl ../print/test_plateclr010/pinruswall_m40_clr010.stl
