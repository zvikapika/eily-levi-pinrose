"""Pinrose unit v8 = v7 with ONE wide knife-cut band per straight side, for a channel at up to +-45 deg (Eily, 2026-12-02).

Eily's sim layout puts every unit within 45 deg of square to one of its straight sides, so the 17 x 17 channel must be
able to come in at any angle from -45 to +45 deg and reach 10 mm into the unit (the cut end of the channel is hidden
inside). Instead of the v7 U-score (fixed 18 mm tab) each straight side now has:

BAND (cover `pinrus_v8.stl`): a 27 x 17.5 mm thin-wall band, centred exactly on the middle of the outer straight
  line (as v7), from the back rim down. Inside the band the 1.6 mm wall is thinned from the INSIDE to BAND_SKIN = 0.8 mm
  (exactly 2 lines of a 0.4 nozzle); the outer face is untouched. Eily cuts the opening she needs anywhere inside it
  with a utility knife (2 vertical cuts), bends the piece out and it breaks along the sharp inner corner at the band's
  bottom edge. 27 mm = the opening a 17 mm channel needs at 45 deg (17/cos45 + 1.6 tan45 + 2 x 0.5 = 26.6).
  Faint guide ticks are recessed into the thick wall just below the band (centre, +-9 = the 18 mm square opening,
  +-13.5 = the band edges); they never touch the band skin.
BRACKET (`pinruswall_v8.stl`): the relief on each side is the exact envelope of every allowed channel position
  (any angle -45..+45, any offset whose opening fits the band, 10 mm deep perpendicular to the side) + 0.5 mm.
  The two cover-locking side ribs ("cubes") are SPLIT (Eily, Dec 2): on each side one piece toward the tip and one
  toward the round end, both >= RIB_GAP from the relief and well clear of the band edges; each piece is RIB_PIECE_L
  long, so the total lock length is >= v7. Stiffening ribs on the plate's inner face replace what the wider reliefs
  take away (single-screw mounting at least as stiff as v6, see checks_v8).
Unchanged from v7/v6: shell outside, cup, motor housing, straps, nut bosses, in-plane snaps, wall screws, wire gate,
ring. The v7 open-left/right alternative covers are dropped.

Run: cad/.venv/bin/python cad/pinrose_v8.py   (then checks_v8.py, render_v8.py, step_v8.py; scripts/run_all_v8.sh)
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

# ============================== v8 PARAMETERS ==============================
CONDUIT_W = 17.0        # channel width (along the wall line)
CONDUIT_H = 17.0        # channel height (stand-off from the gallery wall)
CONDUIT_CLR = 0.5       # play per side / on top
CONDUIT_IN = 10.0       # max depth of any part of the channel past the inner wall face (perpendicular to the side)
ANG_MAX = 45.0          # channel may come in at -ANG_MAX..+ANG_MAX off square (in the wall plane)
NOTCH_AT = 0.5          # band centre = middle of the outer straight line (Eily: exactly the middle, never shifted)
BAND_W = 27.0           # band width along the wall (>= 17/cos45 + wall*tan45 + 2*clr = 26.6)
BAND_D = CONDUIT_H + CONDUIT_CLR    # 17.5 from the back rim
BAND_SKIN = 0.8         # wall left in the band (outer skin): 2 lines of a 0.4 nozzle
# guide ticks (inside, recessed into the thick wall right below the band; s positions from the band centre)
TICKS = ((0.0, 4.0), (-9.0, 3.0), (9.0, 3.0), (-13.5, 2.0), (13.5, 2.0))   # (s, length down from the band edge)
TICK_W = 0.6
TICK_DEPTH = 0.4        # into the 1.6 wall from inside (1.2 left, no effect on the outer face)
# bracket
RELIEF_CLR = CONDUIT_CLR
RIB_GAP = 3.0           # side-rib piece <-> relief, min distance
RIB_PIECE_L = 12.0      # length of each split rib piece along the wall (v7 rib: 20.5 -> 2 x 12 = 24)
# stiffeners on the plate's inner face (cover-frame xy polygons as (x-offset from the axis, y) rectangles)
STIFF_H = 4.0           # below the plate's inner face (z 43-47)
STIFF_W = 2.0
STIFF_PAIR_X = 5.75     # pair flanking the y 95 wall screw (0.5 clear of the Ø8.5 countersink rim)
STIFF_PAIR_Y = (44.0, 102.0)
STIFF_MID_Y = (101.5, 128.0)   # single rib on the axis past the screw head, through the narrow neck
STIFF_MID_W = 3.0
STIFF_BRIDGE_Y = 101.0  # cross rib tying the pair to the centre rib (y centre, width STIFF_W); csk rim ends at y 99.25
# ===========================================================================
OUT = V.HERE / "out_v8"
OUT.mkdir(exist_ok=True)


def to_cover_poly(f, poly):
    M = lmat(f)
    c = np.asarray(poly.exterior.coords)
    return Polygon((M[:2, :2] @ c.T).T + M[:2, 3])


def admissible(f, ang):
    """offset range (s of the channel centre line at the OUTER face) for which the channel footprint on the outer and
    on the inner face, plus CONDUIT_CLR, stays inside the band. None if it doesn't fit."""
    th = np.radians(ang)
    hw = CONDUIT_W / 2 / np.cos(th)
    sh = f["wall"] * np.tan(th)                 # footprint shift outer -> inner face
    lo = -BAND_W / 2 + CONDUIT_CLR + hw - min(0.0, sh)
    hi = BAND_W / 2 - CONDUIT_CLR - hw - max(0.0, sh)
    return (lo, hi) if lo <= hi + 1e-9 else None


