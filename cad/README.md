# Pinrose unit v2 — CAD (build123d + trimesh/manifold)

Parametric source: `pinrose_v2.py`. All dimensions sit in one PARAMETERS block at the top. Pipeline: `bash scripts/run_all.sh`
(build → `checks_v2.py` → `render_v2.py` → `step_v2.py` → zips, ~1 min). Venv: `bash scripts/setup_venv.sh` creates `cad/.venv`
(gitignored). It reuses the shared CAD stack through a `.pth` file, because a fresh `uv pip install build123d` times out on this host.
Reference probes are in `scripts/`: `probe_refs.py`, `probe2.py` and `fit_bracket.py`, which fits the bracket into the cover.

## How the parts mate (from the STLs + media/)
- **Cover `pinrus`** is the main part. Its 3 mm floor (z 0..3) is the visible FRONT face, with the Ø41 opening for the funnel. The open back
  (z = 50) faces the wall. Cup: ID Ø41.01 at (-43.27, 15.49), OD Ø44.5, back rim z 40.2. It has 2 crank slits (2.68 wide) on the long axis,
  which are the crank journals.
- **Bracket `pinruswall`** = the back face. Its 3 mm plate outline is the cover's inner rim outline (0.000-0.003 mm, rotated 3° in the
  file). It plugs into the open back flush with the rim (wall face z_b = 0 → cover z = 50). Mapping: flip 180° about X, rotate -3°, then
  centroid-align (matrix in `out/build_log.json`).
- **Ring `pinruso`**: OD 40.3 / ID 35.56 / 3 thick. Modelled in the cup bore, flush with the back rim (z 37.2-40.2).

