import json, sys
R = json.load(open(sys.argv[1]))
for tn, e in R["stubs"].items():
    for s, q in e["sides"].items():
        print(tn, s, "c0", q["axis_point_on_outline_mm"], "sec", q["stub_section_u10"], "neck", q["neck_section"])
        print("     shoulder", q["shoulder_u_by_ray"], "ribs", q["real_channel_x_cover_mm3(crush ribs only)"], "gap", q["gap_ge_0p14_outside_ribs_overlap_mm3"],
              "stop", q["shoulder_engaged_mm3_per_0p3"], "brk", q["real_channel_gap_to_bracket_mm"])
for k in ("print", "bracket", "unchanged", "interference"):
    v = R[k]
    print(k, json.dumps({a: b for a, b in v.items() if a != "lock_rib_pieces"}, default=float)[:3000])
