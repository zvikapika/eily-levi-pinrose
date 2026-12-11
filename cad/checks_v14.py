"""Checks for Pinrose v14 (v7 logic per angle: open notches, channel ends 10 mm inside, v7-style bracket relief per type; screwed
cover-to-bracket closure). Writes out_v14/checks.json; ALL_OK must be true."""
import json, sys, time
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v10 as P10
import pinrose_v14 as P14

T0 = time.time()
OUT = P14.OUT; A = OUT / "asm"; A6 = P6.OUT / "asm"; A7 = P7.OUT / "asm"
ld = lambda p: trimesh.load(p)
TY = list(P14.TYPES)
L = {n: ld(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
C = {tn: ld(A / f"cover_{tn}.stl") for tn in TY}
B = {tn: ld(A / f"bracket_{tn}.stl") for tn in TY}
L6 = {n: ld(A6 / f"{n}.stl") for n in ["cover", "bracket"]}
B7 = ld(A7 / "bracket.stl")
BL = json.loads((OUT / "build_log.json").read_text())
CJ = json.loads((OUT / "chans.json").read_text())
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
F = {f["front_name"]: f for f in FK.values()}
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor, coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
SIDES = ("left", "right")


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


ENDS = {}
for tn in TY:
    ends, _, _ = P14.end_data(FK, tn)
    ENDS[tn] = {r["E"].f["front_name"]: r for r in ends.values()}
SCR = {tn: {nm: P14.lframe(s["p"], s["n"]) for nm, s in CJ[tn]["screws"].items()} for tn in TY}
SCRM = {tn: {nm: ld(A / f"screw_{tn}_{nm}.stl") for nm in ("round_end", "tip")} for tn in TY}

# 1. printable STLs
R["stl"] = {}
for f in [f"cover_{t}.stl" for t in TY] + [f"pinruswall_{t}.stl" for t in TY] + ["motor_strap_v14.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2),
                       fits_UM2plus_223x223x205=bool(sorted(m.extents)[-1] < 205))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
print("stl", f"{time.time() - T0:.0f}s", flush=True)

# 2. interference (cover + ITS bracket + screws)
ref_cb = ivol(L6["cover"], L6["bracket"])
R["interference"] = dict(coverxbracket_v6_snap_contact_mm3=round(ref_cb, 3))
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = dict(cover_x_own_bracket=round(ivol(cv, bk), 3))
    need(e["cover_x_own_bracket"] <= ref_cb + 0.05, f"{tn} cover x bracket <= v6 snap contact")
    for n, m in OTH.items():
        e[f"cover_x_{n}"] = round(ivol(cv, m), 3); need(e[f"cover_x_{n}"] < 0.01, f"{tn} cover x {n}")
        e[f"bracket_x_{n}"] = round(ivol(bk, m), 3); need(e[f"bracket_x_{n}"] < 0.01, f"{tn} bracket x {n}")
    for nm, sm in SCRM[tn].items():
        e[f"screw_{nm}_x_cover_mm3"] = round(ivol(sm, cv), 3)
        e[f"screw_{nm}_x_bracket_thread_engagement_mm3"] = round(ivol(sm, bk), 2)
        e[f"screw_{nm}_x_others_mm3"] = round(sum(ivol(sm, m) for m in OTH.values()), 3)
        need(e[f"screw_{nm}_x_cover_mm3"] < 0.01, f"{tn} screw {nm} free in the cover hole")
        need(e[f"screw_{nm}_x_bracket_thread_engagement_mm3"] > 5.0, f"{tn} screw {nm} engages the block")
        need(e[f"screw_{nm}_x_others_mm3"] < 0.01, f"{tn} screw {nm} x motor/straps")
    e["gap_bracket_to_straps_mm"] = min(mind(bk, L["strap"]), mind(bk, L["strap2"]))
    e["gap_bracket_to_motor_mm"] = mind(bk, motor)
    need(e["gap_bracket_to_straps_mm"] >= 0.9 and e["gap_bracket_to_motor_mm"] >= 2.0, f"{tn} bracket clear of straps/motor")
    R["interference"][tn] = e
print("interference", f"{time.time() - T0:.0f}s", flush=True)

# 3. channel ends (v7 logic) per type and side
CHK = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = dict(mode=BL["types"][tn]["mode"], end_gap_between_the_two_ends_mm=BL["types"][tn]["channel_end_gap_mm"],
             left_right_channel_line_offset_mm=BL["types"][tn]["left_right_channel_line_offset_mm"])
    need(e["end_gap_between_the_two_ends_mm"] > 5.0, f"{tn} the two ends stay apart")
    need(abs(e["left_right_channel_line_offset_mm"]) < 0.01, f"{tn} left/right channels collinear (one straight line)")
    lsh = BL["types"][tn]["notch_shift"]
    e["notch_moves_symmetric_about_M"] = dict(left=lsh["left"]["notch_centre_moved_from_side_middle_mm"],
                                              right=lsh["right"]["notch_centre_moved_from_side_middle_mm"])
    # M is the midpoint of the two notch centres (symmetric about M)
    c0s = [ENDS[tn][s_]["E"].c0 for s_ in SIDES]
    e["notch_centres_midpoint_to_M_mm"] = round(float(np.linalg.norm(0.5 * (c0s[0] + c0s[1]) - np.asarray(BL["types"][tn]["unit_centre_M"]))), 4)
    e["note_M_symmetry"] = "the line passes through M; the straight sides converge toward the tip (each ~16 deg to the axis), so on angled types the two crossings are not equally far from M (the side that meets the line further toward the round end moves more)"
    for sd in SIDES:
        r = ENDS[tn][sd]; en = r["E"]
        ch = P14.channel_end_mesh(r)
        x = dict(BL["types"][tn]["sides"][sd])
        x["channel_centreline_at_outer_face_s_from_side_middle_mm"] = round(float(np.dot(en.c0 - np.asarray(en.f["p_out"]), en.f["t"])), 4)
        # v14: the notch centre lies on the ONE straight line through M at the type angle
        Mq = np.asarray(BL["types"][tn]["unit_centre_M"]); dd = np.asarray(CJ[tn]["d"]); nn_ = np.array([-dd[1], dd[0]])
        x["notch_centre_distance_from_line_through_M_mm"] = round(float(np.dot(en.c0 - Mq, nn_)), 4)
        need(abs(x["notch_centre_distance_from_line_through_M_mm"]) < 0.01, f"{tn} {sd} notch on the straight line through M")
        ns = BL["types"][tn]["notch_shift"][sd]
        x["notch_shift"] = ns
        need(ns["margin_to_straight_end_outer_mm"] >= 3.0 and ns["margin_to_straight_end_inner_mm"] >= 3.0, f"{tn} {sd} notch on the straight part")
        need(abs(abs(en.din @ dd) - 1.0) < 1e-9, f"{tn} {sd} notch faces parallel to the channel")
        x["channel_x_cover_mm3"] = round(ivol(ch, cv), 4)
        x["channel_x_bracket_mm3"] = round(ivol(ch, bk), 4)
        x["channel_x_others_mm3"] = round(sum(ivol(ch, m) for m in OTH.values()), 4)
        g = P14.channel_end_mesh(r, grow=0.4)
        x["channel_grown0p4_x_cover_mm3"] = round(ivol(g, cv), 4)
        x["channel_grown0p4_x_bracket_mm3"] = round(ivol(g, bk), 4)
        x["gap_to_cover_mm"] = mind(ch, cv); x["gap_to_bracket_mm"] = mind(ch, bk)
        x["gap_to_motor_mm"] = mind(ch, motor)
        x["gap_to_straps_mm"] = min(mind(ch, L["strap"]), mind(ch, L["strap2"]))
        x["gap_to_closure_screws_mm"] = min(mind(ch, s) for s in SCRM[tn].values())
        need(x["channel_x_cover_mm3"] == 0 and x["channel_x_bracket_mm3"] == 0 and x["channel_x_others_mm3"] == 0, f"{tn} {sd} channel x parts")
        need(x["channel_grown0p4_x_cover_mm3"] < 0.001 and x["channel_grown0p4_x_bracket_mm3"] < 0.001, f"{tn} {sd} channel play")
        need(x["gap_to_cover_mm"] >= 0.48 and x["gap_to_bracket_mm"] >= 0.48, f"{tn} {sd} channel gaps")
        need(x["insertion_centreline_past_inner_face_mm"] >= P14.CH_IN - 1e-6, f"{tn} {sd} 10 mm inside on the centre line")
        need(min(x["corner_insertion_past_inner_face_mm"]) >= P14.CORNER_MIN - 0.01, f"{tn} {sd} both corners inside")
        # notch rays: half width 9.0 square to the channel (faces parallel), bottom z 32.5
        hn = P14.CH_W / 2 + P14.NOTCH_CLR
        rays = []
        for sg in (1, -1):
            ao, ai = en.a_out(sg * hn), en.a_in(sg * hn)
            for a in (ao + 0.05 * (ai - ao), (ao + ai) / 2, ai - 0.05 * (ai - ao)):
                for zz in (36.0, 48.0):
                    o = np.r_[en.P(a, 0.0), zz]
                    hh = [h for h in hits(cv, o, np.r_[en.e * sg, 0.0]) if h > 0]
                    rays.append(round(hh[0], 3) if hh else None)
        o = np.r_[en.P(P10.cross(en.c0, en.din, en.f["p_in"], en.f["t"]) - 0.8, 0.0), 49.0]
        nb = round(49.0 - [h for h in hits(cv, o, [0, 0, -1]) if h > 0][0], 3)
        x.update(notch_half_width_rays_mm=rays, notch_bottom_z=nb)
        need(all(v is not None and abs(v - hn) < 0.02 for v in rays), f"{tn} {sd} notch faces")
        need(abs(nb - (P.RIM_Z - P14.NOTCH_D)) < 0.02, f"{tn} {sd} notch depth")
        # relief: along the channel from its end face centre (z 45, 40) the bracket starts REL_END later; sideways 10.0 at the end
        pe = en.P(r["a_end"] - 0.01, 0.0)
        ahead = []
        for zz in (48.5, 45.0, 40.0):                 # plate, web zone, below the web (may be open: None)
            hh = [h for h in hits(bk, np.r_[pe, zz], np.r_[en.din, 0.0]) if h > 0]
            ahead.append(round(hh[0] - 0.01, 3) if hh else None)
        side = []
        for sg in (1, -1):
            for zz in (40.0, 48.5):
                hh = [h for h in hits(bk, np.r_[en.P(r["a_end"] - 1.0, 0.0), zz], np.r_[en.e * sg, 0.0]) if h > 0]
                side.append(round(hh[0], 3) if hh else None)
        x["relief_beyond_end_face_rays_mm"] = ahead
        x["relief_half_width_rays_at_end_mm(None = open to the cover wall)"] = side
        need(ahead[0] is not None and abs(ahead[0] - P14.REL_END) < 0.03 and all(v is None or v >= P14.REL_END - 0.03 for v in ahead),
             f"{tn} {sd} relief 0.5 past the end")
        need(all(v is None or v >= P14.CH_W / 2 + P14.NOTCH_CLR + P14.REL_SIDE - 0.03 for v in side), f"{tn} {sd} relief width")
        bore = P14.channel_end_mesh(r, bore=True)
        x["channel_bore_x_all_mm3"] = round(sum(ivol(bore, m) for m in [cv, bk, *OTH.values()]), 4)
        need(x["channel_bore_x_all_mm3"] == 0, f"{tn} {sd} bore")
        e[sd] = x
    CHK[tn] = e
    print("channel", tn, f"{time.time() - T0:.0f}s", flush=True)
R["channel"] = CHK

# 4. unchanged vs v6 away from the notches / screws / labels; insertion path
O4 = {}
pts, _ = trimesh.sample.sample_surface_even(L6["cover"], 80000, seed=1)
near = np.array([out1.exterior.distance(Point(p[:2])) < 0.05 for p in pts])
po = pts[near]
for tn, cv in C.items():
    nz = unary_union([r["E"].notch_plan() for r in ENDS[tn].values()]).buffer(0.5)
    sc = [np.r_[f[0] - f[1] * P14.WALL_T, P14.SCR_Z] for f in SCR[tn].values()]
    away = np.array([not (nz.contains(Point(p[:2])) and p[2] > P.RIM_Z - P14.NOTCH_D - 0.5) and min(np.linalg.norm(p - c) for c in sc) > P14.CS_CSK_D / 2 + 0.5
                     for p in po])
    d = ProximityQuery(cv).on_surface(po[away])[1]
    O4[f"{tn}_outer_face_max_change_vs_v6_mm(notches + 2 countersinks excluded)"] = round(float(d.max()), 4)
    need(d.max() < 0.01, f"{tn} outer face")
zone = box(-143, -8.0, 0, 57, 30, 80)          # snap zone (the round-end screw pad sits at y -15..-12)
cut = lambda m: trimesh.boolean.intersection([m, zone], engine="manifold")
for tn in TY:
    O4[f"{tn}_cover_snap_zone_symdiff_vs_v6_mm3"] = round(symd(cut(C[tn]), cut(L6["cover"])), 4)
    need(O4[f"{tn}_cover_snap_zone_symdiff_vs_v6_mm3"] < 0.01, f"{tn} cover snap zone")
for tn, cv in C.items():
    lc = BL["types"][tn]["cover_label_centre"]
    low = trimesh.boolean.difference([box(-143, -40, 0, 57, 160, 26), box(lc[0] - 16, lc[1] - 7, 2.5, lc[0] + 16, lc[1] + 7, 4.0)], engine="manifold")
    O4[f"{tn}_below_z26_symdiff_vs_v6_mm3(label zone excluded)"] = round(symd(trimesh.boolean.intersection([cv, low], engine="manifold"),
                                                                             trimesh.boolean.intersection([L6["cover"], low], engine="manifold")), 4)
    need(O4[f"{tn}_below_z26_symdiff_vs_v6_mm3(label zone excluded)"] < 0.01, f"{tn} motor housing unchanged")
ins = {}
for dz in [0.3, 1, 2, 4]:
    row = []
    for cvm, bkm in [(L6["cover"], L6["bracket"])] + [(C[t], B[t]) for t in TY]:
        bb = bkm.copy(); bb.apply_translation([0, 0, dz]); row.append(round(ivol(bb, cvm), 3))
    ins[dz] = row
O4["snap_insertion_overlap_by_dz_mm3[v6, then each type] (= bump passing the lip; smaller = lighter)"] = ins
need(all(max(v[1:]) <= v[0] + 0.05 for v in ins.values()), "snap insertion not harder than v6")
for tn in TY:
    vs = []
    for dz in (6.0, 12.0, 20.0):
        bb = B[tn].copy(); bb.apply_translation([0, 0, dz]); vs.append(round(ivol(bb, C[tn]), 3))
    O4[f"{tn}_insertion_path_overlap_dz6_12_20"] = vs
    need(max(vs) < 0.01, f"{tn} bracket insertion path (blocks pass the pads)")
R["unchanged"] = O4
print("unchanged", f"{time.time() - T0:.0f}s", flush=True)

# 5. fit: plate edge, lock ribs, snap
FIT = {}
sy = BL["v6"]["snap_y"]
for tn in TY:
    s = B[tn].section(plane_origin=[0, 0, 48.5], plane_normal=[0, 0, 1])
    g = Polygon()
    for e_ in s.discrete:
        g = g.symmetric_difference(Polygon(e_[:, :2]).buffer(0))
    pts_ = np.asarray(g.exterior.coords)
    keep = np.array([abs(p[1] - sy) > P6.BUMP_W / 2 + 1.0 for p in pts_])
    dd = [in1.exterior.distance(Point(p)) for p in pts_[keep]]
    FIT[tn] = dict(plate_edge_to_cover_wall_mm=[round(min(dd), 3), round(float(np.median(dd)), 3)])
    need(min(dd) >= P14.PLATE_CLR - 0.02, f"{tn} plate edge clearance")
    # bump: radial reach past the cover inner wall at the snap = engagement into the groove (0.6 deep)
    s2 = B[tn].section(plane_origin=[0, 0, 48.0], plane_normal=[0, 0, 1])
    bmax = 0.0
    for e_ in s2.discrete:
        for p in e_[:, :2]:
            if abs(p[1] - sy) < 1.0 and not in1.contains(Point(p)):
                bmax = max(bmax, in1.exterior.distance(Point(p)))
    FIT[tn]["snap_bump_engagement_mm"] = round(bmax, 3)
    need(abs(bmax - P14.SNAP_BUMP_P) < 0.03, f"{tn} snap bump {P14.SNAP_BUMP_P}")
FIT["note"] = (f"plate edge {P14.PLATE_CLR} off the cover wall (v6: 0 = line-to-line -> a press fit once printed); lock ribs {P14.RIB_WALL_CLR} off "
               f"the wall (v6: 1.2-1.3, they located nothing); snap bump {P14.SNAP_BUMP_P} into the 0.6 groove (v6 0.5). The 2 screws close the play.")
R["fit"] = FIT

# 6. closure screws
CL = {}
for tn in TY:
    cv, bk = C[tn], B[tn]
    e = {}
    for nm, fr in SCR[tn].items():
        p, n, t = fr
        x = dict(BL["types"][tn]["closure"][nm])
        o_out = np.r_[p - n * (P14.WALL_T + 5.0), P14.SCR_Z]
        hc = [h for h in hits(cv, o_out, np.r_[n, 0.0]) if h > 0]
        # the axis ray from outside: first cover hit must be beyond the pad (hole open through wall + pad)
        x["axis_ray_first_cover_hit_past_pad_mm"] = round(hc[0] - 5.0 - P14.WALL_T - P14.PAD_T, 3) if hc else None
        need(not hc or hc[0] > 5.0 + P14.WALL_T + P14.PAD_T, f"{tn} {nm} cover hole open")
        # pilot: from the block face along the axis, open for PILOT_DEPTH - 0.1, then block material
        o_b = np.r_[p + n * (P14.PAD_T + P14.GAP - 0.3), P14.SCR_Z]
        hb = [h for h in hits(bk, o_b, np.r_[n, 0.0]) if h > 0]
        x["pilot_open_depth_mm"] = round(hb[0] - 0.3, 3) if hb else None
        need(hb and abs(hb[0] - 0.3 - P14.PILOT_DEPTH) < 0.05, f"{tn} {nm} pilot depth")
        # pad-to-block gap: a ray beside the pilot starting inside the pad, along the axis: pad exit -> block face
        o_g = np.r_[p + n * (P14.PAD_T - 0.1) + t * (P14.PILOT_D / 2 + 0.6), P14.SCR_Z]
        hcx = [h for h in hits(cv, o_g, np.r_[n, 0.0]) if h > 0]
        hb2 = [h for h in hits(bk, o_g, np.r_[n, 0.0]) if h > 0]
        x["block_face_gap_to_pad_mm"] = round(hb2[0] - hcx[0], 3) if (hb2 and hcx) else None
        need(hb2 and hcx and abs(hb2[0] - hcx[0] - P14.GAP) < 0.03, f"{tn} {nm} block face 0.2 from the pad")
        # head flush: from outside on the axis, first screw hit vs the outer surface
        hs = [h for h in hits(SCRM[tn][nm], o_out, np.r_[n, 0.0]) if h > 0]
        x["head_below_flush_mm"] = round(hs[0] - 5.0, 3)
        need(0.0 <= x["head_below_flush_mm"] <= 0.4, f"{tn} {nm} head flush")
        _, info = P14.screw_model(fr)
        x["thread_engaged_in_block_mm"] = info["engaged_mm"]
        x["pilot_floor_beyond_screw_tip_mm"] = round(P14.PAD_T + P14.GAP + P14.PILOT_DEPTH - info["tip_w"], 2)
        need(x["pilot_floor_beyond_screw_tip_mm"] >= 0.5, f"{tn} {nm} screw tip clears the pilot floor")
        need(x["driver_free_length_mm"] >= P14.DRIVER_L - 0.01, f"{tn} {nm} screwdriver path outside")
        need(x["block_to_relief_mm"] >= 1.5 and x["pad_to_notch_mm"] >= 1.0, f"{tn} {nm} off the notch/relief")
        e[nm] = x
    CL[tn] = e
# rough strength
m_motor = 0.10                                  # kg, assumed Ø22x55 gear motor (not weighed)
m_cover = float(np.mean([C[t].volume for t in TY])) * 1.24e-6 + 2 * float(L["strap"].volume) * 1.24e-6
W = (m_motor + m_cover) * 9.81
k_dyn = 5.0
torque = 0.15                                   # N m, assumed gearmotor stall torque reacted through the cover
lever = float(np.linalg.norm(np.asarray(CJ["t0"]["screws"]["round_end"]["p"]) - np.asarray(CJ["t0"]["screws"]["tip"]["p"])) / 1000.0)
F_design = k_dyn * W / 2 + torque / lever       # per screw, everything through the screws, none through the snaps/plate
L_eng = P14.screw_model(SCR["t0"]["round_end"])[1]["engaged_mm"]
tau_pla = 8.0                                   # MPa, printed PLA/PETG thread shear, conservative (across layers)
F_pull = tau_pla * np.pi * P14.CS_D * L_eng     # N, thread strip-out
t_wall = P14.WALL_T + P14.PAD_T
F_bear = 40.0 * P14.CS_D * t_wall               # N, bearing of the cover wall (40 MPa)
F_tear = 2 * (P.RIM_Z - P14.SCR_Z) * t_wall * 20.0   # N, shear-out toward the rim (20 MPa, 2 planes)
F_snap = 2 * P6.snap_numbers()["spring_force_N_per_side"]
CL["strength"] = dict(screw=P14.CS_NAME, assumed_motor_kg=m_motor, cover_and_straps_kg=round(m_cover, 3), unit_weight_N=round(W, 2),
                      dynamic_factor=k_dyn, assumed_motor_torque_Nm=torque, screw_spacing_mm=round(lever * 1000, 1),
                      design_load_per_screw_N=round(F_design, 1), thread_engaged_mm=L_eng,
                      pull_out_per_screw_N=round(F_pull, 0), bearing_cover_wall_N=round(F_bear, 0), shear_out_to_rim_N=round(F_tear, 0),
                      min_safety_factor=round(min(F_pull, F_bear, F_tear) / F_design, 1),
                      snaps_alone_spring_force_N=F_snap,
                      note="all loads through the 2 screws; the snaps/plate only locate. Load at any wall orientation is <= the full weight.")
need(CL["strength"]["min_safety_factor"] >= 5.0, "closure strength")
R["closure"] = CL
print("closure", f"{time.time() - T0:.0f}s", flush=True)

# 7. printability
PR = {}


def down_faces(m, up=-1, thr=np.sin(np.radians(45.5))):
    nz = m.face_normals[:, 2] * (-up)
    c = m.triangles_center
    bed = (c[:, 2] > 0.05) if up > 0 else (c[:, 2] < P.RIM_Z - 0.05)
    return (nz > thr) & bed


for tn, cv in C.items():
    sel = down_faces(cv, up=1)
    cc = cv.triangles_center[sel]
    d = ProximityQuery(L6["cover"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    PR[f"cover_{tn}"] = dict(orientation="front face down, rim up", new_overhang_area_mm2=round(float(cv.area_faces[sel][new].sum()), 3),
                             where=np.round(cc[new][:6], 2).tolist(), support_needed=bool(cv.area_faces[sel][new].sum() > 0.05))
    need(not PR[f"cover_{tn}"]["support_needed"], f"cover {tn} printable without supports")
for tn, bk in B.items():
    sel = down_faces(bk, up=-1)
    cc = bk.triangles_center[sel]
    d = ProximityQuery(L6["bracket"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    PR[f"bracket_{tn}"] = dict(orientation="wall face down (z 50 on the bed)", new_overhang_area_mm2=round(float(bk.area_faces[sel][new].sum()), 3),
                               where=np.round(cc[new][:6], 2).tolist(), support_needed=bool(bk.area_faces[sel][new].sum() > 0.05))
    need(not PR[f"bracket_{tn}"]["support_needed"], f"bracket {tn} printable without supports")
PR["note"] = ("covers: notches open upward, screw pads with 45 deg undersides, teardrop clearance holes (tip up) and 45 deg countersinks; "
              "brackets: blocks grow from the plate, teardrop pilots (tip away from the bed). No supports, no bridges.")
R["print"] = PR
print("print", f"{time.time() - T0:.0f}s", flush=True)

# 8. bracket: lock ribs, wall screws, sections, labels
BB = {}


def rib_list(m, rels):
    s = m.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    out = []
    for e_ in s.discrete:
        p = Polygon(e_[:, :2]).buffer(0)
        if not (20 < p.area < 200):
            continue
        if in1.exterior.distance(p) > 1.5 or p.centroid.y < 0:
            continue                                 # not against the wall (stiffener, web) / the round-end screw block
        side = "right" if p.centroid.x < P.AXIS_X else "left"
        f = F[side]; T = np.c_[f["t"], -f["n"]]
        lp = Polygon((np.asarray(p.exterior.coords) - f["p_in"]) @ T)
        out.append(dict(side=side, s=np.round([lp.bounds[0], lp.bounds[2]], 2).tolist(), length=round(lp.bounds[2] - lp.bounds[0], 2),
                        gap_to_wall_mm=round(in1.exterior.distance(p), 3), gap_to_relief_mm=round(min(p.distance(r_) for r_ in rels), 2)))
    return out


for tn, bk in B.items():
    rels = [P14.relief_plan(r) for r in ENDS[tn].values()]
    blocks = [P14.block_plan(fr, in1) for fr in SCR[tn].values()]
    rl = rib_list(bk, rels)
    e = dict(ribs_and_blocks_against_the_wall_z40=rl)
    for side in SIDES:
        a = [r for r in rl if r["side"] == side]
        e[f"lock_length_{side}_mm(v6: 20)"] = round(sum(r["length"] for r in a), 2)
        need(e[f"lock_length_{side}_mm(v6: 20)"] >= 20.0, f"{tn} lock length {side}")
        need(all(r["gap_to_relief_mm"] >= min(P14.RIB_GAP, 1.5) - 0.05 for r in a), f"{tn} rib gap {side}")
        need(all(r["gap_to_wall_mm"] <= 1.5 for r in a), f"{tn} ribs near the wall {side}")
    c = CJ[tn]
    for wy in (P.WALL_SCREW_Y[0], c["y2"]):
        h = hits(bk, np.array([P.AXIS_X, wy, 20.0]), [0, 0, 1])
        e[f"wall_screw_y{wy:g}_axis_hits"] = h
        need(len(h) == 0, f"{tn} wall screw hole open y{wy:g}")
        col = P.prism(Point(P.AXIS_X, wy).buffer(P14.SCREW_ACCESS_R - 0.3), 20.0, P.RIM_Z - P.BRACKET_T - 0.7)
        e[f"wall_screw_y{wy:g}_driver_column_x_bracket_mm3"] = round(ivol(col, bk), 3)
        need(e[f"wall_screw_y{wy:g}_driver_column_x_bracket_mm3"] < 0.01, f"{tn} wall screw access y{wy:g}")
    e["wall_screws"] = BL["types"][tn]["wall_screws"]
    need(min(e["wall_screws"]["csk_rim_to_relief_mm"]) >= P14.SCREW_RELIEF_MIN - 0.01, f"{tn} wall screw csk vs relief")
    lc = BL["types"][tn]["cover_label_centre"]; g = P14.P12.text_polys(P14.LABEL[tn], lc[2], lc[:2])
    v = ivol(C[tn], P.prism(g.buffer(0.05).envelope.buffer(1.0), P.FLOOR_T + 0.02, P.FLOOR_T + P14.P12.LBL_PROUD + 0.5))
    e["cover_label"] = dict(text=P14.LABEL[tn], cap_h=lc[2], centre=lc[:2], emboss_mm3=round(v, 2), expected_mm3=round(g.area * (P14.P12.LBL_PROUD - 0.02), 2))
    need(abs(v - g.area * (P14.P12.LBL_PROUD - 0.02)) < 0.05 * g.area * P14.P12.LBL_PROUD, f"{tn} cover label")
    bc = BL["types"][tn]["bracket_label_centre"]; gb = P14.P12.text_polys(P14.LABEL[tn], bc[2], bc[:2], mirror_x=True)
    zi = P.RIM_Z - P.BRACKET_T
    vb = ivol(bk, P.prism(gb.buffer(0.05).envelope.buffer(1.0), zi - P14.P12.LBL_PROUD - 0.5, zi - 0.02))
    e["bracket_label"] = dict(text=P14.LABEL[tn], cap_h=bc[2], centre=bc[:2], emboss_mm3=round(vb, 2))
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


ys = np.arange(25.0, 135.01, 1.0)                 # straight-side / relief zone; the tip end y 135-145 is reported apart
yt = np.arange(136.0, 141.01, 1.0)
p7 = [sec_props(B7, y) for y in ys]
i7 = int(np.argmin([p[1] for p in p7]))
BB["min_I_section_v7_y25_135(y, area, I)"] = [float(ys[i7]), round(p7[i7][0], 1), round(p7[i7][1], 1)]
pt7 = min(sec_props(B7, y)[1] for y in yt)
for tn, bk in B.items():
    pv_ = [sec_props(bk, y) for y in ys]
    i = int(np.argmin([p[1] for p in pv_]))
    j = int(np.argmin([p[0] for p in pv_]))
    BB[tn]["min_I_section_y25_135(y, area, I)"] = [float(ys[i]), round(pv_[i][0], 1), round(pv_[i][1], 1)]
    BB[tn]["min_area_section_y25_135(y, area, I)"] = [float(ys[j]), round(pv_[j][0], 1), round(pv_[j][1], 1)]
    BB[tn]["min_I_ratio_vs_v7"] = round(pv_[i][1] / p7[i7][1], 3)
    BB[tn]["tip_end_y136_141_min_I_ratio_vs_v7(plate only; 0.25 edge clearance each side)"] = round(min(sec_props(bk, y)[1] for y in yt) / pt7, 3)
    need(BB[tn]["min_I_ratio_vs_v7"] >= 0.999, f"{tn} bracket section >= v7")
R["bracket"] = BB
print("bracket", f"{time.time() - T0:.0f}s", flush=True)
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
