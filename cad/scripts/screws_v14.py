"""writes out_v14/SCREWS.md (screw list + positions per type) from build_log.json / checks.json"""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v14"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
S = CK["closure"]["strength"]
n_units = sum(t["units"] for t in BL["types"].values())
lines = [
    "# Pinrose v14 - screw list",
    "",
    "## Cover -> bracket closure (as v13): 2 per unit",
    f"- **{S['screw']}**",
    "  (in a hardware store: \u05d1\u05d5\u05e8\u05d2 \u05e4\u05d7 \u05e8\u05d0\u05e9 \u05e9\u05e7\u05d5\u05e2 2.9x9.5, stainless)",
    f"- quantity: 2 x {n_units} units = {2 * n_units} (+10 % spare)",
    "- goes in from OUTSIDE, through the countersunk hole in the cover's side wall, into the printed block of the bracket (pilot 2.4 mm, already printed).",
    "  Head ends flush (0.15 under the surface). Tighten by hand until the head is flush - do not over-tighten (it threads into plastic).",
    "- positions (all types): one at the round end on the axis, 8 mm in front of the wall;",
    "  one on a straight side near the tip (distance from the side middle per type below), 8 mm in front of the wall:",
    "",
    "| type | units | tip screw side (front view) | mm from the side middle toward the tip |",
    "|---|---|---|---|",
]
for tn, t in BL["types"].items():
    lines.append(f"| {t['label']} | {t['units']} | {t['closure']['tip']['side']} | {t['closure']['tip']['s_from_side_middle']:g} |")
lines += [
    "",
    f"Strength (rough): design load ~{S['design_load_per_screw_N']} N per screw (unit {S['unit_weight_N']} N x {S['dynamic_factor']} + motor torque "
    f"{S['assumed_motor_torque_Nm']} N m over {S['screw_spacing_mm']} mm); thread pull-out ~{S['pull_out_per_screw_N']:.0f} N, wall bearing "
    f"~{S['bearing_cover_wall_N']:.0f} N, shear-out to the rim ~{S['shear_out_to_rim_N']:.0f} N -> safety factor > {S['min_safety_factor']:.0f}. "
    "Motor mass 100 g is assumed (not weighed).",
    "",
    "## Unchanged from v6/v7",
    "- motor straps: 2 x M3 x 10 + M3 hex nut per strap, 2 straps per unit (= 4 screws + 4 nuts per unit)",
    "- wall: 2 wood/plug screws 4 mm, countersunk (bracket holes 4.5 mm, countersink 8.5) per unit, on the axis at y 15.5 and y "
    + ", ".join(f"{t['wall_screws']['y2']:g} ({t['label']})" for t in BL["types"].values())
    + " - the second one moved 2 mm only where the relief came within 2 mm of its countersink",
    "",
    "Alternative closure if the plastic threads wear (many openings): M3 heat-set insert (M3 x 4, OD ~4.2) + M3 x 8 countersunk (DIN 7991) -",
    "needs pilot 4.0 and countersink 6.3 (a parameter change in pinrose_v14.py: PILOT_D / CS_CSK_D).",
]
(O / "SCREWS.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
