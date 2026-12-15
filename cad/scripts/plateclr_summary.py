import json, sys
from pathlib import Path
H = Path(__file__).resolve().parent.parent
for f in ("out_v16", "out_test_plateclr010"):
    j = json.loads((H / f / "checks.json").read_text())
    i = j["interference"]["m40"]; c = j["clips"]["m40"]; a = j["arc_snaps"]["m40"]
    print(f, "ALL_OK", j["ALL_OK"], "stl", j["stl"]["pinruswall_m40.stl"])
    print("  interference", {k: v for k, v in i.items()})
    print("  fit", j["fit"]["m40"])
    for sd in ("left", "right"):
        print("  clip", sd, "eng", c[sd]["engagement_mm"], "pull", c[sd]["pull_off_overlap_by_dz_mm3"], "released", c[sd]["released_tooth_x_cover_lifted_by_0_to_4mm_mm3"])
        print("  snap", sd, {k: a[sd][k] for k in ("bump_engagement_past_inner_wall_mm", "bump_x_cover_seated_mm3", "bump_to_cover_min_gap_mm", "slot_gap_mid_finger_mm", "slot_x_bracket_mm3", "below_finger_x_bracket_mm3")})
    print("  insertion", json.dumps(c["insertion_overlap_by_dz"]))
    print("  print", j["print"]["bracket_m40"]["support_needed"], j["print"]["bracket_m40"]["tooth_ledge_overhang_depth_mm"], j["print"]["bracket_m40"]["other_new_overhang_mm2"])
    print("  section", j["bracket"]["m40"]["min_I_ratio_vs_v7_outside_clip_zones"], j["bracket"]["m40"]["min_I_ratio_vs_v7_in_clip_zones"])
