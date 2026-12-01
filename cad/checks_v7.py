"""Checks for Pinrose v7 (channel openings). Writes out_v7/checks.json; ALL_OK must be true."""
import json, sys
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7

OUT = P7.OUT; A = OUT / "asm"; A6 = P6.OUT / "asm"
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft",
                                    "coupler_sweep", "crank_sweep", "cover_open_left", "cover_open_right",
                                    "conduit_test_left", "conduit_test_right"]}
L6 = {n: ld(A6 / f"{n}.stl") for n in ["cover", "bracket"]}
R = {}; ok = True
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
F = {f["front_name"]: f for f in P7.side_frames(out1, in1).values()}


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
    i = int(np.argmin(d)); return round(float(d[i]), 3)


def hits(mesh, o, dvec):
    loc, _, _ = mesh.ray.intersects_location([o], [dvec])
    return sorted(np.round(np.asarray(loc).reshape(-1, 3) @ np.asarray(dvec), 3).tolist())


def clear(v, t):
    return v <= 0.01 or (0 <= t < 0.05)


# 1. printable STLs
R["stl"] = {}
for f in ["pinrus_v7.stl", "pinruswall_v7.stl", "motor_strap_v7.stl", "pinruso.stl",
          "alt_open_sides/pinrus_v7_open_left.stl", "alt_open_sides/pinrus_v7_open_right.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, volume=round(float(m.volume), 1),
                       size=np.round(m.extents, 2).tolist())
    ok &= m.is_watertight and nb == 1 and nm == 0

# 2. pairwise interference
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
        ok &= st != "CLASH"
for k in ("left", "right"):
    v, t = ivol(L[f"cover_open_{k}"], L["bracket"])
    R["interference"][f"cover_open_{k}xbracket"] = dict(vol=round(v, 3), sliver=round(t, 3), status="clear" if clear(v, t) else "CLASH")
    ok &= clear(v, t)

# 3. channel test body (17 x 17 lying on the wall, 10 mm inside) per side
Cn = {}
others = dict(bracket=L["bracket"], strap=L["strap"], strap2=L["strap2"], motor=motor)
for k in ("left", "right"):
    tb = L[f"conduit_test_{k}"]
    e = {}
    v, _ = ivol(tb, L[f"cover_open_{k}"]); e["overlap_open_cover"] = round(v, 4)
    for n, m in others.items():
        e[f"overlap_{n}"] = round(ivol(tb, m)[0], 4)
    e["gap_to_open_cover_mm"] = mind(tb, L[f"cover_open_{k}"])
    e["gap_to_bracket_mm"] = mind(tb, L["bracket"])
    e["knockout_cover_blocks_it(panel in place) vol"] = round(ivol(tb, L["cover"])[0], 1)
    # squareness: largest angle (wall plane) the channel can come in at, with >= 0 overlap
    f = F[k]
    amax = {}
    for sg in (1, -1):
        a_ok = 0.0
        for a in np.arange(0.5, 30.01, 0.5):
            t2 = P7.conduit_body(f, sg * a)
            if ivol(t2, L[f"cover_open_{k}"])[0] > 0.01 or ivol(t2, L["bracket"])[0] > 0.01:
                break
            a_ok = float(a)
        amax["+" if sg > 0 else "-"] = a_ok
    e["max_entry_angle_off_square_deg"] = amax
    Cn[k] = e
    ok &= all(e[x] == 0 for x in e if x.startswith("overlap")) and e["gap_to_open_cover_mm"] >= 0.45 and e["gap_to_bracket_mm"] >= 0.45
R["channel"] = Cn

