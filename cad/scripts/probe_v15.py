import json, sys
from pathlib import Path
H = Path(__file__).resolve().parents[1]
L = json.loads((H / "out_v14/build_log.json").read_text())
print("v6 snap", L["v6"])
for tn, t in L["types"].items():
    print(tn, t["tau"])
    for side, r in t["ribs_split"].items():
        print("  ", side, "v6", r["v6_rib_s"], "relief", r["relief_s"])
        for k, p in r["pieces"].items():
            print("     ", k, p)
    print("   closure tip", t["closure"]["tip"]["side"], t["closure"]["tip"]["s_from_side_middle"])
    for k, v in t["notch_shift"].items():
        print("   ", k, v["opening_s"], v["outer_straight_s"], v["inner_straight_s"])
