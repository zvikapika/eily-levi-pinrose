"""Pinrose unit v19 = v17 covers + v18 brackets, with NEW STRAP BOSSES on every cover (Eily, Dec 22):
"When the strap screws are taken out, the top part of the bosses tears off. 1) Widen the nut entry slightly (the nut sometimes gets
stuck). 2) Instead of a round profile make it a SQUARE profile - more material at the edges for the layers to grip."
Correction (same day): "No need for more material ABOVE the nut - only on the SIDES. I only have screws 1 cm long."

What changes (ONLY at the 4 strap bosses of each cover; everything else is the shipped v17 cover, byte-for-byte geometry):
- boss profile: SQUARE 12 x 12 (was round Ø10) centred on the same screw axis (x = axis +-16, y = 66 / 81), top at z 15 as before.
  Its inner side follows the motor with 0.3 clearance (a square centred on the screw would hit the motor at x = axis +-11).
  Root: 2 mm x 45 deg flare into the front-face floor (16 x 16 at the floor), clipped to the inner wall (fuses 0.5 into it).
- nut slot: width 6.0 (was 5.9), height 3.1 (was 2.8, +0.3), 0.5 x 45 deg entry chamfer on all 4 mouth edges.
  The slot TOP stays at z 12.4 -> the nut seats exactly where it did in v6..v17, 2.6 mm of boss above it (unchanged, per Eily);
  the extra 0.3 goes downward (floor 9.3). Slot still ends at the screw (corner 3.175 + 0.2 behind the axis) -> nut captive,
  6.0 < 6.35 (corner to corner) -> the nut can turn at most ~11 deg and cannot spin.
- screw: M3 x 10 stays (ear 3 + clamp gap 0.5 + boss above nut 2.6 + nut 2.4 = 8.5 <= 10: the tip passes the nut by 1.5,
  1.5 above the hole bottom at z 7.0).
- roof of the slot: a flat 6.0 mm bridge (needed: the nut bears on it; a 45 deg roof over 6 mm needs 3 mm of height and only 2.6 are
  above the nut). Cover still prints front face down with no supports.
Common parts unchanged: motor strap (v6 geometry) and ring (pinruso) are the same files for all 9 types. Brackets = v18 files.

Run: bash scripts/run_all_v19.sh
"""
import json
import hashlib
import shutil
import numpy as np
import trimesh
from shapely.geometry import Polygon
import pinrose_v2 as V
from pinrose_v2 import save

# ============================== v19 PARAMETERS ==============================
TYPES = ["t0", "p12", "m14", "p25", "m27", "p38", "m40", "p45", "p50"]
LABEL = {"t0": "0", "p12": "+12", "m14": "-14", "p25": "+25", "m27": "-27", "p38": "+38", "m40": "-40", "p45": "+45", "p50": "+50"}
BOSS_X = V.BOSS_X            # 16: screw axis offset (unchanged -> same strap)
STRAP_YS = ((V.Y_FACE + V.STRAP_Y, -1), (81.0, +1))   # (screw y, slot opening direction) strap 1 toward the cup, strap 2 toward the tip
BOSS_SQ = 12.0               # square boss side (was Ø10 round)
ROOT_CH = 2.0                # 45 deg root flare into the floor
MOTOR_CLR = 0.3              # boss inner face <-> motor (r 11)
BOSS_TOP_Z = V.MOTOR_AXIS_Z  # 15.0, unchanged
NUT_AF, NUT_T, NUT_CORNER = 5.5, 2.4, 5.5 / np.sqrt(3)   # M3 nut; corner radius 3.175
SLOT_W = 6.0                 # was 5.9
SLOT_TOP_Z = 12.4            # unchanged (v6 NUT_TOP_Z) -> 2.6 above the nut, as v17
SLOT_H = NUT_T + 2 * 0.2 + 0.3   # 3.1 (was 2.8)
SLOT_BOT_Z = SLOT_TOP_Z - SLOT_H  # 9.3
SLOT_BACK = NUT_CORNER + 0.2     # slot end behind the screw axis (as v6)
ENTRY_CH = 0.5
HOLE_D = 3.3
HOLE_BOT_Z = 7.0
SCREW_L = 10.0
EAR_TOP_Z = V.MOTOR_AXIS_Z + V.STRAP_CLAMP_GAP + V.STRAP_EAR_T     # 18.5
WALL_FUSE = 2.5              # side wall closer than this to the boss's outer face -> the gap is filled (no thin slit)
ZONE_HALF = BOSS_SQ / 2 + ROOT_CH + 1.6   # change zone (plan half size) used by the checks
# ============================================================================
HERE = V.HERE
REF17 = HERE / "out_v17"
OUT = HERE / "out_v19"
OUT.mkdir(exist_ok=True)
U = lambda *m: trimesh.boolean.union(list(m), engine="manifold")
D = lambda a, *m: trimesh.boolean.difference([a, *m], engine="manifold")
I = lambda a, b: trimesh.boolean.intersection([a, b], engine="manifold")


