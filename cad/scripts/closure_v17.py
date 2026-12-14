"""writes out_v17/CLOSURE.md (closure as v16: 2 side clips + 2 arc snaps; + the v17 channel insertion table for all 9 types)
from build_log.json / checks.json"""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v17"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
N = BL["clip_numbers"]; S = CK["clips"]["strength"]; Pm = BL["params"]
A = BL["arc_snaps"]; AN = A["numbers"]; AP = A["params"]
INS = CK["insertion_v17"]
n_units = sum(t["units"] for t in BL["types"].values())
no_qty = [t["label"] for t in BL["types"].values() if not t["units"]]
moved = [(t["label"], sd, v) for t in BL["types"].values() for sd, v in t["arc_snaps"].items() if v["y"] is None or abs(v["y"] - A["y"]) > 1e-9]
lines = [
    "# Pinrose v17 - channel insertion (9 types) + closure (no screws): 2 side clips + 2 arc snaps",
    "",
    "v17 = v16 + two new types, +45 and +50 (9 types: 0, +12, -14, +25, -27, +38, -40, +45, +50), and the channel rule for ALL types:",
    "**the whole 17 x 17 channel end goes at least 5 mm inside the cover** (every point of its straight-cut end face, measured along the",
    f"channel from where that line enters the cover's inner wall). Designed with {BL['v17']['params']['INS_CLR']:g} mm extra for a hand-cut channel: the shortest",
    "corner goes 5.5 mm in; on the centre line the channel goes in max(10, 5 + 8.5 x tan(incidence) + 0.5) mm.",
    "Material: **PETG for every part.** No screws, no metal, no inserts.",
    "",
    "## Channel insertion per type and side ('left/right' = seen from the room)",
    "incidence = angle between the channel and the wall's normal there; notch = opening along the outer surface (incl. 0.5 play each side);",
    "'on the arc' = how much of the notch runs past the end of the straight side onto the round end; clearance = smallest distance from the",
    "channel end to motor / coupler / crank / straps (3D) and to the side-clip and arc-snap zones and the wire gate (plan).",
    "",
    "| type | side | incidence deg | notch mm | on the arc mm | centre line in mm | shortest corner in mm | clearance to the internals mm |",
    "|---|---|---|---|---|---|---|---|",
]
for tn, t in BL["types"].items():
    for sd in ("left", "right"):
        x = INS[tn][sd]
        lines.append(f"| {t['label']} | {sd} | {x['incidence_deg']:.1f} | {x['notch_width_along_outer_surface_mm']:.1f} | {x['notch_runs_onto_arc_mm']:.1f} | "
                     f"{x['centreline_insertion_mm']:.2f} | {x['min_corner_insertion_mm']:.2f} | {x['min_clearance_to_internals_mm']:.1f} |")
lines += [
    "",
    "The channel lies on the wall (z 33-50 from the front face); the motor, coupler and crank are below z 26, so a deeper channel never reaches",
    "them. The bracket relief follows each channel end (v7 style: 20 mm square to the channel = 17 + 2 x (0.5 play + 1.0), 0.5 mm past the end face).",
    "",
    "## How the closure works (as v16)",
    "- Each wall bracket (`pinruswall_<type>.stl`) has 4 spring fingers cut into the edge of its plate:",
    f"  - 2 SIDE CLIPS, one on each straight side: {N['finger_mm']['length']:g} mm long, {N['finger_mm']['width_bending']:g} mm wide, "
    f"{N['finger_mm']['height']:g} mm tall, with a small tooth at the free end.",
    f"  - 2 ARC SNAPS, one on each side of the round end at its widest point (y {A['y']:g}): {AP['FINGER_L']:g} mm long, {AP['FINGER_T']:g} mm wide,",
    f"    3 mm tall (the plate), with a small bump ({AP['BUMP_W']:g} mm long) at the free end.",
]
for lab, sd, v in moved:
    lines.append(f"  - type {lab}, {sd} side: " + ("arc snap DROPPED (no clear place)" if v["y"] is None else
                 f"the arc snap is moved {v['moved_from_v6_place_mm']:g} mm toward the round end (y {v['y']:g}) to stay "
                 f"{min(v['zone_to_relief_mm'], v['zone_to_notch_mm']):.1f} mm clear of that type's wide notch / relief"))
lines += [
    f"- Each cover (`cover_<type>.stl`) has 2 small windows ({Pm['WIN'][0]:g} x {Pm['WIN'][1]:.1f} mm) through its straight side walls,",
    f"  {50 - Pm['WIN_Z'][1]:g} mm from the rim, and 2 small grooves INSIDE the wall of the round end ({AP['GROOVE_DEPTH']:g} mm deep, "
    f"{AP['BUMP_W'] + 1:g} mm long, 1 mm under the rim). The grooves don't go through: 1.0 mm of wall stays.",
    f"- Push the cover onto the bracket: teeth and bumps click in (about {N['push_on_force_unit_N'] + 2 * AN['push_on_force_per_snap_N']:.0f} N in total).",
    f"- The side-clip teeth hold (~{N['hold_per_clip_N']:.0f} N per clip; unit ~{S['unit_weight_N']:.1f} N; safety factor {S['min_safety_factor']:g} with x{S['dynamic_factor']:g});",
    f"  the arc bumps ({AN['ramp_deg_to_pull']:g} deg both ways) only keep the round end quiet and never lock.",
    "",
    "## Taking the cover off",
    f"- Press BOTH side-clip teeth inward through the 2 windows (~{N['release_press_per_tooth_N']:.0f} N each) and lift; the arc snaps let go by themselves.",
    "",
    "## Where the side clips are (per type)",
    "s = mm along the straight side from its middle (+ = toward the tip).",
    "",
    "| type | units | left clip: window centre s, window y, mm to the notch | right clip: window centre s, window y, mm to the notch | arc snaps y (left / right) |",
    "|---|---|---|---|---|",
]
for tn, t in BL["types"].items():
    c = [t["clips"][sd] for sd in ("left", "right")]
    cells = [f"{x['tooth_window_centre_s']:+.1f}, y {x['window_centre_y_cover']:.0f}, {x['window_to_notch_plan_mm']:.1f}" for x in c]
    ay = " / ".join("-" if t["arc_snaps"][sd]["y"] is None else f"{t['arc_snaps'][sd]['y']:g}" for sd in ("left", "right"))
    lines.append(f"| {t['label']} | {t['units'] or 'not set'} | {cells[0]} | {cells[1]} | {ay} |")
lines += [
    "",
    "## Printing (PETG, no supports)",
    "- cover: front face down, rim up (notches open upward, window tops = 8 mm bridges, arc grooves 40 deg tops).",
    "- bracket: wall face down; all 4 fingers stand straight up from the bed; keep the slots behind the fingers clean.",
    f"- Quantities: {n_units} units for the 7 v16 types (unchanged); " + (f"types {', '.join(no_qty)}: quantity not set yet." if no_qty else ""),
    "- One unit = 1 cover + 1 bracket of the same type + 2 motor straps (print the strap file twice) + 1 ring.",
    "- The 2 wall screws of each bracket (into the gallery wall) are unchanged.",
]
(O / "CLOSURE.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
