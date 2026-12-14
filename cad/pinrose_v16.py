"""Pinrose unit v16 = v15 + the v6 in-plane snaps at the round end restored (Eily, Dec 14: "Why is it without the small inner grippers
in the arc? I want them too.").

Everything of v15 stays (2 PETG side clips CLIP_T 2.6 + 8 x 3.2 windows, channel line through M, notches, reliefs, wall screws,
labels, straps, ring). Added back, at the v6 place (y = v6 snap_y 19.25, the widest point of the arc), both sides:
- ARC SNAP (bracket): v6 in-plane spring finger cut into the plate edge, FINGER_L 20 x FINGER_T 3 x plate 3 (printed flat, layers
  along it), slot FINGER_GAP 1.0 behind it + end cut; free end toward the tip (+y), root toward the round end - as v6.
  The v15 plate edge sits PLATE_CLR 0.25 off the wall all round, so the finger is now cut 0.25 in from the wall line (v6 was
  line-to-line) and the bump reaches BUMP_P 0.5 PAST THE COVER'S INNER WALL FACE (= the v6 engagement).
  Bump: BUMP_W 5 along the wall, ramped both ways (32 deg, the v6 slope 0.5 / 0.8): lead-in on the insertion side, release ramp on
  the pull side, so it never blocks taking the cover off (release is still: press the 2 side-clip teeth through the windows, lift;
  the arc snaps cam out). Bump top SNAP_PLAY 0.2 under the groove top (the same 0.2 play as the side clips: the clips take the
  hold, the arc snaps only keep the round end pulled in and rattle-free).
  Bump and groove are SWEPT ALONG THE REAL ARC (v6 used a straight x-z prism), so the engagement is 0.5 over the whole bump.
- GROOVE (cover): inside the wall only, GROOVE_DEPTH 0.6 into the 1.6 wall (1.0 left, nothing visible outside), z 46.5 .. 49.0,
  BUMP_W + 1 long; its top is a 40 deg chamfer (no flat ledge over air on the rim-up print).
- Nothing hangs under the finger (an under-cut below the plate is applied and its removed volume logged: 0 when nothing was there).

Run: bash scripts/run_all_v16.sh  (pinrose_v16.py -> checks_v16.py -> closure_v16.py -> render_v16.py -> step_v16.py -> print/1_unit_v16)
"""
import json
import shutil
import numpy as np
import trimesh
from shapely.geometry import box as sbox
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v15 as P15          # (importing it disables the v6 snaps inside P6.build: v16 re-adds them on the v15 parts)
from pinrose_v2 import U, D, prism, save, RIM_Z, AXIS_X, REF

