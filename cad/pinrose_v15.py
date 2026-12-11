"""Pinrose unit v15 = v14 with a SCREW-FREE closure (Eily, Dec 11, final closure spec).

Eily: no screws, no extra material (no metal, no inserts) - a printed clip + slot only, PETG for all parts. NOTHING at the round end.
ONE clip on EACH straight side, at the place of that type's lock-rib piece nearest the motor centre (so it is always clear of the
notch / relief). Release = press both teeth inward through the two windows (thumb + finger, or a pin) and lift.

v15 changes vs v14 (everything else - channel line through M, notches, reliefs, wall screws, labels, straps, ring - is v14):
- REMOVED: the 2 ST2.9 closure screws, their cover pads + countersunk holes, their bracket blocks + pilots, and the v6 in-plane
  snaps at y 19.25 (finger slots, bumps, cover grooves: they sat on the round part). The bracket plate is now PLATE_CLR off the
  cover wall all round (v14 kept the line-to-line strip at the snaps).
- CLIP (bracket, per straight side): an in-plane spring finger cut into the plate edge (v6 style: it lies on the bed, the layers
  run along it, it flexes in the plate plane toward the unit axis). CLIP_L long root -> free end, CLIP_T wide (bending thickness),
  CLIP_Z0..50 tall (the plate 47..50 + 2 mm hanging below it to carry the tooth). A slot SLOT_G wide behind it and an END_CUT at
  the free end free it; a STOP land in the slot behind the tooth (gap STOP_G) is the hard stop, so a hard press can't over-bend it.
  TOOTH at the free end (TOOTH_W along the wall): 90 deg holding face toward the wall at z HOLD_Z, 30 deg lead-in on the front
  side, engagement ENGAGE past the cover's inner wall face; the outer LEDGE_CHAMFER of the holding face is a 45 deg chamfer so the
  flat ledge printed over air (bracket prints wall face down) is only ~1.05 mm.
- WINDOW (cover, per straight side): WIN_W x (WIN_TOP_Z - window bottom) through the side wall, top WIN_TOP_Z = 1.5 mm under the
  rim (that 1.5 mm lip holds the tooth). The cover prints front face down, so the window top is an 8 mm bridge.
- Remaining lock-rib piece on each side kept (location / anti-rattle), 0.3 off the wall as in v14.
Clip position per type and side: the v14 lock-rib piece (ribs_split) whose centre is nearest the motor centre (y 84.5); the tooth
and window are centred on that piece, the finger root points away from the relief.

Run: bash scripts/run_all_v15.sh  (pinrose_v15.py -> checks_v15.py -> render_v15.py -> step_v15.py -> print/1_unit_v15)
"""
import json
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v9 as P9
import pinrose_v10 as P10
import pinrose_v12 as P12
import pinrose_v14 as P14
from pinrose_v7 import side_frames
from pinrose_v2 import U, D, prism, save, RIM_Z, AXIS_X, REF

