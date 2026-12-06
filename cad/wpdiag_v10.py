"""quick wire-path diagnosis for one or more types (same model as checks_v10 section 7)."""
import sys, json
import numpy as np, trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P, pinrose_v6 as P6, pinrose_v7 as P7, pinrose_v10 as P10
import wirepath_v9 as WP
A = P10.OUT / "asm"
ld = lambda n: trimesh.load(A / f"{n}.stl")
BL = json.loads((P10.OUT / "build_log.json").read_text())
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
motor = trimesh.boolean.union([ld("motor"), ld("flange"), ld("shaft")], engine="manifold")
static = dict(bracket=ld("bracket"), motor=motor, strap=ld("strap"), strap2=ld("strap2"), ring=ld("ring"),
              coupler_sweep=ld("coupler_sweep"), crank_sweep=ld("crank_sweep"))
names = dict(static)
socc = WP.static_occupancy(static)
for tn in sys.argv[1:]:
    E, q, d = P10.ends_for(FK, P10.TYPES[tn], BL["types"][tn]["line_offset_mm"])
    bores, shells = [], []
    for e in E.values():
        o = P.prism(e.poly(-40, e.a_end, -8.5, 8.5), 33, 50)
        b = P.prism(e.poly(-40, e.a_end + 0.01, -7.5, 7.5), 34, 49)
        bores.append(b)
        shells.append(trimesh.boolean.difference([o, P.prism(e.poly(-41, e.a_end + 1, -7.5, 7.5), 34, 49)], engine="manifold"))
    cv = ld(f"cover_{tn}")
    res, pts, edt = WP.wire_path(dict(cover=cv, a=shells[0], b=shells[1]), bores, out1, static_occ=socc)
    ij = np.round((pts - np.array([WP.X0, WP.Y0, WP.Z0])) / WP.H - 0.5).astype(int)
    ev = edt[tuple(ij.T)]
    k = int(np.argmin(ev)); p = pts[k]
    for i in range(0, len(pts), max(1, len(pts) // 40)):
        print("     path", np.round(pts[i], 1), round(float(ev[i]), 2))
    print(tn, res, "bottleneck at", np.round(p, 1))
    from scipy import ndimage
    xs, ys, zs = WP.grid()
    chs = [WP.raster(c, xs, ys, zs) for c in bores]
    outside = ~WP.plan_mask(out1.buffer(1.0), xs, ys)[:, :, None]
    rb = res["bottleneck_edt_mm"]
    lab, _ = ndimage.label(edt >= rb + 0.2)
    la = set(np.unique(lab[chs[0] & outside & (edt >= rb + 0.2)])) - {0}
    lb = set(np.unique(lab[chs[1] & outside & (edt >= rb + 0.2)])) - {0}
    print("   seed max edt A/B", edt[chs[0] & outside].max(), edt[chs[1] & outside].max(), "comps", la, lb)
    ca = np.isin(lab, list(la)); cb = np.isin(lab, list(lb))
    dA = ndimage.distance_transform_edt(~ca); dB = ndimage.distance_transform_edt(~cb)
    s = np.where(edt >= rb - 0.01, dA + dB, 1e9)
    k2 = np.unravel_index(np.argmin(s), s.shape)
    print("   sum-dist min", s[k2] * WP.H, "mm")
    both = np.argwhere(s <= s[k2] + 1)
    if len(both):
        pp = np.c_[xs[both[:, 0]], ys[both[:, 1]], zs[both[:, 2]]]
        print("   true bottleneck voxels", len(pp), "mean", np.round(pp.mean(0), 1), "min", np.round(pp.min(0), 1), "max", np.round(pp.max(0), 1))
        p = pp.mean(0)
    from trimesh.proximity import ProximityQuery
    for n, m in {**names, "cover": cv, "shellA": shells[0], "shellB": shells[1]}.items():
        print("   dist to", n, round(float(ProximityQuery(m).on_surface([p])[1][0]), 2))
