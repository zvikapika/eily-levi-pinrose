# Pinrose V7 space renders (forge)
Source: `sim/export/pinrose_V7.glb` (main @ 0a2490e) — geometry unchanged: 60 units, 52 thick + 226 thin channels, no Channel_3D.
Added only for the photo: ceiling slab, white round ceiling pipes on drop rods (over the exported grid lines), black tracks + spots, recessed LED panels, materials, 2 procedural figures (woman 1.65 m, man 1.80 m), folding partition shown partly open.
Blender 5.2.1, Cycles Metal GPU (M4), 160 spp + OpenImageDenoise, AgX, ~1.5-3 min per 2400 px frame.
Reproduce: `blender -b -P scripts/scene.py -- <ext|int1..int5> 2400 160 out.png <L|R|both> [exposure]` (edit GLB path at the top).
The .blend isn't stored (it's rebuilt by scene.py in seconds).
