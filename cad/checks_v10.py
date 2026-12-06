"""Checks for Pinrose v10 (5 cover types with exact U-notches + hidden channel ends, one bracket). Writes out_v10/checks.json;
ALL_OK must be true. Wire-path results also go to out_v10/wirepath.json (+ path points for the renders)."""
import json, sys, time
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, box as sbox, shape
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v9 as P9
import pinrose_v10 as P10
import wirepath_v9 as WP

T0 = time.time()
OUT = P10.OUT; A = OUT / "asm"; A9 = P9.OUT / "asm"
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
C = {tn: ld(A / f"cover_{tn}.stl") for tn in P10.TYPES}
L9 = {n: ld(A9 / f"{n}.stl") for n in ["cover", "bracket"]}
BL = json.loads((OUT / "build_log.json").read_text())
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
F = {f["front_name"]: f for f in FK.values()}
REL = shape(json.loads((OUT / "relief.json").read_text()))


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
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(dvec), 3).tolist())


# 1. printable STLs
R["stl"] = {}
for f in [f"cover_{t}.stl" for t in P10.TYPES] + ["pinruswall_v10.stl", "motor_strap_v10.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
print("stl", f"{time.time() - T0:.0f}s", flush=True)

# 2. pairwise interference per type (assembled)
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(bracket=L["bracket"], strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor,
           coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
ref_cb = ivol(L9["cover"], L9["bracket"])
R["interference"] = dict(coverxbracket_v9_ref=round(ref_cb, 3))
for tn, cv in C.items():
    e = {}
    for n, m in OTH.items():
        v = ivol(cv, m)
        e[n] = round(v, 3)
        if n == "bracket":
            need(abs(v - ref_cb) < 0.05, f"{tn} cover x bracket contact = v9 (snap only)")
        else:
            need(v < 0.01, f"{tn} cover x {n}")
    e["fins_gap_to_bracket_mm"] = mind(cv, L["bracket"])        # contact at the snap is expected -> 0
    R["interference"][tn] = e
print("interference", f"{time.time() - T0:.0f}s", flush=True)


# 3. channel ends per type
def chan_mesh(tn, side, grow=0.0, shorten=0.0, lengthen=0.0, z0=P.RIM_Z - P10.CH_H, z1=P.RIM_Z, bore=False):
    tau = P10.TYPES[tn]; off = BL["types"][tn]["line_offset_mm"]
    E, q, d = P10.ends_for(FK, tau, off)
    e = [x for x in E.values() if x.f["front_name"] == side][0]
    hw = P10.CH_W / 2 + grow - (P10.CH_WALL if bore else 0.0)
    a1 = e.a_end - shorten + lengthen
    pl = e.poly(-40.0, a1, -hw, hw)
    if bore:
        z0, z1 = z0 + P10.CH_WALL, z1 - P10.CH_WALL
    return P.prism(pl, z0, z1), e


CH = {}
for tn in P10.TYPES:
    cv = C[tn]
    ty = BL["types"][tn]
    e = dict(line_offset_mm=ty["line_offset_mm"], end_gap_mm=ty["end_gap_between_channel_ends_mm"], sides={})
    chs = {}
    for side in ("left", "right"):
        tb, en = chan_mesh(tn, side)
        chs[side] = tb
        q = dict(ty["sides"][side])
        q["crush_rib_overlap_cover_mm3"] = round(ivol(tb, cv), 3)
        for n, m in OTH.items():
            q[f"overlap_{n}"] = round(ivol(tb, m), 4)
        q["gap_to_bracket_mm"] = mind(tb, L["bracket"])
        q["gap_to_motor_mm"] = mind(tb, motor)
        q["gap_to_straps_mm"] = min(mind(tb, L["strap"]), mind(tb, L["strap2"]))
        q["gap_to_coupler_crank_sweep_mm"] = min(mind(tb, L["coupler_sweep"]), mind(tb, L["crank_sweep"]))
        # clearance: channel grown 0.25 (sides + top), 0.3 short of the stop, crush-rib zones (+-1 mm) taken out -> nothing may touch it
        g, _ = chan_mesh(tn, side, grow=0.25, shorten=0.3, z0=P.RIM_Z - P10.CH_H - 0.25)
        _fins, _ribs = en.fin_plans(in1)
        g = trimesh.boolean.difference([g] + [P.prism(r.buffer(1.0), 0.0, 60.0) for r in _ribs], engine="manifold")
        q["grown0p25_overlap_cover_mm3"] = round(ivol(g, cv), 3)
        # stop: 0.5 longer -> hits the stop lip
        lg, _ = chan_mesh(tn, side, lengthen=0.5)
        q["stop_engaged_mm3_per_0p5"] = round(ivol(lg, cv) - q["crush_rib_overlap_cover_mm3"], 3)
        # notch faces parallel to the channel sides: for each side face, rays square to the channel at the face's
        # outer-face end, mid-wall and inner-face end, at z 40 and 48 -> all must read 8.8 from the centre line
        rays = []
        hn = P10.CH_W / 2 + P10.NOTCH_CLR
        for sg in (1, -1):
            ao, ai = en.a_out(sg * hn), en.a_in(sg * hn)
            for a in (ao + 0.05 * (ai - ao), (ao + ai) / 2, ai - 0.05 * (ai - ao)):
                for zz in (40.0, 48.0):
                    o = np.r_[en.P(a, 0.0), zz]
                    hh = [h for h in hits(cv, o, np.r_[en.e * sg, 0.0]) if h > 0]
                    rays.append(round(hh[0], 3) if hh else None)
        q["notch_half_width_rays_mm"] = rays
        # notch bottom (front-face side) depth from the rim
        o = np.r_[en.P(P10.cross(en.c0, en.din, en.f["p_in"], en.f["t"]) - 0.8, 0.0), 49.0]
        q["notch_bottom_z"] = round(49.0 - [h for h in hits(cv, o, [0, 0, -1]) if h > 0][0], 3)
        e["sides"][side] = q
        need(0.8 < q["crush_rib_overlap_cover_mm3"] < 1.5 and q["grown0p25_overlap_cover_mm3"] < 0.01, f"{tn} {side} fit")
        need(all(q[x] == 0 for x in q if x.startswith("overlap_")), f"{tn} {side} channel vs other parts")
        need(q["gap_to_bracket_mm"] >= 0.45, f"{tn} {side} gap bracket")
        need(q["stop_engaged_mm3_per_0p5"] > 1.0, f"{tn} {side} stop")
        need(all(r is not None and abs(r - (P10.CH_W / 2 + P10.NOTCH_CLR)) < 0.02 for r in rays), f"{tn} {side} notch faces")
        need(abs(q["notch_bottom_z"] - (P.RIM_Z - P10.NOTCH_D)) < 0.02, f"{tn} {side} notch depth")
        need(abs(q["insertion_long_edge_mm"] - q["rule_17tan_plus8_mm"]) < 0.02 and abs(q["insertion_short_edge_mm"] - 8.0) < 0.02, f"{tn} {side} insertion")
    e["channel_ends_overlap_mm3"] = round(ivol(chs["left"], chs["right"]), 3)
    need(e["channel_ends_overlap_mm3"] == 0 and ty["end_gap_between_channel_ends_mm"] > 5, f"{tn} ends")
    CH[tn] = e
R["channel_ends"] = CH
print("channels", f"{time.time() - T0:.0f}s", flush=True)

# 4. outside unchanged vs v9 except the notches; inside unchanged away from the fins (snap zone, motor housing)
O4 = {}
pts, _ = trimesh.sample.sample_surface_even(L9["cover"], 80000, seed=1)
near = np.array([out1.exterior.distance(Point(p[:2])) < 0.05 for p in pts])
po = pts[near]
for tn, cv in C.items():
    tau = P10.TYPES[tn]; off = BL["types"][tn]["line_offset_mm"]
    E, _, _ = P10.ends_for(FK, tau, off)
    nz = unary_union([e.notch_plan() for e in E.values()]).buffer(0.5)
    away = np.array([not (nz.contains(Point(p[:2])) and p[2] > P.RIM_Z - P10.NOTCH_D - 0.5) for p in po])
    d = ProximityQuery(cv).on_surface(po[away])[1]
    O4[f"{tn}_outer_face_max_change_vs_v9_mm"] = round(float(d.max()), 4)
    need(d.max() < 0.01, f"{tn} outer face")
zone = trimesh.creation.box(extents=[200, 55, 80]); zone.apply_translation([-43, 2.5, 40])    # y -25..30 (snap at y 19.25 +-4; a lock rib may start at y 32)
cut = lambda m: trimesh.boolean.intersection([m, zone], engine="manifold")
for tn, cv in C.items():
    O4[f"{tn}_snap_zone_symdiff_vs_v9_mm3"] = round(symd(cut(cv), cut(L9["cover"])), 4)
    need(O4[f"{tn}_snap_zone_symdiff_vs_v9_mm3"] < 0.01, f"{tn} snap zone")
low = trimesh.creation.box(extents=[200, 200, 26]); low.apply_translation([-43, 60, 13.0])        # z 0..26
for tn, cv in C.items():
    O4[f"{tn}_below_z26_symdiff_vs_v9_mm3"] = round(symd(trimesh.boolean.intersection([cv, low], engine="manifold"),
                                                         trimesh.boolean.intersection([L9["cover"], low], engine="manifold")), 4)
    need(O4[f"{tn}_below_z26_symdiff_vs_v9_mm3"] < 0.01, f"{tn} motor housing unchanged")
O4["bracket_snap_zone_symdiff_vs_v9_mm3"] = round(symd(cut(L["bracket"]), cut(L9["bracket"])), 4)
need(O4["bracket_snap_zone_symdiff_vs_v9_mm3"] < 0.01, "bracket snap zone")
ins = {}
for dz in [0.3, 1, 2, 4]:
    b10 = L["bracket"].copy(); b10.apply_translation([0, 0, dz]); b9 = L9["bracket"].copy(); b9.apply_translation([0, 0, dz])
    ins[dz] = [round(ivol(b9, L9["cover"]), 3)] + [round(ivol(b10, C[t]), 3) for t in P10.TYPES]
O4["snap_insertion_overlap_by_dz[v9, then each type]"] = ins
need(all(max(abs(x - v[0]) for x in v[1:]) < 0.05 for v in ins.values()), "snap insertion")
R["unchanged"] = O4
print("unchanged", f"{time.time() - T0:.0f}s", flush=True)

# 5. printability: cover printed front face down (z = build direction). Downward faces flatter than 45 deg that are new vs v9.
PR = {}


def overhang_faces(m, thr=np.sin(np.radians(45.5))):
    nz = m.face_normals[:, 2]
    c = m.triangles_center
    sel = (nz < -thr) & (c[:, 2] > 0.05)
    return sel


ov9 = overhang_faces(L9["cover"])
PR["v9_cover_overhang_area_mm2(existing, not in the new parts)"] = round(float(L9["cover"].area_faces[ov9].sum()), 2)
for tn, cv in C.items():
    sel = overhang_faces(cv)
    c = cv.triangles_center[sel]
    # new overhangs = overhang faces not lying on the v9 cover surface
    d = ProximityQuery(L9["cover"]).on_surface(c)[1] if len(c) else np.zeros(0)
    new = d > 0.02
    PR[tn] = dict(new_overhang_area_mm2=round(float(cv.area_faces[sel][new].sum()), 3), new_overhang_faces=int(new.sum()),
                  steepest_new_down_face_deg_from_horizontal=None)
    # angles of every new downward face (incl. the 45 deg stop planes)
    tree_d = ProximityQuery(L9["cover"]).on_surface(cv.triangles_center)[1]
    nd = (cv.face_normals[:, 2] < -0.01) & (tree_d > 0.02) & (cv.triangles_center[:, 2] > 0.05)
    if nd.any():
        ang = np.degrees(np.arcsin(-cv.face_normals[nd, 2]))           # 90 = flat ceiling, 45 = 45 deg slope
        PR[tn]["flattest_new_downward_face_deg_from_vertical"] = round(float(ang.max()), 2)
        PR[tn]["new_downward_area_mm2"] = round(float(cv.area_faces[nd].sum()), 1)
    PR[tn]["support_needed"] = bool(PR[tn]["new_overhang_area_mm2"] > 0.01)
    need(not PR[tn]["support_needed"], f"{tn} printable without supports")
PR["orientation"] = "front face down on the bed (z 0), rim up; the U-notches open upward (no bridge), fins/stops grow from the side wall with 45 deg undersides"
R["print"] = PR
print("print", f"{time.time() - T0:.0f}s", flush=True)

# 6. bracket: ribs, screws, section stiffness vs v9
B = {}


def ribs_at(m, z=40.0):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    ps = [Polygon(e[:, :2]) for e in s.discrete]
    return [p for p in ps if 30 < p.area < 200]


rl = []
for nm, m in (("v9", L9["bracket"]), ("v10", L["bracket"])):
    out = []
    for p in ribs_at(m):
        side = "right" if p.centroid.x < P.AXIS_X else "left"
        f = F[side]; T = np.c_[f["t"], -f["n"]]
        lp = Polygon((np.asarray(p.exterior.coords) - f["p_in"]) @ T)
        out.append(dict(side=side, s=np.round([lp.bounds[0], lp.bounds[2]], 2).tolist(), y=np.round([p.bounds[1], p.bounds[3]], 2).tolist(),
                        length=round(lp.bounds[2] - lp.bounds[0], 2), gap_to_relief_mm=round(p.distance(REL), 2)))
    B[f"ribs_{nm}_z40"] = out
for side in ("left", "right"):
    r9 = [r for r in B["ribs_v9_z40"] if r["side"] == side]; r10 = [r for r in B["ribs_v10_z40"] if r["side"] == side]
    l9 = sum(r["length"] for r in r9); l10 = sum(r["length"] for r in r10)
    B[f"lock_length_{side}_v9_v10_mm"] = [l9, l10]
    need(len(r10) == 2 and l10 >= l9 - 0.05, f"rib count/length {side}")
    need(all(r["gap_to_relief_mm"] >= P10.RIB_GAP - 0.05 for r in r10), f"rib gap relief {side}")


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0.0, 0.0
    g = unary_union([Polygon(np.c_[e[:, 0], e[:, 2]]).buffer(0) for e in s.discrete])
    zc = g.centroid.y; I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        I_ += g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area * (z0 + 0.025 - zc) ** 2
    return g.area, I_


ys = np.arange(20.0, 140.01, 0.5)
pr = {nm: [sec_props(m, y) for y in ys] for nm, m in (("v9", L9["bracket"]), ("v10", L["bracket"]))}
for nm, pv in pr.items():
    i = int(np.argmin([p[1] for p in pv]))
    B[f"min_I_section_{nm}(y, area mm2, I mm4)"] = [float(ys[i]), round(pv[i][0], 1), round(pv[i][1], 1)]
    j = int(np.argmin([p[0] for p in pv]))
    B[f"min_area_section_{nm}(y, area mm2, I mm4)"] = [float(ys[j]), round(pv[j][0], 1), round(pv[j][1], 1)]
B["min_I_ratio_v10_over_v9"] = round(min(p[1] for p in pr["v10"]) / min(p[1] for p in pr["v9"]), 3)
B["min_area_ratio_v10_over_v9"] = round(min(p[0] for p in pr["v10"]) / min(p[0] for p in pr["v9"]), 3)
need(B["min_I_ratio_v10_over_v9"] >= 0.999 and B["min_area_ratio_v10_over_v9"] >= 0.999, "bracket section >= v9")
np.savetxt(OUT / "_sections_v9_v10.csv", np.c_[ys, [p[0] for p in pr["v9"]], [p[1] for p in pr["v9"]], [p[0] for p in pr["v10"]],
                                          [p[1] for p in pr["v10"]]], delimiter=",", header="y,A9,I9,A10,I10", fmt="%.2f")
hole = Point(P.AXIS_X, P.WALL_SCREW_Y[1])
B["screw_y95_csk_rim_to_relief_mm"] = round(hole.buffer(P.WALL_SCREW_CSK_D / 2).exterior.distance(REL), 2)
need(B["screw_y95_csk_rim_to_relief_mm"] >= 1.0, "csk vs relief")
for wy in P.WALL_SCREW_Y:
    B[f"screw_y{wy:g}_axis_hits"] = hits(L["bracket"], np.array([P.AXIS_X, wy, 20.0]), [0, 0, 1])
    need(len(B[f"screw_y{wy:g}_axis_hits"]) == 0, f"screw hole open y{wy:g}")
B["relief_area_mm2"] = round(REL.area, 1)
for _side, _r in BL["ribs_split"].items():
    for _pn, _pc in _r["pieces"].items():
        need(_pc["end_to_straight_end_mm"] > 2.0, f"lock rib {_side} {_pn} on the straight wall")
B["lock_rib_pieces"] = BL["ribs_split"]
from shapely.geometry import LineString
_plate = in1.difference(REL); _nw = (1e9, None)
for _y in np.arange(50, 128, 0.25):
    _s = LineString([(-120, _y), (20, _y)]).intersection(_plate)
    _w = max((g.length for g in getattr(_s, "geoms", [_s]) if g.length > 0 and g.distance(Point(P.AXIS_X, _y)) < 12), default=0.0)
    _nw = min(_nw, (round(_w, 2), float(_y)))
B["narrowest_central_plate_width_mm(w, y)"] = list(_nw)
need(_nw[0] >= 7.5, "bracket central plate >= 7.5 mm wide")
R["bracket"] = B
print("bracket", f"{time.time() - T0:.0f}s", flush=True)

# 7. free wire path (>= 8 mm bundle) from one channel BORE to the other, past the motor, per type
static = dict(bracket=L["bracket"], motor=motor, strap=L["strap"], strap2=L["strap2"], ring=L["ring"],
              coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
socc = WP.static_occupancy(static)
WPR = {}; paths = {}
for tn, cv in C.items():
    bores, shells = [], []
    for side in ("left", "right"):
        o, _ = chan_mesh(tn, side)
        b, _ = chan_mesh(tn, side, bore=True, lengthen=0.01)
        bores.append(b)
        shells.append(trimesh.boolean.difference([o, chan_mesh(tn, side, bore=True, lengthen=1.0)[0]], engine="manifold"))
    solids = dict(cover=cv, shellA=shells[0], shellB=shells[1])
    res, pts, edt = WP.wire_path(solids, bores, out1, static_occ=socc)
    if pts is not None:
        ij = np.round((pts - np.array([WP.X0, WP.Y0, WP.Z0])) / WP.H - 0.5).astype(int)
        ev = edt[tuple(ij.T)]
        res["bottleneck_xyz"] = np.round(pts[int(np.argmin(ev))], 1).tolist()
        ins = np.array([out1.buffer(-1.0).contains(Point(p[:2])) for p in pts])
        pin = pts[ins]
        res["min_dist_path_centre_to_motor_mm"] = round(float(ProximityQuery(motor).on_surface(pin)[1].min()), 2)
        res["min_dist_path_centre_to_bracket_mm"] = round(float(ProximityQuery(L["bracket"]).on_surface(pin)[1].min()), 2)
        paths[tn] = pts.tolist()
    WPR[tn] = res
    need(res.get("connected") and res["max_bundle_diameter_mm"] >= 8.0, f"wire path {tn}")
    print("wirepath", tn, res, f"{time.time() - T0:.0f}s", flush=True)
R["wire_path_8mm"] = WPR
(OUT / "wirepath.json").write_text(json.dumps(dict(results=WPR, paths=paths), default=float))
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(R, indent=1, default=float))
print(f"checks done {time.time() - T0:.0f}s")
