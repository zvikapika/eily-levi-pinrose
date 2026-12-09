"""v12 probe: does a full continuous 17x17 channel (z 33..50) through the unit clear the inside parts, per type (v10 lines)?"""
import sys, json
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Point
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v10 as P10
from trimesh.proximity import ProximityQuery

A6 = P6.OUT / "asm"
L = {n: trimesh.load(A6 / f"{n}.stl") for n in ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
for n, m in L.items():
    print(f"{n:14s} bounds {np.round(m.bounds, 1).tolist()}")
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
print("in1 bounds", np.round(in1.bounds, 1))


def ivol(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    return 0.0 if r.is_empty or len(r.faces) == 0 else float(r.volume)


def mind(a, b, n=6000):
    pts, _ = trimesh.sample.sample_surface_even(a, n, seed=1)
    return round(float(ProximityQuery(b).on_surface(pts)[1].min()), 2)


res = {}
for tn, tau in P10.TYPES.items():
    E, q, d = P10.ends_for(FK, tau, P10.OFFSETS[tn])
    e = list(E.values())[0]
    nrm = np.array([-d[1], d[0]])
    def strip(hw, z0, z1, L_=200.0):
        from shapely.geometry import Polygon
        pl = Polygon([q - d * L_ + nrm * hw, q + d * L_ + nrm * hw, q + d * L_ - nrm * hw, q - d * L_ - nrm * hw])
        return P.prism(pl, z0, z1), pl
    ch, pl = strip(8.5, 33.0, 50.0)
    tun, plt = strip(8.5 + 0.5 + 2.5, 29.5, 50.0)
    r = {}
    for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]:
        r[n] = (round(ivol(ch, L[n]), 2), mind(ch, L[n]), round(ivol(tun, L[n]), 2))
    # cover inside the inner outline only (exclude walls)
    inner = P.prism(in1.buffer(-0.3), 0.0, 60.0)
    r["cover_inside"] = round(ivol(ivol and trimesh.boolean.intersection([ch, inner], engine="manifold"), L["cover"]), 2)
    r["tunnel_cover_inside"] = round(ivol(trimesh.boolean.intersection([tun, inner], engine="manifold"), L["cover"]), 2)
    scr = {y: round(Point(P.AXIS_X, y).distance(pl), 2) for y in P.WALL_SCREW_Y}
    r["screw_centre_dist_to_channel"] = scr
    r["q"] = np.round(q, 2).tolist()
    res[tn] = r
    print(tn, r, flush=True)
