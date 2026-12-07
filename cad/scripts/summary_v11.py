import json, sys
L = json.load(open(sys.argv[1]))
for tn, t in L["types"].items():
    print(tn, "s2s", t["shoulder_to_shoulder_mm"], "tip2tip", t["tip_to_tip_mm"], "col", t["stubs_collinear_cross"])
    for s, r in t["sides"].items():
        print("   ", s, "inc", r["incidence_deg"], "vis edges", r["visible_edges_mm"], "open", r["opening_along_wall_mm"], "tip", r["neck_tip_centre"])
for s, r in L["ribs_split"].items():
    print(s, r["v6_rib_s"], r["opening_s"], {k: (v["s"], v["end_to_straight_end_mm"]) for k, v in r["pieces"].items()})
