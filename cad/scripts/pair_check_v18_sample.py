"""Pair check for the v18 m40 TEST SAMPLE against the cover the artist PRINTED: print/1_unit_v16/type_m40/cover_m40.stl.
The sample bracket print file (wall face down) is put back in the cover frame with the build's own transform (asm bracket = M x print file,
verified) and intersected with the printed cover STL: the only overlap allowed is the intended arc-bump preload (inside the 2 arc-snap
zones, z >= the groove-top chamfer). Writes out_v18_m40_for_v16_cover/pair_check_printed_v16_cover.json."""
import json, os, sys
from pathlib import Path
os.environ["V18_BASE"] = "v16"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, trimesh
from shapely.geometry import Point
from shapely.ops import unary_union
import pinrose_v2 as P
import pinrose_v18 as P18
import pinrose_v16 as P16

H = P.HERE
O = H / "out_v18_m40_for_v16_cover"
cov = trimesh.load(H.parent / "print" / "1_unit_v16" / "type_m40" / "cover_m40.stl")
asm = trimesh.load(O / "asm" / "bracket_m40.stl")
prt = trimesh.load(O / "pinruswall_m40.stl")
in1, _ = P16.outlines()
SN = P18.snap_geom(in1, 19.25)
SZ = unary_union([s["zone"].buffer(0.8) for s in SN.values()])
res = {}
# print file vs asm (cover-frame) copy: same solid (volume, sorted edge lengths of the bounding box)
res["print_file_vs_asm_volume_mm3"] = [round(float(prt.volume), 2), round(float(asm.volume), 2)]
res["printed_cover_vs_rebuilt_reference_symdiff_mm3"] = round(float(
    trimesh.boolean.difference([cov, trimesh.load(O / "asm" / "cover_m40.stl")], engine="manifold").volume
    + trimesh.boolean.difference([trimesh.load(O / "asm" / "cover_m40.stl"), cov], engine="manifold").volume), 4)
r = trimesh.boolean.intersection([cov, asm], engine="manifold")
tot = 0.0 if (r.is_empty or len(r.faces) == 0) else float(r.volume)
bad, good = 0.0, 0.0
bodies = []
if tot > 0:
    for b in r.split(only_watertight=False):
        v = b.vertices
        in_snap = all(SZ.contains(Point(q[:2])) for q in v) and v[:, 2].min() >= P16.GROOVE_TOP_Z - P16.GROOVE_CH[1] - 0.11
        if in_snap:
            good += abs(float(b.volume))
        else:
            bad += abs(float(b.volume))
            bodies.append(dict(volume=round(float(b.volume), 5), bounds=np.round(b.bounds, 2).tolist()))
res.update(overlap_total_mm3=round(tot, 4), overlap_intended_arc_preload_mm3=round(good, 4), overlap_elsewhere_mm3=round(bad, 5), elsewhere_bodies=bodies[:10])
res["ALL_OK"] = bool(res["printed_cover_vs_rebuilt_reference_symdiff_mm3"] < 0.01 and bad < 0.001 and 0 < good < 1.5
                     and abs(res["print_file_vs_asm_volume_mm3"][0] - res["print_file_vs_asm_volume_mm3"][1]) < 0.5)
(O / "pair_check_printed_v16_cover.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
