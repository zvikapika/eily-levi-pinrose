"""Pinrose unit v20 = v19 + ONE COMMON CHANNEL GAP G = 20 mm for all 9 types, OPTION B (every type centred on the gap middle).
Artist (Dec 22, after the gap study t_a39f2606 / cebe56c): prepare all walls first - every channel line cut straight with the same
20 mm gap - and choose the type at the end; option B: the Pinrose centre M sits on the gap middle for every type.

Base: v19 (2d17b47) = v17 covers + 12 x 12 square strap bosses + 6.0 x 3.1 nut slot; v18 brackets (arc snaps fill the groove,
side-clip tooth 1.4, PLATE_CLR 0.10). The v17 insertion rule is kept: centreline >= 10 and the whole 17 x 17 end face >= 5.5 inside
the real inner outline (5.0 + 0.5 hand-cut tolerance).

v20 changes (numbers from out_gap_study/final_G20_strict_v17.json, scenario B, re-checked here with the v18 clip / snap geometry):
1. ALL 9 BRACKETS: each channel end goes deeper by the study's 'deeper_than_v17' (0 .. 14.9 mm), so the bracket relief (20 wide,
   0.5 past the end face, v7 style) gets longer by the same amount. Wall screw 2 moves on the axis where a longer relief comes within
   2.0 of its countersink (v17 rule) -> y 95/95/95/95/93.25/92.75/91.5/91.75/91.5 (t0 .. +50).
2. +38 / -40 / +45 / +50: the side clip on the steep side (bracket finger + tooth AND the cover window) moves along its straight side,
   away from the deeper relief, to the nearest place that keeps the v18 clip zone >= 2.0 from both reliefs, >= 3.0 from the ends of
   the inner straight side, the arc snaps and the wire gate, and the window >= 3.0 from the notches (searched with the v18 clip:
   CLIP_L 25, slot 2.3 - the study searched with the v17 clip, 24 / 2.1).
3. COVERS: +38 / -40 / +45 / +50 = the v19 cover with that one window moved (nothing else); the other 5 covers = the v19 files
   (byte-identical copies, proven: the rebuilt v17-stage cover = the v17 file, symdiff 0).
4. One common motor strap + one ring for all (the v19 files).
Clearance rule (from the approved study): bracket relief <-> side-clip zone >= 2.0 (v18 had 3.0 = RIB_GAP; with a 20 mm common gap
p25 / m27 / p38 / m40 / p45 / p50 sit at 2.0 .. 2.7).

Run: bash scripts/run_all_v20.sh
"""
import json
import os
import shutil
import hashlib
import numpy as np
import trimesh

os.environ["V18_BASE"] = "v17"
import pinrose_v18 as P18                     # FIRST: PLATE_CLR 0.10, v18 clip + arc-snap parameters, snaps at the v17 grooves
import pinrose_v2 as V
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
import pinrose_v17 as P17
import pinrose_v19 as P19
from pinrose_v2 import save
from pinrose_v7 import side_frames
from shapely.geometry import Point, LineString
from shapely.ops import unary_union

assert P18.BASE == "v17" and P15.PLATE_CLR == 0.10 and P15.CLIP_L == 25.0 and P15.ENGAGE == 1.4
# ============================== v20 PARAMETERS ==============================
G = 20.0                                      # common gap between the two straight-cut channel end faces
SCEN = "B"                                    # every type centred (M on the gap middle)
CLIP_REL_MIN = 2.0                            # side-clip zone <-> bracket relief (study rule)
CLIP_STRAIGHT_MIN = 3.0                       # clip zone <-> end of the inner straight side (v18 check)
CLIP_SNAP_MIN = 3.0                           # clip zone <-> arc-snap zone / wire gate
WIN_NOTCH_MIN = 3.0                           # window <-> notch (v18 check)
SCREW2_B = dict(t0=95.0, p12=95.0, m14=95.0, p25=95.0, m27=93.25, p38=92.75, m40=91.5, p45=91.75, p50=91.5)   # card, B column
MOVED_TYPES = ("p38", "m40", "p45", "p50")
# ============================================================================
HERE = V.HERE
OUT = HERE / "out_v20"
OUT.mkdir(exist_ok=True)
GAPJ = json.loads((HERE / "out_gap_study" / "final_G20_strict_v17.json").read_text())
assert GAPJ["G"] == G and GAPJ["ALL_OK_B"]
TYPES = list(P15.TYPES)
LABEL = P15.LABEL
assert TYPES == P19.TYPES
CJ17 = json.loads((HERE / "out_v17" / "chans.json").read_text())
REF19 = HERE / "out_v19"
DEEPER = {tn: {sd: float(GAPJ["types"][tn][SCEN]["sides"][sd]["deeper_than_v17"]) for sd in ("left", "right")} for tn in TYPES}
M_OFF = {tn: float(GAPJ["types"][tn][SCEN]["g"]) for tn in TYPES}
STUDY_MOVE = {tn: {sd: m for sd, m in (GAPJ["types"][tn][SCEN]["clips_moved"] or {}).items() if m} for tn in TYPES}
assert sorted(t for t in TYPES if STUDY_MOVE[t]) == sorted(MOVED_TYPES)

