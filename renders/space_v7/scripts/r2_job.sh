#!/bin/bash
cd ~/work/pin_space
echo "== ext $(date +%T)"; DARK=L NOFIG=1 PINW=2.0 CUPEM=14 blender -b -P scene.py -- ext 2400 160 out/exterior_cinematic_dark_inner.png R 2>&1 | grep -E "DONE|Error|Traceback"
echo "== dark01 $(date +%T)"; DARK=L NOFIG=1 PINW=0.45 CUPEM=5 blender -b -P scene.py -- dark1 2400 160 out/interior_dark_01.png R 2>&1 | grep -E "DONE|Error|Traceback"
touch out/R2.done
