"""Pinrose unit v7 = v6 + printed openings for the electric channel (Eily, 2026-12-01).

Eily cut every printed unit by hand (cad/jig) so the 17 x 17 electric channel can come in through the middle of a
straight (diagonal) side. v7 makes the unit ready for it, on EITHER side, with ONE cover and ONE bracket:

KNOCK-OUT (main, `pinrus_v7.stl`): on both straight sides, at the middle of the outer straight line, the cover wall
  carries a U-shaped score on its INSIDE face that outlines the notch (18 wide x 17.5 deep from the rim, the jig's
  size). The score is a 1.0 wide groove 0.8 deep, so 0.8 mm of the 1.6 mm wall is left: the outer skin is untouched
  (outside look unchanged), the panel is held on 3 edges and survives handling, and a utility knife run along the
  two side grooves from the inside (then bend the tab out, it breaks on the bottom groove) frees it in a minute.
BRACKET (`pinruswall_v7.stl`, the same for every unit): permanently relieved on both sides behind the notch
  (20 wide x 10.5 deep from the inner wall face, plate + everything below it), so the channel can reach 10 mm into
  the unit without catching. The two side ribs ("cubes") that sat right there (y 59-80, ending in the notch zone)
  are moved toward the round end, 3 mm clear of the relief. Two stiffening ribs on the plate's inner face along the
  axis (either side of the wall screw at y 95) give the narrowed plate back more than its v6 bending stiffness.
ALTERNATIVE (Eily's option 1, `alt_open_sides/`): covers with the notch already open on one side
  (`pinrus_v7_open_left.stl` / `_open_right.stl`, named as seen from the FRONT with the tip up). They use the same
  v7 bracket.
Unchanged from v6: shell, cup, motor housing, straps, nut bosses, the in-plane snaps (cover lock), wall screws,
wire gate, ring.

Run: cad/.venv/bin/python cad/pinrose_v7.py   (then checks_v7.py, render_v7.py, step_v7.py; scripts/run_all_v7.sh)
"""
import json
import numpy as np
import trimesh
from shapely.geometry import Polygon
from shapely import affinity
import pinrose_v2 as V
import pinrose_v6 as P6
from pinrose_v2 import U, D, I, prism, save, RIM_Z, AXIS_X, REF

# ============================== v7 PARAMETERS ==============================
# electric channel (#1 to confirm). Default = the 17 x 17 channel her cutting jig is made for (jig/notch_jig.py:
# NOTCH_W 18 = 17 + 1 play, NOTCH_D 17.5 from the rim).
CONDUIT_W = 17.0        # channel width (along the wall line)
CONDUIT_H = 17.0        # channel height (= how far it stands off the gallery wall)
CONDUIT_CLR = 0.5       # play per side / on top
CONDUIT_IN = 10.0       # how far the channel reaches into the unit past the inner wall face (Eily: ~1 cm)
NOTCH_W = CONDUIT_W + 2 * CONDUIT_CLR      # 18.0  opening width along the wall
NOTCH_D = CONDUIT_H + CONDUIT_CLR          # 17.5  opening depth from the rim (wall side)
NOTCH_AT = 0.5          # opening centre as a fraction of the OUTER straight line (0.5 = the middle)
# knock-out score (cover, inner face)
KO_GROOVE_W = 1.0       # groove width
KO_SKIN = 0.8           # wall left under the groove (outer skin, 2 lines of a 0.4 nozzle); wall is 1.6
# bracket relief behind each opening
RELIEF_SIDE = 1.0       # extra width per side beyond the opening (channel may come in a few degrees off square)
RELIEF_DEPTH = CONDUIT_IN + CONDUIT_CLR    # 10.5 from the inner wall face
RIB_GAP = 3.0           # moved side rib ("cube") end <-> relief edge
# bracket stiffeners (inner face, along the axis, either side of the y 95 wall screw)
STIFFEN = True
STIFF_X = 5.75          # rib centre from the axis (screw head Ø8.5 -> 0.5 mm clear of the countersink rim)
STIFF_W = 2.0
STIFF_H = 4.0           # below the plate's inner face (z 43-47); strap top is z 28.5
STIFF_Y = (66.0, 116.0) # covers the relief zone (y ~73-97) with margin
# ===========================================================================
OUT = V.HERE / "out_v7"
OUT.mkdir(exist_ok=True)
ALT = OUT / "alt_open_sides"
ALT.mkdir(exist_ok=True)


