# Pinrose gallery simulator

Browser 3D simulator/configurator for **Pinrose** (Eily Levi × Studio Exmachina): the Great Gallery
(גלריה גדולה, HIT Holon) with all 60 motorised wall units. You can walk through the room, arrange the
units, light the space, and export an installation sheet. Plain Vite + Three.js, no backend.

![overview](docs/01-overview.png)

## Run

```bash
cd sim
npm install
npm run dev            # http://127.0.0.1:5178
```

Static build: `npm run build` writes `sim/dist/` with relative paths. Put that folder on any static web server
(`npm run preview`, `npx serve dist`, GitHub Pages, …). Opening `index.html` straight from disk (`file://`) won't work, because browsers
block the GLB fetch there.

Self-test: with the dev server running, `npm run verify` drives your installed Google Chrome through 21 checks
(60 units rotating, picking, box select, bulk ops, drag, walk and collision, CSV/JSON/localStorage, lighting, toggles) and
rewrites `docs/*.png`. Use `SIM_URL=http://127.0.0.1:4173/ npm run verify` to test a preview build.

## Using it

| Mode | Keys / mouse |
|---|---|
| **Overview** (key `1`) | drag = orbit, right-drag = pan, wheel = zoom. Walls whose face points away from you are see-through ("cutaway"). Blue dots behind the units mark where they are when you're far away. |
| **Walk** (key `2`) | click the view to grab the mouse (pointer lock), WASD/arrows = walk at 160 cm eye height, shift = faster, click = select the unit under the cross, Esc = release the mouse. You can't walk through walls. |
| **Plan** (key `3`) | top-down view, oriented like the drawing (north up). Drag on empty floor = box select, shift = add to the selection. Click a dot = select, drag a dot = slide that unit along the walls. Right-drag = pan, wheel = zoom. Blue = target walls, orange = optional corridor, grey = excluded. |

* **Select**: click a unit (shift/ctrl/cmd-click to add or remove one), box select in plan view, *All / None / Invert*,
  *Whole wall(s)* (extends the selection to the walls already selected), or pick a wall and press *Select all on wall*.
  Ctrl/cmd-A selects everything.
* **Drag** a unit (overview or plan) to slide it along the mountable walls. It snaps to the nearest one, so you can move it around a corner onto the next wall. In overview, dragging also sets its height.
* **Unit panel** (sets the value on every selected unit): wall, distance along the wall, height, roll (orientation on the wall plane, 0° = tip up, counter-clockwise positive when you face the wall), speed (RPM), direction, motor on/off.
  Fields where the selected units differ show *mixed*.
* **Bulk**: *Randomize* (height / roll / rpm / along-wall / direction) within min–max, *Distribute* evenly
  (along the wall: even spacing on each wall separately, blank min/max = the whole wall; other properties are spread in wall order between min and max).
* **Lighting**: ambient level, exposure, shadows on/off, wall and floor colour, 6 ceiling track lights. Each light has on/off, position, aim point, intensity (cd), colour temperature (K), beam angle and softness.
* **Room**: wall height (default 350 cm), *corridor walls mountable* toggle, show/hide excluded walls.
* **Layout**: generate a seeded layout (seed + count), save/load in the browser (localStorage), *Restore autosave*
  (every edit autosaves), download/upload the layout as JSON, **Export CSV** for installation.

### CSV columns

`unit_id, wall_id, wall_label, distance_along_wall_cm, height_cm, orientation_deg, rpm, direction, on, plan_x_cm, plan_y_cm`

* `distance_along_wall_cm`: measured along the wall's face from the **first point** of that wall in `room.json`
  (e.g. `N-east` starts at the west/east divider and runs east; `E` starts at the north-east corner and runs south).
* `height_cm`: centre of the funnel (cup axis) above the floor.
* `orientation_deg`: roll of the teardrop tip away from vertical, counter-clockwise positive when you face the wall.
* `direction`: `cw` / `ccw` as seen when you face the wall.
* `plan_x/y_cm`: the same point in the plan frame (origin = where the west wall meets the north wall of the 68 m² section, x east, y south).

## Files

```
sim/
  room.json              room geometry (cm). Edit this to correct the plan reading.
  assets/unit.glb        the unit: bracket + cover + ring from the CAD STLs (mm -> m), ~2.6k triangles
  assets/unit.json       part bounds / triangle counts written by the build script
  tools/build_unit_glb.py  STL -> GLB assembler
  src/main.js            scene, cameras, modes, picking, dragging, box select, render loop
  src/room.js            walls / floor / plan overlay from room.json, wall math, walk collision
  src/units.js           instanced unit meshes, procedural funnel, animation
  src/lights.js          ambient + track spots, colour temperature
  src/layout.js          seeded generator, JSON / CSV
  src/ui.js              side panel
  docs/*.png             screenshots
```

### room.json

Each wall is a polyline along its **mounting face**, in cm, in the plan frame above. `side` says which side
of the direction of travel the face looks into (`right`/`left`, plan y pointing down). The wall body extends
`thickness` cm behind the face. `kind` is one of `target`, `optional` or `excluded`. `source` is `dimension` when a number
written on the plan gives the length, and `plan-estimate` when the position was read off the drawing.
After editing, reload the page (in dev mode it reloads by itself). Layout files refer to walls by `id`, so keep the ids stable.

### Swapping in v2 CAD parts

