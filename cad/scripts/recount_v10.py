"""Recount Eily's Version 2 units by nearest v10 type (same quantisation as grid_ideas/stubs5.py: r = (rot + 45) % 90 - 45)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pinrose_v10 as P10
d2 = json.load(open("/Users/zvika/.hermes/profiles/eily-levi-pinrose/cache/scratch/grid_ideas/pinrose-Version_2.json"))
cnt = {t: 0 for t in P10.TYPES}; dev = []
for u in d2["units"]:
    if u.get("hidden"):
        continue
    r = (u["rot"] + 45) % 90 - 45
    tn = min(P10.TYPES, key=lambda t: abs(P10.TYPES[t] - r))
    cnt[tn] += 1; dev.append(abs(P10.TYPES[tn] - r))
print(cnt, "total", sum(cnt.values()), "max dev %.1f mean %.1f" % (max(dev), sum(dev) / len(dev)))
