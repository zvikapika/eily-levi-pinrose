"""Pinrose unit v17 = v16 + types +45 and +50, and the WHOLE channel end >= 5 mm inside the cover in ALL types (Eily, Dec 14:
"OK, do also 50 (and 45), but the channel must go in at least 5 mm inside - ALL of it - in all the angles.").

v16 is kept as is (2 PETG side clips 2.6 + windows, 2 v6 arc snaps at y 19.25, channel = ONE straight line through M, open
U-notches 0.5 play, v7-style bracket reliefs, wall screws, labels, straps, ring). v17 changes:
1. TYPES: 9 = 0, +12, -14, +25, -27, +38, -40, +45, +50 (same sign: +tau = unit turned counter-clockwise seen from the front with
   the channel horizontal). Each type has its own cover + bracket (type label inside both).
2. INSERTION RULE (all 9): every point of the straight-cut 17 x 17 channel end face lies >= INS_MIN (5.0) inside the cover's REAL
   inner wall outline, measured along the channel axis (lines at 35 offsets across the 17 mm, first entry into the inner outline
   polygon - straight side or arc). Per side: a_end = max(centre + CH_IN (10, v16), deepest-corner entry + INS_MIN + INS_CLR (0.5)),
   i.e. centreline insertion = max(10, 5 + 8.5 tan(inc) + 0.5). The bracket relief follows (v7 style: 17 + 2 x (0.5 play + 1.0)
   = 20 square to the channel, 0.5 past the end face = "10.5" at the 10 mm types, deeper where the channel goes deeper).
3. NOTCHES that run past the straight side onto the arc (+50: the steep side; +45 checked): the open U simply continues - the notch
   is cut from where its faces enter the REAL outer outline to past where they leave the REAL inner outline (v14 used the straight
   lines, which is the same on the straight part), faces parallel to the channel, 0.5 play, 17.5 deep.
4. Lock-rib pieces that no longer fit on the straight part (pushed off it by a wide relief) are moved to the free straight length on
   the other side of the clip (logged per type, never silently).
Arc snaps / side clips stay at their v16 places; their clearances to the new notches / reliefs are checked and reported per type.

Run: bash scripts/run_all_v17.sh  (pinrose_v17.py -> checks_v17.py -> closure_v17.py -> render_v17.py -> step_v17.py -> print/1_unit_v17)
"""
import json
import shutil
import numpy as np
import trimesh
from shapely.geometry import LineString
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v10 as P10
import pinrose_v12 as P12
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
from pinrose_v2 import save, REF

# ============================== v17 PARAMETERS ==============================
NEW_TYPES = {"p45": 45.0, "p50": 50.0}
NEW_LABEL = {"p45": "+45", "p50": "+50"}
NEW_COUNTS = {"p45": 0, "p50": 0}          # quantities not given yet for the 2 new types (the v16 7-type counts are unchanged)
INS_MIN = 5.0                              # Eily: the WHOLE channel end >= 5 mm inside the inner wall
INS_CLR = 0.5                              # + length tolerance of a hand-cut channel -> designed min corner insertion 5.5
CH_IN = P14.CH_IN                          # 10 (v16 centreline insertion, kept as the minimum)
N_OFF = 35                                 # offsets across the 17 mm end face for the real-outline entry
RELOC_GAP = 3.0                            # relocated lock-rib piece <-> clip zone (along the wall)
SNAP_Y0 = 19.25                            # v6 / v16 arc-snap place (widest point of the arc)
SNAP_Y_MIN = 5.0                           # lowest place an arc snap may move to (toward the round end) before it is dropped
SNAP_MIN = 3.0                             # arc-snap zone <-> notch / relief / side-clip zone / wire gate (v16 check limit)
LABEL_SNAP_KEEP = 3.0                      # bracket type label keeps this far off every possible arc-snap place
# ============================================================================
for _d, _n in ((P10.TYPES, NEW_TYPES), (P10.COUNTS, NEW_COUNTS), (P12.LABEL, NEW_LABEL)):
    _d.update(_n)                          # same dict objects as P14/P15/P16.TYPES, COUNTS, LABEL
