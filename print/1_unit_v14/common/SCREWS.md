# Pinrose v14 - screw list

## Cover -> bracket closure (as v13): 2 per unit
- **ST2.9 x 9.5 countersunk self-tapping screw, ISO 7050 / DIN 7982 C (= #4 x 3/8" flat head), stainless A2**
  (in a hardware store: בורג פח ראש שקוע 2.9x9.5, stainless)
- quantity: 2 x 50 units = 100 (+10 % spare)
- goes in from OUTSIDE, through the countersunk hole in the cover's side wall, into the printed block of the bracket (pilot 2.4 mm, already printed).
  Head ends flush (0.15 under the surface). Tighten by hand until the head is flush - do not over-tighten (it threads into plastic).
- positions (all types): one at the round end on the axis, 8 mm in front of the wall;
  one on a straight side near the tip (distance from the side middle per type below), 8 mm in front of the wall:

| type | units | tip screw side (front view) | mm from the side middle toward the tip |
|---|---|---|---|
| 0 | 8 | right | 40 |
| +12 | 12 | right | 40 |
| -14 | 5 | right | 40 |
| +25 | 4 | right | 40 |
| -27 | 4 | left | 40 |
| +38 | 6 | right | 40 |
| -40 | 11 | left | 40 |

Strength (rough): design load ~5.4 N per screw (unit 1.74 N x 5.0 + motor torque 0.15 N m over 140.7 mm); thread pull-out ~485 N, wall bearing ~325 N, shear-out to the rim ~896 N -> safety factor > 60. Motor mass 100 g is assumed (not weighed).

## Unchanged from v6/v7
- motor straps: 2 x M3 x 10 + M3 hex nut per strap, 2 straps per unit (= 4 screws + 4 nuts per unit)
- wall: 2 wood/plug screws 4 mm, countersunk (bracket holes 4.5 mm, countersink 8.5) per unit, on the axis at y 15.5 and y 95 (0), 95 (+12), 95 (-14), 95 (+25), 94.25 (-27), 95 (+38), 94.5 (-40) - the second one moved 2 mm only where the relief came within 2 mm of its countersink

Alternative closure if the plastic threads wear (many openings): M3 heat-set insert (M3 x 4, OD ~4.2) + M3 x 8 countersunk (DIN 7991) -
needs pilot 4.0 and countersink 6.3 (a parameter change in pinrose_v14.py: PILOT_D / CS_CSK_D).
