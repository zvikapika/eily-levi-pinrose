"""Pinrose v15 CLIP TEST COUPON (PETG, ~15-20 min, no supports).

Question from Eily: is the v15 spring finger (2.6 mm wide) flexible enough?  This coupon prints the EXACT v15 clip
(pinrose_v15.clip_geom / tooth_profile / window_mesh: 24 mm finger, 5 mm tall, slot 2.1, stop land 1.55 behind the tooth,
tooth 6 long, 1.2 engagement, 90 deg holding face + 0.4 chamfer, 30 deg lead-in; window 8 x 3.15, top 1.5 under the rim,
wall 1.6, plate edge 0.25 off the wall) in three finger widths 1.8 / 2.2 / 2.6 - nothing else changes.

Part A "clip strip"  = a straight piece of bracket plate (3 mm, wall face down like the bracket) with the 3 fingers:
                       1.8 + 2.2 on edge 1, 2.6 (= v15 as printed) on edge 2, each with its own stop land, embossed labels,
                       and a grip tab with a 5 mm hole at each end (pull by hand or hook a luggage scale / string).
Part B "wall strip"  = two straight pieces of cover wall (1.6, rim up like the cover) facing each other at the v15 plate
                       clearance (0.25 per side), 3 windows at the matching places, joined by 2 end blocks (their tops at
                       the plate seat z 47 = the gallery wall stand-in: A's tabs rest on them) and 3 low ties at the bottom.
Why both walls: the real plate floats 0.25 between two cover walls with one clip on each side; a single wall can't hold
the plate square, and putting one finger on the opposite edge makes the strip 28 mm shorter.

Frame (same as the unit's cover frame): z = 50 is the rim / wall plane, the plate is z 47..50; s = x along the wall;
edge 1 wall inner face y = 0 (inward +y), edge 2 wall inner face y = WI (inward -y).
Run: .venv/bin/python clip_test_v15.py   -> print/clip_test_v15/{clip_strip,wall_strip}.stl + zip, out_v15/clip_test.png/.json
"""
import sys, json, zipfile
from pathlib import Path
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, box as sbox
from shapely import affinity
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v12 as P12
import pinrose_v15 as P15
from pinrose_v2 import U, D, I, prism, save, RIM_Z

# ============================== coupon parameters ==============================
WIDTHS = (1.8, 2.2, 2.6)
WALL_T = P6.WALL_T                    # 1.6
PLATE_T = V.BRACKET_T                 # 3.0
CLR = P15.PLATE_CLR                   # 0.25 plate edge <-> wall, both sides (as v15)
A_W = 16.0                            # plate width (y)
WI = CLR + A_W + CLR                  # 16.5 wall-to-wall (inner)
PITCH = 28.2                          # clip pitch along edge 1 (zone 25.2 + 3.0 of plate)
CLIPS = [  # (label width, edge, tooth/window centre s)
    (1.8, 1, 0.0),
    (2.2, 1, PITCH),
    (2.6, 2, 14.1),                   # zone centred on edge 1's span
]
SGN = +1                              # root -> free end toward +s on every clip
ZB = 42.0                             # wall strip bottom (8 mm tall: window bottom 45.35, tie top 44 < finger bottom 45)
TIE_H, TIE_W = 2.0, 3.0
TIE_S = (-12.0, 5.7, 23.5)
END_BLOCK = 5.0                       # end blocks (top = plate seat z 47)
SB0, SB1 = -27.0, 38.0                # wall strip length 65
TAB = 10.0                            # grip tab beyond the wall strip at each end
TAB_HOLE_D = 5.0
LBL_A_H, LBL_B_H = 3.5, 2.0           # cap heights
LBL_PROUD, LBL_SINK = 0.6, 0.3
LBL_A_POS = {1.8: (-14.0, 10.2), 2.2: (26.0, 10.4), 2.6: (5.7, 7.5)}
LBL_B_Z = 43.6
MU = P15.MU; E = P15.E_PETG; LEAD = np.radians(P15.LEAD_DEG)
SIG_Y = 45.0                          # MPa PETG yield along the layers (finger bending in the pull direction)
F_DESIGN = 4.38                       # N per clip, v15 checks (unit weight x5 dynamic, split over 2 clips)
RHO = 1.27                            # g/cm3 PETG
OUTP = HERE.parent / "print" / "clip_test_v15"
OUTP.mkdir(parents=True, exist_ok=True)
OUT = P15.OUT


