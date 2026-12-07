"""Pinrose unit v11: printed CHANNEL STUBS (Eily, final spec, Dec 7). Supersedes the v10 notches.

The wall grid is straight 17 x 17 PVC channel (trunking: base on the wall + snap lid in front, with a small groove line),
always cut square (90 deg). Each unit now CARRIES its own short piece of channel: on each straight side a printed stub comes
out of the cover, collinear with the stub on the other side (one channel line through the unit), and the real channel
butts square against the stub's end shoulder. A small neck at the end of each stub slides INSIDE the real channel.

7 TYPES = 7 cover prints, tilt tau of the channel line vs square-to-the-unit's-long-axis (v10 types, line placement and sign):
  +tau = seen from the FRONT (from the room) with the channel horizontal, the unit is turned COUNTER-CLOCKWISE by tau.
  In the cover frame (x, y; tip +y) the channel direction is d = (cos tau, sin tau). Line offsets = v10 OFFSETS.

COVER (`cover_<type>.stl`) = v6/v10 shell (no notches, no fins) + per straight side:
  STUB   17 x 17 outer, 3 faces (two sides + front face), OPEN to the wall, STUB_T thick. It starts where the stub axis
         leaves the cover outline (point c0 on the outer face) and its square end shoulder is STUB_VIS along the axis from c0.
         The side walls and front face fuse into the cover wall; the cover wall is opened by the stub bore (wires).
         A lid-groove line (GROOVE_W x GROOVE_D) runs along the front face like on the real channel.
  NECK   at the shoulder: 3-sided (open to the wall), outer = real channel inner - NECK_CLR (15 x 15 -> 14.7, 0.15 a side),
         NECK_L long, NECK_T walls, lead-in chamfer NECK_CHAMFER at the tip, a small chamfer on the wall-side edges (so it
         also drops into a lid-off trunking base from the front), one light crush rib on each face (CRUSH_PROUD).
  Inside the shell an inner taper (TRANS_L) steps the stub bore down to the neck bore.
BRACKET (`pinruswall_v11.stl`, ONE for all 7 types): v6 plate, NOT cut (nothing of the channel enters the unit any more);
  only the split cover-lock ribs are moved clear of the union of every type's wall opening (as v9/v10, >= RIB_GAP).
Unchanged: shell outside (except the stubs), cup, motor housing, straps, nut bosses, snaps, wall screws, wire gate, ring.

Run: cad/.venv/bin/python cad/pinrose_v11.py   (then checks_v11.py, render_v11.py, step_v11.py; scripts/run_all_v11.sh)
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
from pinrose_v7 import side_frames
from pinrose_v2 import U, D, prism, save, RIM_Z, AXIS_X, REF

# ============================== v11 PARAMETERS ==============================
CH_W = 17.0             # real channel outer width (in the wall plane)   - Eily: 17 x 17
CH_H = 17.0             # real channel outer height (off the wall)
REAL_WALL = 1.0         # ASSUMED PVC wall -> inner 15 x 15 (caliper-confirm!)
Z_FRONT = RIM_Z - CH_H  # 33.0: front face of the channel (cover frame: front face of the unit z 0, wall z 50)
STUB_VIS = 20.0         # visible stub length, along the stub axis, from where the axis leaves the cover outline to the shoulder
STUB_T = 1.6            # stub side walls + front face (cover wall is 1.6 too: 4 x 0.4 lines)
GROOVE_W = 0.8          # lid-groove line on the stub front face (on the stub axis)
GROOVE_D = 0.4
GROOVE_E = 0.0          # groove offset from the stub axis (0 = centred; set to match her real channel)
NECK_CLR = 0.3          # neck outer = real inner - 0.3 (0.15 a side, front and wall side too)
NECK_W = CH_W - 2 * REAL_WALL - NECK_CLR          # 14.7
NECK_Z0 = Z_FRONT + REAL_WALL + NECK_CLR / 2      # 34.15  neck front face ("1.0 lower" than the stub front face + 0.15)
NECK_Z1 = RIM_Z - REAL_WALL - NECK_CLR / 2        # 48.85  neck side walls stop above the real channel's wall-side base
NECK_L = 12.0
NECK_T = 1.2            # neck walls (3 x 0.4 lines)
NECK_CHAMFER = 0.8      # tip lead-in (45 deg) on the 3 outer faces; tip wall left 0.4
NECK_WSIDE_CHAMFER = 0.6  # wall-side outer edges of the neck side walls (drop-in lead)
TRANS_L = 2.0           # inner taper stub bore -> neck bore, ends at the shoulder
CRUSH_PROUD = 0.3       # crush rib proud of the neck face; gap is 0.15 -> 0.15 interference (light)
CRUSH_BASE = 1.0
CRUSH_SINK = 0.4
CRUSH_RAMP = 1.5        # rib ramps up over this length at both ends
CRUSH_A = (2.0, NECK_L - 2.5)   # rib span along the neck (from the shoulder)
TYPES = P10.TYPES       # t0 p12 m14 p25 m27 p38 m40 (none a mirror)
COUNTS = P10.COUNTS     # her Version 2 by nearest type: 8 / 12 / 5 / 4 / 4 / 6 / 11
OFFSETS = P10.OFFSETS   # v10 line placement on the real straight sides
OPEN_IN = 6.0           # bracket lock-rib keep-out: wall opening grown this far into the unit
RIB_GAP = 3.0           # lock-rib piece <-> opening keep-out
RIB_PIECE_L = 12.0
LABEL = {"t0": "0°", "p12": "+12°", "m14": "-14°", "p25": "+25°", "m27": "-27°", "p38": "+38°", "m40": "-40°"}
# ============================================================================
H_ST = CH_W / 2                     # 8.5  stub outer half width
H_SB = H_ST - STUB_T                # 6.9  stub bore half width
Z_SB = Z_FRONT + STUB_T             # 34.6 stub bore front (inner face of the stub front wall)
H_NK = NECK_W / 2                   # 7.35 neck outer half width
H_NB = H_NK - NECK_T                # 6.15 neck bore half width
Z_NB = NECK_Z0 + NECK_T             # 35.35 neck bore front
A_SH = STUB_VIS                     # shoulder
A_TIP = STUB_VIS + NECK_L           # neck tip
OUT = V.HERE / "out_v11"
OUT.mkdir(exist_ok=True)


def hull(pts):
    return trimesh.convex.convex_hull(np.asarray(pts, float))


def P3(e, a, x, z):
    p = e.P(a, x)
    return [p[0], p[1], z]


def sec_pts(e, a, ez):
    """section polygon given in (x across, z) at station a -> 3D points."""
    return [P3(e, a, x, z) for x, z in ez]


def rect_ez(h, z0, z1):
    return [(-h, z0), (h, z0), (h, z1), (-h, z1)]


class Stub:
    """stub + neck for one End (P10.End: c0 on the outer face, din into the unit). The stub axis points OUT of the unit:
    a_s = -a (a along din). We keep P10's a (into the unit) and use u = -a for the outward station."""

    def __init__(self, e, in1, out1):
        self.e = e
        self.inc = e.inc
        # outward direction, frame: station u (out from c0), x across (x = e-coordinate of P10.End)
        self.dout = -e.din
        # edge crossings (u where each stub edge leaves the outer face / meets the inner face)
        self.u_out = {s: -e.a_out(s * H_ST) for s in (1, -1)}
        self.u_in = {s: -e.a_in(s * H_ST) for s in (1, -1)}
        self.u_lo = min(min(self.u_in.values()), min(self.u_out.values())) - 1.0   # into the unit, past the inner face
        self.in1, self.out1 = in1, out1

    def Q(self, u, x):
        return self.e.P(-u, x)

    def q3(self, u, x, z):
        p = self.Q(u, x)
        return [p[0], p[1], z]

    def poly(self, u0, u1, x0, x1):
        return Polygon([self.Q(u0, x0), self.Q(u1, x0), self.Q(u1, x1), self.Q(u0, x1)])

    def secs(self, u, ez):
        return [self.q3(u, x, z) for x, z in ez]

    # ---------- solids
    def stub_outer(self):
        pl = self.poly(self.u_lo, A_SH, -H_ST, H_ST).difference(self.in1)
        gs = [g for g in getattr(pl, "geoms", [pl]) if g.area > 1.0]
        g = max(gs, key=lambda g: g.area)          # the piece outside + in the wall (the far end of the rectangle is inside)
        return prism(g.simplify(0.001), Z_FRONT, RIM_Z)

    def bores(self):
        """stub bore (to the wall), taper, neck bore; all open to the wall (z up to RIM_Z + 1)."""
        zt = RIM_Z + 1.0
        b1 = prism(self.poly(self.u_lo - 3.0, A_SH - TRANS_L, -H_SB, H_SB), Z_SB, zt)
        b2 = hull(self.secs(A_SH - TRANS_L - 0.01, rect_ez(H_SB, Z_SB, zt)) + self.secs(A_SH, rect_ez(H_NB, Z_NB, zt)))
        b3 = prism(self.poly(A_SH - 0.01, A_TIP + 1.0, -H_NB, H_NB), Z_NB, zt)
        return [b1, b2, b3]

    def neck_outer(self):
        c = NECK_WSIDE_CHAMFER
        full = [(-H_NK, NECK_Z0), (H_NK, NECK_Z0), (H_NK, NECK_Z1 - c), (H_NK - c, NECK_Z1), (-H_NK + c, NECK_Z1), (-H_NK, NECK_Z1 - c)]
        k = NECK_CHAMFER
        tip = [(-H_NK + k, NECK_Z0 + k), (H_NK - k, NECK_Z0 + k), (H_NK - k, NECK_Z1 - c), (H_NK - k - c, NECK_Z1),
               (-H_NK + k + c, NECK_Z1), (-H_NK + k, NECK_Z1 - c)]
        return hull(self.secs(A_SH - 0.5, full) + self.secs(A_TIP - k, full) + self.secs(A_TIP, tip))

    def crush_ribs(self):
        """3 light axial ribs: both neck side faces (at mid height) and the neck front face (on the axis)."""
        u0, u1 = A_SH + CRUSH_A[0], A_SH + CRUSH_A[1]
        r = CRUSH_RAMP
        zc = (NECK_Z0 + NECK_Z1) / 2
        out = []
        for s in (1, -1):
            xb, xt = s * (H_NK - CRUSH_SINK), s * (H_NK + CRUSH_PROUD)
            base = lambda u: [self.q3(u, xb, zc - CRUSH_BASE / 2), self.q3(u, xb, zc + CRUSH_BASE / 2),
                              self.q3(u, s * H_NK, zc - CRUSH_BASE / 2), self.q3(u, s * H_NK, zc + CRUSH_BASE / 2)]
            out.append(hull(base(u0) + base(u1) + [self.q3(u0 + r, xt, zc), self.q3(u1 - r, xt, zc)]))
        zb, zt = NECK_Z0 + CRUSH_SINK, NECK_Z0 - CRUSH_PROUD
        base = lambda u: [self.q3(u, -CRUSH_BASE / 2, zb), self.q3(u, CRUSH_BASE / 2, zb),
                          self.q3(u, -CRUSH_BASE / 2, NECK_Z0), self.q3(u, CRUSH_BASE / 2, NECK_Z0)]
        out.append(hull(base(u0) + base(u1) + [self.q3(u0 + r, 0.0, zt), self.q3(u1 - r, 0.0, zt)]))
        return out

    def groove(self):
        pl = self.poly(self.u_lo - 1.0, A_SH + 0.5, GROOVE_E - GROOVE_W / 2, GROOVE_E + GROOVE_W / 2).difference(self.out1)
        gs = [g for g in getattr(pl, "geoms", [pl]) if g.area > 0.2]
        return [prism(g, Z_FRONT - 1.0, Z_FRONT + GROOVE_D) for g in gs]

    def opening_plan(self):
        """the wall opening (stub bore through the cover wall), in plan, grown OPEN_IN into the unit (bracket keep-out)."""
        u_in_min = min(-self.e.a_in(H_SB), -self.e.a_in(-H_SB))
        u_out_max = max(-self.e.a_out(H_SB), -self.e.a_out(-H_SB))
        return self.poly(u_in_min - OPEN_IN, u_out_max, -H_SB, H_SB).intersection(self.out1)

    # ---------- reference bodies (checks / renders)
    def real_channel(self, length=60.0, gap=0.0, hollow=True, cut_half=False):
        """real 17 x 17 channel (1.0 wall, closed 4 sides: base on the wall + lid) butting the shoulder (gap = pulled away)."""
        u0 = A_SH + gap
        o = prism(self.poly(u0, u0 + length, -H_ST, H_ST), Z_FRONT, RIM_Z)
        if hollow:
            hb = H_ST - REAL_WALL
            b = prism(self.poly(u0 - 1, u0 + length + 1, -hb, hb), Z_FRONT + REAL_WALL, RIM_Z - REAL_WALL)
            o = D(o, b)
        if cut_half:
            o = D(o, prism(self.poly(u0 - 2, u0 + length + 2, -20.0, 0.0), 0.0, 60.0))
        return o

    def real_bore(self, u0, u1):
        hb = H_ST - REAL_WALL
        return prism(self.poly(u0, u1, -hb, hb), Z_FRONT + REAL_WALL, RIM_Z - REAL_WALL)

    def report(self):
        e = self.e
        vis = {("+x" if s > 0 else "-x"): round(A_SH - self.u_out[s], 2) for s in (1, -1)}
        return dict(front_view=e.f["front_name"], incidence_deg=round(self.inc, 2),
                    visible_on_axis_mm=STUB_VIS, visible_edges_mm=vis,
                    axis_leaves_outline_at=np.round(e.c0, 2).tolist(),
                    shoulder_centre=np.round(self.Q(A_SH, 0.0), 2).tolist(), neck_tip_centre=np.round(self.Q(A_TIP, 0.0), 2).tolist(),
                    dir_out=np.round(self.dout, 5).tolist(),
                    opening_along_wall_mm=round(2 * H_SB / np.cos(np.radians(self.inc)), 2))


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
    log["params"] = dict(CH=[CH_W, CH_H, REAL_WALL], STUB=dict(vis=STUB_VIS, t=STUB_T, bore=[2 * H_SB, RIM_Z - Z_SB]),
                         GROOVE=[GROOVE_W, GROOVE_D, GROOVE_E],
                         NECK=dict(w=NECK_W, z=[NECK_Z0, NECK_Z1], h=round(NECK_Z1 - NECK_Z0, 3), L=NECK_L, t=NECK_T,
                                   chamfer=NECK_CHAMFER, wall_side_chamfer=NECK_WSIDE_CHAMFER, bore=[2 * H_NB, round(RIM_Z - Z_NB, 3)]),
                         CRUSH=dict(proud=CRUSH_PROUD, interference=round(CRUSH_PROUD - NECK_CLR / 2, 3), span=list(CRUSH_A)),
                         TYPES=TYPES, COUNTS=COUNTS, OFFSETS=OFFSETS,
                         sign="+tau = seen from the front with the channel horizontal, unit turned counter-clockwise by tau")
    cover6 = parts["cover"]
    covers, types, stubs, open_plans = {}, {}, {}, []
    for tn, tau in TYPES.items():
        E, q, d = P10.ends_for(F, tau, OFFSETS[tn])
        adds, cuts, ribs, rec, ss = [], [], [], {}, {}
        for k, e in E.items():
            s = Stub(e, in1, out1)
            ss[e.f["front_name"]] = s
            adds += [s.stub_outer(), s.neck_outer()]
            cuts += s.bores() + s.groove()
            ribs += s.crush_ribs()
            open_plans.append(s.opening_plan())
            rec[e.f["front_name"]] = s.report()
        bad = [i for i, m in enumerate(adds + cuts + ribs) if not m.is_volume]
        assert not bad, (tn, bad)
        cov = U(cover6, *adds)
        cov = D(cov, *cuts)
        cov = U(cov, *ribs)
        covers[tn] = cov
        stubs[tn] = ss
        sl, sr = ss["left"], ss["right"]
        cr2 = lambda a, b: float(a[0] * b[1] - a[1] * b[0])
        dd = sr.Q(A_SH, 0) - sl.Q(A_SH, 0)
        col = max(abs(cr2(sl.dout, sr.dout)), abs(cr2(dd / np.linalg.norm(dd), sl.dout)))   # parallel AND on one line
        types[tn] = dict(tau=tau, units=COUNTS[tn], line_offset_mm=OFFSETS[tn], q=np.round(q, 3).tolist(), d=np.round(d, 5).tolist(),
                         stubs_collinear_cross=round(col, 9),
                         shoulder_to_shoulder_mm=round(float(np.linalg.norm(sl.Q(A_SH, 0) - sr.Q(A_SH, 0))), 2),
                         tip_to_tip_mm=round(float(np.linalg.norm(sl.Q(A_TIP, 0) - sr.Q(A_TIP, 0))), 2), sides=rec)
    log["types"] = types
    # ---------------- bracket: one for all types; v6 plate kept whole, lock ribs split clear of every wall opening
    rel = unary_union(open_plans).buffer(0.01).simplify(0.01)
    brc6 = parts["bracket"]
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    rib_loops = [Polygon(e[:, :2]) for e in sec.discrete]
    rib_loops = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in rib_loops]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    rem, add, rib_log = [], [], {}
    for r in rib_loops:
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
            add.append(trimesh.convex.convex_hull(prism(pcc, zr0, z_in + 0.3).vertices))
            pieces[name] = dict(s=np.round([pc2.bounds[0], pc2.bounds[2]], 2).tolist(), y_cover=np.round([pcc.bounds[1], pcc.bounds[3]], 2).tolist(),
                                gap_to_opening_mm=round(pc2.distance(rl), 2), length=round(pc2.bounds[2] - pc2.bounds[0], 2),
                                end_to_straight_end_mm=round(f["outer_len"] / 2 - max(abs(pc2.bounds[0]), abs(pc2.bounds[2])), 2))
        rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
        rib_log[f["front_name"]] = dict(v6_rib_s=np.round([s0, s1], 2).tolist(), opening_s=np.round([rs0, rs1], 2).tolist(), pieces=pieces)
    log["ribs_split"] = rib_log
    bad = [i for i, m in enumerate(add) if not m.is_volume]
    assert not bad, bad
    brf = D(brf6, *[tf(m) for m in rem])
    brf = U(brf, *[tf(m) for m in add])
    bb = brf.split(only_watertight=False)
    log["bracket_islands_dropped_mm3"] = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
    brf = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
    brc = brf.copy(); brc.apply_transform(M)
    log["opening_union_bounds_cover"] = np.round(rel.bounds, 2).tolist()
    parts = dict(parts)
    parts["bracket"] = brc
    parts["cover"] = covers["t0"]
    return parts, ph, M, brf, covers, stubs, F, rel, log, (out0, in0, out1, in1)


