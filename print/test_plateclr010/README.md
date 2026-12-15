# Plate-clearance test: bracket m40 with 0.10 mm instead of 0.25 mm

**File:** `pinruswall_m40_clr010.stl` (bracket only, PETG, printed wall face down like every bracket, no supports).

## What changed
- This is the **v16 type m40 bracket** with the plate edge **0.10 mm** off the cover's inner wall all round. In v16 it was 0.25 mm.
  Total sideways play of the plate inside the cover drops from **0.5 mm to 0.2 mm**, side to side and along the length.
- The plate is 0.15 mm bigger all round. Nothing else on the bracket moves except the parts at the edge:
  - **Side clips:** each finger is still 2.6 mm wide, now with its outer edge 0.10 mm off the wall. The slot behind it (2.1 mm)
    and the hard stop (1.55 mm) move out with it. The tooth still reaches 1.2 mm into the window, and its heights are unchanged.
  - **Arc grippers:** each finger is still 3.0 mm wide (as v6), now 0.10 mm off the wall, with the 1.0 mm slot behind it.
    The bump still reaches 0.5 mm into the groove and sits with 0.1 mm free in it.
  - Unchanged: the lock-rib pieces under the plate (0.3 mm off the wall), the 0.2 mm vertical play at the clips and grippers,
    the channel reliefs, the wall screws and the label.

## Pairs with
**The v16 m40 cover she already printed** (`print/1_unit_v16/type_m40/cover_m40.stl`). The cover is not changed.
It does **not** pair with the v17 m40 cover. v17 made the m40 left channel go 3.5 mm deeper, which moved that cover notch and the
bracket relief (the v16 and v17 covers differ by 29 mm³ at x -27..-18, y 78..105).

## Checks (`cad/out_test_plateclr010/checks.json` + `pair_checks.json`, both ALL_OK)
- The cover rebuilt by this script is identical to the printed v16 cover_m40 (symmetric difference 0.0 mm³).
  Rebuilding at 0.25 gives exactly the v16 bracket (0.0 mm³), so the only change is the clearance.
- The full v16 check suite passes on this pair:
  - Seated, the cover and bracket do not touch (0.0 mm³). Nothing hits the motor, straps, ring or sweeps.
  - Plate edge 0.10 mm min and median.
  - Tooth engagement 1.17 mm and bump engagement 0.50 mm on both sides, the same as v16.
  - The pull-off catches at the window after the 0.2 mm play.
  - During insertion, only the teeth and bumps overlap the cover. The overlap volumes at every step are exactly v16's, so the
    push-on feels the same.
  - A tooth pressed to its stop clears the lip.
  - All finger slots are free (clip slot 2.1 / stop 1.55, arc slot 1.0, nothing below the fingers).
  - No supports: the tooth ledge is 0.9 mm over air (v16: 1.05 mm).
- Changed material vs v16 lies only in the 5.5 mm band next to the wall.

## Expected effect
Less wobble. Seated, the plate now has only 0.10 mm a side to move before it touches the wall (was 0.25 mm).
The clips and grippers latch the same way as before.
**Not printed yet.** PETG on a Bambu usually prints outer edges about 0.05-0.15 mm big. The plate's first layer (the wall face, on
the bed) is the edge that enters the cover first, and elephant's foot can widen it. If the bracket goes in too hard: turn on
elephant-foot compensation, or lightly scrape that bottom edge. If it is still too tight, 0.15 mm is the next step. If it
still wobbles in and out (up/down off the wall), the 0.2 mm vertical play at the clips is the next thing to reduce.

Source: `cad/plateclr_test.py` (CLR=0.10), `cad/plateclr_test_checks.py`, `cad/scripts/run_plateclr_test.sh`.
