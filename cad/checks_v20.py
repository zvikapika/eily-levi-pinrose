"""Checks for Pinrose v20 (common channel gap G = 20 mm, option B). Writes out_v20/checks.json; ALL_OK must be true.
The full v18 bracket / closure suite on the v20 parts is checks_v20_suite.py -> out_v20/checks_suite.json (its ALL_OK is required here).
v20-specific:
 1. covers: 5 types = the v19 files (md5); +38/-40/+45/+50 = v19 with ONE window moved (all other geometry unchanged: symdiff vs v19
    only inside the old + new window zones; same window size; window prints the same way (top = bridge, nothing else new)).
 2. gap rule per type: a straight-cut 17 x 17 channel on each side, end faces 20 mm apart, gap middle on M; each end: centreline >= 10,
    whole end face >= 5.5 inside the real inner outline (69 lines), the last 5 mm inside the outline.
 3. channel stubs vs cover / internals (3D), reliefs vs side-clip zones, arc-snap zones, wire gate, wall-screw countersinks (plan).
 4. wall screw 2 = card B column; common strap + ring = v19 files; strap bosses / nut slot numbers = v19.
"""
import json, sys, time, hashlib
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Point
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v20 as P20
import pinrose_v2 as V
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v17 as P17
import pinrose_v18 as P18
import pinrose_v19 as P19
T0 = time.time()
OUT = P20.OUT; A = OUT / "asm"; O19 = V.HERE / "out_v19"
ld = lambda p: trimesh.load(p)
R = {}; ok = True; fails = []
TY = P20.TYPES


def need(c, what):
    global ok
    if not c:
        fails.append(what)
    ok &= bool(c)


def vol(m):
    return 0.0 if (m is None or m.is_empty or len(m.faces) == 0) else float(abs(m.volume))


def ivol(a, b):
    return vol(trimesh.boolean.intersection([a, b], engine="manifold"))


