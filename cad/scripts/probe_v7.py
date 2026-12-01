"""v7 probe: straight-side midpoints, bracket ribs, features near them (cover frame)."""
import sys
from pathlib import Path
import numpy as np, trimesh
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pinrose_v2 as V, pinrose_v6 as P6
from shapely.geometry import Polygon, LineString, Point

cov, br, ring = V.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
print("out1 bounds", np.round(out1.bounds, 2))
# straight segments: walk outer outline, find longest runs of collinear points
c = np.asarray(out1.simplify(0.05).exterior.coords)
segs = [(np.linalg.norm(c[i + 1] - c[i]), c[i], c[i + 1]) for i in range(len(c) - 1)]
segs.sort(key=lambda s: -s[0])
for L, a, b in segs[:4]:
    m = (a + b) / 2
    print("seg len %.2f  a %s b %s mid %s" % (L, np.round(a, 2), np.round(b, 2), np.round(m, 2)))
ci = np.asarray(in1.simplify(0.05).exterior.coords)
segi = sorted([(np.linalg.norm(ci[i + 1] - ci[i]), ci[i], ci[i + 1]) for i in range(len(ci) - 1)], key=lambda s: -s[0])
for L, a, b in segi[:2]:
    print("inner seg len %.2f a %s b %s mid %s" % (L, np.round(a, 2), np.round(b, 2), np.round((a + b) / 2, 2)))
brc = trimesh.load(P6.OUT / "asm" / "bracket.stl")
for z in (37, 40, 44, 46.5, 48.5):
    s = brc.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    polys = [Polygon(e[:, :2]) for e in s.discrete]
    print("bracket z", z, [(round(p.area, 1), np.round(p.bounds, 2).tolist()) for p in polys if p.area < 3000])
for n in ("strap", "strap2", "motor", "cover"):
    m = trimesh.load(P6.OUT / "asm" / f"{n}.stl")
    print(n, np.round(m.bounds, 2).tolist())
# what of the cover sits above z 30 inside, near the straight-side middles
cover = trimesh.load(P6.OUT / "asm" / "cover.stl")
for z in (31, 35, 40, 45, 48):
    s = cover.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    print("cover z", z, "loops", len(s.discrete), [round(Polygon(e[:, :2]).area, 1) for e in s.discrete])
