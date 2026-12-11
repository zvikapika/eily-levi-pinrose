# Pinrose v15 clip test coupon (PETG)

Two small parts to try the v15 cover clip before printing 50 units. The clip is exactly the v15 clip (24 mm finger, 5 mm tall,
tooth 1.2 mm deep, square holding face, 30 deg lead-in, stop 1.55 mm behind the tooth, window 8 x 3.15 mm 1.5 mm under the rim,
cover wall 1.6 mm, plate 0.25 mm from the wall). Only the finger width changes: **1.8 / 2.2 / 2.6 mm** (2.6 = v15 as it is now).

| file | what | print |
|---|---|---|
| `clip_strip.stl` | piece of bracket plate (3 mm) with the 3 fingers; labels 1.8 / 2.2 / 2.6; a grip tab with a 5 mm hole at each end | as it is in the file: flat face on the bed, fingers up (same as the bracket) |
| `wall_strip.stl` | two short pieces of cover wall facing each other, 3 windows (each labelled under it), end blocks the strip's tabs rest on | as it is in the file: rim up (same as the cover) |

PETG, 0.4 nozzle, 0.2 layers, no supports, about 8 g together (Bambu Studio gives the exact time; expect about 15-20 min).
1.8 and 2.2 are on one side of the strip, 2.6 on the other side, like the real unit (one clip on each side).

## How to test
1. **Push on:** put the strip over the wall strip with the labels facing down into it (the 1.8/2.2 side goes to the wall with two
   windows) and push it in with your thumbs until the tabs sit on the end blocks. Feel how hard each side is and listen for 3 clicks.
2. **Look:** from outside, each tooth should sit in its window, a little under the outside surface.
3. **Pull off:** hold the wall strip, pull both tabs straight up (fingers through the holes, or a string or luggage scale through
   both holes). It should not come off. If you have a scale, write down the force.
4. **Release:** press one tooth in through its window (fingernail, pin or pen tip) and feel how far it goes before it stops and
   how hard it is. To take the strip out, press all 3 teeth (or one side's teeth and tilt).
5. **20 times:** push on and release 20 times. Then check each finger: does it spring back straight, is there a crack or white
   mark at its root (where the slot starts), does it still click as clearly?
6. Tell me which width feels right: easy enough to press, but still a clear click and a firm hold.

## Calculated numbers per finger (PETG, E = 2000 MPa)

| width | spring | force at the click (1.2 mm) | force at the stop (1.55 mm) | strain click / stop | push-on per clip | release press | hold per clip |
|---|---|---|---|---|---|---|---|
| 1.8 | 1.57 N/mm | 1.9 N | 2.4 N | 0.73 / 0.95 % | 1.8 N | 2.0 N | ~16 N (finger) |
| 2.2 | 2.87 N/mm | 3.5 N | 4.5 N | 0.90 / 1.16 % | 3.3 N | 3.6 N | ~20 N (finger) |
| 2.6 | 4.74 N/mm | 5.7 N | 7.4 N | 1.06 / 1.37 % | 5.5 N | 5.9 N | ~23 N (finger) |

The real unit needs ~4.4 N per clip (unit weight x 5 for vibration and knocks), so all three should hold (x3.7 / x4.5 / x5.3).
Strain limit for PETG ~1.5 %: all are under it, even pressed to the stop. Not printed or tested yet: these are estimates.
