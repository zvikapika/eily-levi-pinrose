"""v14 report: notch shifts, straight-part margins, closure/ribs/wall screws per type."""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v14"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
for tn, t in BL["types"].items():
    ns = t["notch_shift"]
    cl = CK["closure"][tn]
    ribs = CK["bracket"][tn]
    print(tn, "offset", t["left_right_channel_line_offset_mm"], "M", t["unit_centre_M"])
    for sd in ("left", "right"):
        s = ns[sd]; x = t["sides"][sd]; c = CK["channel"][tn][sd]
        print(f"   {sd}: moved {s['notch_centre_moved_from_side_middle_mm']:+.2f} ({s['direction']}), margin outer {s['margin_to_straight_end_outer_mm']} inner {s['margin_to_straight_end_inner_mm']}, "
              f"inc {x['incidence_deg']}, in {x['insertion_centreline_past_inner_face_mm']}, corners {x['corner_insertion_past_inner_face_mm']}, "
              f"gaps cov {c['gap_to_cover_mm']} br {c['gap_to_bracket_mm']} motor {c['gap_to_motor_mm']} straps {c['gap_to_straps_mm']} screws {c['gap_to_closure_screws_mm']}")
    for nm in ("round_end", "tip"):
        k = cl[nm]
        print(f"   screw {nm}: {k.get('side', '')} s {k.get('s_from_side_middle', '')} driver {k['driver_free_length_mm']} block-relief {k['block_to_relief_mm']} pad-notch {k['pad_to_notch_mm']} thread {k['thread_engaged_in_block_mm']}")
    print("   lock L/R", ribs["lock_length_left_mm(v6: 20)"], ribs["lock_length_right_mm(v6: 20)"], "wall screws", t["wall_screws"], "sec ratio", ribs["min_I_ratio_vs_v7"],
          "end gap", t["channel_end_gap_mm"])
print("strength SF", CK["closure"]["strength"]["min_safety_factor"])
