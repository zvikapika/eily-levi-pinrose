import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v17"
CK = json.loads((O / "checks.json").read_text())
BL = json.loads((O / "build_log.json").read_text())
for tn, e in CK["insertion_v17"].items():
    for sd, x in e.items():
        c3, c2 = x["clearance_3d_mm"], x["clearance_plan_mm"]
        allc = {**c3, **{k: c2[k] for k in ("side_clip_zones", "arc_snap_zones", "wire_gate")}}
        k = min(allc, key=allc.get)
        print(f"{tn:4s} {sd:5s} inc {x['incidence_deg']:5.1f} notch {x['notch_width_along_outer_surface_mm']:5.1f} arc {x['notch_runs_onto_arc_mm']:4.1f} "
              f"in {x['centreline_insertion_mm']:6.2f} corner {x['min_corner_insertion_mm']:5.2f} min {x['min_clearance_to_internals_mm']:5.2f} ({k}) "
              f"motor {c3['motor']:.1f} cpl {c3['coupler_sweep']:.1f} crank {c3['crank_sweep']:.1f} straps {c3['straps']:.1f} clip {c2['side_clip_zones']:.1f} "
              f"snap {c2['arc_snap_zones']:.1f} gate {c2['wire_gate']:.1f} relief_depth {BL['types'][tn]['sides'][sd]['relief_depth_past_inner_face_on_centreline_mm']}")
for tn, t in BL["types"].items():
    for sd, x in t["ribs_split"].items():
        for pn, p in x["pieces"].items():
            if p.get("relocated_beyond_the_clip") or p.get("dropped_no_room") or p.get("dropped_clash_with_clip"):
                print("rib", tn, sd, pn, {k: v for k, v in p.items() if k in ("s", "y_cover", "pushed_off_the_straight_side_to_s", "relocated_beyond_the_clip", "dropped_no_room", "dropped_clash_with_clip")})
    print("ws", tn, t["wall_screws"], "snaps", {k: (v["y"], v.get("zone_to_notch_mm"), v.get("zone_to_relief_mm")) for k, v in t["arc_snaps"].items()},
          "clips", {sd: (c["at_piece"], c["tooth_window_centre_s"], c["window_to_notch_plan_mm"]) for sd, c in t["clips"].items()})
print("bracket I ratios", {tn: (v["min_I_ratio_vs_v7_outside_clip_zones"], v["min_I_ratio_vs_v7_in_clip_zones"]) for tn, v in CK["bracket"].items() if isinstance(v, dict) and "min_I_ratio_vs_v7_outside_clip_zones" in v})
