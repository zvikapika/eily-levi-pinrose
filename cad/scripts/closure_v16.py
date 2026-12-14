"""writes out_v16/CLOSURE.md (how the cover clips on / comes off: 2 side clips + 2 arc snaps, numbers, clip place per type)
from build_log.json / checks.json"""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v16"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
N = BL["clip_numbers"]; S = CK["clips"]["strength"]; Pm = BL["params"]
A = BL["arc_snaps"]; AN = A["numbers"]; AP = A["params"]
n_units = sum(t["units"] for t in BL["types"].values())
lines = [
    "# Pinrose v16 - closure (no screws): 2 side clips + 2 arc snaps",
    "",
    "Material: **PETG for every part.** No screws, no metal, no inserts. v16 = v15 (2 side clips) + the small inner snaps at the round end",
    "(the arc) from v6 are back, on both sides.",
    "",
    "## How it works",
    "- Each wall bracket (`pinruswall_<type>.stl`) has 4 spring fingers cut into the edge of its plate:",
    f"  - 2 SIDE CLIPS, one on each straight side: {N['finger_mm']['length']:g} mm long, {N['finger_mm']['width_bending']:g} mm wide, "
    f"{N['finger_mm']['height']:g} mm tall, with a small tooth at the free end.",
    f"  - 2 ARC SNAPS, one on each side of the round end at its widest point (y {A['y']:g}): {AP['FINGER_L']:g} mm long, {AP['FINGER_T']:g} mm wide,",
    f"    3 mm tall (the plate), with a small bump ({AP['BUMP_W']:g} mm long) at the free end.",
    f"- Each cover (`cover_<type>.stl`) has 2 small windows ({Pm['WIN'][0]:g} x {Pm['WIN'][1]:.1f} mm) through its straight side walls,",
    f"  {50 - Pm['WIN_Z'][1]:g} mm from the rim, and 2 small grooves INSIDE the wall of the round end ({AP['GROOVE_DEPTH']:g} mm deep, "
    f"{AP['BUMP_W'] + 1:g} mm long, 1 mm under the rim).",
    "  The grooves don't go through: 1.0 mm of wall stays, and nothing changes on the outside.",
    f"- Push the cover onto the bracket: the teeth and the bumps slide over the inside of the cover wall and click in "
    f"(about {N['push_on_force_unit_N'] + 2 * AN['push_on_force_per_snap_N']:.0f} N in total).",
    f"  The side-clip tooth sits {N['engagement_mm']:g} mm deep in its window; the arc bump sits {AN['engagement_past_inner_wall_mm']:g} mm deep in its groove "
    "(the v6 value).",
    "- The side-clip teeth have a square (90 deg) holding face: they carry the unit at any orientation "
    f"(~{N['hold_per_clip_N']:.0f} N per clip; the unit weighs ~{S['unit_weight_N']:.1f} N; safety factor {S['min_safety_factor']:g} with x{S['dynamic_factor']:g}).",
    f"- The arc bumps are ramped both ways ({AN['ramp_deg_to_pull']:g} deg). They pull the round end in against the wall and keep it from",
    "  rattling, but they never lock: they can always be pulled out of the groove.",
    "",
    "## Taking the cover off (same as v15)",
    f"- Press BOTH side-clip teeth inward through the 2 windows at the same time (fingernails, or two pins / pen tips, ~{N['release_press_per_tooth_N']:.0f} N each)",
    f"  and lift the cover. The 2 arc snaps let go by themselves (~{AN['pull_off_force_per_snap_N']:g} N each, so ~{2 * AN['pull_off_force_per_snap_N']:.0f} N "
    "extra lift).",
    f"- Each side-clip finger can only move {N['release_travel_to_stop_mm']:g} mm, then it hits a printed stop. Each arc finger can only move",
    f"  {AP['FINGER_GAP']:g} mm at its end (its slot), so neither can be bent too far.",
    "",
    "## Numbers (PETG, E = 2000 MPa)",
    f"- side clip: strain {N['strain_at_engagement_pct']:g} % clicking on, {N['strain_at_stop_pct']:g} % at the stop (limit 1.5 %); spring {N['spring_rate_N_per_mm']:g} N/mm; "
    f"push-on {N['push_on_force_per_clip_N']:g} N; hold ~{N['hold_per_clip_N']:.0f} N",
    f"- arc snap: strain {AN['strain_at_engagement_pct']:g} % clicking on, {AN['strain_at_slot_stop_pct']:g} % at the slot stop; spring {AN['spring_rate_N_per_mm']:g} N/mm; "
    f"push-on and pull-off ~{AN['push_on_force_per_snap_N']:g} N each",
    f"- play: {Pm['PLAY_Z']:g} mm between each tooth and its window top, and {AP['SNAP_PLAY']:g} mm between each bump and its groove top",
    "",
    "## Where the side clips are (per type; the arc snaps are in the same place on every type)",
    "s = mm along the straight side from its middle (+ = toward the tip); 'left/right' = seen from the room.",
    "",
    "| type | units | left clip: window centre s, window y, mm to the notch | right clip: window centre s, window y, mm to the notch | arc snap to nearest side clip, mm |",
    "|---|---|---|---|---|",
]
for tn, t in BL["types"].items():
    c = [t["clips"][sd] for sd in ("left", "right")]
    cells = [f"{x['tooth_window_centre_s']:+.1f}, y {x['window_centre_y_cover']:.0f}, {x['window_to_notch_plan_mm']:.1f}" for x in c]
    sn = min(v["zone_to_nearest_side_clip_zone_mm"] for v in t["arc_snaps"].values())
    lines.append(f"| {t['label']} | {t['units']} | {cells[0]} | {cells[1]} | {sn:.1f} |")
lines += [
    "",
    "## Printing (PETG)",
    "- cover: front face down, rim up. The windows print with a flat 8 mm bridge over them; the arc grooves have a 40 deg top, so no ledge. No supports.",
    "- bracket: wall face down. All 4 fingers stand straight up from the bed; the side-clip tooth's holding face is a ~1 mm ledge (plus a 45 deg chamfer),",
    "  the arc bumps are 32 deg ramps. No supports. Keep the slots behind the fingers clean (no stringing) so the fingers move freely.",
    f"- Totals for the full set: {n_units} covers + {n_units} brackets (7 types), {2 * n_units} motor straps, {n_units} rings. No closure screws.",
    "- One unit = 1 cover + 1 bracket of the same type + 2 motor straps (print the strap file twice) + 1 ring.",
    "- The 2 wall screws of each bracket (into the gallery wall) are unchanged.",
]
(O / "CLOSURE.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