def side_frames(out1, in1):
    """the two straight sides: notch centre on the outer line, inner-face point, along-wall t (+y), inward n."""
    fr = {}
    for poly, key in ((out1, "outer"), (in1, "inner")):
        c = np.asarray(poly.simplify(0.05).exterior.coords)
        segs = sorted([(np.linalg.norm(c[i + 1] - c[i]), c[i], c[i + 1]) for i in range(len(c) - 1)], key=lambda s: -s[0])[:2]
        for L, a, b in segs:
            if a[1] > b[1]:
                a, b = b, a
            side = "xneg" if (a[0] + b[0]) / 2 < AXIS_X else "xpos"
            fr.setdefault(side, {})[key] = (a, b, L)
    res = {}
    for side, d in fr.items():
        a, b, L = d["outer"]
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([t[1], -t[0]]) if side == "xneg" else np.array([-t[1], t[0]])   # toward the axis
        p_out = a + NOTCH_AT * (b - a)
        ai, bi, _ = d["inner"]
        ti = (bi - ai) / np.linalg.norm(bi - ai)
        # foot of p_out on the inner line
        p_in = ai + np.dot(p_out - ai, ti) * ti
        wall = float(np.linalg.norm(p_in - p_out))
        # front-view naming: viewer in front of the visible face (z < 0), tip up -> screen right = -x
        front = "right" if side == "xneg" else "left"
        res[side] = dict(t=t, n=n, p_out=p_out, p_in=p_in, wall=wall, outer_len=float(L), front_name=front,
                         outer_seg=[a.tolist(), b.tolist()])
    return res


def lmat(f):
    """local (s along the wall, w outward from the INNER face, z) -> cover frame."""
    t, n, p = f["t"], f["n"], f["p_in"]
    M = np.eye(4)
    M[:2, 0] = t; M[:2, 1] = -n; M[:2, 3] = p
    return M


def l_sw(f, poly, z0, z1):
    m = prism(poly, z0, z1); m.apply_transform(lmat(f))
    if m.volume < 0:
        m.invert()
    return m


def l_wz(f, pts_wz, s0, s1):
    """polygon in (w, z) extruded along s0..s1."""
    m = V.xz_prism(pts_wz, s0, s1)          # (x=w, y=s, z)
    S = np.array([[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1.0]])   # -> (s, w, z)
    m.apply_transform(S)
    m.apply_transform(lmat(f))
    m.fix_normals()
    return m


def box_l(f, s0, s1, w0, w1, z0, z1):
    return l_sw(f, Polygon([(s0, w0), (s1, w0), (s1, w1), (s0, w1)]), z0, z1)


def knockout_cuts(f):
    """U-score on the inside face: 2 vertical grooves on the opening's side edges + 1 bottom groove (45 deg roof)."""
    hw, g, dep = NOTCH_W / 2, KO_GROOVE_W, f["wall"] - KO_SKIN
    zb = RIM_Z - NOTCH_D
    cuts = []
    for e in (-hw, hw):
        cuts.append(box_l(f, e - g / 2, e + g / 2, -1.0, dep, zb - g / 2, RIM_Z + 1))
    # bottom groove: floor at zb - g/2 (prints on solid wall), roof rises at 45 deg toward the cavity
    pts = [(-1.0, zb - g / 2), (dep, zb - g / 2), (dep, zb + g / 2), (0.0, zb + g / 2 + dep), (-1.0, zb + g / 2 + dep)]
    cuts.append(l_wz(f, pts, -hw - g / 2, hw + g / 2))
    return cuts


def notch_cut(f):
    return box_l(f, -NOTCH_W / 2, NOTCH_W / 2, -1.0, f["wall"] + 1.0, RIM_Z - NOTCH_D, RIM_Z + 1)


def conduit_body(f, ang_deg=0.0, inside=CONDUIT_IN, outside=30.0):
    """test channel: CONDUIT_W x CONDUIT_H lying on the wall (z RIM_Z-H..RIM_Z), entering square to the side
    (rotated by ang about the opening centre in the wall plane)."""
    hw = CONDUIT_W / 2
    poly = Polygon([(-hw, -inside), (hw, -inside), (hw, f["wall"] + outside), (-hw, f["wall"] + outside)])
    poly = affinity.rotate(poly, ang_deg, origin=(0, f["wall"]), use_radians=False)
    return l_sw(f, poly, RIM_Z - CONDUIT_H, RIM_Z)


def relief_poly(f):
    hw = NOTCH_W / 2 + RELIEF_SIDE
    return Polygon([(-hw, -RELIEF_DEPTH), (hw, -RELIEF_DEPTH), (hw, 5.0), (-hw, 5.0)])