def tbox(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0])
    b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    return b


def hull(pts):
    return trimesh.convex.convex_hull(np.asarray(pts, float))


def rect_pts(xc, yc, hx, hy, z):
    return [(xc - hx, yc - hy, z), (xc + hx, yc - hy, z), (xc + hx, yc + hy, z), (xc - hx, yc + hy, z)]


def inner_outline(cover):
    s = cover.section(plane_origin=[0, 0, 25.0], plane_normal=[0, 0, 1])
    p2, _ = s.to_2D(to_2D=np.eye(4))
    big = max(p2.polygons_full, key=lambda p: p.area)
    return max((Polygon(h) for h in big.interiors), key=lambda p: p.area)


def prism(poly, z0, z1):
    m = trimesh.creation.extrude_polygon(poly, z1 - z0)
    m.apply_translation([0, 0, z0])
    return m


def motor_clear():
    c = trimesh.creation.cylinder(radius=V.MOTOR_D / 2 + MOTOR_CLR, height=300, sections=360)
    c.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
    c.apply_translation([V.AXIS_X, 60, V.MOTOR_AXIS_Z])
    return c


def bosses():
    """[(name, bx, yb, sy)] for the 4 strap bosses."""
    return [(f"boss{sx:+d}@{yb:g}", V.AXIS_X + sx * BOSS_X, yb, sy) for yb, sy in STRAP_YS for sx in (-1, 1)]


def boss_plan(bx, yb, rim):
    """square; if the side wall comes within WALL_FUSE of its outer face, the crevice is filled (boss fused to the wall:
    no thin slit between boss and wall)."""
    from shapely.geometry import box as sbox
    h = BOSS_SQ / 2
    sq = sbox(bx - h, yb - h, bx + h, yb + h)
    sx = 1 if bx > V.AXIS_X else -1
    x0, x1 = sorted([bx + sx * h, bx + sx * (h + WALL_FUSE)])
    band = rim.buffer(0.5, 64).difference(rim.buffer(-0.05, 64)).intersection(sbox(x0, yb - h, x1, yb + h))
    if band.is_empty or band.area < 1e-3:
        return sq, False
    g = sq.union(band).convex_hull.intersection(rim.buffer(0.5, 64)).simplify(0.002)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda p: p.area)
    return Polygon(g.exterior), True


def boss_solid(bx, yb, rim):
    h = BOSS_SQ / 2
    plan, _fused = boss_plan(bx, yb, rim)
    core = prism(plan, V.FLOOR_T - 0.5, BOSS_TOP_Z)
    z0 = V.FLOOR_T - 0.5
    flare = hull(rect_pts(bx, yb, h + ROOT_CH + 0.5, h + ROOT_CH + 0.5, z0) + rect_pts(bx, yb, h, h, V.FLOOR_T + ROOT_CH))
    b = U(core, flare)
    b = I(b, prism(rim.buffer(0.5, 64), z0, BOSS_TOP_Z))
    return D(b, motor_clear())


def boss_cuts(bx, yb, sy):
    w = SLOT_W / 2
    face = yb + sy * BOSS_SQ / 2
    ya, yz = sorted([yb - sy * SLOT_BACK, face + sy * 1.0])
    slot = tbox(bx - w, bx + w, ya, yz, SLOT_BOT_Z, SLOT_TOP_Z)
    c = ENTRY_CH
    inner = [(bx + sxx * w, face - sy * c, z) for sxx in (-1, 1) for z in (SLOT_BOT_Z, SLOT_TOP_Z)]
    outer = [(bx + sxx * (w + 2 * c), face + sy * c, z) for sxx in (-1, 1) for z in (SLOT_BOT_Z - 2 * c, SLOT_TOP_Z + 2 * c)]
    cham = hull(inner + outer)
    hole = trimesh.creation.cylinder(radius=HOLE_D / 2, height=BOSS_TOP_Z + 1 - HOLE_BOT_Z, sections=96)
    hole.apply_translation([bx, yb, (HOLE_BOT_Z + BOSS_TOP_Z + 1) / 2])
    return [slot, cham, hole]