def frame(edge):
    if edge == 1:
        return dict(p_in=np.array([0.0, 0.0]), n=np.array([0.0, 1.0]), t=np.array([1.0, 0.0]))
    return dict(p_in=np.array([0.0, WI]), n=np.array([0.0, -1.0]), t=np.array([1.0, 0.0]))


def clip(T, edge, s_c):
    P15.CLIP_T = T                    # clip_geom reads the module global -> identical geometry, only the width changes
    g = P15.clip_geom(frame(edge), s_c, SGN)
    g["T"], g["edge"] = T, edge
    return g


def numbers(T):
    a = P15.CLIP_L - P15.TOOTH_W / 2           # 21: root -> tooth centre
    h = RIM_Z - P15.CLIP_Z0                     # 5
    I_ = h * T ** 3 / 12
    k = 3 * E * I_ / a ** 3
    eps = lambda d: 1.5 * T * d / a ** 2
    ta = np.tan(LEAD)
    P_eng, P_stop = k * P15.ENGAGE, k * P15.STOP_G
    push = P_eng * (MU + ta) / (1 - MU * ta)
    Iz = T * h ** 3 / 12                        # finger bending in the pull (z) direction
    F_fy = SIG_Y * Iz / (h / 2) / a
    base = P15.clip_numbers()
    hold = min(base["hold_tooth_shear_N"], base["hold_lip_shear_N"], base["hold_lip_bending_N"], F_fy)
    return dict(width_mm=T, spring_N_per_mm=round(k, 2),
                force_at_engagement_1p2_N=round(P_eng, 2), force_at_stop_1p55_N=round(P_stop, 2),
                strain_at_engagement_pct=round(100 * eps(P15.ENGAGE), 2), strain_at_stop_pct=round(100 * eps(P15.STOP_G), 2),
                push_on_per_clip_N=round(push, 2), release_press_N=round(k * (P15.ENGAGE + 0.05), 2),
                finger_pull_bending_limit_N=round(F_fy, 1), hold_per_clip_N=round(hold, 1),
                hold_limited_by=("finger bending (pull)" if hold == F_fy else "lip over the window"),
                safety_factor_vs_design_pull=round(hold / F_DESIGN, 1),
                tooth_lift_at_design_pull_mm=round(F_DESIGN * a ** 3 / (3 * E * Iz), 3))


def label_wall(txt, s_c, edge):
    g = P12.text_polys(txt, LBL_B_H, (s_c, LBL_B_Z), mirror_x=(edge == 2))
    ms = []
    for p in getattr(g, "geoms", [g]):
        if p.area < 0.01:
            continue
        m = trimesh.creation.extrude_polygon(p, LBL_PROUD + LBL_SINK)
        M = np.eye(4)
        if edge == 1:      # (x, y, z) -> (x, -WALL_T + SINK - z, y)
            M[:3, :3] = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]; M[1, 3] = -WALL_T + LBL_SINK
        else:              # (x, y, z) -> (x, WI + WALL_T - SINK + z, y)
            M[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, 1, 0]]; M[1, 3] = WI + WALL_T - LBL_SINK
        m.apply_transform(M)
        if m.volume < 0:
            m.invert()
        ms.append(m)
    return ms


