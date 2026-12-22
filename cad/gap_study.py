"""Pinrose study (no print files): ONE common channel gap G for all 9 types.

Artist: "Can all the channel distances be unified, so I can prepare the walls first and only at the end choose which Pinrose
goes where - without harming the outside look?"

Model (cover frame of the v17/v19 build, channel band z 33..50 = RIM_Z - 17 .. RIM_Z):
- every type keeps its channel line through M at its angle (outside look unchanged: the notches stay where they are);
- the two straight-cut channel ends are G apart along that line; the unit may sit with M offset o from the gap middle;
- per side the end may sit anywhere between
    R = farthest from M  : insertion rule (v17: a_end = max(centre + 10, deepest real corner + 5.0 + 0.5);
                           relaxed: deepest real corner + 5.5 only)
    C = closest to M     : the 17 x 17 stub (+ the 20 wide bracket relief, 0.5 past the end) stays >= 2.0 mm from everything
                           inside: motor (+flange, shaft), coupler / crank sweeps, straps, ring, cover inside features (v19
                           cover: cup, square bosses, ribs...), side-clip zones, arc-snap zones, wire gate, and stays inside
                           the inner outline; wall screw 1 (y 15.5) countersink >= 2.0 from the relief (screw 2 may move as v17).
- a type takes G if  C+ + C- <= G <= R+ + R-; offset o chosen closest to 0.
Writes out_gap_study/study.json.
"""
import json, sys
import numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
import pinrose_v17 as P17

OUT = P.HERE / "out_gap_study"; OUT.mkdir(exist_ok=True)
A17 = P17.OUT / "asm"
TY = list(P15.TYPES)
CJ = json.loads((P17.OUT / "chans.json").read_text())
BL = json.loads((P17.OUT / "build_log.json").read_text())
IN1, OUT1 = P17.IN1, P17.OUT1
FK = P7F = None
from pinrose_v7 import side_frames
FK = side_frames(OUT1, IN1)
Z0, Z1 = P.RIM_Z - P14.CH_H, P.RIM_Z          # 33 .. 50
CLR = 2.0
HW = P14.CH_W / 2
RW = P14.CH_W / 2 + P14.NOTCH_CLR + P14.REL_SIDE   # relief half width 10
ld = lambda p: trimesh.load(p)


def section_geom(m, zs):
    """list of (z, plan geometry of m at z)"""
    res = []
    for z in zs:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            continue
        T = np.eye(4); T[2, 3] = -z
        pl2, _ = s.to_planar(to_2D=T, check=False)
        polys = [pg.buffer(0) for pg in pl2.polygons_full]
        if not polys:          # open sections (sweeps): keep the lines
            polys = [LineString(loop[:, :2]) for loop in s.discrete if len(loop) >= 2]
        if polys:
            res.append((float(z), unary_union(polys)))
    return res


ZS = np.arange(20.0, Z1 + 0.01, 0.25)
motor = trimesh.boolean.union([ld(A17 / f"{n}.stl") for n in ("motor", "flange", "shaft")], engine="manifold")
OBJ3 = dict(motor=motor, coupler_sweep=ld(A17 / "coupler_sweep.stl"), crank_sweep=ld(A17 / "crank_sweep.stl"),
            straps=trimesh.util.concatenate([ld(A17 / "strap.stl"), ld(A17 / "strap2.stl")]), ring=ld(A17 / "ring.stl"))
SEC3 = {k: section_geom(m, ZS) for k, m in OBJ3.items()}
print("3D sections", {k: len(v) for k, v in SEC3.items()}, flush=True)
INNER = IN1.buffer(-0.4)
COV = {tn: ld(P.HERE / "out_v19" / f"cover_{tn}.stl") for tn in TY}
SECC = {tn: [(z, g.intersection(INNER)) for z, g in section_geom(COV[tn], ZS)] for tn in TY}
SECC = {tn: [(z, g) for z, g in v if not g.is_empty and g.area > 0.01] for tn, v in SECC.items()}
print("cover inside features in the band", {tn: len(v) for tn, v in SECC.items()}, flush=True)
GATE = P14.gate_plan()


def d3(sec, pl):
    """3D distance from the prism pl x [Z0, Z1] to the sliced object."""
    best = 1e9
    for z, g in sec:
        dz = max(0.0, Z0 - z, z - Z1)
        best = min(best, float(np.hypot(pl.distance(g), dz)))
    return best


