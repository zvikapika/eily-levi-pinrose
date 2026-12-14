"""v17 probe: insertion numbers for 9 types on the REAL inner outline (2D), before building."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from shapely.geometry import LineString, Point
import pinrose_v16 as P16
import pinrose_v15 as P15
import pinrose_v14 as P14
import pinrose_v10 as P10
import pinrose_v6 as P6
from pinrose_v7 import side_frames

P10.TYPES.update({"p45": 45.0, "p50": 50.0})
parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
F = side_frames(out1, in1)
print("in1 bounds", np.round(in1.bounds, 2), "out1 bounds", np.round(out1.bounds, 2))
for k, f in F.items():
    print(k, f["front_name"], "p_out", np.round(f["p_out"], 2), "t", np.round(f["t"], 4), "outer_len", round(f["outer_len"], 2), "seg", np.round(f["outer_seg"], 2).tolist())
IS = P14.inner_straight(in1)
print("inner straight", {k: np.round(v, 2).tolist() for k, v in IS.items()})
for n, m in ph.items():
    print("ph", n, np.round(m.bounds, 2).tolist())
for n, m in parts.items():
    print("part", n, np.round(m.bounds, 2).tolist())


def enter(poly, p, d, L=200.0):
    """first a where p + a d (a from -L) enters poly."""
    ln = LineString([p - d * L, p + d * L])
    g = ln.intersection(poly)
    pts = [c for gg in getattr(g, "geoms", [g]) for c in gg.coords]
    return min(float(np.dot(np.asarray(c) - p, d)) for c in pts)


h = 8.5
for tn, tau in P10.TYPES.items():
    ends, q, d = P14.end_data(F, tn)
    for k, r in ends.items():
        e = r["E"]
        ain_real = {s: enter(in1, e.c0 + e.e * s, e.din) for s in np.linspace(-h, h, 35)}
        aout_real = {s: enter(out1, e.c0 + e.e * s, e.din) for s in (-h - 0.5, h + 0.5)}
        need = max(ain_real.values()) + 5.0
        ac = r["a_in_c"]
        print(f"{tn:4s} {e.f['front_name']:5s} inc {e.inc:5.1f} s0..s1 {e.s0:7.2f}..{e.s1:7.2f} outer half {e.f['outer_len']/2:.2f}"
              f" a_end v16 {r['a_end']:6.2f} centre ins v16 {r['a_end']-ac:5.2f} min corner v16(real) {r['a_end']-max(ain_real.values()):5.2f}"
              f" need centre ins {need-ac:5.2f} (rule 5+8.5tan {5+8.5*np.tan(np.radians(e.inc)):5.2f}) ain_line_max {r['a_edges'][1]:.2f} real {max(ain_real.values()):.2f}")
