"""v15 report: clip place per type and side + clip numbers + key checks."""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v15"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
print("| type | left clip (rib piece, window centre s, y, to notch, root toward) | right clip (same) |")
print("|---|---|---|")
for tn, t in BL["types"].items():
    c = []
    for sd in ("left", "right"):
        x = t["clips"][sd]; k = CK["clips"][tn][sd]
        c.append(f"{x['at_piece'].replace('_', '-')}, s {x['tooth_window_centre_s']:+.1f}, y {x['window_centre_y_cover']:.0f}, {x['window_to_notch_plan_mm']:.1f} mm, "
                 f"{x['root_toward']} (eng {k['engagement_mm']:.2f}, stop {k['stop_gap_behind_tooth_mm']})")
    print(f"| {t['label']} | {c[0]} | {c[1]} |")
print(json.dumps(BL["clip_numbers"]))
print("SF", CK["clips"]["strength"]["min_safety_factor"], "W", CK["clips"]["strength"]["unit_weight_N"])
print("min zone->relief", min(t["clips"][sd]["zone_to_relief_mm"] for t in BL["types"].values() for sd in ("left", "right")),
      "min window->notch", min(t["clips"][sd]["window_to_notch_plan_mm"] for t in BL["types"].values() for sd in ("left", "right")),
      "min zone margin straight", min(t["clips"][sd]["zone_margin_to_inner_straight_end_mm"] for t in BL["types"].values() for sd in ("left", "right")))
print("ledges", {k: v.get("tooth_ledge_overhang_depth_mm") for k, v in CK["print"].items() if k.startswith("bracket")})
print("ratios", {tn: (CK["bracket"][tn]["min_I_ratio_vs_v7_outside_clip_zones"], CK["bracket"][tn]["min_I_ratio_vs_v7_in_clip_zones"]) for tn in BL["types"]})
print("ALL_OK", CK["ALL_OK"], CK["fails"])