def channel_poly(f, ang, c, inside=CONDUIT_IN, outside=30.0, extra=0.0):
    """channel plan (s, w) in the side frame: centre line through (c, wall) at angle ang, cut at w = -inside
    (end cut parallel to the side) and running outside to w = wall + outside. extra widens it per side."""
    th = np.radians(ang)
    u = np.array([np.sin(th), -np.cos(th)]); nrm = np.array([np.cos(th), np.sin(th)])
    p = np.array([c, f["wall"]])
    p0, p1 = p - u * 80, p + u * 80
    hw = CONDUIT_W / 2 + extra
    strip = Polygon([p0 - nrm * hw, p1 - nrm * hw, p1 + nrm * hw, p0 + nrm * hw])
    return strip.intersection(sbox(-200, -inside, 200, f["wall"] + outside))


def channel_body(f, ang, c):
    return l_sw(f, channel_poly(f, ang, c), RIM_Z - CONDUIT_H, RIM_Z)


def envelope(f, step=0.5):
    """every allowed channel (angle x offset), inside part only (w <= wall)."""
    polys = []
    for a in np.arange(-ANG_MAX, ANG_MAX + 1e-9, step):
        r = admissible(f, a)
        if r is None:
            continue
        lo, hi = r
        polys.append(unary_union([channel_poly(f, a, lo, outside=0.0), channel_poly(f, a, hi, outside=0.0)]).convex_hull)
    return unary_union(polys)


def relief_poly(f):
    """envelope + clearance, plus the band strip out past the wall (the bracket never reaches the wall anyway)."""
    env = envelope(f).buffer(RELIEF_CLR, join_style="mitre")
    return unary_union([env.intersection(sbox(-200, -50, 200, f["wall"] + 3)),
                        sbox(-BAND_W / 2, 0.0, BAND_W / 2, f["wall"] + 3)]).simplify(0.01)


def band_cut(f):
    """thin the wall inside the band from the inside: w from -1 to wall - skin, z from the band bottom up."""
    return box_l(f, -BAND_W / 2, BAND_W / 2, -1.0, f["wall"] - BAND_SKIN, RIM_Z - BAND_D, RIM_Z + 1)


def band_open(f):
    """the whole band cut away (check helper: the largest opening she can make)."""
    return box_l(f, -BAND_W / 2, BAND_W / 2, -1.0, f["wall"] + 1.0, RIM_Z - BAND_D, RIM_Z + 1)


def tick_cuts(f):
    zb = RIM_Z - BAND_D
    return [box_l(f, s - TICK_W / 2, s + TICK_W / 2, -1.0, TICK_DEPTH, zb - L, zb + 0.5) for s, L in TICKS]