# ---- 1. channel ends: the v17 rule end + the study's extra depth (same line through M, same notches)
_end_data17 = P17.end_data_v17
CUR = dict(tn=None)


def end_data_v20(F, tn):
    CUR["tn"] = tn
    res, q, d = _end_data17(F, tn)
    for r in res.values():
        sd = r["E"].f["front_name"]
        r["a_end_v17"] = r["a_end"]
        r["a_end"] = r["a_end"] + DEEPER[tn][sd]
        r["deeper_than_v17"] = DEEPER[tn][sd]
    return res, q, d


P14.end_data = end_data_v20
P17.end_data_v17 = end_data_v20               # opening_report + every later caller use the v20 ends

# ---- 2. side clips: v17 place, or (steep side of the 4 types) the nearest clear place for the v18 clip
_clip_geom = P15.clip_geom
IN1, OUT1 = P17.IN1, P17.OUT1
FK = side_frames(OUT1, IN1)
GATE = P14.gate_plan()


def _frame(sd):
    k = next(k for k, ff in FK.items() if ff["front_name"] == sd)
    return k, FK[k]


_CACHE = {}


def snap_zones(tn):
    if ("sz", tn) not in _CACHE:
        BL17 = P18.REF_LOG["types"][tn]["arc_snaps"]
        _CACHE[("sz", tn)] = unary_union([P18.snap_geom(IN1, float(v["y"]))[sd]["zone"] for sd, v in BL17.items() if v.get("y") is not None])
    return _CACHE[("sz", tn)]


def reliefs(tn):
    if ("rel", tn) not in _CACHE:
        ends, _, _ = end_data_v20(FK, tn)
        _CACHE[("rel", tn)] = ([P14.relief_plan(r) for r in ends.values()], unary_union([r["E"].notch_plan() for r in ends.values()]))
    return _CACHE[("rel", tn)]


def clip_report(tn, sd, s_c, sgn):
    k, f = _frame(sd)
    g = _clip_geom(f, s_c, sgn)
    rels, notch = reliefs(tn)
    si = sorted(float(np.dot(np.asarray(p_) - f["p_in"], f["t"])) for p_ in P14.inner_straight(IN1)[k])
    zs = sorted([g["s_root"], g["s_end"]])
    return g, dict(zone_to_reliefs=round(min(g["zone"].distance(r) for r in rels), 3), window_to_notch=round(g["window"].distance(notch), 3),
                   zone_margin_straight=round(min(zs[0] - si[0], si[1] - zs[1]), 3), zone_to_snaps=round(g["zone"].distance(snap_zones(tn)), 3),
                   zone_to_gate=round(g["zone"].distance(GATE), 3),
                   window_centre_y=round(float((np.asarray(f["p_in"]) + np.asarray(f["t"]) * s_c)[1]), 3))


def clip_ok(x):
    return (x["zone_to_reliefs"] >= CLIP_REL_MIN and x["zone_margin_straight"] >= CLIP_STRAIGHT_MIN and x["zone_to_snaps"] >= CLIP_SNAP_MIN
            and x["zone_to_gate"] >= CLIP_SNAP_MIN and x["window_to_notch"] >= WIN_NOTCH_MIN)


def relocate(tn, sd):
    """nearest (to the v17 place) clear place, 0.05 steps, both root directions."""
    c = CJ17[tn]["clips"][sd]
    k, f = _frame(sd)
    si = sorted(float(np.dot(np.asarray(p_) - f["p_in"], f["t"])) for p_ in P14.inner_straight(IN1)[k])
    best = None
    for s_c in np.arange(si[0], si[1] + 1e-6, 0.05):
        for sgn in (1, -1):
            dd = abs(float(s_c) - c["s_c"])
            if best is not None and dd >= best[0]:
                continue
            _, x = clip_report(tn, sd, float(s_c), sgn)
            if clip_ok(x):
                best = (dd, round(float(s_c), 3), sgn, x)
    assert best is not None, (tn, sd)
    return best


