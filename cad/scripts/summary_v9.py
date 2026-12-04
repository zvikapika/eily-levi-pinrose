import json
from pathlib import Path
R = json.loads((Path(__file__).resolve().parents[1] / "out_v9" / "checks.json").read_text()); B = R["bracket"]
for k in B:
    if k.startswith(("min_", "info", "lock", "screw_y95_csk")):
        print(k, B[k])
for t, v in R["passthrough"].items():
    print(t, v["slack_in_standard_cuts_mm"], v["best_margin_in_band_mm"])
    for s, q in v["sides"].items():
        print("   ", s, q["incidence_deg"], q["cut_s"], q["needed_s_incl_0p5"], "cov", q["gap_to_cover_cut_open_mm"], "br", q["gap_to_bracket_mm"],
              "mot", q["gap_to_motor_mm"], "strap", q["gap_to_straps_mm"])
for t, v in R["wire_path_8mm"].items():
    print(t, v)
print(R["channel_sweep_0_45deg_whole_band"])
print(R["band"]["left"], R["band"]["outer_face_max_change_vs_v8_mm"])
print(B["ribs_v9_z40"])
