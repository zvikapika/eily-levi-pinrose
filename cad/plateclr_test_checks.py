"""Checks for the plate-clearance test bracket (plateclr_test.py): the FULL checks_v16 suite on the pair (test bracket m40 + v16 cover_m40)
plus pair-specific checks:
  A cover rebuilt here == out_v16/cover_m40.stl (the cover she printed) -> the v16 checks below really run on her cover
  B v16 vs v17 cover_m40 differ (which cover the test bracket pairs with)
  C the CLR=0.25 rebuild == out_v16/pinruswall_m40.stl (the pipeline reproduces v16, so the only change is PLATE_CLR)
  D test bracket vs v16 bracket: changed volume only in the band next to the wall; plate gap min/median; side-to-side play
  E finger widths by ray (side clip 2.6, arc finger 3.0) + tooth / bump engagement identical to v16
Writes OUT/checks.json (checks_v16 format) + OUT/pair_checks.json; ALL_OK must be true in both."""
import json, runpy, sys, time
from pathlib import Path
import numpy as np, trimesh
from shapely.geometry import Point, Polygon
sys.path.insert(0, str(Path(__file__).resolve().parent))
import plateclr_test as PT                    # applies PLATE_CLR = CLR to v14/v15/v16 + TYPES = m40 + OUT
P15, P16, V = PT.P15, PT.P16, PT.V
T0 = time.time()
G = runpy.run_path(str(Path(__file__).resolve().parent / "checks_v16.py"), run_name="checks_v16_on_test")
print("checks_v16 suite:", G["R"]["ALL_OK"], G["fails"], f"{time.time() - T0:.0f}s", flush=True)

HERE = V.HERE; OUT = P16.OUT; O16 = HERE / "out_v16"; O17 = HERE / "out_v17"; O25 = HERE / "out_test_plateclr025"
ld = trimesh.load
R = {}; fails = []


def need(c, what):
    if not c:
        fails.append(what)


def symd(a, b):
    d1 = trimesh.boolean.difference([a, b], engine="manifold"); d2 = trimesh.boolean.difference([b, a], engine="manifold")
    return float(d1.volume + d2.volume), d1, d2


in1 = G["in1"]
tn = "m40"
# A: cover identity
v, _, _ = symd(ld(OUT / f"cover_{tn}.stl"), ld(O16 / f"cover_{tn}.stl"))
R["A_cover_rebuilt_vs_v16_cover_m40_symdiff_mm3"] = round(v, 4)
need(v < 0.01, "A cover = v16 cover_m40")
# B: v16 vs v17 cover
c16, c17 = ld(O16 / f"cover_{tn}.stl"), ld(O17 / f"cover_{tn}.stl")
v, d1, d2 = symd(c16, c17)
R["B_v16_vs_v17_cover_m40"] = dict(symdiff_mm3=round(v, 2), only_in_v16_bounds=np.round(d1.bounds, 1).tolist() if d1.volume > 0.01 else None,
                                   only_in_v17_bounds=np.round(d2.bounds, 1).tolist() if d2.volume > 0.01 else None,
                                   v16_vol=round(float(c16.volume), 1), v17_vol=round(float(c17.volume), 1),
                                   pairs_with="v16 cover_m40 (the printed one)")
# C: 0.25 reproduction
b16 = ld(O16 / f"pinruswall_{tn}.stl")
v, _, _ = symd(ld(O25 / f"pinruswall_{tn}.stl"), b16)
R["C_rebuild_at_0p25_vs_v16_pinruswall_m40_symdiff_mm3"] = round(v, 4)
need(v < 0.01, "C 0.25 rebuild = v16 bracket")
# D: changed region + plate gaps (cover frame)
B10 = G["B"][tn]; B16c = ld(O16 / "asm" / f"bracket_{tn}.stl")
v, d1, d2 = symd(B10, B16c)
pts = np.vstack([trimesh.sample.sample_surface_even(m, 4000, seed=1)[0] for m in (d1, d2) if m.volume > 1e-4])


