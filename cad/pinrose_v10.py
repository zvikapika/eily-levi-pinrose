"""Pinrose unit v10: no knife band. 7 cover types (0, +12, -14, +25, -27, +38, -40 deg; none is a mirror of another) with an exact printed U-notch on each
straight side; the straight-cut (90 deg) 17 x 17 channel end goes INSIDE the cover and is hidden there (Eily, Dec 5-6).

The wall grid is a square grid of straight 17 x 17 PVC channels (horizontal + vertical only); every channel cut is a
plain 90 deg cut. A unit sits on a straight channel that comes in through one straight side and leaves through the
other, collinear. TYPE = the angle of the channel to "square to the unit's long axis" (tau), sign convention:
  +tau = seen from the FRONT (from the room) with the channel horizontal, the unit is turned COUNTER-CLOCKWISE by tau.
  In the cover frame (x, y; tip +y) the channel direction is d = (cos tau, sin tau) (same as v9 line_dir).

COVER (`cover_<type>.stl`): v9 cover without the band (= v6/v8 shell) + per side
  NOTCH  = the channel section where it crosses that side, at that type's incidence: a U-notch open to the wall-side rim,
         17.5 deep from the rim, side faces PARALLEL to the channel sides, 0.3 clear per side (square to the channel).
  FINS   = two short guide fins inside the wall, one beside each channel side face (0.3 clear), 2.0 thick, top z 46.
  STOP   = a lip at the end of the SHORT-edge fin, across the channel end face corner (covers the 1 mm channel wall + 1.5).
  RIB    = one crush rib on each fin's channel face, 0.5 proud = 0.2 interference with the channel side (gentle grip).
  All fin/stop/rib bottoms are cut by one 45 deg plane per side rising INWARD from the side wall (bottom = Zw - w), so the
  cover prints front face down / rim up with no support: the notches open upward, the inner parts grow from the wall.
CHANNEL END: square cut; reaches INS_SHORT (8 mm) past the outer face on its short edge -> the long edge reaches
  8 + 17 tan(incidence) (operator rule). Both ends of a type are checked against each other, motor, coupler, straps.
BRACKET (`pinruswall_v10.stl`, ONE for all 7 types): relief = union over the 7 types of (channel end footprint inside
  the unit + fins/stops) + 0.5; split cover-lock ribs slid clear of it (as v9, >= RIB_GAP from the relief).
Unchanged: shell outside, cup, motor housing, straps, nut bosses, snaps, wall screws, wire gate, ring.

Run: cad/.venv/bin/python cad/pinrose_v10.py   (then checks_v10.py, render_v10.py, step_v10.py; scripts/run_all_v10.sh)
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
from pinrose_v7 import side_frames, lmat, l_sw, l_wz
from pinrose_v2 import U, D, I, prism, save, RIM_Z, AXIS_X, REF

# ============================== v10 PARAMETERS ==============================
CH_W = 17.0             # channel outer width (in the wall plane)    - Eily: 17 / 17
CH_H = 17.0             # channel outer height (off the wall)
CH_WALL = 1.0           # ASSUMED PVC wall (inner ~15 x 15): caliper-confirm
NOTCH_CLR = 0.3         # per side, square to the channel side faces
NOTCH_D = 17.5          # notch depth from the rim (channel 17 + 0.5 at the bottom)
INS_SHORT = 8.0         # channel short edge past the outer face; long edge = INS_SHORT + 17 tan(incidence)
TYPES = {"t0": 0.0, "p12": 12.0, "m14": -14.0, "p25": 25.0, "m27": -27.0, "p38": 38.0, "m40": -40.0}   # Eily: 7 types, none a mirror
COUNTS = {"t0": 8, "p12": 12, "m14": 5, "p25": 4, "m27": 4, "p38": 6, "m40": 11}   # her Version 2, nearest type (operator)
# line offsets (mm, perpendicular to the line through BASE) from opt_offsets_v10.py: start = max notch margin per type, then
# +38 / -40 moved apart (one toward the tip, one toward the round end) so their ends don't eat the same strip of the ONE
# bracket: narrowest central bracket plate 8.0 mm instead of 3.2, with room for the cover-lock ribs on the straight walls. None = choose_offset().
OFFSETS = {"t0": 0.5, "p12": 1.0, "m14": 0.5, "p25": 3.0, "m27": 2.5, "p38": 10.0, "m40": 2.5}
FIN_T = 2.0             # guide fin thickness
FIN_TOP = 46.0          # fin/stop top (bracket plate inner face is z 47)
FIN_L_LONG = 6.0        # long-edge fin length past the point where its strip meets the inner wall face
STOP_L = 2.5            # stop lip thickness along the channel (beyond the end face)
STOP_OVER = 2.5         # stop lip reaches this far across the end face from the channel side (wall 1.0 + 1.5)
STOP_BOTTOM = 36.0      # 45 deg plane chosen so the deepest point of the fins/stop has its bottom here
RIB_PROUD = 0.5         # crush rib: 0.5 proud of the fin face, gap is 0.3 -> 0.2 interference
RIB_BASE = 1.0          # crush rib base width (triangle)
WALL_FUSE = 0.8         # fins reach this far into the side wall (fuse; outer face untouched)
BASE = (AXIS_X, 87.0)   # line offsets are measured perpendicular to the line through this point
SCREW_RELIEF_MIN = 2.0  # bracket relief <-> y 95 wall-screw countersink rim
RELIEF_CLR = 0.5
WIRE_EXIT = 8.0         # bracket stiffeners deeper than WEB_H cleared this far past each channel end face: wire exit
WEB_H = 3.5             # web under the bracket plate in the channel zone (plate 3 -> 6.5 mm there), z 43.5-47
WEB_Y = (58.0, 120.0)
WEB_HALF_W = 16.0
WEB_SCREW_R = 5.75      # driver/head access round the y 95 wall screw
RIB_GAP = 3.0           # cover-lock rib piece <-> relief
RIB_PIECE_L = 12.0
# ============================================================================
OUT = V.HERE / "out_v10"
OUT.mkdir(exist_ok=True)


def dirs(tau):
    d = np.array([np.cos(np.radians(tau)), np.sin(np.radians(tau))])
    return d, np.array([-d[1], d[0]])


def side_line(f, key):
    """outer / inner face line of side f: point + direction t."""
    return (f["p_out"], f["t"]) if key == "out" else (f["p_in"], f["t"])


def cross(p, u, q, t):
    """parameter a on p + a u where it meets q + b t."""
    A = np.c_[u, -t]
    a, _ = np.linalg.solve(A, q - p)
    return float(a)


class End:
    """one channel end on one side for a line (q, d): channel frame = origin c0 (centre line on the outer face),
    a along din (into the unit), e along nrm."""

    def __init__(self, f, q, d, nrm):
        self.f = f
        din = d if np.dot(d, f["n"]) > 0 else -d
        self.din = din
        self.e = np.array([-din[1], din[0]])
        a0 = cross(q, din, f["p_out"], f["t"])
        self.c0 = q + din * a0
        self.inc = float(np.degrees(np.arccos(abs(np.dot(din, f["n"])))))
        # outer / inner face crossing of a line at perpendicular offset e
        self.a_out = lambda e: cross(self.c0 + self.e * e, din, f["p_out"], f["t"])
        self.a_in = lambda e: cross(self.c0 + self.e * e, din, f["p_in"], f["t"])
        h = CH_W / 2
        ae = {+1: self.a_out(+h), -1: self.a_out(-h)}
        self.short = max(ae, key=lambda k: ae[k])      # edge that crosses the outer face last
        self.a_end = ae[self.short] + INS_SHORT
        self.ins_short = self.a_end - ae[self.short]
        self.ins_long = self.a_end - ae[-self.short]
        self.ins_centre = self.a_end
        # opening along the outer face (s from the middle of the outer straight line)
        T = lambda p: float(np.dot(p - f["p_out"], f["t"]))
        hn = h + NOTCH_CLR
        sv = []
        for e in (hn, -hn):
            for key in ("out", "in"):
                p, t = side_line(f, key)
                a = cross(self.c0 + self.e * e, din, p, t)
                sv.append(T(self.c0 + self.e * e + din * a))
        self.s0, self.s1 = min(sv), max(sv)

    def P(self, a, e):
        return self.c0 + self.din * a + self.e * e

    def poly(self, a0, a1, e0, e1):
        return Polygon([self.P(a0, e0), self.P(a1, e0), self.P(a1, e1), self.P(a0, e1)])

    def channel_plan(self, a_out=-40.0, shorten=0.0):
        return self.poly(a_out, self.a_end - shorten, -CH_W / 2, CH_W / 2)

    def notch_plan(self):
        h = CH_W / 2 + NOTCH_CLR
        lo = min(self.a_out(h), self.a_out(-h), self.a_in(h), self.a_in(-h))
        hi = max(self.a_out(h), self.a_out(-h), self.a_in(h), self.a_in(-h))
        return self.poly(lo - 3.0, hi + 3.0, -h, h)

    def fin_plans(self, in1):
        """(fins, ribs) plan polygons, clipped to the inner outline grown WALL_FUSE into the wall."""
        h = CH_W / 2 + NOTCH_CLR
        clip = in1.buffer(WALL_FUSE, join_style="mitre")
        fins, ribs = [], []
        for sg in (+1, -1):
            e0, e1 = sg * h, sg * (h + FIN_T)
            a_wall = min(self.a_in(e0), self.a_in(e1)) - 2.0
            if sg == self.short:
                a_far = self.a_end + STOP_L
                fin = self.poly(a_wall, a_far, min(e0, e1), max(e0, e1))
                lip = self.poly(self.a_end, a_far, min(sg * (CH_W / 2 - STOP_OVER), e1), max(sg * (CH_W / 2 - STOP_OVER), e1))
                g = unary_union([fin, lip])
                a_rib = (max(self.a_in(e0), self.a_in(e1)) + self.a_end) / 2
            else:
                a_far = max(self.a_in(e0), self.a_in(e1)) + FIN_L_LONG
                g = self.poly(a_wall, a_far, min(e0, e1), max(e0, e1))
                a_rib = max(self.a_in(e0), self.a_in(e1)) + FIN_L_LONG / 2
            fins.append(g.intersection(clip))
            # crush rib: triangle on the fin's channel face (e = e0), pointing at the channel
            tip = sg * (h - RIB_PROUD)
            eb = e0 + sg * 0.4                         # base sunk 0.4 into the fin (a face-only contact stays a 2nd body)
            ribs.append(Polygon([self.P(a_rib - RIB_BASE / 2, eb), self.P(a_rib + RIB_BASE / 2, eb), self.P(a_rib + RIB_BASE / 2, e0),
                                 self.P(a_rib, tip), self.P(a_rib - RIB_BASE / 2, e0)]))
        return fins, ribs

    def side_report(self):
        return dict(incidence_deg=round(self.inc, 2), short_edge=("+e" if self.short > 0 else "-e"),
                    insertion_short_edge_mm=round(self.ins_short, 2), insertion_long_edge_mm=round(self.ins_long, 2),
                    rule_17tan_plus8_mm=round(17 * np.tan(np.radians(self.inc)) + INS_SHORT, 2),
                    opening_along_outer_face_s=[round(self.s0, 2), round(self.s1, 2)],
                    opening_width_along_wall_mm=round(self.s1 - self.s0, 2),
                    opening_width_square_to_channel_mm=CH_W + 2 * NOTCH_CLR)


def ends_for(F, tau, off):
    d, nrm = dirs(tau)
    q = np.asarray(BASE, float) + nrm * off
    return {k: End(f, q, d, nrm) for k, f in F.items()}, q, d


def end_gap(E):
    """distance along the line between the two square end faces (> 0: they don't meet)."""
    a, b = E.values()
    # end face centres
    pa = a.P(a.a_end, 0); pb = b.P(b.a_end, 0)
    return float(np.dot(pb - pa, a.din))


def offset_margins(F, tau, off, in1):
    hole = Point(AXIS_X, V.WALL_SCREW_Y[1]).buffer(V.WALL_SCREW_CSK_D / 2)
    E, q, d = ends_for(F, tau, off)
    m_end = min(E[k].f["outer_len"] / 2 - max(abs(E[k].s0), abs(E[k].s1)) for k in E)
    plans = []
    for e in E.values():
        fins, _ = e.fin_plans(in1)
        plans += [e.channel_plan(a_out=0.0).intersection(in1.buffer(0.01))] + fins
    m_scr = unary_union(plans).buffer(RELIEF_CLR).distance(hole) - SCREW_RELIEF_MIN
    return m_end, off, m_scr


def choose_offset(F, tau, in1):
    best = None
    for off in np.arange(-30.0, 40.0, 0.05):
        m_end, _, m_scr = offset_margins(F, tau, off, in1)
        if m_scr >= 0 and (best is None or m_end > best[0]):
            best = (m_end, off, m_scr)
    return best


def stop_solid(f, plan, zw):
    """plan polygon (cover frame) extruded to FIN_TOP, bottom cut by the 45 deg plane z = zw - w (w from the inner face,
    outward +): self-supporting when printed front face down."""
    if plan.is_empty or plan.area < 1e-3:
        return None
    gs = [g.buffer(0) for g in getattr(plan, "geoms", [plan]) if g.area > 0.05]
    ms = [prism(g, 0.0, FIN_TOP) for g in gs if g.geom_type == "Polygon"]
    ms = [m for m in ms if m.is_volume]
    if not ms:
        return None
    m = ms[0] if len(ms) == 1 else U(*ms)
    hs = l_wz(f, [(5.0, zw - 5.0), (-80.0, zw + 80.0), (-80.0, 120.0), (5.0, 120.0)], -300.0, 300.0)
    return I(m, hs)


def build():
    parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    F = side_frames(out1, in1)
    log = dict(v6=dict(snap_y=log6["snap_y"], snap=log6["snap"]))
    log["sides"] = {s: dict(front_view=f["front_name"], middle_outer=np.round(f["p_out"], 3).tolist(),
                            side_angle_to_axis_deg=round(float(np.degrees(np.arctan2(abs(f["t"][0]), f["t"][1]))), 2),
                            wall_mm=round(f["wall"], 3), outer_straight_len=round(f["outer_len"], 2)) for s, f in F.items()}
    log["params"] = dict(CH=[CH_W, CH_H, CH_WALL], NOTCH_CLR=NOTCH_CLR, NOTCH_D=NOTCH_D, INS_SHORT=INS_SHORT, FIN=[FIN_T, FIN_TOP, FIN_L_LONG],
                         STOP=[STOP_L, STOP_OVER, STOP_BOTTOM], RIB=[RIB_PROUD, RIB_BASE], TYPES=TYPES, COUNTS=COUNTS,
                         sign="+tau = seen from the front with the channel horizontal, unit turned counter-clockwise by tau")
    cover6 = parts["cover"]
    covers, types, tests, relief_plans, exit_plans = {}, {}, {}, [], []
    for tn, tau in TYPES.items():
        best = offset_margins(F, tau, OFFSETS[tn], in1) if OFFSETS.get(tn) is not None else choose_offset(F, tau, in1)
        assert best is not None and best[2] >= 0, tn
        m_end, off, m_scr = best
        E, q, d = ends_for(F, tau, off)
        cuts, adds, rec = [], [], {}
        for k, e in E.items():
            f = F[k]
            cuts.append(prism(e.notch_plan(), RIM_Z - NOTCH_D, RIM_Z + 1))
            fins, ribs = e.fin_plans(in1)
            wmax = 0.0
            for g in fins + ribs:
                c = np.asarray(g.exterior.coords)
                wmax = max(wmax, float(((c - f["p_in"]) @ f["n"]).max()))      # depth inward from the inner face
            zw = STOP_BOTTOM - wmax
            for fn, rb in zip(fins, ribs):
                g = unary_union([fn, rb]).buffer(0.001, join_style="mitre").buffer(-0.001, join_style="mitre").simplify(0.005)
                assert g.geom_type == "Polygon", (tn, k, g.geom_type)
                s = stop_solid(f, g, zw)
                assert s is not None and s.is_volume, (tn, k)
                adds.append(s)
            relief_plans += [e.channel_plan(a_out=-5.0)] + fins + ribs
            exit_plans.append(e.poly(e.a_end - 1.0, e.a_end + WIRE_EXIT, -CH_W / 2, CH_W / 2))
            r = e.side_report()
            r.update(front_view=f["front_name"], stop_plane_z_at_wall=round(zw, 2), stop_depth_from_inner_face_mm=round(wmax, 2),
                     end_face_centre=np.round(e.P(e.a_end, 0), 2).tolist())
            rec[f["front_name"]] = r
            tests[f"{tn}_{f['front_name']}"] = prism(e.channel_plan(a_out=-40.0), RIM_Z - CH_H, RIM_Z)
        cov = D(cover6, *cuts)
        cov = U(cov, *adds)
        covers[tn] = cov
        types[tn] = dict(tau=tau, units=COUNTS[tn], line_offset_mm=round(off, 2), q=np.round(q, 3).tolist(), d=np.round(d, 5).tolist(),
                         min_opening_margin_to_straight_end_mm=round(m_end, 2), relief_to_screw_csk_mm=round(m_scr + SCREW_RELIEF_MIN, 2),
                         end_gap_between_channel_ends_mm=round(end_gap(E), 2), sides=rec)
    log["types"] = types
    # ---------------- bracket: one for all types
    rel = unary_union(relief_plans).buffer(RELIEF_CLR, join_style="mitre").simplify(0.01)
    rel = rel.intersection(out1.buffer(5.0))
    brc6 = parts["bracket"]
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    rem, add, rib_log = [], [], {}
    for r in ribs:
        side = "xneg" if r.centroid.x < AXIS_X else "xpos"
        f = F[side]
        T = np.c_[f["t"], -f["n"]]
        loc = Polygon((np.asarray(r.exterior.coords) - f["p_in"]) @ T)
        rl = Polygon()
        for g in getattr(rel, "geoms", [rel]):
            gl = Polygon((np.asarray(g.exterior.coords) - f["p_in"]) @ T)
            if gl.intersects(sbox(-200, -15, 200, 2)):
                rl = rl.union(gl.intersection(sbox(-200, -15, 200, 2)))
        rs0, rs1 = rl.bounds[0], rl.bounds[2]
        s0, s1 = loc.bounds[0], loc.bounds[2]
        pieces = {}
        for name, win, sgn in (("round_end", (s0, s0 + RIB_PIECE_L), -1), ("tip", (s1 - RIB_PIECE_L, s1), 1)):
            pc = loc.intersection(sbox(win[0], -50, win[1], 50)).minimum_rotated_rectangle

            def ok_at(sh):
                qq = affinity.translate(pc, sgn * sh, 0)
                side_ok = qq.bounds[2] <= rs0 if sgn < 0 else qq.bounds[0] >= rs1
                return qq.distance(rl) >= RIB_GAP and side_ok
            if ok_at(0.0):
                sh = 0.0
            else:
                lo_, hi_ = 0.0, 80.0
                for _ in range(60):
                    mid = (lo_ + hi_) / 2
                    if ok_at(mid):
                        hi_ = mid
                    else:
                        lo_ = mid
                sh = hi_
            pc2 = affinity.translate(pc, sgn * sh, 0)
            pcc = P9.to_cover_poly(f, pc2)
            add.append(trimesh.convex.convex_hull(prism(pcc, zr0, z_in + 0.3).vertices))   # rectangle prism, hull = always a clean volume
            pieces[name] = dict(s=np.round([pc2.bounds[0], pc2.bounds[2]], 2).tolist(), y_cover=np.round([pcc.bounds[1], pcc.bounds[3]], 2).tolist(),
                                gap_to_relief_mm=round(pc2.distance(rl), 2), length=round(pc2.bounds[2] - pc2.bounds[0], 2),
                                end_to_straight_end_mm=round(f["outer_len"] / 2 - max(abs(pc2.bounds[0]), abs(pc2.bounds[2])), 2))
        rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
        rib_log[f["front_name"]] = dict(v6_rib_s=np.round([s0, s1], 2).tolist(), relief_s=np.round([rs0, rs1], 2).tolist(), pieces=pieces)
    log["ribs_split"] = rib_log
    stiff = [prism(p, z_in - h, z_in + 0.3) for p, h in P9.stiffener_polys()]
    # v10 web: the plate is 3 + WEB_H thick in the channel zone (between the reliefs), around the y 95 screw head
    web = sbox(AXIS_X - WEB_HALF_W, WEB_Y[0], AXIS_X + WEB_HALF_W, WEB_Y[1]).intersection(in1.buffer(-1.0))
    web = web.difference(rel.buffer(RELIEF_CLR)).difference(Point(AXIS_X, V.WALL_SCREW_Y[1]).buffer(WEB_SCREW_R))
    web = web.buffer(-0.05, join_style="mitre").buffer(0.05, join_style="mitre").simplify(0.01)
    web_geoms = [g for g in getattr(web, "geoms", [web]) if g.area > 5.0]
    stiff += [m for m in (prism(g, z_in - WEB_H, z_in + 0.3) for g in web_geoms) if m.is_volume]
    bad = [(i, np.round(m.bounds, 1).tolist()) for i, m in enumerate(add + stiff) if not m.is_volume]
    assert not bad, bad
    log["web"] = dict(h=WEB_H, area_mm2=round(sum(g.area for g in web_geoms), 1), y=list(WEB_Y), half_w=WEB_HALF_W)
    relief = [prism(g, zr0 - 2, RIM_Z + 1) for g in getattr(rel, "geoms", [rel])]
    rel_exit = unary_union(exit_plans).buffer(RELIEF_CLR, join_style="mitre").simplify(0.01)
    relief += [prism(g, zr0 - 2, z_in - WEB_H) for g in getattr(rel_exit, "geoms", [rel_exit])]   # deeper stiffeners cut: wire exit
    brf = D(brf6, *[tf(m) for m in rem])
    brf = U(brf, *[tf(m) for m in add + stiff])
    brf = D(brf, *[tf(m) for m in relief])
    bb = brf.split(only_watertight=False)
    log["bracket_islands_dropped_mm3"] = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
    brf = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
    brc = brf.copy(); brc.apply_transform(M)
    log["relief_bounds_cover"] = np.round(rel.bounds, 2).tolist()
    log["relief_area_mm2"] = round(rel.area, 1)
    parts = dict(parts)
    parts["bracket"] = brc
    parts["cover"] = covers["t0"]
    return parts, ph, M, brf, covers, tests, F, rel, log, (out0, in0, out1, in1)


def export(parts, ph, brf, covers, tests, rel, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        save(m, asm / f"{n}.stl")
    for tn, m in covers.items():
        save(m, asm / f"cover_{tn}.stl")
        save(m, OUT / f"cover_{tn}.stl")
    for k, m in tests.items():
        save(m, asm / f"channel_{k}.stl")
    save(brf, OUT / "pinruswall_v10.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    shutil.copyfile(P6.OUT / "motor_strap_v6.stl", OUT / "motor_strap_v10.stl")    # unchanged part
    (OUT / "relief.json").write_text(json.dumps(rel.__geo_interface__))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, brf, covers, tests, F, rel, log, _ = build()
    export(parts, ph, brf, covers, tests, rel, log)
    for n, m in {**{f"cover_{k}": v for k, v in covers.items()}, "bracket": parts["bracket"]}.items():
        print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps({k: log[k] for k in ("types", "ribs_split", "relief_bounds_cover", "relief_area_mm2")}, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
