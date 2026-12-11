import json
from pathlib import Path
O = Path(__file__).resolve().parents[1] / "out_v14"
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
print("| type | units | L/R line offset | left: incidence, in, corners | right: incidence, in, corners | ends apart | tip screw |")
print("|---|---|---|---|---|---|---|")
for tn, t in BL["types"].items():
    c = []
    for sd in ("left", "right"):
        s = t["sides"][sd]
        c.append(f"{s['incidence_deg']:.1f}°, {s['insertion_centreline_past_inner_face_mm']:g}, {s['corner_insertion_past_inner_face_mm'][0]:g} / {s['corner_insertion_past_inner_face_mm'][1]:g}")
    print(f"| {t['label']} | {t['units']} | {t['left_right_channel_line_offset_mm']:+.1f} | {c[0]} | {c[1]} | {t['channel_end_gap_mm']:g} | {t['closure']['tip']['side']} |")
for tn in BL["types"]:
    ch = CK["channel"][tn]
    print(tn, [(sd, ch[sd]["gap_to_cover_mm"], ch[sd]["gap_to_bracket_mm"], ch[sd]["gap_to_motor_mm"], ch[sd]["gap_to_straps_mm"]) for sd in ("left", "right")],
          BL["types"][tn]["wall_screws"]["csk_rim_to_relief_mm"], BL["types"][tn]["wall_screws"]["moved"])
