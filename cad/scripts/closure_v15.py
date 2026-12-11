"""writes out_v15/CLOSURE.md (how the cover clips on / comes off, clip numbers, clip place per type) from build_log.json / checks.json"""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v15"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
N = BL["clip_numbers"]; S = CK["clips"]["strength"]; Pm = BL["params"]
n_units = sum(t["units"] for t in BL["types"].values())
lines = [
    "# Pinrose v15 - closure (no screws)",
    "",
    "Material: **PETG for every part.** No screws, no metal, no inserts: the cover is held by 2 printed clips that are part of the wall bracket.",
    "",
    "## How it works",
    "- Each wall bracket (`pinruswall_<type>.stl`) has 2 spring fingers cut into the edge of its plate, one on each straight side. Each finger",
    f"  is {N['finger_mm']['length']:g} mm long, {N['finger_mm']['width_bending']:g} mm wide and {N['finger_mm']['height']:g} mm tall, and carries a small tooth at its free end.",
    f"- Each cover (`cover_<type>.stl`) has 2 small windows ({Pm['WIN'][0]:g} x {Pm['WIN'][1]:.1f} mm) through its straight side walls, "
    f"{50 - Pm['WIN_Z'][1]:g} mm from the rim (wall side).",
    f"- Push the cover onto the bracket: the teeth slide over the inside of the cover wall (30 deg lead-in, about {N['push_on_force_unit_N']:.0f} N in total)",
    f"  and click into the windows. The tooth sits {N['engagement_mm']:g} mm deep in the wall (it stays {CK['clips']['t0']['left']['tooth_tip_below_outer_surface_mm']:.1f} mm under the outside surface).",
    "- The tooth's holding face is square (90 deg) to the pull, so the weight of the unit and the motor's vibration cannot push it out, at any",
    f"  orientation (estimated hold ~{N['hold_per_clip_N']:.0f} N per clip, limited by the {50 - Pm['WIN_Z'][1]:g} mm lip above the window; the unit weighs ~{S['unit_weight_N']:.1f} N;",
    f"  safety factor {S['min_safety_factor']:g} with x{S['dynamic_factor']:g} for vibration/knocks).",
    "",
    "## Taking the cover off",
    f"- Press BOTH teeth inward through the 2 windows at the same time (fingernails, or two pins / pen tips, ~{N['release_press_per_tooth_N']:.0f} N each) and lift the cover.",
    f"- Each finger can only move {N['release_travel_to_stop_mm']:g} mm: then it hits a printed stop, so it can't be bent too far.",
    f"  {N['release_travel_to_stop_mm']:g} mm is {N['release_travel_minus_engagement_mm']:g} mm more than the tooth needs to clear the wall.",
    "",
    "## Clip numbers (all clips are the same)",
    f"- PETG, E = {N['E_MPa']:g} MPa; strain at the root {N['strain_at_engagement_pct']:g} % when clicking on, {N['strain_at_stop_pct']:g} % pressed to the stop (limit 1.5 %)",
    f"- spring {N['spring_rate_N_per_mm']:g} N/mm; {N['spring_force_at_engagement_N']:g} N at the engagement, {N['spring_force_at_stop_N']:g} N at the stop",
    f"- push-on {N['push_on_force_per_clip_N']:g} N per clip (friction 0.25), release press ~{N['release_press_per_tooth_N']:g} N per tooth",
    f"- holding: tooth shear ~{N['hold_tooth_shear_N']:.0f} N, lip shear ~{N['hold_lip_shear_N']:.0f} N, lip bending ~{N['hold_lip_bending_N']:.0f} N per clip",
    f"- vertical play {Pm['PLAY_Z']:g} mm between the tooth and the window top (room for PETG and for the printed bridge over the window)",
    "",
    "## Where the clips are (per type)",
    "One clip per straight side, at the place of that type's lock-rib piece nearest the motor centre; always clear of the notch.",
    "s = mm along the straight side from its middle (+ = toward the tip); 'left/right' = seen from the room.",
    "",
    "| type | units | left clip: window centre s, window y, mm to the notch | right clip: window centre s, window y, mm to the notch |",
    "|---|---|---|---|",
]
for tn, t in BL["types"].items():
    c = [t["clips"][sd] for sd in ("left", "right")]
    cells = [f"{x['tooth_window_centre_s']:+.1f}, y {x['window_centre_y_cover']:.0f}, {x['window_to_notch_plan_mm']:.1f}" for x in c]
    lines.append(f"| {t['label']} | {t['units']} | {cells[0]} | {cells[1]} |")
lines += [
    "",
    "## Printing (PETG)",
    "- cover: front face down, rim up. The windows print with a flat 8 mm bridge over them; no supports.",
    "- bracket: wall face down. The fingers stand straight up from the bed; the tooth's holding face is a ~1 mm ledge (plus a 45 deg chamfer),",
    "  printed as a normal small overhang; no supports. Keep the slot behind each finger clean (no stringing) so the finger moves freely.",
    f"- Totals for the full set: {n_units} covers + {n_units} brackets (7 types), {2 * n_units} motor straps, {n_units} rings. No closure screws.",
    "- The 2 wall screws of each bracket (into the gallery wall) are unchanged.",
]
(O / "CLOSURE.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
