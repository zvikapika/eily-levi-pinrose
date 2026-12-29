"""Pinrose unit v21 = v20 + EASIER NUT INSERTION at the 4 strap bosses of every cover (Eily, Dec 29, option 1):
"It's not comfortable to insert the nuts. Very hard." - the 4 bosses sit deep in the narrow cover, the nut slots are low, no room for
fingers. Same nut (M3, AF 5.5, corner to corner 6.35, t 2.4) and the same M3 x 10 screws.

What changes (ONLY at the 4 nut slots of each cover; everything else is the v20 cover file, untouched):
1. nut slot: width 6.2 (v20 6.0), height 3.4 (v20 3.1). The slot TOP stays at z 12.4 -> the nut seats exactly where it did, 2.6 mm of
   boss above it; the extra height goes downward (floor z 9.0, v20 9.3). 6.2 < 6.35 (corner to corner): the nut can turn at most
   17.5 deg and cannot spin (v20: 11.0 deg). The slot still ends 3.375 behind the screw axis (nut captive, centred on the hole).
2. lead-in FUNNEL at the slot mouth, 2.0 mm long: the side walls open from 6.2 to 7.9 at the boss face (any nut rotation enters,
   the walls turn it straight); the roof rises at 45 deg over the last 1.1 mm to z 13.5 -> mouth 7.9 wide x 4.5 high. The floor stays
   flat at z 9.0 (no step for the nut). Prints without supports: side walls vertical, roof 45 deg, slot roof = flat 6.2 bridge as before.
3. a flat LANDING in front of every mouth, top flush with the slot floor (z 9.0), 7.9 wide (= mouth), standing on the front-face floor:
   lay the nut there, push it in with a 2-2.5 mm hex key or a small screwdriver. The slot itself (6.2 x 3.4) is the push channel.
   Lengths: strap 1 mouths (face toward the cup) 10.0 mm (free floor up to the cup region), strap 2 mouths (toward the tip) 9.5 mm
   (stops 2.0 mm before the second motor saddle).
Brackets, motor strap, ring = the v20 files (unchanged).

Run: bash scripts/run_all_v21.sh
"""
import json
import hashlib
import shutil
import numpy as np
import trimesh
from shapely.geometry import box as sbox
import pinrose_v2 as V
import pinrose_v19 as P19
from pinrose_v2 import save

# ============================== v21 PARAMETERS ==============================
TYPES = list(P19.TYPES)
LABEL = P19.LABEL
NUT_AF, NUT_T, NUT_CORNER = P19.NUT_AF, P19.NUT_T, P19.NUT_CORNER     # 5.5, 2.4, 3.175 (corner radius)
SLOT_W = 6.2                 # v20 6.0
SLOT_TOP_Z = P19.SLOT_TOP_Z  # 12.4 unchanged -> 2.6 above the nut
SLOT_H = 3.4                 # v20 3.1
SLOT_BOT_Z = round(SLOT_TOP_Z - SLOT_H, 3)   # 9.0
SLOT_BACK = P19.SLOT_BACK    # 3.375 behind the screw axis (unchanged)
FUN_L = 2.0                  # funnel length (into the boss from its face)
FUN_W = 7.9                  # funnel width at the boss face
FUN_TOP_Z = 13.5             # funnel roof at the boss face -> mouth height 4.5
FUN_ROOF_L = FUN_TOP_Z - SLOT_TOP_Z          # 1.1: the 45 deg roof part
LAND_W = FUN_W               # landing width = mouth width
LAND_L = {-1: 10.0, +1: 9.5}  # landing length per mouth direction (sy): strap 1 -> cup side, strap 2 -> tip side
LAND_BACK = 0.6              # landing starts 0.6 inside the boss face (fills the v20 entry chamfer below z 9.0)
LAND_Z0 = V.FLOOR_T - 0.5    # fused 0.5 into the front-face floor
BOSS_SQ = P19.BOSS_SQ
HOLE_D, HOLE_BOT_Z, SCREW_L, EAR_TOP_Z = P19.HOLE_D, P19.HOLE_BOT_Z, P19.SCREW_L, P19.EAR_TOP_Z
ZONE_HALF_X = BOSS_SQ / 2 + 3.0                 # change zone used by the checks (plan, around each boss + its landing)
# ============================================================================
HERE = V.HERE
REF20 = HERE / "out_v20"
OUT = HERE / "out_v21"
OUT.mkdir(exist_ok=True)
U, D, I, tbox, hull, prism = P19.U, P19.D, P19.I, P19.tbox, P19.hull, P19.prism
assert abs(SLOT_BOT_Z - 9.0) < 1e-9 and SLOT_W < 2 * NUT_CORNER


