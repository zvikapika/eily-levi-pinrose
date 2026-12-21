# Pinrose v18 bracket (`pinruswall_<type>.stl`) - firmer grip, the COVER IS NOT CHANGED

Each v18 bracket fits the v16 cover_m40 you already printed. Only the wall part changed; the cover, its windows and its small inner grooves are exactly as before
(rebuilt and compared: difference 0 mm3).

## What changed in the bracket
1. Gap between the bracket plate and the cover wall: **0.1 mm** all round (v17 0.25) - the value of the test bracket.
2. **Arc snaps (round end) now fill the existing groove**: the bump goes 0.58 mm into the wall (v17 0.5),
   is 5.8 mm long (v17 5) and has NO play: its holding face lies on the groove's sloped top (40.6°, v17 32°)
   with a small preload (0.08 mm), so each snap keeps pulling the cover rim onto the wall. The finger is longer and thicker
   (24 mm along the arc x 3.4 mm; v17 ~20 x 3.0).
   Pull-off per snap: ~8 N in PETG / ~14 N in PLA (v17 ~4.7 N PETG).
   Bending: 0.89 % when clicking in, 1.31 % at the hard stop (PETG limit 1.5 %, PLA 2 %; the same in both materials).
3. **Side clips: the tooth goes deeper into the window**: 1.4 mm (v17 1.2), its tip 0.2 mm under the outside surface, so you can still press it
   in through the window (~6 N PETG / ~10 N PLA). Finger 25 mm (v17 24), bending 1.13 % / 1.37 % at the stop.

## Printing (PLA now, PETG later; no supports)
- Wall face down. The arc bumps' holding faces face the bed at 40.6° (<= 45°: no support). The side-clip teeth keep
  their short flat ledge (0.9 mm over air) as in v15-v17 - it prints as a tiny bridge.
- If the bracket goes in too tight (elephant's foot on the bed side), turn on elephant-foot compensation in Bambu Studio or scrape the bottom edge lightly.

## Putting the cover on / taking it off
- Push the cover onto the bracket until the 2 side teeth and the 2 arc snaps click (a bit firmer than before).
- To take it off: press BOTH side-clip teeth in through the 2 windows and pull firmly; the arc snaps let go by themselves (sloped faces).

Checks: out_v18_m40_for_v16_cover/checks.json ALL_OK = True (every bracket checked against its existing cover: no clash except the snap preload, engagement, hold, release, insertion, strain, no supports).
