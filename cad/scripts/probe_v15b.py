import json
from pathlib import Path
H = Path(__file__).resolve().parents[1]
L = json.loads((H / "out_v14/build_log.json").read_text())
MY = 57.0 + 55.0 / 2
for tn, t in L["types"].items():
    out = []
    for side, r in t["ribs_split"].items():
        d = {k: abs(0.5 * sum(p["y_cover"]) - MY) for k, p in r["pieces"].items()}
        out.append((side, {k: round(v, 1) for k, v in d.items()}, min(d, key=d.get)))
    print(tn, out)