TYPES, COUNTS, LABEL = P15.TYPES, P15.COUNTS, P15.LABEL
assert TYPES is P10.TYPES and LABEL is P12.LABEL and len(TYPES) == 9
OUT = V.HERE / "out_v17"
OUT.mkdir(exist_ok=True)
IN1, OUT1 = P16.outlines()                 # real inner outline + outer (inner grown by the 1.6 wall)
SNAP_ZONES_ALL = [P16.snap_geom(IN1, float(y))[sd]["zone"] for y in np.arange(SNAP_Y_MIN, SNAP_Y0 + 0.01, 1.0) for sd in ("right", "left")]


def enter_a(poly, p, d, L=250.0):
    """parameter a where the line p + a d (coming from a = -L) first enters poly."""
    g = LineString([p - d * L, p + d * L]).intersection(poly)
    pts = [c for gg in getattr(g, "geoms", [g]) for c in gg.coords]
    return min(float(np.dot(np.asarray(c) - p, d)) for c in pts)


def leave_wall_a(poly_out, poly_in, p, d):
    """(a where the line enters the outer outline, a where it enters the inner outline)."""
    return enter_a(poly_out, p, d), enter_a(poly_in, p, d)


def real_corner_entries(e, h=P14.CH_W / 2, n=N_OFF):
    """offset -> a of the first entry into the REAL inner outline, for lines across the end face."""
    return {round(float(s), 4): enter_a(IN1, e.c0 + e.e * s, e.din) for s in np.linspace(-h, h, n)}


def end_data_v17(F, tn):
    """v14 end_data with the v17 insertion rule (real inner outline, whole end face >= INS_MIN + INS_CLR inside)."""
    tau = TYPES[tn]
    d, nrm = P10.dirs(tau)
    h = P14.CH_W / 2
    q = P14.unit_centre(F)
    res = {}
    for k, f in F.items():
        e = P10.End(f, q, d, nrm)
        a_c = e.a_in(0.0)
        ent = real_corner_entries(e)
        a_deep = max(ent.values())
        a_edges = sorted([e.a_in(h), e.a_in(-h)])
        a_end = max(a_c + CH_IN, a_deep + INS_MIN + INS_CLR)
        res[k] = dict(E=e, a_end=a_end, a_in_c=a_c, a_edges=a_edges, a_entry_real=ent, a_deep_real=a_deep,
                      extended=bool(a_end > a_c + CH_IN + 1e-6))
    return res, q, d


def notch_plan_v17(self):
    """open U-notch: from where its faces enter the real outer outline to past where they enter the real inner outline (+3 both
    ways, as v14); identical to v14 on the straight part, continues onto the arc where the opening runs past the straight side."""
    h = P14.CH_W / 2 + P14.NOTCH_CLR
    av = [self.a_out(h), self.a_out(-h), self.a_in(h), self.a_in(-h)]
    for s in (h, -h):
        av += list(leave_wall_a(OUT1, IN1, self.c0 + self.e * s, self.din))
    return self.poly(min(av) - 3.0, max(av) + 3.0, -h, h)


P14.end_data = end_data_v17
P10.End.notch_plan = notch_plan_v17