def sec_poly(m, z):
    g = Polygon()
    s_ = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    for e_ in (s_.discrete if s_ is not None else []):
        g = g.symmetric_difference(Polygon(e_[:, :2]).buffer(0))
    return g


# every changed area (z sections through plate, finger extensions and ribs) must lie in the band next to the wall that the 0.15 shift
# can touch: plate edge + the clip/snap cuts + the clip under-cut (v16 reaches 0.25 + 2.6 + 2.1 + 0.5 = 5.45 from the wall)
BAND_W = 0.25 + P15.CLIP_T + P15.SLOT_G + 0.5 + 0.05
band = in1.difference(in1.buffer(-BAND_W, 64))
outside = {}
for z in (49.5, 48.5, 47.5, 46.0, 44.0, 40.0, 30.0):
    dz = sec_poly(B10, z).symmetric_difference(sec_poly(B16c, z))
    dz = dz.buffer(-0.01).buffer(0.01)            # drop zero-width float slivers
    outside[str(z)] = round(float(dz.difference(band).area), 4)
R["D_changed_vs_v16_bracket"] = dict(added_mm3=round(float(d1.volume), 2), removed_mm3=round(float(d2.volume), 2),
                                     changed_z_range=[round(float(pts[:, 2].min()), 2), round(float(pts[:, 2].max()), 2)],
                                     band_from_wall_mm=round(BAND_W, 2), changed_section_area_outside_band_mm2_by_z=outside)
need(max(outside.values()) < 0.05, "D changes only in the wall band (plate edge + clip/snap cuts)")


def plate_gaps(bk):
    s = bk.section(plane_origin=[0, 0, 49.5], plane_normal=[0, 0, 1])
    g_ = Polygon()
    for e_ in s.discrete:
        g_ = g_.symmetric_difference(Polygon(e_[:, :2]).buffer(0))
    gg = max(getattr(g_, "geoms", [g_]), key=lambda q_: q_.area)
    ring = gg.exterior
    pts_ = [ring.interpolate(t_, normalized=True) for t_ in np.linspace(0, 1, 4000, endpoint=False)]
    d = np.array([in1.exterior.distance(p_) for p_ in pts_])
    return d, gg


d10, g10 = plate_gaps(B10); d16, g16 = plate_gaps(B16c)
# side-to-side play across the straight part (x at several y): cover inner width - plate width
pl = {}
for y in np.arange(30.0, 131.0, 10.0):
    hw = V.half_width(in1, y)
    w_c = hw[1] - hw[0]
    xs10 = g10.intersection(Polygon([(-500, y - 0.01), (500, y - 0.01), (500, y + 0.01), (-500, y + 0.01)])).bounds
    xs16 = g16.intersection(Polygon([(-500, y - 0.01), (500, y - 0.01), (500, y + 0.01), (-500, y + 0.01)])).bounds
    pl[f"y{y:g}"] = dict(cover_inner_width=round(w_c, 3), play_v16=round(w_c - (xs16[2] - xs16[0]), 3), play_test=round(w_c - (xs10[2] - xs10[0]), 3))
R["D_plate_edge_gap_to_cover_wall_z49.5"] = dict(
    test=dict(min=round(float(d10.min()), 3), median=round(float(np.median(d10)), 3), p90=round(float(np.percentile(d10, 90)), 3)),
    v16=dict(min=round(float(d16.min()), 3), median=round(float(np.median(d16)), 3), p90=round(float(np.percentile(d16, 90)), 3)),
    side_to_side_play_mm=pl,
    note="median = the plain plate edge; larger values are the clip / snap end cuts and the channel reliefs")
need(abs(np.median(d10) - PT.CLR) < 0.02 and d10.min() >= PT.CLR - 0.02, "D plate edge at CLR")
plain = [v_ for v_ in pl.values() if abs(v_["play_v16"] - 0.5) < 0.03]
need(len(plain) >= 2 and all(abs(v_["play_test"] - 2 * PT.CLR) < 0.03 for v_ in plain), "D side-to-side play = 2 x CLR")


