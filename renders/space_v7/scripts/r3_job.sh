#!/bin/bash
cd ~/work/pin_space
echo "== dark01 $(date +%T)"; DARK=L NOFIG=1 PINW=1.8 CUPEM=20 blender -b -P scene.py -- dark1 2400 160 out/interior_dark_01.png R -2.2 2>&1 | grep -E "DONE|Error|Traceback"
echo "== dark02 $(date +%T)"; DARK=L NOFIG=1 PINW=1.8 CUPEM=20 blender -b -P scene.py -- dark2 2400 160 out/interior_dark_02.png R -2.2 2>&1 | grep -E "DONE|Error|Traceback"
echo "== lit01 $(date +%T)"; DARK=L NOFIG=1 blender -b -P scene.py -- int1 2400 160 out/interior_lit_01.png R -1.4 2>&1 | grep -E "DONE|Error|Traceback"
touch out/R3.done
