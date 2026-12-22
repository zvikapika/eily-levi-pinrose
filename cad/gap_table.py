"""Markdown summary of a gap_final result: python gap_table.py final_G20_strict_v17.json > table.md"""
import json, sys
from pathlib import Path
O = Path(__file__).resolve().parent / "out_gap_study"
R = json.loads((O / sys.argv[1]).read_text())
print(f"G = {R['G']:g} mm, rule: {R['rule']}\n")
for scen, title in (("A", "A - parts as now, only the bracket reliefs get longer"), ("B", "B - plus one side clip moved on the steep types -> all centred")):
    print(f"### {title} (all checks ok: {R['ALL_OK_' + scen]})\n")
    print("| type | M offset from gap middle | left: centreline in / corner min / deeper than now | right: centreline in / corner min / deeper than now | min clearance to internals | clip moved |")
    print("|---|---|---|---|---|---|")
    for tn, T in R["types"].items():
        s = T[scen]
        off = s["M_offset_from_gap_middle_mm"]
        od = "0" if off < 0.05 else f"{off:.1f} {'right' if s['g'] > 0 else 'left'}"
        L, Rr = s["sides"]["left"], s["sides"]["right"]
        cm = ", ".join(f"{sd} {m['moved_mm']:.1f} mm (window y {m['window_centre_y_old']:.0f}->{m['window_centre_y_new']:.0f})" for sd, m in (s.get("clips_moved") or {}).items() if m) or "-"
        mc = min(L["min_clearance_to_internals"], Rr["min_clearance_to_internals"])
        print(f"| {T['label']} | {od} | {L['centreline_insertion']:.1f} / {L['min_corner_insertion']:.1f} / {L['deeper_than_v17']:+.1f} | "
              f"{Rr['centreline_insertion']:.1f} / {Rr['min_corner_insertion']:.1f} / {Rr['deeper_than_v17']:+.1f} | {mc:.1f} | {cm} |")
    print()
s3 = [min(min(x["gap3d"].values()) for x in T["A"]["sides"].values()) for T in R["types"].values()]
print(f"3D gap from the channel stubs to motor / straps / coupler / crank / ring: >= {min(s3):.1f} mm in every type (they all sit below z 28.5, the channel band is z 33..50).")
