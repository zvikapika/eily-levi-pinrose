"""Pinrose unit v18 = BRACKET-ONLY update for a firmer grip (Eily, Dec 21: "The brackets don't grip well enough ... the small pins don't
catch well"; then: "For now DON'T touch the cover. Changes only in the wall part (bracket).").

THE COVERS ARE NOT CHANGED: every v18 bracket is made for the cover that already exists for its type and is checked against it
(v17 covers for the 9-type set; the printed v16 cover_m40 for the m40 test sample, V18_BASE=v16). The covers are rebuilt only to prove
they are the same geometry (symdiff 0 vs out_v17 / out_v16) - they are not delivered.

v18 bracket changes vs v17 (v16 for the sample):
1. PLATE_CLR 0.25 -> 0.10 all round (= the m40 test bracket she printed, t_631ecd5a).
2. ARC SNAPS use ALL of the existing groove (0.6 deep, 6 long, z 46.5..49.0 with a 40.6 deg top chamfer):
   - bump crest at the groove back: ENG 0.58 past the inner wall face (v16/v17: 0.5), 0.02 radial (v17: 0.1 free);
   - holding flank PARALLEL to the groove's chamfered top (40.6 deg to the pull direction; v17: 32 deg) and set PRELOAD_Z 0.08 into
     it (0.05 normal): seated, the finger is pushed in ~0.07 and pulls the cover rim onto the wall - no z play (v17: 0.2), no rattle;
   - bump BUMP_W 5.8 along the wall (groove 6.0, 0.1 each end; v17: 5);
   - printable: the bracket prints wall face down; the holding flank faces the bed at 40.6 deg from vertical (<= 45, no supports);
     the lead-in flank faces up (32 deg to the insertion direction, as v16).
   - finger longer + stiffer within the strain limits (PETG <= 1.5 %, PLA <= 2 %, at full insertion AND at the hard stop): FINGER_L 23.3
     (y extent; ~25 on the arc; v17: 20), FINGER_T 3.4 (v17: 3.0); the slot behind it (= the hard stop) is sized from the real arc length.
3. SIDE CLIPS: the tooth goes deeper into the existing window (a through hole in the 1.6 wall): ENGAGE 1.4 (v17: 1.2), tip 0.2 under the
   outer surface. Same window, same holding-face height (HOLD_Z 48.3), same tooth bottom (TOOTH_Z0 = v17, the same 0.3 to the window
   sill): the lead-in gets steeper (LEAD_DEG solved, ~36 deg) and the 45 deg print chamfer under the holding face grows to 0.6 (flat
   ledge over air 0.9, as the 0.10 test bracket). To keep the strain <= 1.5 % with the deeper release stroke (stop 1.7 = 1.4 + 0.3):
   CLIP_L 24 -> 25 and the slot 2.1 -> 2.3 (the free end must not hit the slot side before the stop land).

Run: bash scripts/run_all_v18.sh   (V18_BASE=v17: 9 types -> out_v18; V18_BASE=v16: m40 sample -> out_v18_m40_for_v16_cover)
"""
import json
import os
import sys
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import box as sbox

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as V
import pinrose_v14 as P14

BASE = os.environ.get("V18_BASE", "v17")
assert BASE in ("v16", "v17")
# ============================== v18 PARAMETERS ==============================
PLATE_CLR = 0.10
P14.PLATE_CLR = PLATE_CLR                      # BEFORE pinrose_v15 / v16 / v17 read it at import
import pinrose_v15 as P15
assert P15.PLATE_CLR == PLATE_CLR
_V17 = dict(TOOTH_Z0=P15.TIP_Z - (P15.ENGAGE + 0.25 - 0.15) / np.tan(np.radians(P15.LEAD_DEG)), HOLD_Z=P15.HOLD_Z,
            WIN_TOP_Z=P15.WIN_TOP_Z, WIN_W=P15.WIN_W, ENGAGE=P15.ENGAGE, LEAD_DEG=P15.LEAD_DEG, CLIP_L=P15.CLIP_L, SLOT_G=P15.SLOT_G,
            STOP_G=P15.STOP_G, LEDGE_CHAMFER=P15.LEDGE_CHAMFER)
