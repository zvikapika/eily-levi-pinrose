"""Checks for Pinrose v9 (42 mm knife-cut band, channel passing THROUGH the unit at tilt 0 / +-20). Writes out_v9/checks.json;
ALL_OK must be true. Wire-path results also go to out_v9/wirepath.json (+ path points for the renders)."""
import json, sys, time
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
import pinrose_v9 as P9
import wirepath_v9 as WP

T0 = time.time()
OUT = P9.OUT; A = OUT / "asm"; A8 = P8.OUT / "asm"
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft",
                                    "coupler_sweep", "crank_sweep"]}
L8 = {n: ld(A8 / f"{n}.stl") for n in ["cover", "bracket"]}
BL = json.loads((OUT / "build_log.json").read_text())
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)                       # keyed xpos/xneg
F = {f["front_name"]: f for f in FK.values()}        # keyed left/right
RP = {k: P9.relief_poly(f) for k, f in F.items()}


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
for f in ["pinrus_v9.stl", "pinruswall_v9.stl", "motor_strap_v9.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
print("stl", f"{time.time() - T0:.0f}s", flush=True)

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
R["interference"]["coverxbracket_v8_ref"] = round(ivol(L8["cover"], L8["bracket"])[0], 3)
need(abs(R["interference"]["coverxbracket"]["vol"] - R["interference"]["coverxbracket_v8_ref"]) < 0.01, "cover x bracket contact = v8")
print("interference", f"{time.time() - T0:.0f}s", flush=True)

# 3a. pass-through channels (tilt 0 / +20 / -20): cover with the STANDARD cuts opened, both ends 10 mm in
others = dict(bracket=L["bracket"], strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor,
              crank_sweep=L["crank_sweep"], coupler_sweep=L["coupler_sweep"])
PT = {}
opened_by_tilt = {}
for tk, pt in BL["passthrough"].items():
    cutters = []
    for side_key, sd in pt["sides"].items():
        cutters.append(P9.band_open(FK[side_key], *sd["cut_s"]))
    opened = trimesh.boolean.difference([L["cover"]] + cutters, engine="manifold")
    opened_by_tilt[tk] = opened
    e = dict(line_offset_mm=pt["line_offset_mm"], slack_in_standard_cuts_mm=pt["slack_in_standard_cuts_mm"],
             best_margin_in_band_mm=pt["best_margin_in_band_mm"], sides={})
    need(pt["slack_in_standard_cuts_mm"] >= 0.0, f"pass {tk} fits standard cuts")
    for side_key, sd in pt["sides"].items():
        nm = F[FK[side_key]["front_name"]]["front_name"]
        tb = ld(A / f"channel_pass{tk}_{nm}.stl")
        q = dict(incidence_deg=sd["incidence_deg"], cut=sd["cut"], cut_s=sd["cut_s"], needed_s_incl_0p5=sd["needed_s"])
        q["overlap_cover_cut_open"] = round(ivol(tb, opened)[0], 4)
        for n, m in others.items():
            q[f"overlap_{n}"] = round(ivol(tb, m)[0], 4)
        q["gap_to_cover_cut_open_mm"] = mind(tb, opened)
        q["gap_to_bracket_mm"] = mind(tb, L["bracket"])
        q["gap_to_motor_mm"] = mind(tb, motor)
        q["gap_to_straps_mm"] = min(mind(tb, L["strap"]), mind(tb, L["strap2"]))
        q["depth_past_inner_face_mm"] = round(-P9.channel_poly(FK[side_key], sd["ang"], 0).bounds[1], 2)
        q["band_intact_blocks_it_mm3"] = round(ivol(tb, L["cover"])[0], 1)
        e["sides"][nm] = q
        need(all(q[x] == 0 for x in q if x.startswith("overlap")) and q["gap_to_cover_cut_open_mm"] >= 0.45
             and q["gap_to_bracket_mm"] >= 0.45, f"pass {tk} {nm}")
        need(abs(q["depth_past_inner_face_mm"] - P9.CONDUIT_IN) < 0.01, f"pass depth {tk} {nm}")
    # both halves on one straight line: centre lines collinear (direction + offset)
    PT[tk] = e
R["passthrough"] = PT
print("passthrough", f"{time.time() - T0:.0f}s", flush=True)

# 3b. extreme single channels at +-45 (both offset ends of the band) vs the bracket + fully opened band; 2D sweep
opened_all = trimesh.boolean.difference([L["cover"]] + [P9.band_open(f) for f in F.values()], engine="manifold")
SG = {}
for k, f in F.items():
    for a in (P9.ANG_MAX, -P9.ANG_MAX):
        for nm in ("lo", "hi"):
            tb = ld(A / f"channel_single_{k}_{a:+.0f}_{nm}.stl")
            q = dict(overlap_cover_band_open=round(ivol(tb, opened_all)[0], 4))
            for n, m in others.items():
                q[f"overlap_{n}"] = round(ivol(tb, m)[0], 4)
            q["gap_to_bracket_mm"] = mind(tb, L["bracket"])
            q["gap_to_band_open_mm"] = mind(tb, opened_all)
            SG[f"{k}_{a:+.0f}_{nm}"] = q
            # the 0.5 play is along the wall; at 45 deg it is 0.5 cos45 = 0.354 measured square to the channel side
            need(all(q[x] == 0 for x in q if x.startswith("overlap")) and q["gap_to_bracket_mm"] >= 0.45
                 and q["gap_to_band_open_mm"] >= P9.CONDUIT_CLR * np.cos(np.radians(P9.ANG_MAX)) - 0.01, f"single {k} {a} {nm}")
R["channel_single_45"] = SG
sw = {}
for k, f in F.items():
    T = np.c_[f["t"], -f["n"]]
    plan = []
    for z in (36.5, 40.0, 44.0, 46.0, 47.5, 49.0):
        s = L["bracket"].section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        plan += [Polygon((e[:, :2] - f["p_in"]) @ T).buffer(0) for e in s.discrete]
    plan = unary_union(plan)
    worst = 99.0; n = 0
    for a in np.arange(-P9.ANG_MAX, P9.ANG_MAX + 0.01, 2.5):
        lo, hi = P9.admissible(f, a)
        for c in np.linspace(lo, hi, 5):
            d = P9.channel_poly(f, a, c, outside=0.0).distance(plan)
            worst = min(worst, d); n += 1
    sw[k] = dict(cases=n, min_gap_to_bracket_mm=round(worst, 3))
    need(worst >= 0.45, f"sweep {k}")
R["channel_sweep_0_45deg_whole_band"] = sw
print("singles+sweep", f"{time.time() - T0:.0f}s", flush=True)

# 4. band: skin by ray, outer face untouched vs v8, centred
K = {}
for k, f in F.items():
    Mx = P7.lmat(f)
    pt = lambda s, w, z: (Mx @ np.r_[s, w, z, 1.0])[:3]
    od = np.r_[-f["n"], 0.0]
    e = {}
    for nm, (s, z) in dict(band_centre=(0.0, 42.0), band_s_minus19=(-20.0, 36.0), band_s_plus19=(20.0, 45.0),
                           band_top_rim=(5.0, 49.7), just_below_band=(4.5, P.RIM_Z - P9.BAND_D - 0.3),
                           tick_centre=(0.0, P.RIM_Z - P9.BAND_D - 1.0), tick_plus7=(7.0, P.RIM_Z - P9.BAND_D - 1.0),
                           tick_minus10p5=(-10.5, P.RIM_Z - P9.BAND_D - 1.0), beside_band=(22.5, 42.0),
                           beside_band_minus=(-22.5, 42.0)).items():
        h = hits(L["cover"], pt(s, 8.0, z), -od)
        e[nm + "_wall_mm"] = round(h[1] - h[0], 3) if len(h) > 1 else None
    need(all(abs(e[x] - P9.BAND_SKIN) < 0.02 for x in ("band_centre_wall_mm", "band_s_minus19_wall_mm", "band_s_plus19_wall_mm", "band_top_rim_wall_mm")), f"skin {k}")
    need(all(abs(e[x] - (f["wall"] - P9.TICK_DEPTH)) < 0.03 for x in ("tick_centre_wall_mm", "tick_plus7_wall_mm", "tick_minus10p5_wall_mm")), f"ticks {k}")
    need(all(abs(e[x] - f["wall"]) < 0.03 for x in ("beside_band_wall_mm", "beside_band_minus_wall_mm", "just_below_band_wall_mm")), f"full wall beside band {k}")
    mid = np.mean(f["outer_seg"], axis=0)
    e["band_centre_to_outer_line_middle_mm"] = round(float(np.linalg.norm(f["p_out"] - mid)), 4)
    need(e["band_centre_to_outer_line_middle_mm"] < 0.01, f"centred {k}")
    e["band_mm"] = [P9.BAND_W, P9.BAND_D]
    e["band_bottom_z"] = P.RIM_Z - P9.BAND_D
    e["band_inside_straight_side_margin_mm"] = round(f["outer_len"] / 2 - P9.BAND_W / 2, 2)
    K[k] = e
pts, _ = trimesh.sample.sample_surface_even(L8["cover"], 80000, seed=1)
dout = out1.exterior
near = np.array([dout.distance(Point(p[:2])) < 0.05 for p in pts])
d9 = ProximityQuery(L["cover"]).on_surface(pts[near])[1]
K["outer_face_max_change_vs_v8_mm"] = round(float(d9.max()), 4)
K["outer_face_samples"] = int(near.sum())
need(K["outer_face_max_change_vs_v8_mm"] < 0.01, "outer face")
R["band"] = K
print("band", f"{time.time() - T0:.0f}s", flush=True)

# 5. unchanged vs v8: snap zone, motor housing (below the ticks), snap insertion
Z = {}
zone = trimesh.creation.box(extents=[200, 60, 80]); zone.apply_translation([-43, 5, 40])      # y -25..35
cut = lambda m: trimesh.boolean.intersection([m, zone], engine="manifold")
Z["cover_snap_zone_symdiff_vs_v8_mm3"] = round(symd(cut(L["cover"]), cut(L8["cover"])), 4)
Z["bracket_snap_zone_symdiff_vs_v8_mm3"] = round(symd(cut(L["bracket"]), cut(L8["bracket"])), 4)
low = trimesh.creation.box(extents=[200, 200, 27]); low.apply_translation([-43, 60, 13.5])        # z 0..27
Z["cover_below_z27_symdiff_vs_v8_mm3"] = round(symd(trimesh.boolean.intersection([L["cover"], low], engine="manifold"),
                                                    trimesh.boolean.intersection([L8["cover"], low], engine="manifold")), 4)
need(all(v < 0.01 for v in Z.values()), "unchanged zones")
ins = {}
for dz in [0.3, 1, 2, 4]:
    b9 = L["bracket"].copy(); b9.apply_translation([0, 0, dz]); b8 = L8["bracket"].copy(); b8.apply_translation([0, 0, dz])
    ins[dz] = [round(ivol(b8, L8["cover"])[0], 3), round(ivol(b9, L["cover"])[0], 3)]
Z["snap_insertion_overlap_by_dz[v8,v9]"] = ins
need(all(abs(a - b) < 0.01 for a, b in ins.values()), "snap insertion")
Z["snap"] = BL["v6"]
R["unchanged"] = Z
print("unchanged", f"{time.time() - T0:.0f}s", flush=True)

# 6. bracket: relief rays, split ribs, stiffness
B = {}
for k, f in F.items():
    Mx = P7.lmat(f)
    for nm, (s, w) in dict(centre=(0, -5.0), plus45_deep=(28.0, -9.5), minus45_deep=(-28.0, -9.5),
                           band_edge_plus=(20.5, -2.0), band_edge_minus=(-20.5, -2.0)).items():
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
        out.append(dict(side=side, s=np.round([lp.bounds[0], lp.bounds[2]], 2).tolist(), w=np.round([lp.bounds[1], lp.bounds[3]], 2).tolist(),
                        y=np.round([p.bounds[1], p.bounds[3]], 2).tolist(), area=round(p.area, 1),
                        length_along_wall=round(lp.bounds[2] - lp.bounds[0], 2),
                        gap_to_band_edge_mm=round(min(abs(lp.bounds[0]), abs(lp.bounds[2])) - P9.BAND_W / 2, 2),
                        gap_to_relief_mm=round(lp.distance(RP[side]), 2),
                        end_to_straight_end_mm=round(f["outer_len"] / 2 - max(abs(lp.bounds[0]), abs(lp.bounds[2])), 2)))
    return out


B["ribs_v8_z40"] = rib_info(L8["bracket"])
B["ribs_v9_z40"] = rib_info(L["bracket"])
for side in ("left", "right"):
    r8 = [r for r in B["ribs_v8_z40"] if r["side"] == side]; r9 = [r for r in B["ribs_v9_z40"] if r["side"] == side]
    l8 = sum(r["length_along_wall"] for r in r8); l9 = sum(r["length_along_wall"] for r in r9)
    B[f"lock_length_{side}_v8_v9_mm"] = [l8, l9]
    need(len(r9) == 2 and l9 >= l8 - 0.05, f"rib count/length {side}")
    need(all(r["gap_to_relief_mm"] >= P9.RIB_GAP - 0.05 for r in r9), f"rib gap relief {side}")
    need(all(r["gap_to_band_edge_mm"] >= P9.RIB_BAND_GAP - 0.05 for r in r9), f"rib gap band edge {side}")
    need(all(r["end_to_straight_end_mm"] > 2.0 for r in r9), f"rib on the straight wall {side}")
    need(len({(r["s"][0] > 0) for r in r9}) == 2, f"rib one each side of band {side}")
    need(all(abs(r["w"][1] - r8[0]["w"][1]) < 0.05 and abs(r["w"][0] - r8[0]["w"][0]) < 0.05 for r in r9), f"rib w same as v8 {side}")
gaps = {}
for nm, m in (("v8", L8["bracket"]), ("v9", L["bracket"])):
    g = []
    for p in ribs_at(m, 40.0):
        c = np.asarray(p.exterior.coords)
        g.append(round(float(min(Polygon(in1.exterior).exterior.distance(Point(q)) for q in c)), 3))
    gaps[nm] = sorted(g)
B["rib_to_cover_inner_wall_gap_mm(v8, v9)"] = gaps
need(max(gaps["v9"]) - min(gaps["v9"]) < 0.1 and abs(np.mean(gaps["v9"]) - np.mean(gaps["v8"])) < 0.1, "rib wall gap")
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


ys = np.arange(20.0, 140.01, 0.5)
pr = {nm: [sec_props(m, y) for y in ys] for nm, m in (("v8", L8["bracket"]), ("v9", L["bracket"]))}
for nm, pv in pr.items():
    i = int(np.argmin([p[1] for p in pv]))
    B[f"min_I_section_{nm}(y, area mm2, I mm4)"] = [float(ys[i]), round(pv[i][0], 1), round(pv[i][1], 1)]
    j = int(np.argmin([p[0] for p in pv]))
    B[f"min_area_section_{nm}(y, area mm2, I mm4)"] = [float(ys[j]), round(pv[j][0], 1), round(pv[j][1], 1)]
ratio = [p9[1] / p8[1] for p8, p9 in zip(pr["v8"], pr["v9"])]
k = int(np.argmin(ratio))
B["info_lowest_I_ratio_v9_over_v8_same_y(y, ratio)"] = [float(ys[k]), round(ratio[k], 3)]
need(min(p[1] for p in pr["v9"]) >= min(p[1] for p in pr["v8"]) - 0.05, "min I v9 >= v8")
need(min(p[0] for p in pr["v9"]) >= min(p[0] for p in pr["v8"]) - 0.05, "min area v9 >= v8")
np.savetxt(OUT / "_sections_v8_v9.csv", np.c_[ys, [p[0] for p in pr["v8"]], [p[1] for p in pr["v8"]], [p[0] for p in pr["v9"]],
                                         [p[1] for p in pr["v9"]]], delimiter=",", header="y,A8,I8,A9,I9", fmt="%.2f")
hole = Point(P.AXIS_X, P.WALL_SCREW_Y[1])
rel = [P9.to_cover_poly(F[k], RP[k]) for k in F]
B["screw_y95_hole_edge_to_relief_mm"] = round(min(hole.buffer(P.WALL_SCREW_D / 2).exterior.distance(r) for r in rel), 2)
B["screw_y95_csk_rim_to_relief_mm"] = round(min(hole.buffer(P.WALL_SCREW_CSK_D / 2).exterior.distance(r) for r in rel), 2)
B["screw_y95_csk_rim_to_stiffener_mm"] = round(min(hole.buffer(P.WALL_SCREW_CSK_D / 2).exterior.distance(p) for p, _ in P9.stiffener_polys()), 2)
need(B["screw_y95_csk_rim_to_stiffener_mm"] >= 0.45, "stiffener vs csk")
need(B["screw_y95_csk_rim_to_relief_mm"] >= 1.0, "csk vs relief")
for wy in P.WALL_SCREW_Y:
    B[f"screw_y{wy:g}_axis_hits"] = hits(L["bracket"], [P.AXIS_X, wy, 20.0], [0, 0, 1])
    need(len(B[f"screw_y{wy:g}_axis_hits"]) == 0, f"screw hole open y{wy:g}")
B["gate_y132_axis_hits"] = hits(L["bracket"], [P.AXIS_X, P.GATE_Y, 20.0], [0, 0, 1])
R["bracket"] = B
print("bracket", f"{time.time() - T0:.0f}s", flush=True)

# 7. free wire path (>= 8 mm bundle) from one channel end to the other, past the motor, for each tilt
static = dict(bracket=L["bracket"], motor=motor, strap=L["strap"], strap2=L["strap2"], ring=L["ring"],
              coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
socc = WP.static_occupancy(static)
WPR = {}; paths = {}
for tk, pt in BL["passthrough"].items():
    chs = [ld(A / f"channel_pass{tk}_{F[FK[sk]['front_name']]['front_name']}.stl") for sk in pt["sides"]]
    res, pts, _ = WP.wire_path(dict(cover=opened_by_tilt[tk]), chs, out1, static_occ=socc)
    if pts is not None:
        ins = np.array([out1.buffer(-1.0).contains(Point(p[:2])) for p in pts])
        pin = pts[ins]
        res["min_dist_path_centre_to_motor_mm"] = round(float(ProximityQuery(motor).on_surface(pin)[1].min()), 2)
        res["min_dist_path_centre_to_straps_mm"] = round(float(min(ProximityQuery(L["strap"]).on_surface(pin)[1].min(),
                                                                ProximityQuery(L["strap2"]).on_surface(pin)[1].min())), 2)
        res["min_dist_path_centre_to_crank_or_coupler_sweep_mm"] = round(float(min(
            ProximityQuery(L["crank_sweep"]).on_surface(pin)[1].min(), ProximityQuery(L["coupler_sweep"]).on_surface(pin)[1].min())), 2)
        res["min_dist_path_centre_to_bracket_mm"] = round(float(ProximityQuery(L["bracket"]).on_surface(pin)[1].min()), 2)
        paths[tk] = pts.tolist()
    WPR[tk] = res
    need(res.get("connected") and res["max_bundle_diameter_mm"] >= 8.0, f"wire path {tk}")
    print("wirepath", tk, res, f"{time.time() - T0:.0f}s", flush=True)
R["wire_path_8mm"] = WPR
(OUT / "wirepath.json").write_text(json.dumps(dict(results=WPR, paths=paths), default=float))
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(R, indent=1, default=float))
print(f"checks done {time.time() - T0:.0f}s")
