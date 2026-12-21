"""writes <OUT>/CLOSURE.md for v18 (bracket-only grip update; covers unchanged). Run once per base:
V18_BASE=v17 -> out_v18/CLOSURE.md (9 types), V18_BASE=v16 -> out_v18_m40_for_v16_cover/CLOSURE.md (m40 test sample)."""
import json, os
from pathlib import Path
BASE = os.environ.get("V18_BASE", "v17")
H = Path(__file__).resolve().parents[1]
O = H / ("out_v18" if BASE == "v17" else "out_v18_m40_for_v16_cover")
BL = json.loads((O / "build_log.json").read_text())
CK = json.loads((O / "checks.json").read_text())
N = BL["clip_numbers"]; N8 = N["v18"]; A = BL["arc_snaps"]; AN = A["numbers"]; AP = A["params"]
cov = "the v17 cover of the same type" if BASE == "v17" else "the v16 cover_m40 you already printed"
L = [
    f"# Pinrose v18 bracket (`pinruswall_<type>.stl`) - firmer grip, the COVER IS NOT CHANGED",
    "",
    f"Each v18 bracket fits {cov}. Only the wall part changed; the cover, its windows and its small inner grooves are exactly as before",
    f"(rebuilt and compared: difference {max(BL['v18']['rebuilt_cover_symdiff_vs_existing_mm3'].values()):g} mm3).",
    "",
    "## What changed in the bracket",
    f"1. Gap between the bracket plate and the cover wall: **{AP['PLATE_CLR']:g} mm** all round (v17 0.25) - the value of the test bracket.",
    f"2. **Arc snaps (round end) now fill the existing groove**: the bump goes {AN['engagement_past_inner_wall_mm']:g} mm into the wall (v17 0.5),",
    f"   is {AN['bump_length_mm']:g} mm long (v17 5) and has NO play: its holding face lies on the groove's sloped top ({AN['holding_flank_deg_to_pull']:g}°, v17 32°)",
    f"   with a small preload ({AP['PRELOAD_Z']:g} mm), so each snap keeps pulling the cover rim onto the wall. The finger is longer and thicker",
    f"   ({AN['finger_mm']['arc_length']:.0f} mm along the arc x {AN['finger_mm']['width_bending']:g} mm; v17 ~20 x 3.0).",
    f"   Pull-off per snap: ~{AN['PETG']['pull_off_force_per_snap_N']:.0f} N in PETG / ~{AN['PLA']['pull_off_force_per_snap_N']:.0f} N in PLA "
    f"(v17 ~{AN['v17_PETG_pull_off_per_snap_N']:.1f} N PETG).",
    f"   Bending: {AN['strain_at_full_insertion_pct']:.2f} % when clicking in, {AN['strain_at_slot_stop_pct']:.2f} % at the hard stop "
    "(PETG limit 1.5 %, PLA 2 %; the same in both materials).",
    f"3. **Side clips: the tooth goes deeper into the window**: {N8['engagement_mm']:g} mm (v17 {N8['v17_engagement_mm']:g}), its tip "
    f"{N8['tip_below_outer_surface_mm']:g} mm under the outside surface, so you can still press it",
    f"   in through the window (~{N['release_press_per_tooth_N']:.0f} N PETG / ~{N8['PLA_release_press_per_tooth_N']:.0f} N PLA). Finger {N8['CLIP_L']:g} mm (v17 24), "
    f"bending {N['strain_at_engagement_pct']:.2f} % / {N['strain_at_stop_pct']:.2f} % at the stop.",
    "",
    "## Printing (PLA now, PETG later; no supports)",
    f"- Wall face down. The arc bumps' holding faces face the bed at {AN['holding_flank_deg_to_pull']:g}° (<= 45°: no support). The side-clip teeth keep",
    f"  their short flat ledge ({N8['flat_ledge_over_air_mm']:g} mm over air) as in v15-v17 - it prints as a tiny bridge.",
    "- If the bracket goes in too tight (elephant's foot on the bed side), turn on elephant-foot compensation in Bambu Studio or scrape the bottom edge lightly.",
    "",
    "## Putting the cover on / taking it off",
    "- Push the cover onto the bracket until the 2 side teeth and the 2 arc snaps click (a bit firmer than before).",
    "- To take it off: press BOTH side-clip teeth in through the 2 windows and pull firmly; the arc snaps let go by themselves (sloped faces).",
    "",
    f"Checks: {O.name}/checks.json ALL_OK = {CK['ALL_OK']} (every bracket checked against its existing cover: no clash except the snap preload, "
    "engagement, hold, release, insertion, strain, no supports).",
]
(O / "CLOSURE.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
