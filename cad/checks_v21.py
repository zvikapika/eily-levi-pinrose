"""Checks for Pinrose v21 (easier nut insertion). Writes out_v21/checks.json; ALL_OK must be true.
 1. covers: printable STL; changed ONLY at the 4 nut slots / funnels / landings (surface deviation outside those zones < 0.005 both
    ways, no volume added / removed outside them, same bounds); landings inside the outer skin (>= 1.0 of wall outside them).
 2. no new clash: cover x motor / straps / ring / coupler + crank sweeps / bracket (assembled) / channel stubs <= v20; new material
    >= 1.0 from every internal part.
 3. nut + screw (meshes): seated nut free; nut lying on the slot floor free; nut slid from the landing to the screw axis free all the
    way (per mouth, every type); max free turn in the slot (<= 25 deg) and spinning (30 deg) blocked; a nut turned 30 deg fits the mouth;
    2.5 mm hex key from the landing end to the screw axis free; M3 screw through the boss free; M3 x 10 stack.
 4. printing without supports (front face down, z up): in the change zones every face hanging over air steeper than 45 deg is a flat
    bridge (slot / funnel roof at z 12.4, span <= 7.0) - nothing else.
 5. brackets / motor strap / ring = the v20 files (md5); full v18 suite on the v21 parts (checks_suite.json) ALL_OK.
"""
import json, sys, time, hashlib
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, box as sbox
from shapely import affinity
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v21 as P21
import pinrose_v2 as V
T0 = time.time()
OUT = P21.OUT; O20 = P21.REF20; A = O20 / "asm"
ld = lambda p: trimesh.load(p)
R = {}; ok = True; fails = []
TY = P21.TYPES
TY = [t for t in TY if t in (sys.argv[1].split(",") if len(sys.argv) > 1 else TY)]


def need(c, what):
    global ok
    if not c:
        fails.append(what)
    ok &= bool(c)


def vol(m):
    return 0.0 if (m is None or m.is_empty or len(m.faces) == 0) else float(abs(m.volume))


def ivol(a, b):
    return vol(trimesh.boolean.intersection([a, b], engine="manifold"))


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def hexagon(rot_deg=0.0):
    """M3 nut plan, corners along +-y (flats parallel to the slot walls) at rot 0."""
    a = np.radians(90 + rot_deg + np.arange(6) * 60)
    return Polygon(np.c_[P21.NUT_CORNER * np.cos(a), P21.NUT_CORNER * np.sin(a)])


def nut(x, y, z0, rot=0.0):
    return P21.prism(affinity.translate(hexagon(rot), x, y), z0, z0 + P21.NUT_T)


