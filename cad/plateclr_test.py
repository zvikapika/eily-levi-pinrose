"""Pinrose plate-clearance TEST bracket (artist, Dec 15: "there is a bit of gap between the bottom part and the cover and everything
wobbles a little ... make me a file of only the latest bottom part at the right size - instead of 0.25 mm on each side make 0.10").

= the v16 type m40 bracket (pinrose_v16.py, commit 2bec1c7) rebuilt with PLATE_CLR = CLR (default 0.10, was 0.25), for the v16 cover_m40
she already printed. The cover is NOT changed (asserted: the rebuilt cover_m40 = out_v16/cover_m40.stl).

Pairs with the v16 cover, not v17: v17 raised the m40 left-side channel insertion by 3.5 mm, which changed BOTH the m40 cover notch and the
bracket relief (out_v17/cover_m40.stl != out_v16/cover_m40.stl, measured in plateclr_test_checks.py).

What follows PLATE_CLR consistently (everything is referenced to the cover's inner wall face, so the cover side sees the same parts):
- plate edge: in1.buffer(-CLR) all round (0.15 closer to the wall everywhere).
- side clips (v15 clip_geom): finger outer edge at w = CLR, finger 2.6 wide, slot 2.1 and stop land 1.55 measured from the finger -> the
  whole clip moves 0.15 outward; TOOTH_PROT = ENGAGE + CLR, so the tooth tip stays ENGAGE 1.2 past the inner wall face; the lead-in ramp
  starts at the same place relative to the WALL (RAMP_START = 0.15 - (0.25 - CLR)) -> tooth heights TOOTH_Z0 / HOLD_Z and the window are
  exactly v16 (asserted).
- arc snaps (v16 snap_geom / BUMP_PROFILE): finger edge at u = -CLR, finger 3.0 wide (v6), slot 1.0; the bump profile is defined in
  wall coordinates (crest BUMP_P 0.5 past the wall, top 48.8 at the wall line), so the bump engagement and the groove fit are v16.
Unchanged: lock-rib pieces 0.3 off the wall (RIB_WALL_CLR), clip/snap play in z (0.2), everything else of v16.

Run: CLR=0.10 .venv/bin/python plateclr_test.py   (OUT = out_test_plateclr010; CLR=0.25 -> out_test_plateclr025 = v16 reproduction)
"""
import os
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
CLR = float(os.environ.get("CLR", "0.10"))
ONLY = os.environ.get("TYPES_ONLY", "m40").split(",")

import pinrose_v2 as V
import pinrose_v14 as P14
P14.PLATE_CLR = CLR                        # before pinrose_v15 / v16 read it at import
import pinrose_v15 as P15
assert P15.PLATE_CLR == CLR
_V16_TOOTH_Z0 = P15.TIP_Z - (P15.ENGAGE + 0.25 - 0.15) / np.tan(np.radians(P15.LEAD_DEG))
P15.RAMP_START = 0.15 - (0.25 - CLR)       # ramp starts at the same place relative to the wall (0.10 inside the wall line)
P15.TOOTH_PROT = P15.ENGAGE + CLR
P15.TOOTH_Z0 = P15.TIP_Z - (P15.TOOTH_PROT - P15.RAMP_START) / np.tan(np.radians(P15.LEAD_DEG))
P15.WIN_BOT_Z = P15.TOOTH_Z0 - P15.WIN_BOT_CLR
assert abs(P15.TOOTH_Z0 - _V16_TOOTH_Z0) < 1e-9, (P15.TOOTH_Z0, _V16_TOOTH_Z0)
import pinrose_v16 as P16
assert P16.PLATE_CLR == CLR and abs(P16._U_IN + CLR + 0.3) < 1e-9
for k in list(P15.TYPES):                  # TYPES / COUNTS / LABEL are the same dict objects in v14..v16
    if k not in ONLY:
        P15.TYPES.pop(k)
TAG = f"{int(round(CLR * 100)):03d}"
P16.OUT = V.HERE / f"out_test_plateclr{TAG}"
P16.OUT.mkdir(exist_ok=True)

if __name__ == "__main__":
    import json, time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, _ = P16.build()
    log["plateclr_test"] = dict(PLATE_CLR=CLR, RAMP_START=P15.RAMP_START, TOOTH_PROT=P15.TOOTH_PROT, TOOTH_Z0=P15.TOOTH_Z0,
                                WIN_BOT_Z=P15.WIN_BOT_Z, BUMP_PROFILE=np.round(P16.BUMP_PROFILE, 4).tolist(), types=list(P15.TYPES))
    P16.export(parts, ph, covers, brackets, chans, F, log)
    for tn in P15.TYPES:
        for n, m in ((f"cover_{tn}", covers[tn]), (f"bracket_{tn}", brackets[tn][1])):
            print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.1f}")
    print(json.dumps(log["plateclr_test"], indent=1))
    print(f"done {time.time() - t:.1f}s")