def export(parts, ph, brf, covers, stubs, rel, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        save(m, asm / f"{n}.stl")
    for tn, m in covers.items():
        save(m, asm / f"cover_{tn}.stl")
        save(m, OUT / f"cover_{tn}.stl")
    for tn, ss in stubs.items():                 # the real channels butting each stub (60 mm shown), for checks/renders/STEP
        for side, s in ss.items():
            save(s.real_channel(), asm / f"realchannel_{tn}_{side}.stl")
    save(brf, OUT / "pinruswall_v11.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    shutil.copyfile(P6.OUT / "motor_strap_v6.stl", OUT / "motor_strap_v11.stl")    # unchanged part
    (OUT / "opening_union.json").write_text(json.dumps(rel.__geo_interface__))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


def stubs_for(tn, F=None, in1=None, out1=None):
    """rebuild the Stub objects of a type (for checks/renders) without building the meshes."""
    if F is None:
        cov, br, _ = V.load_refs()
        o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
        F = side_frames(out1, in1)
    E, q, d = P10.ends_for(F, TYPES[tn], OFFSETS[tn])
    return {e.f["front_name"]: Stub(e, in1, out1) for e in E.values()}


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, brf, covers, stubs, F, rel, log, _ = build()
    export(parts, ph, brf, covers, stubs, rel, log)
    for n, m in {**{f"cover_{k}": v for k, v in covers.items()}, "bracket": parts["bracket"]}.items():
        print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps({k: log[k] for k in ("types", "ribs_split", "opening_union_bounds_cover")}, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
