"""Checks for Pinrose v17 (= v16 + types +45 / +50 + the 5 mm whole-channel-end insertion rule in all 9 types).
= checks_v16 with: arc snaps per type and side (p50 right moved), notch face rays on the REAL outline crossings (notch may run onto
the arc), round-end comparison excluding that type's notch, and section 11 = the 5 mm rule + clearances to the internals.
Writes out_v17/checks.json; ALL_OK must be true."""
import json, sys, time
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, MultiPoint, LineString, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v10 as P10
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
import pinrose_v17 as P17

T0 = time.time()
OUT = P17.OUT; A = OUT / "asm"; A6 = P6.OUT / "asm"; A7 = P7.OUT / "asm"; A14 = P14.OUT
ld = lambda p: trimesh.load(p)
TY = list(P15.TYPES)
assert len(TY) == 9 and "p45" in TY and "p50" in TY
import os
if os.environ.get("V17_TY"):                 # debugging only: a subset of types (the delivered checks.json is always all 9)
    TY = os.environ["V17_TY"].split()
L = {n: ld(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep", "cover_base_v6_nosnap"]}
C = {tn: ld(A / f"cover_{tn}.stl") for tn in TY}
B = {tn: ld(A / f"bracket_{tn}.stl") for tn in TY}
L6 = {n: ld(A6 / f"{n}.stl") for n in ["cover", "bracket"]}
B7 = ld(A7 / "bracket.stl")
BL = json.loads((OUT / "build_log.json").read_text())
CJ = json.loads((OUT / "chans.json").read_text())
CJ14 = json.loads((A14 / "chans.json").read_text())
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
SNY = BL["arc_snaps"]["y"]
SNT = {tn: {sd: P16.snap_geom(in1, float(v["y"]))[sd] for sd, v in BL["types"][tn]["arc_snaps"].items() if v["y"] is not None} for tn in TY}
SNZT = {tn: unary_union([s["zone"] for s in SNT[tn].values()]) for tn in TY}
CLZ = {tn: unary_union([g["zone"].buffer(0.6) for g in CLIPS[tn].values()]) for tn in TY}


def snap_depth(verts):
    """max distance OUTSIDE the cover's inner wall line of points (plan) - = how far into the wall."""
    d = [in1.exterior.distance(Point(q_)) for q_ in verts if not in1.contains(Point(q_))]
    return max(d) if d else 0.0


def split_overlap(tn, r_):
    """overlap vertices -> (all in clip or snap zones, clip depth max past the wall along n, snap depth max, any at the windows)"""
    v2 = r_.vertices[:, :2][::max(1, len(r_.vertices) // 400)]
    inc = np.array([CLZ[tn].contains(Point(q_)) for q_ in v2])
    ins = np.array([SNZT[tn].buffer(0.6).contains(Point(q_)) for q_ in v2])
    dep_c = 0.0
    for sd in SIDES:
        g = CLIPS[tn][sd]
        sel = np.array([g["zone"].buffer(0.6).contains(Point(q_)) for q_ in v2])
        if sel.any():
            dep_c = max(dep_c, float(-((v2[sel] - g["fr"][0]) @ g["fr"][1]).min()))
    return bool((inc | ins).all()), round(dep_c, 3), round(snap_depth(v2[ins]), 3), bool(inc.any()), bool(ins.any())


def need(cond, what):
    global ok
    if not cond:
        fails.append(what)
    ok &= bool(cond)


def ivol(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    if r.is_empty or len(r.faces) == 0:
        return 0.0
    return float(r.volume)


def inter(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    return None if (r.is_empty or len(r.faces) == 0 or r.volume < 1e-4) else r


def symd(a, b):
    return float(trimesh.boolean.difference([a, b], engine="manifold").volume + trimesh.boolean.difference([b, a], engine="manifold").volume)


def mind(src, dst, n=20000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    d = ProximityQuery(dst).on_surface(pts)[1]
    return round(float(d.min()), 3)


def hits(mesh, o, dvec):
    loc, _, _ = mesh.ray.intersects_location([o], [dvec])
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(dvec, float), 3).tolist())


def box(x0, y0, z0, x1, y1, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b


def lp(g, s, w, z):
    p, n, t = g["fr"]
    return np.r_[p + t * s + n * w, z]


ENDS = {}
for tn in TY:
    ends, _, _ = P14.end_data(FK, tn)
    ENDS[tn] = {r["E"].f["front_name"]: r for r in ends.values()}

# 1. printable STLs
R["stl"] = {}
for f in [f"cover_{t}.stl" for t in TY] + [f"pinruswall_{t}.stl" for t in TY] + ["motor_strap_v17.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2),
                       fits_UM2plus_223x223x205=bool(sorted(m.extents)[-1] < 205))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
print("stl", f"{time.time() - T0:.0f}s", flush=True)

# 2. no screws left
NS = {}
NS["screw_files_in_out_v17"] = sorted(p.name for p in OUT.rglob("*screw*"))
NS["screw_entries_in_chans_json"] = [tn for tn in TY if "screws" in CJ[tn]]
need(not NS["screw_files_in_out_v17"] and not NS["screw_entries_in_chans_json"], "no screw files / entries")
for tn in TY:
    e = {}
    if tn not in CJ14:                       # v17 new types never had v14 closure screws
        NS[tn] = dict(note="new in v17: never had the v14 closure screws")
        continue
    for nm, s in CJ14[tn]["screws"].items():
        p, n = np.asarray(s["p"]), np.asarray(s["n"])
        o = np.r_[p - n * (P6.WALL_T + 3.0), P14.SCR_Z]
        h = [x for x in hits(C[tn], o, np.r_[n, 0.0]) if x > 0]
        e[f"v14_{nm}_screw_axis_cover_hits"] = h[:2]
        # the v14 hole is gone: the axis ray meets the closed wall (outer face at 3.0, inner face at 3.0 + 1.6) and no pad
        need(len(h) >= 2 and abs(h[0] - 3.0) < 0.1 and abs(h[1] - 3.0 - P6.WALL_T) < 0.1, f"{tn} v14 {nm} screw hole closed")
        blk = P.prism(P14.block_plan(P14.lframe(p, n), in1).buffer(-0.5), P14.BLK_Z0 + 0.5, ZIN - 0.5)
        e[f"v14_{nm}_block_volume_left_mm3"] = round(ivol(blk, B[tn]), 3)
        if nm == "round_end":       # (the tip block's place can now hold a kept rib piece or a clip finger: reported only)
            need(e[f"v14_{nm}_block_volume_left_mm3"] < 0.01, f"{tn} v14 round-end screw block gone")
    NS[tn] = e
R["no_screws"] = NS

# 3. interference (cover + ITS bracket; the tooth sits in the window with play)
R["interference"] = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = dict(cover_x_own_bracket=round(ivol(cv, bk), 4))
    need(e["cover_x_own_bracket"] < 0.01, f"{tn} cover x bracket (seated: no contact)")
    for n, m in OTH.items():
        e[f"cover_x_{n}"] = round(ivol(cv, m), 3); need(e[f"cover_x_{n}"] < 0.01, f"{tn} cover x {n}")
        e[f"bracket_x_{n}"] = round(ivol(bk, m), 3); need(e[f"bracket_x_{n}"] < 0.01, f"{tn} bracket x {n}")
    e["gap_bracket_to_straps_mm"] = min(mind(bk, L["strap"]), mind(bk, L["strap2"]))
    e["gap_bracket_to_motor_mm"] = mind(bk, motor)
    need(e["gap_bracket_to_straps_mm"] >= 0.9 and e["gap_bracket_to_motor_mm"] >= 2.0, f"{tn} bracket clear of straps/motor")
    R["interference"][tn] = e
print("interference", f"{time.time() - T0:.0f}s", flush=True)

# 4. channel ends (v14 logic unchanged)
CHK = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = dict(end_gap_between_the_two_ends_mm=BL["types"][tn]["channel_end_gap_mm"],
             left_right_channel_line_offset_mm=BL["types"][tn]["left_right_channel_line_offset_mm"])
    need(abs(e["left_right_channel_line_offset_mm"]) < 0.01, f"{tn} left/right channels collinear")
    for sd in SIDES:
        r = ENDS[tn][sd]; en = r["E"]
        ch = P14.channel_end_mesh(r)
        x = dict(BL["types"][tn]["sides"][sd])
        Mq = np.asarray(BL["types"][tn]["unit_centre_M"]); dd = np.asarray(CJ[tn]["d"]); nn_ = np.array([-dd[1], dd[0]])
        x["notch_centre_distance_from_line_through_M_mm"] = round(float(np.dot(en.c0 - Mq, nn_)), 4)
        need(abs(x["notch_centre_distance_from_line_through_M_mm"]) < 0.01, f"{tn} {sd} notch on the line through M")
        x["channel_x_cover_mm3"] = round(ivol(ch, cv), 4)
        x["channel_x_bracket_mm3"] = round(ivol(ch, bk), 4)
        x["channel_x_others_mm3"] = round(sum(ivol(ch, m) for m in OTH.values()), 4)
        g = P14.channel_end_mesh(r, grow=0.4)
        x["channel_grown0p4_x_cover_mm3"] = round(ivol(g, cv), 4)
        x["channel_grown0p4_x_bracket_mm3"] = round(ivol(g, bk), 4)
        x["gap_to_cover_mm"] = mind(ch, cv); x["gap_to_bracket_mm"] = mind(ch, bk)
        x["gap_to_motor_mm"] = mind(ch, motor)
        x["gap_to_straps_mm"] = min(mind(ch, L["strap"]), mind(ch, L["strap2"]))
        need(x["channel_x_cover_mm3"] == 0 and x["channel_x_bracket_mm3"] == 0 and x["channel_x_others_mm3"] == 0, f"{tn} {sd} channel x parts")
        need(x["channel_grown0p4_x_cover_mm3"] < 0.001 and x["channel_grown0p4_x_bracket_mm3"] < 0.001, f"{tn} {sd} channel play")
        need(x["gap_to_cover_mm"] >= 0.48 and x["gap_to_bracket_mm"] >= 0.48, f"{tn} {sd} channel gaps")
        need(x["insertion_centreline_past_inner_face_mm"] >= P14.CH_IN - 1e-6, f"{tn} {sd} 10 mm inside on the centreline")
        # v17 rule, independent of the build: the whole end face >= 5.0 inside the REAL inner outline along the channel axis:
        # for 69 lines across the 17 mm, the segment [end - 5.0, end] lies inside the inner outline polygon
        segs_ok, cmin = True, 1e9
        for s_ in np.linspace(-P14.CH_W / 2, P14.CH_W / 2, 69):
            p_end = en.P(r["a_end"], s_)
            p_back = en.P(r["a_end"] - P17.INS_MIN, s_)
            segs_ok &= bool(in1.buffer(1e-6).contains(LineString([p_back, p_end])))
            cmin = min(cmin, r["a_end"] - P17.enter_a(in1, en.P(0.0, s_), en.din))
        x["v17_min_corner_insertion_real_inner_outline_mm"] = round(cmin, 3)
        x["v17_end_face_back_5mm_segments_all_inside_inner_outline"] = segs_ok
        need(segs_ok and cmin >= P17.INS_MIN - 1e-6, f"{tn} {sd} WHOLE channel end >= 5.0 inside")
        hn = P14.CH_W / 2 + P14.NOTCH_CLR
        rays = []
        for sg in (1, -1):
            ao, ai = P17.leave_wall_a(out1, in1, en.P(0.0, sg * hn), en.din)      # real outline crossings of the notch face line
            for a in (ao + 0.05 * (ai - ao), (ao + ai) / 2, ai - 0.05 * (ai - ao)):
                for zz in (36.0, 48.0):
                    o = np.r_[en.P(a, 0.0), zz]
                    hh = [h for h in hits(cv, o, np.r_[en.e * sg, 0.0]) if h > 0]
                    rays.append(round(hh[0], 3) if hh else None)
        o = np.r_[en.P(P17.enter_a(in1, en.c0, en.din) - 0.8, 0.0), 49.0]
        nb = round(49.0 - [h for h in hits(cv, o, [0, 0, -1]) if h > 0][0], 3)
        x.update(notch_half_width_rays_mm=rays, notch_bottom_z=nb)
        need(all(v is not None and abs(v - hn) < 0.02 for v in rays), f"{tn} {sd} notch faces")
        need(abs(nb - (P.RIM_Z - P14.NOTCH_D)) < 0.02, f"{tn} {sd} notch depth")
        pe = en.P(r["a_end"] - 0.01, 0.0)
        hh = [h for h in hits(bk, np.r_[pe, 48.5], np.r_[en.din, 0.0]) if h > 0]
        x["relief_beyond_end_face_plate_ray_mm"] = round(hh[0] - 0.01, 3) if hh else None
        need(hh and abs(hh[0] - 0.01 - P14.REL_END) < 0.03, f"{tn} {sd} relief 0.5 past the end")
        e[sd] = x
    CHK[tn] = e
    print("channel", tn, f"{time.time() - T0:.0f}s", flush=True)
R["channel"] = CHK

# 5. unchanged vs v6/v14 away from the notches + windows; round end empty; motor housing unchanged
O5 = {}
pts, _ = trimesh.sample.sample_surface_even(L6["cover"], 80000, seed=1)
near = np.array([out1.exterior.distance(Point(p[:2])) < 0.05 for p in pts])
po = pts[near]
for tn, cv in C.items():
    nz = unary_union([r["E"].notch_plan() for r in ENDS[tn].values()]).buffer(0.5)
    wz = unary_union([g["window"] for g in CLIPS[tn].values()]).buffer(0.5)
    away = np.array([not ((nz.contains(Point(p[:2])) and p[2] > P.RIM_Z - P14.NOTCH_D - 0.5) or
                          (wz.contains(Point(p[:2])) and P15.WIN_BOT_Z - 0.5 < p[2] < P15.WIN_TOP_Z + 0.5)) for p in po])
    d = ProximityQuery(cv).on_surface(po[away])[1]
    O5[f"{tn}_outer_face_max_change_vs_v6_mm(notches + 2 windows excluded)"] = round(float(d.max()), 4)
    need(d.max() < 0.01, f"{tn} outer face")
zone = box(-143, -20.0, 0, 57, 40, 80)              # round end (the v6 snaps sat at y 19.25, the v14 screw pad at y -15..-12)
cut = lambda m, ex=None: trimesh.boolean.intersection([m, zone if ex is None else trimesh.boolean.difference([zone, ex], engine="manifold")], engine="manifold")
cb = cut(L["cover_base_v6_nosnap"])
for tn in TY:
    # round end = plain v6 shell minus exactly that type's 2 inner grooves (+ its notch where a notch runs onto the arc: excluded here,
    # checked by the notch rays in section 4)
    grooves = trimesh.boolean.union([s["groove"] for s in SNT[tn].values()], engine="manifold")
    nz = unary_union([r["E"].notch_plan() for r in ENDS[tn].values()]).buffer(0.5)
    in_zone = nz.intersects(sbox(-143, -20.0, 57, 40))
    nzm = trimesh.boolean.union([P.prism(g_, P.RIM_Z - P14.NOTCH_D - 0.5, P.RIM_Z + 2.0) for g_ in getattr(nz, "geoms", [nz])], engine="manifold") if in_zone else None
    O5[f"{tn}_arc_snap_grooves_volume_cut_from_the_wall_mm3"] = round(float(trimesh.boolean.intersection([grooves, cb], engine="manifold").volume), 3)
    O5[f"{tn}_notch_reaches_the_round_end_zone_y_lt_40"] = bool(in_zone)
    cbt = cut(L["cover_base_v6_nosnap"], nzm)
    ref = trimesh.boolean.difference([cbt, grooves], engine="manifold")
    O5[f"{tn}_cover_round_end_symdiff_vs_v6_shell_minus_grooves_mm3"] = round(symd(cut(C[tn], nzm), ref), 4)
    need(O5[f"{tn}_cover_round_end_symdiff_vs_v6_shell_minus_grooves_mm3"] < 0.01, f"{tn} round end = v6 shell + 2 inner grooves only")
for tn, cv in C.items():
    lc = BL["types"][tn]["cover_label_centre"]
    low = trimesh.boolean.difference([box(-143, -40, 0, 57, 160, 26), box(lc[0] - 16, lc[1] - 7, 2.5, lc[0] + 16, lc[1] + 7, 4.0)], engine="manifold")
    O5[f"{tn}_below_z26_symdiff_vs_v6_mm3(label zone excluded)"] = round(symd(trimesh.boolean.intersection([cv, low], engine="manifold"),
                                                                             trimesh.boolean.intersection([L6["cover"], low], engine="manifold")), 4)
    need(O5[f"{tn}_below_z26_symdiff_vs_v6_mm3(label zone excluded)"] < 0.01, f"{tn} motor housing unchanged")
R["unchanged"] = O5
print("unchanged", f"{time.time() - T0:.0f}s", flush=True)

# 6. clips: window open + bounded, tooth aligned in it, engagement, hold, release, insertion, slot free, clear of notches
CL = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = {}
    for sd in SIDES:
        g = CLIPS[tn][sd]; p, n, t = g["fr"]; sc = g["s_c"]
        x = dict(BL["types"][tn]["clips"][sd])
        n3 = np.r_[n, 0.0]
        # (a) window open through the wall (rays from 3 mm outside, inward)
        zs_in = np.linspace(P15.WIN_BOT_Z + 0.2, P15.WIN_TOP_Z - 0.2, 4)
        ss_in = np.linspace(sc - P15.WIN_W / 2 + 0.2, sc + P15.WIN_W / 2 - 0.2, 5)
        first = []
        for s_ in ss_in:
            for z_ in zs_in:
                hh = [h for h in hits(cv, lp(g, s_, -P6.WALL_T - 3.0, z_), n3) if h > 0]
                first.append(hh[0] if hh else 999.0)
        x["window_open_min_first_cover_hit_mm(> 3 + 1.6 + 1)"] = round(min(first), 3)
        need(min(first) > 3.0 + P6.WALL_T + 1.0, f"{tn} {sd} window open")
        # (b) window bounded: the wall is there just outside the window outline (sides, lip above, sill below)
        bnd = []
        for s_, z_ in ((sc - P15.WIN_W / 2 - 0.3, 47.0), (sc + P15.WIN_W / 2 + 0.3, 47.0), (sc, P15.WIN_TOP_Z + 0.3), (sc, P15.WIN_BOT_Z - 0.3)):
            hh = [h for h in hits(cv, lp(g, s_, -P6.WALL_T - 3.0, z_), n3) if h > 0]
            bnd.append(round(hh[0], 3) if hh else None)
        x["window_outline_rays_first_hit_mm(= 3.0)"] = bnd
        need(all(v is not None and abs(v - 3.0) < 0.05 for v in bnd), f"{tn} {sd} window size")
        x["window_mm"] = [P15.WIN_W, round(P15.WIN_TOP_Z - P15.WIN_BOT_Z, 2)]
        x["lip_to_rim_mm"] = round(P.RIM_Z - P15.WIN_TOP_Z, 2)
        # (c) tooth seen through the window: bracket section at z 47.6 (ramp), points beyond the inner wall face
        tz = {}
        for z_ in (P15.TIP_Z - 0.05, 47.0, P15.HOLD_Z - 0.05):
            sct = bk.section(plane_origin=[0, 0, z_], plane_normal=[0, 0, 1])
            pts_ = np.vstack([q_[:, :2] for q_ in sct.discrete])
            pts_ = pts_[[g["zone"].buffer(1.0).contains(Point(q_)) for q_ in pts_]]
            w_ = (pts_ - p) @ n; s_ = (pts_ - p) @ t
            out_ = w_ < -0.01
            tz[round(z_, 2)] = (round(float(-w_.min()), 3), (round(float(s_[out_].min()), 3), round(float(s_[out_].max()), 3)) if out_.any() else None)
        x["tooth_protrusion_past_inner_wall_by_z(z: (mm, s range))"] = {str(k): v for k, v in tz.items()}
        eng, srng = tz[round(P15.TIP_Z - 0.05, 2)]
        x["engagement_mm"] = eng
        need(abs(eng - P15.ENGAGE) < 0.05, f"{tn} {sd} engagement {P15.ENGAGE}")
        x["tooth_centre_minus_window_centre_s_mm"] = round(0.5 * (srng[0] + srng[1]) - sc, 3)
        x["tooth_side_clearance_in_window_mm"] = [round(srng[0] - (sc - P15.WIN_W / 2), 3), round(sc + P15.WIN_W / 2 - srng[1], 3)]
        need(abs(x["tooth_centre_minus_window_centre_s_mm"]) < 0.05 and min(x["tooth_side_clearance_in_window_mm"]) >= 0.9, f"{tn} {sd} tooth centred in window")
        # tooth tip stays inside the wall (does not stick out of the cover)
        x["tooth_tip_below_outer_surface_mm"] = round(P6.WALL_T - eng, 3)
        need(x["tooth_tip_below_outer_surface_mm"] >= 0.3, f"{tn} {sd} tooth inside the wall")
        # (d) hold: pull the cover off the wall (cover -z = bracket +z relative): free for the play, then the tooth catches
        hold = {}
        for dz in (0.1, P15.PLAY_Z - 0.03, P15.PLAY_Z + 0.15, 1.0):
            bb = bk.copy(); bb.apply_translation([0, 0, dz])
            r_ = inter(bb, cv)
            hold[str(round(dz, 2))] = 0.0 if r_ is None else round(float(r_.volume), 3)
            if r_ is not None and dz > P15.PLAY_Z:
                all_in, dc, ds, at_win, at_snap = split_overlap(tn, r_)
                hold[f"catch_at_window_{round(dz, 2)}"] = bool(all_in and at_win)
                hold[f"arc_snap_ramp_contact_{round(dz, 2)}"] = dict(touching=at_snap, depth_into_wall_mm=ds)
        x["pull_off_overlap_by_dz_mm3"] = hold
        need(hold["0.1"] == 0 and hold[str(round(P15.PLAY_Z - 0.03, 2))] == 0 and hold[str(round(P15.PLAY_Z + 0.15, 2))] > 0.05
             and hold.get(f"catch_at_window_{round(P15.PLAY_Z + 0.15, 2)}", False), f"{tn} {sd} tooth holds after {P15.PLAY_Z} play")
        # (e) release: slot behind the finger, stop land behind the tooth, tooth clears the lip when pressed to the stop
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
        # (f) slot + end cut + stop room free of bracket material over the whole height (the finger can move)
        p0 = P.prism(g["plate_cut"][0].buffer(-0.03), 30.0, P.RIM_Z - 0.05)
        p2 = P.prism(g["plate_cut"][2].intersection(g["zone"]).buffer(-0.03), 30.0, P.RIM_Z - 0.05)
        x["slot_and_end_cut_x_bracket_mm3"] = round(ivol(p0, bk) + ivol(p2, bk), 4)
        need(x["slot_and_end_cut_x_bracket_mm3"] < 0.01, f"{tn} {sd} slot free")
        # (g) clear of the notches / reliefs and on the straight part
        need(x["window_to_notch_plan_mm"] >= 3.0 and x["zone_to_relief_mm"] >= P14.RIB_GAP - 0.01, f"{tn} {sd} clip clear of notch/relief")
        need(x["zone_margin_to_inner_straight_end_mm"] >= 3.0, f"{tn} {sd} clip on the straight part")
        e[sd] = x
    # (h) insertion: overlap only at the two teeth and the two arc-snap bumps, never deeper than their engagement (the fingers flex)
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
        need(all_in and dc <= P15.ENGAGE + 0.05 and ds <= P16.BUMP_P + 0.05, f"{tn} insertion dz {dz}: only the teeth / arc bumps flex")
    e["insertion_overlap_by_dz"] = ins
    need(all(v == 0.0 for k, v in ins.items() if float(k) >= 4.5), f"{tn} teeth above the rim at dz >= 4.5")
    # (i) release: both teeth pressed in (they leave the windows), lift the cover: the arc snaps only cam (ramp), never block
    rl = {}
    for dz in (0.3, 0.6, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5):
        bb = bk.copy(); bb.apply_translation([0, 0, dz])
        r_ = inter(bb, cv)
        if r_ is None:
            rl[str(dz)] = 0.0
            continue
        all_in, dc, ds, at_win, at_snap = split_overlap(tn, r_)
        rl[str(dz)] = dict(outside_teeth_only_arc_bumps=all_in, arc_bump_depth_mm=ds)
        need(all_in and ds <= P16.BUMP_P + 0.05, f"{tn} release lift dz {dz}: arc snaps only cam")
    e["release_lift_teeth_pressed_overlap"] = rl
    e["release_note"] = ("teeth pressed to the stop clear the lip (released_tooth check); everything else that touches while the cover is lifted "
                         "is the arc-snap bumps on their 32 deg release ramps, <= the 0.5 engagement -> the fingers flex, nothing blocks")
    CL[tn] = e
    print("clips", tn, f"{time.time() - T0:.0f}s", flush=True)
# strength: everything that keeps the cover on goes through the 2 clips
m_motor = 0.10
m_cover = float(np.mean([C[t].volume for t in TY])) * 1.27e-6 + 2 * float(L["strap"].volume) * 1.27e-6
W = (m_motor + m_cover) * 9.81
k_dyn = 5.0
F_design = k_dyn * W / 2
CL["strength"] = dict(material="PETG (1.27 g/cm3)", assumed_motor_kg=m_motor, cover_and_straps_kg=round(m_cover, 3), unit_weight_N=round(W, 2),
                      dynamic_factor=k_dyn, design_pull_per_clip_N=round(F_design, 2), clip=CN,
                      min_safety_factor=round(CN["hold_per_clip_N"] / F_design, 1),
                      note=("worst case = unit hanging from the clips (ceiling / cover facing down), x5 for motor vibration and knocks; the "
                            "holding face is 90 deg so the pull does not push the tooth in; the weakest link is the 1.5 mm lip above the window "
                            "(bending, fixed-fixed over 8 mm). Motor torque and sideways loads go into the plate edge, ribs and notches, not the clips."))
need(CL["strength"]["min_safety_factor"] >= 3.0, "clip holding strength")
need(CN["strain_at_stop_pct"] <= 100 * P15.EPS_MAX and CN["strain_at_engagement_pct"] <= 100 * P15.EPS_MAX, "clip strain <= 1.5 %")
need(CN["finger_mm"]["length"] >= 20 and CN["finger_mm"]["length"] <= 25, "finger 20-25 mm")
R["clips"] = CL
print("clips", f"{time.time() - T0:.0f}s", flush=True)

# 7. fit: plate edge all round, lock ribs, finger edge
FIT = {}
for tn in TY:
    s = B[tn].section(plane_origin=[0, 0, 49.5], plane_normal=[0, 0, 1])     # above the teeth (hold face 48.3) and the arc bumps (<= 49.2)
    g_ = Polygon()
    for e_ in s.discrete:
        g_ = g_.symmetric_difference(Polygon(e_[:, :2]).buffer(0))
    gg = max(getattr(g_, "geoms", [g_]), key=lambda q_: q_.area)
    dd = [in1.exterior.distance(Point(p_)) for p_ in np.asarray(gg.exterior.coords)]
    FIT[tn] = dict(plate_edge_to_cover_wall_mm_min_median=[round(min(dd), 3), round(float(np.median(dd)), 3)])
    need(min(dd) >= P15.PLATE_CLR - 0.02, f"{tn} plate edge clearance all round")
R["fit"] = FIT

# 8. printability (new downward faces vs v6)
PR = {}


def down_faces(m, up=-1, thr=np.sin(np.radians(45.5))):
    nz = m.face_normals[:, 2] * (-up)
    c = m.triangles_center
    bed = (c[:, 2] > 0.05) if up > 0 else (c[:, 2] < P.RIM_Z - 0.05)
    return (nz > thr) & bed


for tn, cv in C.items():
    sel = down_faces(cv, up=1)
    cc = cv.triangles_center[sel]; ar = cv.area_faces[sel]
    d = ProximityQuery(L6["cover"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    wins = [g["window"] for g in CLIPS[tn].values()]
    is_bridge = np.array([abs(c_[2] - P15.WIN_TOP_Z) < 0.02 and any(w_.contains(Point(c_[:2])) for w_ in wins) for c_ in cc])
    other = new & ~is_bridge
    PR[f"cover_{tn}"] = dict(orientation="front face down, rim up", window_top_bridges_mm2=round(float(ar[new & is_bridge].sum()), 2),
                             bridge_span_mm=P15.WIN_W, other_new_overhang_mm2=round(float(ar[other].sum()), 3),
                             where=np.round(cc[other][:6], 2).tolist(), support_needed=bool(ar[other].sum() > 0.05))
    need(not PR[f"cover_{tn}"]["support_needed"], f"cover {tn} printable without supports")
for tn, bk in B.items():
    sel = down_faces(bk, up=-1)
    cc = bk.triangles_center[sel]; ar = bk.area_faces[sel]
    d = ProximityQuery(L6["bracket"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    gs = list(CLIPS[tn].values())
    led = np.zeros(len(cc), bool); depth = []
    for g in gs:
        p, n, t = g["fr"]
        w_ = (cc[:, :2] - p) @ n; s_ = (cc[:, :2] - p) @ t
        m_ = (np.abs(cc[:, 2] - P15.HOLD_Z) < 0.02) & (s_ > g["tooth_s"][0] - 0.01) & (s_ < g["tooth_s"][1] + 0.01) & (w_ < P15.PLATE_CLR + 0.31)
        led |= m_
        tri = bk.triangles[sel][m_ & new]
        if len(tri):
            depth.append(float(P15.PLATE_CLR - ((tri[:, :, :2].reshape(-1, 2) - p) @ n).min()))
    other = new & ~led
    PR[f"bracket_{tn}"] = dict(orientation="wall face down (z 50 on the bed)",
                               tooth_ledges_mm2=round(float(ar[new & led].sum()), 2), tooth_ledge_overhang_depth_mm=[round(v, 3) for v in depth],
                               other_new_overhang_mm2=round(float(ar[other].sum()), 3), where=np.round(cc[other][:6], 2).tolist(),
                               support_needed=bool(ar[other].sum() > 0.05 or max(depth or [0]) > 1.1))
    need(not PR[f"bracket_{tn}"]["support_needed"], f"bracket {tn} printable without supports")
PR["note"] = ("covers: notches open upward; each window top is a flat 8 mm bridge over the window (1.6 deep), sides vertical, sill faces up. "
              "brackets: the finger hangs straight up from the bed; the tooth's lead-in ramp faces up; its holding face is a ~1.05 mm flat ledge "
              "over air (+ a 45 deg chamfer) 1.7 mm above the bed - prints as an ordinary short overhang, no support.")
R["print"] = PR
print("print", f"{time.time() - T0:.0f}s", flush=True)

# 9. bracket: remaining lock ribs, wall screws, labels, sections
BB = {}


def rib_list(m, rels):
    s = m.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    out = []
    for e_ in s.discrete:
        p_ = Polygon(e_[:, :2]).buffer(0)
        if not (20 < p_.area < 200) or in1.exterior.distance(p_) > 1.5:
            continue
        side = "right" if p_.centroid.x < P.AXIS_X else "left"
        f = F[side]; T = np.c_[f["t"], -f["n"]]
        lp_ = Polygon((np.asarray(p_.exterior.coords) - f["p_in"]) @ T)
        out.append(dict(side=side, s=np.round([lp_.bounds[0], lp_.bounds[2]], 2).tolist(), length=round(lp_.bounds[2] - lp_.bounds[0], 2),
                        gap_to_wall_mm=round(in1.exterior.distance(p_), 3), gap_to_relief_mm=round(min(p_.distance(r_) for r_ in rels), 2)))
    return out


for tn, bk in B.items():
    rels = [P14.relief_plan(r) for r in ENDS[tn].values()]
    rl = rib_list(bk, rels)
    e = dict(lock_rib_pieces_z40=rl)
    for side in SIDES:
        a = [r for r in rl if r["side"] == side]
        e[f"{side}: rib pieces kept + clip finger (both locate the cover sideways)"] = dict(rib_mm=round(sum(r["length"] for r in a), 2), finger_mm=P15.CLIP_L)
        need(len(a) >= 1, f"{tn} a lock-rib piece kept on the {side}")
        need(all(r["gap_to_relief_mm"] >= P14.RIB_GAP - 0.05 and r["gap_to_wall_mm"] <= 0.5 for r in a), f"{tn} rib pieces {side}")
    c = CJ[tn]
    for wy in (P.WALL_SCREW_Y[0], c["y2"]):
        h = hits(bk, np.array([P.AXIS_X, wy, 20.0]), [0, 0, 1])
        need(len(h) == 0, f"{tn} wall screw hole open y{wy:g}")
        col = P.prism(Point(P.AXIS_X, wy).buffer(P14.SCREW_ACCESS_R - 0.3), 20.0, ZIN - 0.7)
        e[f"wall_screw_y{wy:g}_driver_column_x_bracket_mm3"] = round(ivol(col, bk), 3)
        need(e[f"wall_screw_y{wy:g}_driver_column_x_bracket_mm3"] < 0.01, f"{tn} wall screw access y{wy:g}")
    e["wall_screws"] = BL["types"][tn]["wall_screws"]
    lc = BL["types"][tn]["cover_label_centre"]; g = P14.P12.text_polys(P14.LABEL[tn], lc[2], lc[:2])
    v = ivol(C[tn], P.prism(g.buffer(0.05).envelope.buffer(1.0), P.FLOOR_T + 0.02, P.FLOOR_T + P14.P12.LBL_PROUD + 0.5))
    e["cover_label"] = dict(text=P14.LABEL[tn], emboss_mm3=round(v, 2))
    need(abs(v - g.area * (P14.P12.LBL_PROUD - 0.02)) < 0.05 * g.area * P14.P12.LBL_PROUD, f"{tn} cover label")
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
p7 = [sec_props(B7, y) for y in ys]
I7 = min(p[1] for p in p7)
BB["min_I_section_v7_y25_135"] = round(I7, 1)
for tn, bk in B.items():
    zy = [tuple(np.round(g["zone"].bounds[1::2], 1)) for g in CLIPS[tn].values()]
    pv_ = [sec_props(bk, y) for y in ys]
    inz = np.array([any(a - 1 <= y <= b + 1 for a, b in zy) for y in ys])
    Io = min(p[1] for p, z_ in zip(pv_, inz) if not z_)
    Ic = min([p[1] for p, z_ in zip(pv_, inz) if z_] or [Io])
    BB[tn]["clip_zones_y"] = zy
    BB[tn]["min_I_ratio_vs_v7_outside_clip_zones"] = round(Io / I7, 3)
    BB[tn]["min_I_ratio_vs_v7_in_clip_zones"] = round(Ic / I7, 3)
    need(BB[tn]["min_I_ratio_vs_v7_outside_clip_zones"] >= 0.999, f"{tn} bracket section >= v7 outside the clips")
    need(BB[tn]["min_I_ratio_vs_v7_in_clip_zones"] >= 0.8, f"{tn} bracket section >= 0.8 x v7 at the clips")
R["bracket"] = BB
print("bracket", f"{time.time() - T0:.0f}s", flush=True)

# 10. arc snaps (v6 place, both sides): geometry, engagement, groove inside the wall only, free finger, clearances, strain
AS = {}
SNN = BL["arc_snaps"]["numbers"]
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = {}
    for sd in SIDES:
        st = BL["types"][tn]["arc_snaps"][sd]
        need(st["y"] is not None, f"{tn} {sd} arc snap present")
        if st["y"] is not None and abs(st["y"] - SNY) > 1e-9:
            e[f"{sd}_moved_toward_round_end_mm"] = round(SNY - st["y"], 2)
    for sd, s in SNT[tn].items():
        x = dict(BL["types"][tn]["arc_snaps"][sd])
        p0, n0 = np.asarray(s["wall_pt"]), np.asarray(s["wall_n"])
        n3 = np.r_[n0, 0.0]
        # bump engagement: bracket section at z 47.98 (bump crest), max distance past the inner wall line inside the snap zone
        sct = bk.section(plane_origin=[0, 0, 47.98], plane_normal=[0, 0, 1])
        pts_ = np.vstack([q_[:, :2] for q_ in sct.discrete])
        pts_ = pts_[[s["zone"].buffer(1.0).contains(Point(q_)) for q_ in pts_]]
        x["bump_engagement_past_inner_wall_mm"] = round(snap_depth(pts_), 3)
        need(abs(x["bump_engagement_past_inner_wall_mm"] - P16.BUMP_P) < 0.05, f"{tn} {sd} arc bump engagement {P16.BUMP_P}")
        # groove inside the wall only: ray from inside (2 mm in) outward at z 47.5: cover hits at 2 + 0.6 (groove floor), then the outer face
        hh = [h for h in hits(cv, np.r_[p0 - n0 * 2.0, 47.5], n3) if h > 0]
        x["ray_from_inside_at_bump_centre_z47.5_hits_mm(= 2.6, 3.6)"] = hh[:2]
        need(len(hh) >= 2 and abs(hh[0] - 2.0 - P16.GROOVE_DEPTH) < 0.05 and abs(hh[1] - 2.0 - P6.WALL_T) < 0.05, f"{tn} {sd} groove 0.6 deep, wall 1.0 left")
        ho = [h for h in hits(cv, np.r_[p0 + n0 * 3.0, 47.5], -n3) if h > 0]
        x["ray_from_outside_first_hit_mm(= 3 - 1.6 = 1.4)"] = ho[:1]
        need(len(ho) >= 1 and abs(ho[0] - (3.0 - P6.WALL_T)) < 0.05, f"{tn} {sd} outer face closed at the groove")
        hl = [h for h in hits(cv, np.r_[p0 - n0 * 2.0, 49.5], n3) if h > 0]
        x["lip_above_groove_ray_hit_mm(= 2.0)"] = hl[:1]
        need(len(hl) >= 1 and abs(hl[0] - 2.0) < 0.05, f"{tn} {sd} 1 mm lip above the groove")
        # seated: bump inside the groove, not touching (radial 0.1, pull-side play 0.2)
        bm = s["bump"]
        x["bump_x_cover_seated_mm3"] = round(ivol(bm, cv), 4)
        x["bump_to_cover_min_gap_mm"] = mind(bm, cv, 8000)
        need(x["bump_x_cover_seated_mm3"] < 0.001 and x["bump_to_cover_min_gap_mm"] >= 0.08, f"{tn} {sd} bump seated free in the groove")
        # finger free: slot + end cut empty over the whole height, nothing below the finger
        x["slot_x_bracket_mm3"] = round(sum(ivol(P.prism(q_.buffer(-0.03), 20.0, P.RIM_Z - 0.05), bk)
                                            for q_ in getattr(s["slot"].union(s["endcut"]), "geoms", [s["slot"].union(s["endcut"])]) if q_.area > 0.05), 4)
        x["below_finger_x_bracket_mm3"] = round(ivol(P.prism(s["finger"].buffer(-0.03), 15.0, ZIN - 0.03), bk), 4)
        need(x["slot_x_bracket_mm3"] < 0.01 and x["below_finger_x_bracket_mm3"] < 0.01, f"{tn} {sd} arc finger free")
        mid_y = 0.5 * (s["y0"] + s["y1"])
        pm_, nm_ = P16.wall_curve(in1, s["side"], mid_y - 0.5, mid_y + 0.5, 3)
        pm_, nm_ = pm_[1], nm_[1]
        o = np.r_[pm_ - nm_ * (P16.PLATE_CLR + P16.FINGER_T + 0.02), 48.5]
        hg = [h for h in hits(bk, o, np.r_[-nm_, 0.0]) if h > 0]
        x["slot_gap_mid_finger_mm"] = round(hg[0] + 0.02, 3) if hg else None
        need(hg and abs(hg[0] + 0.02 - P16.FINGER_GAP) < 0.05, f"{tn} {sd} arc finger slot {P16.FINGER_GAP}")
        # finger is attached at its root and carries the bump (plate material present in the finger band)
        x["finger_volume_mm3"] = round(ivol(P.prism(s["finger"].buffer(-0.03), ZIN + 0.03, P.RIM_Z - 0.03), bk), 2)
        need(x["finger_volume_mm3"] > 0.9 * s["finger"].area * (P.BRACKET_T - 0.06) * 0.95, f"{tn} {sd} arc finger present")
        # clearances to the other features
        need(x["zone_to_nearest_side_clip_zone_mm"] >= 3.0 and x["groove_to_nearest_window_mm"] >= 3.0, f"{tn} {sd} arc snap clear of the side clips")
        need(x["zone_to_relief_mm"] >= 3.0 and x["zone_to_notch_mm"] >= 3.0, f"{tn} {sd} arc snap clear of notch/relief")
        need(x["zone_to_wire_gate_mm"] >= 3.0, f"{tn} {sd} arc snap clear of the wire gate")
        x["bump_and_finger_to_straps_mm"] = min(mind(bm, L["strap"], 4000), mind(bm, L["strap2"], 4000))
        need(x["bump_and_finger_to_straps_mm"] >= 2.0, f"{tn} {sd} arc snap clear of the straps")
        x["bump_to_motor_mm"] = mind(bm, motor, 4000)
        lb = BL["types"][tn]["bracket_label_centre"]
        x["bracket_label_centre_to_snap_zone_mm"] = round(Point(lb[:2]).distance(s["zone"]), 2)
        need(x["bracket_label_centre_to_snap_zone_mm"] >= 8.0, f"{tn} {sd} bracket label clear of the arc snap")
        e[sd] = x
    AS[tn] = e
    print("arc snaps", tn, f"{time.time() - T0:.0f}s", flush=True)
AS["numbers"] = SNN
need(SNN["strain_at_engagement_pct"] <= 100 * P15.EPS_MAX and SNN["strain_at_slot_stop_pct"] <= 100 * P15.EPS_MAX, "arc finger strain <= 1.5 %")
need(abs(SNN["engagement_past_inner_wall_mm"] - 0.5) < 1e-6, "arc snap engagement = v6 BUMP_P 0.5")
AS["note"] = ("v6 place (y %.2f, widest point of the arc), both sides; bump + groove swept along the real arc; ramps 32 deg both ways "
              "(push-on and pull-off ~%.1f N per snap); the finger's own slot (1.0) is its hard stop" % (SNY, SNN["pull_off_force_per_snap_N"]))
R["arc_snaps"] = AS
print("arc snaps", f"{time.time() - T0:.0f}s", flush=True)

# 11. v17: the 5 mm rule table + clearances from each channel end to the internals (3D to motor/coupler/crank/straps; plan to the
#     clip zones, arc-snap zones and the wire gate, which share the channel's height band z 33..50)
INS = {}
gate = P14.gate_plan()
for tn in TY:
    e = {}
    op = BL["types"][tn]["v17_openings"]
    for sd in SIDES:
        r = ENDS[tn][sd]
        ch = P14.channel_end_mesh(r)
        cp = P14.channel_end_plan(r)
        c4 = R["channel"][tn][sd]
        cl3 = dict(motor=c4["gap_to_motor_mm"], straps=c4["gap_to_straps_mm"],
                   coupler_sweep=mind(ch, L["coupler_sweep"]), crank_sweep=mind(ch, L["crank_sweep"]))
        cl2 = dict(side_clip_zones=round(min(cp.distance(g["zone"]) for g in CLIPS[tn].values()), 2),
                   arc_snap_zones=round(cp.distance(SNZT[tn]), 2), wire_gate=round(cp.distance(gate), 2),
                   other_channel_end=BL["types"][tn]["channel_end_gap_mm"],
                   cover_inside_mm=c4["gap_to_cover_mm"], bracket_mm=c4["gap_to_bracket_mm"])
        o = op[sd]
        x = dict(tau=BL["types"][tn]["tau"], incidence_deg=o["incidence_deg"],
                 notch_width_along_outer_surface_mm=o["notch_opening_along_outer_surface_mm"],
                 notch_runs_onto_arc_mm=o["notch_runs_past_straight_end_onto_arc_mm"],
                 centreline_insertion_mm=o["centreline_insertion_mm"],
                 min_corner_insertion_mm=c4["v17_min_corner_insertion_real_inner_outline_mm"],
                 clearance_3d_mm=cl3, clearance_plan_mm=cl2,
                 min_clearance_to_internals_mm=round(min(list(cl3.values()) + [cl2["side_clip_zones"], cl2["arc_snap_zones"], cl2["wire_gate"]]), 2))
        need(x["min_corner_insertion_mm"] >= P17.INS_MIN, f"{tn} {sd} min corner >= 5.0")
        need(x["min_clearance_to_internals_mm"] >= 2.0, f"{tn} {sd} channel clear of the internals by >= 2")
        e[sd] = x
    INS[tn] = e
    print("ins", tn, {sd: (v["centreline_insertion_mm"], v["min_corner_insertion_mm"], v["min_clearance_to_internals_mm"]) for sd, v in e.items()}, flush=True)
R["insertion_v17"] = INS
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
