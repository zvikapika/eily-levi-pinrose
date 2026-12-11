"""v13 probe: outline numbers, per-type channel end geometry with 0.5 notch play, bracket features near the ends."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
from shapely.geometry import Point, LineString
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v10 as P10
from pinrose_v7 import side_frames
from pinrose_v2 import AXIS_X, RIM_Z

parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
print("in1 bounds", np.round(in1.bounds, 2), "out1 bounds", np.round(out1.bounds, 2))
for y in [-8, -6, -4, -2, 0, 2, 5, 10, 19.25, 30, 60, 87, 110, 120, 125, 130, 135, 140, 145, 148, 150, 152]:
    try:
        a, b = V.half_width(in1, y)
        print(f"y {y:6.1f} inner x {a:7.2f}..{b:7.2f} w {b-a:6.2f}")
    except Exception as e:
        print(y, "none")
F = side_frames(out1, in1)
for k, f in F.items():
    print(k, f["front_name"], "t", np.round(f["t"], 4), "n", np.round(f["n"], 4), "p_out", np.round(f["p_out"], 2), "p_in", np.round(f["p_in"], 2), "len", round(f["outer_len"], 2), "seg", np.round(f["outer_seg"], 2).tolist())
P10.NOTCH_CLR = 0.5
for tn, tau in P10.TYPES.items():
    E, q, d = P10.ends_for(F, tau, P10.OFFSETS[tn])
    for k, e in E.items():
        ai0 = e.a_in(0.0)
        h = 8.5
        print(tn, k, "inc", round(e.inc, 1), "a_in(0)", round(ai0, 2), "a_in(+h)", round(e.a_in(h), 2), "a_in(-h)", round(e.a_in(-h), 2),
              "s", round(e.s0, 2), round(e.s1, 2), "corner ins at cl10:", round(ai0 + 10 - max(e.a_in(h), e.a_in(-h)), 2), round(ai0 + 10 - min(e.a_in(h), e.a_in(-h)), 2))
# bracket section below the plate
sec = parts["bracket"].section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
for e in sec.discrete:
    print("bracket z40 loop bounds", np.round([e[:, 0].min(), e[:, 1].min(), e[:, 0].max(), e[:, 1].max()], 2))
sec = parts["cover"].section(plane_origin=[0, 0, 42.0], plane_normal=[0, 0, 1])
for e in sec.discrete:
    print("cover z42 loop bounds", np.round([e[:, 0].min(), e[:, 1].min(), e[:, 0].max(), e[:, 1].max()], 2), len(e))
print("snap", log6["snap_y"])
print("cup top", V.CUP_TOP_Z, "cover bounds", np.round(parts["cover"].bounds, 2))