The sim loads only `assets/unit.glb` (nodes `bracket`, `cover`, `ring`, in a frame where origin = funnel axis on
the wall plane, +Y = toward the teardrop tip, +Z = out of the wall). To use new parts:

```bash
uv run --with trimesh --with numpy --with scipy --with networkx sim/tools/build_unit_glb.py \
  --bracket cad/out/<bracket>.stl --cover cad/out/<cover>.stl --ring cad/out/<ring>.stl
```

If the v2 STLs are modelled with a different origin or orientation than v1, update the few constants and
transforms at the top of `build_unit_glb.py` (`CUP`, `COVER_DEPTH`, `RING_CENTER`, `m_cover`/`m_bracket`/`m_ring`).
The sim code stays the same, because the funnel pivot is read from the ring's back face at load time. The funnel itself is
procedural (`makeFunnelGeometry` in `src/units.js`).
The current `cad/out/` v2 parts (`pinrus_v2.stl`, `pinruswall_v2.stl`, `pinruso.stl`) use the same frames as v1 and
build through the script unchanged (checked). The committed `unit.glb` is still v1 from `3d/`.
To check a new GLB, look at the close-up in docs/05-unit-closeup.png.

## Reading of the floor plan: please confirm

Source: `media/gallery.jpeg`, `media/gallery2.jpeg` (blue outline = mounting area). All plan numbers are cm.

1. **Dimensioned**: north wall 600 (west section) + 994 (east section); west section depth 860 and south run 860; east wall 811; the diagonal "240".
2. **NW chamfer**: offsets of 860 − 600 = 260 cm on x, with the same 260 assumed on y (the drawing looks like 45°).
3. **West wall door**: an opening is assumed between 400 and 490 cm from the north wall (from the drawing). The wall is split into `W-north` and `W-south`.
4. **South wall of the west section** (shared with the storage room מחסן): 610 cm, from the drawing.
5. **East wall**: only the dimensioned 811 cm is a target. The ~63 cm below it, down to the slanted wall, has a grey frame drawn on it, so it's treated as not mountable (`E-stub`).
6. **Slanted south wall** (drawn thin, looks like glazing/vitrine): from (1854, 874) to (871, 1081), from the drawing.
   The blue outline cuts down at about x = 1345, so the east part (`S-vitrine`, ~520 cm) is a target and the west part next to the entry is excluded.
   **If this is glass, units can't go there. Please confirm.**
7. **Entry wedge**: the "240" wall is modelled 240 cm long at 45° from the column on the divider at (860, 570), plus a ~1 m stub. Excluded, like the storage-room diagonal wall.
8. **Divider** between the 68 m² and 85 m² sections (dashed at x = 860): treated as open, not a wall.
9. **Corridor** (`C-corridor`, optional, off by default): the grey wall going east from the SE corner, (1854, 874) → (2200, 874), with the south face assumed to be the mounting face.
10. **Area cross-check**: west section 860×860 − ½·260² = 70.6 m² against the labelled 68 (−4%). East section to the slanted wall is 97.3 m², minus the entry wedge 13.0 = 84.3 m², against the labelled 85.
11. **Wall height**: unknown. It's a parameter, default 350 cm.

### Unit assumptions (named parameters)

* `UNIT_PARAMS` in `src/units.js`: `wobbleDeg` 7° (funnel tilt from the bent crank), `bendMm` 3, `edgeMarginCm` 15 (minimum distance of the funnel centre from wall ends, floor and ceiling), `wallGapMm` 1.5.
* The funnel profile (Ø~39 mm, sticks out ~23 mm past the cover face, drain hole Ø~9 mm) is approximated from the photos. It's not measured.
* The cover's open rim sits against the wall with the bracket inside it. The bracket STL is rotated 180° about Z so its round end matches the cover's. The ring sits inside the Ø41 cup, 0.5 mm behind the cover floor.
* The generated layout: 60 units spread along the target walls in proportion to wall length (±18 cm jitter), height 90–260 cm, roll random,
  speed 2–10 rpm (the gear-motor output speed is unknown), random direction, seed 1.

## Defaults

* **On**: shadows, 6 track lights at 3500 K, cutaway, locator dots (overview), wall labels (plan), all motors.
* **Off**: corridor walls as mounting walls, ceiling (it turns on automatically in walk mode).

## Performance

Units share geometry through `InstancedMesh` (bracket, cover, ring and funnel are 4 draw calls for all 60). Only the
funnel and ring matrices update each frame. Measured in Chrome on an M2 (Metal), 1600×900: **~4.7 ms per frame
with 6 shadow-casting spots, ~2.3 ms without** (synchronous render including GPU, `__sim.bench()` in the console).
That leaves plenty of headroom for 60 fps.

