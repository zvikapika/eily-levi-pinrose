import json, sys
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v15"
CK = json.loads((O / "checks.json").read_text())
keys = sys.argv[1:] or ["t0"]
for tn in keys:
    for sd in ("left", "right"):
        x = CK["clips"][tn][sd]
        print(tn, sd, json.dumps({k: v for k, v in x.items() if k not in ("window_s", "clip_zone_s")}, default=float))
    print(json.dumps(CK["clips"][tn]["insertion_overlap_by_dz"]))
print(json.dumps(CK["clips"]["strength"], indent=0)[:1500])
print(json.dumps(CK["print"], default=float)[:1500])
print(json.dumps({tn: {k: v for k, v in CK["bracket"][tn].items() if "ratio" in k or "rib" in k} for tn in CK["bracket"] if tn in CK["clips"]}, default=float)[:2500])
print(json.dumps(CK["no_screws"], default=float)[:1200])
print(json.dumps(CK["unchanged"], default=float)[:1500])
print(json.dumps(CK["fit"], default=float))
