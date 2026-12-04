"""Pinrose unit v9 = v8 with a 42 mm knife-cut band per straight side: the channel PASSES THROUGH the unit (Eily, Dec 3).

Eily's sponge-grid layout puts every unit in the middle of a straight 17 x 17 channel that enters one straight side and
leaves through the other; the unit is tilted 0, +20 or -20 deg from square to the channel. The wires for the units further
down the line run through the cover, past the motor, from one channel end to the other.

BAND (cover `pinrus_v9.stl`): as v8 (17.5 deep from the back rim, 0.8 mm skin from the inside, outer face untouched,
  centred on the middle of each outer straight line) but 42 mm wide (40 asked; 42 fits with the lock ribs, more tilt-20 margin). Guide ticks below the band (s from the band
  centre, +s = toward the tip on BOTH sides): centre, +-10.5 (tilt 0 cut, 21 mm), +7 (tilt 20 cut on the side the
  channel hits steeply: from the round-end band edge to this tick, 28 mm), band edges +-21 (tilt 20 cut on the side the
  channel hits nearly square: from the centre tick to the tip-side band edge, 21 mm). The cuts were solved on the real
  outline (`passthrough()`), not on the sim's teardrop (its sides are at 20.6 deg to the axis, the CAD's at 16.1).
BRACKET (`pinruswall_v9.stl`): relief = envelope of every channel position in the 42 mm band at 0..45 deg, 10 mm in,
  +0.5 (same construction as v8). The split cover-lock ribs slide further out: each piece >= RIB_BAND_GAP from the
  band edges and >= RIB_GAP from the relief, 12 mm each (24 per side, as v8). Stiffeners as v8 plus STIFF_EXTRA.
Unchanged: everything else (shell outside, cup, motor housing, straps, nut bosses, snaps, wall screws, wire gate, ring).

Run: cad/.venv/bin/python cad/pinrose_v9.py   (then checks_v9.py, render_v9.py, step_v9.py; scripts/run_all_v9.sh)
"""
import json
import numpy as np
import trimesh
from shapely.geometry import Polygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v7 as P7
from pinrose_v7 import side_frames, lmat, l_sw, box_l
from pinrose_v2 import U, D, prism, save, RIM_Z, AXIS_X, REF

# ============================== v9 PARAMETERS ==============================
CONDUIT_W = 17.0        # channel width (in the wall plane)
CONDUIT_H = 17.0        # channel height (stand-off from the gallery wall)
CONDUIT_CLR = 0.5       # play per side / on top
CONDUIT_IN = 10.0       # each channel end reaches this far past the inner wall face (end cut parallel to the side)
ANG_MAX = 45.0          # bracket relief covers -ANG_MAX..+ANG_MAX incidence anywhere in the band
NOTCH_AT = 0.5          # band centre = middle of the outer straight line
BAND_W = 42.0           # v8: 27; 40 asked, 42 because it fits (operator, Dec 4: tilt-20 margins tight at 40)
BAND_D = CONDUIT_H + CONDUIT_CLR    # 17.5 from the back rim
BAND_SKIN = 0.8
TILTS = (0.0, 20.0, -20.0)          # unit tilt from square to the channel (Eily's 3 standard tilts)
# standard cuts (s0, s1) from the band centre, +s toward the tip; 'steep'/'shallow' = the side hit at the larger/smaller
# incidence at tilt 20 (which physical side that is depends on the tilt sign, the cut is the same)
CUTS = {"tilt0": (-10.5, 10.5), "tilt20_steep": (-21.0, 7.0), "tilt20_shallow": (0.0, 21.0)}
# guide ticks (s, length down from the band bottom edge)
TICKS = ((0.0, 5.0), (-10.5, 3.5), (10.5, 3.5), (7.0, 2.5), (-21.0, 2.0), (21.0, 2.0))
TICK_W = 0.6
TICK_DEPTH = 0.4
# bracket
RELIEF_CLR = CONDUIT_CLR
RIB_GAP = 3.0           # rib piece <-> relief
RIB_BAND_GAP = 10.0     # rib piece <-> band edge, along the wall (Eily: knife cut anywhere in the band never reaches it)
RIB_PIECE_L = 12.0
STIFF_H = 4.0           # v8 stiffeners (below the plate's inner face, z 43-47)
STIFF_W = 2.0
STIFF_PAIR_X = 5.75
STIFF_PAIR_Y = (44.0, 102.0)
STIFF_MID_Y = (101.5, 128.0)
STIFF_MID_W = 3.0
STIFF_BRIDGE_Y = 101.0
STIFF_EXTRA = ((-2.5, 101.5, 2.5, 116.0, 6.0), (4.75, 94.0, 6.75, 102.0, 5.5), (-6.75, 94.0, -4.75, 102.0, 5.5))   # + the pair 1.5 deeper beside the y 95 screw; (x0, y0, x1, y1, h), x from the axis: 5 x 6 rib where the wider reliefs narrow the plate (y 100-115)
# ===========================================================================
OUT = V.HERE / "out_v9"
OUT.mkdir(exist_ok=True)


