import json, sys
from pathlib import Path
R = json.load(open(Path(__file__).resolve().parents[1] / "out_v14/checks.json"))
print(R["fails"])
for tn, b in R["bracket"].items():
    if not isinstance(b, dict) or "ribs_and_blocks_against_the_wall_z40" not in b:
        print(tn, b); continue
    print(tn, {k: v for k, v in b.items() if k.startswith(("lock", "min_", "tip_end"))})
    for r in b["ribs_and_blocks_against_the_wall_z40"]:
        print("    ", r)
for tn in R["fit"]:
    print(tn, R["fit"][tn])
print(json.dumps(R["closure"]["strength"], indent=1))
for tn in R["closure"]:
    if tn != "strength":
        print(tn, {nm: (v["block_face_gap_to_pad_mm"], v["head_below_flush_mm"], v["side"] if "side" in v else "") for nm, v in R["closure"][tn].items()})
for k, v in R["print"].items():
    print(k, v if isinstance(v, str) else (v["new_overhang_area_mm2"], v["support_needed"]))