def opening_report(F, tn):
    """per side: incidence, notch opening along the outer surface (arc length on the real outer outline, incl. the 0.5 play),
    how far it runs past the end of the outer straight side, insertion numbers on the real inner outline."""
    ends, q, d = end_data_v17(F, tn)
    out = {}
    for k, r in ends.items():
        e, f = r["E"], F[k]
        npl = e.notch_plan()
        cut = OUT1.exterior.intersection(npl)
        L_out = float(cut.length)
        a_seg, b_seg = (np.asarray(x, float) for x in f["outer_seg"])
        so = sorted([float(np.dot(a_seg - f["p_out"], f["t"])), float(np.dot(b_seg - f["p_out"], f["t"]))])
        pts = np.asarray([c for g in getattr(cut, "geoms", [cut]) for c in g.coords])
        s_pts = (pts - f["p_out"]) @ f["t"]
        past = max(0.0, so[0] - float(s_pts.min()), float(s_pts.max()) - so[1])
        ent = r["a_entry_real"]
        corner = {s: r["a_end"] - a for s, a in ent.items()}
        out[f["front_name"]] = dict(
            incidence_deg=round(e.inc, 2),
            notch_opening_along_outer_surface_mm=round(L_out, 2),
            notch_opening_along_outer_line_s=[round(float(s_pts.min()), 2), round(float(s_pts.max()), 2)],
            outer_straight_s=[round(so[0], 2), round(so[1], 2)],
            notch_runs_past_straight_end_onto_arc_mm=round(past, 2),
            centreline_insertion_mm=round(r["a_end"] - r["a_in_c"], 2),
            rule_5_plus_8p5tan_plus_0p5_mm=round(INS_MIN + 8.5 * np.tan(np.radians(e.inc)) + INS_CLR, 2),
            min_corner_insertion_real_outline_mm=round(min(corner.values()), 3),
            max_corner_insertion_real_outline_mm=round(max(corner.values()), 3),
            insertion_raised_above_10=bool(r["extended"]),
            a_end_from_outer_line=round(r["a_end"], 3))
    return out