def to_cover_poly(f, poly):
    M = lmat(f)
    c = np.asarray(poly.exterior.coords)
    return Polygon((M[:2, :2] @ c.T).T + M[:2, 3])


def admissible(f, ang):
    """offset range (s of the channel centre line at the OUTER face) for which the channel footprint (outer + inner
    face) plus CONDUIT_CLR stays inside the band. None if it doesn't fit."""
    th = np.radians(ang)
    hw = CONDUIT_W / 2 / np.cos(th)
    sh = f["wall"] * np.tan(th)
    lo = -BAND_W / 2 + CONDUIT_CLR + hw - min(0.0, sh)
    hi = BAND_W / 2 - CONDUIT_CLR - hw - max(0.0, sh)
    return (lo, hi) if lo <= hi + 1e-9 else None


def channel_poly(f, ang, c, inside=CONDUIT_IN, outside=30.0, extra=0.0):
    """channel plan (s, w) in the side frame: centre line through (c, wall) at angle ang (from the side normal),
    cut at w = -inside (end parallel to the side), running outside to w = wall + outside."""
    th = np.radians(ang)
    u = np.array([np.sin(th), -np.cos(th)]); nrm = np.array([np.cos(th), np.sin(th)])
    p = np.array([c, f["wall"]])
    p0, p1 = p - u * 120, p + u * 120
    hw = CONDUIT_W / 2 + extra
    strip = Polygon([p0 - nrm * hw, p1 - nrm * hw, p1 + nrm * hw, p0 + nrm * hw])
    return strip.intersection(sbox(-300, -inside, 300, f["wall"] + outside))


def channel_body(f, ang, c, outside=30.0):
    return l_sw(f, channel_poly(f, ang, c, outside=outside), RIM_Z - CONDUIT_H, RIM_Z)


def envelope(f, step=0.5):
    polys = []
    for a in np.arange(-ANG_MAX, ANG_MAX + 1e-9, step):
        r = admissible(f, a)
        if r is None:
            continue
        lo, hi = r
        polys.append(unary_union([channel_poly(f, a, lo, outside=0.0), channel_poly(f, a, hi, outside=0.0)]).convex_hull)
    return unary_union(polys)


def relief_poly(f):
    env = envelope(f).buffer(RELIEF_CLR, join_style="mitre")
    return unary_union([env.intersection(sbox(-200, -50, 200, f["wall"] + 3)),
                        sbox(-BAND_W / 2, 0.0, BAND_W / 2, f["wall"] + 3)]).simplify(0.01)


def band_cut(f):
    return box_l(f, -BAND_W / 2, BAND_W / 2, -1.0, f["wall"] - BAND_SKIN, RIM_Z - BAND_D, RIM_Z + 1)


def band_open(f, s0=None, s1=None):
    """the band cut away between s0..s1 (default: all of it) = what Eily cuts out."""
    s0 = -BAND_W / 2 if s0 is None else s0
    s1 = BAND_W / 2 if s1 is None else s1
    return box_l(f, s0, s1, -1.0, f["wall"] + 1.0, RIM_Z - BAND_D, RIM_Z + 1)


def tick_cuts(f):
    zb = RIM_Z - BAND_D
    return [box_l(f, s - TICK_W / 2, s + TICK_W / 2, -1.0, TICK_DEPTH, zb - L, zb + 0.5) for s, L in TICKS]


# ------------------------------------------------------------------ pass-through (tilted unit on a straight channel)
def line_dir(tau):
    """channel direction in the cover frame for unit tilt tau (tau 0: channel square to the unit's long axis = y)."""
    return np.array([np.cos(np.radians(tau)), np.sin(np.radians(tau))])


def side_hit(f, d, q):
    """the line (q, d) on side f: (ang for channel_poly, c at the outer face, incidence deg, footprint s0, s1 incl clr)."""
    t, n = f["t"], f["n"]
    din = d if np.dot(d, n) > 0 else -d                          # direction pointing into the unit through this side
    A = np.c_[t, -din]
    sc, _ = np.linalg.solve(A, q - f["p_out"])                    # p_out + sc t = q + l din
    ang = float(np.degrees(np.arctan2(np.dot(din, t), np.dot(din, n))))
    loc = channel_poly(f, ang, sc, inside=0.0, outside=0.0)       # the part inside the wall (0 <= w <= wall)
    s0, _, s1, _ = loc.bounds
    return dict(ang=ang, c=float(sc), inc=abs(ang), s0=s0 - CONDUIT_CLR, s1=s1 + CONDUIT_CLR)


