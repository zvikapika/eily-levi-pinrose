"""Checks for Pinrose v19 (new square strap bosses on the v17 covers). Writes out_v19/checks.json; ALL_OK must be true.
The v18 brackets are re-checked against these covers by checks_v19_brackets.py (full v18 suite) -> out_v19/v18_bracket_recheck/checks.json."""
import json, sys, time, hashlib
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Point
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as V
import pinrose_v19 as P
T0 = time.time()
OUT = P.OUT; A18 = V.HERE / "out_v18" / "asm"; PR = V.HERE.parent / "print"
ld = lambda p: trimesh.load(p)
R = {}; ok = True; fails = []


def need(c, what):
    global ok
    if not c:
        fails.append(what)
    ok &= bool(c)


def vol(m):
    return 0.0 if (m is None or m.is_empty or len(m.faces) == 0) else float(abs(m.volume))


def ivol(a, b):
    return vol(trimesh.boolean.intersection([a, b], engine="manifold"))


def mind(src, dst, n=6000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    return round(float(ProximityQuery(dst).on_surface(pts)[1].min()), 3)


def hits(mesh, o, d):
    loc, _, _ = mesh.ray.intersects_location([o], [d])
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(d, float), 3).tolist())


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


L = {n: ld(A18 / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(motor=motor, strap=L["strap"], strap2=L["strap2"], ring=L["ring"], coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
ZONE = trimesh.boolean.union([trimesh.creation.box(extents=[2 * P.ZONE_HALF, 2 * P.ZONE_HALF, P.BOSS_TOP_Z + 0.02],
                                                   transform=trimesh.transformations.translation_matrix([x, y, (P.BOSS_TOP_Z + 0.02) / 2]))
                              for _, x, y, _s in P.bosses()], engine="manifold")
BL = json.loads((OUT / "build_log.json").read_text())
R["numbers"] = BL["numbers"]

# 0. screw / nut numbers (artist: screws are 10 mm, nut position and material above the nut unchanged)
n = BL["numbers"]
need(n["above_nut_mm"] == 2.6 and P.SLOT_TOP_Z == 12.4, "material above the nut = v17 (2.6), nut top z 12.4 unchanged")
need(n["stack_ear_gap_cap_nut_mm"] <= 9.5, "ear + gap + boss above nut + nut <= 9.5 (M3x10 passes the nut)")
need(n["tip_past_nut_mm"] >= 1.0 and n["tip_above_hole_bottom_mm"] >= 0.5, "M3x10 tip passes the nut fully and clears the hole bottom")
need(P.SLOT_W == 6.0 and abs(P.SLOT_H - 3.1) < 1e-9 and P.ENTRY_CH == 0.5, "slot 6.0 x 3.1 (v17 5.9 x 2.8) + 0.5 entry chamfer")
need(P.SLOT_W < 2 * P.NUT_CORNER and n["nut_max_turn_deg"] < 15, "nut cannot spin in the slot")

# 1. covers
R["covers"] = {}
for tn in P.TYPES:
    t1 = time.time()
    f = OUT / f"cover_{tn}.stl"
    c19 = ld(f); c17 = ld(P.REF17 / f"cover_{tn}.stl")
    e = {}
    nb = len(c19.split(only_watertight=False))
    nm = int((np.bincount(c19.edges_unique_inverse, minlength=len(c19.edges_unique)) > 2).sum())
    e["stl"] = dict(watertight=bool(c19.is_watertight), bodies=nb, non_manifold_edges=nm, binary=f.read_bytes()[:5] != b"solid",
                    volume=round(float(c19.volume), 1), size=np.round(c19.extents, 2).tolist(), MB=round(f.stat().st_size / 1e6, 2))
    need(c19.is_watertight and nb == 1 and nm == 0 and e["stl"]["binary"], f"{tn} cover stl")
    # change only at the bosses
    add = trimesh.boolean.difference([c19, c17], engine="manifold"); rem = trimesh.boolean.difference([c17, c19], engine="manifold")
    rim = P.inner_outline(c17)
    inside = P.prism(rim.buffer(0.55, 64), -1, 60)
    e["change"] = dict(added_mm3=round(vol(add), 2), removed_mm3=round(vol(rem), 2),
                       added_outside_boss_zones_mm3=round(vol(trimesh.boolean.difference([add, ZONE], engine="manifold")), 4),
                       removed_outside_boss_zones_mm3=round(vol(trimesh.boolean.difference([rem, ZONE], engine="manifold")), 4),
                       added_beyond_inner_wall_plus_0p55_mm3=round(vol(trimesh.boolean.difference([add, inside], engine="manifold")), 4),
                       bounds_equal_v17=bool(np.allclose(c19.bounds, c17.bounds, atol=1e-3)))
    need(e["change"]["added_outside_boss_zones_mm3"] < 0.1 and e["change"]["removed_outside_boss_zones_mm3"] < 0.1, f"{tn} changes only at the bosses")
    need(e["change"]["added_beyond_inner_wall_plus_0p55_mm3"] < 0.1 and e["change"]["bounds_equal_v17"], f"{tn} outside of the cover unchanged")
    addc = trimesh.util.concatenate([b for b in trimesh.boolean.intersection([add, ZONE], engine="manifold").split(only_watertight=False) if abs(b.volume) > 0.5])
    # clashes with the unit's other parts: nothing new
    cl = {}
    for k, m in OTH.items():
        a19, a17, an = ivol(c19, m), ivol(c17, m), ivol(addc, m)
        cl[k] = dict(v19_mm3=round(a19, 3), v17_mm3=round(a17, 3), new_material_mm3=round(an, 4))
        need(an < 0.01 and a19 <= a17 + 0.01, f"{tn} cover x {k}: no new clash")
    BS = trimesh.boolean.union([P.boss_solid(x, y, rim) for _, x, y, _s in P.bosses()], engine="manifold")   # designed new boss solids
    cl["gap_new_boss_to_motor_mm"] = mind(BS, motor)
    cl["note_motor"] = "the v17 round bosses (kept inside the new squares) touch the motor tangentially at axis height, as printed before"
    cl["gap_new_boss_to_straps_mm"] = min(mind(addc, L["strap"]), mind(addc, L["strap2"]))
    need(cl["gap_new_boss_to_motor_mm"] >= P.MOTOR_CLR - 0.02, f"{tn} new boss {P.MOTOR_CLR} off the motor")
    need(cl["gap_new_boss_to_straps_mm"] >= 0.45, f"{tn} strap ears 0.5 above the boss top (clamp travel kept)")
    for sd in ("left", "right"):
        ch = ld(A18 / f"channel_{tn}_{sd}.stl")
        cl[f"channel_{sd}_mm3"] = round(ivol(c19, ch), 4)
        need(cl[f"channel_{sd}_mm3"] < 0.001, f"{tn} channel {sd} clear")
    bk = ld(A18 / f"bracket_{tn}.stl")
    cl["bracket_v18_x_cover_v19_mm3"] = round(ivol(c19, bk), 4)
    cl["bracket_v18_x_cover_v17_mm3"] = round(ivol(c17, bk), 4)
    cl["bracket_x_new_material_mm3"] = round(ivol(addc, bk), 4)
    cl["gap_new_boss_to_bracket_mm"] = mind(addc, bk)
    need(cl["bracket_x_new_material_mm3"] < 0.001 and abs(cl["bracket_v18_x_cover_v19_mm3"] - cl["bracket_v18_x_cover_v17_mm3"]) < 0.01,
         f"{tn} v18 bracket: same contact as on the v17 cover (only the arc-snap preload)")
    e["clash"] = cl
    # slot / hole / boss geometry by rays, every boss
    bo = {}
    for nm_, bx, yb, sy in P.bosses():
        sxo = 1.0 if bx > V.AXIS_X else -1.0              # outward (toward the side wall)
        zc = (P.SLOT_BOT_Z + P.SLOT_TOP_Z) / 2
        g = {}
        g["slot_width"] = round(hits(c19, np.r_[bx, yb + sy * 2.5, zc], [1, 0, 0])[0] + hits(c19, np.r_[bx, yb + sy * 2.5, zc], [-1, 0, 0])[0], 3)
        g["slot_height"] = round(hits(c19, np.r_[bx + 2.2, yb, zc], [0, 0, 1])[0] + hits(c19, np.r_[bx + 2.2, yb, zc], [0, 0, -1])[0], 3)
        g["slot_z"] = [round(zc - hits(c19, np.r_[bx + 2.2, yb, zc], [0, 0, -1])[0], 3), round(zc + hits(c19, np.r_[bx + 2.2, yb, zc], [0, 0, 1])[0], 3)]
        up = hits(c19, np.r_[bx + 2.2, yb, P.SLOT_TOP_Z + 0.02], [0, 0, 1])
        g["material_above_nut"] = round(up[0] + 0.02, 3) if up else None
        g["slot_back_behind_axis"] = hits(c19, np.r_[bx, yb, zc], [0, -sy, 0])[0]
        fw = [h for h in hits(c19, np.r_[bx + 2.2, yb, zc], [0, sy, 0])]
        g["mouth_free_ray_mm"] = fw[0] if fw else 99.0
        dn = hits(c19, np.r_[bx, yb, P.BOSS_TOP_Z + 1.0], [0, 0, -1])
        g["hole_bottom_z"] = round(P.BOSS_TOP_Z + 1.0 - dn[0], 3) if dn else None
        # side walls of the slot (min over the slot height): toward the motor and toward the side wall
        wi, wo = [], []
        for z in np.linspace(P.SLOT_BOT_Z + 0.05, P.SLOT_TOP_Z - 0.05, 8):
            for yy in (yb - 3, yb, yb + 3):
                hi = hits(c19, np.r_[bx, yy, z], [-sxo, 0, 0]); ho = hits(c19, np.r_[bx, yy, z], [sxo, 0, 0])
                if len(hi) >= 2:
                    wi.append(hi[1] - hi[0])
                if len(ho) >= 2:
                    wo.append(ho[1] - ho[0])
        g["slot_wall_toward_motor_min_mm"] = round(min(wi), 2)
        g["slot_wall_outer_min_mm"] = round(min(wo), 2)
        from shapely.geometry import box as sbox
        def ring_area(cv, z):
            s_ = cv.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]); q_, _ = s_.to_2D(to_2D=np.eye(4))
            from shapely.ops import unary_union
            return unary_union([p for p in q_.polygons_full]).intersection(sbox(bx - 6.01, yb - 6.01, bx + 6.01, yb + 6.01)).area
        g["material_holding_the_top_at_z12p3_mm2"] = dict(v17=round(ring_area(c17, 12.3), 1), v19=round(ring_area(c19, 12.3), 1),
                                                          note="boss section just under the slot roof, inside the 12x12 square (what the part above the nut hangs on)")
        s = c19.section(plane_origin=[0, 0, 14.0], plane_normal=[0, 0, 1])
        p2, _ = s.to_2D(to_2D=np.eye(4))
        pg = [p for p in p2.polygons_full if p.contains(Point(bx + sxo * 4.5, yb))][0]
        g["boss_plan_at_z14_bounds"] = np.round(pg.bounds, 2).tolist()
        g["boss_plan_at_z14_area_mm2"] = round(pg.area, 1)
        need(abs(g["slot_width"] - 6.0) < 0.02 and abs(g["slot_height"] - 3.1) < 0.02 and abs(g["slot_z"][1] - 12.4) < 0.02, f"{tn} {nm_} slot size/place")
        need(g["material_above_nut"] is not None and abs(g["material_above_nut"] - 2.6) < 0.03, f"{tn} {nm_} 2.6 above the nut")
        need(abs(g["slot_back_behind_axis"] - P.SLOT_BACK) < 0.02, f"{tn} {nm_} slot ends at the screw (nut captive, centred)")
        need(g["mouth_free_ray_mm"] > P.BOSS_SQ / 2 + 0.5, f"{tn} {nm_} slot mouth open")
        need(g["hole_bottom_z"] is not None and abs(g["hole_bottom_z"] - P.HOLE_BOT_Z) < 0.02, f"{tn} {nm_} Ø3.3 hole open to z 7")
        need(g["slot_wall_toward_motor_min_mm"] >= 1.75 and g["slot_wall_outer_min_mm"] >= 2.9, f"{tn} {nm_} slot side walls")
        bo[nm_] = g
    e["bosses"] = bo
    # printability (front face down): downward faces in the boss zones steeper than 45 deg may only be the slot roof bridges
    fc = c19.triangles_center; nz = c19.face_normals[:, 2]
    inz = np.zeros(len(fc), bool)
    for _, x, y, _s in P.bosses():
        inz |= (np.abs(fc[:, 0] - x) < P.ZONE_HALF) & (np.abs(fc[:, 1] - y) < P.ZONE_HALF)
    sel = inz & (fc[:, 2] > V.FLOOR_T + 0.05) & (fc[:, 2] < P.BOSS_TOP_Z + 0.1) & (nz < -np.cos(np.radians(45)) - 0.01)
    roof = np.abs(fc[sel, 2] - P.SLOT_TOP_Z) < 1e-3
    span = 0.0
    for _, x, y, _s in P.bosses():
        m_ = sel.copy(); m_[sel] = roof
        m_ &= (np.abs(fc[:, 0] - x) < P.ZONE_HALF) & (np.abs(fc[:, 1] - y) < P.ZONE_HALF)
        if m_.any():
            vv = c19.triangles[m_].reshape(-1, 3)
            span = max(span, float(vv[:, 0].max() - vv[:, 0].min()))
    e["print"] = dict(overhang_faces_beyond_45deg=int(sel.sum()), of_which_slot_roof_bridges=int(roof.sum()),
                      bridge_span_mm=round(span, 3), others=int((~roof).sum()))
    need(int((~roof).sum()) == 0 and span <= 6.0 + 1e-3, f"{tn} boss zone prints without support (only the 6.0 slot-roof bridges)")
    R["covers"][tn] = e
    print(tn, f"{time.time() - t1:.0f}s", flush=True)

# 2. common parts + brackets = the existing files
c = BL["common"]
R["common"] = dict(c, strap_same_as_v17_and_v18=c["motor_strap"] == c["motor_strap_v17"] == c["motor_strap_v18_flat"],
                   ring_same_as_3d_original=c["pinruso"] == c["pinruso_3d"])
need(R["common"]["strap_same_as_v17_and_v18"] and R["common"]["ring_same_as_3d_original"], "one common strap + ring (unchanged files)")
st = L["strap"]
R["common"]["strap_holes_on_the_screw_axes"] = {}
for nm_, bx, yb, sy in P.bosses():
    sm = st if yb < 75 else L["strap2"]
    h = hits(sm, np.r_[bx, yb, 30.0], [0, 0, -1])
    R["common"]["strap_holes_on_the_screw_axes"][nm_] = (len(h) == 0)
    need(len(h) == 0, f"strap hole over {nm_}")
R["brackets"] = {}
for tn in P.TYPES:
    a, b, p = md5(OUT / f"pinruswall_{tn}.stl"), md5(V.HERE / "out_v18" / f"pinruswall_{tn}.stl"), md5(PR / "1_unit_v18" / f"type_{tn}" / f"pinruswall_{tn}.stl")
    R["brackets"][tn] = dict(same_as_v18=a == b == p)
    need(a == b == p, f"{tn} bracket = v18 file")
rc = V.HERE / "out_v19" / "v18_bracket_recheck" / "checks.json"
if rc.exists():
    R["v18_suite_on_v19_covers"] = dict(ALL_OK=json.loads(rc.read_text())["ALL_OK"], file=str(rc.relative_to(V.HERE)))
    need(R["v18_suite_on_v19_covers"]["ALL_OK"], "full v18 bracket suite on the v19 covers")
else:
    need(False, "v18 suite on v19 covers not run")
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
