"""Independent check of the v19 strap bosses (task t_98e958d3), from the SHIPPED print files only.
Artist: "No more material ABOVE the nut - only on the SIDES. I only have M3 screws 10 mm long."
Compares print/1_unit_v19/type_*/cover_*.stl with print/1_unit_v17/type_*/cover_*.stl:
 - nothing of v19 above z 15 anywhere that v17 did not have (boss not raised)
 - slot roof (nut seat) z identical, cap thickness above the nut identical, near the screw the cap is unchanged
 - added material in the boss zone only grows sideways (outside the v17 Ø10 boss footprint) above the nut
 - screw stack: M3x10 from the strap ear top through the nut, thread engagement in the nut, tip clear of the hole bottom
Writes cad/out_v19/verify_nut_height.json
"""
import json
import hashlib
import zipfile
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import Point

R = Path(__file__).resolve().parent.parent
P17, P19 = R / "print/1_unit_v17", R / "print/1_unit_v19"
TYPES = ["t0", "p12", "m14", "p25", "m27", "p38", "m40", "p45", "p50"]
SCREWS = [(-59.0, 66.0, -1), (-27.0, 66.0, -1), (-59.0, 81.0, +1), (-27.0, 81.0, +1)]  # x, y, slot opening dir (y)
SCREW_L, NUT_T, HEAD_ON = 10.0, 2.4, "ear top"
I = lambda a, b: trimesh.boolean.intersection([a, b], engine="manifold")
Dm = lambda a, b: trimesh.boolean.difference([a, b], engine="manifold")
md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest()


def hits(m, x, y, z0, d):
    """sorted z of all surface crossings along a vertical ray from z0 in direction d (+1 up / -1 down)."""
    loc, _, _ = m.ray.intersects_location([[x, y, z0]], [[0, 0, d]], multiple_hits=True)
    z = sorted(set(np.round(loc[:, 2], 3))) if len(loc) else []
    return z if d > 0 else z[::-1]


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def cyl(x, y, r, z0, z1):
    c = trimesh.creation.cylinder(radius=r, height=z1 - z0, sections=128)
    c.apply_translation([x, y, (z0 + z1) / 2])
    return c