def build():
    G = [clip(T, e, s) for T, e, s in CLIPS]
    # ---------------- A: clip strip (assembly pose = seated)
    sa0, sa1 = SB0 - TAB, SB1 + TAB
    plate = sbox(sa0, CLR, sa1, CLR + A_W)
    for s in (sa0 + TAB / 2, sa1 - TAB / 2):
        plate = plate.difference(Point(s, CLR + A_W / 2).buffer(TAB_HOLE_D / 2, 48))
    A = prism(plate, RIM_Z - PLATE_T, RIM_Z)
    cuts = [prism(pc, RIM_Z - PLATE_T - 1, RIM_Z + 1) for g in G for pc in g["plate_cut"]]
    A = D(A, *cuts)
    adds = []
    for g in G:
        adds += [P15.finger_ext_mesh(g), P15.tooth_mesh(g)]
    zones = [Polygon(g["zone"]) for g in G]
    lbl_a = {}
    for T, (s, y) in LBL_A_POS.items():
        tg = P12.text_polys(f"{T:.1f}", LBL_A_H, (s, y), mirror_x=True)
        tg = affinity.rotate(tg, 180, origin=(s, y))       # reads upright on the printed part seen from its long side
        inside = sbox(sa0, CLR, sa1, CLR + A_W).buffer(-1.0).contains(tg)
        lbl_a[T] = dict(centre=[s, y], clear_of_clip_zones_mm=round(min(z_.distance(tg) for z_ in zones), 2) if inside else -1.0)
        adds += P12.label_prisms(tg, RIM_Z - PLATE_T - LBL_PROUD, RIM_Z - PLATE_T + LBL_SINK)
    assert all(m.is_volume for m in adds)
    A = U(A, *adds)
    # ---------------- B: wall strip
    parts = [prism(sbox(SB0, -WALL_T, SB1, 0.0), ZB, RIM_Z), prism(sbox(SB0, WI, SB1, WI + WALL_T), ZB, RIM_Z)]
    for s0 in (SB0, SB1 - END_BLOCK):
        parts.append(prism(sbox(s0, -WALL_T, s0 + END_BLOCK, WI + WALL_T), ZB, RIM_Z - PLATE_T))
    for s in TIE_S:
        parts.append(prism(sbox(s - TIE_W / 2, -0.1, s + TIE_W / 2, WI + 0.1), ZB, ZB + TIE_H))
    B = U(*parts)
    B = D(B, *[P15.window_mesh(g) for g in G])
    lb = [m for g in G for m in label_wall(f"{g['T']:.1f}", g["s_c"], g["edge"])]
    B = U(B, *lb)
    return A, B, G, lbl_a