# ============================== v15 PARAMETERS ==============================
TYPES, COUNTS, LABEL = P14.TYPES, P14.COUNTS, P14.LABEL
MATERIAL = "PETG (all parts)"
E_PETG = 2000.0          # MPa, printed PETG along the layers (datasheets 1.9-2.1 GPa)
EPS_MAX = 0.015          # allowed strain at full (stop) deflection
MU = 0.25                # PETG on PETG
PLATE_CLR = P14.PLATE_CLR          # 0.25 plate edge <-> cover inner wall (now all round)
RIB_WALL_CLR = P14.RIB_WALL_CLR    # 0.3
# ---- clip (bracket)
CLIP_L = 24.0            # spring length root -> free end
CLIP_T = 2.6             # spring width in the plate plane (bending thickness)
CLIP_Z0 = 45.0           # finger bottom (plate is z 47..50): finger 5.0 tall
SLOT_G = 2.1             # slot behind the finger (free travel of the tip)
STOP_G = 1.55            # stop land behind the tooth: max tooth travel = ENGAGE + 0.35
END_CUT = 1.2            # cut across the plate edge at the free end
TOOTH_W = 6.0            # tooth length along the wall, flush with the free end
ENGAGE = 1.2             # tooth tip past the cover's inner wall face
LEDGE_CHAMFER = 0.4      # 45 deg chamfer at the outer edge of the holding face (flat ledge = ENGAGE + PLATE_CLR - this)
LEAD_DEG = 30.0          # lead-in ramp angle to the insertion direction
RAMP_START = 0.15        # ramp starts this far out from the finger edge (inside the wall line: never touches)
PLAY_Z = 0.2             # holding face <-> window top (PETG + bridge sag)
# ---- window (cover)
WIN_W = 8.0
WIN_TOP_Z = 48.5         # lip 1.5 mm to the rim (z 50)
WIN_BOT_CLR = 0.3        # window bottom under the tooth bottom
# derived tooth / window heights
HOLD_Z = WIN_TOP_Z - PLAY_Z
TIP_Z = HOLD_Z - LEDGE_CHAMFER
TOOTH_PROT = ENGAGE + PLATE_CLR                     # tooth tip beyond the finger edge
TOOTH_Z0 = TIP_Z - (TOOTH_PROT - RAMP_START) / np.tan(np.radians(LEAD_DEG))
WIN_BOT_Z = TOOTH_Z0 - WIN_BOT_CLR
MOTOR_C = None           # set in build() from the motor placeholder
# ============================================================================
OUT = V.HERE / "out_v15"
OUT.mkdir(exist_ok=True)
P10.NOTCH_CLR = P14.NOTCH_CLR
P6.inplane_snap = lambda rim, ys: ([], [], [])     # v15: no v6 snaps (finger slots, bumps, grooves) at the round end
P6.D = lambda a, *bs: V.D(a, *bs) if bs else a     # (manifold difference needs >= 2 meshes; the snap cut list is now empty)


def clip_numbers():
    """cantilever, load at the tooth centre a = CLIP_L - TOOTH_W/2 from the root."""
    a = CLIP_L - TOOTH_W / 2
    h = RIM_Z - CLIP_Z0
    I_ = h * CLIP_T ** 3 / 12
    k = 3 * E_PETG * I_ / a ** 3
    eps = lambda d: 1.5 * CLIP_T * d / a ** 2
    tip = lambda d: d * (1 + 1.5 * (CLIP_L - a) / a)
    ta = np.tan(np.radians(LEAD_DEG))
    P_in = k * ENGAGE
    W_in = P_in * (MU + ta) / (1 - MU * ta)
    d_eps = EPS_MAX * a ** 2 / (1.5 * CLIP_T)
    # holding: 90 deg face -> no cam-out; limits = tooth shear at the finger edge, lip shear (2 planes) and lip bending
    tooth_h = HOLD_Z - TOOTH_Z0
    tau_x = 15.0           # MPa, PETG shear across layers (conservative)
    F_tooth = TOOTH_W * tooth_h * tau_x
    lip_h = RIM_Z - WIN_TOP_Z
    F_lip_shear = 2 * lip_h * P6.WALL_T * tau_x
    sig = 40.0             # MPa, PETG along the layers (lip spans along the wall, in-layer)
    F_lip_bend = 8 * sig * (P6.WALL_T * lip_h ** 2 / 6) / WIN_W     # fixed-fixed beam, centre load: M = P L / 8
    return dict(finger_mm=dict(length=CLIP_L, width_bending=CLIP_T, height=h, tooth_centre_from_root=a),
                material=MATERIAL, E_MPa=E_PETG, engagement_mm=ENGAGE, flat_holding_face_past_wall_mm=round(ENGAGE - LEDGE_CHAMFER, 2),
                release_travel_to_stop_mm=STOP_G, release_travel_minus_engagement_mm=round(STOP_G - ENGAGE, 2),
                tip_deflection_at_stop_mm=round(tip(STOP_G), 2), slot_mm=SLOT_G,
                strain_at_engagement_pct=round(100 * eps(ENGAGE), 2), strain_at_stop_pct=round(100 * eps(STOP_G), 2),
                deflection_for_1p5pct_strain_mm=round(d_eps, 2),
                spring_rate_N_per_mm=round(k, 2), spring_force_at_engagement_N=round(P_in, 1), spring_force_at_stop_N=round(k * STOP_G, 1),
                push_on_force_per_clip_N=round(W_in, 1), push_on_force_unit_N=round(2 * W_in, 1),
                release_press_per_tooth_N=round(k * (ENGAGE + 0.05), 1),
                holding_face="90 deg (no cam-out); outer %.1f mm chamfered 45 deg for printing" % LEDGE_CHAMFER,
                hold_tooth_shear_N=round(F_tooth, 0), hold_lip_shear_N=round(F_lip_shear, 0), hold_lip_bending_N=round(F_lip_bend, 0),
                hold_per_clip_N=round(min(F_tooth, F_lip_shear, F_lip_bend), 0))


