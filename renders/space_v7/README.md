# Pinrose V7 space renders (forge)
Source: `sim/export/pinrose_V7.glb` (main @ 0a2490e) — geometry unchanged: 60 units, 52 thick + 226 thin channels, no Channel_3D.
Added only for the photo: ceiling slab, white round ceiling pipes on drop rods (over the exported grid lines), black tracks + spots, recessed LED panels, materials, 2 procedural figures (woman 1.65 m, man 1.80 m), folding partition shown partly open.
Blender 5.2.1, Cycles Metal GPU (M4), 160 spp + OpenImageDenoise, AgX, ~1.5-3 min per 2400 px frame.
Reproduce: `blender -b -P scripts/scene.py -- <ext|int1..int5> 2400 160 out.png <L|R|both> [exposure]` (edit GLB path at the top).
The .blend isn't stored (it's rebuilt by scene.py in seconds).

## Round 2 (2026-12-27) - dark/lit set
Accepted: `exterior_cinematic_dark_inner`, `interior_dark_01`, `interior_dark_02`. New: `interior_lit_02_gap` (lit side, last partition panel open, dark space + glowing Pinroses through the gap). `contact.jpg` = these four.
Dark settings: `DARK=L NOFIG=1 CUPEM=20 MDF0=b9b2a6 MDF1=cfc9be LEDR=0.5 PINW=3`, look `AgX - Medium High Contrast`, exposure -2.2 (interiors).
lit_02: `... FLOORCRACK=0 PANELK=3500 FILLW=200 PANG=90 WBT=4000 WBTINT=0 CAMPOS=12.5,-4.0,1.3 CAMTGT=0.0,-6.2,1.35 LENS=35`, `lit2 2400 192 out.png R -1.0`.
`FLOORCRACK=0` removes the Voronoi crack lines that read as mesh seams (`interior_lit_01` re-rendered with it).

Round 2 (artist): 1.5 m thinning `THIN=1.5 THINSEED=6` -> 21 of 60 units (L10 / R11, 4 on floor, min c-c 1.53 m). Dark fill `DARKFILL=10` (interiors) / `2` (exterior). Lit side: `PANELK=3500 FILLW=200 WBT=4000 WBTINT=0 MDFPLAIN=1 PANG=-90`, exposure -1.0. Exterior: `PANG=90 PANELNOGLOSS=1 PIPEUNLINK=1 GAPW=120 EXTBG=0.03 FLOORCRACK=0`.

## Round 3 (2026-12-27) - random layout + partition as in V7
`RAND=100` (replaces THIN): variable-radius Poisson pick on the V7 nodes, min 1.5 m, 2 empty zones, all 9 types, extra 0/90/180/270 spin so neighbours differ -> 18 of 60 (L8 / R10, 3 floor), min c-c 1.50 m, nearest-neighbour 1.50-3.97 m, heights 0.53-2.42 m.
`PARTGLB=1`: the V7 `Partitions` group as exported (5 panels in zig-zag along the line, open between), brown MDF `MDF0=b39372 MDF1=c4a582 MDFPLAIN=1`.
Re-rendered: `interior_dark_01/02` (96 spp), `interior_lit_02_gap` (CAMPOS=15.0,-6.6,1.35 CAMTGT=11.3,-2.2,1.3 LENS=22, 128 spp), `exterior_cinematic_dark_inner` (128 spp). `interior_lit_01` (CAMPOS=12.6,-3.4,1.3 CAMTGT=18.4,-1.2,1.4 LENS=24, 128 spp). `contact.jpg` = all five. Funnels still stub cups.
