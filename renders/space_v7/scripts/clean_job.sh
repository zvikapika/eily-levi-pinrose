#!/bin/bash
cd ~/work/pin_space; mkdir -p out
for x in "interior_02_clean int2" "interior_01_clean int1" "interior_05_clean int5"; do set -- $x
 echo "== $1 $(date +%T)"; NOFIG=1 blender -b -P scene.py -- $2 2400 160 out/$1.png both 2>&1 | grep -E "DEVICE|DONE|Error|Traceback|vis n/a" | tail -4; done
touch out/CLEAN.done