def _build15():
    """= pinrose_v15.build (copied) with ONE change (v17): a lock-rib piece that the relief pushes off the inner straight side is
    not left hanging past it; it moves to the free straight length on the far side of the clip (RELOC_GAP from the clip zone)."""
    from shapely.geometry import Polygon, Point, box as sbox
    from shapely.ops import unary_union
    from shapely import affinity
    import pinrose_v9 as P9
    from pinrose_v7 import side_frames
    from pinrose_v2 import U, D, prism, RIM_Z, AXIS_X
    parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    F = side_frames(out1, in1)
    P15.MOTOR_C = MOTOR_C = ph["motor"].bounds.mean(0)[:2]
    log = dict(v6_snaps_removed_at_y=log6["snap_y"], motor_centre_xy=np.round(MOTOR_C, 3).tolist())
    log["params"] = dict(material=P15.MATERIAL, CLIP_L=P15.CLIP_L, CLIP_T=P15.CLIP_T, CLIP_Z0=P15.CLIP_Z0, SLOT_G=P15.SLOT_G, STOP_G=P15.STOP_G,
                         END_CUT=P15.END_CUT, TOOTH_W=P15.TOOTH_W, ENGAGE=P15.ENGAGE, LEDGE_CHAMFER=P15.LEDGE_CHAMFER, LEAD_DEG=P15.LEAD_DEG,
                         PLAY_Z=P15.PLAY_Z, WIN=[P15.WIN_W, round(P15.WIN_TOP_Z - P15.WIN_BOT_Z, 3)], WIN_Z=[round(P15.WIN_BOT_Z, 3), P15.WIN_TOP_Z],
                         HOLD_Z=P15.HOLD_Z, TOOTH_Z=[round(P15.TOOTH_Z0, 3), P15.HOLD_Z], PLATE_CLR=P15.PLATE_CLR, RIB_WALL_CLR=P15.RIB_WALL_CLR,
                         TYPES=TYPES, COUNTS=COUNTS, RIB_RELOC_GAP=RELOC_GAP,
                         clip_place="v14 lock-rib piece nearest the motor centre (among the pieces that fit on the straight side), per side; tooth + window centred on it, root away from the relief")
    log["clip_numbers"] = P15.clip_numbers()
    cover6 = parts["cover"]
    brc6 = parts["bracket"]
    floor_free = P12.free_region(cover6, V.FLOOR_T + 0.3, in1.buffer(-1.0))
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    v6ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    v6ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in v6ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    log["v6_rib_bottom_z"] = round(zr0, 3)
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
                      corner_insertion_past_real_inner_outline_min_mm=round(r["a_end"] - r["a_deep_real"], 3),
                      corner_insertion_past_outer_face_mm=sorted([round(r["a_end"] - e.a_out(P14.CH_W / 2), 2), round(r["a_end"] - e.a_out(-P14.CH_W / 2), 2)]),
                      lengthened_for_short_corner=r["extended"],
                      relief_depth_past_inner_face_on_centreline_mm=round(r["a_end"] + P14.REL_END - r["a_in_c"], 2))
            rec[e.f["front_name"]] = sr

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
        rem, add, rib_log, clips = [], [], {}, {}
        for r in v6ribs:
            side = "xneg" if r.centroid.x < AXIS_X else "xpos"
            f = F[side]
            T = np.c_[f["t"], -f["n"]]
            loc = Polygon((np.asarray(r.exterior.coords) - f["p_in"]) @ T)
            loc = affinity.translate(loc, 0, -P15.RIB_WALL_CLR - loc.bounds[3])
            g = P14.relief_plan(ends[side]).intersection(out1.buffer(5.0))
            rl = Polygon((np.asarray(g.exterior.coords) - f["p_in"]) @ T).intersection(sbox(-200, -30, 200, 2))
            s0, s1 = loc.bounds[0], loc.bounds[2]
            rs0, rs1 = (rl.bounds[0], rl.bounds[2]) if not rl.is_empty else (0.5 * (s0 + s1),) * 2
            IS = P14.inner_straight(in1)[side]
            si = sorted([float(np.dot(np.asarray(p_) - f["p_in"], f["t"])) for p_ in IS])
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
                fits = bool(pc2.bounds[0] >= si[0] - 1e-6 and pc2.bounds[2] <= si[1] + 1e-6)     # v17
                pcc = P9.to_cover_poly(f, pc2)
                sc = 0.5 * (pc2.bounds[0] + pc2.bounds[2])
                pieces[name] = dict(poly=pcc, loc=pc2, s=[pc2.bounds[0], pc2.bounds[2]], s_c=sc, sgn_to_relief=(1 if sgn < 0 else -1), fits=fits,
                                    d_motor=float(np.linalg.norm(np.asarray(pcc.centroid.coords[0]) - MOTOR_C)),
                                    gap_to_relief_mm=(round(pc2.distance(rl), 2) if not rl.is_empty else None))
            pick = min([k_ for k_ in pieces if pieces[k_]["fits"]], key=lambda k_: pieces[k_]["d_motor"])     # v17: only pieces on the straight
            pk = pieces[pick]
            cg = P15.clip_geom(f, pk["s_c"], pk["sgn_to_relief"])
            clips[f["front_name"]] = cg
            zs = sorted([cg["s_root"], cg["s_end"]])
            plog = {}
            for name, pc_ in pieces.items():
                e_ = dict(s=np.round(pc_["s"], 2).tolist(), y_cover=np.round([pc_["poly"].bounds[1], pc_["poly"].bounds[3]], 2).tolist(),
                          centre_to_motor_centre_mm=round(pc_["d_motor"], 2), gap_to_relief_mm=pc_["gap_to_relief_mm"])
                if name == pick:
                    e_["became_the_clip"] = True
                elif not pc_["fits"]:
                    # v17: pushed off the straight side by the relief -> to the far side of the clip
                    away = 1 if 0.5 * (rs0 + rs1) < pk["s_c"] else -1
                    L_ = pc_["s"][1] - pc_["s"][0]
                    n0 = zs[1] + RELOC_GAP if away > 0 else zs[0] - RELOC_GAP - L_
                    pc3 = affinity.translate(pc_["loc"], n0 - pc_["s"][0], 0)
                    ok3 = bool(pc3.bounds[0] >= si[0] + 1.0 and pc3.bounds[2] <= si[1] - 1.0 and (rl.is_empty or pc3.distance(rl) >= P14.RIB_GAP))
                    e_["pushed_off_the_straight_side_to_s"] = np.round(pc_["s"], 2).tolist()
                    e_["inner_straight_s"] = np.round(si, 2).tolist()
                    if ok3:
                        pcc3 = P9.to_cover_poly(f, pc3)
                        add.append(trimesh.convex.convex_hull(prism(pcc3, zr0, z_in + 0.3).vertices))
                        e_.update(relocated_beyond_the_clip=True, s=np.round([pc3.bounds[0], pc3.bounds[2]], 2).tolist(),
                                  y_cover=np.round([pcc3.bounds[1], pcc3.bounds[3]], 2).tolist(),
                                  gap_to_clip_zone_mm=round(float(min(abs(pc3.bounds[0] - zs[1]), abs(zs[0] - pc3.bounds[2]))), 2),
                                  gap_to_relief_mm=(round(pc3.distance(rl), 2) if not rl.is_empty else None), kept=True)
                    else:
                        e_["dropped_no_room"] = True
                elif pc_["poly"].distance(cg["zone"]) < 1.0:
                    e_["dropped_clash_with_clip"] = True
                else:
                    add.append(trimesh.convex.convex_hull(prism(pc_["poly"], zr0, z_in + 0.3).vertices))
                    e_["kept"] = True
                plog[name] = e_
            rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
            notch = ends[side]["E"]
            win_s = (pk["s_c"] - P15.WIN_W / 2, pk["s_c"] + P15.WIN_W / 2)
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
        ring = in1.buffer(3.0, join_style="mitre").difference(in1.buffer(-P15.PLATE_CLR, join_style="mitre"))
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
        clip_adds = [m for cg in clips.values() for m in (P15.finger_ext_mesh(cg), P15.tooth_mesh(cg))]
        bad = [(i, np.round(m.bounds, 1).tolist()) for i, m in enumerate(relief + scr_cuts + keep + acc + clip_cuts + clip_adds) if not m.is_volume]
        assert not bad, (tn, "non-volume tools", bad)
        brf = D(brf6, *[tf(m) for m in rem])
        brf = U(brf, *[tf(m) for m in add + stiff + fill95])
        brf = D(brf, *[tf(m) for m in relief + scr_cuts + keep + acc + clip_cuts])
        brf = U(brf, *[tf(m) for m in clip_adds])
        brc_tmp = brf.copy(); brc_tmp.apply_transform(M)
        bfree = P12.free_region(brc_tmp, z_in - 0.3, in1.buffer(-1.5),
                                keep_out=[rel.buffer(1.0), scr2.buffer(P14.SCREW_ACCESS_R + 1.0), Point(AXIS_X, V.WALL_SCREW_Y[0]).buffer(P14.SCREW_ACCESS_R + 1.0),
                                          *[cg["zone"].buffer(1.5) for cg in clips.values()],
                                          *[q_.buffer(LABEL_SNAP_KEEP) for q_ in SNAP_ZONES_ALL]])          # v17: keep the label off every arc-snap place
        cands_b = [(AXIS_X + dx, y) for y in list(np.arange(30.0, 80.0, 1.0)) + list(np.arange(140.0, 95.0, -1.0)) for dx in np.arange(-24.0, 24.1, 2.0)]
        cands_b.sort(key=lambda c: abs(c[0] - AXIS_X) * 0.5 + abs(c[1] - 45.0) * 0.1)
        bg, bc = P12.place_label(LABEL[tn], P12.LBL_H_BRACKET, bfree, cands_b, mirror_x=True)
        brf = U(brf, *[tf(m) for m in P12.label_prisms(bg, z_in - P12.LBL_PROUD, z_in + P12.LBL_SINK)])
        bb = brf.split(only_watertight=False)
        dropped = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
        brf = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
        brc = brf.copy(); brc.apply_transform(M)
        brackets[tn] = (brf, brc)
        cuts = [prism(pl, RIM_Z - P14.NOTCH_D, RIM_Z + 1) for pl in notch_plans]
        cuts += [P15.window_mesh(cg) for cg in clips.values()]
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


