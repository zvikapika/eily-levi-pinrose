"""Pinrose common-gap study, final numbers for the chosen G (no print files).
Scenario A: nothing moves but the bracket reliefs (longer, same 20 wide, 0.5 past the deeper channel end); the unit sits with M
            offset from the gap middle where a side clip is in the way (steep side of +38 / -40 / +45 / +50).
Scenario B: as A, plus on the types where the deeper relief comes closer than 2.0 mm to a side clip, that clip (bracket finger +
            cover window) moves along its straight side to the nearest clear place -> all 9 types centred (offset 0).
Real-mesh checks per type / side / scenario: channel stub (17 x 17, z 33..50) against the v19 cover, motor (+flange, shaft),
coupler / crank sweeps, straps, ring (volume + min distance); plan distances relief <-> side-clip zones, arc-snap zones, wire
gate, wall-screw countersinks; whole end face >= 5.5 inside the real inner outline (69 lines), centreline insertion.
Usage: python gap_final.py [G]   -> out_gap_study/final_G<G>.json
"""
import json, sys, os
import numpy as np, trimesh
from pathlib import Path
from shapely.geometry import Point, LineString
from shapely.ops import unary_union
from trimesh.proximity import ProximityQuery
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
import pinrose_v17 as P17
import gap_solve as GS
from pinrose_v7 import side_frames

G = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
POLICY = os.environ.get("GAP_POLICY", "strict_v17")
O = P.HERE / "out_gap_study"
A17 = P17.OUT / "asm"
TY = list(P15.TYPES)
IN1, OUT1 = P17.IN1, P17.OUT1
FK = side_frames(OUT1, IN1)
CJ = json.loads((P17.OUT / "chans.json").read_text())
LA = json.loads((O / "limits.json").read_text())
LB = json.loads((O / "limits_noclip.json").read_text())
ld = lambda p: trimesh.load(p)
motor = trimesh.boolean.union([ld(A17 / f"{n}.stl") for n in ("motor", "flange", "shaft")], engine="manifold")
OTH = dict(motor=motor, coupler_sweep=ld(A17 / "coupler_sweep.stl"), crank_sweep=ld(A17 / "crank_sweep.stl"),
           strap=ld(A17 / "strap.stl"), strap2=ld(A17 / "strap2.stl"), ring=ld(A17 / "ring.stl"))
COV = {tn: ld(P.HERE / "out_v19" / f"cover_{tn}.stl") for tn in TY}
GATE = P14.gate_plan()
HW = P14.CH_W / 2
CLR = 2.0