_V17["WIN_BOT_Z"] = _V17["TOOTH_Z0"] - P15.WIN_BOT_CLR
# ---- side clips (bracket only; the window is the v16/v17 window)
P15.ENGAGE = 1.4                 # tooth tip past the inner wall face (v17 1.2): 0.2 under the outer surface of the 1.6 wall
P15.LEDGE_CHAMFER = 0.6          # 45 deg chamfer under the holding face (v17 0.4) -> flat ledge over air = 1.4 + 0.1 - 0.6 = 0.9
P15.CLIP_L = 25.0                # (v17 24)
P15.STOP_G = P15.ENGAGE + 0.3    # 1.7: release stroke = engagement + 0.3
P15.SLOT_G = 2.3                 # (v17 2.1)
P15.RAMP_START = 0.0             # ramp starts at the finger edge (0.10 inside the wall line), as the 0.10 test bracket
P15.TIP_Z = P15.HOLD_Z - P15.LEDGE_CHAMFER
P15.TOOTH_PROT = P15.ENGAGE + PLATE_CLR
P15.TOOTH_Z0 = _V17["TOOTH_Z0"]                                  # same tooth bottom -> same 0.3 to the (unchanged) window sill
P15.LEAD_DEG = float(np.degrees(np.arctan((P15.TOOTH_PROT - P15.RAMP_START) / (P15.TIP_Z - P15.TOOTH_Z0))))
P15.WIN_BOT_Z = P15.TOOTH_Z0 - P15.WIN_BOT_CLR
assert abs(P15.WIN_BOT_Z - _V17["WIN_BOT_Z"]) < 1e-9 and P15.WIN_TOP_Z == _V17["WIN_TOP_Z"] and P15.HOLD_Z == _V17["HOLD_Z"]
import pinrose_v16 as P16
assert P16.PLATE_CLR == PLATE_CLR
from pinrose_v2 import prism, save, RIM_Z, AXIS_X

# ---- arc snaps: the existing groove (v16 = v17), read from the v16 module (its groove constants are never changed)
G_BACK = P16.GROOVE_DEPTH                      # 0.6 groove back past the inner wall face
G_FLOOR = P16.GROOVE_BOT_Z                     # 46.5
G_TOP = P16.GROOVE_TOP_Z                       # 49.0 (at the wall face)
G_CH = P16.GROOVE_CH                           # (0.6, 0.7) top chamfer (du, dz)
G_LEN = P16.BUMP_W + 1.0                       # 6.0 along the wall
assert (G_BACK, G_FLOOR, G_TOP, tuple(G_CH), G_LEN) == (0.6, 46.5, 49.0, (0.6, 0.7), 6.0)
K_CH = G_CH[1] / G_CH[0]                       # dz per du of the groove top chamfer
FLANK_DEG = float(np.degrees(np.arctan(G_CH[0] / G_CH[1])))     # 40.6 deg (to the pull direction = from vertical in print)
FINGER_L = 23.3          # y extent root -> free end (v17 20)
FINGER_T = 3.4           # bending thickness (v17 3.0)
END_EXTRA = 0.3          # free end past the bump end (0.3: keeps the p50 right snap zone >= 3 from its relief)
END_CLR = 0.1            # bump end <-> groove end (each side)
BUMP_W = G_LEN - 2 * END_CLR                   # 5.8
ENG = G_BACK - 0.02                            # 0.58: crest at the groove back (0.02 = float / print noise only; v17 had 0.1 free)
PRELOAD_Z = 0.08                               # holding flank set this far (z) into the groove's chamfer
RAMP = 0.8 / 0.5                               # lead-in dz per du (v16: 32 deg to the insertion direction)
FLOOR_CLR = 0.15                               # lead-in flank above the groove floor at the wall face
STOP_MARGIN = 0.25                             # the hard stop lets the crest go ENG + 0.25
E_PETG, E_PLA, MU = 2000.0, 3500.0, 0.25
EPS_PETG, EPS_PLA = 0.015, 0.02
Z_IN = RIM_Z - V.BRACKET_T
U_F = -PLATE_CLR
U_IN = U_F - 0.3
_flank = lambda u: G_TOP + PRELOAD_Z - K_CH * u                  # bump holding flank z(u)
_ZCT = _flank(ENG)                                              # crest top
_ZCB = G_FLOOR + FLOOR_CLR + ENG * RAMP                         # crest bottom: lead-in passes FLOOR_CLR over the floor at u = 0
_ZLB = _ZCB - (ENG - U_F) * RAMP                                # lead-in meets the finger edge
_ZFT = _flank(U_F)                                              # holding flank meets the finger edge
BUMP_PROFILE = [(U_IN, _ZLB), (U_F, _ZLB), (ENG, _ZCB), (ENG, _ZCT), (U_F, _ZFT), (U_IN, _ZFT)]
PRELOAD_U = PRELOAD_Z / K_CH                                    # finger deflection when seated
PRELOAD_N = PRELOAD_Z * np.sin(np.arctan(G_CH[0] / G_CH[1]))   # normal interference with the chamfer
assert _ZCT - _ZCB >= 0.5 and _ZFT < RIM_Z - 0.5 and FLANK_DEG <= 45.0
# ============================================================================
TYPES, COUNTS, LABEL = P15.TYPES, P15.COUNTS, P15.LABEL
OUT = V.HERE / ("out_v18" if BASE == "v17" else "out_v18_m40_for_v16_cover")
OUT.mkdir(exist_ok=True)
REF_OUT = V.HERE / ("out_v17" if BASE == "v17" else "out_v16")     # the existing covers this bracket set is made for
SIDE_NAME = P16.SIDE_NAME
_snap_geom16 = P16.snap_geom                    # original (gives the unchanged groove)