def stiffener_polys():
    a = AXIS_X; ps = []
    for sx in (-1, 1):
        x0 = a + sx * STIFF_PAIR_X - STIFF_W / 2
        ps.append(sbox(x0, STIFF_PAIR_Y[0], x0 + STIFF_W, STIFF_PAIR_Y[1]))
    ps.append(sbox(a - STIFF_PAIR_X - STIFF_W / 2, STIFF_BRIDGE_Y - STIFF_W / 2, a + STIFF_PAIR_X + STIFF_W / 2, STIFF_BRIDGE_Y + STIFF_W / 2))
    ps.append(sbox(a - STIFF_MID_W / 2, STIFF_MID_Y[0], a + STIFF_MID_W / 2, STIFF_MID_Y[1]))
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
                            centre_is_outer_line_middle_err_mm=round(float(np.linalg.norm(
                                f["p_out"] - np.mean(f["outer_seg"], axis=0))), 4),
                            wall_mm=round(f["wall"], 3), outer_straight_len=round(f["outer_len"], 2))
                    for s, f in F.items()}
    log["params"] = dict(CONDUIT=[CONDUIT_W, CONDUIT_H, CONDUIT_CLR, CONDUIT_IN], ANG_MAX=ANG_MAX, BAND=[BAND_W, BAND_D],
                         BAND_SKIN=BAND_SKIN, TICKS=TICKS, RIB_GAP=RIB_GAP, RIB_PIECE_L=RIB_PIECE_L)
    log["opening_needed_by_angle_mm"] = {int(a): round(CONDUIT_W / np.cos(np.radians(a)) + 1.6 * np.tan(np.radians(a)) + 2 * CONDUIT_CLR, 2)
                                         for a in (0, 10, 15, 20, 25, 30, 35, 40, 45)}
    # ---------------- cover: thinned band + ticks, both sides
    cuts = []
    for f in F.values():
        cuts += [band_cut(f)] + tick_cuts(f)
    cover = D(parts["cover"], *cuts)
    # ---------------- bracket (booleans in the bracket FILE frame; tools built in the cover frame)
    brc6 = parts["bracket"]
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    RP = {k: relief_poly(f) for k, f in F.items()}
    RPc = {k: to_cover_poly(F[k], RP[k]) for k in F}
    rem, add, rib_log = [], [], {}
    for r in ribs:
        side = "xneg" if r.centroid.x < AXIS_X else "xpos"
        f = F[side]
        T = np.c_[f["t"], -f["n"]]                 # cover xy -> (s, w)
        loc = Polygon((np.asarray(r.exterior.coords) - f["p_in"]) @ T)
        s0, s1 = loc.bounds[0], loc.bounds[2]
        pieces = {}
        for name, win, sgn in (("round_end", (s0, s0 + RIB_PIECE_L), -1), ("tip", (s1 - RIB_PIECE_L, s1), 1)):
            pc = loc.intersection(sbox(win[0], -50, win[1], 50)).minimum_rotated_rectangle   # v6 rib is a 20 x 4.7 box
            # slide along the wall (sgn: away from the band) until RIB_GAP from the relief
            lo_, hi_ = 0.0, 80.0
            if pc.distance(RP[side]) < RIB_GAP:
                for _ in range(60):
                    mid = (lo_ + hi_) / 2
                    if affinity.translate(pc, sgn * mid, 0).distance(RP[side]) >= RIB_GAP:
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
                                gap_to_relief_mm=round(pc2.distance(RP[side]), 2), length=round(pc2.bounds[2] - pc2.bounds[0], 2))
        rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
        rib_log[f["front_name"]] = dict(v6_rib_s=np.round([s0, s1], 2).tolist(), pieces=pieces)
    log["ribs_split"] = rib_log
    stiff = [prism(p, z_in - STIFF_H, z_in + 0.3) for p in stiffener_polys()]
    reliefs = [l_sw(F[k], RP[k], zr0 - 2, RIM_Z + 1) for k in F]
    brf = D(brf6, *[tf(m) for m in rem])
    brf = U(brf, *[tf(m) for m in add + stiff])
    brf = D(brf, *[tf(m) for m in reliefs])
    brc = brf.copy(); brc.apply_transform(M)
    log["relief_local_bounds(s,w)"] = {F[k]["front_name"]: np.round(RP[k].intersection(sbox(-200, -50, 200, 0)).bounds, 2).tolist() for k in F}
    parts = dict(parts)
    parts["cover"] = cover
    parts["bracket"] = brc
    # test channels: 0 deg centred, +45, -45 (each the only offset that fits), both sides
    tests = {}
    for f in F.values():
        for a in (0.0, ANG_MAX, -ANG_MAX):
            lo, hi = admissible(f, a)
            tests[f"{f['front_name']}_{a:+.0f}"] = channel_body(f, a, (lo + hi) / 2)
    return parts, ph, M, brf, tests, F, RP, log, (out0, in0, out1, in1)


def export(parts, ph, brf, tests, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        save(m, asm / f"{n}.stl")
    for k, m in tests.items():
        save(m, asm / f"channel_{k}.stl")
    save(parts["cover"], OUT / "pinrus_v8.stl")
    save(brf, OUT / "pinruswall_v8.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    shutil.copyfile(P6.OUT / "motor_strap_v6.stl", OUT / "motor_strap_v8.stl")    # unchanged part
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, brf, tests, F, RP, log, _ = build()
    export(parts, ph, brf, tests, log)
    for n, m in parts.items():
        print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps(log, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