def snap_place(in1, tn, F, side_name, chans_tn):
    """v17: the v6 place (y 19.25) unless that type's notch/relief/clip comes within SNAP_MIN of the snap zone on that side; then the
    snap moves toward the round end in 0.25 steps to the first clear place (logged)."""
    from shapely.ops import unary_union
    ends, _, _ = P14.end_data(F, tn)
    rel = unary_union([P14.relief_plan(r) for r in ends.values()])
    notch = unary_union([r["E"].notch_plan() for r in ends.values()])
    cz = unary_union([P15.clip_from_json(c)["zone"] for c in chans_tn["clips"].values()])
    gate = P14.gate_plan()
    for ys in np.arange(SNAP_Y0, SNAP_Y_MIN - 1e-6, -0.25):
        s = P16.snap_geom(in1, float(ys))[side_name]
        dd = dict(relief=s["zone"].distance(rel), notch=s["zone"].distance(notch), clip=s["zone"].distance(cz), gate=s["zone"].distance(gate))
        if min(dd.values()) >= SNAP_MIN:
            return float(ys), s, {k: round(v, 2) for k, v in dd.items()}
    return None, None, {k: round(v, 2) for k, v in dd.items()}


def _build16():
    """= pinrose_v16.build on the v17 v15-build, with the arc snap placed per type AND side (snap_place)."""
    from pinrose_v2 import D, U
    parts, ph, M, covers, brackets, chans, F, log, outl = _build15()
    out0, in0, out1, in1 = outl
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    ys0 = float(log.pop("v6_snaps_removed_at_y"))
    assert abs(ys0 - SNAP_Y0) < 1e-9, ys0
    log["arc_snaps"] = dict(y=ys0, place="v6 snap place: widest point of the arc, both sides (moved toward the round end only where a type's notch/relief needs it, logged per type)",
                            params=dict(FINGER_L=P16.FINGER_L, FINGER_T=P16.FINGER_T, FINGER_GAP=P16.FINGER_GAP, BUMP_P=P16.BUMP_P, BUMP_W=P16.BUMP_W,
                                        GROOVE_DEPTH=P16.GROOVE_DEPTH, GROOVE_Z=[P16.GROOVE_BOT_Z, P16.GROOVE_TOP_Z], GROOVE_CHAMFER_du_dz=list(P16.GROOVE_CH),
                                        SNAP_PLAY=P16.SNAP_PLAY, SNAP_MIN_CLEARANCE=SNAP_MIN, BUMP_PROFILE_u_z=np.round(P16.BUMP_PROFILE, 3).tolist(),
                                        GROOVE_PROFILE_u_z=np.round(P16.GROOVE_PROFILE, 3).tolist()),
                            numbers=P16.snap_numbers())
    gate = P14.gate_plan()
    for tn in TYPES:
        SN, place = {}, {}
        for sd in ("right", "left"):
            ys, s, dd = snap_place(in1, tn, F, sd, chans[tn])
            place[sd] = dict(y=ys, moved_from_v6_place_mm=(None if ys is None else round(SNAP_Y0 - ys, 2)), clearances_mm=dd,
                             status=("dropped: no clear place" if ys is None else "v6 place" if abs(ys - SNAP_Y0) < 1e-9 else "moved toward the round end"))
            if ys is not None:
                SN[sd] = s
        chans[tn]["arc_snaps"] = {sd: p["y"] for sd, p in place.items()}
        brf, brc = brackets[tn]
        under_tools = [m for s in SN.values() for m in s["under_cuts"]]
        removed = sum(float(V.I(brc, m).volume) if len(V.I(brc, m).faces) else 0.0 for m in under_tools)
        brf2 = D(brf, *[tf(m) for s in SN.values() for m in s["cuts"] + s["under_cuts"]])
        brf2 = U(brf2, *[tf(s["bump"]) for s in SN.values()])
        bb = brf2.split(only_watertight=False)
        dropped = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
        brf2 = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
        brc2 = brf2.copy(); brc2.apply_transform(M)
        brackets[tn] = (brf2, brc2)
        covers[tn] = D(covers[tn], *[s["groove"] for s in SN.values()])
        ty = log["types"][tn]
        cz = {sd: P15.clip_from_json(c)["zone"] for sd, c in chans[tn]["clips"].items()}
        cw = {sd: P15.clip_from_json(c)["window"] for sd, c in chans[tn]["clips"].items()}
        ends, _, _ = P14.end_data(F, tn)
        rel = [P14.relief_plan(r) for r in ends.values()]
        notch = [r["E"].notch_plan() for r in ends.values()]
        ty["arc_snaps"] = {k: dict(
            y=place[k]["y"], status=place[k]["status"], moved_from_v6_place_mm=place[k]["moved_from_v6_place_mm"],
            finger_y=[round(s["y0"], 2), round(s["y1"], 2)], wall_point_at_bump_centre=np.round(s["wall_pt"], 3).tolist(),
            zone_to_nearest_side_clip_zone_mm=round(min(s["zone"].distance(z) for z in cz.values()), 2),
            groove_to_nearest_window_mm=round(min(s["zone"].distance(w) for w in cw.values()), 2),
            zone_to_relief_mm=round(min(s["zone"].distance(r) for r in rel), 2),
            zone_to_notch_mm=round(min(s["zone"].distance(n_) for n_ in notch), 2),
            zone_to_wire_gate_mm=round(s["zone"].distance(gate), 2)) for k, s in SN.items()}
        for k in place:
            if k not in SN:
                ty["arc_snaps"][k] = dict(y=None, status=place[k]["status"], clearances_at_last_try_mm=place[k]["clearances_mm"])
        ty["arc_snaps_under_cut_removed_mm3"] = round(removed, 3)
        ty["bracket_islands_dropped_mm3_after_snaps"] = dropped
        ty["closure"] = "2 printed in-plane side clips (one per straight side) into 2 windows + 2 arc snaps (round end) into inner grooves; no screws"
        print(tn, "snaps", {k: (v["y"], v["status"]) for k, v in ty["arc_snaps"].items()}, "under-cut removed", ty["arc_snaps_under_cut_removed_mm3"], flush=True)
    return parts, ph, M, covers, brackets, chans, F, log, outl


