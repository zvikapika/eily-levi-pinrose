"""2D: narrowest bracket plate width (inner outline minus channel-end relief) in the channel zone, for type subsets."""
import sys, json, numpy as np
from pathlib import Path
from shapely.geometry import box as sbox, LineString
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P, pinrose_v6 as P6, pinrose_v7 as P7, pinrose_v10 as P10
BL = json.loads((P10.OUT / "build_log.json").read_text())
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
plans = {}
for tn, tau in P10.TYPES.items():
    E, q, d = P10.ends_for(FK, tau, BL["types"][tn]["line_offset_mm"])
    ps = []
    for e in E.values():
        fins, ribs = e.fin_plans(in1)
        ps += [e.channel_plan(a_out=-5.0)] + fins + ribs
    plans[tn] = unary_union(ps).buffer(P10.RELIEF_CLR, join_style="mitre")
for sub in (list(P10.TYPES), ["t0", "p12", "m14", "p25", "m27"], ["p38", "m40"], ["t0"], ["m40"], ["p38"]):
    rel = unary_union([plans[t] for t in sub])
    plate = in1.difference(rel)
    worst = (1e9, None)
    for y in np.arange(55, 125, 0.25):
        seg = LineString([(-120, y), (20, y)]).intersection(plate)
        segs = [g for g in getattr(seg, "geoms", [seg]) if g.length > 0]
        # the piece containing / nearest the axis
        best = max((g.length for g in segs if g.distance(LineString([(P.AXIS_X, y - 0.01), (P.AXIS_X, y + 0.01)])) < 15), default=0.0)
        worst = min(worst, (best, y))
    print(sub, "narrowest central plate width %.1f mm at y %.2f" % worst)