def clearances(tn, r, a):
    """clearances (mm) of the channel stub ending at a (along din) + its relief."""
    e = r["E"]
    ch = e.poly(r["a_in_c"] - 12.0, a, -HW, HW)              # inside part of the stub (the wall part is the notch)
    rel = e.poly(-40.0, a + P14.REL_END, -RW, RW)
    c = {k: round(d3(SEC3[k], ch), 3) for k in OBJ3}
    c["cover_inside_features"] = round(d3(SECC[tn], e.poly(r["a_deep_real"], a, -HW, HW)), 3) if SECC[tn] else 99.0
    cz = [P15.clip_from_json(x)["zone"] for x in CJ[tn]["clips"].values()]
    c["side_clip_zones"] = round(min(rel.distance(z) for z in cz), 3)
    sz = [P16.snap_geom(IN1, float(v))[sd]["zone"] for sd, v in CJ[tn]["arc_snaps"].items() if v is not None]
    c["arc_snap_zones"] = round(min(rel.distance(z) for z in sz), 3)
    c["wire_gate"] = round(rel.distance(GATE), 3)
    c["wall_screw1_csk"] = round(Point(P.AXIS_X, P.WALL_SCREW_Y[0]).buffer(P.WALL_SCREW_CSK_D / 2).distance(rel), 3)
    c["info_wall_screw2_csk_y95"] = round(Point(P.AXIS_X, P.WALL_SCREW_Y[1]).buffer(P.WALL_SCREW_CSK_D / 2).distance(rel), 3)
    stub_in = e.poly(r["a_end"], max(a, r["a_end"] + 0.01), -HW, HW)     # the added (deeper) part of the stub
    c["inside_inner_outline"] = round(-IN1.exterior.distance(stub_in) if not IN1.contains(stub_in) else IN1.exterior.distance(stub_in), 3)
    return c


NOCLIP = bool(__import__("os").environ.get("GAP_NOCLIP"))
LIMITS = dict(motor=CLR, coupler_sweep=CLR, crank_sweep=CLR, straps=CLR, ring=CLR, cover_inside_features=CLR,
              side_clip_zones=CLR, arc_snap_zones=CLR, wire_gate=CLR, wall_screw1_csk=CLR, inside_inner_outline=0.48)


if NOCLIP:
    LIMITS.pop("side_clip_zones")


def ok(c, lim=None):
    lim = lim or LIMITS
    return all(c[k] >= lim[k] - 1e-9 for k in lim)


res = {}
for tn in TY:
    ends, q, d = P17.end_data_v17(FK, tn)
    d = np.asarray(d, float); q = np.asarray(q, float)
    out = {}
    for k, r in ends.items():
        e = r["E"]
        tpos = lambda a: float(np.dot(e.P(a, 0.0) - q, d))
        a_v17 = r["a_end"]
        a_rel = r["a_deep_real"] + P17.INS_MIN + P17.INS_CLR
        # deepest clash-free a (0.5 steps, then refine to 0.02)
        a, step = a_v17, 0.5
        c_last = c_v17 = clearances(tn, r, a)
        LIM = {x: min(LIMITS[x], c_v17[x]) for x in LIMITS}      # never stricter than the shipped v17/v19 state
        while True:
            c = clearances(tn, r, a + step)
            if not ok(c, LIM):
                if step <= 0.03:
                    break
                step /= 5.0
                continue
            a += step; c_last = c
            if a - a_v17 > 80:
                break
        cfail = clearances(tn, r, a + step)
        bad = sorted([x for x in LIM if cfail[x] < LIM[x]])
        out[e.f["front_name"]] = dict(
            key=k, incidence_deg=round(e.inc, 2),
            # t = signed position of the end face along d (from M); din_dot_d = -1: this end is on the +t side
            din_dot_d=round(float(np.dot(e.din, d))), t_v17=round(tpos(a_v17), 3), t_relaxed=round(tpos(a_rel), 3),
            t_deepest_clear=round(tpos(a), 3),
            R_v17=round(abs(tpos(a_v17)), 3), R_relaxed=round(abs(tpos(a_rel)), 3), a_in_centre=round(r["a_in_c"], 3), a_v17=round(a_v17, 3), a_relaxed=round(a_rel, 3),
            a_deepest_clear=round(a, 3), centreline_insertion_v17=round(a_v17 - r["a_in_c"], 3),
            centreline_insertion_relaxed=round(a_rel - r["a_in_c"], 3), max_centreline_insertion=round(a - r["a_in_c"], 3),
            limited_by=bad, clearances_at_v17_end=c_v17, clearances_at_deepest=c_last)
        print(tn, e.f["front_name"], {x: out[e.f["front_name"]][x] for x in ("incidence_deg", "din_dot_d", "t_v17", "t_relaxed", "t_deepest_clear", "limited_by")}, flush=True)
    res[tn] = dict(tau=P15.TYPES[tn], M=q.tolist(), d=d.tolist(), sides=out)
(OUT / ("limits_noclip.json" if NOCLIP else "limits.json")).write_text(json.dumps(res, indent=1, default=float))
print("done")