def cut_for(tau, hit, other):
    if tau == 0:
        return "tilt0"
    return "tilt20_steep" if hit["inc"] > other["inc"] else "tilt20_shallow"


def passthrough(F, tau, base=(AXIS_X, 87.0)):
    """line offset (perpendicular, from base) that maximises the smallest slack of the needed openings inside the
    standard cuts; also the best margin inside the bare band (no standard cuts) for the report."""
    d = line_dir(tau); nrm = np.array([-d[1], d[0]]); base = np.asarray(base, float)
    best = bestband = None
    for off in np.arange(-25.0, 25.0, 0.01):
        q = base + nrm * off
        h = {k: side_hit(f, d, q) for k, f in F.items()}
        ks = list(h)
        sl, bm = [], []
        for k in ks:
            o = h[ks[1] if k == ks[0] else ks[0]]
            c0, c1 = CUTS[cut_for(tau, h[k], o)]
            sl.append(min(h[k]["s0"] - c0, c1 - h[k]["s1"]))
            bm.append(min(h[k]["s0"] + BAND_W / 2, BAND_W / 2 - h[k]["s1"]))
        if best is None or min(sl) > best[0]:
            best = (min(sl), off, h)
        if bestband is None or min(bm) > bestband[0]:
            bestband = (min(bm), off)
    slack, off, h = best
    ks = list(h)
    res = dict(tilt=tau, line_offset_mm=round(off, 2), slack_in_standard_cuts_mm=round(slack, 2),
               best_margin_in_band_mm=round(bestband[0], 2), q=(base + nrm * off).tolist(), d=d.tolist(), sides={})
    for k in ks:
        o = h[ks[1] if k == ks[0] else ks[0]]
        cn = cut_for(tau, h[k], o)
        res["sides"][k] = dict(front_view=F[k]["front_name"], incidence_deg=round(h[k]["inc"], 2), ang=h[k]["ang"], c=h[k]["c"],
                               needed_s=[round(h[k]["s0"], 2), round(h[k]["s1"], 2)], cut=cn, cut_s=list(CUTS[cn]))
    return res


def stiffener_polys():
    a = AXIS_X; ps = []
    for sx in (-1, 1):
        x0 = a + sx * STIFF_PAIR_X - STIFF_W / 2
        ps.append((sbox(x0, STIFF_PAIR_Y[0], x0 + STIFF_W, STIFF_PAIR_Y[1]), STIFF_H))
    ps.append((sbox(a - STIFF_PAIR_X - STIFF_W / 2, STIFF_BRIDGE_Y - STIFF_W / 2, a + STIFF_PAIR_X + STIFF_W / 2, STIFF_BRIDGE_Y + STIFF_W / 2), STIFF_H))
    ps.append((sbox(a - STIFF_MID_W / 2, STIFF_MID_Y[0], a + STIFF_MID_W / 2, STIFF_MID_Y[1]), STIFF_H))
    for x0, y0, x1, y1, h in STIFF_EXTRA:
        ps.append((sbox(a + x0, y0, a + x1, y1), h))
    return ps