def numbers():
    tip = EAR_TOP_Z - SCREW_L
    nut_bot = SLOT_TOP_Z - NUT_T
    rot = 30 - np.degrees(np.arccos(SLOT_W / (2 * NUT_CORNER)))
    return dict(screw="M3 x 10 (unchanged)", ear_top_z=EAR_TOP_Z, screw_tip_z=tip, nut_seated_z=[nut_bot, SLOT_TOP_Z],
                tip_past_nut_mm=round(nut_bot - tip, 2), tip_above_hole_bottom_mm=round(tip - HOLE_BOT_Z, 2),
                stack_ear_gap_cap_nut_mm=round(V.STRAP_EAR_T + V.STRAP_CLAMP_GAP + (BOSS_TOP_Z - SLOT_TOP_Z) + NUT_T, 2),
                tip_past_nut_ear_clamped_mm=round(nut_bot - (tip - V.STRAP_CLAMP_GAP), 2),
                above_nut_mm=round(BOSS_TOP_Z - SLOT_TOP_Z, 2), slot=dict(width=SLOT_W, height=round(SLOT_H, 2), z=[round(SLOT_BOT_Z, 2), SLOT_TOP_Z],
                back_behind_axis=round(SLOT_BACK, 3), entry_chamfer=ENTRY_CH, v17=dict(width=5.9, height=2.8, z=[9.6, 12.4])),
                nut_max_turn_deg=round(rot, 1), nut_corner_to_corner=round(2 * NUT_CORNER, 3),
                boss=dict(square=BOSS_SQ, root_flare=ROOT_CH, motor_clearance=MOTOR_CLR, top_z=BOSS_TOP_Z, v17="round D10"),
                roof="flat bridge 6.0 mm (nut bearing face); entry chamfers 45 deg")


def build_cover(tn):
    c17 = trimesh.load(REF17 / f"cover_{tn}.stl")
    rim = inner_outline(c17)
    adds, cuts, fused = [], [], {}
    for n, bx, yb, sy in bosses():
        adds.append(boss_solid(bx, yb, rim))
        fused[n] = boss_plan(bx, yb, rim)[1]
        cuts += boss_cuts(bx, yb, sy)
    c19 = D(U(c17, *adds), *cuts)
    return c17, c19, rim, fused


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


if __name__ == "__main__":
    import time
    t = time.time()
    log = dict(numbers=numbers(), bosses=[dict(name=n, screw_xy=[bx, yb], slot_opens="-y (toward the cup)" if sy < 0 else "+y (toward the tip)")
                                         for n, bx, yb, sy in bosses()], types={})
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for tn in TYPES:
        c17, c19, rim, fused = build_cover(tn)
        r = save(c19, OUT / f"cover_{tn}.stl")
        add = D(r, c17); rem = D(c17, r)
        log["types"][tn] = dict(label=LABEL[tn], watertight=bool(r.is_watertight), bodies=len(r.split(only_watertight=False)),
                                volume_v17=round(float(c17.volume), 1), volume_v19=round(float(r.volume), 1),
                                added_mm3=round(float(add.volume), 1), removed_mm3=round(float(rem.volume), 1), boss_fused_to_wall=fused)
        print(tn, log["types"][tn], f"{time.time() - t:.0f}s", flush=True)
    # common parts and brackets: the existing files, copied unchanged
    shutil.copyfile(REF17 / "motor_strap_v17.stl", OUT / "motor_strap.stl")
    shutil.copyfile(V.REF / "pinruso.stl", OUT / "pinruso.stl")
    for tn in TYPES:
        shutil.copyfile(HERE / "out_v18" / f"pinruswall_{tn}.stl", OUT / f"pinruswall_{tn}.stl")
    log["common"] = dict(motor_strap=md5(OUT / "motor_strap.stl"), motor_strap_v17=md5(REF17 / "motor_strap_v17.stl"),
                         motor_strap_v18_flat=md5(HERE / "out_v18/asm/motor_strap_flat.stl"), pinruso=md5(OUT / "pinruso.stl"),
                         pinruso_3d=md5(V.REF / "pinruso.stl"))
    log["brackets"] = {tn: md5(OUT / f"pinruswall_{tn}.stl") for tn in TYPES}
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))
    print(json.dumps(log["numbers"], indent=1))
    print(f"done {time.time() - t:.1f}s")