# 4. knock-out: outer skin under the grooves (ray from outside, along -w), untouched outer face, panel == opening
K = {}
for k in ("left", "right"):
    f = F[k]; Mx = P7.lmat(f)
    def pt(s, w, z):
        return (Mx @ np.r_[s, w, z, 1.0])[:3]
    out_dir = np.r_[-f["n"], 0.0]
    e = {}
    for nm, (s, z) in dict(side_groove_a=(-P7.NOTCH_W / 2, 40.0), side_groove_b=(P7.NOTCH_W / 2, 40.0),
                           bottom_groove=(0.0, P.RIM_Z - P7.NOTCH_D), plain_wall=(0.0, 40.0)).items():
        h = hits(L["cover"], pt(s, 8.0, z), -out_dir)
        e[nm + "_material_mm"] = round(h[1] - h[0], 3) if len(h) > 1 else None
    # outer surface identical to v6: v6 cover minus v7 cover (= what was removed) must lie fully inside the wall
    # by >= skin from the outside -> check: removed volume vs removed volume within w < wall-skin
    removed = trimesh.boolean.difference([L6["cover"], L["cover"]], engine="manifold")
    e["removed_vol_total_mm3(both sides)"] = round(float(removed.volume), 2)
    # outer skin: sample the v7 cover's outer surface near the opening, distance to the v6 outer surface
    K[k] = e
    ok &= abs(e["side_groove_a_material_mm"] - P7.KO_SKIN) < 0.02 and abs(e["side_groove_b_material_mm"] - P7.KO_SKIN) < 0.02
    ok &= abs(e["bottom_groove_material_mm"] - P7.KO_SKIN) < 0.02
    # panel cut out along the score -> same as the open variant except the half-grooves left on the inside edge
    cut = trimesh.boolean.difference([L["cover"], P7.notch_cut(f)], engine="manifold")
    e["knocked_out_vs_open_variant_symdiff_mm3"] = round(symd(cut, L[f"cover_open_{k}"]), 2)
    e["panel_vol_mm3"] = round(float(L["cover"].volume - cut.volume), 1)
    e["panel_held_by_skin_mm2"] = round(P7.KO_SKIN * (2 * P7.NOTCH_D + P7.NOTCH_W), 1)
# outer surface untouched: max distance from v6 outer-wall sample points (near openings) to the v7 cover surface
pts, _ = trimesh.sample.sample_surface_even(L6["cover"], 60000, seed=1)
dout = Polygon(out1.exterior).exterior
near = np.array([abs(dout.distance(__import__("shapely").geometry.Point(p[:2]))) < 0.05 for p in pts])
d7 = ProximityQuery(L["cover"]).on_surface(pts[near])[1]
K["outer_skin_max_change_mm"] = round(float(d7.max()), 4)
ok &= K["outer_skin_max_change_mm"] < 0.01
R["knockout"] = K

# 5. unchanged features: v6 vs v7 outside the opening/relief zones
Z = {}
zone = trimesh.creation.box(extents=[200, 60, 80]); zone.apply_translation([-43, 5, 40])      # snap zone y -25..35
Z["cover_snap_zone_symdiff_mm3"] = round(symd(trimesh.boolean.intersection([L["cover"], zone], engine="manifold"),
                                              trimesh.boolean.intersection([L6["cover"], zone], engine="manifold")), 4)
Z["bracket_snap_zone_symdiff_mm3"] = round(symd(trimesh.boolean.intersection([L["bracket"], zone], engine="manifold"),
                                                trimesh.boolean.intersection([L6["bracket"], zone], engine="manifold")), 4)
low = trimesh.creation.box(extents=[200, 200, 32]); low.apply_translation([-43, 60, 16])        # z 0..32: motor housing etc.
Z["cover_below_z32_symdiff_mm3"] = round(symd(trimesh.boolean.intersection([L["cover"], low], engine="manifold"),
                                              trimesh.boolean.intersection([L6["cover"], low], engine="manifold")), 4)
ok &= all(v < 0.01 for v in Z.values())
# cover goes onto the bracket exactly as v6 (snap ride-over by dz)
ins = {}
for dz in [0.3, 1, 2, 4]:
    b7 = L["bracket"].copy(); b7.apply_translation([0, 0, dz]); b6 = L6["bracket"].copy(); b6.apply_translation([0, 0, dz])
    ins[dz] = [round(ivol(b6, L6["cover"])[0], 3), round(ivol(b7, L["cover"])[0], 3)]