def ivol(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    return 0.0 if (r.is_empty or len(r.faces) == 0) else float(r.volume)


def mind(src, dst, n=12000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    return round(float(ProximityQuery(dst).on_surface(pts)[1].min()), 3)


def snap_zones(tn):
    return {sd: P16.snap_geom(IN1, float(v))[sd]["zone"] for sd, v in CJ[tn]["arc_snaps"].items() if v is not None}


def relocate_clip(tn, side_name, rels, notch_all):
    """nearest clear place for the clip on this side: zone >= 2.0 from both reliefs, on the inner straight side (1.0 margin),
    >= 3.0 from arc-snap zones and the wire gate, window >= 2.0 from the notches; both root directions tried."""
    c = CJ[tn]["clips"][side_name]
    f = next(ff for ff in FK.values() if ff["front_name"] == side_name)
    IS = P14.inner_straight(IN1)
    key = next(k for k, ff in FK.items() if ff["front_name"] == side_name)
    si = sorted(float(np.dot(np.asarray(p_) - f["p_in"], f["t"])) for p_ in IS[key])
    sz = unary_union(list(snap_zones(tn).values()))
    best = None
    for s_c in np.arange(si[0], si[1] + 0.01, 0.25):
        for sgn in (1, -1):
            g = P15.clip_geom(f, float(s_c), sgn)
            zs = sorted([g["s_root"], g["s_end"]])
            if zs[0] < si[0] + 1.0 or zs[1] > si[1] - 1.0:
                continue
            if min(g["zone"].distance(r) for r in rels) < CLR or g["zone"].distance(sz) < 3.0 or g["zone"].distance(GATE) < 3.0:
                continue
            if g["window"].distance(notch_all) < 2.0:
                continue
            dd = abs(s_c - c["s_c"])
            if best is None or dd < best[0]:
                best = (dd, float(s_c), sgn, g)
    if best is None:
        return None
    dd, s_c, sgn, g = best
    return dict(s_c_old=round(c["s_c"], 2), s_c_new=round(s_c, 2), moved_mm=round(dd, 2), root_dir=sgn,
                window_centre_y_old=round(float((np.asarray(f["p_in"]) + np.asarray(f["t"]) * c["s_c"])[1]), 2),
                window_centre_y_new=round(float((np.asarray(f["p_in"]) + np.asarray(f["t"]) * s_c)[1]), 2),
                zone_to_reliefs=round(min(g["zone"].distance(r) for r in rels), 2), geom=g)


def end_checks(tn, r, a_end, cz, sz):
    rr = dict(r); rr["a_end"] = a_end
    e = r["E"]
    ch = P14.channel_end_mesh(rr)
    rel = P14.relief_plan(rr)
    x = dict(a_end=round(a_end, 3), centreline_insertion=round(a_end - r["a_in_c"], 3))
    segs_ok, cmin = True, 1e9
    for s_ in np.linspace(-HW, HW, 69):
        p_end = e.P(a_end, s_); p_back = e.P(a_end - P17.INS_MIN, s_)
        segs_ok &= bool(IN1.buffer(1e-6).contains(LineString([p_back, p_end])))
        cmin = min(cmin, a_end - P17.enter_a(IN1, e.P(0.0, s_), e.din))
    x.update(min_corner_insertion=round(cmin, 3), end_face_back_5mm_inside=segs_ok)
    x["x_cover_mm3"] = round(ivol(ch, COV[tn]), 4)
    x["gap_to_cover"] = mind(ch, COV[tn])
    for k, m in OTH.items():
        x[f"x_{k}_mm3"] = round(ivol(ch, m), 4)
    x["gap3d"] = {k: mind(ch, m) for k, m in OTH.items()}
    x["relief_to_side_clip_zones"] = round(min(rel.distance(z) for z in cz), 3)
    x["relief_to_arc_snap_zones"] = round(min(rel.distance(z) for z in sz), 3)
    x["relief_to_wire_gate"] = round(rel.distance(GATE), 3)
    x["relief_to_wall_screw1_csk"] = round(Point(P.AXIS_X, P.WALL_SCREW_Y[0]).buffer(P.WALL_SCREW_CSK_D / 2).distance(rel), 3)
    x["relief_to_wall_screw2_csk_y95"] = round(Point(P.AXIS_X, P.WALL_SCREW_Y[1]).buffer(P.WALL_SCREW_CSK_D / 2).distance(rel), 3)
    gd = x["gap3d"]
    x["min_clearance_to_internals"] = round(min([gd["motor"], gd["coupler_sweep"], gd["crank_sweep"], gd["strap"], gd["strap2"], gd["ring"],
                                                 x["relief_to_side_clip_zones"], x["relief_to_arc_snap_zones"], x["relief_to_wire_gate"]]), 3)
    x["ok"] = bool(segs_ok and cmin >= P17.INS_MIN + P17.INS_CLR - 0.02 and x["x_cover_mm3"] == 0 and x["gap_to_cover"] >= 0.45
                   and all(x[f"x_{k}_mm3"] == 0 for k in OTH) and x["min_clearance_to_internals"] >= CLR - 0.01
                   and x["relief_to_wall_screw1_csk"] >= CLR)
    return x, rel


res = dict(G=G, policy=POLICY, rule=("v17: centreline >= 10 and whole end face >= 5.5 inside the real inner outline" if POLICY == "strict_v17"
                                     else "relaxed: whole end face >= 5.5 inside the real inner outline" + (" (t0, +12, -14 only)" if POLICY == "relax_t0_p12_m14" else "")),
           types={})
SA, SB = GS.solve(LA, POLICY, G), GS.solve(LB, POLICY, G)
for tn in TY:
    ends, q, d = P17.end_data_v17(FK, tn)
    byname = {r["E"].f["front_name"]: r for r in ends.values()}
    T = dict(tau=P15.TYPES[tn], label=P15.LABEL[tn])
    for scen, S in (("A", SA), ("B", SB)):
        st = S[tn]
        if not st["ok"]:
            T[scen] = dict(ok=False, reason="no offset fits", g_range=[st["lo"], st["hi"]]); continue
        g = st["g"]
        sc = dict(g=g, M_offset_from_gap_middle_mm=round(abs(g), 2),
                  M_offset_direction=("none" if abs(g) < 0.005 else "M is to the RIGHT of the gap middle (seen from the room)" if g > 0
                                      else "M is to the LEFT of the gap middle (seen from the room)"), sides={})
        rels = {}
        for sd in ("left", "right"):
            rels[sd] = P14.relief_plan(dict(byname[sd], a_end=st[sd]["a_end"]))
        cz = {sd: P15.clip_from_json(c)["zone"] for sd, c in CJ[tn]["clips"].items()}
        moved = {}
        if scen == "B":
            notch_all = unary_union([r["E"].notch_plan() for r in ends.values()])
            for sd in cz:
                if min(cz[sd].distance(rr) for rr in rels.values()) < CLR:
                    m = relocate_clip(tn, sd, list(rels.values()), notch_all)
                    moved[sd] = m
                    if m:
                        cz[sd] = m["geom"]["zone"]
        sz = list(snap_zones(tn).values())
        for sd in ("left", "right"):
            x, _ = end_checks(tn, byname[sd], st[sd]["a_end"], list(cz.values()), sz)
            x.update(dist_from_M=st[sd]["dist_from_M"], deeper_than_v17=st[sd]["deeper_than_v17"],
                     relief_longer_than_v19_by=st[sd]["deeper_than_v17"], incidence_deg=round(byname[sd]["E"].inc, 2))
            sc["sides"][sd] = x
        sc["clips_moved"] = {sd: (None if m is None else {k: v for k, v in m.items() if k != "geom"}) for sd, m in moved.items()}
        sc["bracket_plate_between_reliefs_mm"] = round(G - 2 * P14.REL_END, 2)
        sc["ok"] = bool(all(s["ok"] for s in sc["sides"].values()) and all(m is not None for m in moved.values()))
        T[scen] = sc
        print(tn, scen, "g", g, {sd: (s["centreline_insertion"], s["min_corner_insertion"], s["min_clearance_to_internals"], s["ok"]) for sd, s in sc["sides"].items()},
              "moved", {k: (v and v["moved_mm"]) for k, v in moved.items()}, flush=True)
    res["types"][tn] = T
res["ALL_OK_A"] = all(t["A"]["ok"] for t in res["types"].values())
res["ALL_OK_B"] = all(t["B"]["ok"] for t in res["types"].values())
(O / f"final_G{G:g}_{POLICY}.json").write_text(json.dumps(res, indent=1, default=float))
print("ALL_OK_A", res["ALL_OK_A"], "ALL_OK_B", res["ALL_OK_B"])