## Round 2 (Eily, 2026-11-23)
- **Glass facade:** the slanted south wall (`S-vitrine`, `S-vitrine-foyer`) is `kind: glass`. It is drawn as glass, no units go on it, and a double glass door with 2 handles (position assumed, `glassDoors` in room.json) is in the entry part. Saved layouts with units on the glass get those units moved to the nearest wall when they load.
- **Ceiling grid:** the existing 4×4 cm metal grid is drawn at the ceiling. The spacing is read off the 1:20 model (~3×3 cells per space) and is approximate (`ceilingGrid` in room.json).
- **Grid lines (white 17×17 mm profile, the electric channel):** a free line editor on every wall and on the floor (press `L` or "Draw lines"). Click to start, click to end; the line continues from that end point, so you can draw a path. Esc or clicking the same point twice stops. Shift = straight. Line ends snap to unit tips (wire exit), to other line ends and to a step grid. Click a line to edit its end points; the Delete key removes it. The default ("Default wall grid") puts a grid on every mountable wall: the ceiling-grid lines continue down the walls (gaps filled to one cell) plus a run 50 cm under the ceiling. The panel shows the total profile length per surface.
- **Units are free:** units are placed freely on the walls or on the floor (Wall = "Floor": lying, funnel up), with no snapping to lines; Eily connects them to the grid she draws. "Wall ⇄ floor" moves the selection between its wall and the floor in front of it.
- **Hide units:** units can be hidden per unit, with "Hide selected" / "Show all". Hidden units are kept in the layout file and the CSV.
- **Motors:** "All motors on/off" buttons. The funnel now has two darker seams, so the rotation is visible.
- **Partitions:** 5 × 1 m rotating partitions on the divider, plus the linkage (motor on the inner ceiling, crank-rocker, 45°–90°, never closed). See `docs/partitions-mechanism.md`. Each panel can also be set by hand (0–360°) with the mechanism off.
- **Lighting:** two lighting systems (inner / outer), each with a master switch, dimmer and common colour temperature. You can add or remove track lights per space.
- **Unit LEDs:** an LED inside each unit, for the inner space only, with colour and level.
- **Export 3D (STL):** a static snapshot of the whole space in mm, Z up, for SketchUp. SketchUp for Web imports STL only with a subscription; the free plan imports .skp only.
- **Single-file build:** `bash tools/build_single.sh` → `dist-single/pinrose_gallery_sim.html`, which opens from disk with no server.
- **One-wall view (key `4`, "One wall"):** a straight-on orthographic view of one wall, framed to fit it. The camera's near plane clips everything more than 70 cm in front of that wall, so only its units and lines show. ◀ ▶ (or `[` `]`) go to the next wall, and double-clicking a wall in the overview opens it here. Units can be dragged and lines drawn in this view, just like in the overview. `1` returns to the overview.
- **Inner space quick controls** (second panel section): turn on the LEDs inside the units and darken the inner room (its lights off + the shared fill light turned down).
- **Unit colour:** units stay white when their motor is off; the locator dots still show on/off.
- **Ceiling grid per Eily's sketch:** in each space a 3×3 grid about 80 cm from the walls, with cut corners. The inner space has its NW corner cut parallel to the diagonal wall and its SE corner cut as sketched. The outer space has its corner by the '240' wall cut. It is defined in `room.json → ceilingGrid` (rectangle + half-planes).
- **Wall grid from the ceiling grid:** every ceiling-grid line (edges included) is extended to the walls. Where it meets a mountable wall it becomes a vertical white line from floor to ceiling, joined to the ceiling grid by a short white ceiling line (surface `CEIL`). Rebuild it with "Wall grid from ceiling grid".
- **Lighting per space:** the global ambient is now weak. Each space has its own soft fill (4 point lights under its ceiling, no shadows), and that fill follows the space's switch and dimmer. Dimming the inner space ("🌑 Inner almost dark" or the Inner light slider) leaves the outer space lit. The separate "darken" toggle is gone.
- **Clickable wall names:** wall names show in the overview and plan; click one to open that wall's front view.

## Round 5 (Eily)
- **Track spots:** they light the space itself, aimed down at the floor, instead of making hot spots on the walls.
- **Navigation (overview):** the wheel/pinch zooms toward the cursor. W A S D / arrows slide the view sideways or forward without turning it (shift = faster), and Q / E move it down / up. Right-drag or shift-drag also slides. Double-click a wall or the floor to glide that point to the centre.
- **3D lines:** end a line on a different surface and it becomes a straight 3D line through the space (`surf: 'AIR'`, endpoints [x, y, height] cm). Its endpoints can be edited numerically.
- **Curves (`C`):** click the points, Enter/Esc to finish. A curve is drawn as the square profile swept along a centripetal Catmull-Rom curve. Select it to export a printable hollow channel (STL, mm, Z up, wall thickness settable). The panel warns when it doesn't fit the Ultimaker 2+ bed.
- **Junctions → connectors:** "⬇ Junctions for connectors" writes `pinrose-junctions.json`. It lists every point where 2+ line ends meet (within 1.5 cm), with each arm's direction and the surface behind it. `cad/connectors/connectors.py <file>` turns it into one exact printable connector per junction.
- **S-west in the inner space:** zones are now tested 10 cm into the room, so wall faces on a zone border land in the right space and their units get the inner LEDs.
- **From the site photos:** cork partitions with aluminium edge profiles, 4 cm thick; dark skirting (10 cm high, estimated) on the solid walls; "Wall features" (Room panel) to mark sockets, the inner-space window and other things on the walls.
- **Versions of the space** (panel): save several named versions in the browser (localStorage `pinrose.versions`). Each one keeps the full layout JSON: units, lines and curves, partitions, lights, wall tone, wall features. Each version has Open / Update / ⬇ File (a JSON that opens anywhere via Layout → Load file) / delete.
- **Wall tone** (View panel): darkens the wall colour (×0.2–1; buttons light / a bit darker / dark) so the white rails and units stand out. It is saved in the layout as `lighting.wallTone`.
- **Arcs instead of free curves:** the C tool draws circular arcs SketchUp-style: click the start, click the end, move to bend, click. They are stored as `{type: 'arc', pts: [start, point on the arc, end]}`, a 3-point circle in 3D (straight if the points are collinear). The panel shows radius / angle / length. The STL export lays the arc flat on the bed. Older free curves are converted on load to the arc through their start, middle and end.
- **Start arrangement:** the sim opens with `layouts/start.json`, which is Eily's "Version 1" from 28.11 (60 units, 62 lines, wall tone 0.59). It is also added to Versions as "Version 1 (Eily, 28.11)". Her original file is `layouts/eily_version_1_2026-11-28.json`. To change what the sim opens with, replace `start.json` and rebuild. Loading a layout now also restores the LED checkbox.