out = dict(source="shipped STLs in print/1_unit_v17 and print/1_unit_v19", types={})
ok = True
for t in TYPES:
    c17 = trimesh.load(P17 / f"type_{t}/cover_{t}.stl")
    c19 = trimesh.load(P19 / f"type_{t}/cover_{t}.stl")
    r = dict(md5_equals_out_v19=md5(P19 / f"type_{t}/cover_{t}.stl") == md5(R / f"cad/out_v19/cover_{t}.stl"),
             max_z_v17=round(float(c17.bounds[1, 2]), 3), max_z_v19=round(float(c19.bounds[1, 2]), 3))
    add = Dm(c19, c17)
    rem = Dm(c17, c19)
    big = 500
    r["added_above_z15_mm3"] = round(float(I(add, box(-big, big, -big, big, 15.0 + 1e-3, big)).volume), 4) if add.volume > 0 else 0.0
    r["added_total_mm3"] = round(float(add.volume), 1)
    r["removed_total_mm3"] = round(float(rem.volume), 1)
    bl = []
    for x, y, sy in SCREWS:
        b = dict(screw_xy=[x, y])
        # boss top on the screw ring (around the hole, inside the old Ø10): first hit from above
        top17 = [hits(c17, x + dx, y + dy, 40, -1)[0] for dx, dy in [(2.6, 0), (-2.6, 0), (0, -sy * 2.6)]]
        top19 = [hits(c19, x + dx, y + dy, 40, -1)[0] for dx, dy in [(2.6, 0), (-2.6, 0), (0, -sy * 2.6)]]
        b["boss_top_z_v17"], b["boss_top_z_v19"] = top17, top19
        # highest v19 surface over the whole new 12x12 square (+ flare) footprint: must not exceed v17 boss top
        grid = [(x + dx, y + dy) for dx in np.linspace(-5.9, 5.9, 13) for dy in np.linspace(-5.9, 5.9, 13)
                if np.hypot(dx, dy) > 1.9]
        tops = []
        for gx, gy in grid:
            h = hits(c19, gx, gy, 40, -1)
            # only surfaces that belong to the boss (below 20), side wall can be taller outside the boss
            if h and h[0] < 16.5:
                tops.append(h[0])
        b["v19_boss_footprint_max_top_z"] = max(tops)
        # nut slot roof / floor (x off-axis by 2.0 so the ray misses the Ø3.3 hole)
        for nm, m in (("v17", c17), ("v19", c19)):
            up = hits(m, x + 2.0, y, 11.0, +1)
            dn = hits(m, x + 2.0, y, 11.0, -1)
            b[f"slot_roof_z_{nm}"] = up[0]
            b[f"slot_floor_z_{nm}"] = dn[0]
            b[f"cap_above_nut_{nm}"] = round(up[1] - up[0], 3)
            # screw hole: from above the boss straight down the axis -> hole bottom
            ax = hits(m, x, y, 40, -1)
            b[f"hole_axis_hits_{nm}"] = ax[:4]
            # slot width at mid height across x
            sw = [z for z in []]
            lx = m.ray.intersects_location([[x, y - sy * 0.0 + sy * 2.5, 11.0]], [[1, 0, 0]], multiple_hits=True)[0]
            rx = m.ray.intersects_location([[x, y + sy * 2.5, 11.0]], [[-1, 0, 0]], multiple_hits=True)[0]
            b[f"slot_width_{nm}"] = round(float(lx[:, 0].min() - rx[:, 0].max()), 3)
        # cap (z slot roof..15) near the screw: v17 vs v19 identical inside the v17 Ø10 footprint
        cap_zone = cyl(x, y, 4.9, 12.4 + 0.01, 15.0 - 0.01)
        a17, a19 = I(c17, cap_zone).volume, I(c19, cap_zone).volume
        b["cap_inside_v17_D10_vol_v17_v19"] = [round(float(a17), 2), round(float(a19), 2)]
        # all material added above the nut-seat plane near this boss: where is it? (min distance from screw axis)
        zone_add = I(add, box(x - 9, x + 9, y - 9, y + 9, 12.4 + 0.01, 15.0 + 1)) if add.volume > 0 else None
        if zone_add is not None and zone_add.volume > 1e-3:
            sec = zone_add.section(plane_origin=[0, 0, 13.7], plane_normal=[0, 0, 1])
            p2, _ = sec.to_2D(to_2D=np.eye(4)) if sec is not None else (None, None)
            # ignore tessellation slivers (hole Ø3.3 drawn with a different segment count in v17/v19): area < 0.05 mm2
            polys = [pg for pg in p2.polygons_full if pg.area > 0.05] if p2 is not None else []
            dmin = min(Point(x, y).distance(pg) for pg in polys) if polys else None
            b["added_above_nut_seat_mm3"] = round(float(zone_add.volume), 2)
            b["added_above_nut_seat_sliver_polys_ignored"] = (len(p2.polygons_full) - len(polys)) if p2 is not None else 0
            # not raised: on a 0.25 mm grid over +-9 mm, wherever v19's top surface is higher than v17's, it is <= 15.0
            gg = np.arange(-9, 9.001, 0.25)
            pts = np.array([[x + dx, y + dy, 60.0] for dx in gg for dy in gg])
            zz = {}
            for nm, m in (("a", c17), ("b", c19)):
                loc, idx, _ = m.ray.intersects_location(pts, np.tile([0, 0, -1.0], (len(pts), 1)), multiple_hits=False)
                zz[nm] = np.full(len(pts), -1.0)
                zz[nm][idx] = loc[:, 2]
            raised = (zz["b"] - zz["a"]) > 1e-3
            b["grid_cells_with_new_top"] = int(raised.sum())
            b["added_above_nut_seat_max_z"] = round(float(zz["b"][raised].max()), 3) if raised.any() else None
            b["added_above_nut_seat_min_dist_from_axis_at_z13.7"] = round(float(dmin), 2) if dmin is not None else None
        else:
            b["added_above_nut_seat_mm3"] = 0.0
        bl.append(b)
        good = (max(top19) <= max(top17) + 1e-3 and b["v19_boss_footprint_max_top_z"] <= 15.0 + 1e-3
                and abs(b["slot_roof_z_v19"] - b["slot_roof_z_v17"]) < 1e-3
                and abs(b["cap_above_nut_v19"] - b["cap_above_nut_v17"]) < 1e-3
                and abs(a17 - a19) < 0.05 * a17
                and (b.get("added_above_nut_seat_max_z") or 0) <= 15.0 + 1e-3
                and (b.get("added_above_nut_seat_min_dist_from_axis_at_z13.7") or 99) >= 4.9)
        b["ok"] = bool(good)
        ok &= good
    r["bosses"] = bl
    r["ok"] = bool(r["md5_equals_out_v19"] and r["added_above_z15_mm3"] < 1e-3 and r["max_z_v19"] <= r["max_z_v17"] + 1e-3
                   and all(b["ok"] for b in bl))
    ok &= r["ok"]
    out["types"][t] = r
    print(t, "ok" if r["ok"] else "FAIL", r["max_z_v17"], r["max_z_v19"], r["added_above_z15_mm3"],
          [(b["slot_roof_z_v17"], b["slot_roof_z_v19"], b["cap_above_nut_v19"], b["slot_width_v19"]) for b in bl[:1]], flush=True)