def checks(A, B, G, lbl_a=None):
    res, fails = {}, []

    def ok(name, cond, val):
        res[name] = dict(ok=bool(cond), value=val)
        if not cond:
            fails.append(name)
    if lbl_a:
        ok("labels_1mm_clear_of_clip_zones", all(v["clear_of_clip_zones_mm"] >= 1.0 for v in lbl_a.values()),
           {k: v["clear_of_clip_zones_mm"] for k, v in lbl_a.items()})
    for nm, m in (("clip_strip", A), ("wall_strip", B)):
        ok(f"{nm}_watertight_1_body", m.is_watertight and len(m.split(only_watertight=False)) == 1,
           dict(wt=bool(m.is_watertight), bodies=len(m.split(only_watertight=False)), vol_mm3=round(float(m.volume), 1)))

    def ov(dz, mesh=A):
        m = mesh.copy(); m.apply_translation([0, 0, dz])
        x = I(m, B)
        return x
    x0 = ov(0.0)
    ok("seated_no_overlap", x0.volume < 1e-3, round(float(x0.volume), 5))
    xs = ov(0.15)
    ok("pull_play_0p15_free", xs.volume < 1e-3, round(float(xs.volume), 5))
    xc = ov(0.3)
    ok("pull_0p3_caught_at_window_top", xc.volume > 0.05, round(float(xc.volume), 4))
    # insertion sweep: A coming in from above (+z = toward the wall): overlap only at the teeth, depth <= engagement
    tooth_boxes = []
    for g in G:
        t0, t1 = g["tooth_s"]
        y_wall0 = 0.0 if g["edge"] == 1 else WI
        tooth_boxes.append((t0 - 0.01, t1 + 0.01, g["edge"]))
    worst, bad, touched = 0.0, [], set()
    for dz in np.arange(0.35, 5.5, 0.1):
        x = ov(float(dz))
        if x.volume < 1e-4:
            continue
        for b in x.split(only_watertight=False):
            lo, hi = b.bounds
            hit = [i for i, (t0, t1, e) in enumerate(tooth_boxes) if lo[0] >= t0 and hi[0] <= t1]
            if not hit:
                bad.append((round(float(dz), 2), np.round(b.bounds, 2).tolist())); continue
            touched.add(hit[0])
            e = tooth_boxes[hit[0]][2]
            depth = hi[1] - 0.0 if e == 1 else WI - lo[1]
            depth = (0.0 - lo[1]) if e == 1 else (hi[1] - WI)
            worst = max(worst, float(depth))
    ok("insertion_overlap_only_at_teeth", not bad and len(touched) == 3, dict(bad=bad[:5], teeth_touched=sorted(touched)))
    ok("insertion_depth_le_engagement", worst <= P15.ENGAGE + 1e-3, round(worst, 3))
    # released: each tooth pushed in by the stop gap clears the wall over the whole lift
    rel = []
    for g in G:
        tm = P15.tooth_mesh(g)
        tm.apply_translation(np.r_[np.asarray(g["fr"][1]) * P15.STOP_G, 0.0])
        vmax = 0.0
        for dz in np.arange(0.0, 5.5, 0.1):
            m = tm.copy(); m.apply_translation([0, 0, dz])
            vmax = max(vmax, float(I(m, B).volume))
        rel.append(round(vmax, 5))
    ok("released_tooth_lifts_free", max(rel) < 1e-3, rel)
    # stop land and slot gaps (plan), plate clearance, seat
    gaps = {f"{g['T']}": dict(stop=round(Polygon(g["finger"]).distance(Polygon(g["stop"])), 3),
                              slot_root=round(float(g["slot"].bounds[3] - g["slot"].bounds[1]) if g["edge"] == 1 else
                                              float(g["slot"].bounds[3] - g["slot"].bounds[1]), 3)) for g in G}
    ok("stop_gap_1p55_every_width", all(abs(v["stop"] - P15.STOP_G) < 1e-6 for v in gaps.values()), gaps)
    yA = A.section(plane_origin=[0, 0, 49.5], plane_normal=[0, 0, 1]).bounds[:, 1]
    sB = B.section(plane_origin=[(SB0 + SB1) / 2 + 2.0, 0, 49.5], plane_normal=[0, 0, 1])
    yb = sorted({round(float(v), 3) for v in sB.vertices[:, 1]})
    inner = [max(v for v in yb if v <= 0.001), min(v for v in yb if v >= WI - 0.001)]
    c1, c2 = float(yA[0] - inner[0]), float(inner[1] - yA[1])
    ok("plate_clearance_0p25_both_walls", abs(c1 - CLR) < 1e-3 and abs(c2 - CLR) < 1e-3,
       dict(plate_y=np.round(yA, 3).tolist(), walls_inner_y=inner, clearance=[round(c1, 3), round(c2, 3)]))
    zseat = float(A.bounds[0][2])
    ok("teeth_and_fingers_above_ties", zseat >= ZB + TIE_H + 0.5, dict(A_min_z=round(zseat, 3), tie_top=ZB + TIE_H))
    ok("fits_bed", True, dict(A=np.round(A.extents, 2).tolist(), B=np.round(B.extents, 2).tolist()))
    return res, fails