CLIPS20 = {}
for _tn in TYPES:
    CLIPS20[_tn] = {}
    for _sd in ("left", "right"):
        c = CJ17[_tn]["clips"][_sd]
        if _sd in STUDY_MOVE[_tn]:
            dd, s_c, sgn, x = relocate(_tn, _sd)
            CLIPS20[_tn][_sd] = dict(moved=True, s_c_v17=c["s_c"], sgn_v17=c["sgn"], s_c=s_c, sgn=sgn, moved_mm=round(dd, 2),
                                     study=dict(s_c=STUDY_MOVE[_tn][_sd]["s_c_new"], moved_mm=STUDY_MOVE[_tn][_sd]["moved_mm"]), report=x)
        else:
            _, x = clip_report(_tn, _sd, c["s_c"], c["sgn"])
            CLIPS20[_tn][_sd] = dict(moved=False, s_c_v17=c["s_c"], sgn_v17=c["sgn"], s_c=c["s_c"], sgn=c["sgn"], moved_mm=0.0, report=x)


def clip_geom_v20(f, s_c, sgn):
    """in the type loop of the v17 build (frame dict with front_name): the v20 clip place for (type, side), whatever piece the
    rib logic picked; elsewhere (clip_from_json etc.) unchanged."""
    if isinstance(f, dict) and "front_name" in f and CUR["tn"] in CLIPS20:
        c = CLIPS20[CUR["tn"]][f["front_name"]]
        return _clip_geom(f, c["s_c"], c["sgn"])
    return _clip_geom(f, s_c, sgn)


P15.clip_geom = clip_geom_v20


# ---- 3. build (= pinrose_v18.build without its 'covers unchanged' assertion: 4 covers change here, at one window each)
def build():
    parts, ph, M, covers, brackets, chans, F, log, outl = P17.build()
    in1 = outl[3]
    worst = None
    for tn in TYPES:
        for sd, v in log["types"][tn]["arc_snaps"].items():
            if v.get("y") is None:
                continue
            s = P18.snap_geom(in1, float(v["y"]))[sd]
            nu = P18.snap_numbers(s["arc_len"], s["a_root_side"])
            v.update(finger_y=[round(s["y0"], 2), round(s["y1"], 2)], finger_arc_length_mm=round(s["arc_len"], 2), bump_root_side_end_from_root_mm=round(s["a_root_side"], 2),
                     strain_full_insertion_pct=nu["strain_at_full_insertion_pct"], strain_slot_stop_pct=nu["strain_at_slot_stop_pct"],
                     bump_deflection_at_stop_mm=nu["bump_deflection_at_slot_stop_mm"], PETG_pull_off_N=nu["PETG"]["pull_off_force_per_snap_N"],
                     PLA_pull_off_N=nu["PLA"]["pull_off_force_per_snap_N"])
            if worst is None or nu["strain_at_slot_stop_pct"] > worst["strain_at_slot_stop_pct"]:
                worst = dict(nu, at=f"{tn} {sd}")
    L, a, _ = P18.tipk_at(in1, 19.25)
    log["arc_snaps"]["params"] = dict(FINGER_L_y=P18.FINGER_L, FINGER_T=P18.FINGER_T, FINGER_GAP=P18.FINGER_GAP, BUMP_W=P18.BUMP_W, ENG=P18.ENG,
                                      END_EXTRA=P18.END_EXTRA, PRELOAD_Z=P18.PRELOAD_Z, RAMP=P18.RAMP, FLANK_DEG=round(P18.FLANK_DEG, 2),
                                      PLATE_CLR=P18.PLATE_CLR, BUMP_PROFILE_u_z=np.round(P18.BUMP_PROFILE, 3).tolist())
    log["arc_snaps"]["numbers"] = worst
    log["arc_snaps"]["numbers_v6_place"] = P18.snap_numbers(L, a)
    log["clip_numbers"] = P18.clip_numbers_v18()
    log["params"].update(PLATE_CLR=P18.PLATE_CLR, ENGAGE=P15.ENGAGE, LEDGE_CHAMFER=P15.LEDGE_CHAMFER, LEAD_DEG=round(P15.LEAD_DEG, 2), CLIP_L=P15.CLIP_L,
                         SLOT_G=P15.SLOT_G, STOP_G=P15.STOP_G, TOOTH_Z=[round(P15.TOOTH_Z0, 3), P15.HOLD_Z], WIN_Z=[round(P15.WIN_BOT_Z, 3), P15.WIN_TOP_Z])
    # clip log entries that the v17 code fills from the picked rib piece: correct them for the moved clips
    for tn in TYPES:
        for sd, c in CLIPS20[tn].items():
            x = log["types"][tn]["clips"][sd]
            assert abs(chans[tn]["clips"][sd]["s_c"] - c["s_c"]) < 1e-9 and chans[tn]["clips"][sd]["sgn"] == c["sgn"], (tn, sd)
            if c["moved"]:
                g = P15.clip_from_json(chans[tn]["clips"][sd])
                ws = (c["s_c"] - P15.WIN_W / 2, c["s_c"] + P15.WIN_W / 2)
                x.update(at_piece="moved (v20)", tooth_window_centre_s=round(c["s_c"], 2), window_s=np.round(ws, 2).tolist(),
                         root_s=round(g["s_root"], 2), free_end_s=round(g["s_free"], 2),
                         root_toward=("the tip" if g["s_root"] > g["s_free"] else "the round end"),
                         window_centre_y_cover=c["report"]["window_centre_y"], window_to_notch_mm_along_wall=None,
                         window_margin_to_inner_straight_end_mm=None, v20_moved_mm=c["moved_mm"])
            x["v20"] = dict(c["report"], moved=c["moved"], moved_mm=c["moved_mm"])
    ident = {}
    for tn in TYPES:
        ref = trimesh.load(HERE / "out_v17" / f"cover_{tn}.stl")
        ident[tn] = round(float(trimesh.boolean.difference([covers[tn], ref], engine="manifold").volume
                                + trimesh.boolean.difference([ref, covers[tn]], engine="manifold").volume), 4)
    log["v20_stage_v17_cover_symdiff_vs_v17_mm3"] = ident
    print("v17-stage cover symdiff vs out_v17", ident, flush=True)
    for tn in TYPES:
        assert (ident[tn] < 0.01) == (tn not in MOVED_TYPES), (tn, ident[tn])
    return parts, ph, M, covers, brackets, chans, F, log, outl


