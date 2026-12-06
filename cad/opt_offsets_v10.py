"""Joint line-offset search for the 7 types: maximise the narrowest central bracket plate width left by the UNION of all
channel-end reliefs (one bracket for all types), keeping each notch >= MIN_END_MARGIN from the ends of the straight walls
and the relief >= SCREW_RELIEF_MIN from the y 95 screw countersink. Prints the OFFSETS dict for pinrose_v10.py."""
import sys, json, numpy as np
from pathlib import Path
from shapely.geometry import LineString, Point, Polygon, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P, pinrose_v6 as P6, pinrose_v7 as P7, pinrose_v10 as P10

MIN_END_MARGIN = 15.0
RIB_ROOM = 12.0 + 3.0 + 2.5          # rib piece + gap to relief + margin to the end of the straight wall
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
hole = Point(P.AXIS_X, P.WALL_SCREW_Y[1]).buffer(P.WALL_SCREW_CSK_D / 2)
YS = np.arange(50, 128, 0.5)
AX = LineString([(P.AXIS_X, 0), (P.AXIS_X, 200)])


def plan(tn, off):
    E, q, d = P10.ends_for(FK, P10.TYPES[tn], off)
    m_end = min(E[k].f["outer_len"] / 2 - max(abs(E[k].s0), abs(E[k].s1)) for k in E)
    ps = []
    for e in E.values():
        fins, ribs = e.fin_plans(in1)
        ps += [e.channel_plan(a_out=-5.0)] + fins + ribs
    rel = unary_union(ps).buffer(P10.RELIEF_CLR, join_style="mitre")
    # room for a 12 mm cover-lock rib piece + 3 mm gap + 2 mm on the straight wall at both ends of each side
    room = True
    for f in FK.values():
        T = np.c_[f["t"], -f["n"]]
        loc = [Polygon((np.asarray(g.exterior.coords) - f["p_in"]) @ T) for g in getattr(rel, "geoms", [rel])]
        loc = unary_union([g.intersection(sbox(-200, -15, 200, 2)) for g in loc])
        if not loc.is_empty:
            room &= max(abs(loc.bounds[0]), abs(loc.bounds[2])) <= f["outer_len"] / 2 - RIB_ROOM
    ok = m_end >= MIN_END_MARGIN and rel.distance(hole) >= P10.SCREW_RELIEF_MIN and room
    return rel, ok


def width(rel):
    plate = in1.difference(rel)
    w = 1e9
    for y in YS:
        seg = LineString([(-120, y), (20, y)]).intersection(plate)
        segs = [g for g in getattr(seg, "geoms", [seg]) if g.length > 0]
        best = max((g.length for g in segs if g.distance(Point(P.AXIS_X, y)) < 12), default=0.0)
        w = min(w, best)
    return w


cands = {}
for tn in P10.TYPES:
    cands[tn] = {}
    for off in np.arange(-25.0, 30.01, 0.5):
        rel, ok = plan(tn, off)
        if ok:
            cands[tn][round(float(off), 2)] = rel
    print(tn, "feasible offsets", min(cands[tn]), "..", max(cands[tn]), len(cands[tn]), flush=True)
cur = {}
for tn in P10.TYPES:          # start: the max-margin offset (pinrose_v10.choose_offset), snapped to the 1 mm grid
    b = P10.choose_offset(FK, P10.TYPES[tn], in1)
    cur[tn] = min(cands[tn], key=lambda o: abs(o - b[1]))
start = dict(cur)
best_w = width(unary_union([cands[t][cur[t]] for t in cur]))
print("start", cur, round(best_w, 2), flush=True)
for it in range(3):
    for tn in sorted(P10.TYPES, key=lambda t: -abs(P10.TYPES[t])):
        others = unary_union([cands[t][cur[t]] for t in cur if t != tn])
        res = sorted(((width(unary_union([others, rel])), off) for off, rel in cands[tn].items()), key=lambda r: (-r[0], abs(r[1] - start[tn])))
        w_top = res[0][0]
        # among offsets within 0.3 mm of the best width, take the one closest to the max-margin offset
        off = min((r for r in res if r[0] >= w_top - 0.3), key=lambda r: abs(r[1] - start[tn]))[1]
        if w_top > best_w + 0.3 or off != cur[tn] and width(unary_union([others, cands[tn][off]])) >= best_w - 1e-6:
            cur[tn] = off
            best_w = width(unary_union([cands[t][cur[t]] for t in cur]))
        print("pass", it, tn, cur[tn], round(best_w, 2), flush=True)
print("OFFSETS =", json.dumps(cur), "narrowest", round(best_w, 2))
