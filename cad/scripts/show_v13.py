import json, sys
from pathlib import Path
L = json.load(open(Path(__file__).resolve().parents[1] / "out_v13/build_log.json"))
for tn, t in L["types"].items():
    print(tn, json.dumps(t["ribs_split"]))
    print("  ", t["wall_screws"], "end gap", t["channel_end_gap_mm"], "islands", t["bracket_islands_dropped_mm3"])
    print("  ", json.dumps(t["closure"]))
    for k, s in t["sides"].items():
        print("  ", k, s["incidence_deg"], s["insertion_centreline_past_inner_face_mm"], s["corner_insertion_past_inner_face_mm"], s["lengthened_for_short_corner"], s["opening_along_outer_face_s"])
print(L["v6_lock_rib_gap_to_cover_wall_mm"])