## Round 6 (Eily, 29.11)
- **Ceiling grid:** white (`ceilingGrid.colour`, less metallic).
- **Walk mode:** no more pointer lock. Click the floor to walk there, turning toward the walking direction. Click a wall, door or unit to walk up to ~1.6 m in front of it and face it. Drag to look around, the wheel steps forward / back, and WASD still works.
- **West window:** the full-height gap at y 400–490 on the west wall is now wall `W-window` with a built-in window feature `WIN1`: 90 cm wide, sill at 150 cm, 100 cm tall. Eily wrote mm; this reads it as cm. Built-in features (`builtin: true`) survive loading layouts that carry their own `wallFeatures`.
- **Lines on the doors:** draw on a partition panel's front or back face (`surf: 'P<n>+' / 'P<n>-'`, uv = [cm from the panel centre, height]). The mesh lives in the panel's group, so it swings with the door. Lines are rebuilt when the partitions rebuild.
- **Door arms (crane arms):** a line that starts or ends on a door, with the rest in the air, is stored in that door's own frame (`surf: 'PA<n>'`, a / b = [x along the panel from its centre, height, z off its centre plane] cm), so the whole line swings with the door. Continuing a path from an arm's free end keeps the next segment on the same door. The Partitions panel can add an arm (door, from the left edge / middle / right edge). Selecting an arm gives length, turn (0° = out of the front, 90° = along the door), tilt, start point and Show. Hidden lines are saved with `hidden: true`.

## Round 7 (Eily, 2.12): sponge grid "B" + the floor
- **Start arrangement:** the sim now opens with `layouts/eily_version_2_2026-12-02.json` (Eily's Version 2). Versions lists both "Version 1 (Eily, 28.11)" and "Version 2 (Eily, 2.12)". (`layouts/start.json` is kept but no longer used.)
- **Sponge grid B** (panel "Sponge grid B — channels"). The code is `src/sponge_geom.js` (pure 2D, a 1:1 port of `tools/grid_ref/whole.py` + `elbow.py` part B) and `src/sponge.js` (3D + seating). One grid runs on round the room through W-chamfer → N-west → N-east → E → S-west → W-south → W-window → W-north, so the squares carry over the corners. T = 330 cm, squares 110 cm, module 36.67 cm, from h = 10 to 340 cm.
  - thick 30×17 mm channels on every 110 cm line. Thin 17×17 mm channels on the 36.67 cm lines inside every square, except the big hole (the centre square of every 330 face). The small hole is the centre cell of each square.
  - Channels are white boxes on the wall (two instanced meshes). The parts inside a window feature (WIN1) are cut out. The panel has a colour picker and show / thick / thin toggles.
  - Readout: metres per wall + floor, total, +10 % waste, number of 2 m lengths (with waste). Walls alone: thick 280.5 m, thin 423.4 m after the window cut (281.4 / 423.8 m without it; reference 281 / 424).
- **Seat units on sponge grid** (rule B): every visible wall unit stays in its 110 cm square. It goes to the middle of the nearest free 36.67 cm segment of that square (big-hole squares: the segments bordering the hole), tip square to the channel on the side nearest its old tip, tilted 0 / +20 / −20° (nearest to its old angle). The offset per tilt is `solve()` from elbow.py (band 40 mm; the band only shifts the margin). One deviation: sliding along the line doesn't change the crossing, so the unit is centred on the segment middle (elbow.py's tie-break kept x = −2 cm for 0°). Hidden units are not touched. The result is saved as Version "Version 3 sponge grid". Each seated unit carries `seat: {seg: [i, j, 'h'|'v'], side, tilt}`.
  - Margins (band − crossing offset − cut): 0° → 9.4 mm with 40 mm, 2.9 mm with 27 mm. 20° → +0.2 mm with 40 mm, −6.3 mm with 27 mm, hence the UI note about the 40 mm band.
  - With the grid on, dragging a wall unit snaps it to a free segment middle in the square under it. **T** cycles the tilt 0 → +20 → −20, **F** flips the tip to the other side. Editing along / height / roll by number un-seats the unit.
- **Floor:** "+ Add units on the floor" (click to place: flat, funnel up, the usual rpm / direction / on controls, drag to move, "✕ Delete selected unit(s)"). "✎ Draw floor channels" works click-click (it continues from the end; the same point twice or Esc stops), thick or thin. Click a channel to select it; Delete removes it. "Snap to the floor sponge grid" (default off) shows the floor grid and snaps to the 36.67 cm lattice. "Seat floor units on floor grid" applies the same rule and adds the thin piece under each unit.
- **Layout JSON v3:** `floorUnits: [{id, surf: 'floor', x, z, rot, rpm, dir, on, seat?}]` (x / z = plan x / plan y cm), `floorLines: [{id, a: [x, y], b: [x, y], kind: 'thick'|'thin'}]`, `sponge: {on, thick, thin, colour, floorSnap, band}`. v1 / v2 files still load (a missing `sponge` = grid on).
- **Check:** `npm run dev`, then `node tools/verify_sponge.mjs` (screenshots in `docs/sponge/`). (Written for the Version-2 start; since round 8 the sim opens on Version 4, so open Version 2 first.)