def bosses():
    return P19.bosses()          # [(name, bx, yb, sy)], sy = slot opening direction along y


def hw(u):
    """funnel half width at u (u = distance outward from the boss face; u = -FUN_L is the funnel start)."""
    return SLOT_W / 2 + (FUN_W - SLOT_W) / 2 * (u + FUN_L) / FUN_L


def _pts(bx, face, sy, u, h, z0, z1):
    y = face + sy * u
    return [(bx + sx * h, y, z) for sx in (-1, 1) for z in (z0, z1)]


def face_y(yb, sy):
    return yb + sy * BOSS_SQ / 2


def land_range(yb, sy):
    """(y0, y1) of the landing (sorted) and its outer end."""
    f = face_y(yb, sy)
    a, b = f - sy * LAND_BACK, f + sy * LAND_L[sy]
    return tuple(sorted((a, b))), b


def landing(bx, yb, sy, rim=None):
    """flat block, top = slot floor; clipped to the inner wall + 0.5 (fuses into the converging side wall, never pokes through)."""
    (y0, y1), _ = land_range(yb, sy)
    b = tbox(bx - LAND_W / 2, bx + LAND_W / 2, y0, y1, LAND_Z0, SLOT_BOT_Z)
    return b if rim is None else I(b, prism(rim.buffer(0.5, 64), LAND_Z0 - 1, SLOT_BOT_Z + 1))


def cuts(bx, yb, sy, rim=None):
    """slot + funnel; with rim: the parts outside the boss face are clipped to the cavity (never notch the side wall)."""
    cs = _cuts(bx, yb, sy)
    if rim is None:
        return cs
    f = face_y(yb, sy)
    keep = prism(rim, SLOT_BOT_Z - 1, 20.0)
    a, b = sorted([f - sy * 50.0, f])          # inside the boss: unchanged (the cut never reaches the wall there)
    inside = tbox(bx - 20, bx + 20, a, b, SLOT_BOT_Z - 1, 20.0)
    return [I(c, U(keep, inside)) for c in cs]


def _cuts(bx, yb, sy):
    f = face_y(yb, sy)
    w = SLOT_W / 2
    ya, yz = sorted([yb - sy * SLOT_BACK, f + sy * 1.0])
    slot = tbox(bx - w, bx + w, ya, yz, SLOT_BOT_Z, SLOT_TOP_Z)
    sides = hull(_pts(bx, f, sy, -FUN_L, hw(-FUN_L), SLOT_BOT_Z, SLOT_TOP_Z) + _pts(bx, f, sy, 1.0, hw(1.0), SLOT_BOT_Z, SLOT_TOP_Z))
    u0 = -FUN_ROOF_L
    roof = hull(_pts(bx, f, sy, u0, hw(u0), SLOT_BOT_Z, SLOT_TOP_Z) + _pts(bx, f, sy, 1.0, hw(1.0), SLOT_BOT_Z, SLOT_TOP_Z + 1.0 - u0))
    return [slot, sides, roof]


def max_turn_deg(w=SLOT_W):
    return 30.0 - np.degrees(np.arccos(w / (2 * NUT_CORNER)))