# E: finger widths by ray + engagement same as v16 (from the suite)
def hits(mesh, o, dvec):
    loc, _, _ = mesh.ray.intersects_location([o], [dvec])
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(dvec, float), 3).tolist())


FW = {}
for sd, g in G["CLIPS"][tn].items():
    p, n, t = g["fr"]
    s_mid = 0.5 * (g["s_root"] + g["s_free"]) - g["sgn"] * 2.0
    o = np.r_[p + t * s_mid + n * (PT.CLR + P15.CLIP_T + 0.5), 49.0]
    h = [x for x in hits(B10, o, np.r_[-n, 0.0]) if x > 0]
    FW[f"side_clip_{sd}"] = dict(width_mm=round(h[1] - h[0], 3) if len(h) >= 2 else None,
                                 outer_edge_from_wall_mm=round(PT.CLR + P15.CLIP_T + 0.5 - h[1], 3) if len(h) >= 2 else None)
    need(len(h) >= 2 and abs(h[1] - h[0] - P15.CLIP_T) < 0.03 and abs(PT.CLR + P15.CLIP_T + 0.5 - h[1] - PT.CLR) < 0.03, f"E side clip {sd} 2.6 at CLR")
for sd, s in G["SN"].items():
    mid_y = 0.5 * (s["y0"] + s["y1"]) - 3.0
    pm, nm = P16.wall_curve(in1, s["side"], mid_y - 0.5, mid_y + 0.5, 3)
    pm, nm = pm[1], nm[1]
    o = np.r_[pm - nm * (PT.CLR + P16.FINGER_T + 0.5), 48.5]
    h = [x for x in hits(B10, o, np.r_[nm, 0.0]) if x > 0]
    FW[f"arc_finger_{sd}"] = dict(width_mm=round(h[1] - h[0], 3) if len(h) >= 2 else None,
                                  outer_edge_from_wall_mm=round(PT.CLR + P16.FINGER_T + 0.5 - h[1], 3) if len(h) >= 2 else None)
    need(len(h) >= 2 and abs(h[1] - h[0] - P16.FINGER_T) < 0.05 and abs(PT.CLR + P16.FINGER_T + 0.5 - h[1] - PT.CLR) < 0.05, f"E arc finger {sd} 3.0 at CLR")
R["E_finger_widths"] = FW
j16 = json.loads((O16 / "checks.json").read_text())
eng = {}
for sd in ("left", "right"):
    eng[f"tooth_{sd}"] = dict(test=G["R"]["clips"][tn][sd]["engagement_mm"], v16=j16["clips"][tn][sd]["engagement_mm"])
    eng[f"arc_bump_{sd}"] = dict(test=G["R"]["arc_snaps"][tn][sd]["bump_engagement_past_inner_wall_mm"],
                                 v16=j16["arc_snaps"][tn][sd]["bump_engagement_past_inner_wall_mm"])
for k, v_ in eng.items():
    need(abs(v_["test"] - v_["v16"]) < 0.02, f"E {k} engagement = v16")
R["E_engagement_past_inner_wall_mm"] = eng
R["E_slot_gaps"] = {sd: dict(stop=G["R"]["clips"][tn][sd]["stop_gap_behind_tooth_mm"], slot=G["R"]["clips"][tn][sd]["slot_gap_mid_finger_mm"])
                    for sd in ("left", "right")}
R["E_arc_slot_gaps"] = {sd: G["R"]["arc_snaps"][tn][sd]["slot_gap_mid_finger_mm"] for sd in ("left", "right")}
R["print"] = G["R"]["print"][f"bracket_{tn}"]
R["checks_v16_suite_ALL_OK"] = G["R"]["ALL_OK"]
R["checks_v16_suite_fails"] = G["fails"]
need(G["R"]["ALL_OK"], "checks_v16 suite on the pair")
R["fails"] = fails
R["ALL_OK"] = not fails
(OUT / "pair_checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(R, indent=1, default=float))
print(f"pair checks done {time.time() - T0:.0f}s")