def clip_geom(f, s_c, sgn):
    """local side frame (p_in, n inward, t) -> plan polygons of the clip on one side. sgn = direction root -> free end."""
    fr = (np.asarray(f["p_in"], float), np.asarray(f["n"], float), np.asarray(f["t"], float))
    s_free = s_c + sgn * TOOTH_W / 2
    s_root = s_free - sgn * CLIP_L
    s_end = s_free + sgn * END_CUT
    lo, hi = sorted([s_root, s_free])
    w0 = PLATE_CLR; w1 = w0 + CLIP_T; w2 = w1 + SLOT_G; wst = w1 + STOP_G
    t_lo, t_hi = sorted([s_c - TOOTH_W / 2, s_c + TOOTH_W / 2])
    e_lo, e_hi = sorted([s_free, s_end])
    finger = P14.lpoly(fr, lo, hi, w0, w1)
    slot = P14.lpoly(fr, *sorted([s_root, s_end]), w1, w2)
    stop = P14.lpoly(fr, t_lo, t_hi, wst, w2 + 0.01)
    endc = P14.lpoly(fr, e_lo, e_hi, -1.0, w2)
    # plate cut as separate rectangles (overlapping prisms; a shapely difference left non-volume slivers)
    if sgn > 0:
        slot_a = P14.lpoly(fr, s_root - 0.01, t_lo + 0.01, w1, w2)
    else:
        slot_a = P14.lpoly(fr, t_hi - 0.01, s_root + 0.01, w1, w2)
    slot_t = P14.lpoly(fr, t_lo, t_hi, w1, wst)
    plate_cut = [slot_a, slot_t, P14.lpoly(fr, e_lo - 0.01, e_hi, -1.0, w2)]
    under_cut = P14.lpoly(fr, min(s_root, s_end) - 0.5, max(s_root, s_end) + 0.5, -1.0, w2 + 0.5)    # below the plate
    zone = P14.lpoly(fr, min(s_root, s_end), max(s_root, s_end), -P6.WALL_T, w2)
    window = P14.lpoly(fr, s_c - WIN_W / 2, s_c + WIN_W / 2, -P6.WALL_T - 1.0, 0.5)
    return dict(fr=fr, s_c=s_c, sgn=sgn, s_free=s_free, s_root=s_root, s_end=s_end, finger=finger, slot=slot, stop=stop, endc=endc,
                plate_cut=plate_cut, under_cut=under_cut, zone=zone, window=window, tooth_s=(t_lo, t_hi))


def tooth_profile():
    """(w_in, z) - w_in measured inward from the cover's inner wall face; the finger edge is at w_in = PLATE_CLR."""
    e = PLATE_CLR
    return [(e + 0.3, TOOTH_Z0), (e - RAMP_START, TOOTH_Z0), (e - TOOTH_PROT, TIP_Z), (e - TOOTH_PROT + LEDGE_CHAMFER, HOLD_Z), (e + 0.3, HOLD_Z)]


