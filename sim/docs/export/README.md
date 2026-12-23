# Export 3D for SketchUp (Round 13, 23.12)

Artist: "Can you transfer the simulation as a 3D file to SketchUp?"

**In the sim:** panel section **"Export 3D for SketchUp"** → **⬇ Export 3D for SketchUp (.dae)** (+ GLB, STL). It exports
the space as it is on screen now, so her own edited version is exported as well. Options: ceiling planes (off), spot-light fixtures (off), Pinroses as
the printed cover of their type (on). Code: `src/export3d.js` (one model collected from the scene, then written as DAE / GLB / STL).

**Ready-made files** (default layouts, `node tools/export_sketchup.mjs`): `export/pinrose_V7.dae` (4.0 MB),
`export/pinrose_V7_3Ddemo.dae` (4.0 MB), the `.glb` of each (2.7 MB), and `export/*_sketchup.zip` (DAE + GLB, 1.8 MB each, for Telegram).

## What is in the DAE
- COLLADA 1.4.1, `<unit meter="1"/>` (1 unit = 1 m), `<up_axis>Z_UP</up_axis>`, plan north = +Y (SketchUp's green axis), origin = the
  plan origin (the outside corner of the north-west chamfer's bounding box), floor at z = 0.
- One top-level node per category, one named node per object inside it, and one material per category:
  `Walls` (8 target walls, each a box behind its mounting face; W-window has the real 85 × 100 cm opening cut out), `Walls_excluded`,
  `Glass_vitrine`, `Glass_doors`, `Skirting`, `Window`, `Pier`, `Sockets` (11 plates + holes), `Floor`, `Ceiling` (option),
  `CeilingGrid` (19 real 2.8 cm profiles), `Partitions` (5 cork panels + linkage), `Channel_thick_17x30` (52), `Channel_thin_17x17` (226),
  `Channel_3D` (one node per structure, one sub-node per segment), `Pinrose_0`, `Pinrose_+12` … `Pinrose_+50` (60 units).
  Channel objects are named by line id + surface + wall + kind (for example `L001 wall W-chamfer (v)`). Pinroses are named by id + wall + s / h + rotation.
- Each Pinrose type is **one shared definition** (`<library_nodes>` + `<instance_node>`, the way SketchUp writes components): the
  printed v17 cover of that type (decimated, about 13k triangles) + bracket + ring + funnel, so SketchUp imports 9 components with 60 instances.
  The sim has no v20 covers yet (the v20 STLs are in `cad/out_v20`). The export uses whatever covers the sim uses.
- Every node transform is rigid (rotation + translation, no scale), so the Tape Measure in SketchUp measures the real size.
- Channel boxes are what the sim draws: real 17 × 17 / 17 × 30 mm sections. Each box runs half its width past each end node, so channels
  overlap at the joints. A 1.000 m run between nodes is therefore a 1.030 m thick box (1.017 m thin) in the file and in the sim.
  The wall channels' ends are 0.02 % shorter (0.6 mm on a 2.86 m run) because of the sim's segment-picking nudge (`v4.boxesOf`).

## Verified (`docs/export/verify_export.txt`)
- `uv run --with pycollada --with numpy --with trimesh tools/verify_export.py` (independent parser, pycollada) - both files ALL PASS:
  unit 1 m + Z_UP; categories and counts = the sim; 60 Pinroses by type = the layout; 278 channels (52 thick + 226 thin); 7 3D structures
  (demo); 11 sockets, 19 grid bars, pier, window; 9 shared Pinrose definitions; all transforms rigid; floor bbox = the measured floor
  18.404 × 10.799 m at z 0; walls 0-2.86 m; not mirrored (chamfer in the NW); all channel sections 17 × 17 / 17 × 30 mm; 55 one-piece
  vertical channels = their layout run (max error 0.001 mm); 19 3D segments = node-to-node + overlap (e.g. 1.200 m → 1.230 m box);
  the GLB matches the DAE's extent.
- `node tools/preview_export.mjs` - three.js ColladaLoader re-import (second reader): same counts, floor 18.404 × 10.799, walls 2.860;
  renders `docs/export/pinrose_V7*_{overview,corner,pinrose}.png`.
- `node tools/verify_export_ui.mjs` - in the single HTML (file://): the buttons download a DAE (m, Z up, category groups), a GLB and an
  STL (1.22 M triangles, mm); "Ceiling planes" adds the Ceiling group; no page errors. Panel screenshot `docs/export/panel_export_3d.png`.

## SketchUp: which versions can import a .dae (checked on help.sketchup.com, Dec 2026)
- **SketchUp Pro / Studio / Go (desktop or web with a subscription):** yes. Desktop: File > Import > "COLLADA Files (*.dae)".
  Web with a subscription: Main menu > Import > My Device.
- **SketchUp Make 2017** (the old free desktop version): yes, File > Import > COLLADA.
- **Free SketchUp for Web: no.** It imports only .skp / .jpg / .png (and its STL import also needs a subscription). If that is what she
  has, someone with Pro (or Make 2017) opens the .dae and saves it as .skp, and the free web version opens that .skp.

Import options (desktop, the "Options…" button in the Import dialog): **Merge coplanar faces: off** (keeps the channels and covers as
they are), **Import materials: on**, **Preserve drawing origin: on** (if the option is there), Validate: off (faster). Units come from the file (metres), so no scaling is needed. Check with the Tape
Measure: walls are 2.86 m high and a thin channel is 17 mm wide. Afterwards: Outliner shows the category groups → select a group →
Entity Info → Tag (for example "Channels thick", "Pinroses") to hide or show by tag.
Not tested here (no SketchUp on this machine): SketchUp may drop very small faces (< ~1 mm) on the Pinrose covers. If covers come in with holes,
the fix is to export lighter covers (or untick "printed cover" to use the plainer shell).