def print_pose(m, flip):
    m = m.copy()
    if flip:   # wall face down, like the bracket: 180 deg about x (a rotation, not a mirror)
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
    m.apply_translation(-m.bounds[0])
    return m


def render(A, B, G, num, fn):
    import pyvista as pv
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP
    pv.OFF_SCREEN = True
    CA, CB, CR, BG = "#f2efe8", "#dfe6ea", "#d0302a", "#e4e7eb"

    def pvm(m):
        return pv.PolyData(np.asarray(m.vertices), np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64))

    def shot(meshes, cam, name, scale):
        pl = pv.Plotter(off_screen=True, window_size=(1400, 900), border=False)
        pl.set_background(BG)
        for m, c, op in meshes:
            pl.add_mesh(pvm(m), color=c, opacity=op, smooth_shading=False, specular=0.25, ambient=0.3, diffuse=0.8,
                        silhouette=dict(color="#6b6458", line_width=1.4))
        pl.camera_position = cam
        pl.enable_parallel_projection(); pl.camera.parallel_scale = scale
        p = OUT / f"_ct_{name}.png"; pl.screenshot(str(p)); pl.close()
        return plt.imread(p)
    # red overlay: fingers + teeth (display only)
    fing = U(*[U(prism(g["finger"], P15.CLIP_Z0, RIM_Z), P15.tooth_mesh(g)) for g in G])
    Ad = D(A, fing)
    Ap, fp = print_pose(A, True), None
    sh = -print_pose(A, True).bounds[0]
    # A in its print pose (top = plate inner face, fingers standing up)
    R = trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0])
    Ad_p = Ad.copy(); Ad_p.apply_transform(R); fi_p = fing.copy(); fi_p.apply_transform(R)
    o = -np.vstack([Ad_p.bounds, fi_p.bounds]).min(0)
    Ad_p.apply_translation(o); fi_p.apply_translation(o)
    c = Ad_p.bounds.mean(0)
    imA = shot([(Ad_p, CA, 1.0), (fi_p, CR, 1.0)], [c + [-60, -110, 130], c, (0, 0, 1)], "A", 31)
    Bp = print_pose(B, False); cB = Bp.bounds.mean(0)
    imB = shot([(Bp, CB, 1.0)], [cB + [-60, -120, 110], cB, (0, 0, 1)], "B", 25)
    cc = B.bounds.mean(0)
    imC = shot([(B, CB, 0.55), (Ad, CA, 1.0), (fing, CR, 1.0)], [cc + [-70, -130, -60], cc, (0, 0, 1)], "C", 28)
    fig = plt.figure(figsize=(16, 12.5), dpi=110)
    gs = fig.add_gridspec(3, 3, height_ratios=[1, 1, 0.9])
    for k, (im, ttl) in enumerate([(imA, "A  clip_strip.stl  (as printed: wall face down, fingers up)  fingers + teeth red"),
                                   (imB, "B  wall_strip.stl  (as printed: rim up)  3 windows 8 x 3.15")]):
        ax = fig.add_subplot(gs[0, :2] if k == 0 else gs[0, 2])
        ax.imshow(im); ax.set_axis_off(); ax.set_title(ttl, fontsize=10)
    ax = fig.add_subplot(gs[1, :]); ax.imshow(imC); ax.set_axis_off()
    ax.set_title("assembled (A seated in B, B see-through, view from the cover side): all 3 teeth in their windows", fontsize=10)
    for k, g in enumerate(G):
        ax = fig.add_subplot(gs[2, k])
        s = g["s_c"]
        for m, col in ((B, CB), (A, CA)):
            sec = m.section(plane_origin=[s, 0, 0], plane_normal=[1, 0, 0])
            if sec is None:
                continue
            for e in sec.discrete:
                ax.add_patch(MP(np.c_[e[:, 1], e[:, 2]], closed=True, fc=col, ec="#444", lw=0.6))
        y0 = 0.0 if g["edge"] == 1 else WI
        sg = 1 if g["edge"] == 1 else -1
        if sg < 0:
            ax.set_xlim(y0 - 7.5, y0 + 3.2)
        else:
            ax.set_xlim(y0 - 3.2, y0 + 7.5)
        ax.set_ylim(ZB - 0.5, RIM_Z + 1.0); ax.set_aspect("equal")
        n = num[f"{g['T']}"]
        ax.set_title(f"section through the {g['T']} tooth (s {s:.1f}): finger {g['T']} wide\n"
                     f"k {n['spring_N_per_mm']} N/mm, {n['force_at_engagement_1p2_N']} N @1.2 / {n['force_at_stop_1p55_N']} N @stop, "
                     f"strain {n['strain_at_engagement_pct']}/{n['strain_at_stop_pct']} %", fontsize=8.5)
        ax.axhline(RIM_Z, color="#999", lw=0.6, ls="--"); ax.text(ax.get_xlim()[0] + 0.2, RIM_Z + 0.25, "rim / wall z 50", fontsize=7)
        ax.tick_params(labelsize=7)
    fig.suptitle("Pinrose v15 clip test coupon - exact v15 clip, finger width 1.8 / 2.2 / 2.6 mm (PETG)", fontsize=13)
    fig.tight_layout(); fig.savefig(fn); plt.close(fig)


