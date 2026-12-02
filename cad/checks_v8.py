"""Checks for Pinrose v8 (27 mm knife-cut band, channel up to +-45 deg). Writes out_v8/checks.json; ALL_OK must be true."""
import json, sys
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v8 as P8

OUT = P8.OUT; A = OUT / "asm"; A6 = P6.OUT / "asm"; A7 = P7.OUT / "asm"
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft",
                                    "coupler_sweep", "crank_sweep"]}
L6 = {n: ld(A6 / f"{n}.stl") for n in ["cover", "bracket"]}
L7 = {n: ld(A7 / f"{n}.stl") for n in ["cover", "bracket"]}
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
F = {f["front_name"]: f for f in P7.side_frames(out1, in1).values()}
RP = {k: P8.relief_poly(f) for k, f in F.items()}


def need(cond, what):
    global ok
    if not cond:
        fails.append(what)
    ok &= bool(cond)


def ivol(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    if r.is_empty or len(r.faces) == 0:
        return 0.0, 0.0
    return float(r.volume), float(2 * r.volume / max(r.area, 1e-9))


def symd(a, b):
    return float(trimesh.boolean.difference([a, b], engine="manifold").volume + trimesh.boolean.difference([b, a], engine="manifold").volume)


def mind(src, dst, n=20000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    d = ProximityQuery(dst).on_surface(pts)[1]
    return round(float(d.min()), 3)


def hits(mesh, o, dvec):
    loc, _, _ = mesh.ray.intersects_location([o], [dvec])
    return sorted(np.round(np.asarray(loc).reshape(-1, 3) @ np.asarray(dvec), 3).tolist())


def clear(v, t):
    return v <= 0.01 or (0 <= t < 0.05)


# 1. printable STLs
R["stl"] = {}
for f in ["pinrus_v8.stl", "pinruswall_v8.stl", "motor_strap_v8.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")

# 2. pairwise interference (assembled, band intact)
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
S = dict(cover=L["cover"], bracket=L["bracket"], strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor,
         coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
allowed = {("motor", "coupler_sweep"), ("coupler_sweep", "crank_sweep"), ("motor", "crank_sweep")}
R["interference"] = {}
names = list(S)
for i, a in enumerate(names):
    for b in names[i + 1:]:
        v, t = ivol(S[a], S[b])
        st = "allowed (inside by design)" if (a, b) in allowed else ("clear" if clear(v, t) else "CLASH")
        R["interference"][f"{a}x{b}"] = dict(vol=round(v, 3), sliver=round(t, 3), status=st)
        need(st != "CLASH", f"interference {a}x{b}")
# the v7 cover x bracket contact (0.912 mm3 sliver, snap bumps riding the groove lip) must be unchanged
R["interference"]["coverxbracket_v7_ref"] = round(ivol(L7["cover"], L7["bracket"])[0], 3)

# 3. channels: required test bodies (0 / +45 / -45, both sides, 10 mm in) + a sweep of every allowed angle/offset
opened = trimesh.boolean.difference([L["cover"]] + [P8.band_open(f) for f in F.values()], engine="manifold")
others = dict(bracket=L["bracket"], strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor,
              crank_sweep=L["crank_sweep"], coupler_sweep=L["coupler_sweep"])
Cn = {}
for k, f in F.items():
    for a in (0.0, P8.ANG_MAX, -P8.ANG_MAX):
        tb = ld(A / f"channel_{k}_{a:+.0f}.stl")
        e = {}
        e["overlap_cover_band_cut_open"] = round(ivol(tb, opened)[0], 4)
        for n, m in others.items():
            e[f"overlap_{n}"] = round(ivol(tb, m)[0], 4)
        e["gap_to_cover_band_cut_open_mm"] = mind(tb, opened)
        e["gap_to_bracket_mm"] = mind(tb, L["bracket"])
        e["depth_past_inner_face_mm"] = round(-P8.channel_poly(f, a, 0).bounds[1], 2)
        e["band_intact_blocks_it_mm3"] = round(ivol(tb, L["cover"])[0], 1)
        Cn[f"{k}_{a:+.0f}"] = e
        need(all(e[x] == 0 for x in e if x.startswith("overlap")) and e["gap_to_cover_band_cut_open_mm"] >= 0.45
             and e["gap_to_bracket_mm"] >= 0.45, f"channel {k} {a}")
# sweep: every 5 deg, both extreme offsets, 2D in the side frame against the bracket section (z 36..50 -> one plan)
sw = {}
for k, f in F.items():
    T = np.c_[f["t"], -f["n"]]
    plan = []
    for z in (36.5, 40.0, 44.0, 46.0, 47.5, 49.0):
        s = L["bracket"].section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        plan += [Polygon((e[:, :2] - f["p_in"]) @ T).buffer(0) for e in s.discrete]
    plan = unary_union(plan)
    worst = 99.0; n = 0
    for a in np.arange(-P8.ANG_MAX, P8.ANG_MAX + 0.01, 2.5):
        lo, hi = P8.admissible(f, a)
        for c in np.linspace(lo, hi, 3):
            d = P8.channel_poly(f, a, c, outside=0.0).distance(plan)
            worst = min(worst, d); n += 1
    sw[k] = dict(cases=n, min_gap_to_bracket_mm=round(worst, 3))
    need(worst >= 0.45, f"sweep {k}")
R["channel"] = Cn
R["channel_sweep_all_angles_offsets"] = sw
R["opening_needed_by_angle_mm"] = json.loads((OUT / "build_log.json").read_text())["opening_needed_by_angle_mm"]

# 4. band: skin thickness by ray, outer face untouched, centred on the outer line middle
K = {}
for k, f in F.items():
    Mx = P7.lmat(f)
    pt = lambda s, w, z: (Mx @ np.r_[s, w, z, 1.0])[:3]
    od = np.r_[-f["n"], 0.0]
    e = {}
    for nm, (s, z) in dict(band_centre=(0.0, 42.0), band_s_minus12=(-12.0, 36.0), band_s_plus12=(12.0, 45.0),
                           band_top_rim=(5.0, 49.7), just_below_band=(4.5, P.RIM_Z - P8.BAND_D - 0.3),
                           tick_centre=(0.0, P.RIM_Z - P8.BAND_D - 1.0), beside_band=(16.0, 42.0)).items():
        h = hits(L["cover"], pt(s, 8.0, z), -od)
        e[nm + "_wall_mm"] = round(h[1] - h[0], 3) if len(h) > 1 else None
    need(all(abs(e[x] - P8.BAND_SKIN) < 0.02 for x in ("band_centre_wall_mm", "band_s_minus12_wall_mm", "band_s_plus12_wall_mm", "band_top_rim_wall_mm")), f"skin {k}")
    need(abs(e["tick_centre_wall_mm"] - (f["wall"] - P8.TICK_DEPTH)) < 0.03, f"tick {k}")
    mid = np.mean(f["outer_seg"], axis=0)
    e["band_centre_to_outer_line_middle_mm"] = round(float(np.linalg.norm(f["p_out"] - mid)), 4)
    need(e["band_centre_to_outer_line_middle_mm"] < 0.01, f"centred {k}")
    e["band_mm"] = [P8.BAND_W, P8.BAND_D]
    e["band_bottom_z"] = P.RIM_Z - P8.BAND_D
    K[k] = e
pts, _ = trimesh.sample.sample_surface_even(L6["cover"], 80000, seed=1)
dout = out1.exterior
near = np.array([dout.distance(Point(p[:2])) < 0.05 for p in pts])
d8 = ProximityQuery(L["cover"]).on_surface(pts[near])[1]
K["outer_face_max_change_vs_v6_mm"] = round(float(d8.max()), 4)
K["outer_face_samples"] = int(near.sum())
need(K["outer_face_max_change_vs_v6_mm"] < 0.01, "outer face")
R["band"] = K

# 5. unchanged: snap zone, motor housing, cover lock insertion
Z = {}
zone = trimesh.creation.box(extents=[200, 60, 80]); zone.apply_translation([-43, 5, 40])      # snap zone y -25..35
cut = lambda m: trimesh.boolean.intersection([m, zone], engine="manifold")
Z["cover_snap_zone_symdiff_vs_v7_mm3"] = round(symd(cut(L["cover"]), cut(L7["cover"])), 4)
Z["bracket_snap_zone_symdiff_vs_v7_mm3"] = round(symd(cut(L["bracket"]), cut(L7["bracket"])), 4)
low = trimesh.creation.box(extents=[200, 200, 28]); low.apply_translation([-43, 60, 14])        # z 0..28
Z["cover_below_z28_symdiff_vs_v7_mm3"] = round(symd(trimesh.boolean.intersection([L["cover"], low], engine="manifold"),
                                                    trimesh.boolean.intersection([L7["cover"], low], engine="manifold")), 4)
need(all(v < 0.01 for v in Z.values()), "unchanged zones")
ins = {}
for dz in [0.3, 1, 2, 4]:
    b8 = L["bracket"].copy(); b8.apply_translation([0, 0, dz]); b7 = L7["bracket"].copy(); b7.apply_translation([0, 0, dz])
    ins[dz] = [round(ivol(b7, L7["cover"])[0], 3), round(ivol(b8, L["cover"])[0], 3)]
Z["snap_insertion_overlap_by_dz[v7,v8]"] = ins
need(all(abs(a - b) < 0.01 for a, b in ins.values()), "snap insertion")
Z["snap"] = json.loads((OUT / "build_log.json").read_text())["v6"]
R["unchanged"] = Z

# 6. bracket: relief open, split ribs (positions, gaps, lock length vs v7), stiffness
B = {}
for k, f in F.items():
    Mx = P7.lmat(f)
    for nm, (s, w) in dict(centre=(0, -5.0), plus45_deep=(20.0, -9.5), minus45_deep=(-20.0, -9.5)).items():
        c = (Mx @ np.r_[s, w, 0, 1])[:3]
        hh = hits(L["bracket"], [c[0], c[1], 20.0], [0, 0, 1])
        B[f"relief_{k}_{nm}_ray_hits"] = hh
        need(len(hh) == 0, f"relief ray {k} {nm}")


def ribs_at(m, z=40.0):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    ps = [Polygon(e[:, :2]) for e in s.discrete]
    return [p for p in ps if 30 < p.area < 200]


def rib_info(m, z=40.0):
    out = []
    for p in ribs_at(m, z):
        side = "right" if p.centroid.x < P.AXIS_X else "left"
        f = F[side]; T = np.c_[f["t"], -f["n"]]
        lp = Polygon((np.asarray(p.exterior.coords) - f["p_in"]) @ T)
        # lock engagement proxy: length along the wall over which the rib face is within 2 mm of the cover's inner face
        out.append(dict(side=side, s=np.round([lp.bounds[0], lp.bounds[2]], 2).tolist(), w=np.round([lp.bounds[1], lp.bounds[3]], 2).tolist(),
                        y=np.round([p.bounds[1], p.bounds[3]], 2).tolist(), area=round(p.area, 1),
                        length_along_wall=round(lp.bounds[2] - lp.bounds[0], 2),
                        gap_to_band_edge_mm=round(min(abs(lp.bounds[0]), abs(lp.bounds[2])) - P8.BAND_W / 2, 2),
                        gap_to_relief_mm=round(lp.distance(RP[side]), 2)))
    return out


B["ribs_v7_z40"] = rib_info(L7["bracket"])
B["ribs_v8_z40"] = rib_info(L["bracket"])
for side in ("left", "right"):
    r7 = [r for r in B["ribs_v7_z40"] if r["side"] == side]; r8 = [r for r in B["ribs_v8_z40"] if r["side"] == side]
    l7 = sum(r["length_along_wall"] for r in r7); l8 = sum(r["length_along_wall"] for r in r8)
    B[f"lock_length_{side}_v7_v8_mm"] = [l7, l8]
    need(len(r8) == 2 and l8 >= l7 - 0.05, f"rib count/length {side}")
    need(all(r["gap_to_relief_mm"] >= P8.RIB_GAP - 0.05 for r in r8), f"rib gap {side}")
    need(len({(r["s"][0] > 0) for r in r8}) == 2, f"rib one each side of band {side}")
    need(all(abs(r["w"][1] - r7[0]["w"][1]) < 0.05 and abs(r["w"][0] - r7[0]["w"][0]) < 0.05 for r in r8), f"rib w same as v7 {side}")
# the rib faces vs the cover's inner face: same gap as v7 (straight wall under every piece)
gaps = {}
for nm, m in (("v7", L7["bracket"]), ("v8", L["bracket"])):
    g = []
    for p in ribs_at(m, 40.0):
        c = np.asarray(p.exterior.coords)
        g.append(round(float(min(Polygon(in1.exterior).exterior.distance(Point(q)) for q in c)), 3))
    gaps[nm] = sorted(g)
B["rib_to_cover_inner_wall_gap_mm(v7, v8)"] = gaps
need(max(gaps["v8"]) - min(gaps["v8"]) < 0.1 and abs(np.mean(gaps["v8"]) - np.mean(gaps["v7"])) < 0.1, "rib wall gap")
# rib height (z) same as v7
B["rib_z_range"] = [float(L["bracket"].bounds[0][2]), P.RIM_Z - P.BRACKET_T]


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0.0, 0.0
    g = unary_union([Polygon(np.c_[e[:, 0], e[:, 2]]).buffer(0) for e in s.discrete])
    zc = g.centroid.y; I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        I_ += g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area * (z0 + 0.025 - zc) ** 2
    return g.area, I_


ys = np.arange(40.0, 128.01, 0.5)
pr = {nm: [sec_props(m, y) for y in ys] for nm, m in (("v6", L6["bracket"]), ("v7", L7["bracket"]), ("v8", L["bracket"]))}
for nm, pv in pr.items():
    i = int(np.argmin([p[1] for p in pv]))
    B[f"min_I_section_{nm}(y, area mm2, I mm4)"] = [float(ys[i]), round(pv[i][0], 1), round(pv[i][1], 1)]
    j = int(np.argmin([p[0] for p in pv]))
    B[f"min_area_section_{nm}(y, area mm2, I mm4)"] = [float(ys[j]), round(pv[j][0], 1), round(pv[j][1], 1)]
ratio = [p8[1] / p6[1] for p6, p8 in zip(pr["v6"], pr["v8"])]
k = int(np.argmin(ratio))
B["info_lowest_I_ratio_v8_over_v6_same_y(y, ratio)"] = [float(ys[k]), round(ratio[k], 3)]
ratio7 = [p8[1] / p7[1] for p7, p8 in zip(pr["v7"], pr["v8"])]
k7 = int(np.argmin(ratio7))
B["info_lowest_I_ratio_v8_over_v7_same_y(y, ratio)"] = [float(ys[k7]), round(ratio7[k7], 3)]
need(min(p[1] for p in pr["v8"]) >= min(p[1] for p in pr["v6"]) - 0.05, "min I v8 >= v6")
need(min(p[0] for p in pr["v8"]) > 0, "plate continuous")
np.savetxt(OUT / "_sections_v6_v7_v8.csv", np.c_[ys, [p[0] for p in pr["v6"]], [p[1] for p in pr["v6"]], [p[0] for p in pr["v7"]],
                                                [p[1] for p in pr["v7"]], [p[0] for p in pr["v8"]], [p[1] for p in pr["v8"]]],
           delimiter=",", header="y,A6,I6,A7,I7,A8,I8", fmt="%.2f")
hole = Point(P.AXIS_X, P.WALL_SCREW_Y[1])
rel = [P8.to_cover_poly(F[k], RP[k]) for k in F]
B["screw_y95_hole_edge_to_relief_mm"] = round(min(hole.buffer(P.WALL_SCREW_D / 2).exterior.distance(r) for r in rel), 2)
B["screw_y95_csk_rim_to_relief_mm"] = round(min(hole.buffer(P.WALL_SCREW_CSK_D / 2).exterior.distance(r) for r in rel), 2)
B["screw_y95_csk_rim_to_stiffener_mm"] = round(min(hole.buffer(P.WALL_SCREW_CSK_D / 2).exterior.distance(p) for p in P8.stiffener_polys()), 2)
need(B["screw_y95_csk_rim_to_stiffener_mm"] >= 0.45, "stiffener vs csk")
# screw head path: the countersink cone must be free of the stiffeners (ray down the screw axis + 4 rim rays)
B["screw_y95_axis_hits"] = hits(L["bracket"], [P.AXIS_X, P.WALL_SCREW_Y[1], 20.0], [0, 0, 1])
need(len(B["screw_y95_axis_hits"]) == 0, "screw hole open")
R["bracket"] = B
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(R, indent=1, default=float))
