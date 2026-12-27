#!/bin/bash
# Pinrose V7 space renders - one command. Blender 5.2.1, Cycles Metal GPU, OIDN.
cd ~/work/pin_space; mkdir -p out
W=${W:-2400}; S=${S:-160}
r(){ echo "== $1 $(date +%T)"; blender -b -P scene.py -- $2 $W $S out/$1.png $3 $4 2>&1 | grep -E "CHECK|DEVICE|DONE|Error|Traceback|Time:" | tail -4; }

r interior_01 int1 both
r interior_02 int2 both
r interior_03 int3 both
r exterior_cutaway_lit_dark_B ext R 0.0
r interior_04 int4 both
r interior_05 int5 both
touch out/ALL.done
