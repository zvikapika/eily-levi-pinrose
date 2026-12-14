# Pinrose v17 - channel insertion (9 types) + closure (no screws): 2 side clips + 2 arc snaps

v17 = v16 + two new types, +45 and +50 (9 types: 0, +12, -14, +25, -27, +38, -40, +45, +50), and the channel rule for ALL types:
**the whole 17 x 17 channel end goes at least 5 mm inside the cover** (every point of its straight-cut end face, measured along the
channel from where that line enters the cover's inner wall). Designed with 0.5 mm extra for a hand-cut channel: the shortest
corner goes 5.5 mm in; on the centre line the channel goes in max(10, 5 + 8.5 x tan(incidence) + 0.5) mm.
Material: **PETG for every part.** No screws, no metal, no inserts.

## Channel insertion per type and side ('left/right' = seen from the room)
incidence = angle between the channel and the wall's normal there; notch = opening along the outer surface (incl. 0.5 play each side);
'on the arc' = how much of the notch runs past the end of the straight side onto the round end; clearance = smallest distance from the
channel end to motor / coupler / crank / straps (3D) and to the side-clip and arc-snap zones and the wire gate (plan).

| type | side | incidence deg | notch mm | on the arc mm | centre line in mm | shortest corner in mm | clearance to the internals mm |
|---|---|---|---|---|---|---|---|
| 0 | left | 16.1 | 18.7 | 0.0 | 10.00 | 7.55 | 6.2 |
| 0 | right | 16.1 | 18.7 | 0.0 | 10.00 | 7.55 | 6.2 |
| +12 | left | 4.1 | 18.1 | 0.0 | 10.00 | 9.39 | 6.3 |
| +12 | right | 28.1 | 20.4 | 0.0 | 10.04 | 5.50 | 6.4 |
| -14 | left | 30.1 | 20.8 | 0.0 | 10.43 | 5.50 | 6.3 |
| -14 | right | 2.1 | 18.0 | 0.0 | 10.00 | 9.69 | 6.3 |
| +25 | left | 8.9 | 18.2 | 0.0 | 10.00 | 8.66 | 7.9 |
| +25 | right | 41.1 | 23.9 | 0.0 | 12.91 | 5.50 | 6.3 |
| -27 | left | 43.1 | 24.6 | 0.0 | 13.45 | 5.50 | 6.2 |
| -27 | right | 10.9 | 18.3 | 0.0 | 10.00 | 8.36 | 7.7 |
| +38 | left | 21.9 | 19.4 | 0.0 | 10.00 | 6.58 | 7.5 |
| +38 | right | 54.1 | 30.7 | 0.0 | 17.24 | 5.50 | 6.1 |
| -40 | left | 56.1 | 32.3 | 0.0 | 18.15 | 5.50 | 6.0 |
| -40 | right | 23.9 | 19.7 | 0.0 | 10.00 | 6.23 | 7.3 |
| +45 | left | 28.9 | 20.6 | 0.0 | 10.20 | 5.50 | 7.3 |
| +45 | right | 61.1 | 37.2 | 0.0 | 20.89 | 5.50 | 6.0 |
| +50 | left | 33.9 | 21.7 | 0.0 | 11.22 | 5.50 | 7.1 |
| +50 | right | 66.1 | 44.7 | 8.1 | 24.67 | 5.50 | 4.5 |

The channel lies on the wall (z 33-50 from the front face); the motor, coupler and crank are below z 26, so a deeper channel never reaches
them. The bracket relief follows each channel end (v7 style: 20 mm square to the channel = 17 + 2 x (0.5 play + 1.0), 0.5 mm past the end face).

## How the closure works (as v16)
- Each wall bracket (`pinruswall_<type>.stl`) has 4 spring fingers cut into the edge of its plate:
  - 2 SIDE CLIPS, one on each straight side: 24 mm long, 2.6 mm wide, 5 mm tall, with a small tooth at the free end.
  - 2 ARC SNAPS, one on each side of the round end at its widest point (y 19.25): 20 mm long, 3 mm wide,
    3 mm tall (the plate), with a small bump (5 mm long) at the free end.
  - type +50, right side: the arc snap is moved 4.25 mm toward the round end (y 15) to stay 3.0 mm clear of that type's wide notch / relief
- Each cover (`cover_<type>.stl`) has 2 small windows (8 x 3.2 mm) through its straight side walls,
  1.5 mm from the rim, and 2 small grooves INSIDE the wall of the round end (0.6 mm deep, 6 mm long, 1 mm under the rim). The grooves don't go through: 1.0 mm of wall stays.
- Push the cover onto the bracket: teeth and bumps click in (about 20 N in total).
- The side-clip teeth hold (~24 N per clip; unit ~1.8 N; safety factor 5.5 with x5);
  the arc bumps (32 deg both ways) only keep the round end quiet and never lock.

## Taking the cover off
- Press BOTH side-clip teeth inward through the 2 windows (~6 N each) and lift; the arc snaps let go by themselves.

## Where the side clips are (per type)
s = mm along the straight side from its middle (+ = toward the tip).

| type | units | left clip: window centre s, window y, mm to the notch | right clip: window centre s, window y, mm to the notch | arc snaps y (left / right) |
|---|---|---|---|---|
| 0 | 8 | +21.9, y 107, 7.2 | +20.9, y 107, 7.2 | 19.25 / 19.25 |
| +12 | 12 | +24.7, y 110, 6.3 | +17.8, y 104, 7.5 | 19.25 / 19.25 |
| -14 | 5 | +18.3, y 104, 7.5 | +24.2, y 110, 6.2 | 19.25 / 19.25 |
| +25 | 4 | -20.0, y 67, 16.4 | +13.6, y 100, 7.6 | 19.25 / 19.25 |
| -27 | 4 | +14.0, y 99, 7.7 | -21.2, y 67, 17.2 | 19.25 / 19.25 |
| +38 | 6 | -20.0, y 67, 19.9 | +7.2, y 94, 7.6 | 19.25 / 19.25 |
| -40 | 11 | +7.3, y 93, 7.5 | -21.2, y 67, 20.9 | 19.25 / 19.25 |
| +45 | not set | -20.0, y 67, 22.0 | +1.9, y 89, 7.4 | 19.25 / 19.25 |
| +50 | not set | -20.0, y 67, 23.5 | -3.5, y 84, 7.2 | 19.25 / 15 |

## Printing (PETG, no supports)
- cover: front face down, rim up (notches open upward, window tops = 8 mm bridges, arc grooves 40 deg tops).
- bracket: wall face down; all 4 fingers stand straight up from the bed; keep the slots behind the fingers clean.
- Quantities: 50 units for the 7 v16 types (unchanged); types +45, +50: quantity not set yet.
- One unit = 1 cover + 1 bracket of the same type + 2 motor straps (print the strap file twice) + 1 ring.
- The 2 wall screws of each bracket (into the gallery wall) are unchanged.