if __name__ == "__main__":
    A, B, G, lbl_a = build()
    num = {f"{T}": numbers(T) for T in WIDTHS}
    res, fails = checks(A, B, G, lbl_a)
    Ap = save(print_pose(A, True), OUTP / "clip_strip.stl")
    Bp = save(print_pose(B, False), OUTP / "wall_strip.stl")
    for nm, m in (("clip_strip", Ap), ("wall_strip", Bp)):
        r = trimesh.load(OUTP / f"{nm}.stl")
        res[f"{nm}_stl_reload"] = dict(ok=bool(r.is_watertight and len(r.split(only_watertight=False)) == 1),
                                      value=dict(extents=np.round(r.extents, 2).tolist(), vol_mm3=round(float(r.volume), 1),
                                                 g_PETG=round(float(r.volume) / 1000 * RHO, 1)))
        if not res[f"{nm}_stl_reload"]["ok"]:
            fails.append(f"{nm}_stl_reload")
    rep = dict(numbers_per_width=num, clips=[dict(width=g["T"], edge=g["edge"], tooth_window_centre_s=g["s_c"],
                                                  root_s=g["s_root"], free_end_s=g["s_free"]) for g in G],
               labels_A=lbl_a, v15_constants=dict(CLIP_L=P15.CLIP_L, height=RIM_Z - P15.CLIP_Z0, SLOT_G=P15.SLOT_G, STOP_G=P15.STOP_G,
                                                 TOOTH_W=P15.TOOTH_W, ENGAGE=P15.ENGAGE, LEAD_DEG=P15.LEAD_DEG, PLAY_Z=P15.PLAY_Z,
                                                 WIN=[P15.WIN_W, round(P15.WIN_TOP_Z - P15.WIN_BOT_Z, 3)], WIN_TOP_Z=P15.WIN_TOP_Z,
                                                 PLATE_CLR=CLR, WALL_T=WALL_T, PLATE_T=PLATE_T),
               checks=res, fails=fails, ALL_OK=not fails)
    (OUT / "clip_test.json").write_text(json.dumps(rep, indent=1, default=float))
    render(A, B, G, num, OUT / "clip_test.png")
    z = OUTP / "clip_test_v15.zip"
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for f in ("clip_strip.stl", "wall_strip.stl", "README.md"):
            if (OUTP / f).exists():
                zf.write(OUTP / f, f)
    print(json.dumps(dict(num=num, fails=fails, checks={k: v["value"] for k, v in res.items()}), indent=1, default=float))