Z["bracket_insertion_overlap_by_dz[v6,v7]"] = ins
Z["snap"] = json.loads((OUT / "build_log.json").read_text())["v6"]
R["unchanged"] = Z

# 6. bracket: relief open, ribs moved clear, stiffness through the relief zone, ligament at the y 95 screw
B = {}
for k in ("left", "right"):
    f = F[k]; Mx = P7.lmat(f)
    c = (Mx @ np.r_[0, -P7.RELIEF_DEPTH / 2, 0, 1])[:3]
    B[f"relief_{k}_ray_hits_bracket"] = hits(L["bracket"], [c[0], c[1], 20.0], [0, 0, 1])
    ok &= len(B[f"relief_{k}_ray_hits_bracket"]) == 0
sec = L["bracket"].section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
polys = [Polygon(e[:, :2]) for e in sec.discrete]
rel = [Polygon((P7.lmat(f)[:2, :2] @ np.asarray(P7.relief_poly(f).exterior.coords).T).T + f["p_in"]) for f in F.values()]
ribs = [p for p in polys if p.area > 50 and max(p.bounds[3] - p.bounds[1], p.bounds[2] - p.bounds[0]) < 30]
B["side_ribs_at_z40"] = [dict(area=round(p.area, 1), y=np.round([p.bounds[1], p.bounds[3]], 2).tolist(),
                              gap_to_relief=round(min(p.distance(r) for r in rel), 2)) for p in ribs]
ok &= len(ribs) == 2 and all(r["gap_to_relief"] >= P7.RIB_GAP - 0.05 for r in B["side_ribs_at_z40"])


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0, 0
    pl = [Polygon(np.c_[e[:, 0], e[:, 2]]) for e in s.discrete]
    from shapely.ops import unary_union
    g = unary_union([p.buffer(0) for p in pl])
    A_ = g.area
    # second moment about the centroidal horizontal axis (out-of-plane bending of the plate), polygon sampling
    from shapely.geometry import box as sbox
    zc = g.centroid.y
    I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        st = g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area
        I_ += st * (z0 + 0.025 - zc) ** 2
    return A_, I_


ys = np.arange(68.0, 112.01, 0.5)
pv6 = [sec_props(L6["bracket"], y) for y in ys]
pv7 = [sec_props(L["bracket"], y) for y in ys]
i6 = int(np.argmin([p[1] for p in pv6])); i7 = int(np.argmin([p[1] for p in pv7]))
B["min_section_v6(y, area mm2, I mm4)"] = [float(ys[i6]), round(pv6[i6][0], 1), round(pv6[i6][1], 1)]
B["min_section_v7(y, area mm2, I mm4)"] = [float(ys[i7]), round(pv7[i7][0], 1), round(pv7[i7][1], 1)]
ok &= pv7[i7][1] >= pv6[i6][1]
# plate width left at the y 95 wall screw (z 48.5 section, from the countersink hole edge to each relief)
s = L["bracket"].section(plane_origin=[0, 0, 48.5], plane_normal=[0, 0, 1])
plate = max([Polygon(e[:, :2]) for e in s.discrete], key=lambda p: p.area)
from shapely.geometry import Point
hole = Point(P.AXIS_X, P.WALL_SCREW_Y[1]).buffer(P.WALL_SCREW_D / 2)
B["screw_y95_ligament_to_relief_mm(at hole Ø4.5)"] = round(min(hole.exterior.distance(r) for r in rel), 2)
B["screw_y95_csk_rim_to_relief_mm(Ø8.5)"] = round(min(Point(P.AXIS_X, P.WALL_SCREW_Y[1]).buffer(P.WALL_SCREW_CSK_D / 2).exterior.distance(r) for r in rel), 2)
B["stiffener_to_csk_rim_mm"] = round(P7.STIFF_X - P7.STIFF_W / 2 - P.WALL_SCREW_CSK_D / 2, 2)
R["bracket"] = B
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(R, indent=1, default=float))
