"""Pinrose v20: the FULL v18 bracket / closure suite (checks_v18.py) run on the v20 parts - every v20 bracket (out_v20/pinruswall_<t>)
against the v20 cover of its type (out_v20/cover_<t>.stl = v19 file for 5 types, v19 + moved window for +38/-40/+45/+50).
Differences from checks_v18.py (marked 'v20:'):
 - pinrose_v20 is imported first (v20 channel ends = common 20 mm gap, v20 clip places), OUT = REF_OUT = out_v20;
 - section 0: clips at the v20 planned places (v17 place, or moved on the steep side of the 4 types), arc snaps at the v17 grooves;
 - clip zone <-> relief >= 2.0 (CLIP_REL_MIN, the approved gap-study rule; v18 had 3.0).
Everything else is checks_v18.py unchanged. Writes out_v20/checks_suite.json; ALL_OK must be true."""
import json, os, sys, time
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v20 as P20          # v20: FIRST (imports pinrose_v18 -> PLATE_CLR 0.10 + v18 clip / snap parameters; v20 ends + clips)
import pinrose_v18 as P18
P18.OUT = P20.OUT; P18.REF_OUT = P20.OUT
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
BASE = P18.BASE
if BASE == "v17":
    import pinrose_v17 as P17
assert P15.PLATE_CLR == 0.10 and P16.snap_geom is P18.snap_geom

