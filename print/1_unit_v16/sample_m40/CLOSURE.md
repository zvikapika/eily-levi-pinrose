# Pinrose v16 - closure (no screws): 2 side clips + 2 arc snaps

Material: **PETG for every part.** No screws, no metal, no inserts. v16 = v15 (2 side clips) + the small inner snaps at the round end
(the arc) from v6 are back, on both sides.

## How it works
- Each wall bracket (`pinruswall_<type>.stl`) has 4 spring fingers cut into the edge of its plate:
  - 2 SIDE CLIPS, one on each straight side: 24 mm long, 2.6 mm wide, 5 mm tall, with a small tooth at the free end.
  - 2 ARC SNAPS, one on each side of the round end at its widest point (y 19.25): 20 mm long, 3 mm wide,
    3 mm tall (the plate), with a small bump (5 mm long) at the free end.
- Each cover (`cover_<type>.stl`) has 2 small windows (8 x 3.2 mm) through its straight side walls,
  1.5 mm from the rim, and 2 small grooves INSIDE the wall of the round end (0.6 mm deep, 6 mm long, 1 mm under the rim).
  The grooves don't go through: 1.0 mm of wall stays, and nothing changes on the outside.
- Push the cover onto the bracket: the teeth and the bumps slide over the inside of the cover wall and click in (about 20 N in total).
  The side-clip tooth sits 1.2 mm deep in its window; the arc bump sits 0.5 mm deep in its groove (the v6 value).
- The side-clip teeth have a square (90 deg) holding face: they carry the unit at any orientation (~24 N per clip; the unit weighs ~1.8 N; safety factor 5.5 with x5).
- The arc bumps are ramped both ways (32 deg). They pull the round end in against the wall and keep it from
  rattling, but they never lock: they can always be pulled out of the groove.

## Taking the cover off (same as v15)
- Press BOTH side-clip teeth inward through the 2 windows at the same time (fingernails, or two pins / pen tips, ~6 N each)
  and lift the cover. The 2 arc snaps let go by themselves (~4.7 N each, so ~9 N extra lift).
- Each side-clip finger can only move 1.55 mm, then it hits a printed stop. Each arc finger can only move
  1 mm at its end (its slot), so neither can be bent too far.

## Numbers (PETG, E = 2000 MPa)
- side clip: strain 1.06 % clicking on, 1.37 % at the stop (limit 1.5 %); spring 4.74 N/mm; push-on 5.5 N; hold ~24 N
- arc snap: strain 0.83 % clicking on, 1.25 % at the slot stop; spring 9.02 N/mm; push-on and pull-off ~4.7 N each
- play: 0.2 mm between each tooth and its window top, and 0.2 mm between each bump and its groove top

## Where the side clips are (per type; the arc snaps are in the same place on every type)
s = mm along the straight side from its middle (+ = toward the tip); 'left/right' = seen from the room.

| type | units | left clip: window centre s, window y, mm to the notch | right clip: window centre s, window y, mm to the notch | arc snap to nearest side clip, mm |
|---|---|---|---|---|
| 0 | 8 | +21.9, y 107, 7.2 | +20.9, y 107, 7.2 | 81.2 |
| +12 | 12 | +24.7, y 110, 6.3 | +17.8, y 104, 7.5 | 78.2 |
| -14 | 5 | +18.1, y 103, 7.3 | +24.2, y 110, 6.2 | 77.4 |
| +25 | 4 | -20.0, y 67, 16.4 | +11.7, y 98, 5.8 | 22.5 |
| -27 | 4 | +11.6, y 97, 5.4 | -21.2, y 67, 17.2 | 22.5 |
| +38 | 6 | -20.0, y 67, 19.9 | +4.4, y 91, 4.8 | 22.5 |
| -40 | 11 | +4.4, y 90, 4.7 | -21.2, y 67, 20.9 | 22.5 |

## Printing (PETG)
- cover: front face down, rim up. The windows print with a flat 8 mm bridge over them; the arc grooves have a 40 deg top, so no ledge. No supports.
- bracket: wall face down. All 4 fingers stand straight up from the bed; the side-clip tooth's holding face is a ~1 mm ledge (plus a 45 deg chamfer),
  the arc bumps are 32 deg ramps. No supports. Keep the slots behind the fingers clean (no stringing) so the fingers move freely.
- Totals for the full set: 50 covers + 50 brackets (7 types), 100 motor straps, 50 rings. No closure screws.
- One unit = 1 cover + 1 bracket of the same type + 2 motor straps (print the strap file twice) + 1 ring.
- The 2 wall screws of each bracket (into the gallery wall) are unchanged.