def mind(src, dst, n=12000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    return round(float(ProximityQuery(dst).on_surface(pts)[1].min()), 3)


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


BL = json.loads((OUT / "build_log.json").read_text())
CJ = json.loads((OUT / "chans.json").read_text())
CJ17 = json.loads((V.HERE / "out_v17" / "chans.json").read_text())
L = {n: ld(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(motor=motor, strap=L["strap"], strap2=L["strap2"], ring=L["ring"], coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
IN1 = P17.IN1

# 1. covers
R["covers"] = {}
for tn in TY:
    f = OUT / f"cover_{tn}.stl"; c20 = ld(f); c19 = ld(O19 / f"cover_{tn}.stl")
    e = {}
    nb = len(c20.split(only_watertight=False))
    nm = int((np.bincount(c20.edges_unique_inverse, minlength=len(c20.edges_unique)) > 2).sum())
    e["stl"] = dict(watertight=bool(c20.is_watertight), bodies=nb, non_manifold_edges=nm, binary=f.read_bytes()[:5] != b"solid",
                    volume=round(float(c20.volume), 1), MB=round(f.stat().st_size / 1e6, 2))
    need(c20.is_watertight and nb == 1 and nm == 0 and e["stl"]["binary"], f"{tn} cover stl")
    same = md5(f) == md5(O19 / f"cover_{tn}.stl")
    e["byte_identical_to_v19"] = same
    if tn not in P20.MOVED_TYPES:
        need(same, f"{tn} cover = v19 file (byte-identical)")
    else:
        need(not same, f"{tn} cover changed")
        sd = next(s for s in ("left", "right") if P20.CLIPS20[tn][s]["moved"])
        g_old = P15.clip_from_json(CJ17[tn]["clips"][sd]); g_new = P15.clip_from_json(CJ[tn]["clips"][sd])
        zone = trimesh.boolean.union([V.prism(g["window"].buffer(1.0), P15.WIN_BOT_Z - 1.0, P15.WIN_TOP_Z + 1.0) for g in (g_old, g_new)], engine="manifold")
        add = trimesh.boolean.difference([c20, c19], engine="manifold"); rem = trimesh.boolean.difference([c19, c20], engine="manifold")
        # deviation outside the window zones by surface sampling both ways (the boolean symdiff there is only float32 re-triangulation
        # noise on the coincident wall faces: ~0.05 mm3 spread over ~4000 mm2 = 1e-5 mm thick)
        def dev(a, b):
            pts, _ = trimesh.sample.sample_surface_even(a, 60000, seed=2)
            pts = pts[~zone.contains(pts)]
            return round(float(ProximityQuery(b).on_surface(pts)[1].max()), 5)
        e["change_vs_v19"] = dict(side=sd, window_moved_mm=P20.CLIPS20[tn][sd]["moved_mm"],
                                  window_centre_y=[round(float((np.asarray(g["fr"][0]) + np.asarray(g["fr"][2]) * g["s_c"])[1]), 2) for g in (g_old, g_new)],
                                  added_mm3=round(vol(add), 3), removed_mm3=round(vol(rem), 3),
                                  added_outside_window_zones_mm3=round(vol(trimesh.boolean.difference([add, zone], engine="manifold")), 4),
                                  removed_outside_window_zones_mm3=round(vol(trimesh.boolean.difference([rem, zone], engine="manifold")), 4),
                                  window_volume_mm3=round(float(P15.window_mesh(g_new).volume), 3),
                                  max_surface_deviation_outside_window_zones_mm=max(dev(c20, c19), dev(c19, c20)),
                                  bounds_equal_v19=bool(np.allclose(c20.bounds, c19.bounds, atol=1e-3)))
        ch = e["change_vs_v19"]
        need(ch["max_surface_deviation_outside_window_zones_mm"] < 0.005 and ch["added_outside_window_zones_mm3"] < 0.1
             and ch["removed_outside_window_zones_mm3"] < 0.1, f"{tn} cover changed only at the moved window")
        need(abs(ch["added_mm3"] - ch["removed_mm3"]) < 0.3 and ch["bounds_equal_v19"], f"{tn} same window, same outside")
        # window open through the wall at the new place, closed at the old place (rays along the wall normal at mid window height)
        zc = 0.5 * (P15.WIN_BOT_Z + P15.WIN_TOP_Z)
        def through(g, s):
            p, n, t = g["fr"]; o = np.r_[p + t * s + n * 3.0, zc]; d = np.r_[-n, 0.0]      # from 3 mm inside, outward
            loc, _, _ = c20.ray.intersects_location([o], [d])
            return [round(h, 3) for h in sorted(((np.asarray(loc).reshape(-1, 3) - o) @ d).tolist()) if h < 3.0 + 1.6 + 0.5]
        far_old = g_old["s_c"] - np.sign(g_new["s_c"] - g_old["s_c"]) * (P15.WIN_W / 2 - 0.3)     # old-window edge away from the new one
        ch["ray_hits_new_window_centre"] = through(g_new, g_new["s_c"]); ch["ray_hits_old_window_far_edge"] = through(g_old, far_old)
        need(len(ch["ray_hits_new_window_centre"]) == 0 and len(ch["ray_hits_old_window_far_edge"]) == 2, f"{tn} new window open, old window closed")
        # printability: downward faces steeper than 45 deg in the new window zone = the window top (bridge) only, as at the old place in v19
        def ov(m, g):
            fc = m.triangles_center; nz = m.face_normals[:, 2]
            inz = np.array([g["window"].buffer(1.0).contains(Point(q[:2])) for q in fc]) & (fc[:, 2] > P15.WIN_BOT_Z - 1) & (fc[:, 2] < P15.WIN_TOP_Z + 1)
            # cover prints front face down (z up in print = z up here): faces with normal z < -cos 45 hang over air
            sel = inz & (nz < -np.cos(np.radians(45)) - 0.01)
            return round(float(m.area_faces[sel].sum()), 3), sorted(set(np.round(fc[sel, 2], 2).tolist()))
        ch["overhang_new_window_v20"] = ov(c20, g_new); ch["overhang_old_window_v19"] = ov(c19, g_old)
        need(abs(ch["overhang_new_window_v20"][0] - ch["overhang_old_window_v19"][0]) < 0.5, f"{tn} moved window prints as before (same bridge)")
        # clash with internals / bracket unchanged
        for k, m in OTH.items():
            a20, a19 = ivol(c20, m), ivol(c19, m)
            need(a20 <= a19 + 0.01, f"{tn} cover x {k}: no new clash")
    R["covers"][tn] = e
    print("cover", tn, f"{time.time() - T0:.0f}s", flush=True)

# 2. + 3. gap rule, channel stubs, plan clearances
R["gap"] = {}
for tn in TY:
    gr = P20.gap_report(P20.FK, tn)
    e = dict(gr)
    need(abs(gr["gap_between_end_faces_mm"] - P20.G) < 0.01 and abs(gr["gap_plan_distance_mm"] - P20.G) < 0.01, f"{tn} channel end faces {P20.G:g} mm apart")
    need(gr["M_offset_from_gap_middle_mm"] <= 0.15, f"{tn} M on the gap middle (<= 0.15)")
    for sd, s in gr["sides"].items():
        need(s["centreline_insertion_mm"] >= P14.CH_IN - 0.01 and s["min_corner_insertion_mm"] >= P17.INS_MIN + P17.INS_CLR - 0.02 and s["whole_end_face_5mm_inside"],
             f"{tn} {sd} v17 insertion rule (centreline >= 10, whole end face >= 5.5 inside)")
    ends, _, _ = P14.end_data(P20.FK, tn)
    cz = [P15.clip_from_json(c)["zone"] for c in CJ[tn]["clips"].values()]
    snz = [P18.snap_geom(IN1, float(v["y"]))[sd]["zone"] for sd, v in BL["types"][tn]["arc_snaps"].items() if v.get("y") is not None]
    cov = ld(OUT / f"cover_{tn}.stl"); bk = ld(A / f"bracket_{tn}.stl")
    e["stubs"] = {}
    for r in ends.values():
        sd = r["E"].f["front_name"]
        ch = P14.channel_end_mesh(r)                                  # straight-cut 17 x 17 stub up to the end face
        rel = P14.relief_plan(r)
        x = dict(x_cover_mm3=round(ivol(ch, cov), 4), gap_to_cover_mm=mind(ch, cov), x_bracket_mm3=round(ivol(ch, bk), 4),
                 gap3d={k: mind(ch, m) for k, m in OTH.items()},
                 relief_to_side_clip_zones=round(min(rel.distance(z) for z in cz), 3),
                 relief_to_arc_snap_zones=round(min(rel.distance(z) for z in snz), 3),
                 relief_to_wire_gate=round(rel.distance(P14.gate_plan()), 3),
                 relief_to_wall_screw1_csk=round(Point(V.AXIS_X, V.WALL_SCREW_Y[0]).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel), 3),
                 relief_to_wall_screw2_csk=round(Point(V.AXIS_X, CJ[tn]["y2"]).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel), 3))
        x["min_3d_gap_to_internals"] = min(x["gap3d"].values())
        need(x["x_cover_mm3"] == 0 and x["gap_to_cover_mm"] >= 0.45 and x["x_bracket_mm3"] == 0, f"{tn} {sd} stub clear of cover + bracket")
        need(x["min_3d_gap_to_internals"] >= 2.0, f"{tn} {sd} stub >= 2.0 from motor / straps / coupler / crank / ring")
        need(x["relief_to_side_clip_zones"] >= P20.CLIP_REL_MIN - 0.01 and x["relief_to_arc_snap_zones"] >= 3.0 and x["relief_to_wire_gate"] >= 2.0,
             f"{tn} {sd} relief clear of clips (2.0) / arc snaps (3.0) / wire gate (2.0)")
        need(x["relief_to_wall_screw1_csk"] >= P14.SCREW_RELIEF_MIN - 0.01 and x["relief_to_wall_screw2_csk"] >= P14.SCREW_RELIEF_MIN - 0.01,
             f"{tn} {sd} relief clear of the wall-screw countersinks")
        e["stubs"][sd] = x
    e["wall_screw2_y"] = CJ[tn]["y2"]
    need(abs(CJ[tn]["y2"] - P20.SCREW2_B[tn]) < 1e-9, f"{tn} wall screw 2 at y {P20.SCREW2_B[tn]} (card B column)")
    R["gap"][tn] = e
    print("gap", tn, gr["gap_between_end_faces_mm"], gr["M_offset_from_gap_middle_mm"],
          {sd: (x["min_3d_gap_to_internals"], x["relief_to_side_clip_zones"]) for sd, x in e["stubs"].items()}, f"{time.time() - T0:.0f}s", flush=True)

# 4. common parts, boss numbers
c = BL["common"]
R["common"] = dict(c, strap_same_as_v19=c["motor_strap"] == c["motor_strap_v19"], ring_same_as_v19=c["pinruso"] == c["pinruso_v19"])
need(R["common"]["strap_same_as_v19"] and R["common"]["ring_same_as_v19"], "one common strap + ring (v19 files)")
n19 = json.loads((O19 / "build_log.json").read_text())["numbers"]
R["boss_numbers_same_as_v19"] = json.loads(json.dumps(P19.numbers(), default=float)) == n19
need(R["boss_numbers_same_as_v19"], "strap bosses / nut slot / M3x10 numbers = v19")
sj = OUT / "checks_suite.json"
if sj.exists():
    S = json.loads(sj.read_text())
    R["v18_suite_on_v20"] = dict(ALL_OK=S["ALL_OK"], fails=S["fails"], file=str(sj.relative_to(V.HERE)))
    need(S["ALL_OK"], "full v18 bracket/closure suite on the v20 parts")
else:
    need(False, "v18 suite on v20 not run")
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
