"""Checks for Pinrose v11 (7 cover types with printed 3-sided channel stubs + necks, one bracket). Writes out_v11/checks.json;
ALL_OK must be true. Wire-path results also go to out_v11/wirepath.json (+ path points for the renders)."""
import json, sys, time
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, LineString, box as sbox, shape
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v9 as P9
import pinrose_v10 as P10
import pinrose_v11 as P11
import wirepath_v9 as WP9
import wirepath_v11 as WP

T0 = time.time()
OUT = P11.OUT; A = OUT / "asm"; A9 = P9.OUT / "asm"; A6 = P6.OUT / "asm"; A10 = P10.OUT / "asm"
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
C = {tn: ld(A / f"cover_{tn}.stl") for tn in P11.TYPES}
L9 = {n: ld(A9 / f"{n}.stl") for n in ["cover", "bracket"]}
C6 = ld(A6 / "cover.stl")
B10 = ld(A10 / "bracket.stl")
BL = json.loads((OUT / "build_log.json").read_text())
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
F = {f["front_name"]: f for f in FK.values()}
REL = shape(json.loads((OUT / "opening_union.json").read_text()))
ST = {tn: P11.stubs_for(tn, FK, in1, out1) for tn in P11.TYPES}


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
    loc, _, _ = mesh.ray.intersects_location([np.asarray(o, float)], [np.asarray(dvec, float)])
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(dvec, float), 3).tolist())


def first(mesh, o, dvec):
    h = [x for x in hits(mesh, o, dvec) if x > 1e-4]
    return h[0] if h else None