def build():
    parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    F = side_frames(out1, in1)
    assert NOTCH_AT == 0.5 and P7.NOTCH_AT == 0.5
    log = dict(v6=dict(snap_y=log6["snap_y"], snap=log6["snap"]))
    log["bands"] = {s: dict(front_view=f["front_name"], centre_outer=np.round(f["p_out"], 3).tolist(),
                            outer_line=np.round(f["outer_seg"], 3).tolist(),
                            side_angle_to_axis_deg=round(float(np.degrees(np.arctan2(abs(f["t"][0]), f["t"][1]))), 2),
                            wall_mm=round(f["wall"], 3), outer_straight_len=round(f["outer_len"], 2))
                    for s, f in F.items()}
    log["params"] = dict(CONDUIT=[CONDUIT_W, CONDUIT_H, CONDUIT_CLR, CONDUIT_IN], ANG_MAX=ANG_MAX, BAND=[BAND_W, BAND_D],
                         BAND_SKIN=BAND_SKIN, TICKS=TICKS, CUTS=CUTS, RIB_GAP=RIB_GAP, RIB_BAND_GAP=RIB_BAND_GAP,
                         RIB_PIECE_L=RIB_PIECE_L, STIFF_EXTRA=STIFF_EXTRA)
    log["passthrough"] = {f"{t:+.0f}": passthrough(F, t) for t in TILTS}
    # ---------------- cover
    cuts = []
    for f in F.values():
        cuts += [band_cut(f)] + tick_cuts(f)
    cover = D(parts["cover"], *cuts)
    # ---------------- bracket
    brc6 = parts["bracket"]
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    RP = {k: relief_poly(f) for k, f in F.items()}
    rem, add, rib_log = [], [], {}
    for r in ribs:
        side = "xneg" if r.centroid.x < AXIS_X else "xpos"
        f = F[side]
        T = np.c_[f["t"], -f["n"]]
        loc = Polygon((np.asarray(r.exterior.coords) - f["p_in"]) @ T)
        s0, s1 = loc.bounds[0], loc.bounds[2]
        pieces = {}
        for name, win, sgn in (("round_end", (s0, s0 + RIB_PIECE_L), -1), ("tip", (s1 - RIB_PIECE_L, s1), 1)):
            pc = loc.intersection(sbox(win[0], -50, win[1], 50)).minimum_rotated_rectangle

            def ok_at(sh):
                q = affinity.translate(pc, sgn * sh, 0)
                return q.distance(RP[side]) >= RIB_GAP and min(abs(q.bounds[0]), abs(q.bounds[2])) - BAND_W / 2 >= RIB_BAND_GAP \
                    and q.bounds[0] * q.bounds[2] > 0
            lo_, hi_ = 0.0, 80.0
            if not ok_at(0.0):
                for _ in range(60):
                    mid = (lo_ + hi_) / 2
                    if ok_at(mid):
                        hi_ = mid
                    else:
                        lo_ = mid
                sh = hi_
            else:
                sh = 0.0
            pc2 = affinity.translate(pc, sgn * sh, 0)
            pcc = to_cover_poly(f, pc2)
            add.append(prism(pcc, zr0, z_in + 0.3))
            pieces[name] = dict(s=np.round([pc2.bounds[0], pc2.bounds[2]], 2).tolist(),
                                w=np.round([pc2.bounds[1], pc2.bounds[3]], 2).tolist(),
                                y_cover=np.round([pcc.bounds[1], pcc.bounds[3]], 2).tolist(),
                                gap_to_band_edge_mm=round(min(abs(pc2.bounds[0]), abs(pc2.bounds[2])) - BAND_W / 2, 2),
                                gap_to_relief_mm=round(pc2.distance(RP[side]), 2), length=round(pc2.bounds[2] - pc2.bounds[0], 2),
                                end_to_straight_end_mm=round(f["outer_len"] / 2 - max(abs(pc2.bounds[0]), abs(pc2.bounds[2])), 2))
        rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
        rib_log[f["front_name"]] = dict(v6_rib_s=np.round([s0, s1], 2).tolist(), pieces=pieces)
    log["ribs_split"] = rib_log
    stiff = [prism(p, z_in - h, z_in + 0.3) for p, h in stiffener_polys()]
    reliefs = [l_sw(F[k], RP[k], zr0 - 2, RIM_Z + 1) for k in F]
    brf = D(brf6, *[tf(m) for m in rem])
    brf = U(brf, *[tf(m) for m in add + stiff])
    brf = D(brf, *[tf(m) for m in reliefs])
    brc = brf.copy(); brc.apply_transform(M)
    log["relief_local_bounds(s,w)"] = {F[k]["front_name"]: np.round(RP[k].intersection(sbox(-200, -50, 200, 0)).bounds, 2).tolist() for k in F}
    parts = dict(parts)
    parts["cover"] = cover
    parts["bracket"] = brc
    # test bodies: (a) pass-through channel pairs for each tilt (both ends 10 mm in); (b) the extreme +-45 single channels
    tests = {}
    for tk, pt in log["passthrough"].items():
        for k, sd in pt["sides"].items():
            tests[f"pass{tk}_{F[k]['front_name']}"] = channel_body(F[k], sd["ang"], sd["c"])
    for f in F.values():
        for a in (ANG_MAX, -ANG_MAX):
            lo, hi = admissible(f, a)
            for nm, c in (("lo", lo), ("hi", hi)):
                tests[f"single_{f['front_name']}_{a:+.0f}_{nm}"] = channel_body(f, a, c)
    return parts, ph, M, brf, tests, F, RP, log, (out0, in0, out1, in1)


def export(parts, ph, brf, tests, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        save(m, asm / f"{n}.stl")
    for k, m in tests.items():
        save(m, asm / f"channel_{k}.stl")
    save(parts["cover"], OUT / "pinrus_v9.stl")
    save(brf, OUT / "pinruswall_v9.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    shutil.copyfile(P6.OUT / "motor_strap_v6.stl", OUT / "motor_strap_v9.stl")    # unchanged part
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, brf, tests, F, RP, log, _ = build()
    export(parts, ph, brf, tests, log)
    for n, m in parts.items():
        print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps({k: log[k] for k in ("passthrough", "ribs_split", "relief_local_bounds(s,w)")}, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