def cover_v19_bosses(c17):
    """= pinrose_v19.build_cover on an in-memory v17-stage cover (same boss / nut-slot code)."""
    rim = P19.inner_outline(c17)
    adds, cuts = [], []
    for n, bx, yb, sy in P19.bosses():
        adds.append(P19.boss_solid(bx, yb, rim))
        cuts += P19.boss_cuts(bx, yb, sy)
    return P19.D(P19.U(c17, *adds), *cuts)


def gap_report(F, tn):
    """the straight-cut 17 x 17 channel ends of this type: gap between the end faces, gap middle vs M, insertion per side."""
    ends, q, d = end_data_v20(F, tn)
    q = np.asarray(q, float); d = np.asarray(d, float)
    t = {}
    out = dict(sides={})
    for r in ends.values():
        e = r["E"]; sd = e.f["front_name"]
        t[sd] = float(np.dot(e.P(r["a_end"], 0.0) - q, d))
        cmin = min(r["a_end"] - P17.enter_a(IN1, e.P(0.0, s_), e.din) for s_ in np.linspace(-P14.CH_W / 2, P14.CH_W / 2, 69))
        segs = all(IN1.buffer(1e-6).contains(LineString([e.P(r["a_end"] - P17.INS_MIN, s_), e.P(r["a_end"], s_)]))
                   for s_ in np.linspace(-P14.CH_W / 2, P14.CH_W / 2, 69))
        out["sides"][sd] = dict(a_end=round(r["a_end"], 3), deeper_than_v19_mm=round(r["deeper_than_v17"], 3),
                                centreline_insertion_mm=round(r["a_end"] - r["a_in_c"], 3), min_corner_insertion_mm=round(cmin, 3),
                                whole_end_face_5mm_inside=bool(segs), end_face_t_along_d=round(t[sd], 3))
    tt = sorted(t.values())
    out["gap_between_end_faces_mm"] = round(tt[1] - tt[0], 3)
    out["gap_plan_distance_mm"] = round(float(P14.channel_end_plan(ends["xneg"]).distance(P14.channel_end_plan(ends["xpos"]))), 3)
    out["gap_middle_t_from_M_mm"] = round(0.5 * (tt[0] + tt[1]), 3)
    out["M_offset_from_gap_middle_mm"] = round(abs(0.5 * (tt[0] + tt[1])), 3)
    return out


