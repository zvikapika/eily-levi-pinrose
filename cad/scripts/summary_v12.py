"""Summary table for the v12 handoff/README from out_v12/build_log.json + checks.json."""
import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v12"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
print("ALL_OK", CK["ALL_OK"], CK["fails"])
print("| type | units | mode | incidence L/R ° | notch along wall L/R mm | channel inside mm | ch->motor | ch->straps | roof->straps | 2nd screw y | min I mm4 | cover label / bracket label |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for tn, t in BL["types"].items():
    s = t["sides"]; ch = CK["channel"][tn]; it = CK["interference"][tn]; bb = CK["bracket"][tn]
    print(f"| {t['label']} | {t['units']} | continuous | {s['left']['incidence_deg']:.1f} / {s['right']['incidence_deg']:.1f} | "
          f"{s['left']['opening_width_along_wall_mm']:.1f} / {s['right']['opening_width_along_wall_mm']:.1f} | {t['channel_inside_run_mm']:.1f} | "
          f"{ch['gap_to_motor_mm']:.2f} | {ch['gap_to_straps_mm']:.2f} | {it['gap_bracket_to_straps_mm']:.2f} | {t['second_wall_screw_y']:g} | "
          f"{bb['min_I_section(y, area, I)'][2]} | {bb['cover_label']['cap_h']} / {bb['bracket_label']['cap_h']} |")
for tn in BL["types"]:
    ch = CK["channel"][tn]
    print(tn, "gap cover", ch["gap_to_cover_mm"], "gap bracket", ch["gap_to_bracket_mm"], "coupler/crank", ch["gap_to_coupler_crank_sweeps_mm"],
          "screw csk rims", ch["channel_to_screw_csk_rims_mm"], "lead window", ch["lead_window_centre"], "cap->win", ch["motor_cap_to_window_mm"],
          "ribs", CK["bracket"][tn]["lock_length_left_v9_v12_mm"], CK["bracket"][tn]["lock_length_right_v9_v12_mm"],
          "bridge mm2", CK["print"][f"bracket_{tn}"]["of_which_tunnel_roof_bridge_mm2"], "motor gap br", CK["interference"][tn]["gap_bracket_to_motor_mm"])
print("v9 min I", CK["bracket"]["min_I_section_v9(y, area, I)"])
for f, s in CK["stl"].items():
    print(f, s["watertight"], s["bodies"], s["size"], s["MB"])