# 1. printable STLs
R["stl"] = {}
for f in [f"cover_{t}.stl" for t in P11.TYPES] + ["pinruswall_v11.stl", "motor_strap_v11.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
    need(max(m.extents[:2]) < 220.0 and m.extents[2] < 200.0, f"fits the Ultimaker 2+ (223 x 223 x 205) {f}")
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
    R["interference"][tn] = e
print("interference", f"{time.time() - T0:.0f}s", flush=True)

# 3. stubs + necks per type and side (rays in the stub frame: u outward from c0, x across, z)
SG = {}
zc = (P11.NECK_Z0 + P11.NECK_Z1) / 2
for tn in P11.TYPES:
    cv = C[tn]
    ty = BL["types"][tn]
    e = dict(collinear_cross=ty["stubs_collinear_cross"], shoulder_to_shoulder_mm=ty["shoulder_to_shoulder_mm"], sides={})
    need(ty["stubs_collinear_cross"] < 1e-6, f"{tn} stubs collinear")
    for side, s in ST[tn].items():
        q = dict(ty["sides"][side])
        dv = np.r_[s.dout, 0.0]; xv = np.r_[s.Q(0, 1.0) - s.Q(0, 0.0), 0.0]
        p3 = lambda u, x, z: np.r_[s.Q(u, x), z]
        q["axis_point_on_outline_mm"] = round(out1.exterior.distance(Point(s.e.c0)), 6)
        need(q["axis_point_on_outline_mm"] < 0.005, f"{tn} {side} c0 on the outline")      # 64-segment arc vs the simplified straight line
        # shoulder: rays back toward the unit from beyond the tip at several (x, z): all must hit the shoulder plane at u = 20
        sh = {}
        for (x, z) in ((3.0, 33.5), (-3.0, 33.5), (8.0, 33.5), (-8.0, 33.5), (8.0, 40.0), (-8.0, 40.0), (8.0, 49.5), (-8.0, 49.5)):
            u0 = P11.A_TIP + 5.0
            h = first(cv, p3(u0, x, z), -dv)
            sh[f"{x:+.0f},{z:g}"] = None if h is None else round(u0 - h, 3)
        q["shoulder_u_by_ray"] = sh
        need(all(v is not None and abs(v - P11.STUB_VIS) < 0.02 for v in sh.values()), f"{tn} {side} shoulder square at {P11.STUB_VIS}")
        # stub section in its free part (between the last edge leaving the outline and the shoulder): outer 17, bore 13.8,
        # front 33 / 34.6, groove, open to the wall. Rays start 0.5 outside the 17 mm (the cover outline may be close by).
        u = (max(s.u_out.values()) + P11.A_SH) / 2
        X0 = P11.H_ST + 0.5
        sec = dict(u=round(u, 2), outer_half_pos=first(cv, p3(u, X0, 42.0), -xv), outer_half_neg=first(cv, p3(u, -X0, 42.0), xv),
                   bore_half_pos=first(cv, p3(u, 0.0, 42.0), xv), bore_half_neg=first(cv, p3(u, 0.0, 42.0), -xv),
                   front_x3=hits(cv, p3(u, 3.0, 20.0), [0, 0, 1])[:2], groove_x0=first(cv, p3(u, P11.GROOVE_E, 20.0), [0, 0, 1]),
                   to_wall_from_inside=first(cv, p3(u, 0.0, 42.0), [0, 0, 1]))
        sec["outer_half_pos"] = round(X0 - sec["outer_half_pos"], 3); sec["outer_half_neg"] = round(X0 - sec["outer_half_neg"], 3)
        sec["front_x3"] = [round(20.0 + v, 3) for v in sec["front_x3"]]; sec["groove_x0"] = round(20.0 + sec["groove_x0"], 3)
        q["stub_section"] = sec
        need(abs(sec["outer_half_pos"] - 8.5) < 0.02 and abs(sec["outer_half_neg"] - 8.5) < 0.02, f"{tn} {side} stub 17 wide")
        need(abs(sec["bore_half_pos"] - P11.H_SB) < 0.02 and abs(sec["bore_half_neg"] - P11.H_SB) < 0.02, f"{tn} {side} stub walls")
        need(len(sec["front_x3"]) == 2 and abs(sec["front_x3"][0] - P11.Z_FRONT) < 0.02 and abs(sec["front_x3"][1] - P11.Z_SB) < 0.02, f"{tn} {side} stub front face")
        need(abs(sec["groove_x0"] - (P11.Z_FRONT + P11.GROOVE_D)) < 0.02, f"{tn} {side} groove")
        need(sec["to_wall_from_inside"] is None, f"{tn} {side} stub open to the wall")
        # stub height: side walls reach the wall plane (z 50) -> 17 deep
        q["stub_side_wall_top_z"] = round(50.5 - first(cv, p3(u, 7.7, 50.5), [0, 0, -1]), 3)
        need(abs(q["stub_side_wall_top_z"] - P.RIM_Z) < 0.02, f"{tn} {side} stub 17 high")
        # neck at u = 26 (rays from x = +-9, i.e. from inside the real channel's side wall zone)
        u = P11.A_SH + 6.0
        X0 = 9.0
        dz = 0.1                       # rib apex is a mesh edge: probe 0.1 off it -> 7.35 + 0.3 * (1 - 0.1 / 0.5) = 7.59
        rib_exp = P11.H_NK + P11.CRUSH_PROUD * (1 - dz / (P11.CRUSH_BASE / 2))
        nk = dict(outer_half_pos=round(X0 - first(cv, p3(u, X0, 38.0), -xv), 3), outer_half_neg=round(X0 - first(cv, p3(u, -X0, 38.0), xv), 3),
                  rib_half_pos=round(X0 - first(cv, p3(u, X0, zc + dz), -xv), 3), rib_half_neg=round(X0 - first(cv, p3(u, -X0, zc + dz), xv), 3),
                  bore_half=first(cv, p3(u, 0.0, 42.0), xv), front=[round(20.0 + v, 3) for v in hits(cv, p3(u, 3.0, 20.0), [0, 0, 1])[:2]],
                  front_rib=round(20.0 + first(cv, p3(u, dz, 20.0), [0, 0, 1]), 3), to_wall=first(cv, p3(u, 0.0, 42.0), [0, 0, 1]),
                  side_wall_top_z=round(50.5 - first(cv, p3(u, 6.75, 50.5), [0, 0, -1]), 3))
        u = P11.A_TIP - 0.2
        nk["tip_chamfer_half"] = round(X0 - first(cv, p3(u, X0, 38.0), -xv), 3)
        q["neck_section"] = nk
        need(abs(nk["outer_half_pos"] - P11.H_NK) < 0.02 and abs(nk["outer_half_neg"] - P11.H_NK) < 0.02 and abs(nk["bore_half"] - P11.H_NB) < 0.02,
             f"{tn} {side} neck width")
        need(abs(nk["rib_half_pos"] - rib_exp) < 0.03 and abs(nk["rib_half_neg"] - rib_exp) < 0.03
             and abs(nk["front_rib"] - (P11.NECK_Z0 - P11.CRUSH_PROUD * (1 - dz / (P11.CRUSH_BASE / 2)))) < 0.03, f"{tn} {side} crush ribs")
        need(len(nk["front"]) == 2 and abs(nk["front"][0] - P11.NECK_Z0) < 0.02 and abs(nk["front"][1] - P11.Z_NB) < 0.02, f"{tn} {side} neck front")
        need(nk["to_wall"] is None and abs(nk["side_wall_top_z"] - P11.NECK_Z1) < 0.02, f"{tn} {side} neck open to the wall")
        need(abs(nk["tip_chamfer_half"] - (P11.H_NK - P11.NECK_CHAMFER + 0.2)) < 0.03, f"{tn} {side} lead-in chamfer")
        # fit in the real channel
        rc = s.real_channel(length=60.0)
        q["real_channel_x_cover_mm3(crush ribs only)"] = round(ivol(rc, cv), 3)
        thin = P.D(s.real_channel(length=60.0), *[P.prism(s.poly(P11.A_SH - 1, P11.A_SH + 70, -7.5 - 0.14, 7.5 + 0.14), 34.0 - 0.14, 49.0 + 0.14)])
        band = [P.prism(s.poly(P11.A_SH - 1, P11.A_TIP + 1, -20, 20), zc - 1.2, zc + 1.2), P.prism(s.poly(P11.A_SH - 1, P11.A_TIP + 1, -1.2, 1.2), 30.0, 36.0)]
        thin = P.D(thin, *band)
        q["gap_ge_0p14_outside_ribs_overlap_mm3"] = round(ivol(thin, cv), 4)
        q["shoulder_engaged_mm3_per_0p3"] = round(ivol(s.real_channel(length=60.0, gap=-0.3), cv) - q["real_channel_x_cover_mm3(crush ribs only)"], 3)
        need(0.2 < q["real_channel_x_cover_mm3(crush ribs only)"] < 6.0, f"{tn} {side} crush ribs engage")
        need(q["gap_ge_0p14_outside_ribs_overlap_mm3"] < 0.01, f"{tn} {side} neck clearance")
        need(q["shoulder_engaged_mm3_per_0p3"] > 5.0, f"{tn} {side} shoulder stop")
        for n, m in OTH.items():
            q[f"real_channel_overlap_{n}"] = round(ivol(rc, m), 4)
        q["real_channel_gap_to_bracket_mm"] = mind(rc, L["bracket"])
        need(all(q[k] == 0 for k in q if k.startswith("real_channel_overlap_")), f"{tn} {side} real channel vs other parts")
        so = s.stub_outer()
        q["stub_outer_x_bracket_mm3"] = round(ivol(so, L["bracket"]), 4)
        need(q["stub_outer_x_bracket_mm3"] < 0.01, f"{tn} {side} stub vs bracket")
        e["sides"][side] = q
    rcs = [s.real_channel(length=120.0) for s in ST[tn].values()]
    e["real_channels_x_each_other_mm3"] = round(ivol(*rcs), 3)
    need(e["real_channels_x_each_other_mm3"] == 0, f"{tn} real channels apart")
    SG[tn] = e
R["stubs"] = SG
print("stubs", f"{time.time() - T0:.0f}s", flush=True)

# 4. unchanged: outside face away from the stubs, inside away from the openings (vs the v6 cover), snap zone, insertion
O4 = {}
pts, _ = trimesh.sample.sample_surface_even(C6, 80000, seed=1)
near = np.array([out1.exterior.distance(Point(p[:2])) < 0.05 for p in pts])
po = pts[near]
for tn, cv in C.items():
    zone = unary_union([s.poly(s.u_lo - 4.0, P11.A_TIP + 2, -P11.H_ST - 1.0, P11.H_ST + 1.0) for s in ST[tn].values()])
    away = np.array([not (zone.contains(Point(p[:2])) and p[2] > P11.Z_FRONT - 1.0) for p in po])
    d = ProximityQuery(cv).on_surface(po[away])[1]
    O4[f"{tn}_outer_face_max_change_vs_v6_mm"] = round(float(d.max()), 4)
    need(d.max() < 0.01, f"{tn} outer face")
    zm = P.D(trimesh.creation.box(extents=[400, 400, 60], transform=trimesh.transformations.translation_matrix([-43, 60, 25])),
             *[P.prism(g, P11.Z_FRONT - 1.0, 60.0) for g in getattr(zone, "geoms", [zone])])
    O4[f"{tn}_symdiff_vs_v6_outside_stub_zones_mm3"] = round(symd(P.I(cv, zm), P.I(C6, zm)), 4)
    need(O4[f"{tn}_symdiff_vs_v6_outside_stub_zones_mm3"] < 0.01, f"{tn} unchanged elsewhere")
zone = trimesh.creation.box(extents=[200, 55, 80]); zone.apply_translation([-43, 2.5, 40])
cut = lambda m: trimesh.boolean.intersection([m, zone], engine="manifold")
for tn, cv in C.items():
    O4[f"{tn}_snap_zone_symdiff_vs_v9_mm3"] = round(symd(cut(cv), cut(L9["cover"])), 4)
    need(O4[f"{tn}_snap_zone_symdiff_vs_v9_mm3"] < 0.01, f"{tn} snap zone")
low = trimesh.creation.box(extents=[200, 200, 26]); low.apply_translation([-43, 60, 13.0])
for tn, cv in C.items():
    O4[f"{tn}_below_z26_symdiff_vs_v9_mm3"] = round(symd(P.I(cv, low), P.I(L9["cover"], low)), 4)
    need(O4[f"{tn}_below_z26_symdiff_vs_v9_mm3"] < 0.01, f"{tn} motor housing unchanged")
O4["bracket_snap_zone_symdiff_vs_v9_mm3"] = round(symd(cut(L["bracket"]), cut(L9["bracket"])), 4)
need(O4["bracket_snap_zone_symdiff_vs_v9_mm3"] < 0.01, "bracket snap zone")
ins = {}
for dz in [0.3, 1, 2, 4]:
    b11 = L["bracket"].copy(); b11.apply_translation([0, 0, dz]); b9 = L9["bracket"].copy(); b9.apply_translation([0, 0, dz])
    ins[dz] = [round(ivol(b9, L9["cover"]), 3)] + [round(ivol(b11, C[t]), 3) for t in P11.TYPES]
O4["snap_insertion_overlap_by_dz[v9, then each type]"] = ins
need(all(max(abs(x - v[0]) for x in v[1:]) < 0.05 for v in ins.values()), "snap insertion")
R["unchanged"] = O4
print("unchanged", f"{time.time() - T0:.0f}s", flush=True)

# 5. printability. Cover front face down (z = build direction): new downward faces flatter than 45 deg must ALL be on the
# stubs/necks outside the cover outline (they get support from the plate; nothing inside the unit needs support).
PR = {}
TH = np.sin(np.radians(45.5))
for tn, cv in C.items():
    nz = cv.face_normals[:, 2]; c = cv.triangles_center
    sel = (nz < -TH) & (c[:, 2] > 0.05)
    dd = ProximityQuery(C6).on_surface(c[sel])[1]
    new = dd > 0.02
    cc = c[sel][new]; aa = cv.area_faces[sel][new]
    outside = np.array([not out1.buffer(-0.05).contains(Point(p[:2])) for p in cc]) if len(cc) else np.zeros(0, bool)
    fp = unary_union([s.poly(0.0, P11.A_TIP, -P11.H_ST, P11.H_ST).difference(out1) for s in ST[tn].values()])
    # rim-down alternative (wall side on the bed): every face pointing up becomes a ceiling
    selr = (nz > TH) & (c[:, 2] < P.RIM_Z - 0.05)
    PR[tn] = dict(front_down=dict(new_overhang_area_mm2=round(float(aa.sum()), 1),
                                  new_overhang_inside_the_unit_mm2=round(float(aa[~outside].sum()), 3) if len(aa) else 0.0,
                                  support_footprint_mm2=round(float(fp.area), 1),
                                  support_height_mm=[P11.Z_FRONT, round(P11.NECK_Z0 - P11.CRUSH_PROUD, 2)]),
                  rim_down_overhang_area_mm2=round(float(cv.area_faces[selr].sum()), 1))
    need(PR[tn]["front_down"]["new_overhang_inside_the_unit_mm2"] < 0.01, f"{tn} no support needed inside the unit")
PR["v6_cover_overhang_area_front_down_mm2"] = round(float(C6.area_faces[(C6.face_normals[:, 2] < -TH) & (C6.triangles_center[:, 2] > 0.05)].sum()), 1)
PR["orientation"] = ("front face down, rim up (as v6-v10). The stubs/necks are U-troughs opening UPWARD, so their inside needs nothing; "
                     "only their underside (stub front face z 33, neck front face z 34.15) hangs over the plate: tree supports "
                     "'on build plate only' under the 2 stubs. Rim-down would make the whole 3 mm front face + the cup a ceiling.")
R["print"] = PR
print("print", f"{time.time() - T0:.0f}s", flush=True)

# 6. bracket: ribs, screws, section stiffness vs v10 / v9
B = {}


def ribs_at(m, z=40.0):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    ps = [Polygon(e[:, :2]) for e in s.discrete]
    return [p for p in ps if 30 < p.area < 200]


for nm, m in (("v9", L9["bracket"]), ("v11", L["bracket"])):
    out = []
    for p in ribs_at(m):
        side = "right" if p.centroid.x < P.AXIS_X else "left"
        f = F[side]; T = np.c_[f["t"], -f["n"]]
        lp = Polygon((np.asarray(p.exterior.coords) - f["p_in"]) @ T)
        out.append(dict(side=side, s=np.round([lp.bounds[0], lp.bounds[2]], 2).tolist(), y=np.round([p.bounds[1], p.bounds[3]], 2).tolist(),
                        length=round(lp.bounds[2] - lp.bounds[0], 2), gap_to_openings_mm=round(p.distance(REL), 2)))
    B[f"ribs_{nm}_z40"] = out
for side in ("left", "right"):
    r9 = [r for r in B["ribs_v9_z40"] if r["side"] == side]; r11 = [r for r in B["ribs_v11_z40"] if r["side"] == side]
    l9 = sum(r["length"] for r in r9); l11 = sum(r["length"] for r in r11)
    B[f"lock_length_{side}_v9_v11_mm"] = [l9, l11]
    need(len(r11) == 2 and l11 >= l9 - 0.05, f"rib count/length {side}")
    need(all(r["gap_to_openings_mm"] >= P11.RIB_GAP - 0.05 for r in r11), f"rib gap openings {side}")


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0.0, 0.0
    g = unary_union([Polygon(np.c_[e[:, 0], e[:, 2]]).buffer(0) for e in s.discrete])
    zc_ = g.centroid.y; I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        I_ += g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area * (z0 + 0.025 - zc_) ** 2
    return g.area, I_


ys = np.arange(20.0, 140.01, 0.5)
pr = {nm: [sec_props(m, y) for y in ys] for nm, m in (("v10", B10), ("v11", L["bracket"]))}
for nm, pv_ in pr.items():
    i = int(np.argmin([p[1] for p in pv_]))
    B[f"min_I_section_{nm}(y, area mm2, I mm4)"] = [float(ys[i]), round(pv_[i][0], 1), round(pv_[i][1], 1)]
    j = int(np.argmin([p[0] for p in pv_]))
    B[f"min_area_section_{nm}(y, area mm2, I mm4)"] = [float(ys[j]), round(pv_[j][0], 1), round(pv_[j][1], 1)]
B["min_I_ratio_v11_over_v10"] = round(min(p[1] for p in pr["v11"]) / min(p[1] for p in pr["v10"]), 3)
B["min_area_ratio_v11_over_v10"] = round(min(p[0] for p in pr["v11"]) / min(p[0] for p in pr["v10"]), 3)
need(B["min_I_ratio_v11_over_v10"] >= 0.999 and B["min_area_ratio_v11_over_v10"] >= 0.999, "bracket section >= v10")
np.savetxt(OUT / "_sections_v10_v11.csv", np.c_[ys, [p[0] for p in pr["v10"]], [p[1] for p in pr["v10"]], [p[0] for p in pr["v11"]],
                                           [p[1] for p in pr["v11"]]], delimiter=",", header="y,A10,I10,A11,I11", fmt="%.2f")
for wy in P.WALL_SCREW_Y:
    B[f"screw_y{wy:g}_axis_hits"] = hits(L["bracket"], np.array([P.AXIS_X, wy, 20.0]), [0, 0, 1])
    need(len(B[f"screw_y{wy:g}_axis_hits"]) == 0, f"screw hole open y{wy:g}")
pz = trimesh.creation.box(extents=[300, 300, 3.0]); pz.apply_translation([-43, 60, P.RIM_Z - 1.5])
B["plate_z47_50_symdiff_vs_v6_bracket_mm3"] = round(symd(P.I(L["bracket"], pz), P.I(ld(A6 / "bracket.stl"), pz)), 4)
need(B["plate_z47_50_symdiff_vs_v6_bracket_mm3"] < 0.05, "bracket plate whole (= v6, no relief cut)")
for _side, _r in BL["ribs_split"].items():
    for _pn, _pc in _r["pieces"].items():
        need(_pc["end_to_straight_end_mm"] > 2.0, f"lock rib {_side} {_pn} on the straight wall")
B["lock_rib_pieces"] = BL["ribs_split"]
R["bracket"] = B
print("bracket", f"{time.time() - T0:.0f}s", flush=True)

# 7. free wire path (>= 8 mm bundle) from one real channel (beyond the neck tip) through neck, stub, wall opening,
#    over the motor, to the other real channel, per type
WP.set_grid(-118.0, 32.0, -20.0, 160.0)
static = dict(bracket=L["bracket"], motor=motor, strap=L["strap"], strap2=L["strap2"], ring=L["ring"],
              coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
socc = WP9.static_occupancy(static)
WPR = {}; paths = {}
for tn, cv in C.items():
    ss = list(ST[tn].values())
    shells = [s.real_channel(length=P11.NECK_L + 14.0) for s in ss]
    extra, seeds = [], []
    for s in ss:
        extra += [P.prism(s.poly(s.u_lo - 3.0, P11.A_SH + 0.5, -P11.H_SB, P11.H_SB), P11.Z_SB, P.RIM_Z), s.real_bore(P11.A_SH, P11.A_TIP + 13.0)]
        seeds.append(s.real_bore(P11.A_TIP + 4.0, P11.A_TIP + 12.0))
    solids = dict(cover=cv, shellA=shells[0], shellB=shells[1])
    res, pts, edt = WP.wire_path(solids, extra, seeds, out1, static_occ=socc)
    if pts is not None:
        ij = np.round((pts - np.array([WP9.X0, WP9.Y0, WP9.Z0])) / WP9.H - 0.5).astype(int)
        ev = edt[tuple(ij.T)]
        res["bottleneck_xyz"] = np.round(pts[int(np.argmin(ev))], 1).tolist()
        inn = np.array([out1.buffer(-1.0).contains(Point(p[:2])) for p in pts])
        res["min_dist_path_centre_to_motor_mm"] = round(float(ProximityQuery(motor).on_surface(pts[inn])[1].min()), 2)
        paths[tn] = pts.tolist()
    WPR[tn] = res
    need(res.get("connected") and res["max_bundle_diameter_mm"] >= 8.0, f"wire path {tn}")
    print("wirepath", tn, res, f"{time.time() - T0:.0f}s", flush=True)
R["wire_path_8mm"] = WPR
(OUT / "wirepath.json").write_text(json.dumps(dict(results=WPR, paths=paths), default=float))
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