def tooth_mesh(g):
    return P14.wz_prism(g["fr"], tooth_profile(), *g["tooth_s"])


def finger_ext_mesh(g):
    return prism(g["finger"], CLIP_Z0, RIM_Z - V.BRACKET_T + 0.01)


def window_mesh(g):
    return prism(g["window"], WIN_BOT_Z, WIN_TOP_Z)


def build():
    global MOTOR_C
    parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    F = side_frames(out1, in1)
    MOTOR_C = ph["motor"].bounds.mean(0)[:2]
    log = dict(v6_snaps_removed_at_y=log6["snap_y"], motor_centre_xy=np.round(MOTOR_C, 3).tolist())
    log["params"] = dict(material=MATERIAL, CLIP_L=CLIP_L, CLIP_T=CLIP_T, CLIP_Z0=CLIP_Z0, SLOT_G=SLOT_G, STOP_G=STOP_G, END_CUT=END_CUT,
                         TOOTH_W=TOOTH_W, ENGAGE=ENGAGE, LEDGE_CHAMFER=LEDGE_CHAMFER, LEAD_DEG=LEAD_DEG, PLAY_Z=PLAY_Z,
                         WIN=[WIN_W, round(WIN_TOP_Z - WIN_BOT_Z, 3)], WIN_Z=[round(WIN_BOT_Z, 3), WIN_TOP_Z], HOLD_Z=HOLD_Z,
                         TOOTH_Z=[round(TOOTH_Z0, 3), HOLD_Z], PLATE_CLR=PLATE_CLR, RIB_WALL_CLR=RIB_WALL_CLR, TYPES=TYPES, COUNTS=COUNTS,
                         clip_place="v14 lock-rib piece nearest the motor centre, per side; tooth + window centred on it, root away from the relief")
    log["clip_numbers"] = clip_numbers()
    cover6 = parts["cover"]                        # v6 cover WITHOUT the snap grooves
    brc6 = parts["bracket"]                        # v6 bracket WITHOUT the snap fingers/bumps
    floor_free = P12.free_region(cover6, V.FLOOR_T + 0.3, in1.buffer(-1.0))
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    v6ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    v6ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in v6ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    log["v6_rib_bottom_z"] = round(zr0, 3)
    gate = P14.gate_plan()
    covers, brackets, types, chans = {}, {}, {}, {}
    for tn, tau in TYPES.items():
        ends, q, d = P14.end_data(F, tn)
        rec = {}
        rel = unary_union([P14.relief_plan(r) for r in ends.values()]).intersection(out1.buffer(5.0))
        notch_plans = [r["E"].notch_plan() for r in ends.values()]
        for k, r in ends.items():
            e = r["E"]
            sr = e.side_report()
            for x in ("short_edge", "insertion_short_edge_mm", "insertion_long_edge_mm", "rule_17tan_plus8_mm"):
                sr.pop(x, None)
            sr.update(front_view=e.f["front_name"], insertion_centreline_past_inner_face_mm=round(r["a_end"] - r["a_in_c"], 2),
                      corner_insertion_past_inner_face_mm=[round(r["a_end"] - r["a_edges"][1], 2), round(r["a_end"] - r["a_edges"][0], 2)],
                      corner_insertion_past_outer_face_mm=sorted([round(r["a_end"] - e.a_out(P14.CH_W / 2), 2), round(r["a_end"] - e.a_out(-P14.CH_W / 2), 2)]),
                      lengthened_for_short_corner=r["extended"],
                      relief_depth_past_inner_face_on_centreline_mm=round(r["a_end"] + P14.REL_END - r["a_in_c"], 2))
            rec[e.f["front_name"]] = sr
        # ---------------------------------------------- wall screw 2 (v14 rule)
        def scr_ok(y):
            return Point(AXIS_X, y).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel) >= P14.SCREW_RELIEF_MIN
        if scr_ok(P14.SCREW2_Y_PREF):
            y2 = P14.SCREW2_Y_PREF
        else:
            cand = [y for y in np.arange(40.0, 140.0, 0.25) if abs(y - V.WALL_SCREW_Y[0]) >= P14.SCREW1_MIN_DY and abs(y - V.GATE_Y) >= 8.0
                    and scr_ok(y) and in1.buffer(-2.0).contains(Point(AXIS_X, y).buffer(V.WALL_SCREW_CSK_D / 2))]
            y2 = float(min(cand, key=lambda y: abs(y - P14.SCREW2_Y_PREF)))
        scr2 = Point(AXIS_X, y2)
        wall_scr = dict(y1=V.WALL_SCREW_Y[0], y2=y2, moved=bool(y2 != P14.SCREW2_Y_PREF),
                        csk_rim_to_relief_mm=[round(Point(AXIS_X, yy).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel), 2) for yy in (V.WALL_SCREW_Y[0], y2)])
        # ---------------------------------------------- lock-rib pieces (v14 split) -> clip at the piece nearest the motor centre
        rem, add, rib_log, clips = [], [], {}, {}
        for r in v6ribs:
            side = "xneg" if r.centroid.x < AXIS_X else "xpos"
            f = F[side]
            T = np.c_[f["t"], -f["n"]]
            loc = Polygon((np.asarray(r.exterior.coords) - f["p_in"]) @ T)
            loc = affinity.translate(loc, 0, -RIB_WALL_CLR - loc.bounds[3])
            g = P14.relief_plan(ends[side]).intersection(out1.buffer(5.0))
            rl = Polygon((np.asarray(g.exterior.coords) - f["p_in"]) @ T).intersection(sbox(-200, -30, 200, 2))
            s0, s1 = loc.bounds[0], loc.bounds[2]
            rs0, rs1 = (rl.bounds[0], rl.bounds[2]) if not rl.is_empty else (0.5 * (s0 + s1),) * 2
            pieces = {}
            for name, win, sgn in (("round_end", (s0, s0 + P14.RIB_PIECE_L), -1), ("tip", (s1 - P14.RIB_PIECE_L, s1), 1)):
                pc = loc.intersection(sbox(win[0], -50, win[1], 50)).minimum_rotated_rectangle

                def ok_at(sh):
                    qq = affinity.translate(pc, sgn * sh, 0)
                    side_ok = qq.bounds[2] <= rs0 if sgn < 0 else qq.bounds[0] >= rs1
                    return (rl.is_empty or qq.distance(rl) >= P14.RIB_GAP) and side_ok
                if ok_at(0.0):
                    sh = 0.0
                else:
                    lo_, hi_ = 0.0, 80.0
                    for _ in range(60):
                        mid = (lo_ + hi_) / 2
                        lo_, hi_ = (lo_, mid) if ok_at(mid) else (mid, hi_)
                    sh = hi_
                pc2 = affinity.translate(pc, sgn * sh, 0)
                pcc = P9.to_cover_poly(f, pc2)
                sc = 0.5 * (pc2.bounds[0] + pc2.bounds[2])
                pieces[name] = dict(poly=pcc, s=[pc2.bounds[0], pc2.bounds[2]], s_c=sc, sgn_to_relief=(1 if sgn < 0 else -1),
                                    d_motor=float(np.linalg.norm(np.asarray(pcc.centroid.coords[0]) - MOTOR_C)),
                                    gap_to_relief_mm=(round(pc2.distance(rl), 2) if not rl.is_empty else None))
            pick = min(pieces, key=lambda k_: pieces[k_]["d_motor"])
            pk = pieces[pick]
            cg = clip_geom(f, pk["s_c"], pk["sgn_to_relief"])
            clips[f["front_name"]] = cg
            plog = {}
            for name, pc_ in pieces.items():
                e_ = dict(s=np.round(pc_["s"], 2).tolist(), y_cover=np.round([pc_["poly"].bounds[1], pc_["poly"].bounds[3]], 2).tolist(),
                          centre_to_motor_centre_mm=round(pc_["d_motor"], 2), gap_to_relief_mm=pc_["gap_to_relief_mm"])
                if name == pick:
                    e_["became_the_clip"] = True
                elif pc_["poly"].distance(cg["zone"]) < 1.0:
                    e_["dropped_clash_with_clip"] = True
                else:
                    add.append(trimesh.convex.convex_hull(prism(pc_["poly"], zr0, z_in + 0.3).vertices))
                    e_["kept"] = True
                plog[name] = e_
            rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
            # clip report (local s from the side middle, + toward the tip)
            IS = P14.inner_straight(in1)[side]
            si = sorted([float(np.dot(np.asarray(p_) - f["p_in"], f["t"])) for p_ in IS])
            notch = ends[side]["E"]
            win_s = (pk["s_c"] - WIN_W / 2, pk["s_c"] + WIN_W / 2)
            zs = sorted([cg["s_root"], cg["s_end"]])
            rib_log[f["front_name"]] = dict(
                v6_rib_s=np.round([s0, s1], 2).tolist(), relief_s=np.round([rs0, rs1], 2).tolist(), pieces=plog,
                clip=dict(at_piece=pick, tooth_window_centre_s=round(pk["s_c"], 2), root_s=round(cg["s_root"], 2), free_end_s=round(cg["s_free"], 2),
                          root_toward=("the tip" if cg["s_root"] > cg["s_free"] else "the round end"),
                          window_s=np.round(win_s, 2).tolist(), clip_zone_s=np.round(zs, 2).tolist(),
                          window_centre_y_cover=round(float((np.asarray(f["p_in"]) + np.asarray(f["t"]) * pk["s_c"])[1]), 2),
                          zone_to_relief_mm=round(float(cg["zone"].distance(rel)), 2),
                          window_to_notch_mm_along_wall=round(float(min(abs(win_s[0] - notch.s1), abs(notch.s0 - win_s[1]))
                                                                    if (win_s[0] > notch.s1 or win_s[1] < notch.s0) else -1.0), 2),
                          window_to_notch_plan_mm=round(float(cg["window"].distance(unary_union(notch_plans))), 2),
                          zone_margin_to_inner_straight_end_mm=round(min(zs[0] - si[0], si[1] - zs[1]), 2),
                          window_margin_to_inner_straight_end_mm=round(min(win_s[0] - si[0], si[1] - win_s[1]), 2)))
        stiff = [prism(p, z_in - h, z_in + 0.3) for p, h in P9.stiffener_polys()]
        for sx in (-1, 1):
            tr = sbox(AXIS_X + sx * P14.TIP_RIB_X[0], P14.TIP_RIB_Y[0], AXIS_X + sx * P14.TIP_RIB_X[1], P14.TIP_RIB_Y[1]).intersection(in1.buffer(-1.0, join_style="mitre"))
            if tr.area > 5.0:
                stiff.append(prism(tr.minimum_rotated_rectangle if tr.geom_type != "Polygon" else tr, z_in - P14.TIP_RIB_H, z_in + 0.3))
        web = sbox(AXIS_X - P14.WEB_HALF_W, P14.WEB_Y[0], AXIS_X + P14.WEB_HALF_W, P14.WEB_Y[1]).intersection(in1.buffer(-1.0))
        web = web.difference(rel.buffer(0.5)).difference(scr2.buffer(P14.SCREW_ACCESS_R))
        web = web.buffer(-0.05, join_style="mitre").buffer(0.05, join_style="mitre").simplify(0.01)
        stiff += [m for m in (prism(g, z_in - P14.WEB_H, z_in + 0.3) for g in getattr(web, "geoms", [web]) if g.area > 5.0) if m.is_volume]
        bad = [(i, np.round(m.bounds, 1).tolist()) for i, m in enumerate(add + stiff) if not m.is_volume]
        assert not bad, (tn, bad)
        ring = in1.buffer(3.0, join_style="mitre").difference(in1.buffer(-PLATE_CLR, join_style="mitre"))
        keep = [prism(g, zr0 - 1, RIM_Z + 1) for g in getattr(ring, "geoms", [ring]) if g.area > 0.01]
        acc = [prism(Point(AXIS_X, yy).buffer(P14.SCREW_ACCESS_R, 64), zr0 - 8, z_in - 0.6) for yy in (V.WALL_SCREW_Y[0], y2)]
        scr_cuts = []
        if y2 != P14.SCREW2_Y_PREF:
            cone = trimesh.creation.cone(radius=V.WALL_SCREW_CSK_D / 2 + 1.0, height=V.WALL_SCREW_CSK_D / 2 + 1.0, sections=64)
            cone.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
            cone.apply_translation([AXIS_X, y2, z_in - 1.0])
            scr_cuts = [V.b2t(V.zcyl(AXIS_X, y2, V.WALL_SCREW_D, z_in - 1, RIM_Z + 1)), cone]
        fill95 = [prism(Point(AXIS_X, V.WALL_SCREW_Y[1]).buffer(V.WALL_SCREW_CSK_D / 2 + 1.5), z_in, RIM_Z)] if y2 != P14.SCREW2_Y_PREF else []
        relief = [prism(g, zr0 - 2, RIM_Z + 1) for g in getattr(rel, "geoms", [rel])]
        clip_cuts = []
        for cg in clips.values():
            clip_cuts += [prism(pc_, z_in - 1.0, RIM_Z + 1) for pc_ in cg["plate_cut"]]
            clip_cuts.append(prism(cg["under_cut"], zr0 - 2, z_in))
        clip_adds = [m for cg in clips.values() for m in (finger_ext_mesh(cg), tooth_mesh(cg))]
        bad = [(i, np.round(m.bounds, 1).tolist()) for i, m in enumerate(relief + scr_cuts + keep + acc + clip_cuts + clip_adds) if not m.is_volume]
        assert not bad, (tn, "non-volume tools", bad)
        brf = D(brf6, *[tf(m) for m in rem])
        brf = U(brf, *[tf(m) for m in add + stiff + fill95])
        brf = D(brf, *[tf(m) for m in relief + scr_cuts + keep + acc + clip_cuts])
        brf = U(brf, *[tf(m) for m in clip_adds])
        brc_tmp = brf.copy(); brc_tmp.apply_transform(M)
        bfree = P12.free_region(brc_tmp, z_in - 0.3, in1.buffer(-1.5),
                                keep_out=[rel.buffer(1.0), scr2.buffer(P14.SCREW_ACCESS_R + 1.0), Point(AXIS_X, V.WALL_SCREW_Y[0]).buffer(P14.SCREW_ACCESS_R + 1.0),
                                          *[cg["zone"].buffer(1.5) for cg in clips.values()]])
        cands_b = [(AXIS_X + dx, y) for y in list(np.arange(30.0, 80.0, 1.0)) + list(np.arange(140.0, 95.0, -1.0)) for dx in np.arange(-24.0, 24.1, 2.0)]
        cands_b.sort(key=lambda c: abs(c[0] - AXIS_X) * 0.5 + abs(c[1] - 45.0) * 0.1)
        bg, bc = P12.place_label(LABEL[tn], P12.LBL_H_BRACKET, bfree, cands_b, mirror_x=True)
        brf = U(brf, *[tf(m) for m in P12.label_prisms(bg, z_in - P12.LBL_PROUD, z_in + P12.LBL_SINK)])
        bb = brf.split(only_watertight=False)
        dropped = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
        brf = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
        brc = brf.copy(); brc.apply_transform(M)
        brackets[tn] = (brf, brc)
        # ---------------------------------------------- cover: v6 shell (no grooves) + notches + 2 windows + label
        cuts = [prism(pl, RIM_Z - P14.NOTCH_D, RIM_Z + 1) for pl in notch_plans]
        cuts += [window_mesh(cg) for cg in clips.values()]
        cov = D(cover6, *cuts)
        cands_l = [(AXIS_X, y) for y in np.arange(125.0, 100.0, -0.5)]
        lg, lc = P12.place_label(LABEL[tn], P12.LBL_H_COVER, floor_free, cands_l)
        cov = U(cov, *P12.label_prisms(lg, V.FLOOR_T - P12.LBL_SINK, V.FLOOR_T + P12.LBL_PROUD))
        covers[tn] = cov
        chans[tn] = dict(q=q.tolist(), d=d.tolist(), y2=y2,
                         ends={k: dict(c0=r["E"].c0.tolist(), din=r["E"].din.tolist(), e=r["E"].e.tolist(), a_end=r["a_end"], front=r["E"].f["front_name"])
                               for k, r in ends.items()},
                         clips={sd: dict(p_in=cg["fr"][0].tolist(), n=cg["fr"][1].tolist(), t=cg["fr"][2].tolist(), s_c=cg["s_c"], sgn=cg["sgn"],
                                         s_root=cg["s_root"], s_free=cg["s_free"], s_end=cg["s_end"]) for sd, cg in clips.items()})
        types[tn] = dict(tau=tau, label=LABEL[tn], units=COUNTS[tn], d=np.round(d, 5).tolist(), unit_centre_M=np.round(q, 3).tolist(),
                         left_right_channel_line_offset_mm=round(P14.line_offset(F, tn), 4),
                         notch_shift=P14.notch_shift_report(F, tn, in1),
                         channel_end_gap_mm=round(float(P14.channel_end_plan(ends["xneg"]).distance(P14.channel_end_plan(ends["xpos"]))), 2),
                         wall_screws=wall_scr, closure="2 printed in-plane clips (one per straight side) into 2 windows; no screws",
                         clips={sd: x["clip"] for sd, x in rib_log.items()},
                         cover_label_centre=list(map(float, lc)), bracket_label_centre=list(map(float, bc)),
                         bracket_islands_dropped_mm3=dropped, ribs_split=rib_log, sides=rec)
        print(tn, "built", {sd: (x["clip"]["at_piece"], x["clip"]["tooth_window_centre_s"]) for sd, x in rib_log.items()}, flush=True)
    log["types"] = types
    return parts, ph, M, covers, brackets, chans, F, log, (out0, in0, out1, in1)