## Decisions
1. **Motor housing in the cover** (narrow half, axis on the teardrop's long axis x = -43, shaft toward the cup):
   - **Bulkhead** (3 mm, wall to wall) at y 54-57. The gearbox face shoulders on it, which locates the motor axially. Its U-slot
     (Ø10.4, open to the back) takes the flange boss, so the motor drops in from the open back.
   - **2 saddles** (y 65 and 100) carry the motor line-to-line on its lower half, leaving 1.0 mm to the front face.
   - **Rear stop rib** 0.5 mm behind the motor end. It stays low (to z 10) so it is clear of the end-cap terminals.
   - **Strap**: a separate print over the gearbox. 2× M3 go into heat-set inserts in 2 floor bosses. The ears stand 0.5 mm proud of the
     bosses, so tightening clamps the motor against rotation.
   - **Service**: pull the cover off the bracket, undo 2 screws, lift the motor out.
2. **Crank journals raised**: the slit bottoms go from z 11.2 to 14.1 (= axis 15.0 − wire r 0.8 − 0.1), so the crank runs COAXIAL with the
   shaft. In v1 the shaft (motor on the floor, axis ≈ 14) sat ~2 mm above the slit bottoms, so the wire needed a jog.
3. **Closing: the bracket is the back face.** It already plugs into the rim with 0 clearance, so a separate lid would add a seam and a
   part for nothing. v2 bracket changes:
   - The 54×43 opening behind the cup is filled (`FILL_BIG_HOLE`), so the crank path is closed. The small 14×17 hole near the tip is
     filled too; the wire gate replaces it.
   - The 2 v1 centre hold-down tabs are removed. They would hit the strap and the motor; the strap does their job now.
   - 2 countersunk wall-screw holes are added (Ø4.5, csk Ø8.5, heads flush on the inner face) at y 15.5 and 95.
   - 2 detent snap tabs are added (see 5).
4. **Wire exit gate**:
   - **Cover**: 2 strain-relief fins near the tip (y 119.5 / 125.5, 8 high). Each has a 1.4 wide × 4 deep notch, offset ±2.5 from the
     axis, so the lead (2 × 1.5, i.e. 3.0 × 1.5, on edge) sits in an S-bend with 0.1 grip. A tug on the lead never reaches the motor tabs.
   - **Bracket**: rounded gate slot 3.4 × 1.9 at y 132, chamfered 0.6 on both faces (grommet-like). The lead goes straight back into the
     wall, hidden. Width parameters: `LEAD_W`, `LEAD_T`, `GATE_CLR`.
5. **Cover ↔ bracket attachment**: the existing friction plug and the v1 side ribs, plus 2 detent snaps at the widest point (y 19):
   - Bracket tab: 8 wide × 1.6 × 13, with a 45/45° bump (0.8 engagement).
   - Cover: a catch block 1.0 proud on the wall, ramped both ways, so the cover pulls off by hand for service.
   - Tab strain at full deflection ≈ 1.1 % (OK for PLA/PETG).

## Measured clearances (`out/checks.json`, all checks pass)
| item | value |
|---|---|
| motor ↔ v1 shell (walls + front face), min | 1.005 mm (motor end: interior 24.63 wide → 1.04/side) |
| motor ↔ bracket | 15.9 mm (motor top 21.0 below the bracket face) |
| coupler sweep Ø9 ↔ cover (cup OD / bulkhead) | 1.0 / 1.0 mm axial |
| shaft engagement in the coupler | 8.5 mm |
| crank throw sweep: corner radius in the cup plan | 14.49 → **5.75 mm radial to the cup ID** |
| crank wire ↔ cup wall near the journals | 1.14 mm |
| crank sweep z range | 8.2 … 21.8 (front opening is at z < 3, so it is clear of the front face) |
| journal play | 0.54 mm/side across the slit, 0.1 mm under the wire |
| ring ↔ cup bore (radial) | **0.355 mm/side** (Ø41.01 vs Ø40.3) |
| axial stack-up in the cup | front face 0-3 · crank sweep 8.2-21.8 · 15.4 free · ring 37.2-40.2 · 6.8 free · bracket 47-50 |
| strap top ↔ bracket | 5.5 mm |
| pairwise interference (cover, bracket, strap, ring, motor + flange + shaft, coupler sweep, crank sweep) | 0 (contacts < 0.05 mm sliver: saddles, strap, bulkhead face, bracket plug) |
| motor + coupler + crank lowered in from the back | no clash |
| every printable STL | watertight, 1 body, 0 non-manifold edges |

## Hardware per unit (x60)
- 2× M3 × 8 socket/pan head (strap), 2× M3 heat-set insert, M3 × 5.7 × OD 4.6 (hole Ø4.0 × 6.5). For self-tappers, set `INSERT_HOLE_D = 2.5`.
- 2× wall screws Ø4 countersunk + wall plugs (bracket).

## Print orientation
- `pinrus_v2.stl`: front face down (as v1). All new features grow up from the floor. The catch blocks have 45° undersides. No supports.
- `pinruswall_v2.stl`: wall face down. The snap tabs stand up; countersinks and the gate chamfer are on top. No supports.
- `motor_strap_v2.stl`: written lying on its side (arch profile on the bed). No supports.
- `pinruso.stl`: unchanged, flat.

## Assumptions to confirm (defaults in the PARAMETERS block)
1. Motor gearbox face: boss Ø10 × 2.5, shaft Ø4 × 10 beyond the boss (`FLANGE_D/L`, `SHAFT_D/L`). Any face screw holes?
2. Brass coupler Ø7 × 14, set screws ≤ 1 mm proud (`COUPLER_*`). 14 mm is the longest that fits with 1 mm gaps, because the motor
   can't move further toward the tip without dropping below 1 mm side clearance.
3. Crank wire Ø1.6, throw 6 mm over 24 mm (`WIRE_D`, `CRANK_THROW*`). Raising the journals moves the crank 2.9 mm further from the front
   face than in v1. Check that the funnel tail still reaches it.
4. Ring position (in the bore, flush with the cup rim) and what holds it axially (it has 0.35 mm radial play and 6.8 mm free to the bracket).
5. Attachment: snaps + friction plug OK, or does he want screws? Wall screws Ø4 countersunk? Should the big bracket hole stay filled?
6. Lead size 3.0 × 1.5 (2 × Ø1.5) and the route straight into the wall behind the gate.

## v3 — Eily's changes on the printed v2 sample (`pinrose_v3.py`, output `out_v3/`, `bash scripts/run_all_v3.sh`)
Letters refer to her marked screenshot of the cover seen from the open back.
- **A** shell +3 % in plan only: outer 80 × 161 → 82.4 × 165.83, height stays 50. Local wall thickness is kept exactly (each
  inner-wall point moves with its nearest outer point; v1 walls vary 0.62–2.10 mm and still do). Front face 3 mm and bracket
  plate 3 mm unchanged. Scale origin = cup centre, so the cup, motor, saddles, bosses, journals and crank don't move.
  The bracket (back face) plate = the new inner rim outline (both holes still filled); its snap tabs follow the new walls.
- **B** cup: same Ø, total height 20 mm from the front face including the slits (journals still at z 14.1).
- **C** bulkhead removed. The motor is now located axially only by the strap clamp + saddles.
- **D** rear stop rib + both strain-relief fins removed (the bracket's wire gate stays).
- **E** strap saddle + M3 bosses kept, **F** second saddle kept. Strap and ring unchanged.
- Ring `pinruso` is a separate part that sits at the front face, in the opening (z 0–3).
- `checks_v3.py`: all printables watertight / 1 body, no clashes, motor ≥ 1.0 mm to the walls, ALL_OK.

## v4 — Eily round 2 (`pinrose_v4.py`, output `out_v4/`, `bash scripts/run_all_v4.sh`)
- Every shell wall is a uniform **1.6 mm**, grown **outward** from the v3 inner wall (`WALL_T`). The inner size is the one that
  matters, so the bracket, snaps and every inner feature are identical to v3. Outer 81.6 × 166.03 × 50.
- Anti-rotation: a **2nd motor strap** (same part, print 2) + M3 insert boss pair + saddle at y = 81 (`STRAP2_Y`). It can't go at F
  (y 100): the interior half-width there is ~17 mm, and the bosses need 20. The strap ears sit ≥ 0.6 mm from the walls.
- Hardware per unit: 4× M3 × 8, self-tapping straight into the bosses (Ø2.5 pilot holes, `SELF_TAP_HOLE_D`, no heat-set inserts per Eily).
- `checks_v4.py`: walls 1.600/1.600 mm, all printables watertight / 1 body, 0 clashes, motor ≥ 1.0 mm, ALL_OK.

## v5 — durable, hidden snap (`pinrose_v5.py`, output `out_v5/`, `bash scripts/run_all_v5.sh`)
The v2–v4 standing snap tab broke at its root when Eily pulled the cover off. It was printed upright, so the layers ran across the bend.
- **Tabs and catches removed:** the standing tabs on the bracket and the catch blocks on the cover are gone.
- **New snap (one per side, at the widest point):** a spring finger is cut into the bracket plate edge (20 × 3 mm in plan, 3 mm plate, 1 mm slot). It is printed flat, so the layers run along the finger.
- **Bump and groove:** a 0.5 mm bump at the finger's free end, with ~32° ramps both ways, clicks into a 0.6 mm groove in the cover's inner wall. The groove runs from z 46.5 to 49. The 1 mm lip up to the rim holds the bump.
- **Numbers:** bending strain is 0.56 % at full deflection (the old tab was 1.1 %; PLA yields at ~2–3 %), and the spring force is ~4.4 N per side. It is made for repeated opening and closing.
- **Invisible from outside:** the cover's outer skin is untouched. The groove leaves 1.0 mm of wall and stops 1 mm below the rim. The finger is in the bracket, which sits against the wall.
- **Printable:** both parts print without supports. The bump overhang is 32°, and the groove top is a 0.6 mm bridge.
- `scripts/snap_detail_v5.py` → `out_v5/pinrose_v5_snap_detail.png`. `checks_v5.py`: ALL_OK, no clashes at the seat, and the wall left at the grooves is 1.00 / 1.01 mm.

## v6 — captive nuts + 30 mm cup (`pinrose_v6.py`, output `out_v6/`, `bash scripts/run_all_v6.sh`)
- **Bosses:** the Ø8 strap bosses split when Eily tightened the self-tapping M3. There is no thread in plastic any more. Each of the 4 bosses is now Ø10, with a Ø3.3 clearance hole down to z 7 and a side slot for a captive **M3 hex nut**. The slot is 5.9 wide and 2.8 tall at z 9.6–12.4, leaving 2.6 mm of boss above the nut. The strap 1 slots open toward the cup (the gap to strap 2 is only 5 mm); the strap 2 slots open toward the tip.
- **Hardware per unit:** 4× M3 × 10 screws + 4× M3 nuts. Slide each nut into its slot before fitting the motor.
- **Cup** (the inner cylinder holding the crank shaft): 30 mm tall from the front face (was 20), slits included.
- `checks_v6.py`: ALL_OK, 0 clashes. Rays confirm the screw holes are open to z 7, the slots are open on their side, and the cup top is at z 30. Detail: `out_v6/pinrose_v6_nut_detail.png`.

## Field cutting jig for cable notches (`jig/notch_jig.py`, output `out_jig/`)
Eily wants to bring the 17×17 electric channel into a unit at any position or angle, deciding on site. The jig guides an **18 × 17.5 mm U-notch from the rim** in the 1.6 mm PLA wall.
- **Two shapes:** `notch_jig_straight.stl` for the straight sides and the tip; `notch_jig_round.stl` for the round end (inner R ≈ 41.5, with 0.8 mm play because that arc isn't a true circle).
- **How it fits:** a U-channel that slides over the wall from the rim, with the top plate resting on the rim and a centre mark on the outer edge.
- **Rev 3 (current):** after rev 2 the middle part still hung on a narrow neck above the drill holes (Eily's slicer view). The middle part is gone: two end blocks are joined only by a full-width band under the notch line. The opening between the blocks is the notch. Its side faces guide the saw (blade on the opening side, 0.5 mm offset), the band's top edge is the saw stop and the knife line, and the drill guides sit as dog-bones in the bottom corners (3/4 of the circle in solid material). The weakest cross-section is 84 mm² (straight) / 86 mm² (round), with no neck. Printed **top plate on the bed** (rev 3b): band-down stood on two thin cheek strips and the first layer came loose (Eily, Ultimaker 2+). Upside down, each end block starts on a solid rectangle, and the band is the only bridge (19 mm). The round jig got a flat outer back (a stronger outer cheek).
- **Rev 1–2 cutting guides (superseded):** two 1.0 mm saw slots whose bottoms stop the blade at 17.5 mm, two Ø2.5 corner-relief drill guides (tangent to the cut lines), and a 3 mm knife slit on the **outer cheek only** whose top edge is the knife line for the bottom of the notch.
- **Strength (rev 2, after Eily noticed the middle hung on a sliver by the drill holes):** the inner cheek stays whole and a solid band runs under the knife slit (cheeks 30 mm deep). The material holding the middle part below the notch line went from 17 mm² to 64 mm² (`jig/weakest_section.py`).
- **Virtual fit on v6** (`jig/fit_check.py`, `jig/ray_check.py`): 0 overlap with the cover. Play per side: 0.15 mm on the straight jig, ~0.4 mm on the round jig. Picture: `out_jig/notch_jig_views.png`.
- Print with the top plate on the bed, no supports, 100 % infill.

## Trunking connectors (`connectors/connectors.py`, output `out_connectors/`)
For the 17×17 snap-lid cable trunking that carries the power to the units. Following Eily's brief, the connectors go **over** the trunking ends, which hides imperfect cuts, and they are delicate: 1.2 mm walls, 12 mm sockets, 0.25 mm play. On a wall or floor each sleeve is a U with **no wall-facing side**: it sits flat on the surface and the cable passes inside. Free (3D) arms get closed sleeves. A convex hub closes odd-angle corners, and every root stays on the room side of its surface, so the hub never pokes into a wall.
- **Starter set:** straight coupler, elbows (90 / 45 / 135), tee, cross, Y-120, end cap, and inside corners for wall↔floor, wall↔ceiling and wall↔wall.
- **Exact connectors:** `connectors.py pinrose-junctions.json` (exported from the sim) makes one connector per junction.
- **`check_connectors.py`:** pushes a 17×17 stub into every arm (0 overlap) and checks the cable path is open from every mouth to the centre. It also renders `connectors_starter_set.png`.
- **To confirm:** the real trunking size (`PROFILE_W/H`), the lid side and the play. In-plane connectors print with their open back on the bed; 3D corners need supports or a different orientation.
- **Rev 4:** no corner drill guides. The dog-bone holes straddled the notch corners, so after the tab was snapped out they stayed as small round bites outside the square (Eily's print). The saw cuts end on the band and the knife score joins them; file the corners.

## v7 — printed openings for the electric channel (`pinrose_v7.py`, output `out_v7/`, `bash scripts/run_all_v7.sh`, ~75 s)
Eily (Dec 1) wanted the units ready for the channel instead of cutting each one, at the middle of a straight side, on either side.
Option 1 (mirror pair with real openings) vs option 2 (one part with knock-outs on both sides): **v7 = option 2**, one cover + one bracket for all 60.
- **Size:** taken from the cutting jig she already uses (`jig/notch_jig.py`): 17 × 17 channel, opening **18 wide × 17.5 deep from the rim**
  (`CONDUIT_W/H`, `CONDUIT_CLR` 0.5). Centre = middle of the OUTER straight line (`NOTCH_AT` 0.5): (-65.0, 87.5) and (-20.1, 86.5).
- **Cover `pinrus_v7.stl`:** on both sides, a U-score on the INSIDE face along the opening outline, groove 1.0 wide × 0.8 deep, so 0.8 mm
  of the 1.6 wall is left (`KO_GROOVE_W`, `KO_SKIN`). The outer surface is identical to v6 (checked: 0.000 mm change). The bottom groove has
  a 45° roof (prints without support). To open: knife from the inside along both side grooves from the rim, bend the tab out, it breaks
  on the bottom groove. Panel 478 mm³, held by 42 mm² of skin.
- **Bracket `pinruswall_v7.stl` (all units):** relief 20 × 10.5 mm (from the inner wall face) through the plate on both sides, so the
  channel reaches 10 mm inside (`CONDUIT_IN`, `RELIEF_SIDE`). The 2 side ribs ("cubes", y 59-80) are moved 5.8-7.0 mm toward the round end,
  3 mm clear of the relief (`RIB_GAP`). Two stiffening ribs 2 × 4 mm on the inner face (x = axis ± 5.75, y 66-116) flank the y 95 wall
  screw: the narrowest section through the relief zone has I = 200 mm⁴ vs 61 mm⁴ in v6 (area 61.5 vs 81.3 mm²). Plate left from the
  Ø4.5 screw hole to each relief: 5.5 mm.
- **Unchanged (checked by volume diff):** snap fingers/grooves (0 mm³), everything below z 32 in the cover (motor housing, bosses, cup), the
  cover-on-bracket ride-over by dz, straps, ring, wire gate, wall screws.
- **Alternative `out_v7/alt_open_sides/`:** `pinrus_v7_open_left/right.stl` (+ STEP) with the opening already cut on one side (named as seen
  from the front, tip up). Same v7 bracket.
- `checks_v7.py`: ALL_OK. 17×17 test channel 10 mm inside: 0 overlap with the opened cover, bracket, straps, motor; gap 0.50 mm all round.
  Entry angle limit with the 18 mm opening: ±3.5° off square (widen `NOTCH_W` for angled channels). Renders: `pinrose_v7_opening_{left,right}.png`,
  `_bracket_relief.png`, `_exploded.png`, `_assembled_channels.png`.

## v8 — one wide knife-cut band per side, channel at up to ±45° (`pinrose_v8.py`, output `out_v8/`, `bash scripts/run_all_v8.sh`, ~3 min)
Eily (Dec 2): in her layout every unit is within 45° of square to a straight side, so the 17×17 channel must fit at any angle
-45..+45° and reach 10 mm inside (the rough end cut hides inside). Instead of fixed score lines she wants one thin band she cuts
with a knife where the angle needs it. Band and relief are centred exactly on the middle of each outer straight line (Eily, binding;
check: 0.000 mm off). The v7 open-left/right covers are dropped.
- **Cover `pinrus_v8.stl`:** on both sides a band **27 wide × 17.5 deep from the rim** (`BAND_W`, `BAND_D`) where the 1.6 wall is thinned
  from the INSIDE to **0.8 mm** (`BAND_SKIN`). 27 = what a 17 mm channel needs at 45°: 17/cos45 + 1.6·tan45 + 2×0.5 = 26.6.
  Opening needed per angle (centred): 0° 18.0 · 15° 19.0 · 30° 21.6 · 40° 24.5 · 45° 26.6 mm. Outer face identical to v6/v7 (0.000 mm).
  - Why 0.8 and not 1.0: 0.8 = exactly 2 lines of the 0.4 nozzle, so the outer wall line is printed the same in and beside the band
    (no ghosting). 1.0 = 2.5 lines, and the slicer would widen or shift lines in the band only, which can show on the outside. 0.8 mm PLA
    cuts with 2-3 knife passes and, held on 3 edges, survives handling (v7 used the same skin under its score).
  - No extra bottom groove: it would have to go thinner than the 2-line skin, which risks a visible line outside. The band bottom is a
    sharp inside corner (0.8 → 1.6 step at z 32.5), so the bent-out piece breaks there and the knife can run along that step.
  - Guide ticks (`TICKS`): 0.6 wide, 0.4 deep slots in the thick wall right below the band, at the centre (4 mm long), ±9 (= the 18 mm
    square opening, 3 mm) and ±13.5 (band edges, 2 mm). They never touch the skin (1.2 mm wall left at a tick).
- **Bracket `pinruswall_v8.stl`:** the relief on each side is the exact envelope of every allowed channel (any angle -45..+45, any offset
  whose opening fits the band, end at most 10 mm past the inner face) + 0.5 mm. It is 27 wide at the wall, 48 wide at 10.5 mm deep. Swept
  check: 111 channel positions per side, min gap 0.50 mm.
  - Side ribs ("cubes", Eily: split, never just slide them): each v6/v7 rib (20 long) is now TWO pieces of 12 mm, one toward the tip and one
    toward the round end, same height (z 36-47) and same 1.23-1.30 mm gap to the cover wall as v7. Lock length per side 24 vs 20 mm in v7.
    Pieces at s = ±(23.9..35.9) from the band centre: 10.4 mm clear of each band edge, 3.0 mm clear of the relief.
    Cover y: left 49.9-62.7 and 107.4-120.2, right 50.9-63.8 and 108.3-121.1.
  - Stiffeners (`STIFF_*`, 2 × 4 mm under the plate's inner face): a pair at axis ±5.75 (y 44-102) flanking the y 95 wall screw (0.5 clear
    of the Ø8.5 countersink), a cross rib at y 101 and a 3 mm centre rib y 101.5-128 through the narrow neck.
  - Narrowest bending section in the changed zone (y 44-124): v8 I = 156 mm⁴, A = 51 mm² (y 99.5); v6 in the same zone I = 45 mm⁴
    (A 61, y 124, unchanged tip); v7 I = 200 mm⁴ (A 61.5). Whole plate min I = 40.2 mm⁴ at y 128 in v6, v7 and v8 (unchanged tip).
    Least cross-section AREA is lower than v6: 47 mm² at the y 95 screw hole (v6 97 mm²) because the plate is narrower there; Ø4.5 hole
    edge to relief 4.7 mm, countersink rim to relief 2.7 mm (v7: 5.5 / 3.5).
- **Unchanged (volume diff 0.000 mm³ vs v7):** snap zone of cover and bracket, everything in the cover below z 28 (motor housing, bosses, cup),
  cover-on-bracket ride-over, straps, ring, wire gate, wall screws.
- `checks_v8.py`: ALL_OK. Test channels at 0°, +45°, -45° on both sides, 10 mm in: 0 overlap with the cover (band cut open), bracket, straps,
  ring, motor, crank; 0.50 mm gap to the bracket and to the band edges. Sections in `out_v8/_sections_v6_v7_v8.csv`.
  Renders: `pinrose_v8_band_{left,right}.png` (outside / inside / cut for 45°), `_bracket_relief.png`, `_channels_assembled.png`, `_exploded.png`.
  Raw STEPs are not committed (git-ignored); `pinrose_v8_step.zip` holds the assembly + cover + bracket.

## v9 — 42 mm band, channel passes THROUGH the unit at tilt 0 / ±20° (`pinrose_v9.py`, `out_v9/`, `bash scripts/run_all_v9.sh`, ~7 min)

Eily's sponge grid puts each unit in the middle of a straight 17 × 17 channel that enters one straight side and leaves through the
other. The unit is tilted 0°, +20° or −20° from square. Wires for the next units run inside the cover, past the motor.
- **Real geometry, not the sim teardrop.** The CAD's straight sides are at 16.1° to the axis; the sim's idealised teardrop uses 20.6°.
  Incidence: tilt 0 → 16.1° on both sides; tilt ±20 → 3.9° and 36.1°. `passthrough()` solves the line offset on the real outline.
- **Band 42 × 17.5** (40 asked; the operator asked for 42 if it fits, and it fits with the lock ribs). 0.8 skin, outer face unchanged
  (0.000 mm vs v8), centred on the middle of each outer straight line. Best margin of the needed opening (incl. 0.5 play) to the band
  edge: tilt 0 10.9 mm, +20 2.1 mm, −20 3.1 mm (with 40 mm: 9.9 / 1.1 / 2.1).
- **Standard cuts and guide ticks** (from the centre tick, + = toward the tip, on both sides): tilt 0 −10.5…+10.5 (21 mm). Tilt 20, the side
  hit nearly square: 0…+21 (centre tick to the tip-side band edge). The side hit steeply: −21…+7 (28 mm). Ticks are at 0, ±10.5, +7, ±21.
  Slack of the needed openings inside these cuts, on top of the 0.5 play: 0.41 / 1.43 / 0.62 mm.
- **Lock ribs:** 2 × 12 mm per side (24 mm, as in v8), now at s ±31.4…43.4 (y 43–56 and 115–128). That is 10.4 mm from the band edges,
  3.0 mm from the relief, and 14–15 mm from the ends of the straight wall. The rib-to-wall gap is the same as v8.
- **Bracket relief** = envelope of the channel anywhere in the 42 mm band at 0–45°, 10 mm in, +0.5 (s ±30.7…31.7, w −10.5).
  The 185-case sweep gives a 0.50 mm min gap. Extra stiffeners: a 5 × 6 rib on the axis (y 101.5–116) and the pair beside the y 95 screw
  is 5.5 deep (y 94–102). Narrowest section in the changed zone (y 44–124): v9 I = 187 mm⁴ (y 93.5), min area 53.1 mm² (y 95.5),
  vs v8 156 mm⁴ / 47.1 mm². Whole-plate minimum (unchanged tip, y 140): 24.6 mm⁴, the same in both.
- **Wire path** (`wirepath_v9.py`: 0.5 mm voxels, EDT, widest path). From the channel outside one side to the channel outside the other,
  for every tilt. Widest bundle 16.5 / 16.1 / 15.6 mm (limited by the 17 mm channel itself). An 8 mm bundle clears everything by
  ≥ 3.8 mm. The path runs at z 35–41, over the motor and straps and under the bracket; the crank/coupler sweeps are ≥ 32 mm away.
- `checks_v9.py`: ALL_OK. Renders: `pinrose_v9_band_{left,right}.png`, `_passthrough_assembled.png`, `_passthrough_side.png`,
  `_bracket_relief.png`, `_exploded.png`. `pinrose_v9_step.zip` = assembly (with the pass-through channels) + cover + bracket.

## v10 — no knife band: 7 cover types with exact notches, the channel end hidden inside (`pinrose_v10.py`, `out_v10/`, `bash scripts/run_all_v10.sh`, ~15 min)

> **SUPERSEDED by v11 (Dec 7):** Eily's final spec is printed channel STUBS coming out of the unit (below). v10 is kept as
> built; do not print a batch from v10.

Eily (Dec 5–6): the wall grid is square (straight 17 × 17 channels, horizontal + vertical), every channel cut is a plain 90° cut, and
there must be no visible seam between channel and unit. In v10 the straight-cut channel end goes INTO the cover and is hidden there;
each type has an exact printed U-notch on both straight sides. (The first idea of the brief, an outside printed socket + hidden
tongue, was replaced by the operator mid-run: it only moved the seam.)
- **7 types, none a mirror of another**: 0, +12, −14, +25, −27, +38, −40° (`cover_t0/p12/m14/p25/m27/p38/m40.stl`). Her Version 2 by
  nearest type: 8 / 12 / 5 / 4 / 4 / 6 / 11 (= 50; max change 6°, mean 2.9°; `scripts/recount_v10.py`). Sign: **+ = seen from the room
  with the channel horizontal, the unit is turned counter-clockwise** (cover frame: channel direction (cos τ, sin τ)).
- **Incidence** on the real outline (straight sides at 16.1° to the axis), left / right: 0 → 16.1 / 16.1; +12 → 4.1 / 28.1;
  −14 → 30.1 / 2.1; +25 → 8.9 / 41.1; −27 → 43.1 / 10.9; +38 → 21.9 / 54.1; −40 → 56.1 / 23.9°.
- **Notch** per side: U open to the rim, 17.5 deep, side faces parallel to the channel sides, 0.3 clear per side (17.6 square to the
  channel). Width along the wall 17.7 (2°) … 33.9 mm (56°).
- **Channel end** square; short edge 8 mm past the outer face, long edge 8 + 17·tan(incidence) = 8.6 (2°) … 33.3 mm (56°). The two ends
  of a type stay 18.8–27.4 mm apart (no shortening needed); they never reach the motor, straps or crank/coupler (≥ 5 mm, checks).
- **Line offsets** (`OFFSETS`, from `opt_offsets_v10.py`): max notch margin per type, then +38 moved toward the tip and −40 toward the
  round end so their deep ends don't eat the same strip of the ONE bracket (narrowest central plate 8.0 mm instead of 3.2), with the
  notches ≥ 21.8 mm from the straight-wall ends, the cover-lock ribs on the straight walls and the relief ≥ 2.7 mm off the y 95 screw.
- **Inside the cover** per channel end: a guide fin beside each channel side (2.0 thick, 0.3 clear, top z 46), a stop lip at the end of
  the short-edge fin (2.5 thick, overlaps the end face 2.5 mm = PVC wall + 1.5), one crush rib per fin (0.5 proud = 0.2 interference).
  Every fin/stop/rib underside is one 45° plane rising inward from the side wall.
- **Printing:** front face down, rim up; the notches open upward. All new downward faces are 45°: no supports, no bridges, every type.
- **One bracket for all 7 types:** relief = union of every type's channel end + fins + 0.5; cover-lock ribs 2 × 12 mm per side, 3 mm
  from the relief. Wire exit: deeper stiffeners cut 8 mm past each end face; a 3.5 mm web under the plate in the channel zone (y 58–120,
  ±16 mm) keeps the weakest section at the unchanged tip (I 24.6 mm⁴, area 32.8 mm², = v9). In the channel zone (y 44–124) the
  narrowest section is I 159 mm⁴ (y 98.5) / area 54.3 mm² (y 110.5), vs v9 187 mm⁴ / 53.1 mm²: 15 % less stiff there, still 6.5× the tip.
- **Wire path** (voxel EDT, channel modelled hollow with a 1.0 wall): widest bundle ≈ 9.5 mm for every type, so an 8 mm bundle has
  ≈ 0.75 mm spare all round (v9: 15 mm). Bottleneck = the turn from the channel bore under the bracket web.
- `checks_v10.py` → `out_v10/checks.json`. Renders: `pinrose_v10_front_<type>.png` + `_front_all7.png` (from the room),
  `_notch_{t0,m40}.png`, `_inside_{t0,p25,p38,m40}.png`, `_bracket.png`, `_exploded.png`. `pinrose_v10_step.zip` = assembly (type-0
  cover + every type's channel ends) + the 7 covers + bracket. Print set: `print/1_unit_v10/`.

## v11 — printed channel STUBS + neck into the real channel, 7 cover types, one bracket (`pinrose_v11.py`, `out_v11/`, `bash scripts/run_all_v11.sh`, ~20 min)

Eily (Dec 7, final; supersedes the v10 notches): each unit carries its own short piece of channel. On each straight side a printed
stub comes OUT of the cover, the two stubs are collinear (one channel line through the unit), and the real straight wall channel is
always cut square and butts the stub's end shoulder. Nothing of the real channel enters the unit any more.
- **7 types** (v10 lines, offsets and sign): 0, +12, −14, +25, −27, +38, −40° → `cover_t0/p12/m14/p25/m27/p38/m40.stl`. Her Version 2
  counts by type: 8 / 12 / 5 / 4 / 4 / 6 / 11. **+ = seen from the room with the channel horizontal, the unit is turned CCW.**
- **Stub:** 17 × 17 outer, 3 faces (two sides + front face), open to the wall, 1.6 mm walls (bore 13.8 wide, 15.4 to the wall; the
  cover wall is 1.6 too = 4 lines of 0.4). **20.0 mm visible on the stub axis**, from the point where the axis leaves the cover outline
  to the square end shoulder (checked by rays: shoulder at 20.00 at 8 points, i.e. square to the axis). Because the stub leaves a slanted
  wall, its two edges show different lengths: 17.6 / 22.4 (0°) … 7.4 / 32.6 mm (−40° left side, incidence 56°); per type in
  `build_log.json` → `visible_edges_mm`. Lid-groove line on the front face: 0.8 wide × 0.4 deep on the axis (`GROOVE_*`; set the offset
  and size to match her real channel).
- **Neck** (slides inside the real channel): 14.7 × 14.7 outer (= assumed 15 × 15 inner − 0.3, 0.15 a side incl. front and wall side;
  front face z 34.15 = 1.15 below the stub's front face), 12 long, 1.2 walls, 3-sided (open to the wall), 0.8 × 45° lead-in at the tip,
  0.6 chamfer on the wall-side edges (so it also drops into a lid-off trunking base from the front), 3 light crush ribs (both sides +
  front, 0.3 proud = 0.15 interference, ramped ends). Inside, a 2 mm taper steps the stub bore down to the neck bore. The shoulder
  (1.15 mm all round) is wider than the real channel's 1.0 wall, so the end of the real channel is fully covered: one clean cut line.
- **Wall opening:** the stub bore goes through the cover wall (13.8–24.7 mm along the wall, by incidence); the bracket plate edge
  closes its top 3 mm from inside.
- **Bracket `pinruswall_v11.stl` (one for all 7):** the v6 plate, uncut (symdiff vs v6 in z 47–50 = 0). Only the split cover-lock
  ribs (2 × 12 mm per side, 24 mm as v9/v10) are slid 3.0 mm clear of the union of all 7 types' wall openings (+6 mm inward).
  Weakest section = the unchanged tip (I 24.6 mm⁴, as v10); the channel zone no longer has a relief.
- **Wire path** (voxel EDT from one real channel, 4–12 mm beyond the neck tip, through neck, stub, wall opening, over the motor, to the
  other): widest bundle 10.9–11.5 mm for every type (8 mm bundle: ≥ 1.4 mm spare all round; v10 9.5). Bottleneck = the neck bore
  (12.3 wide). Path at z 39–41, ≥ 12.7 mm from the motor.
- **Printing (honest):** cover front face down, rim up, as before. The stubs and necks are troughs opening UPWARD, so their inside
  needs nothing, and nothing inside the unit needs support (check: 0 mm² of new overhang inside the outline, every type). But each
  stub's front face (z 33) and neck front face (z 34.15) hang 33 mm above the plate: **support is needed under both stubs, every type**
  (≈ 1010 mm² of downward face, support footprint 1020–1070 mm² per cover). Use tree supports "touching build plate" only, support
  interface on, Z distance 0.2. The stub front face is visible from the room, so it carries the support marks (light sanding / the
  interface setting). Rim-down is worse: 7400 mm² of ceiling (the whole front face + cup) would need support inside the unit. A hidden
  45° rib inside the open stub cannot help: the stub's floor is its lowest part.
- **Install order (needs her real channel):** with a trunking (base + snap lid), screw the bases and the bracket to the wall, lay
  the wires, press the cover on (the necks drop into the bases), then snap the lids on up to the stub shoulders. A closed square tube
  cut to length between two units cannot be slid onto both necks.
- `checks_v11.py` → `out_v11/checks.json` (ALL_OK). Renders: `pinrose_v11_unit_p25_{front,side,end,back,views,iso}.png` (one unit, no
  outside channels), `_front_<type>.png` + `_front_all7.png`, `_neck_closeup.png` + `_neck_section.png`, `_exploded.png`,
  `_inside_{p25,m40}.png`. `pinrose_v11_step.zip` = assembly (+25 cover with its 2 real channels) + 7 covers + bracket. Print set:
  `print/1_unit_v11/`.

> **SUPERSEDED by v12 (Dec 9):** the stubs hang in the air when printed and the artist wants the channel to stay straight.

## v12 — 7 complete unit sets (cover + its OWN bracket), exact notches, the real channel runs straight THROUGH the unit (`pinrose_v12.py`, `out_v12/`, `bash scripts/run_all_v12.sh`, ~15 min)

Eily (Dec 9, final): 7 units, each a different angle, INCLUDING the wall bracket; matching notches that the channel goes into. The
real straight 17 × 17 channel is **not cut at the unit at all**: it lies on the wall, enters one straight side and leaves the other in
one line (like v9, but with printed notches instead of a knife band).
- **Types** (v10 lines/offsets/sign): 0, +12, −14, +25, −27, +38, −40° → `cover_<type>.stl` + `pinruswall_<type>.stl`, type keys
  `t0 p12 m14 p25 m27 p38 m40`. **+ = seen from the room with the channel horizontal, the unit is turned CCW.** Version 2 counts:
  8 / 12 / 5 / 4 / 4 / 6 / 11 (= 50 units).
- **Continuous for every type** (no fallback needed). The full channel (z 33–50, modelled 320 long) clears everything: 7.0 mm to the
  motor, 4.5 mm (+38: 4.8) to the straps, ≥ 23 mm to the coupler/crank sweeps, 0.3 to the notch faces, 0.5 to the bracket; 0 overlap
  with every part; it passes ≥ 5.2 mm from both wall-screw countersinks. The v6 y 95 screw sat under the channel for all 7 lines, so
  the second screw moved per type (below).
- **Cover:** v6/v8 shell + the v10 U-notch on each straight side (open to the rim, 17.5 deep, faces parallel to the channel, 0.3 a
  side = 17.6 square to the channel; along the wall 17.7–33.9 mm by incidence, 2.1–56.1°). No fins, stops, stubs: nothing sticks out of
  the outline. Type text embossed 0.6 on the inner floor in the tip (cap 8 mm, DejaVu Sans Bold, reads from the wall side). Outer face
  vs v6 unchanged outside the notches; snap zone and motor housing identical.
- **Bracket per type** = v6 plate + v9 stiffeners + v10 web, then the type's own relief (channel + 0.5 a side and over the front face:
  **18.0 × 17.5 deep**) cut through, bridged by a **tunnel**: two 2.5 mm walls along the channel + a 3.0 mm roof at z 29.5–32.5 (3.5 mm
  over the motor, 1.0 over the strap tops), stopping 0.3 inside the cover wall. A 12 mm **lead window** in the roof (nearest the motor's
  end cap) lets the motor leads into the channel: open the channel lid there (hidden inside the unit). Cover-lock ribs split/slid ≥ 3.0
  clear of the relief (2 × 12 mm per side = 24, as v9). Wall screws: y 15.5 (unchanged) + a **second screw per type** on the axis
  6.5 mm clear of the tunnel: y 105.5 / 106.5 / 106.25 / 110.25 / 110.25 / 76.75 / 114 (0 / +12 / −14 / +25 / −27 / +38 / −40); the
  old y 95 hole is filled. Type text embossed 0.6 on the inner face (cap 6, mirrored so it reads on that face). Weakest section is the
  unchanged tip (I 24.6 mm⁴ = v9). Each bracket only fits its own channel line; the label says which.
- **Wires** run inside the channel straight through the unit (bore 15 × 15 assumed, clear of every part); motor leads through the roof
  window into the channel.
- **Printing:** covers front face down, rim up: notches open upward, label on an upward face → no support, no bridge (0 mm² new
  overhang, every type). Brackets wall face down: no support; the tunnel roof is an **18 mm bridge** between its two walls
  (515–761 mm² per type, nothing else overhangs). Strap and ring as before.
- **Install:** channel on the wall first (straight, uncut), bracket over it (the tunnel straddles it) with its screws, motor leads
  into the channel through the lid, then press the cover on (the notches drop over the channel).
- `checks_v12.py` → `out_v12/checks.json` (ALL_OK, ~8 min): STLs, cover × own bracket = v6 snap contact only, cover/bracket × motor,
  straps, ring, sweeps = 0, channel × all = 0 and +0.25 grown = 0, notch rays 8.80 at 12 points per side, notch bottom z 32.5,
  relief rays (roof at z 32.5, half width 9.0), lead window open, bracket insertion path, outer face/snap/motor housing vs v6, lock
  ribs, screw holes + driver columns, labels (emboss volume), overhangs, bracket sections vs v9. `scripts/summary_v12.py` prints the
  table. Renders: `pinrose_v12_front_all7.png` (+ `_front_<type>.png`), `_unit_<type>.png` (front / side / back, no outside channels),
  `_exploded.png` (+25), `_inside_m40.png`. `pinrose_v12_step.zip` = assembly (+25 with its channel) + 7 covers + 7 brackets.
  Print set: `print/1_unit_v12/type_<type>/` (cover + bracket) + `common/` (strap, ring) + `pinrose_v12_printables.zip`.

> **SUPERSEDED by v13 (Dec 11):** the artist wants v7 logic back (channel ends inside the unit), open notches per angle, and a closure that holds.

## v13 — v7 logic per angle (open notches, channel ends 10 mm inside, v7 relief) + a SCREWED cover-to-bracket closure (`pinrose_v13.py`, `out_v13/`, `bash scripts/run_all_v13.sh`, ~15 min)

Eily (Dec 11): "v12 is not good. A file like v7 but with the notch open in the cover, for the 7 angles. The snap does not close well
(motor weight + motion + any position on the wall). Something small may show from outside."
- **Types** 0, +12, −14, +25, −27, +38, −40° (keys `t0 p12 m14 p25 m27 p38 m40`, sign as v10: + = unit turned CCW seen from the room
  with the channel horizontal); per type `cover_<type>.stl` + `pinruswall_<type>.stl`; strap + ring common. Counts 8/12/5/4/4/6/11.
- **Notch position (artist correction, mid-run):** on both sides the notch is centred on the MIDDLE of the outer straight line
  (v7 NOTCH_AT 0.5) for every type; only its angle changes. Each side therefore has its own channel line: left and right channels are
  parallel but not collinear. Perpendicular offset between them: 0: −1.0, +12: −10.3, −14: +9.9, +25: −19.9, −27: +19.5,
  +38: −28.4, −40: +28.1 mm (`left_right_channel_line_offset_mm`). (Even type 0 is 1.0 off: the two side middles differ by ~1 mm.)
- **Cover:** v6 shell + an OPEN U-notch per straight side, faces parallel to the channel, 0.5 play a side (18.0 square to the channel),
  17.5 deep from the rim. Channel end = square cut 10 mm past the inner wall face on its centre line; where the short-edge corner would
  stop short of the inner face (the open notch would show a gap) that side goes deeper so both corners are ≥ 2.0 inside:
  +38 right 13.74, −40 left 14.64. Corner insertion past the inner face per side is in `build_log.json` (`corner_insertion_past_inner_face_mm`).
  The two ends stay 12.5–21.5 mm apart; channel ≥ 7.4 to the motor, ≥ 6.0 to the straps.
- **Bracket per type** = v6 plate + v9 stiffeners + v10 web; relief per side (v7 style) = the channel end footprint + 1.0 side margin
  over the 0.5 play (20 square to the channel) and 0.5 past the end face, through the plate and everything below. Lock ribs split
  ≥ 3.0 clear of the relief (2 × 12 per side; on the tip-screw side of +38/−40 the screw block replaces the tip piece: 12 + 9).
  Wall screws y 15.5 + y 95 (y 97 for +38/−40, where the relief came within 2 mm of the countersink). 2 tip ribs beside the wire gate
  (y 124–146) give back the stiffness the 0.25 plate clearance took (min section I ≥ 5.6 × v7 in y 25–135).
- **Closure:** 2 × ST2.9 × 9.5 countersunk self-tappers (ISO 7050, = #4 × 3/8" flat head) through the cover side wall into printed
  bracket blocks, z 42 (8 mm in front of the wall): one at the round end on the axis, one 40 mm from the middle of a straight side
  toward the tip (right side for 0/+12/−14/+25/+38, left for −27/−40: chosen so the screwdriver path is not crossed by that type's
  channel, 100 mm free). Cover: pad 1.2 inside the wall (45° underside) → 2.8 mm under the head, teardrop Ø3.2 hole, Ø5.8 90°
  countersink (head 0.15 under flush). Block 9 × 8.5 × 13.5, 0.2 off the pad, teardrop pilot Ø2.4 × 7.5 (6.65 mm of thread).
  Strength: design load ~5.4 N per screw (unit 1.74 N × 5 + 0.15 N m motor torque), pull-out ~485 N, wall bearing ~325 N → SF > 60.
  Fit: plate edge 0.25 off the cover wall (v6 0 = press fit once printed), lock ribs 0.3 off the wall (v6 1.2–1.3), snap bump 0.35
  (v6 0.5): goes on without force, the screws take out the play. `out_v13/SCREWS.md` = screw list.
- **Printing:** covers front face down (notches open upward, pads 45°, teardrop holes): no supports, no bridges. Brackets wall face
  down: blocks grow from the plate, teardrop pilots: no supports.
- `checks_v13.py` → `out_v13/checks.json` (ALL_OK, ~8 min). Renders `pinrose_v13_front_all7.png` (+ per type), `_unit_<type>.png`,
  `_closure.png` (pads, blocks, sections through both screws), `_exploded.png` (−40). `pinrose_v13_step.zip` = −40 assembly + 7 covers +
  7 brackets. Print set `print/1_unit_v13/`.

> **SUPERSEDED by v14 (Dec 11):** the artist: "the channels always continue in a straight line, no zig-zag".

## v14 — v13 with ONE straight channel line through the unit centre for every type (`pinrose_v14.py`, `out_v14/`, `bash scripts/run_all_v14.sh`, ~15 min)

Only the notch placement changed from v13. Per type the channel is ONE line through M = midpoint between the middles of the two outer
straight lines (cover frame M = (−42.57, 86.96)), at the type's angle. Both notches sit where that line crosses the straight sides
(collinear, left/right line offset 0.000), faces parallel to the channel, 0.5 play, 17.5 deep; channel end 10 mm inside on the centre
line, both corners ≥ 2 inside (+38 right 13.74, −40 left 14.64, as v13). Notch-centre move from the side middle (+ = toward the tip):

| type | left | right | min margin of the opening to the end of the straight line |
|---|---|---|---|
| 0 | +0.52 | −0.52 | 47.7 |
| +12 | +5.16 | −5.84 | 41.5 |
| −14 | −5.72 | +4.95 | 42.6 |
| +25 | +10.05 | −13.17 | 32.5 |
| −27 | −13.34 | +9.92 | 33.1 |
| +38 | +15.31 | −24.21 | 18.0 |
| −40 | −25.17 | +15.36 | 17.4 |

- At 0° the notches are 0.52 off the side middles: the two side middles are 1.04 mm apart square to a 0° line (the two straight
  lines differ in length, 117.45 / 115.16), so one straight line through M passes 0.52 from each.
- The sides converge toward the tip, so on angled types the side that meets the line nearer the round end moves more (e.g. +38: 15.3 / 24.2).
- Reliefs, lock-rib split, tip screw and wall screw 2 are placed from the moved notches by the v13 rules: lock length 24 / 33 per side
  (≥ 20), tip screw 40 mm from the side middle (right for 0/+12/−14/+25/+38, left for −27/−40), block ≥ 14.3 from a relief, pad ≥ 19.9
  from a notch, screwdriver path 100 mm free; wall screw 2 at y 95 (94.25 for −27, 94.5 for −40). Ends 21.5–32.9 apart, channel ≥ 7.3
  to the motor, ≥ 7.2 to the straps.
- `checks_v14.py` (ALL_OK) adds: notch centre on the line through M (< 0.01), left/right collinear, opening ≥ 3 mm from the ends of the
  outer AND inner straight lines. Front views draw the line through M in red. `scripts/report_v14.py` prints the per-type table.

> **SUPERSEDED by v15 (Dec 11):** the artist's final closure spec: no screws, no extra material, PETG, nothing at the round end.

## v15 — v14 with a SCREW-FREE closure: one printed in-plane PETG clip per straight side + a small window (`pinrose_v15.py`, `out_v15/`, `bash scripts/run_all_v15.sh`, ~10 min)

Everything from v14 (channel line through M, notches, reliefs, wall screws, labels, straps, ring) is kept. Removed: the 2 ST2.9 closure
screws with their cover pads/countersinks and bracket blocks/pilots, and the v6 in-plane snaps at y 19.25 (finger slots, bumps, cover
grooves) - nothing is left at the round end; the plate edge is now 0.25 off the cover wall all round.
- **Clip** (bracket, one per straight side): spring finger cut into the plate edge, 24 long (root → free end) × 2.6 wide (bending) ×
  5 tall (plate z 47–50 + 2 mm below it), printed flat (layers along the finger), flexes in the plate plane toward the axis. Slot 2.1
  behind it, end cut 1.2, a stop land behind the tooth (gap 1.55 = engagement + 0.35 = hard stop). Tooth 6 long at the free end:
  90° holding face at z 48.3, 30° lead-in, 1.2 past the cover's inner wall (flat 0.8 + 45° chamfer 0.4, so the ledge printed over air
  is 1.05), tip 0.4 under the outer surface.
- **Window** (cover): 8 × 3.15 through the side wall, top at z 48.5 (1.5 lip to the rim), 0.2 play over the tooth, 1.0 each side; the top
  is an 8 mm bridge (cover prints front face down).
- **Place:** per type and side, the v14 lock-rib piece whose centre is nearest the motor centre (−43, 84.5); tooth + window centred on it,
  finger root away from the relief; the other rib piece stays (0.3 off the wall). Tip piece for 0/+12/−14 both sides, +25 right,
  −27 left, +38 right, −40 left; round-end piece for +25 left, −27 right, +38 left, −40 right. Window ≥ 4.7 from a notch, clip zone
  ≥ 4.7 from a relief and ≥ 12.4 from the end of the straight line.
- **Numbers** (PETG E 2000, cantilever loaded at the tooth, 21 from the root): strain 1.06 % clicking on, 1.37 % at the stop (≤ 1.5 %);
  4.7 N/mm, 5.7 N at the engagement; push-on 5.5 N per clip (μ 0.25); release ~6 N per tooth; hold ~24 N per clip (lip bending, the weakest
  link) vs 4.4 N design pull per clip (1.75 N unit × 5 / 2) → SF 5.5. `out_v15/CLOSURE.md` = how to clip on / off + the table per type.
- `checks_v15.py` (ALL_OK): no screw files/holes/blocks left, round end identical to the plain v6 shell (cover) and solid plate at the old
  snap slots (bracket); per clip: window open + 8 × 3.15 by rays, tooth centred in the window (0.00) with 1.0 side clearance,
  engagement by section, pull-off free for 0.17 and caught at the window at 0.35, stop 1.55 / slot 2.1 by rays, released tooth clears the
  lip, slot free over the whole height, insertion overlap only at the teeth and never deeper than 1.2; v14 channel/notch/relief checks;
  printability (window tops = 8 mm bridges, tooth ledges 1.05, nothing else new facing down). `scripts/report_v15.py` prints the table.
- Renders: `pinrose_v15_front_all7.png` (cover see-through, clips red), `_unit_<type>.png` (front / left / right / back),
  `_clip_closeup.png` (3D cut + section through the tooth + plan section), `_side_window.png`, `_exploded.png`. STEP zip: −40 assembly +
  7 covers + 7 brackets. Print set `print/1_unit_v15/` (+ `common/CLOSURE.md`).

## v16 — v15 + the v6 in-plane arc snaps restored at the round end (`pinrose_v16.py`, `out_v16/`, `bash scripts/run_all_v16.sh`, ~15 min)

Artist (Dec 14): "Why is it without the small inner grippers in the arc? I want them too." Everything of v15 stays (2 side clips 2.6 mm,
8 × 3.15 windows, channel/notches/reliefs/wall screws/labels/straps/ring). Added back at the v6 place (y 19.25, widest point of the arc), both sides:
- **Arc snap** (bracket): v6 finger 20 × 3 × plate 3, slot 1.0 + end cut, root toward the round end; cut 0.25 in from the wall line (the
  v15 plate clearance), so the bump reaches **0.5 past the cover's inner wall** (= v6 BUMP_P; note pinrose_v14 sets `P6.BUMP_P` to 0.35
  on import, so v16 hard-codes the v6 values). Bump 5 long, 32° ramps both ways (lead-in + release), top 0.2 under the groove top
  (same play as the side clips), swept along the real arc (v6 used a straight prism).
- **Groove** (cover): inside the wall only, 0.6 deep (1.0 wall left, outside unchanged), z 46.5–49.0, 6 long, 40° top (no ledge).
- Numbers (PETG, load at the bump 16.5 from the root): 0.83 % strain clicking on, 1.25 % at the slot stop; 9.0 N/mm; push-on = pull-off
  ~4.7 N per snap. Release unchanged: press the 2 side-clip teeth, lift; the arc snaps cam out.
- `checks_v16.py` (ALL_OK) = v15 checks + round end = v6 shell minus exactly the 2 grooves; per snap: engagement 0.50 by section,
  groove 0.6 / wall 1.0 / lip 1.0 by rays, outer face closed, bump seated free (gap 0.10), slot 1.0 + finger free (nothing below),
  ≥ 13.7 from reliefs, ≥ 21 from notches, ≥ 22.4 from the side clips, 112 from the wire gate, 52 from the straps; insertion / pull-off /
  release-lift overlaps only at the teeth and the arc bumps, bumps never deeper than 0.5; no new overhangs.
- Renders: `pinrose_v16_front_all7.png` (clips red, arc snaps blue), `_arc_snap_closeup.png`, `_exploded.png`, `_unit_<type>.png`,
  `_clip_closeup.png`, `_side_window.png`. Print set `print/1_unit_v16/` (+ `sample_m40/` and `pinrose_v16_sample_m40.zip`).

## v17 — v16 + types +45 / +50, whole channel end ≥ 5 mm inside in ALL types (`pinrose_v17.py`, `out_v17/`, `bash scripts/run_all_v17.sh`, ~35 min)

Artist (Dec 14): "OK, do also 50 (and 45), but the channel must go in at least 5 mm inside - ALL of it - in all the angles."
- **9 types**: 0, +12, −14, +25, −27, +38, −40, **+45, +50** (same sign; +45/+50 quantities not set yet). Added by updating the shared
  `P10.TYPES / COUNTS`, `P12.LABEL` dicts in place (every older module holds the same dict objects).
- **Insertion rule** (`end_data_v17`, monkeypatched into `P14.end_data`): a_end = max(centre entry + 10, deepest corner entry + 5.0 + 0.5),
  entries taken on the REAL inner outline (35 lines across the 17 mm). Raised on p12 R 10.04, m14 L 10.43, p25 R 12.91, m27 L 13.45,
  p38 R 17.24, m40 L 18.15, p45 L 10.20 / R 20.89, p50 L 11.22 / R 24.67 (centre line); every shortest corner ≥ 5.5. Reliefs follow (end + 0.5).
- **Notch onto the arc** (`notch_plan_v17`): cut from where the faces enter the real outer outline to past where they enter the real inner
  outline; identical to v14 on the straight part. p50 right (steep side) opening 44.7 along the outer surface, 8.1 of it on the arc.
- `_build15` = v15 build copied + lock-rib pieces pushed off the straight side by a wide relief move to the far side of the clip (p45 R, p50 R).
  `_build16` = v16 build with the arc snap placed per type and side (`snap_place`: v6 y 19.25 unless < 3.0 from that type's notch /
  relief / clip / gate, then 0.25 steps toward the round end): **p50 right arc snap at y 15.0 (moved 4.25)**, all others at 19.25.
- `checks_v17.py` (ALL_OK) = v16 checks + section 11: per type/side the whole end face 5 mm back lies inside the inner outline (69 lines),
  min corner ≥ 5.0, clearances (3D motor/coupler/crank/straps, plan clip/snap/gate) ≥ 2 (min 4.5 = p50 R to its arc snap); notch face rays
  on the real crossings; round end = v6 shell − that type's grooves (notch excluded where it reaches y < 40). `scripts/report_v17.py` prints the table.
- Renders: `pinrose_v17_front_all9.png`, `_unit_<type>.png` (incl. p45, p50), `_insertion_p50.png` (3D + plan sections with the 5 mm line),
  `_exploded.png` (p50), `_arc_snap_closeup.png`, `_clip_closeup.png`, `_side_window.png`. Print set `print/1_unit_v17/` (+ `sample_p50/`, zips).

## v18 — BRACKET-ONLY grip update, covers unchanged (`pinrose_v18.py`, `out_v18/` + `out_v18_m40_for_v16_cover/`, `bash scripts/run_all_v18.sh`, ~12 min)

Artist (Dec 21): "The brackets don't grip well enough ... the small pins don't catch well", then "For now DON'T touch the cover. Changes
only in the wall part." (A first attempt with a deeper groove + inner cover pad was dropped before delivery.)
- Two builds of the same bracket rules: `V18_BASE=v17` = 9 brackets for the v17 covers (`out_v18`); `V18_BASE=v16` = the m40 TEST SAMPLE
  for the v16 cover_m40 she printed (v16 clip/window places + v16 notch/relief; `out_v18_m40_for_v16_cover`). The covers are rebuilt
  only to assert symdiff 0 vs out_v17 / out_v16 and are NOT delivered. `scripts/pair_check_v18_sample.py` intersects the sample with
  `print/1_unit_v16/type_m40/cover_m40.stl` itself: only the intended arc preload (0.54 mm³) overlaps.
- PLATE_CLR 0.10 (set on P14 before v15/v16/v17 import).
- Arc snaps in the EXISTING groove (0.6 deep, 6 long, 40.6° top chamfer): crest 0.58 past the wall (v17 0.5, 0.1 free), bump 5.8 long,
  holding flank parallel to the groove top with PRELOAD_Z 0.08 (finger preloaded 0.07 -> no z play), lead-in 32°; finger 23.3 (y) /
  23.9 on the arc x 3.4, slot 1.25 = hard stop sized from the real arc (tip factor); strain 0.89 % insertion / 1.31 % stop; pull-off
  ~7.9 N PETG / ~13.8 N PLA per snap (v17 ~4.7 PETG). Bump placed at each type's existing groove y (`snap_place` monkeypatched to the
  v17 log: p50 right 15.0). END_EXTRA 0.3 keeps the p50 right snap zone 3.06 from its relief.
- Side clips: ENGAGE 1.4 (tip 0.2 under the outside of the 1.6 wall), same window / HOLD_Z / TOOTH_Z0 (LEAD_DEG solved 36°), ledge
  chamfer 0.6 (flat ledge 0.9), CLIP_L 25, STOP_G 1.7, SLOT_G 2.3; strain 1.13 % / 1.37 %.
- `checks_v18.py` (ALL_OK both bases): against the EXISTING covers; seated overlap only in the arc-snap columns (preload, gone when the
  bump moves in PRELOAD_U + 0.02), clip hold measured as overlap inside the clip columns (the bumps cam meanwhile), insertion / release
  zone-classified (snap zone buffer 0.8 because the bump reaches 0.58), tooth reachable through the window by a ray, overhangs.
- Renders: `pinrose_v18_arc_snap_closeup_m40.png`, `_arc_snap_click_m40.png`, `_side_clip_closeup_m40.png`, `_print_orientation_m40.png`,
  `_front_all9.png`. Print set `print/1_unit_v18/` (brackets only + `sample_m40_for_v16_cover/`, zips).