# ---- screw stack with the shipped strap ----
s = trimesh.load(P19 / "common/motor_strap.stl")
st = dict(strap_md5=md5(P19 / "common/motor_strap.stl"), strap_md5_v17=md5(P17 / "common/motor_strap_v17.stl"), strap_bounds=np.round(s.bounds, 3).tolist())
# the strap file is in the assembly frame? locate its ear holes by vertical rays on a fine grid near the expected screw xs
ear = {}
for x in (2.0, 4.0, 6.0, 7.0, 33.0, 36.0, 38.0):
    for y in (3.0, 6.5, 10.0):
        ear[f"{x:g},{y:g}"] = hits(s, x, y, 60, -1)
st["ear_probe_print_frame_z_hits"] = ear
# ear thickness along the hole axis (y in the print frame): material at x 6 (beside the hole), nothing at x 4 (hole)
loc, _, _ = s.ray.intersects_location([[6.0, -5.0, 5.0]], [[0, 1, 0]], multiple_hits=True)
ys = sorted(set(np.round(loc[:, 1], 3)))
st["ray_along_y_beside_hole_y_hits"] = ys
loc, _, _ = s.ray.intersects_location([[4.0, -5.0, 5.0]], [[0, 1, 0]], multiple_hits=True)
st["ray_along_y_through_hole_y_hits"] = sorted(set(np.round(loc[:, 1], 3))) if len(loc) else []
EAR_T = ys[1] - ys[0]
st["ear_thickness"] = round(float(EAR_T), 3)
# screw stack in the assembly (strap ear underside 0.5 above the boss top before tightening = clamp travel)
BOSS_TOP, ROOF, GAP = 15.0, out["types"]["m40"]["bosses"][0]["slot_roof_z_v19"], 0.5
HOLE_BOT = out["types"]["m40"]["bosses"][0]["hole_axis_hits_v19"][0]
for state, gap in (("snug (ear 0.5 above boss)", GAP), ("fully clamped (ear on boss)", 0.0)):
    head = BOSS_TOP + gap + EAR_T
    tip = head - SCREW_L
    nut_bot, nut_top = ROOF - NUT_T, ROOF
    st[state] = dict(head_z=round(head, 2), tip_z=round(tip, 2), nut_z=[round(nut_bot, 2), nut_top],
                     thread_in_nut_mm=round(max(0.0, min(nut_top, head) - max(nut_bot, tip)), 2),
                     nut_full_threads=bool(tip <= nut_bot), tip_past_nut_mm=round(nut_bot - tip, 2),
                     tip_above_hole_bottom_mm=round(tip - HOLE_BOT, 2))
screw_ok = all(st[k]["nut_full_threads"] and st[k]["tip_above_hole_bottom_mm"] > 0.5
               for k in ("snug (ear 0.5 above boss)", "fully clamped (ear on boss)"))
st["M3x10_ok"] = bool(screw_ok and abs(EAR_T - 3.0) < 0.01)
ok &= st["M3x10_ok"]
# shipped zips carry exactly these covers
zc = {}
for zn, pre in (("pinrose_v19_print_set.zip", "type_{t}/"), ("pinrose_v19_sample_m40.zip", "sample_m40/")):
    with zipfile.ZipFile(P19 / zn) as z:
        for t in (TYPES if "set" in zn else ["m40"]):
            data = z.read(pre.format(t=t) + f"cover_{t}.stl")
            zc[f"{zn}:{t}"] = hashlib.md5(data).hexdigest() == md5(P19 / f"type_{t}/cover_{t}.stl")
st["zips_match_covers"] = all(zc.values())
ok &= st["zips_match_covers"]
out["strap"] = st
out["ALL_OK_geometry"] = bool(ok)
(R / "cad/out_v19/verify_nut_height.json").write_text(json.dumps(out, indent=1, default=float))
print("ALL_OK_geometry", ok)
print(json.dumps(st, indent=1, default=float))