def numbers():
    tip = EAR_TOP_Z - SCREW_L
    nut_bot = SLOT_TOP_Z - NUT_T
    return dict(screw="M3 x 10 (unchanged)", nut="M3 hex nut AF 5.5, t 2.4 (unchanged)", ear_top_z=EAR_TOP_Z, screw_tip_z=tip,
                nut_seated_z=[nut_bot, SLOT_TOP_Z], tip_past_nut_mm=round(nut_bot - tip, 2), tip_above_hole_bottom_mm=round(tip - HOLE_BOT_Z, 2),
                above_nut_mm=round(P19.BOSS_TOP_Z - SLOT_TOP_Z, 2),
                stack_ear_gap_cap_nut_mm=round(V.STRAP_EAR_T + V.STRAP_CLAMP_GAP + (P19.BOSS_TOP_Z - SLOT_TOP_Z) + NUT_T, 2),
                slot=dict(width=SLOT_W, height=SLOT_H, z=[SLOT_BOT_Z, SLOT_TOP_Z], back_behind_axis=round(SLOT_BACK, 3),
                          v20=dict(width=P19.SLOT_W, height=round(P19.SLOT_H, 2), z=[round(P19.SLOT_BOT_Z, 2), P19.SLOT_TOP_Z], entry_chamfer=P19.ENTRY_CH)),
                nut_max_turn_deg=round(max_turn_deg(), 1), nut_max_turn_deg_v20=round(max_turn_deg(P19.SLOT_W), 1),
                nut_corner_to_corner=round(2 * NUT_CORNER, 3), width_margin_below_corner_to_corner=round(2 * NUT_CORNER - SLOT_W, 3),
                side_play_nut_flats=round((SLOT_W - NUT_AF) / 2, 3), height_play=round(SLOT_H - NUT_T, 2),
                funnel=dict(length=FUN_L, mouth_width=FUN_W, mouth_z=[SLOT_BOT_Z, FUN_TOP_Z], mouth_height=round(FUN_TOP_Z - SLOT_BOT_Z, 2),
                            roof="flat bridge (6.2 .. 7.0) then 45 deg over the last 1.1 mm", side_flare_deg=round(np.degrees(np.arctan((FUN_W - SLOT_W) / 2 / FUN_L)), 1),
                            boss_wall_beside_mouth_mm=round((BOSS_SQ - FUN_W) / 2, 2), boss_above_mouth_mm=round(P19.BOSS_TOP_Z - FUN_TOP_Z, 2)),
                landing=dict(top_z=SLOT_BOT_Z, width=LAND_W, length_strap1_cup_side=LAND_L[-1], length_strap2_tip_side=LAND_L[+1],
                             height_above_front_face_floor=round(SLOT_BOT_Z - V.FLOOR_T, 2)),
                push="the slot itself (6.2 x 3.4) takes a 2 / 2.5 mm hex key or a 2.5-3 mm flat screwdriver up to the screw axis")


def build_cover(tn):
    c20 = trimesh.load(REF20 / f"cover_{tn}.stl")
    rim = P19.inner_outline(c20)
    adds, cs = [], []
    for n, bx, yb, sy in bosses():
        adds.append(landing(bx, yb, sy, rim))
        cs += cuts(bx, yb, sy, rim)
    return c20, D(U(c20, *adds), *cs)


def landing_report(tn, c20):
    rim = P19.inner_outline(c20)
    r = {}
    for n, bx, yb, sy in bosses():
        (y0, y1), yend = land_range(yb, sy)
        pl = sbox(bx - LAND_W / 2, y0, bx + LAND_W / 2, y1)
        r[n] = dict(face_y=face_y(yb, sy), landing_y=[round(y0, 2), round(y1, 2)], landing_end_y=round(yend, 2),
                    landing_to_inner_wall_mm=round(float(rim.exterior.distance(pl)), 2), inside_wall=bool(rim.contains(pl)))
    return r


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


if __name__ == "__main__":
    import time
    t = time.time()
    log = dict(numbers=numbers(), bosses=[dict(name=n, screw_xy=[bx, yb], face_y=face_y(yb, sy),
                                               mouth="-y (toward the cup)" if sy < 0 else "+y (toward the tip)", landing_length=LAND_L[sy])
                                          for n, bx, yb, sy in bosses()], types={})
    for tn in TYPES:
        c20, c21 = build_cover(tn)
        r = save(c21, OUT / f"cover_{tn}.stl")
        add = D(r, c20); rem = D(c20, r)
        log["types"][tn] = dict(label=LABEL[tn], watertight=bool(r.is_watertight), bodies=len(r.split(only_watertight=False)),
                                volume_v20=round(float(c20.volume), 1), volume_v21=round(float(r.volume), 1),
                                added_mm3=round(float(add.volume), 1), removed_mm3=round(float(rem.volume), 1),
                                cover_v20_md5=md5(REF20 / f"cover_{tn}.stl"), landings=landing_report(tn, c20))
        print(tn, {k: v for k, v in log["types"][tn].items() if k != "landings"}, f"{time.time() - t:.0f}s", flush=True)
    # everything else: the v20 files, copied unchanged
    for n in ("motor_strap.stl", "pinruso.stl"):
        shutil.copyfile(REF20 / n, OUT / n)
    for tn in TYPES:
        shutil.copyfile(REF20 / f"pinruswall_{tn}.stl", OUT / f"pinruswall_{tn}.stl")
    log["unchanged_from_v20"] = {n: md5(OUT / n) == md5(REF20 / n) for n in ["motor_strap.stl", "pinruso.stl"] + [f"pinruswall_{tn}.stl" for tn in TYPES]}
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))
    print(json.dumps(log["numbers"], indent=1))
    print(f"done {time.time() - t:.1f}s")
