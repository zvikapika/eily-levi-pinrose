"""quick probe: v14 notch shifts per type (no build)."""
import sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v14 as P14

cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
F = P7.side_frames(out1, in1)
print("M", P14.unit_centre(F), "outer_len", {k: round(f["outer_len"], 2) for k, f in F.items()})
for tn in P14.TYPES:
    ends, q, d = P14.end_data(F, tn)
    print(tn, "offset", round(P14.line_offset(F, tn), 4), json.dumps(P14.notch_shift_report(F, tn, in1)))
    for k, r in ends.items():
        print("   ", r["E"].f["front_name"], "inc", round(r["E"].inc, 1), "in", round(r["a_end"] - r["a_in_c"], 2), "ext", r["extended"])