# ============================== v16 PARAMETERS (arc snaps) ==============================
TYPES, COUNTS, LABEL = P15.TYPES, P15.COUNTS, P15.LABEL
FINGER_L = 20.0                 # (v6) spring length root -> free end
FINGER_T = 3.0                  # (v6) spring width in the plate plane (bending thickness)
FINGER_GAP = 1.0                # (v6) slot behind the finger (= hard stop for the finger)
BUMP_P = 0.5                    # (v6 value; NOT P6.BUMP_P: pinrose_v14 sets that module value to 0.35 on import): engagement past the cover's inner wall face
BUMP_W = 5.0                    # (v6) bump length along the wall
GROOVE_DEPTH = 0.6              # (v6) into the 1.6 wall
GROOVE_TOP_Z = 49.0             # (v6) (lip 1.0 to the rim)
GROOVE_BOT_Z = RIM_Z - V.BRACKET_T - 0.5     # 46.5 (v6)
GROOVE_CH = (0.6, 0.7)          # groove top chamfer (du, dz): 40.6 deg from vertical -> no flat ledge
SNAP_PLAY = 0.2                 # bump top <-> groove top at the wall line (= the side clips' PLAY_Z)
RAMP = 0.8 / 0.5                # dz per du of both bump ramps (v6 slope: 32 deg to the pull direction)
PLATE_CLR = P15.PLATE_CLR       # 0.25
Z_IN = RIM_Z - V.BRACKET_T      # 47 plate inner face
# bump profile (u = mm OUTWARD from the cover's inner wall face, z); the finger edge is at u = -PLATE_CLR
_U_IN = -PLATE_CLR - 0.3        # 0.3 into the finger (fuses)
_BUMP_TOP_WALL = GROOVE_TOP_Z - SNAP_PLAY                      # 48.8 bump top AT the wall line (u = 0)
_ZA = Z_IN + (BUMP_P + 0.1) * RAMP                             # lead-in ramp from (-0.1, 47) up to (0.5, 47.96)
_ZB = _BUMP_TOP_WALL - BUMP_P * RAMP                           # release ramp from (0.5, 48.0) up to (0, 48.8) ...
_ZC = _BUMP_TOP_WALL + PLATE_CLR * RAMP                        # ... continued to the finger edge (-0.25, 49.2)
BUMP_PROFILE = [(_U_IN, Z_IN), (-0.1, Z_IN), (BUMP_P, _ZA), (BUMP_P, _ZB), (-PLATE_CLR, _ZC), (_U_IN, _ZC)]
GROOVE_PROFILE = [(-0.4, GROOVE_BOT_Z), (GROOVE_DEPTH, GROOVE_BOT_Z), (GROOVE_DEPTH, GROOVE_TOP_Z - GROOVE_CH[1]),
                  (GROOVE_DEPTH - GROOVE_CH[0], GROOVE_TOP_Z), (-0.4, GROOVE_TOP_Z)]
E_PETG, MU, EPS_MAX = P15.E_PETG, P15.MU, P15.EPS_MAX
# ========================================================================================
OUT = V.HERE / "out_v16"
OUT.mkdir(exist_ok=True)
SIDE_NAME = {-1: "right", 1: "left"}      # x < axis = 'right' seen from the room (as the v15 side frames)