def export(parts, ph, covers, brackets, chans, F, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        if n in ("cover", "bracket"):
            continue
        save(m, asm / f"{n}.stl")
    save(parts["cover"], asm / "cover_base_v6_nosnap.stl")
    for tn in TYPES:
        save(covers[tn], asm / f"cover_{tn}.stl")
        save(covers[tn], OUT / f"cover_{tn}.stl")
        brf, brc = brackets[tn]
        save(brc, asm / f"bracket_{tn}.stl")
        save(brf, OUT / f"pinruswall_{tn}.stl")
        ends, _, _ = P14.end_data(F, tn)
        for k, r in ends.items():
            save(P14.channel_end_mesh(r, a_out=-40.0), asm / f"channel_{tn}_{r['E'].f['front_name']}.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    s = parts["strap"].copy()
    s.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    s.apply_translation(-s.bounds[0])
    save(s, OUT / "motor_strap_v15.stl")
    (OUT / "chans.json").write_text(json.dumps(chans, indent=1, default=float))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


def clip_from_json(c):
    f = dict(p_in=c["p_in"], n=c["n"], t=c["t"])
    return clip_geom(f, c["s_c"], c["sgn"])


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, _ = build()
    export(parts, ph, covers, brackets, chans, F, log)
    for tn in TYPES:
        for n, m in ((f"cover_{tn}", covers[tn]), (f"bracket_{tn}", brackets[tn][1])):
            print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps(log["clip_numbers"], indent=1))
    print(json.dumps({tn: ty["clips"] for tn, ty in log["types"].items()}, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