L = {n: ld(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(motor=motor, strap=L["strap"], strap2=L["strap2"], ring=L["ring"], coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])
BOS = P21.bosses()
ZONE = trimesh.boolean.union([m.copy() for n, bx, yb, sy in BOS for m in [P21.landing(bx, yb, sy)] + P21.cuts(bx, yb, sy)], engine="manifold")
ZONE_B = trimesh.boolean.union([trimesh.creation.box(extents=np.ptp(m.bounds, axis=0) + 1.0, transform=trimesh.transformations.translation_matrix(m.bounds.mean(0)))
                                for n, bx, yb, sy in BOS for m in [P21.landing(bx, yb, sy)] + P21.cuts(bx, yb, sy)], engine="manifold")   # zone + 0.5
EPS = 0.02

R["covers"] = {}
for tn in TY:
    f = OUT / f"cover_{tn}.stl"; c = ld(f); c20 = ld(O20 / f"cover_{tn}.stl")
    e = {}
    nb = len(c.split(only_watertight=False))
    nm = int((np.bincount(c.edges_unique_inverse, minlength=len(c.edges_unique)) > 2).sum())
    e["stl"] = dict(watertight=bool(c.is_watertight), bodies=nb, non_manifold_edges=nm, binary=f.read_bytes()[:5] != b"solid",
                    volume=round(float(c.volume), 1), volume_v20=round(float(c20.volume), 1), MB=round(f.stat().st_size / 1e6, 2))
    need(c.is_watertight and nb == 1 and nm == 0 and e["stl"]["binary"], f"{tn} cover stl")
    # 1. only the slot zones changed. Decisive: sampled surface deviation outside the zones (both ways). The boolean diff outside the
    #    zones is float32 re-triangulation noise on coincident faces (m27: 0.08 mm3 over 13.8 mm2 = 0.01 mm thick, deviation 0.0),
    #    so its volume limit is 0.2 mm3 (as the v20 window checks: 0.1).
    add = trimesh.boolean.difference([c, c20], engine="manifold"); rem = trimesh.boolean.difference([c20, c], engine="manifold")

    def dev(a, b):
        pts, _ = trimesh.sample.sample_surface_even(a, 80000, seed=3)
        pts = pts[~ZONE_B.contains(pts)]
        return round(float(ProximityQuery(b).on_surface(pts)[1].max()), 5)
    ch = dict(added_mm3=round(vol(add), 2), removed_mm3=round(vol(rem), 2),
              added_outside_zones_mm3=round(vol(trimesh.boolean.difference([add, ZONE_B], engine="manifold")), 4),
              removed_outside_zones_mm3=round(vol(trimesh.boolean.difference([rem, ZONE_B], engine="manifold")), 4),
              max_surface_deviation_outside_zones_mm=max(dev(c, c20), dev(c20, c)), bounds_equal_v20=bool(np.allclose(c.bounds, c20.bounds, atol=1e-3)))
    e["change_vs_v20"] = ch
    need(ch["added_outside_zones_mm3"] < 0.2 and ch["removed_outside_zones_mm3"] < 0.2 and ch["max_surface_deviation_outside_zones_mm"] < 0.005
         and ch["bounds_equal_v20"], f"{tn} cover changed only at the nut slots / funnels / landings")
    # landings inside the outer skin
    lnd = {}
    rim = P21.P19.inner_outline(c20)
    for z in (4.0, 6.5, 8.9):
        s = c20.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        p2, _ = s.to_2D(to_2D=np.eye(4))
        outer = Polygon(max(p2.polygons_full, key=lambda p: p.area).exterior)
        for n, bx, yb, sy in BOS:
            (y0, y1), _ = P21.land_range(yb, sy)
            pl = sbox(bx - P21.LAND_W / 2, y0, bx + P21.LAND_W / 2, y1).intersection(rim.buffer(0.5, 64))
            d = round(float(outer.exterior.distance(pl)), 2) if outer.contains(pl) else -1.0
            lnd[n] = min(lnd.get(n, 99.0), d)
    e["landing_to_outer_skin_min_mm"] = lnd
    need(min(lnd.values()) >= 1.0, f"{tn} landings stay inside the cover (>= 1.0 of wall outside them)")
    # 2. clashes
    e["clash_mm3"] = {}
    for k, m in OTH.items():
        a21, a20 = ivol(c, m), ivol(c20, m)
        e["clash_mm3"][k] = [round(a21, 4), round(a20, 4)]
        need(a21 <= a20 + 0.01, f"{tn} cover x {k}: no new clash")
    bk = ld(A / f"bracket_{tn}.stl")
    a21, a20 = ivol(c, bk), ivol(c20, bk)
    e["clash_mm3"]["bracket_assembled"] = [round(a21, 4), round(a20, 4)]
    need(a21 <= a20 + 0.01, f"{tn} cover x bracket: no new clash")
    for sd in ("left", "right"):
        chn = ld(A / f"channel_{tn}_{sd}.stl")
        a21, a20 = ivol(c, chn), ivol(c20, chn)
        e["clash_mm3"][f"channel_stub_{sd}"] = [round(a21, 4), round(a20, 4)]
        need(a21 <= a20 + 0.01, f"{tn} cover x channel {sd}: no new clash")
    if vol(add) > 0:
        rim_ = P21.P19.inner_outline(c20)                     # the new material = the 4 landings (the cuts only remove)
        newm = trimesh.util.concatenate([P21.landing(bx, yb, sy, rim_) for n, bx, yb, sy in BOS])
        pts, _ = trimesh.sample.sample_surface_even(newm, 20000, seed=4)
        e["new_material_gap_mm"] = {k: round(float(ProximityQuery(m).on_surface(pts)[1].min()), 3) for k, m in OTH.items()}
        e["new_material_gap_mm"]["bracket_assembled"] = round(float(ProximityQuery(bk).on_surface(pts)[1].min()), 3)
        e["new_material_nearest_xyz"] = {k: np.round(pts[int(np.argmin(ProximityQuery(m).on_surface(pts)[1]))], 2).tolist()
                                         for k, m in dict(OTH, bracket_assembled=bk).items()}
        need(min(e["new_material_gap_mm"].values()) >= 1.0, f"{tn} new material >= 1.0 from motor / straps / sweeps / bracket")
    # 3. nut + screw
    e["nut"] = {}
    for n, bx, yb, sy in BOS:
        x = {}
        x["seated_x_cover_mm3"] = round(ivol(nut(bx, yb, P21.SLOT_TOP_Z - P21.NUT_T - EPS), c), 4)
        x["on_slot_floor_x_cover_mm3"] = round(ivol(nut(bx, yb, P21.SLOT_BOT_Z + EPS), c), 4)
        f_ = P21.face_y(yb, sy); _, yend = P21.land_range(yb, sy)
        start = yend - sy * (P21.NUT_CORNER + 0.3)                       # nut laid on the landing, 0.3 from its end
        while ivol(nut(bx, start, P21.SLOT_BOT_Z + EPS), c) > 1e-3 and sy * (start - f_) > P21.NUT_CORNER:
            start -= sy * 0.25                                           # converging wall: furthest place where the nut lies free
        x["nut_laid_free_centre_from_face_mm"] = round(sy * (start - f_), 2)
        x["usable_landing_length_mm"] = round(sy * (start - f_) + P21.NUT_CORNER, 2)
        need(sy * (start - f_) >= P21.NUT_CORNER + 0.3, f"{tn} {n} nut lies flat on the landing, fully outside the mouth")
        path = np.arange(0.0, abs(start - yb) + 1e-6, 0.25)
        worst = max(ivol(nut(bx, start - sy * s, P21.SLOT_BOT_Z + EPS), c) for s in path)
        x["slide_landing_to_axis_max_overlap_mm3"] = round(worst, 4)
        x["slide_length_mm"] = round(abs(start - yb), 2)
        # the funnel takes a nut turned 30 deg (flat forward, 6.35 wide) at its mouth, 0.3 outside the face (not yet turned by the walls)
        x["nut_turned_30_at_mouth_x_cover_mm3"] = round(ivol(nut(bx, f_ + sy * (P21.NUT_CORNER + 0.3), P21.SLOT_BOT_Z + EPS, 30.0), c), 4)
        free = [a for a in np.arange(0.0, 30.01, 0.5) if ivol(nut(bx, yb, P21.SLOT_TOP_Z - P21.NUT_T - EPS, a), c) < 1e-3]
        x["max_free_turn_deg_seated"] = float(max(free))
        x["spin_30deg_x_cover_mm3"] = round(ivol(nut(bx, yb, P21.SLOT_TOP_Z - P21.NUT_T - EPS, 30.0), c), 4)
        key = trimesh.creation.cylinder(radius=2.5 / np.sqrt(3), height=abs(yend - yb), sections=6)   # 2.5 hex key (corner r 1.44)
        key.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        key.apply_translation([bx, (yend + yb) / 2, P21.SLOT_BOT_Z + EPS + 1.45])
        x["hex_key_2p5_landing_end_to_axis_x_cover_mm3"] = round(ivol(key, c), 4)
        scr = trimesh.creation.cylinder(radius=1.5, height=P21.SCREW_L, sections=48)
        scr.apply_translation([bx, yb, P21.EAR_TOP_Z - P21.SCREW_L / 2])
        x["m3_screw_x_cover_mm3"] = round(ivol(scr, c), 4)
        need(x["seated_x_cover_mm3"] < 1e-3 and x["on_slot_floor_x_cover_mm3"] < 1e-3, f"{tn} {n} nut fits the slot")
        need(x["slide_landing_to_axis_max_overlap_mm3"] < 1e-3, f"{tn} {n} nut slides from the landing to the screw axis")
        need(x["nut_turned_30_at_mouth_x_cover_mm3"] < 1e-3, f"{tn} {n} funnel takes a turned nut")
        need(x["max_free_turn_deg_seated"] <= 25.0 and x["spin_30deg_x_cover_mm3"] > 0.01, f"{tn} {n} nut captive (turn <= 25 deg, cannot spin)")
        need(x["hex_key_2p5_landing_end_to_axis_x_cover_mm3"] < 1e-3 and x["m3_screw_x_cover_mm3"] < 1e-3, f"{tn} {n} hex key + screw paths")
        e["nut"][n] = x
    # 4. printing (front face down, z up): faces over air steeper than 45 deg in the change zones
    fc = c.triangles_center; nz = c.face_normals[:, 2]
    inz = ZONE_B.contains(fc)
    steep = inz & (nz < -np.cos(np.radians(45)) - 0.01)
    flat = steep & (nz < -0.9999)
    bz = sorted(set(np.round(fc[flat, 2], 2).tolist()))
    span = 0.0
    if flat.any():
        for n, bx, yb, sy in BOS:
            sel = flat & (np.abs(fc[:, 0] - bx) < 8) & (np.abs(fc[:, 1] - yb) < 12)
            if sel.any():
                v = c.vertices[c.faces[sel]].reshape(-1, 3)
                span = max(span, float(np.ptp(v[:, 0])))
    e["print"] = dict(steep_down_faces_mm2=round(float(c.area_faces[steep].sum()), 2), flat_bridges_mm2=round(float(c.area_faces[flat].sum()), 2),
                      bridge_z=bz, bridge_max_span_x_mm=round(span, 2), non_bridge_steep_mm2=round(float(c.area_faces[steep & ~flat].sum()), 3))
    need(e["print"]["non_bridge_steep_mm2"] < 0.01 and bz == [P21.SLOT_TOP_Z] and span <= 7.0 + 1e-6, f"{tn} change zones print without supports (only flat bridges at z 12.4, span <= 7.0)")
    R["covers"][tn] = e
    print("cover", tn, json.dumps(dict(ch=ch, lnd=lnd, gap=e.get("new_material_gap_mm"), near=e.get("new_material_nearest_xyz"), pr=e["print"],
                                       nut={k: (v["max_free_turn_deg_seated"], v["spin_30deg_x_cover_mm3"], v["usable_landing_length_mm"], v["slide_landing_to_axis_max_overlap_mm3"]) for k, v in e["nut"].items()})),
          f"{time.time() - T0:.0f}s", flush=True)

# numbers
N = P21.numbers()
R["numbers"] = N
need(N["slot"]["z"][1] == 12.4 and N["above_nut_mm"] == 2.6, "nut seat z 12.4, 2.6 above the nut (unchanged)")
need(N["width_margin_below_corner_to_corner"] >= 0.1 and N["nut_max_turn_deg"] <= 25.0, "slot clearly < 6.35, max turn <= 25 deg")
need(N["stack_ear_gap_cap_nut_mm"] <= P21.SCREW_L and N["tip_past_nut_mm"] >= 1.0 and N["tip_above_hole_bottom_mm"] >= 1.0, "M3 x 10 stack")
need(abs(N["funnel"]["mouth_height"] - 4.5) < 0.01 and 7.5 <= N["funnel"]["mouth_width"] <= 8.0, "funnel mouth ~7.9 x 4.5")
# unchanged parts
BL = json.loads((OUT / "build_log.json").read_text())
R["unchanged_from_v20"] = BL["unchanged_from_v20"]
need(all(BL["unchanged_from_v20"].values()), "brackets / strap / ring = v20 files")
sj = OUT / "checks_suite.json"
if sj.exists():
    S = json.loads(sj.read_text())
    R["v18_suite_on_v21"] = dict(ALL_OK=S["ALL_OK"], fails=S["fails"], file=str(sj.relative_to(V.HERE)))
    need(S["ALL_OK"], "full v18 bracket/closure suite on the v21 parts")
else:
    need(False, "v18 suite on v21 not run")
R["types_checked"] = TY
R["fails"] = fails
R["ALL_OK"] = bool(ok) and TY == P21.TYPES
(OUT / ("checks.json" if TY == P21.TYPES else "checks_partial.json")).write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=R["ALL_OK"]), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