def wall_curve(in1, side, y0, y1, n=41):
    """points on the cover's inner wall (x(y) at the given side) + outward unit normals."""
    ys = np.linspace(y0, y1, n)
    xs = np.array([V.half_width(in1, y)[0 if side < 0 else 1] for y in ys])
    Pt = np.c_[xs, ys]
    T = np.gradient(Pt, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.c_[T[:, 1], -T[:, 0]]
    if np.mean(N[:, 0]) * side < 0:
        N = -N
    return Pt, N


def sweep(Pt, N, prof):
    """convex (u, z) profile swept along the wall curve -> watertight trimesh."""
    prof = np.asarray(prof, float)
    k, m = len(prof), len(Pt)
    verts = np.vstack([np.c_[p + np.outer(prof[:, 0], nrm), prof[:, 1]] for p, nrm in zip(Pt, N)])
    faces = []
    for i in range(m - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            c, d = a + k, b + k
            faces += [[a, b, d], [a, d, c]]
    for j in range(1, k - 1):
        faces.append([0, j + 1, j])
        o = (m - 1) * k
        faces.append([o, o + j, o + j + 1])
    msh = trimesh.Trimesh(verts, np.asarray(faces), process=True)
    msh.fix_normals()
    if msh.volume < 0:
        msh.invert()
    assert msh.is_watertight and msh.is_volume, "sweep not a volume"
    return msh


def snap_geom(in1, ys):
    """cover-frame tools for both arc snaps at y = ys (v6 layout, plate edge PLATE_CLR off the wall)."""
    y1 = ys + BUMP_W / 2 + 1.0          # free end just past the bump (v6)
    y0 = y1 - FINGER_L                  # root (toward the round end)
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
        Pb, Nb = wall_curve(in1, sx, ys - BUMP_W / 2, ys + BUMP_W / 2)
        Pg, Ng = wall_curve(in1, sx, ys - BUMP_W / 2 - 0.5, ys + BUMP_W / 2 + 0.5)
        polys = lambda g: [q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 0.01]
        cuts = [prism(q, Z_IN - 1.0, RIM_Z + 1.0) for q in polys(slot.union(endc))]
        under_cuts = [prism(q, Z_IN - 30.0, Z_IN) for q in polys(under)]
        bad = [m.bounds.round(1).tolist() for m in cuts + under_cuts if not m.is_volume]
        assert not bad, ("snap tools not volumes", bad)
        out[SIDE_NAME[sx]] = dict(side=sx, y0=y0, y1=y1, ys=ys, slot=slot, endcut=endc, finger=finger, zone=zone, under=under,
                                  cuts=cuts, under_cuts=under_cuts, bump=sweep(Pb, Nb, BUMP_PROFILE), groove=sweep(Pg, Ng, GROOVE_PROFILE),
                                  wall_pt=Pb[len(Pb) // 2], wall_n=Nb[len(Nb) // 2])
    return out


def snap_numbers():
    """cantilever (root -> bump centre a), PETG; both ramps 32 deg -> push-on and pull-off forces are the same."""
    a = FINGER_L - (1.0 + BUMP_W / 2)
    h = V.BRACKET_T
    I_ = h * FINGER_T ** 3 / 12
    k = 3 * E_PETG * I_ / a ** 3
    ta = 1.0 / RAMP
    d = BUMP_P                                                 # finger deflection to clear the wall = engagement
    P_ = k * d
    W_ = P_ * (MU + ta) / (1 - MU * ta)
    tip = lambda dd: dd * (1 + 1.5 * (FINGER_L - a) / a)
    d_stop = FINGER_GAP / (1 + 1.5 * (FINGER_L - a) / a)      # bump deflection when the free end touches the slot side
    eps = lambda dd: 1.5 * FINGER_T * dd / a ** 2
    return dict(finger_mm=dict(length=FINGER_L, width_bending=FINGER_T, height=h, bump_centre_from_root=a),
                material="PETG", E_MPa=E_PETG, engagement_past_inner_wall_mm=BUMP_P, bump_protrusion_from_finger_edge_mm=BUMP_P + PLATE_CLR,
                ramp_deg_to_pull=round(float(np.degrees(np.arctan(ta))), 1), slot_mm=FINGER_GAP,
                strain_at_engagement_pct=round(100 * eps(d), 2), bump_deflection_at_slot_stop_mm=round(d_stop, 2),
                strain_at_slot_stop_pct=round(100 * eps(d_stop), 2), tip_deflection_at_engagement_mm=round(tip(d), 2),
                spring_rate_N_per_mm=round(k, 2), spring_force_at_engagement_N=round(P_, 1),
                push_on_force_per_snap_N=round(W_, 1), pull_off_force_per_snap_N=round(W_, 1),
                note="ramped both ways: the arc snaps never block release; with both side clips pressed, lifting the cover needs ~2 x pull_off")


def build():
    parts, ph, M, covers, brackets, chans, F, log, outl = P15.build()
    out0, in0, out1, in1 = outl
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    ys = float(log["v6_snaps_removed_at_y"])
    SN = snap_geom(in1, ys)
    log.pop("v6_snaps_removed_at_y")
    log["arc_snaps"] = dict(y=ys, place="v6 snap place: widest point of the arc, both sides",
                            params=dict(FINGER_L=FINGER_L, FINGER_T=FINGER_T, FINGER_GAP=FINGER_GAP, BUMP_P=BUMP_P, BUMP_W=BUMP_W,
                                        GROOVE_DEPTH=GROOVE_DEPTH, GROOVE_Z=[GROOVE_BOT_Z, GROOVE_TOP_Z], GROOVE_CHAMFER_du_dz=list(GROOVE_CH),
                                        SNAP_PLAY=SNAP_PLAY, BUMP_PROFILE_u_z=np.round(BUMP_PROFILE, 3).tolist(),
                                        GROOVE_PROFILE_u_z=np.round(GROOVE_PROFILE, 3).tolist()),
                            numbers=snap_numbers(),
                            sides={k: dict(finger_y=[round(s["y0"], 2), round(s["y1"], 2)], wall_point_at_bump_centre=np.round(s["wall_pt"], 3).tolist())
                                   for k, s in SN.items()})
    gate = P15.P14.gate_plan()
    for tn in TYPES:
        brf, brc = brackets[tn]
        under_tools = [m for s in SN.values() for m in s["under_cuts"]]
        removed = sum(float(V.I(brc, m).volume) if len(V.I(brc, m).faces) else 0.0 for m in under_tools)
        brf2 = D(brf, *[tf(m) for s in SN.values() for m in s["cuts"] + s["under_cuts"]])
        brf2 = U(brf2, *[tf(s["bump"]) for s in SN.values()])
        bb = brf2.split(only_watertight=False)
        dropped = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
        brf2 = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
        brc2 = brf2.copy(); brc2.apply_transform(M)
        brackets[tn] = (brf2, brc2)
        covers[tn] = D(covers[tn], *[s["groove"] for s in SN.values()])
        ty = log["types"][tn]
        cz = {sd: P15.clip_from_json(c)["zone"] for sd, c in chans[tn]["clips"].items()}
        cw = {sd: P15.clip_from_json(c)["window"] for sd, c in chans[tn]["clips"].items()}
        ends, _, _ = P15.P14.end_data(F, tn)
        rel = [P15.P14.relief_plan(r) for r in ends.values()]
        notch = [r["E"].notch_plan() for r in ends.values()]
        ty["arc_snaps"] = {k: dict(
            zone_to_nearest_side_clip_zone_mm=round(min(s["zone"].distance(z) for z in cz.values()), 2),
            groove_to_nearest_window_mm=round(min(s["zone"].distance(w) for w in cw.values()), 2),
            zone_to_relief_mm=round(min(s["zone"].distance(r) for r in rel), 2),
            zone_to_notch_mm=round(min(s["zone"].distance(n_) for n_ in notch), 2),
            zone_to_wire_gate_mm=round(s["zone"].distance(gate), 2)) for k, s in SN.items()}
        ty["arc_snaps_under_cut_removed_mm3"] = round(removed, 3)
        ty["bracket_islands_dropped_mm3_after_snaps"] = dropped
        ty["closure"] = "2 printed in-plane side clips (one per straight side) into 2 windows + 2 arc snaps (round end) into inner grooves; no screws"
        print(tn, "snaps", ty["arc_snaps"], "under-cut removed", ty["arc_snaps_under_cut_removed_mm3"], flush=True)
    return parts, ph, M, covers, brackets, chans, F, log, outl


def export(parts, ph, covers, brackets, chans, F, log):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        if n in ("cover", "bracket"):
            continue
        save(m, asm / f"{n}.stl")
    save(parts["cover"], asm / "cover_base_v6_nosnap.stl")
    for tn in TYPES:
        save(covers[tn], asm / f"cover_{tn}.stl")
        save(covers[tn], OUT / f"cover_{tn}.stl")
        brf, brc = brackets[tn]
        save(brc, asm / f"bracket_{tn}.stl")
        save(brf, OUT / f"pinruswall_{tn}.stl")
        ends, _, _ = P15.P14.end_data(F, tn)
        for k, r in ends.items():
            save(P15.P14.channel_end_mesh(r, a_out=-40.0), asm / f"channel_{tn}_{r['E'].f['front_name']}.stl")
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    s = parts["strap"].copy()
    s.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    s.apply_translation(-s.bounds[0])
    save(s, OUT / "motor_strap_v16.stl")
    (OUT / "chans.json").write_text(json.dumps(chans, indent=1, default=float))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


def outlines():
    cov, _br, _ = V.load_refs()
    o0, i0 = P6.shell_outlines(cov)
    _, in1 = P6.grow(o0, i0)
    return in1, in1.buffer(P6.WALL_T, 64)


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, _ = build()
    export(parts, ph, covers, brackets, chans, F, log)
    for tn in TYPES:
        for n, m in ((f"cover_{tn}", covers[tn]), (f"bracket_{tn}", brackets[tn][1])):
            print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps(log["arc_snaps"], indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