def md5(p):
    return hashlib.md5(p.read_bytes()).hexdigest()


def export(parts, ph, covers, brackets, chans, F, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        if n in ("cover", "bracket"):
            continue
        save(m, asm / f"{n}.stl")
    save(parts["cover"], asm / "cover_base_v6_nosnap.stl")
    log["v20"] = dict(G=G, scenario=SCEN, study=str(GAPJ.get("policy")), rule=GAPJ["rule"], CLIP_REL_MIN=CLIP_REL_MIN, CLIP_STRAIGHT_MIN=CLIP_STRAIGHT_MIN,
                      CLIP_SNAP_MIN=CLIP_SNAP_MIN, WIN_NOTCH_MIN=WIN_NOTCH_MIN, types={})
    for tn in TYPES:
        brf, brc = brackets[tn]
        save(brc, asm / f"bracket_{tn}.stl")
        save(brf, OUT / f"pinruswall_{tn}.stl")
        ends, _, _ = P14.end_data(F, tn)
        for k, r in ends.items():
            save(P14.channel_end_mesh(r, a_out=-40.0), asm / f"channel_{tn}_{r['E'].f['front_name']}.stl")
        c17 = save(covers[tn], asm / f"cover17stage_{tn}.stl")          # float32 reload, as the v17 file v19 started from
        if tn in MOVED_TYPES:
            c20 = save(cover_v19_bosses(c17), OUT / f"cover_{tn}.stl")
            cover_src = "v19 cover with the steep-side clip window moved (rebuilt: v17 stage + v19 bosses)"
        else:
            shutil.copyfile(REF19 / f"cover_{tn}.stl", OUT / f"cover_{tn}.stl")
            c20 = trimesh.load(OUT / f"cover_{tn}.stl")
            cover_src = "v19 file, byte-identical copy"
        save(c20, asm / f"cover_{tn}.stl")
        gr = gap_report(F, tn)
        log["v20"]["types"][tn] = dict(label=LABEL[tn], cover=cover_src, cover_md5=md5(OUT / f"cover_{tn}.stl"), cover_v19_md5=md5(REF19 / f"cover_{tn}.stl"),
                                       cover_identical_to_v19=md5(OUT / f"cover_{tn}.stl") == md5(REF19 / f"cover_{tn}.stl"),
                                       wall_screw2_y=chans[tn]["y2"], wall_screw2_y_card=SCREW2_B[tn],
                                       M_offset_study=M_OFF[tn], gap=gr, clips=CLIPS20[tn])
        print(tn, "gap", gr["gap_between_end_faces_mm"], "M off", gr["M_offset_from_gap_middle_mm"], "y2", chans[tn]["y2"],
              {sd: (c["moved_mm"], c["report"]["zone_to_reliefs"]) for sd, c in CLIPS20[tn].items()}, flush=True)
    shutil.copyfile(REF19 / "motor_strap.stl", OUT / "motor_strap.stl")
    shutil.copyfile(REF19 / "pinruso.stl", OUT / "pinruso.stl")
    s = parts["strap"].copy()
    s.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    s.apply_translation(-s.bounds[0])
    save(s, asm / "motor_strap_flat.stl")
    log["common"] = dict(motor_strap=md5(OUT / "motor_strap.stl"), motor_strap_v19=md5(REF19 / "motor_strap.stl"),
                         pinruso=md5(OUT / "pinruso.stl"), pinruso_v19=md5(REF19 / "pinruso.stl"))
    (OUT / "chans.json").write_text(json.dumps(chans, indent=1, default=float))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    print("clips v20", json.dumps({tn: {sd: (c["moved_mm"], c["s_c"], c["sgn"], c["report"]) for sd, c in v.items() if c["moved"]}
                                   for tn, v in CLIPS20.items() if tn in MOVED_TYPES}, indent=1), flush=True)
    parts, ph, M, covers, brackets, chans, F, log, _ = build()
    export(parts, ph, covers, brackets, chans, F, log)
    for tn in TYPES:
        m = brackets[tn][1]
        print(f"bracket_{tn:4s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} y2={chans[tn]['y2']}")
    print(f"done {time.time() - t:.1f}s")