## Round 8 (Eily, 7.12): Version 4 square grid + floor / ceiling spill
- **Opens on "Version 4 square grid"** = `tools/grid_ref/grid_v4_square_spill.json` (generator `spread7.py` / `square.py`, picture `spread7.png`): 227 channel lines + 50 Pinroses on the 7 printed types (0, +12, −14, +25, −27, +38, −40). Her edits are kept in the Versions list under that name (every change, in this browser). Versions 1 / 2 / 3 still open from the list; only one version is drawn at a time (Version 4 turns the sponge grid and the older drawn lines off; Version 3 turns Version 4 off).
- **Code:** `src/v4.js`. Each wall has one unfolded frame (s, y): wall y = h, floor y = −d, ceiling y = H + d (d = cm out from that wall). Lines and units are stored in it exactly as in the file. Floor units are sim units on `FLOOR` (plan x / y, lying, funnel up), ceiling units on the new `CEIL` surface (plan x / y, under the ceiling, funnel down); both keep `ref` (their wall) and `tilt` (printed type).
- **Channels:** every line is the same 17×17 white box (one instanced mesh; walls, floor, under the ceiling). "Colour hint" only darkens the ceiling-grid lines (v / h / cv). Click selects (orange), Delete / "✕ Remove channel" removes. "+ Add channel": click two points on one wall / the floor / the ceiling ("Clicks go to" = ceiling for the ceiling). Ends snap to the square columns of that wall (kept as `nodesS` even when lines are removed) and the rows 40 + 90 k (floor d 50 / 140 / …, ceiling d 50 / 80 / …); the second point is locked horizontal or vertical. It continues from the end; same point twice or Esc stops. Readout: metres walls / ceiling / floor / total.
- **Pinroses:** "+ Add Pinrose": click a channel → the unit goes to the middle of that piece (between its neighbouring crossings), at the type nearest the chosen tip angle, the channel crossing it CH = 7 cm out along the tip axis (the chord through the middles of the two straight sides of the real GLB cover, measured 7.05 cm). R / shift-R = next / previous type about the same crossing; F = tip to the other side (same print). Delete / "✕ Remove Pinrose(s)". Dragging a Pinrose makes it jump along the channels. Printed stubs: 17×17 boxes, ~2 cm out of each straight side, along the channel at the type angle. Panel: count per printed type + total, and a warning listing any Pinrose that is not on a channel.
- **Undo:** Ctrl+Z for add / remove of channels and Pinroses (and R / F / drag).
- **Export / Import JSON:** same schema as the input file (`types`, `lines [{id, wall, kind, surf, a, b}]`, `units [{id, wall, surf, s, h|d, rot, tilt, line_kind, rpm, dir, on}]`, `nodesS`). Import takes that file or a whole layout. Layout JSON gains `v4: {on, hint, colour, lines, nodesS}`; floor units keep `tilt / ref / lk`.
- **Check:** `npm run dev`, then `node tools/verify_v4.mjs` (40 checks; screenshots in `docs/v4/`). All 50 Pinroses: the line crosses both straight sides of the real cover outline (GLB hull through the unit's own matrix), on a line of the kind the file names; at least 31 mm of side left past the channel centre (−40° type). Metres: wall 309.7, ceiling 54.1, floor 74.5, total 438.3. Export round trip ≤ 0.005 cm.

## Round 9 (Eily, 13.12): Version 5 - v15 units (7 angles) + thick ceiling-grid lines

- **Opens by default.** Same grid file as Version 4 (`tools/grid_ref/grid_v4_square_spill.json`, the grid of `spread_v9.png`: 227 lines) and the same 50 units on the 7 printed types. Versions 1-4 stay in the Versions list ("Open Version 4" button too). (`grid_v5_v9units.json` / the continuous-tilt v9 idea is not used.)
- **Units = v15.** `tools/build_v15_covers.py` turns `cad/out_v15/cover_<type>.stl` into `assets/unit_v15.glb` (one node per type, ~15.5k tris each, no decimation needed) + `assets/unit_v15.json` (per type, unit frame cm: the notch line point M, its direction, and the two channel END points = `c0 + din * a_end` from `cad/out_v15/chans.json`). Each unit is drawn with its own type's cover (`units.loadV15`, one instanced mesh per type). The channel is ONE straight line through M at the type angle; the drawn channel goes ~10 mm into each notch and stops (gap between the two ends inside the cover), no stubs. M is 7.146 cm out along the tip axis (V4 used 7.0), so on load each unit centre moves 1.5 mm along its axis and the crossing stays on the same channel point; Export writes the file convention (7.0) back, so the round trip is exact.
- **Thick lines.** The dark lines (kinds v / h / cv: the ceiling-grid lines continued down the walls, the 40 / 310 runs, the ceiling links; 52 of 227) are drawn 30 mm wide x 17 mm deep (artist spec 17x30; older saves with 20 mm depth load as 17); the rest stay 17 x 17. Panel: "Thick dark lines" toggle + width 17..40 mm; metres per size with 2 m lengths at +10% waste: thin 278.7 m = 154 lengths (wall s 87.5, wall t 77.9, ceiling c 38.9, floor f 74.5), thick 159.6 m = 88 lengths (wall v 66.5, wall h 77.9, ceiling cv 15.2), total 438.3 m = 242 lengths; per-kind metres listed under the table.
- Editing as Version 4: add / remove channels (new ones are thin), + Add Pinrose (nearest of the 7 types), R / shift-R step the types (the cover swaps), F flips, drag jumps along the channels, Ctrl+Z, per-version save, Export / Import (`version: 5`, `cover: "v15"`, `thick: {...}`), per-type counts.
- **Check:** `node tools/verify_v5.mjs` (dev server on 5178): 45 checks, screenshots in `docs/v5/`. Every unit: the channel crosses both straight sides of the cover outline AND both v15 channel end points and M lie on it (≤ 0.32 mm; the v15 line point is 0.43 mm off the funnel axis) at the type angle (0.000°); the gap drawn in each channel = that type's notch-end distance. `verify_v4.mjs` now opens Version 4 itself.

## Round 10 (Eily, 13.12): Version 5 - free placement, uncut units, rotation only to the 7 angles

Eily: "the Pinroses snap to the middle of the channels - cancel that; no need to cut them with notches in the simulation, I want to move and rotate them; rotation can snap only to the 7 angles we chose." Replaces the channel-bound Version 5 behaviour above (Versions 1-4 untouched).

- **Free move.** Drag a Pinrose anywhere: its centre follows the cursor exactly (grab offset kept) on the wall, across to another wall, down onto the floor or up onto the ceiling (from a low / walk view the ceiling is picked when it is nearer than the wall). No snap to channels. In the plan view a wall unit slides along its wall. Arrow keys nudge the selected Pinroses 1 cm (Shift 10 cm) in the screen direction snapped to the surface's grid axes (they no longer move the view while a Pinrose is selected; walk mode keeps arrows for walking). **+ Add Pinrose** puts it exactly where clicked (any wall / floor / ceiling point).
- **Rotation = only the 7 angles.** Allowed tip angles in the wall's unfolded frame (floor / ceiling unfolded flat from that wall) = type + k·90° for the 7 types 0, +12, −14, +25, −27, +38, −40 → 28 angles; all 7 differ mod 90, so the angle alone gives the type (`typeOfAngle`). R / Shift+R = next / previous of the 28 (≈13° steps, the type changes with it), about the unit's own centre; Alt+drag = tip toward the cursor, snapped; F = +180° (same type). A floor / ceiling unit keeps the grid of the wall it came from. Panel: the selected Pinrose's type, its angle to the grid and its position.
- **Uncut units.** All units are drawn with the UNCUT v15 cover: `assets/unit_v15_uncut.glb` (node `cover_uncut`, 15220 tris) = `cad/out_v15/asm/cover_base_v6_nosnap.stl`, the shell every v15 type is cut from (no notches, no clip windows, no label); built by `tools/build_v15_covers.py` together with the per-type GLB (which the sim no longer loads). No channel enters a unit and no channel is cut / stubbed - the channels are drawn whole as their own objects (add / remove as before; removing one never moves a Pinrose).
- **Kept:** per-type counts, metres (thin / thick, 2 m lengths), undo (drag / nudge / R / F / add / remove), per-version save, Export / Import. Export (Version 5) writes `placement: "centre"`: each unit's `s / h|d` = its exact centre (no 7 cm channel offset), `rot`, `tilt` = type, and `grid_angle` = type + k·90; importing such a file restores centres and angles exactly; the original grid file still imports (offset convention) and every rotation is snapped to the allowed angles on import.
- **Check:** `node tools/verify_v5.mjs` (dev server on 5178): 50 checks, screenshots in `docs/v5b/`. Includes: added Pinrose ≤ 0.01 cm from the clicked point, 42 cm from any channel; a drag moves the unit by exactly the cursor travel (≤ 0.02 cm); wall → floor drag lands at the cursor; ceiling add; R × 28 visits all 28 allowed angles once, centre fixed, type = angle mod 90; Shift+R / F / Alt+drag snap; arrows 1 / 10 cm; export → import exact (0.0000 cm / 0.0000°); channels drawn whole (227 boxes = bare lines). `verify_v4.mjs` still passes.

## Round 11 (Eily, 16.12): Version 6 - inner squares (60 Pinroses, 9 angles)

Eily, on `tools/grid_ref/grid_v6_inner.png`: "Make me a simulation of this in the space". Data: `tools/grid_ref/grid_v6_inner_square.json` (generator `grid_v6.py`). Opens by default; Versions 1-5 unchanged and in the list.

- **Channels (587):** all 227 V4 lines + 360 kind `i` (the inner square = middle third of each Pinrose's cell, and the side carrying the Pinrose run on to the cell frame). v / h / cv thick 30 × 17 (30 face, 17 deep); s, t, f, c, i thin 17 × 17, all white. Metres: thin 381.0 (of which inner squares 102.3) / thick 159.6 / total 540.5 m; 2 m lengths at +10%: 210 / 88 / 298.
- **Units (60 = 54 wall + 6 floor) on the 9 v17 types** 0:6, +12:6, −14:8, +25:5, −27:7, +38:7, −40:7, +45:7, +50:7. The file point of a unit = its CHANNEL POINT (where the channel crosses the cover between its straight sides = the v17 notch-line point M, 7.15 cm from the funnel axis toward the tip, `cad/out_v17/chans.json`); tip axis = the line's normal toward `tip_toward`, turned +tau CCW in the unfolded front view (floor: d down). Drawn with the uncut v17 shell (`assets/unit_v17_uncut.glb`); the panel checkbox "Show the printed v17 covers" draws each unit with its own printed cover (`assets/unit_v17.glb`, 9 nodes from `print/1_unit_v17/type_*/cover_*.stl`, ~20% decimated - the CAD meshes have too many feature edges to go lower without damage); their notch lines lie exactly on the `i` lines. Built by `tools/build_v17_covers.py` (also writes `unit_v17.json`).
- **Editing (as V5):** free move (drag / arrows, no snap); + Add Pinrose puts its channel point at the click (click on a line = on that line); R / Shift+R step the 36 states = 9 types × 4 directions (+50 and −40 share an angle but belong to the other line, so the type is kept on the unit); Alt+drag snaps; F flips the tip to the other side of the line. All turns are about the channel point, so a unit stays on its line. Delete / Ctrl+Z, per-version save, Export / Import. Export (`version: 6`, `cover: "v17"`, `placement: "channel_point"`) uses the file schema (s / h|d = channel point, `line`, `tau`, `tip_toward`, plus `funnel`, `rot`, `grid_angle`); the original file and the export both import exactly.
- **Check (V6):** `node tools/verify_v6.mjs` (dev server on 5178): 42 checks, screenshots in `docs/v6/`. Every unit: channel point at the file position (≤ 0.11 mm), on an `i` line running the file's way, measured tilt = tau (0.0000°), tip on the file's side, the printed cover's notch line along the line (0.0000°, ends ≤ 0.09 mm off). `verify_v5.mjs` / `verify_v4.mjs` open their own versions and still pass; `tools/smoke_single.mjs` checks V6 + V5 + V4 + V3 in the single HTML (4.9 MB, `dist-single/pinrose_gallery_sim.html`).

## Round 12 (Eily, 23.12): Version 7 - the measured space (real ceiling grid + sockets) + channels in free 3D space

Eily sent the measured space (`media/measured/space_measured_2026-12.jpg`, metres): "Change the simulation to the dimensions in the drawing, including the socket positions" and "update the grid according to the grid on the ceiling". Then (answers + a new feature): thick runs 40 cm from the floor AND from the ceiling (then, 23.12: the bottom run raised just above the sockets, 48.5); entrance excluded; 60 Pinroses, a few on the floor; and **channels in free 3D space**. Opens by default; Versions 1-6 keep the old room and are in the list; **"Version 7 + 3D demo"** is a separate saved version.

- **Room** `room_v7.json` (made by `tools/grid_ref/grid_v7.py`, which prints the full report). The sim switches the whole room geometry per version (`layout.room.geometry` = `v1` / `v7`). Walls: chamfer 3.665, top 5.976 + 9.879, right 8.35, bottom-left 6.364, left 5.717 (8.350 − 5.717 = 2.633 = the chamfer's height, its width 2.549 from its length), foyer 2.761 / 3.655 / 1.520, opening 5.400, glass facade 8.700. **Closure: 0 mm** - x: 2.549 + 5.976 + 9.879 = 18.404 = 6.364 + 2.000 + 3.120 + 1.520 + 5.400; y: 8.350 both sides. The only free point is the column at the end of the foyer diagonal, solved from 2.761 and 3.655 → (8.364, 6.447) m: 16 cm left of the 5.196 inner line and 1.25 m below its end (drawn pier ~0.9 m); the 3.655 diagonal then runs at 31° (drawn ~45°). Not dimensioned, read off the drawing: facade slope, the storage diagonal, the window (3.92-4.77 m down the left wall). 3.256 not used. Heights: ceiling 286, ceiling grid 273; entrance 234 / 224 (low ceiling drawn, zone excluded).
- **Ceiling grid** = the 2 real fields, profile 2.8 cm, 1 m from the walls, cell sizes = the blue numbers (left 2.0415 / 2.0455 / 2.059 × 1.956 / 2.166 / 2.158; right 2.473 / 2.439 / 2.488 × 1.968 / 2.147 / 2.151), chamfers along the cell diagonals as drawn (top-left one 0.98-1.09 m from the 3.665 wall). Gap between the fields 2.634 m (drawn 2.637). The top-left "1.390" is not used: 1.956 + 2.166 + 2.158 with 1 m above leaves 0.96 m below (1.390 would leave 1.52 m).
- **Sockets: 11 plates** 22 × 17 cm, bottom 28 cm above the floor (top wall 4, right 3, left 2, bottom-left 2), gaps edge to edge from the corner. Right / left / bottom-left close to −3.0 / +0.3 / +0.6 cm. Top wall (artist, 23.12: every number = gap from a socket's edge to the next item, first / last from the room corner): corner 0.05 | S | 4.17 | S | 1.30 | pier 0.10 | 1.17 | S | 6.63 | S | 1.63 corner = 15.93 m vs 15.855 (+7.5 cm), spread proportionally over the 6 gaps (each 0.50 % shorter). The pier (10 cm along the wall, drawn as a marked zone) then lands 6 mm from where the 5.196 inner line meets the top wall - a good cross-check.
- **Grid (278 channels)** - V5 principle on the real grid: thick v = every real ceiling-grid line continued onto the wall it reaches (19, ≤ 0.002 cm), thick cv ceiling links from the field to the wall along that line (19), thick h runs at **48.5** / 246 (artist, 23.12: "raise the bottom channel slightly above the sockets - an outlet will go into the channels": its lower edge 47.0 = 2 cm above the plate tops at 45, on every wall; top run 40 below the ceiling); thin = 3 × 3 per cell (rows 114.33 / 180.17, bays in 3, extended to the wall ends), floor / ceiling spill as V5 (floor rows continue the lattice from the new run: d 17.3 / 83.2). Verticals that would cross a socket plate (7: thick N-east S03, E S05, W-north S08; thin N-east S04, E S06 / S07, W-south S09) start at the bottom run instead of the floor, and their 5 floor-spill links are dropped → **0 channels over a socket**. Metres: thin 277.4 / thick 151.1 / total 428.6 m; 2 m lengths at +10%: 153 / 84 / 237 (+ the 3D channels on their own line). A Version 7 saved by an earlier build (other bottom run) is kept in the list as "… (old: bottom run 40)" and Version 7 opens fresh.
- **Units (60 = 54 wall + 6 floor)**, the Version 6 Pinroses on the same 9 v17 types (0:6 +12:6 −14:8 +25:5 −27:7 +38:7 −40:7 +45:7 +50:7): re-mapped proportionally into the matching cells (piecewise between the matching thick verticals - same count on every wall - and rows), channel point put onto the nearest line of its own direction, slid along it to keep clear of each other and inside the wall (median move 22 cm; one floor unit, U59, moved 72 cm because its floor link under socket S06 went). None on a socket (checked with the v17 cover outline, live in the panel).
- **3D channels** (`src/space.js`, panel "3D channels in the space"): + Add 3D channel - the first click snaps to any channel node / end (wall, floor, ceiling grid, other 3D channels) or a surface; then each click adds a node: X / Y / Z lock an axis (keys or the colour-coded panel buttons; an x/y/z axis gizmo - red / green / blue - sits at the active node, the locked arm bright), V switches the level / upright drawing plane, 45° / 90° direction snap and 1 / 5 / 10 cm grid step (toggles), S = end on a wall / the floor / the ceiling, typed nodes (Δx Δy Δz, absolute x y z, length + turn + up-angle), "Straight down to the floor", Backspace = remove the last node, Enter / Esc = finish. Thick 30 × 17 or thin 17 × 17, profile turned about its axis (0 / 45 / 90 / 135°). Edit: click a node / segment; drag a node, drag the selected segment / channel, Shift-drag = the whole connected structure (axis lock, grid step, never below the floor); typed node x y z, typed Δ move (selection or structure), delete node / segment / structure, split, copy the whole structure by a typed Δ, mirror x / y about its middle or a typed plane, thick ↔ thin, Ctrl+Z. Pinroses on 3D channels: "+ Pinrose on a 3D channel", or drag any Pinrose onto a 3D channel (and off it back onto a wall); it slides along the channel, R / Shift+R = the 9 types × 2 sides, F = other side, G / Shift+G = turned 45° about the channel. Saved with the version, in the layout file and in Export JSON (`space.paths`, `air_units`); metres panel line "in the space".
- **Demo** "Version 7 + 3D demo": at the right corner, the 3 real grid lines that reach the right wall (y 1.01 / 3.01 / 5.19 m) leave it on the 246 run as thick channels, stand as posts, and collapse to the floor; thin bars tie the posts at the wall rows 246 / 180.2 / 114.3 and a brace goes back to the right wall's bottom run (48.5). 3 of the right-wall Pinroses sit on it (still 60). 3D metres: thin 15.41 / thick 19.65.
- **Check:** `node tools/verify_v7.mjs` (dev server on 5178): 43 checks incl. real mouse / key use of the 3D tool (draw, node drag, segment drag, Shift-drag structure, gizmo) and the old-save migration; screenshots in `docs/v7/`. `verify_v6 / v5 / v4.mjs` open their own versions and still pass. `tools/smoke_single.mjs <html>` checks V7 + the demo + V6 + V5 + V4 + V3 in the single HTML (`dist-single/pinrose_gallery_sim.html`, 5.0 MB). Hebrew how-to: `docs/v7/HOWTO_he.md`.

## Round 13 (Eily, 23.12): Export 3D for SketchUp

"Can you transfer the simulation as a 3D file to SketchUp?" - panel section **Export 3D for SketchUp**: COLLADA `.dae` (metres, Z up, one group per category, one material per category, each Pinrose type one component) + GLB + STL of the space as it is on screen (`src/export3d.js`). Ready-made: `export/pinrose_V7.dae`, `export/pinrose_V7_3Ddemo.dae` (+ `.glb`, `*_sketchup.zip`), made by `node tools/export_sketchup.mjs`. Checks: `tools/verify_export.py` (pycollada + trimesh), `tools/preview_export.mjs` (three ColladaLoader re-import + renders), `tools/verify_export_ui.mjs` (the buttons in the single HTML). Details, SketchUp versions (the free web version cannot import .dae) and import options: `docs/export/README.md`; Hebrew how-to: `docs/export/HOWTO_he.md`.