T0 = time.time()
OUT = P18.OUT; A = OUT / "asm"; A6 = P6.OUT / "asm"; A7 = P7.OUT / "asm"
ld = lambda p: trimesh.load(p)
TY = list(P15.TYPES)
L = {n: ld(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
C = {tn: ld(P18.REF_OUT / f"cover_{tn}.stl") for tn in TY}            # the EXISTING covers
B = {tn: ld(A / f"bracket_{tn}.stl") for tn in TY}
L6 = {n: ld(A6 / f"{n}.stl") for n in ["cover", "bracket"]}
B7 = ld(A7 / "bracket.stl")
BL = json.loads((OUT / "build_log.json").read_text())
CJ = json.loads((OUT / "chans.json").read_text())
REFC = json.loads((P18.REF_OUT / "chans.json").read_text())
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
F = {f["front_name"]: f for f in FK.values()}
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor, coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
SIDES = ("left", "right")
CN = BL["clip_numbers"]
CLIPS = {tn: {sd: P15.clip_from_json(c) for sd, c in CJ[tn]["clips"].items()} for tn in TY}
ZIN = P.RIM_Z - P.BRACKET_T
SNT = {tn: {sd: P18.snap_geom(in1, float(v["y"]))[sd] for sd, v in BL["types"][tn]["arc_snaps"].items() if v.get("y") is not None} for tn in TY}
SNZT = {tn: unary_union([s["zone"] for s in SNT[tn].values()]) for tn in TY}
CLZ = {tn: unary_union([g["zone"].buffer(0.6) for g in CLIPS[tn].values()]) for tn in TY}
BUMPS = {tn: trimesh.boolean.union([s["bump"] for s in SNT[tn].values()], engine="manifold") for tn in TY}
colp = lambda g: trimesh.boolean.union([P.prism(q, 0.0, 60.0) for q in getattr(g, "geoms", [g])], engine="manifold")
SZP = {tn: colp(SNZT[tn].buffer(0.8)) for tn in TY}                                # snap-zone column (plan zone + 0.8)
CZP = {tn: colp(CLZ[tn]) for tn in TY}                                              # clip-zone column


def need(cond, what):
    global ok
    if not cond:
        fails.append(what)
    ok &= bool(cond)


def ivol(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    return 0.0 if (r.is_empty or len(r.faces) == 0) else float(r.volume)


def inter(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    return None if (r.is_empty or len(r.faces) == 0 or r.volume < 1e-4) else r


def mind(src, dst, n=20000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    return round(float(ProximityQuery(dst).on_surface(pts)[1].min()), 3)


def hits(mesh, o, dvec):
    loc, _, _ = mesh.ray.intersects_location([o], [dvec])
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(dvec, float), 3).tolist())


def lp(g, s, w, z):
    p, n, t = g["fr"]
    return np.r_[p + t * s + n * w, z]


def u_of(q):
    """signed plan distance outward from the cover's inner wall line."""
    return (1.0 if not in1.contains(Point(q)) else -1.0) * in1.exterior.distance(Point(q))


def snap_depth(verts):
    d = [in1.exterior.distance(Point(q_)) for q_ in verts if not in1.contains(Point(q_))]
    return max(d) if d else 0.0


def split_overlap(tn, r_):
    v2 = r_.vertices[:, :2][::max(1, len(r_.vertices) // 400)]
    inc = np.array([CLZ[tn].contains(Point(q_)) for q_ in v2])
    ins = np.array([SNZT[tn].buffer(0.8).contains(Point(q_)) for q_ in v2])
    dep_c = 0.0
    for sd in SIDES:
        g = CLIPS[tn][sd]
        sel = np.array([g["zone"].buffer(0.6).contains(Point(q_)) for q_ in v2])
        if sel.any():
            dep_c = max(dep_c, float(-((v2[sel] - g["fr"][0]) @ g["fr"][1]).min()))
    return bool((inc | ins).all()), round(dep_c, 3), round(snap_depth(v2[ins]), 3), bool(inc.any()), bool(ins.any())


ENDS = {}
for tn in TY:
    ends, _, _ = P14.end_data(FK, tn)
    ENDS[tn] = {r["E"].f["front_name"]: r for r in ends.values()}

# 0. v20: the clips sit at the v20 planned places (= the window of the v20 cover), the arc snaps at the v17 grooves (covers keep them)
CJ17 = json.loads((P.HERE / "out_v17" / "chans.json").read_text())
R["v20_clip_places"] = {tn: {sd: dict(moved=c["moved"], moved_mm=c["moved_mm"], s_c=c["s_c"], sgn=c["sgn"]) for sd, c in P20.CLIPS20[tn].items()} for tn in TY}
for tn in TY:
    for sd in SIDES:
        a, b, c = CJ[tn]["clips"][sd], CJ17[tn]["clips"][sd], P20.CLIPS20[tn][sd]
        need(abs(a["s_c"] - c["s_c"]) < 1e-6 and np.allclose(a["p_in"], b["p_in"]) and a["sgn"] == c["sgn"], f"{tn} {sd} clip at the v20 place")
        need(c["moved"] == (tn in P20.MOVED_TYPES and sd in P20.STUDY_MOVE[tn]), f"{tn} {sd} clip moved only on the steep side of the 4 types")
        if not c["moved"]:
            need(abs(a["s_c"] - b["s_c"]) < 1e-6 and a["sgn"] == b["sgn"], f"{tn} {sd} unmoved clip = v17/v19 window")
        ys_ref = (CJ17[tn].get("arc_snaps", {}) or {}).get(sd, 19.25)
        need(abs(BL["types"][tn]["arc_snaps"][sd]["y"] - ys_ref) < 1e-9, f"{tn} {sd} arc snap at the existing groove")

# 1. printable bracket STLs
R["stl"] = {}
for tn in TY:
    f = f"pinruswall_{tn}.stl"; m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary, volume=round(float(m.volume), 1),
                       size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
print("stl", f"{time.time() - T0:.0f}s", flush=True)

# 2. interference (seated): the bracket without its 2 bumps never touches the cover; the bumps only press on the groove tops (preload)
R["interference"] = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    r0 = inter(cv, bk)
    e = dict(cover_x_bracket_all_mm3=0.0 if r0 is None else round(float(r0.volume), 4),
             cover_x_bracket_outside_the_arc_snap_zones_mm3=0.0 if r0 is None else round(ivol(r0, trimesh.boolean.difference([P.prism(in1.buffer(5.0), 0.0, 60.0), SZP[tn]], engine="manifold")), 4))
    need(e["cover_x_bracket_outside_the_arc_snap_zones_mm3"] < 0.001, f"{tn} cover x bracket (no contact except the arc-bump preload)")
    for n, m in OTH.items():
        e[f"bracket_x_{n}"] = round(ivol(bk, m), 3); need(e[f"bracket_x_{n}"] < 0.01, f"{tn} bracket x {n}")
    e["gap_bracket_to_straps_mm"] = min(mind(bk, L["strap"]), mind(bk, L["strap2"]))
    e["gap_bracket_to_motor_mm"] = mind(bk, motor)
    need(e["gap_bracket_to_straps_mm"] >= 0.9 and e["gap_bracket_to_motor_mm"] >= 2.0, f"{tn} bracket clear of straps/motor")
    R["interference"][tn] = e
print("interference", f"{time.time() - T0:.0f}s", flush=True)

# 3. channel ends vs the bracket (relief) - the cover side is the existing cover
CHK = {}
for tn in TY:
    e = {}
    for sd in SIDES:
        r = ENDS[tn][sd]; en = r["E"]
        ch = P14.channel_end_mesh(r)
        x = dict(channel_x_bracket_mm3=round(ivol(ch, B[tn]), 4), channel_x_cover_mm3=round(ivol(ch, C[tn]), 4),
                 channel_grown0p4_x_bracket_mm3=round(ivol(P14.channel_end_mesh(r, grow=0.4), B[tn]), 4), gap_to_bracket_mm=mind(ch, B[tn]))
        need(x["channel_x_bracket_mm3"] == 0 and x["channel_x_cover_mm3"] == 0 and x["channel_grown0p4_x_bracket_mm3"] < 0.001 and x["gap_to_bracket_mm"] >= 0.48,
             f"{tn} {sd} channel clear of the bracket")
        pe = en.P(r["a_end"] - 0.01, 0.0)
        hh = [h for h in hits(B[tn], np.r_[pe, 48.5], np.r_[en.din, 0.0]) if h > 0]
        x["relief_beyond_end_face_plate_ray_mm"] = round(hh[0] - 0.01, 3) if hh else None
        need(hh and abs(hh[0] - 0.01 - P14.REL_END) < 0.03, f"{tn} {sd} relief 0.5 past the end")
        if BASE == "v17":
            cmin = min(r["a_end"] - P17.enter_a(in1, en.P(0.0, s_), en.din) for s_ in np.linspace(-P14.CH_W / 2, P14.CH_W / 2, 69))
            x["v17_min_corner_insertion_mm"] = round(cmin, 3)
            need(cmin >= P17.INS_MIN - 1e-6, f"{tn} {sd} whole channel end >= 5 inside (v17 rule kept)")
        e[sd] = x
    CHK[tn] = e
R["channel"] = CHK
print("channel", f"{time.time() - T0:.0f}s", flush=True)

# 4. side clips: tooth in the existing window, engagement 1.4, hold, release, insertion, slot free
CL = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = {}
    for sd in SIDES:
        g = CLIPS[tn][sd]; p, n, t = g["fr"]; sc = g["s_c"]
        x = dict(BL["types"][tn]["clips"][sd])
        n3 = np.r_[n, 0.0]
        tz = {}
        for z_ in (P15.TIP_Z - 0.05, 47.0, P15.HOLD_Z - 0.05):
            sct = bk.section(plane_origin=[0, 0, z_], plane_normal=[0, 0, 1])
            pts_ = np.vstack([q_[:, :2] for q_ in sct.discrete])
            pts_ = pts_[[g["zone"].buffer(1.0).contains(Point(q_)) for q_ in pts_]]
            w_ = (pts_ - p) @ n; s_ = (pts_ - p) @ t
            out_ = w_ < -0.01
            tz[round(z_, 2)] = (round(float(-w_.min()), 3), (round(float(s_[out_].min()), 3), round(float(s_[out_].max()), 3)) if out_.any() else None)
        x["tooth_protrusion_past_inner_wall_by_z"] = {str(k): v for k, v in tz.items()}
        eng, srng = tz[round(P15.TIP_Z - 0.05, 2)]
        x["engagement_mm"] = eng
        need(abs(eng - P15.ENGAGE) < 0.05, f"{tn} {sd} engagement {P15.ENGAGE}")
        x["tooth_side_clearance_in_window_mm"] = [round(srng[0] - (sc - P15.WIN_W / 2), 3), round(sc + P15.WIN_W / 2 - srng[1], 3)]
        need(min(x["tooth_side_clearance_in_window_mm"]) >= 0.9, f"{tn} {sd} tooth centred in the window")
        x["tooth_tip_below_outer_surface_mm"] = round(P6.WALL_T - eng, 3)
        need(x["tooth_tip_below_outer_surface_mm"] >= 0.15, f"{tn} {sd} tooth stays inside the wall (>= 0.15 under the outside)")
        # seated: tooth never touches the window (bottom 0.3, top play 0.2, sides)
        x["tooth_x_cover_seated_mm3"] = round(ivol(P15.tooth_mesh(g), cv), 4)
        x["tooth_to_cover_min_gap_mm"] = mind(P15.tooth_mesh(g), cv, 6000)
        need(x["tooth_x_cover_seated_mm3"] < 0.001 and x["tooth_to_cover_min_gap_mm"] >= 0.15, f"{tn} {sd} tooth free in the window")
        # hold: pull the cover off (bracket +z): free for the 0.2 play, then the tooth catches at the window (bracket w/o arc bumps)
        hold = {}
        for dz in (0.1, P15.PLAY_Z - 0.03, P15.PLAY_Z + 0.15, 1.0):
            bb = bk.copy(); bb.apply_translation([0, 0, dz])
            r_ = inter(bb, cv)
            hold[str(round(dz, 2))] = 0.0 if r_ is None else round(ivol(r_, CZP[tn]), 3)          # overlap at the CLIPS (the arc bumps cam meanwhile)
            if r_ is not None and dz > P15.PLAY_Z:
                all_in, dc, ds, at_win, at_snap = split_overlap(tn, r_)
                hold[f"catch_at_window_{round(dz, 2)}"] = bool(all_in and at_win)
        x["pull_off_overlap_by_dz_mm3"] = hold
        need(hold["0.1"] == 0 and hold[str(round(P15.PLAY_Z - 0.03, 2))] == 0 and hold[str(round(P15.PLAY_Z + 0.15, 2))] > 0.05
             and hold.get(f"catch_at_window_{round(P15.PLAY_Z + 0.15, 2)}", False), f"{tn} {sd} tooth holds after {P15.PLAY_Z} play")
        wf = P15.PLATE_CLR + P15.CLIP_T + 0.02
        hs = [h for h in hits(bk, lp(g, sc, wf, 48.5), n3) if h > 0]
        s_mid = 0.5 * (g["s_root"] + g["s_free"]) - g["sgn"] * 2.0
        hm = [h for h in hits(bk, lp(g, s_mid, wf, 48.5), n3) if h > 0]
        x["stop_gap_behind_tooth_mm"] = round(hs[0] + 0.02, 3) if hs else None
        x["slot_gap_mid_finger_mm"] = round(hm[0] + 0.02, 3) if hm else None
        need(hs and abs(hs[0] + 0.02 - P15.STOP_G) < 0.03, f"{tn} {sd} hard stop {P15.STOP_G}")
        need(hm and abs(hm[0] + 0.02 - P15.SLOT_G) < 0.03, f"{tn} {sd} slot {P15.SLOT_G}")
        need(P15.STOP_G >= P15.ENGAGE + 0.3 and CN["tip_deflection_at_stop_mm"] < P15.SLOT_G - 0.1, f"{tn} {sd} release travel / tip free")
        tm = P15.tooth_mesh(g); tm.apply_translation(np.r_[n * P15.STOP_G, 0.0])
        rel_ = []
        for dz in (0.0, 0.5, 1.0, 2.0, 3.0, 4.0):
            cc = cv.copy(); cc.apply_translation([0, 0, -dz]); rel_.append(round(ivol(tm, cc), 4))
        x["released_tooth_x_cover_lifted_by_0_to_4mm_mm3"] = rel_
        need(max(rel_) < 0.001, f"{tn} {sd} released tooth clears the lip")
        # the tooth can be pressed from outside: window open in front of the tooth tip (ray from 3 mm outside reaches the tooth)
        hh = [h for h in hits(cv, lp(g, sc, -P6.WALL_T - 3.0, 0.5 * (P15.TIP_Z + P15.HOLD_Z) - 0.3), n3) if h > 0]
        ht = [h for h in hits(bk, lp(g, sc, -P6.WALL_T - 3.0, 0.5 * (P15.TIP_Z + P15.HOLD_Z) - 0.3), n3) if h > 0]
        x["press_from_outside_ray_first_cover_hit_mm"] = hh[0] if hh else None
        x["press_from_outside_ray_tooth_hit_mm(= 3 + 1.6 - 1.4 = 3.2)"] = ht[0] if ht else None
        need(ht and (not hh or hh[0] > ht[0]), f"{tn} {sd} tooth reachable through the window")
        p0_ = P.prism(g["plate_cut"][0].buffer(-0.03), 30.0, P.RIM_Z - 0.05)
        p2_ = P.prism(g["plate_cut"][2].intersection(g["zone"]).buffer(-0.03), 30.0, P.RIM_Z - 0.05)
        x["slot_and_end_cut_x_bracket_mm3"] = round(ivol(p0_, bk) + ivol(p2_, bk), 4)
        need(x["slot_and_end_cut_x_bracket_mm3"] < 0.01, f"{tn} {sd} slot free")
        need(x["window_to_notch_plan_mm"] >= 3.0 and x["zone_to_relief_mm"] >= P20.CLIP_REL_MIN - 0.01, f"{tn} {sd} clip clear of notch/relief")   # v20: 2.0
        need(x["zone_margin_to_inner_straight_end_mm"] >= 3.0, f"{tn} {sd} clip on the straight part")
        e[sd] = x
    ins = {}
    for dz in (0.5, 1.0, 1.5, 2.5, 3.5, 4.5, 6.0, 12.0, 20.0):
        bb = bk.copy(); bb.apply_translation([0, 0, dz])
        r_ = inter(bb, cv)
        if r_ is None:
            ins[str(dz)] = 0.0
            continue
        all_in, dc, ds, at_win, at_snap = split_overlap(tn, r_)
        ins[str(dz)] = dict(mm3=round(float(r_.volume), 3), only_at_teeth_and_arc_bumps=all_in, max_depth_past_inner_wall_teeth_mm=dc,
                            max_depth_past_inner_wall_arc_bumps_mm=ds)
        need(all_in and dc <= P15.ENGAGE + 0.05 and ds <= P18.ENG + 0.05, f"{tn} insertion dz {dz}: only the teeth / arc bumps flex")
    e["insertion_overlap_by_dz"] = ins
    need(all(v == 0.0 for k, v in ins.items() if float(k) >= 4.5), f"{tn} teeth above the rim at dz >= 4.5")
    rl = {}
    for dz in (0.3, 0.6, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        bb = B[tn].copy(); bb.apply_translation([0, 0, dz])
        # teeth pressed in: remove the 2 tooth volumes (they are held at the stop, see released_tooth)
        bb = trimesh.boolean.difference([bb] + [trimesh.Trimesh(*_tm) for _tm in [(P15.tooth_mesh(g).vertices + [0, 0, dz], P15.tooth_mesh(g).faces) for g in CLIPS[tn].values()]], engine="manifold")
        r_ = inter(bb, cv)
        if r_ is None:
            rl[str(dz)] = 0.0
            continue
        all_in, dc, ds, at_win, at_snap = split_overlap(tn, r_)
        rl[str(dz)] = dict(only_arc_bumps=bool(all_in and not at_win), arc_bump_depth_mm=ds)
        need(all_in and ds <= P18.ENG + 0.05, f"{tn} release lift dz {dz}: arc snaps only cam")
    e["release_lift_teeth_pressed_overlap"] = rl
    CL[tn] = e
    print("clips", tn, f"{time.time() - T0:.0f}s", flush=True)
m_motor = 0.10
m_cover = float(np.mean([C[t].volume for t in TY])) * 1.27e-6 + 2 * float(L["strap"].volume) * 1.27e-6
W = (m_motor + m_cover) * 9.81
F_design = 5.0 * W / 2
CL["strength"] = dict(unit_weight_N=round(W, 2), dynamic_factor=5.0, design_pull_per_clip_N=round(F_design, 2), clip=CN,
                      min_safety_factor=round(CN["hold_per_clip_N"] / F_design, 1))
need(CL["strength"]["min_safety_factor"] >= 3.0, "clip holding strength")
need(CN["strain_at_stop_pct"] <= 150 * 0.01 and CN["strain_at_engagement_pct"] <= 1.5, "clip strain <= 1.5 % (PETG; PLA limit 2 %)")
need(20 <= CN["finger_mm"]["length"] <= 25, "clip finger 20-25 mm")
R["clips"] = CL

# 5. fit: plate edge all round
FIT = {}
for tn in TY:
    s = B[tn].section(plane_origin=[0, 0, 49.5], plane_normal=[0, 0, 1])
    g_ = Polygon()
    for e_ in s.discrete:
        g_ = g_.symmetric_difference(Polygon(e_[:, :2]).buffer(0))
    gg = max(getattr(g_, "geoms", [g_]), key=lambda q_: q_.area)
    dd = [in1.exterior.distance(Point(p_)) for p_ in np.asarray(gg.exterior.coords)]
    FIT[tn] = dict(plate_edge_to_cover_wall_mm_min_median=[round(min(dd), 3), round(float(np.median(dd)), 3)])
    need(min(dd) >= P15.PLATE_CLR - 0.02 and abs(np.median(dd) - P15.PLATE_CLR) < 0.02, f"{tn} plate edge 0.10 all round")
R["fit"] = FIT

# 6. printability of the bracket (wall face down): new downward faces vs v6; only the tooth ledges (<= 1.1 over air) allowed
PR = {}
for tn, bk in B.items():
    nz = bk.face_normals[:, 2]; c_ = bk.triangles_center
    sel = (nz > np.sin(np.radians(45.5))) & (c_[:, 2] < P.RIM_Z - 0.05)
    cc = c_[sel]; ar = bk.area_faces[sel]
    d = ProximityQuery(L6["bracket"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    led = np.zeros(len(cc), bool); depth = []
    for g in CLIPS[tn].values():
        p, n, t = g["fr"]
        w_ = (cc[:, :2] - p) @ n; s_ = (cc[:, :2] - p) @ t
        m_ = (np.abs(cc[:, 2] - P15.HOLD_Z) < 0.02) & (s_ > g["tooth_s"][0] - 0.01) & (s_ < g["tooth_s"][1] + 0.01) & (w_ < P15.PLATE_CLR + 0.31)
        led |= m_
        tri = bk.triangles[sel][m_ & new]
        if len(tri):
            depth.append(float(P15.PLATE_CLR - ((tri[:, :, :2].reshape(-1, 2) - p) @ n).min()))
    other = new & ~led
    PR[f"bracket_{tn}"] = dict(tooth_ledges_mm2=round(float(ar[new & led].sum()), 2), tooth_ledge_overhang_depth_mm=[round(v, 3) for v in depth],
                               other_new_overhang_mm2=round(float(ar[other].sum()), 3), where=np.round(cc[other][:6], 2).tolist(),
                               support_needed=bool(ar[other].sum() > 0.05 or max(depth or [0]) > 1.1))
    need(not PR[f"bracket_{tn}"]["support_needed"], f"bracket {tn} printable without supports")
R["print"] = PR
print("print", f"{time.time() - T0:.0f}s", flush=True)

# 7. bracket: lock ribs, wall screws, label, sections
BB = {}
for tn, bk in B.items():
    c = CJ[tn]; e = {}
    for wy in (P.WALL_SCREW_Y[0], c["y2"]):
        need(len(hits(bk, np.array([P.AXIS_X, wy, 20.0]), [0, 0, 1])) == 0, f"{tn} wall screw hole open y{wy:g}")
        col = P.prism(Point(P.AXIS_X, wy).buffer(P14.SCREW_ACCESS_R - 0.3), 20.0, ZIN - 0.7)
        e[f"wall_screw_y{wy:g}_driver_column_x_bracket_mm3"] = round(ivol(col, bk), 3)
        need(e[f"wall_screw_y{wy:g}_driver_column_x_bracket_mm3"] < 0.01, f"{tn} wall screw access y{wy:g}")
    bc = BL["types"][tn]["bracket_label_centre"]; gb = P14.P12.text_polys(P14.LABEL[tn], bc[2], bc[:2], mirror_x=True)
    vb = ivol(bk, P.prism(gb.buffer(0.05).envelope.buffer(1.0), ZIN - P14.P12.LBL_PROUD - 0.5, ZIN - 0.02))
    e["bracket_label"] = dict(text=P14.LABEL[tn], emboss_mm3=round(vb, 2))
    need(abs(vb - gb.area * (P14.P12.LBL_PROUD - 0.02)) < 0.05 * gb.area * P14.P12.LBL_PROUD, f"{tn} bracket label")
    BB[tn] = e


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0.0, 0.0
    g = Polygon()
    for e_ in s.discrete:
        if len(e_) >= 4:
            g = g.symmetric_difference(Polygon(np.c_[e_[:, 0], e_[:, 2]]).buffer(0))
    zc = g.centroid.y; I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        I_ += g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area * (z0 + 0.025 - zc) ** 2
    return g.area, I_


ys = np.arange(25.0, 135.01, 1.0)
I7 = min(sec_props(B7, y)[1] for y in ys)
for tn, bk in B.items():
    zy = [tuple(np.round(g["zone"].bounds[1::2], 1)) for g in CLIPS[tn].values()]
    pv_ = [sec_props(bk, y) for y in ys]
    inz = np.array([any(a - 1 <= y <= b + 1 for a, b in zy) for y in ys])
    Io = min(p[1] for p, z_ in zip(pv_, inz) if not z_)
    Ic = min([p[1] for p, z_ in zip(pv_, inz) if z_] or [Io])
    BB[tn]["min_I_ratio_vs_v7_outside_clip_zones"] = round(Io / I7, 3)
    BB[tn]["min_I_ratio_vs_v7_in_clip_zones"] = round(Ic / I7, 3)
    need(BB[tn]["min_I_ratio_vs_v7_outside_clip_zones"] >= 0.999, f"{tn} bracket section >= v7 outside the clips")
    need(BB[tn]["min_I_ratio_vs_v7_in_clip_zones"] >= 0.8, f"{tn} bracket section >= 0.8 x v7 at the clips")
R["bracket"] = BB
print("bracket", f"{time.time() - T0:.0f}s", flush=True)

# 8. arc snaps in the EXISTING groove: engagement, fill, preload only on the groove top, finger free, slot, strain, clearances
AS = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = {}
    for sd, s in SNT[tn].items():
        x = dict(BL["types"][tn]["arc_snaps"][sd])
        p0, n0 = np.asarray(s["wall_pt"]), np.asarray(s["wall_n"])
        zcm = 0.5 * (P18._ZCB + P18._ZCT)
        sct = bk.section(plane_origin=[0, 0, zcm], plane_normal=[0, 0, 1])
        pts_ = np.vstack([q_[:, :2] for q_ in sct.discrete])
        pts_ = pts_[[s["zone"].buffer(1.0).contains(Point(q_)) for q_ in pts_]]
        x["bump_engagement_past_inner_wall_mm"] = round(snap_depth(pts_), 3)
        need(abs(x["bump_engagement_past_inner_wall_mm"] - P18.ENG) < 0.03, f"{tn} {sd} arc bump engagement {P18.ENG}")
        # existing groove back is at 0.6: the crest reaches it (0 radial play, no radial interference)
        hh = [h for h in hits(cv, np.r_[p0 - n0 * 2.0, 47.0], np.r_[n0, 0.0]) if h > 0]
        x["groove_back_ray_mm(= 2.6)"] = hh[:1]
        x["crest_to_groove_back_mm"] = round(hh[0] - 2.0 - x["bump_engagement_past_inner_wall_mm"], 3) if hh else None
        need(hh and abs(hh[0] - 2.0 - P16.GROOVE_DEPTH) < 0.03 and -0.03 <= x["crest_to_groove_back_mm"] <= 0.05, f"{tn} {sd} crest at the groove back")
        # bump length vs groove length along the wall
        tw = np.array([-n0[1], n0[0]])
        gv = s["groove"].vertices[:, :2]; bv = s["bump"].vertices[:, :2]
        gs = (gv - p0) @ tw; bs_ = (bv - p0) @ tw
        x["bump_ends_to_groove_ends_mm"] = [round(float(bs_.min() - gs.min()), 3), round(float(gs.max() - bs_.max()), 3)]
        need(0.05 <= min(x["bump_ends_to_groove_ends_mm"]) <= 0.15, f"{tn} {sd} bump fills the groove length")
        # seated: overlap with the cover only at the groove top (preload), <= PRELOAD; gone once the finger gives PRELOAD_U + 0.02
        r_ = inter(s["bump"], cv)
        x["seated_preload_overlap_mm3"] = 0.0 if r_ is None else round(float(r_.volume), 4)
        if r_ is not None:
            vz = r_.vertices[:, 2]; vu = np.array([u_of(q_) for q_ in r_.vertices[:, :2]])
            x["preload_overlap_z_range"] = [round(float(vz.min()), 3), round(float(vz.max()), 3)]
            x["preload_overlap_u_range"] = [round(float(vu.min()), 3), round(float(vu.max()), 3)]
            need(vz.min() >= P16.GROOVE_TOP_Z - P16.GROOVE_CH[1] - 0.1 - 0.01, f"{tn} {sd} preload only on the groove top")
        bm2 = s["bump"].copy()
        Pb, Nb = P16.wall_curve(in1, s["side"], s["ys"] - P18.BUMP_W / 2, s["ys"] + P18.BUMP_W / 2)
        bm2 = P16.sweep(Pb, Nb, [(u_ - P18.PRELOAD_U - 0.02, z_) for u_, z_ in P18.BUMP_PROFILE])
        x["bump_moved_in_by_preload_plus_0.02_x_cover_mm3"] = round(ivol(bm2, cv), 5)
        need(0.0 < x["seated_preload_overlap_mm3"] < 1.0 and x["bump_moved_in_by_preload_plus_0.02_x_cover_mm3"] < 1e-4,
             f"{tn} {sd} seated preload = {P18.PRELOAD_U:.3f} finger deflection")
        bm3 = P16.sweep(Pb, Nb, [(u_, z_ - 0.12) for u_, z_ in P18.BUMP_PROFILE])
        x["bump_lowered_0.12_x_cover_mm3(no z play: 0 means the preload holds the rim on the wall)"] = round(ivol(bm3, cv), 5)
        need(x["bump_lowered_0.12_x_cover_mm3(no z play: 0 means the preload holds the rim on the wall)"] < 1e-4, f"{tn} {sd} bump clear of the groove floor")
        # finger free
        x["slot_x_bracket_mm3"] = round(sum(ivol(P.prism(q_.buffer(-0.03), 20.0, P.RIM_Z - 0.05), bk)
                                            for q_ in getattr(s["slot"].union(s["endcut"]), "geoms", [s["slot"].union(s["endcut"])]) if q_.area > 0.05), 4)
        bel = trimesh.boolean.difference([P.prism(s["finger"].buffer(-0.03), 15.0, ZIN - 0.03), s["bump"]], engine="manifold")
        x["below_finger_x_bracket_mm3(bump excluded)"] = round(ivol(bel, bk), 4)
        need(x["slot_x_bracket_mm3"] < 0.01 and x["below_finger_x_bracket_mm3(bump excluded)"] < 0.01, f"{tn} {sd} arc finger free")
        mid_y = 0.5 * (s["y0"] + s["y1"])
        pm_, nm_ = P16.wall_curve(in1, s["side"], mid_y - 0.5, mid_y + 0.5, 3)
        pm_, nm_ = pm_[1], nm_[1]
        hg = [h for h in hits(bk, np.r_[pm_ - nm_ * (P18.PLATE_CLR + P18.FINGER_T + 0.02), 48.5], np.r_[-nm_, 0.0]) if h > 0]
        x["slot_gap_mid_finger_mm(= hard stop)"] = round(hg[0] + 0.02, 3) if hg else None
        need(hg and abs(hg[0] + 0.02 - P18.FINGER_GAP) < 0.05, f"{tn} {sd} arc finger slot {P18.FINGER_GAP}")
        hw = [h for h in hits(bk, np.r_[pm_ - nm_ * (P18.PLATE_CLR - 0.02), 48.5], np.r_[-nm_, 0.0]) if h > 0]
        x["finger_width_mid_mm"] = round(hw[1] - hw[0], 3) if len(hw) >= 2 else None
        need(len(hw) >= 2 and abs(hw[1] - hw[0] - P18.FINGER_T) < 0.05 and abs(hw[0] - 0.02) < 0.03, f"{tn} {sd} arc finger {P18.FINGER_T} wide, 0.10 off the wall")
        x["finger_volume_mm3"] = round(ivol(P.prism(s["finger"].buffer(-0.03), ZIN + 0.03, P.RIM_Z - 0.03), bk), 2)
        need(x["finger_volume_mm3"] > 0.9 * s["finger"].area * (P.BRACKET_T - 0.06) * 0.95, f"{tn} {sd} arc finger present")
        need(x["strain_full_insertion_pct"] <= 1.5 and x["strain_slot_stop_pct"] <= 1.5, f"{tn} {sd} arc finger strain <= 1.5 % (PETG)")
        need(x["bump_deflection_at_stop_mm"] >= P18.ENG + 0.15, f"{tn} {sd} hard stop lets the bump clear")
        if "zone_to_nearest_side_clip_zone_mm" in x:
            need(x["zone_to_nearest_side_clip_zone_mm"] >= 3.0 and x["zone_to_relief_mm"] >= 3.0 and x["zone_to_notch_mm"] >= 3.0
                 and x["zone_to_wire_gate_mm"] >= 3.0, f"{tn} {sd} arc snap clear of clips / notch / relief / gate")
        x["bump_and_finger_to_straps_mm"] = min(mind(s["bump"], L["strap"], 4000), mind(s["bump"], L["strap2"], 4000))
        need(x["bump_and_finger_to_straps_mm"] >= 2.0, f"{tn} {sd} arc snap clear of the straps")
        lb = BL["types"][tn]["bracket_label_centre"]
        x["bracket_label_centre_to_snap_zone_mm"] = round(Point(lb[:2]).distance(s["zone"]), 2)
        need(x["bracket_label_centre_to_snap_zone_mm"] >= 8.0, f"{tn} {sd} bracket label clear of the arc snap")
        e[sd] = x
    AS[tn] = e
    print("arc snaps", tn, f"{time.time() - T0:.0f}s", flush=True)
SNN = BL["arc_snaps"]["numbers"]
AS["numbers"] = SNN
need(SNN["PETG"]["ok"] and SNN["PLA"]["ok"], "arc finger strain (worst place): PETG <= 1.5 %, PLA <= 2 %")
R["arc_snaps"] = AS

# 9. support-free faces at the arc bump (bracket, wall face down)
OV = {}
for tn in TY:
    e = {}
    for sd, s in SNT[tn].items():
        zb = s["zone"].buffer(1.5); m = B[tn]
        cc = m.triangles_center; nz = m.face_normals[:, 2]
        sel = (nz > 1e-3) & (cc[:, 2] > 40.0) & (cc[:, 2] < P.RIM_Z - 0.05) & np.array([zb.contains(Point(c_[:2])) for c_ in cc])
        ang = np.degrees(np.arcsin(np.clip(nz[sel], 0, 1))); ar = m.area_faces[sel]
        real = ar > 1e-3
        e[sd] = dict(downward_faces_mm2=round(float(ar.sum()), 2), steepest_from_vertical_deg=round(float(ang[real].max()) if real.any() else 0.0, 2),
                     area_over_45p5_deg_mm2=round(float(ar[ang > 45.5].sum()), 4))
        need(float(ar[ang > 45.5].sum()) < 0.01, f"{tn} {sd} arc bump: no face over 45 deg")
    OV[tn] = e
R["arc_snap_overhangs"] = OV
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks_suite.json").write_text(json.dumps(R, indent=1, default=float))   # v20
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