def arclen(in1, side, y0, y1, n=200):
    """arc length of the finger CENTRELINE between y0 and y1."""
    Pt, N = P16.wall_curve(in1, side, y0, y1, n)
    C = Pt - N * (PLATE_CLR + FINGER_T / 2)
    return float(np.linalg.norm(np.diff(C, axis=0), axis=1).sum())


def tipk_at(in1, ys, side=1):
    y1 = ys + BUMP_W / 2 + END_EXTRA
    y0 = y1 - FINGER_L
    L = arclen(in1, side, y0, y1)
    a = arclen(in1, side, y0, ys - BUMP_W / 2)
    return L, a, 1 + 1.5 * (L - a) / a


def _slot_gap():
    in1, _ = P16.outlines()
    L, a, tk = tipk_at(in1, 19.25)
    return float(np.ceil((ENG + STOP_MARGIN) * tk / 0.05) * 0.05)


FINGER_GAP = _slot_gap()        # uniform slot behind the finger = hard stop (the free end lands first)


def snap_geom(in1, ys):
    """v18 arc snap at y = ys: the v16 groove (unchanged, from the v16 function) + the v18 finger / bump / cuts."""
    g16 = _snap_geom16(in1, ys)
    y1 = ys + BUMP_W / 2 + END_EXTRA
    y0 = y1 - FINGER_L
    edge = in1.buffer(-PLATE_CLR, 64)
    in_t = in1.buffer(-(PLATE_CLR + FINGER_T), 64)
    in_tg = in1.buffer(-(PLATE_CLR + FINGER_T + FINGER_GAP), 64)
    out = {}
    for sx in (-1, 1):
        half = sbox(-300, -300, AXIS_X, 300) if sx < 0 else sbox(AXIS_X, -300, 300, 300)
        slot = in_t.difference(in_tg).intersection(sbox(-300, y0, 300, y1 + FINGER_GAP)).intersection(half)
        endc = in1.buffer(1.0).difference(in_tg).intersection(sbox(-300, y1, 300, y1 + FINGER_GAP)).intersection(half)
        finger = edge.difference(in_t).intersection(sbox(-300, y0, 300, y1)).intersection(half)
        zone = in1.buffer(0.0).difference(in_tg).intersection(sbox(-300, y0, 300, y1 + FINGER_GAP)).intersection(half)
        under = in1.buffer(1.0).difference(in_tg.buffer(-0.5)).intersection(sbox(-300, y0 - 0.5, 300, y1 + FINGER_GAP + 0.5)).intersection(half)
        Pb, Nb = P16.wall_curve(in1, sx, ys - BUMP_W / 2, ys + BUMP_W / 2)
        polys = lambda g: [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 0.01]
        cuts = [prism(q, Z_IN - 1.0, RIM_Z + 1.0) for q in polys(slot.union(endc))]
        under_cuts = [prism(q, Z_IN - 30.0, Z_IN) for q in polys(under)]
        bad = [m.bounds.round(1).tolist() for m in cuts + under_cuts if not m.is_volume]
        assert not bad, ("snap tools not volumes", bad)
        out[SIDE_NAME[sx]] = dict(side=sx, y0=y0, y1=y1, ys=ys, slot=slot, endcut=endc, finger=finger, zone=zone, under=under,
                                  cuts=cuts, under_cuts=under_cuts, bump=P16.sweep(Pb, Nb, BUMP_PROFILE), groove=g16[SIDE_NAME[sx]]["groove"],
                                  wall_pt=Pb[len(Pb) // 2], wall_n=Nb[len(Nb) // 2],
                                  arc_len=arclen(in1, sx, y0, y1), a_root_side=arclen(in1, sx, y0, ys - BUMP_W / 2))
    return out


def snap_numbers(L, a):
    """in-plane cantilever on the real arc length L, load at the bump's root-side end a (the whole crest must pass the wall face)."""
    h = V.BRACKET_T
    I_ = h * FINGER_T ** 3 / 12
    tipk = 1 + 1.5 * (L - a) / a
    d_stop = FINGER_GAP / tipk
    eps = lambda dd: 1.5 * FINGER_T * dd / a ** 2
    ta_in = 1.0 / RAMP
    ta_out = 1.0 / K_CH            # tan of the holding flank angle to the pull direction
    res = dict(finger_mm=dict(arc_length=round(L, 2), y_extent=FINGER_L, width_bending=FINGER_T, height=h, bump_root_side_end_from_root=round(a, 2)),
               engagement_past_inner_wall_mm=ENG, v17_engagement_mm=0.5, bump_protrusion_from_finger_edge_mm=round(ENG - U_F, 3),
               bump_length_mm=BUMP_W, holding_flank_deg_to_pull=round(FLANK_DEG, 1), lead_in_deg_to_push=round(float(np.degrees(np.arctan(ta_in))), 1),
               radial_play_mm=0.0, z_play_mm=0.0, preload_into_groove_top_z_mm=PRELOAD_Z, preload_normal_mm=round(PRELOAD_N, 3),
               seated_finger_preload_deflection_mm=round(PRELOAD_U, 3),
               slot_hard_stop_mm=FINGER_GAP, bump_deflection_at_slot_stop_mm=round(d_stop, 3), stop_margin_past_engagement_mm=round(d_stop - ENG, 3),
               strain_at_full_insertion_pct=round(100 * eps(ENG), 2), strain_at_slot_stop_pct=round(100 * eps(d_stop), 2),
               strain_seated_preload_pct=round(100 * eps(PRELOAD_U), 3), limits_pct=dict(PETG=100 * EPS_PETG, PLA=100 * EPS_PLA))
    for mat, E in (("PETG", E_PETG), ("PLA", E_PLA)):
        k = 3 * E * I_ / a ** 3
        P_ = k * ENG
        res[mat] = dict(E_MPa=E, spring_rate_N_per_mm=round(k, 2), spring_force_at_engagement_N=round(P_, 1),
                        push_on_force_per_snap_N=round(P_ * (MU + ta_in) / (1 - MU * ta_in), 1),
                        pull_off_force_per_snap_N=round(P_ * (MU + ta_out) / (1 - MU * ta_out), 1),
                        seated_pull_of_cover_onto_wall_per_snap_N=round(k * PRELOAD_U * ta_out, 2),
                        ok=bool(max(eps(ENG), eps(d_stop)) <= (EPS_PETG if mat == "PETG" else EPS_PLA)))
    # v17 for comparison (same formulas): finger 20 x 3.0, load at the bump centre a = 16.5, 0.5 engagement, 32 deg both ways
    k17 = 3 * E_PETG * (h * 3.0 ** 3 / 12) / 16.5 ** 3
    res["v17_PETG_pull_off_per_snap_N"] = round(k17 * 0.5 * (MU + 0.625) / (1 - MU * 0.625), 1)
    res["note"] = ("strain is geometric (the same for PLA and PETG); PLA is ~1.75x stiffer, so it clicks / pulls off harder. Seated, each bump "
                   "presses on the groove's chamfered top (preload), pulling the cover rim onto the wall: no play.")
    return res


def clip_numbers_v18():
    n = P15.clip_numbers()
    n["v18"] = dict(engagement_mm=P15.ENGAGE, v17_engagement_mm=_V17["ENGAGE"], tip_below_outer_surface_mm=round(P15.P6.WALL_T - P15.ENGAGE, 2),
                    lead_in_deg=round(P15.LEAD_DEG, 1), v17_lead_in_deg=_V17["LEAD_DEG"], ledge_chamfer=P15.LEDGE_CHAMFER,
                    flat_ledge_over_air_mm=round(P15.ENGAGE + PLATE_CLR - P15.LEDGE_CHAMFER, 2), CLIP_L=P15.CLIP_L, SLOT_G=P15.SLOT_G, STOP_G=P15.STOP_G,
                    PLA_strain_same_pct=[n["strain_at_engagement_pct"], n["strain_at_stop_pct"]],
                    PLA_push_on_force_per_clip_N=round(n["push_on_force_per_clip_N"] * E_PLA / E_PETG, 1),
                    PLA_release_press_per_tooth_N=round(n["release_press_per_tooth_N"] * E_PLA / E_PETG, 1),
                    tooth_z=[round(P15.TOOTH_Z0, 3), P15.HOLD_Z], window_z_unchanged=[round(P15.WIN_BOT_Z, 3), P15.WIN_TOP_Z])
    return n


# ---- hook into the chain
P16.snap_geom = snap_geom
REF_LOG = json.loads((REF_OUT / "build_log.json").read_text())
if BASE == "v17":
    import pinrose_v17 as P17
    assert len(TYPES) == 9

    def snap_place_v18(in1, tn, F, side_name, chans_tn):
        """v18: the bump goes exactly where that type's EXISTING v17 groove is (cover unchanged); clearances reported."""
        from shapely.ops import unary_union
        ys = REF_LOG["types"][tn]["arc_snaps"][side_name]["y"]
        ends, _, _ = P14.end_data(F, tn)
        rel = unary_union([P14.relief_plan(r) for r in ends.values()])
        notch = unary_union([r["E"].notch_plan() for r in ends.values()])
        cz = unary_union([P15.clip_from_json(c)["zone"] for c in chans_tn["clips"].values()])
        s = snap_geom(in1, float(ys))[side_name]
        dd = dict(relief=s["zone"].distance(rel), notch=s["zone"].distance(notch), clip=s["zone"].distance(cz), gate=s["zone"].distance(P14.gate_plan()))
        return float(ys), s, {k: round(v, 2) for k, v in dd.items()}
    P17.snap_place = snap_place_v18
else:
    for _k in list(TYPES):
        if _k != "m40":
            TYPES.pop(_k)
if os.environ.get("V18_TY"):
    for _k in list(TYPES):
        if _k not in os.environ["V18_TY"].split():
            TYPES.pop(_k)


def build():
    if BASE == "v17":
        parts, ph, M, covers, brackets, chans, F, log, outl = P17.build()
    else:
        parts, ph, M, covers, brackets, chans, F, log, outl = P16.build()
        for tn in TYPES:            # v16 log: per-type snaps live under arc_snaps without y
            for sd, v in log["types"][tn]["arc_snaps"].items():
                v["y"] = log["arc_snaps"]["y"]
    in1 = outl[3]
    worst = None
    for tn in TYPES:
        for sd, v in log["types"][tn]["arc_snaps"].items():
            if v.get("y") is None:
                continue
            s = snap_geom(in1, float(v["y"]))[sd]
            nu = snap_numbers(s["arc_len"], s["a_root_side"])
            v.update(finger_y=[round(s["y0"], 2), round(s["y1"], 2)], finger_arc_length_mm=round(s["arc_len"], 2), bump_root_side_end_from_root_mm=round(s["a_root_side"], 2),
                     strain_full_insertion_pct=nu["strain_at_full_insertion_pct"], strain_slot_stop_pct=nu["strain_at_slot_stop_pct"],
                     bump_deflection_at_stop_mm=nu["bump_deflection_at_slot_stop_mm"], PETG_pull_off_N=nu["PETG"]["pull_off_force_per_snap_N"],
                     PLA_pull_off_N=nu["PLA"]["pull_off_force_per_snap_N"])
            if worst is None or nu["strain_at_slot_stop_pct"] > worst["strain_at_slot_stop_pct"]:
                worst = dict(nu, at=f"{tn} {sd}")
    L, a, _ = tipk_at(in1, 19.25)
    log["arc_snaps"]["params"] = dict(FINGER_L_y=FINGER_L, FINGER_T=FINGER_T, FINGER_GAP=FINGER_GAP, BUMP_W=BUMP_W, ENG=ENG, END_EXTRA=END_EXTRA,
                                      PRELOAD_Z=PRELOAD_Z, RAMP=RAMP, FLANK_DEG=round(FLANK_DEG, 2), PLATE_CLR=PLATE_CLR,
                                      groove_unchanged=dict(back=G_BACK, floor_z=G_FLOOR, top_z=G_TOP, chamfer=list(G_CH), length=G_LEN),
                                      BUMP_PROFILE_u_z=np.round(BUMP_PROFILE, 3).tolist())
    log["arc_snaps"]["numbers"] = worst
    log["arc_snaps"]["numbers_v6_place"] = snap_numbers(L, a)
    log["clip_numbers"] = clip_numbers_v18()
    log["params"].update(PLATE_CLR=PLATE_CLR, ENGAGE=P15.ENGAGE, LEDGE_CHAMFER=P15.LEDGE_CHAMFER, LEAD_DEG=round(P15.LEAD_DEG, 2), CLIP_L=P15.CLIP_L,
                         SLOT_G=P15.SLOT_G, STOP_G=P15.STOP_G, TOOTH_Z=[round(P15.TOOTH_Z0, 3), P15.HOLD_Z], WIN_Z=[round(P15.WIN_BOT_Z, 3), P15.WIN_TOP_Z])
    ident = {}
    for tn in TYPES:            # covers NOT changed: the rebuilt cover must be the existing one
        ref = trimesh.load(REF_OUT / f"cover_{tn}.stl")
        ident[tn] = round(float(trimesh.boolean.difference([covers[tn], ref], engine="manifold").volume
                                + trimesh.boolean.difference([ref, covers[tn]], engine="manifold").volume), 4)
    log["v18"] = dict(base=BASE, cover_reference=REF_OUT.name, rebuilt_cover_symdiff_vs_existing_mm3=ident, types=list(TYPES),
                      note="bracket only; the covers are the existing ones (not delivered)")
    print("cover identity", ident, flush=True)
    assert max(ident.values()) < 0.01, ident
    return parts, ph, M, covers, brackets, chans, F, log, outl


def export(parts, ph, covers, brackets, chans, F, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        if n in ("cover", "bracket"):
            continue
        save(m, asm / f"{n}.stl")
    save(parts["cover"], asm / "cover_base_v6_nosnap.stl")
    for tn in TYPES:
        save(covers[tn], asm / f"cover_{tn}.stl")           # = the existing cover (reference for the checks, not delivered)
        brf, brc = brackets[tn]
        save(brc, asm / f"bracket_{tn}.stl")
        save(brf, OUT / f"pinruswall_{tn}.stl")
        ends, _, _ = P14.end_data(F, tn)
        for k, r in ends.items():
            save(P14.channel_end_mesh(r, a_out=-40.0), asm / f"channel_{tn}_{r['E'].f['front_name']}.stl")
    s = parts["strap"].copy()
    s.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    s.apply_translation(-s.bounds[0])
    save(s, asm / "motor_strap_flat.stl")
    (OUT / "chans.json").write_text(json.dumps(chans, indent=1, default=float))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, _ = build()
    export(parts, ph, covers, brackets, chans, F, log)
    for tn in TYPES:
        m = brackets[tn][1]
        print(f"bracket_{tn:4s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f}")
    print(json.dumps(log["arc_snaps"]["numbers"], indent=1, default=float))
    print(json.dumps(log["clip_numbers"], indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
