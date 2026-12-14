import json, sys
from pathlib import Path
BL = json.loads((Path(__file__).resolve().parents[1] / sys.argv[1] / "build_log.json").read_text())
for tn, ty in BL["types"].items():
    if len(sys.argv) > 2 and tn not in sys.argv[2:]:
        continue
    print("==", tn)
    for sd, x in ty["ribs_split"].items():
        print(" ", sd, "v6_rib_s", x["v6_rib_s"], "relief_s", x["relief_s"])
        for pn, p in x["pieces"].items():
            print("    ", pn, p)
        c = x["clip"]
        print("     clip", {k: c[k] for k in ("at_piece", "tooth_window_centre_s", "clip_zone_s", "window_s", "zone_to_relief_mm", "window_to_notch_plan_mm", "zone_margin_to_inner_straight_end_mm")})
    if "arc_snaps" in ty:
        print("  arc", ty["arc_snaps"])
    print("  wall screws", ty["wall_screws"], "end gap", ty["channel_end_gap_mm"])
