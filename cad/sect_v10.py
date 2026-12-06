import sys, numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
H = Path(__file__).resolve().parent


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0.0, 0.0
    g = unary_union([Polygon(np.c_[e[:, 0], e[:, 2]]).buffer(0) for e in s.discrete])
    zc = g.centroid.y; I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        I_ += g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area * (z0 + 0.025 - zc) ** 2
    return g.area, I_


ys = np.arange(20.0, 140.01, 0.5)
for p in ("out_v9/asm/bracket.stl", "out_v10/asm/bracket.stl"):
    m = trimesh.load(H / p)
    pr = [sec_props(m, y) for y in ys]
    i = int(np.argmin([q[1] for q in pr])); j = int(np.argmin([q[0] for q in pr]))
    print(p, "minI", ys[i], np.round(pr[i], 1), "minA", ys[j], np.round(pr[j], 1))
    zi = [k for k, y in enumerate(ys) if 44 <= y <= 124]
    i2 = min(zi, key=lambda k: pr[k][1]); j2 = min(zi, key=lambda k: pr[k][0])
    print("   zone y44-124: minI", ys[i2], np.round(pr[i2], 1), "minA", ys[j2], np.round(pr[j2], 1))