def build():
    parts, ph, M, covers, brackets, chans, F, log, outl = _build16()
    out0, in0, out1, in1 = outl
    log["v17"] = dict(in1_matches_outlines_symdiff_mm2=round(float(in1.symmetric_difference(IN1).area), 6),
                      params=dict(INS_MIN=INS_MIN, INS_CLR=INS_CLR, CH_IN=CH_IN, N_OFF=N_OFF, TYPES=TYPES, LABEL=LABEL, COUNTS=COUNTS,
                                  rule="a_end = max(centre entry + 10, deepest real corner entry + 5.0 + 0.5)"))
    assert log["v17"]["in1_matches_outlines_symdiff_mm2"] < 1e-3, log["v17"]
    for tn in TYPES:
        log["types"][tn]["v17_openings"] = opening_report(F, tn)
        print(tn, json.dumps(log["types"][tn]["v17_openings"]), flush=True)
    return parts, ph, M, covers, brackets, chans, F, log, outl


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
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    s = parts["strap"].copy()
    s.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    s.apply_translation(-s.bounds[0])
    save(s, OUT / "motor_strap_v17.stl")
    (OUT / "chans.json").write_text(json.dumps(chans, indent=1, default=float))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, _ = build()
    export(parts, ph, covers, brackets, chans, F, log)
    for tn in TYPES:
        for n, m in ((f"cover_{tn}", covers[tn]), (f"bracket_{tn}", brackets[tn][1])):
            print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(f"done {time.time() - t:.1f}s")
