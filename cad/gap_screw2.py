"""Wall screw 2 per type / scenario for a gap_final result (same rule as v17: stays at y 95 unless a relief comes within 2.0 of its
countersink; then it moves along the axis to the nearest clear y, >= SCREW1_MIN_DY from screw 1, >= 8 from the wire gate, csk
>= 2.0 inside the inner outline). Adds 'wall_screw2' to each scenario in the json."""
import json, sys
import numpy as np
from pathlib import Path
from shapely.geometry import Point
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as V
import pinrose_v14 as P14
import pinrose_v17 as P17
from pinrose_v7 import side_frames
fn = Path(__file__).resolve().parent / "out_gap_study" / sys.argv[1]
R = json.loads(fn.read_text())
IN1, OUT1 = P17.IN1, P17.OUT1
FK = side_frames(OUT1, IN1)
for tn, T in R["types"].items():
    ends, q, d = P17.end_data_v17(FK, tn)
    for sc in ("A", "B"):
        s = T[sc]
        rel = unary_union([P14.relief_plan(dict(r, a_end=s["sides"][r["E"].f["front_name"]]["a_end"])) for r in ends.values()]).intersection(OUT1.buffer(5.0))
        ok = lambda y: Point(V.AXIS_X, y).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel) >= P14.SCREW_RELIEF_MIN
        if ok(P14.SCREW2_Y_PREF):
            y2 = P14.SCREW2_Y_PREF
        else:
            cand = [y for y in np.arange(40.0, 140.0, 0.25) if abs(y - V.WALL_SCREW_Y[0]) >= P14.SCREW1_MIN_DY and abs(y - V.GATE_Y) >= 8.0
                    and ok(y) and IN1.buffer(-2.0).contains(Point(V.AXIS_X, y).buffer(V.WALL_SCREW_CSK_D / 2))]
            y2 = float(min(cand, key=lambda y: abs(y - P14.SCREW2_Y_PREF))) if cand else None
        s["wall_screw2"] = dict(y=y2, moved=bool(y2 != P14.SCREW2_Y_PREF),
                                csk_to_relief=(None if y2 is None else round(Point(V.AXIS_X, y2).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel), 2)))
        if y2 is None:
            s["ok"] = False
        print(tn, sc, s["wall_screw2"])
R["ALL_OK_A"] = all(t["A"]["ok"] for t in R["types"].values())
R["ALL_OK_B"] = all(t["B"]["ok"] for t in R["types"].values())
fn.write_text(json.dumps(R, indent=1, default=float))
print("ALL_OK_A", R["ALL_OK_A"], "ALL_OK_B", R["ALL_OK_B"])