def build():
    parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    F = side_frames(out1, in1)
    log = dict(v6=dict(snap_y=log6["snap_y"], snap=log6["snap"]))
    log["openings"] = {s: dict(front_view=f["front_name"], centre_outer=np.round(f["p_out"], 2).tolist(),
                               centre_inner=np.round(f["p_in"], 2).tolist(), wall_mm=round(f["wall"], 3),
                               outer_straight_len=round(f["outer_len"], 2), along=np.round(f["t"], 4).tolist())
                       for s, f in F.items()}
    log["params"] = dict(CONDUIT_W=CONDUIT_W, CONDUIT_H=CONDUIT_H, CONDUIT_CLR=CONDUIT_CLR, CONDUIT_IN=CONDUIT_IN,
                         NOTCH_W=NOTCH_W, NOTCH_D=NOTCH_D, KO_GROOVE_W=KO_GROOVE_W, KO_SKIN=KO_SKIN,
                         RELIEF=[NOTCH_W + 2 * RELIEF_SIDE, RELIEF_DEPTH], RIB_GAP=RIB_GAP,
                         STIFF=[STIFFEN, STIFF_X, STIFF_W, STIFF_H, list(STIFF_Y)])
    cover6 = parts["cover"]
    # ---------------- covers
    ko = []
    for f in F.values():
        ko += knockout_cuts(f)
    cover = D(cover6, *ko)
    open_covers = {f["front_name"]: D(cover6, notch_cut(f)) for f in F.values()}
    # ---------------- bracket (booleans in the bracket's FILE frame, tools built in the cover frame)
    brc6 = parts["bracket"]
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in ribs]
    zr0 = float(brc6.bounds[0][2])            # rib bottom (z 36)
    z_in = RIM_Z - V.BRACKET_T                # plate inner face (z 47)
    rem, add, rib_log = [], [], {}
    for r in ribs:
        side = "xneg" if r.centroid.x < AXIS_X else "xpos"
        f = F[side]
        pts = np.asarray(r.exterior.coords)
        s_local = (pts - f["p_in"]) @ f["t"]
        s_max = float(s_local.max())
        s_target = -(NOTCH_W / 2 + RELIEF_SIDE) - RIB_GAP
        shift = min(0.0, s_target - s_max)
        moved = affinity.translate(r, *(shift * f["t"]))
        rem.append(prism(r.buffer(0.3, join_style=2), zr0 - 1, z_in))
        add.append(prism(moved, zr0, z_in + 0.3))
        rib_log[f["front_name"]] = dict(shift_along_wall=round(shift, 2), y_before=np.round([r.bounds[1], r.bounds[3]], 2).tolist(),
                                       y_after=np.round([moved.bounds[1], moved.bounds[3]], 2).tolist())
    log["ribs_moved"] = rib_log
    stiff = []
    if STIFFEN:
        for sx in (-1, 1):
            x0 = AXIS_X + sx * STIFF_X - STIFF_W / 2
            stiff.append(prism(Polygon([(x0, STIFF_Y[0]), (x0 + STIFF_W, STIFF_Y[0]), (x0 + STIFF_W, STIFF_Y[1]), (x0, STIFF_Y[1])]),
                               z_in - STIFF_H, z_in + 0.3))
    reliefs = []
    for f in F.values():
        rp = relief_poly(f)
        reliefs.append(l_sw(f, rp, zr0 - 2, RIM_Z + 1))
    brf = D(brf6, *[tf(m) for m in rem])
    brf = U(brf, *[tf(m) for m in add + stiff])
    brf = D(brf, *[tf(m) for m in reliefs])
    brc = brf.copy(); brc.apply_transform(M)
    parts = dict(parts)
    parts["cover"] = cover
    parts["bracket"] = brc
    tests = {f["front_name"]: conduit_body(f) for f in F.values()}
    return parts, ph, M, brf, open_covers, tests, F, log, (out0, in0, out1, in1)


def export(parts, ph, brf, open_covers, tests, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        save(m, asm / f"{n}.stl")
    for k, m in open_covers.items():
        save(m, asm / f"cover_open_{k}.stl")
        save(m, ALT / f"pinrus_v7_open_{k}.stl")
    for k, m in tests.items():
        save(m, asm / f"conduit_test_{k}.stl")
    save(parts["cover"], OUT / "pinrus_v7.stl")
    save(brf, OUT / "pinruswall_v7.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    shutil.copyfile(P6.OUT / "motor_strap_v6.stl", OUT / "motor_strap_v7.stl")    # unchanged part
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, brf, oc, tests, F, log, _ = build()
    export(parts, ph, brf, oc, tests, log)
    for n, m in {**parts, **{f"open_{k}": v for k, v in oc.items()}}.items():
        print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps(log, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
