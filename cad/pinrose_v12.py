"""Pinrose unit v12: 7 COMPLETE unit sets (cover + its own wall bracket) for the types 0, +12, -14, +25, -27, +38, -40 deg,
with exact printed U-notches, and the real straight 17 x 17 channel passing CONTINUOUSLY through each unit (Eily, Dec 9).

Type = angle tau of the channel line vs square-to-the-unit's-long-axis, sign as v10/v11:
  +tau = seen from the FRONT (from the room) with the channel horizontal, the unit is turned COUNTER-CLOCKWISE by tau.
Line placement = v10 (`pinrose_v10.OFFSETS`, perpendicular offsets through BASE).

COVER (`cover_<type>.stl`) = v6/v8 shell (no band) + per straight side the v10 NOTCH: U open to the wall-side rim, 17.5 deep,
  side faces PARALLEL to the channel, 0.3 clear per side. No fins / stops / stubs: the channel is not cut at the unit, it runs
  in one side and out the other in one straight line. Type label embossed on the inner floor (tip area), reads from the wall side.
  Prints front face down, rim up: notches open upward, label on an upward face -> no supports, no bridges.
BRACKET (`pinruswall_<type>.stl`, one per type) = v6 plate + v9 stiffeners + v10 web, then
  RELIEF  = the type's own channel strip (17 + 2 x 0.5) cut through the whole bracket, 17.5 deep from the wall face ...
  TUNNEL  = ... bridged by two side walls (2.5) along the channel and a roof (3.0) at z 29.5..32.5, so the one-piece bracket
            straddles the channel on the wall; a roof WINDOW near the motor's end cap lets the motor leads into the channel.
  LOCK RIBS split/slid per type >= RIB_GAP clear of the relief (v10 logic); SECOND WALL SCREW moved per type off the channel
  (the y 95 screw of v6 lies under the channel for every type); y 15.5 screw unchanged. Type label embossed on the inner face.
  Prints wall face down: the tunnel roof is an 18 mm bridge between its walls (no support).
Unchanged: shell outside, cup, motor housing, straps, nut bosses, snaps, wire gate, ring.

Run: bash scripts/run_all_v12.sh  (pinrose_v12.py -> checks_v12.py -> render_v12.py -> step_v12.py -> print/1_unit_v12)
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
from pinrose_v2 import U, D, I, prism, save, RIM_Z, AXIS_X, REF

# ============================== v12 PARAMETERS ==============================
TYPES = P10.TYPES                 # {"t0": 0, "p12": 12, "m14": -14, "p25": 25, "m27": -27, "p38": 38, "m40": -40}
OFFSETS = P10.OFFSETS             # v10 line placement
COUNTS = P10.COUNTS               # her Version 2 by nearest type: 8 / 12 / 5 / 4 / 4 / 6 / 11
LABEL = {"t0": "0", "p12": "+12", "m14": "-14", "p25": "+25", "m27": "-27", "p38": "+38", "m40": "-40"}
CH_W, CH_H, CH_WALL = P10.CH_W, P10.CH_H, P10.CH_WALL
NOTCH_CLR, NOTCH_D = P10.NOTCH_CLR, P10.NOTCH_D     # 0.3 per side, 17.5 from the rim
REL_CLR = 0.5                     # bracket relief: channel + 0.5 per side and over the front face -> 18.0 wide, 17.5 deep
TUN_WALL = 2.5                    # tunnel side walls
ROOF_T = 3.0                      # tunnel roof (z 29.5 .. 32.5)
TUN_INSET = 0.3                   # tunnel walls/roof stop this far inside the cover's inner face
WIN_L = 12.0                      # roof window along the channel (motor leads -> channel); the lid is opened there by hand
MOTOR_CAP = (AXIS_X, V.Y_FACE + V.MOTOR_L)          # motor end cap (terminals), plan
SCREW2_Y_PREF = 95.0              # v6 second screw; moved per type to the nearest clear y on the axis
SCREW2_TUN_GAP = 6.5              # screw axis <-> tunnel outer face (head/driver access r 5.75 + 0.75)
SCREW_ACCESS_R = 5.75             # stiffeners/web cleared round the second screw head
SCREW1_MIN_DY = 25.0
LBL_H_COVER, LBL_H_BRACKET = 8.0, 6.0               # cap height of the type text
LBL_PROUD = 0.6                   # embossed height
LBL_SINK = 0.3                    # sunk into the face it stands on (fuses)
LBL_FREE = 1.5                    # text keeps this far from any other feature
RIB_GAP, RIB_PIECE_L = P10.RIB_GAP, P10.RIB_PIECE_L
WEB_H, WEB_Y, WEB_HALF_W = P10.WEB_H, P10.WEB_Y, P10.WEB_HALF_W
# ============================================================================
OUT = V.HERE / "out_v12"
OUT.mkdir(exist_ok=True)
Z_ROOF1 = RIM_Z - CH_H - REL_CLR            # 32.5 = roof underside (relief depth 17.5)
Z_ROOF0 = Z_ROOF1 - ROOF_T                  # 29.5


def line_for(tn):
    tau = TYPES[tn]
    d, nrm = P10.dirs(tau)
    q = np.asarray(P10.BASE, float) + nrm * OFFSETS[tn]
    return q, d, nrm


def strip(q, d, nrm, hw, L=400.0, a0=None, a1=None):
    a0 = -L / 2 if a0 is None else a0
    a1 = L / 2 if a1 is None else a1
    return Polygon([q + d * a0 + nrm * hw, q + d * a1 + nrm * hw, q + d * a1 - nrm * hw, q + d * a0 - nrm * hw])


def text_polys(s, h, centre, mirror_x=False):
    """font outline of s (DejaVu Sans Bold), cap height h, centred on centre (plan). Even-odd -> shapely."""
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    tp = TextPath((0, 0), s, size=100.0, prop=FontProperties(family="DejaVu Sans", weight="bold"))
    ps = [Polygon(p).buffer(0) for p in tp.to_polygons(closed_only=True) if len(p) >= 4]
    ps = sorted([p for p in ps if p.area > 1e-3], key=lambda p: -p.area)
    g = Polygon()
    for p in ps:
        g = g.symmetric_difference(p)
    capH = TextPath((0, 0), "0", size=100.0, prop=FontProperties(family="DejaVu Sans", weight="bold")).get_extents().height
    g = affinity.scale(g, h / capH, h / capH, origin=(0, 0))
    if mirror_x:
        g = affinity.scale(g, -1, 1, origin=(0, 0))
    b = g.bounds
    g = affinity.translate(g, centre[0] - (b[0] + b[2]) / 2, centre[1] - (b[1] + b[3]) / 2)
    return g.simplify(0.01)


def place_label(s, h, free, cands, mirror_x=False):
    for hh in (h, 0.9 * h, 0.8 * h, 0.7 * h):
        for c in cands:
            g = text_polys(s, hh, c, mirror_x)
            if free.contains(g.buffer(LBL_FREE)):
                return g, (float(c[0]), float(c[1]), round(hh, 2))
    raise RuntimeError(f"no room for label {s}")


def label_prisms(g, z0, z1):
    ms = [prism(p, z0, z1) for p in getattr(g, "geoms", [g]) if p.area > 0.01]
    assert all(m.is_volume for m in ms)
    return ms


def free_region(mesh, z, base_poly, keep_out=()):
    sec = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    occ = Polygon()
    if sec is not None:
        for e in sec.discrete:                   # even-odd: wall rings = outer loop xor inner loop
            if len(e) >= 4:
                occ = occ.symmetric_difference(Polygon(e[:, :2]).buffer(0))
    # occ includes the walls (ring around base_poly) -> free = interior minus features
    feats = occ.intersection(base_poly.buffer(-0.05))
    fr = base_poly.difference(feats.buffer(0.01))
    for k in keep_out:
        fr = fr.difference(k)
    return fr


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
    log["params"] = dict(CH=[CH_W, CH_H, CH_WALL], NOTCH_CLR=NOTCH_CLR, NOTCH_D=NOTCH_D, REL_CLR=REL_CLR, TUN_WALL=TUN_WALL,
                         ROOF=[Z_ROOF0, Z_ROOF1], WIN_L=WIN_L, TYPES=TYPES, OFFSETS=OFFSETS, COUNTS=COUNTS, LABEL=LABEL,
                         sign="+tau = seen from the front with the channel horizontal, unit turned counter-clockwise by tau")
    cover6 = parts["cover"]
    brc6 = parts["bracket"]
    # ---- free floor (z 3.3, just above the inner floor) for the cover label, free bracket face (z 46.7) for its label
    floor_free = free_region(cover6, V.FLOOR_T + 0.3, in1.buffer(-1.0))
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    v6ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    v6ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in v6ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    covers, brackets, types, chans = {}, {}, {}, {}
    plate_in = in1.buffer(-TUN_INSET, join_style="mitre")
    for tn, tau in TYPES.items():
        q, d, nrm = line_for(tn)
        E, _q, _d = P10.ends_for(F, tau, OFFSETS[tn])
        rec = {}
        # ------------------------------------------------ cover: notches + label
        cuts = [prism(e.notch_plan(), RIM_Z - NOTCH_D, RIM_Z + 1) for e in E.values()]
        for k, e in E.items():
            r = e.side_report()
            for x in ("short_edge", "insertion_short_edge_mm", "insertion_long_edge_mm", "rule_17tan_plus8_mm"):
                r.pop(x, None)
            r["front_view"] = e.f["front_name"]
            rec[e.f["front_name"]] = r
        cov = D(cover6, *cuts)
        cands = [(AXIS_X, y) for y in np.arange(125.0, 106.0, -0.5)]
        lg, lc = place_label(LABEL[tn], LBL_H_COVER, floor_free, cands)
        cov = U(cov, *label_prisms(lg, V.FLOOR_T - LBL_SINK, V.FLOOR_T + LBL_PROUD))
        covers[tn] = cov
        # ------------------------------------------------ bracket for THIS channel
        rel = strip(q, d, nrm, CH_W / 2 + REL_CLR).intersection(out1.buffer(5.0))
        tun_out = strip(q, d, nrm, CH_W / 2 + REL_CLR + TUN_WALL)
        # inside run of the channel: where its centre line crosses the inner outline
        seg = strip(q, d, nrm, 0.01).intersection(in1)
        a_vals = [float(np.dot(np.asarray(c) - q, d)) for c in seg.exterior.coords]
        a_in0, a_in1 = min(a_vals), max(a_vals)
        # second wall screw: nearest y to 95 on the axis, clear of the tunnel and inside the plate
        best = None
        for y in np.arange(40.0, 145.0, 0.25):
            p = Point(AXIS_X, y)
            if abs(y - V.WALL_SCREW_Y[0]) < SCREW1_MIN_DY:
                continue
            if p.distance(tun_out) < SCREW2_TUN_GAP or not in1.buffer(-2.0).contains(p.buffer(V.WALL_SCREW_CSK_D / 2)):
                continue
            if abs(y - V.GATE_Y) < 8.0:
                continue
            if best is None or abs(y - SCREW2_Y_PREF) < abs(best - SCREW2_Y_PREF):
                best = y
        assert best is not None, tn
        y2 = float(best)
        # lock ribs: v10 logic with this type's relief
        rem, add, rib_log = [], [], {}
        for r in v6ribs:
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
                                    gap_to_relief_mm=round(pc2.distance(rl), 2), length=round(pc2.bounds[2] - pc2.bounds[0], 2),
                                    end_to_straight_end_mm=round(f["outer_len"] / 2 - max(abs(pc2.bounds[0]), abs(pc2.bounds[2])), 2))
            rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
            rib_log[f["front_name"]] = dict(v6_rib_s=np.round([s0, s1], 2).tolist(), relief_s=np.round([rs0, rs1], 2).tolist(), pieces=pieces)
        scr2 = Point(AXIS_X, y2)
        stiff = [prism(p, z_in - h, z_in + 0.3) for p, h in P9.stiffener_polys()]
        web = sbox(AXIS_X - WEB_HALF_W, WEB_Y[0], AXIS_X + WEB_HALF_W, WEB_Y[1]).intersection(in1.buffer(-1.0))
        web = web.difference(rel.buffer(REL_CLR)).difference(scr2.buffer(SCREW_ACCESS_R))
        web = web.buffer(-0.05, join_style="mitre").buffer(0.05, join_style="mitre").simplify(0.01)
        web_geoms = [g for g in getattr(web, "geoms", [web]) if g.area > 5.0]
        stiff += [m for m in (prism(g, z_in - WEB_H, z_in + 0.3) for g in web_geoms) if m.is_volume]
        # tunnel: 2 walls + roof (with the lead window), clipped inside the cover's inner face
        walls = tun_out.difference(rel).intersection(plate_in)
        win_a = float(np.clip(np.dot(np.asarray(MOTOR_CAP) - q, d), a_in0 + WIN_L / 2 + 6.0, a_in1 - WIN_L / 2 - 6.0))
        window = strip(q, d, nrm, CH_W / 2 + REL_CLR - 0.01, a0=win_a - WIN_L / 2, a1=win_a + WIN_L / 2)
        roof = tun_out.intersection(plate_in).difference(window)
        tun = [m for m in (prism(g.buffer(0), Z_ROOF0, z_in + 0.3) for g in getattr(walls, "geoms", [walls]) if g.area > 1.0)]
        tun += [m for m in (prism(g.buffer(0), Z_ROOF0, Z_ROOF1) for g in getattr(roof, "geoms", [roof]) if g.area > 1.0)]
        bad = [(i, np.round(m.bounds, 1).tolist()) for i, m in enumerate(add + stiff + tun) if not m.is_volume]
        assert not bad, (tn, bad)
        # second screw: hole + countersink; head/driver access through stiffeners and web; the v6 y95 hole disappears in the relief
        cone = trimesh.creation.cone(radius=V.WALL_SCREW_CSK_D / 2 + 1.0, height=V.WALL_SCREW_CSK_D / 2 + 1.0, sections=64)
        cone.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        cone.apply_translation([AXIS_X, y2, z_in - 1.0])
        scr_cuts = [V.b2t(V.zcyl(AXIS_X, y2, V.WALL_SCREW_D, z_in - 1, RIM_Z + 1)), cone,
                    prism(scr2.buffer(SCREW_ACCESS_R, 64), zr0 - 8, z_in - 0.6)]
        # always fill the v6 y 95 hole + countersink (the screw moved to y2); the relief then cuts the channel strip out
        fill95 = [prism(Point(AXIS_X, V.WALL_SCREW_Y[1]).buffer(V.WALL_SCREW_CSK_D / 2 + 1.5), z_in, RIM_Z)]
        relief = [prism(g, zr0 - 2, RIM_Z + 1) for g in getattr(rel, "geoms", [rel])]
        brf = D(brf6, *[tf(m) for m in rem])
        brf = U(brf, *[tf(m) for m in add + stiff + fill95])
        brf = D(brf, *[tf(m) for m in relief + scr_cuts])
        brf = U(brf, *[tf(m) for m in tun])
        # label on the inner face (z 47, toward the cover), mirrored so it reads when looking at that face
        brc_tmp = brf.copy(); brc_tmp.apply_transform(M)
        bfree = free_region(brc_tmp, z_in - 0.3, in1.buffer(-1.5), keep_out=[tun_out.buffer(1.0), scr2.buffer(SCREW_ACCESS_R + 1.0),
                                                                            Point(AXIS_X, V.WALL_SCREW_Y[0]).buffer(SCREW_ACCESS_R + 1.0)])
        cands = [(AXIS_X + dx, y) for y in list(np.arange(30.0, 80.0, 1.0)) + list(np.arange(140.0, 95.0, -1.0)) for dx in np.arange(-24.0, 24.1, 2.0)]
        cands.sort(key=lambda c: abs(c[0] - AXIS_X) * 0.5 + abs(c[1] - 45.0) * 0.1)
        bg, bc = place_label(LABEL[tn], LBL_H_BRACKET, bfree, cands, mirror_x=True)
        brf = U(brf, *[tf(m) for m in label_prisms(bg, z_in - LBL_PROUD, z_in + LBL_SINK)])
        bb = brf.split(only_watertight=False)
        dropped = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
        brf = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
        brc = brf.copy(); brc.apply_transform(M)
        brackets[tn] = (brf, brc)
        chans[tn] = dict(q=q, d=d, nrm=nrm, a_in=(a_in0, a_in1), win_a=win_a, y2=y2)
        types[tn] = dict(tau=tau, label=LABEL[tn], units=COUNTS[tn], line_offset_mm=OFFSETS[tn], q=np.round(q, 3).tolist(), d=np.round(d, 5).tolist(),
                         mode="continuous channel (not cut at the unit)",
                         channel_inside_run_mm=round(a_in1 - a_in0, 2), line_crosses_axis_y=round(float(q[1] + (AXIS_X - q[0]) * d[1] / d[0]), 2),
                         notch_margin_to_straight_end_mm=round(min(e.f["outer_len"] / 2 - max(abs(e.s0), abs(e.s1)) for e in E.values()), 2),
                         second_wall_screw_y=round(y2, 2), screw2_to_tunnel_mm=round(scr2.distance(tun_out), 2),
                         lead_window_centre=np.round(q + d * win_a, 2).tolist(), cover_label_centre=list(map(float, lc)),
                         bracket_label_centre=list(map(float, bc)), bracket_islands_dropped_mm3=dropped, ribs_split=rib_log, sides=rec)
        print(tn, "built", flush=True)
    log["types"] = types
    parts = dict(parts)
    return parts, ph, M, covers, brackets, chans, F, log, (out0, in0, out1, in1)


def channel_mesh(ch, grow=0.0, L=320.0, bore=False):
    hw = CH_W / 2 + grow - (CH_WALL if bore else 0.0)
    z0, z1 = RIM_Z - CH_H - grow, RIM_Z
    if bore:
        z0, z1 = RIM_Z - CH_H + CH_WALL, RIM_Z - CH_WALL
    return prism(strip(ch["q"], ch["d"], ch["nrm"], hw, L=L), z0, z1)


def export(parts, ph, covers, brackets, chans, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        if n in ("cover", "bracket"):
            continue
        save(m, asm / f"{n}.stl")
    for tn in TYPES:
        save(covers[tn], asm / f"cover_{tn}.stl")
        save(covers[tn], OUT / f"cover_{tn}.stl")
        brf, brc = brackets[tn]
        save(brc, asm / f"bracket_{tn}.stl")
        save(brf, OUT / f"pinruswall_{tn}.stl")
        save(channel_mesh(chans[tn], L=320.0), asm / f"channel_{tn}.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    shutil.copyfile(P6.OUT / "motor_strap_v6.stl", OUT / "motor_strap_v12.stl")    # unchanged part
    cj = {tn: dict(q=c["q"].tolist(), d=c["d"].tolist(), nrm=c["nrm"].tolist(), a_in=list(c["a_in"]), win_a=c["win_a"], y2=c["y2"]) for tn, c in chans.items()}
    (OUT / "chans.json").write_text(json.dumps(cj, indent=1))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, _ = build()
    export(parts, ph, covers, brackets, chans, log)
    for tn in TYPES:
        for n, m in ((f"cover_{tn}", covers[tn]), (f"bracket_{tn}", brackets[tn][1])):
            print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps({tn: {k: v for k, v in ty.items() if k not in ("ribs_split", "sides")} for tn, ty in log["types"].items()}, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
