# Pinrose v15 - closure (no screws)

Material: **PETG for every part.** No screws, no metal, no inserts: the cover is held by 2 printed clips that are part of the wall bracket.

## How it works
- Each wall bracket (`pinruswall_<type>.stl`) has 2 spring fingers cut into the edge of its plate, one on each straight side. Each finger
  is 24 mm long, 2.6 mm wide and 5 mm tall, and carries a small tooth at its free end.
- Each cover (`cover_<type>.stl`) has 2 small windows (8 x 3.2 mm) through its straight side walls, 1.5 mm from the rim (wall side).
- Push the cover onto the bracket: the teeth slide over the inside of the cover wall (30 deg lead-in, about 11 N in total)
  and click into the windows. The tooth sits 1.2 mm deep in the wall (it stays 0.4 mm under the outside surface).
- The tooth's holding face is square (90 deg) to the pull, so the weight of the unit and the motor's vibration cannot push it out, at any
  orientation (estimated hold ~24 N per clip, limited by the 1.5 mm lip above the window; the unit weighs ~1.8 N;
  safety factor 5.5 with x5 for vibration/knocks).

## Taking the cover off
- Press BOTH teeth inward through the 2 windows at the same time (fingernails, or two pins / pen tips, ~6 N each) and lift the cover.
- Each finger can only move 1.55 mm: then it hits a printed stop, so it can't be bent too far.
  1.55 mm is 0.35 mm more than the tooth needs to clear the wall.

## Clip numbers (all clips are the same)
- PETG, E = 2000 MPa; strain at the root 1.06 % when clicking on, 1.37 % pressed to the stop (limit 1.5 %)
- spring 4.74 N/mm; 5.7 N at the engagement, 7.4 N at the stop
- push-on 5.5 N per clip (friction 0.25), release press ~5.9 N per tooth
- holding: tooth shear ~239 N, lip shear ~72 N, lip bending ~24 N per clip
- vertical play 0.2 mm between the tooth and the window top (room for PETG and for the printed bridge over the window)

## Where the clips are (per type)
One clip per straight side, at the place of that type's lock-rib piece nearest the motor centre; always clear of the notch.
s = mm along the straight side from its middle (+ = toward the tip); 'left/right' = seen from the room.

| type | units | left clip: window centre s, window y, mm to the notch | right clip: window centre s, window y, mm to the notch |
|---|---|---|---|
| 0 | 8 | +21.9, y 107, 7.2 | +20.9, y 107, 7.2 |
| +12 | 12 | +24.7, y 110, 6.3 | +17.8, y 104, 7.5 |
| -14 | 5 | +18.1, y 103, 7.3 | +24.2, y 110, 6.2 |
| +25 | 4 | -20.0, y 67, 16.4 | +11.7, y 98, 5.8 |
| -27 | 4 | +11.6, y 97, 5.4 | -21.2, y 67, 17.2 |
| +38 | 6 | -20.0, y 67, 19.9 | +4.4, y 91, 4.8 |
| -40 | 11 | +4.4, y 90, 4.7 | -21.2, y 67, 20.9 |

## Printing (PETG)
- cover: front face down, rim up. The windows print with a flat 8 mm bridge over them; no supports.
- bracket: wall face down. The fingers stand straight up from the bed; the tooth's holding face is a ~1 mm ledge (plus a 45 deg chamfer),
  printed as a normal small overhang; no supports. Keep the slot behind each finger clean (no stringing) so the finger moves freely.
- Totals for the full set: 50 covers + 50 brackets (7 types), 100 motor straps, 50 rings. No closure screws.
- The 2 wall screws of each bracket (into the gallery wall) are unchanged.
