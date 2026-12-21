"""Renders for Pinrose v18 = BRACKET-ONLY grip update (covers unchanged). Close-ups use the m40 TEST SAMPLE: the v18 m40 bracket made for
the v16 cover_m40 she already printed (out_v18_m40_for_v16_cover); the all-9 view uses the 9-type set (out_v18, for the v17 covers).
 arc_snap_closeup_m40     (a) 3D cut through the bump centre, seated  (b) section through the bump centre, v18 vs v17 bump  (c) plan section
 arc_snap_click_m40       section through the bump centre: arriving / passing the wall (finger pushed in 0.6) / clicked (preloaded)
 side_clip_closeup_m40    section through the tooth centre: v18 tooth 1.4 in the (unchanged) window vs v17 1.2; released (pressed to the stop)
 print_orientation_m40    the bracket as printed (wall face down): sections through the arc bump and the side tooth with every downward face
                          coloured by its angle from vertical (green <= 45, red > 45) + 3D close-ups with the same colouring
 front_all9               all 9 types from the room, cover see-through, side clips red, arc snaps blue
"""
import sys, json
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.path import Path as MPath
from matplotlib.patches import PathPatch
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
from shapely import affinity
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v18 as P18          # FIRST (PLATE_CLR 0.10 + v18 clip / snap parameters), base v17
import pinrose_v15 as P15
import pinrose_v16 as P16

pv.OFF_SCREEN = True
O = P18.OUT; A = O / "asm"
OS = P.HERE / "out_v18_m40_for_v16_cover"; AS_ = OS / "asm"
TY = list(P15.TYPES)
COL = dict(cover="#f4f1ea", bracket="#d9d1c0", ring="#efe9dc")
PVC = "#ffffff"; WALL = "#b8b0a2"; CLIPC = "#d0302a"; BG = "#e4e7eb"; SNAPC = "#2f6fd0"
LAB = {tn: P15.LABEL[tn] + "°" for tn in TY}
IN1, OUT1 = P16.outlines()
BL = json.loads((O / "build_log.json").read_text()); CJ = json.loads((O / "chans.json").read_text())
BLS = json.loads((OS / "build_log.json").read_text()); CJS = json.loads((OS / "chans.json").read_text())
BL17 = json.loads((P.HERE / "out_v17" / "build_log.json").read_text())
SNN = BLS["arc_snaps"]["numbers"]; CN = BLS["clip_numbers"]
TN = "m40"
cv = trimesh.load(AS_ / f"cover_{TN}.stl"); bk = trimesh.load(AS_ / f"bracket_{TN}.stl")     # v16 cover_m40 (printed) + v18 sample bracket
kw = dict(fontsize=6.6, arrowprops=dict(arrowstyle="->", lw=0.6))


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0), sil=False):
    k_ = dict(silhouette=dict(color="#6b6458", line_width=1.6)) if sil else {}
    mm = m.copy(); mm.apply_translation(offset)
    pl.add_mesh(pvm(mm), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20, ambient=0.3, diffuse=0.8, **k_)


def text(pl, t, size=13, pos="upper_left"):
    pl.add_text(t, font_size=size, color="#222222", position=pos)


def rings_of(m, plane_o, plane_n, proj):
    s = m.section(plane_origin=plane_o, plane_normal=plane_n)
    if s is None:
        return Polygon()
    g = Polygon()
    for e_ in s.discrete:
        if len(e_) >= 4:
            g = g.symmetric_difference(Polygon(proj(e_)).buffer(0))
    return g


def patch_geom(ax, g, col, ec, lw=0.6, alpha=1.0, z=1, ls="-"):
    for poly in getattr(g, "geoms", [g]):
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        poly = orient(poly)
        verts, codes = [], []
        for ring in [poly.exterior, *poly.interiors]:
            c = np.asarray(ring.coords)
            verts += c.tolist(); codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts, codes), facecolor=col, edgecolor=ec, lw=lw, alpha=alpha, zorder=z, ls=ls))


def overhang_edges(ax, g, bed_y=None, z=5, lw=2.2, win=None):
    """colour every DOWNWARD-facing edge (plot y = print up) by its angle from vertical; returns the max angle (edges >= 0.02 mm)."""
    worst = 0.0
    for poly in getattr(g, "geoms", [g]):
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        poly = orient(poly)
        for ring in [poly.exterior, *poly.interiors]:
            c = np.asarray(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                d = b - a; Ln = np.hypot(*d)
                if Ln < 1e-4:
                    continue
                ny = -d[0] / Ln
                if ny > -1e-3:
                    continue
                if win is not None and not (win[0] <= min(a[0], b[0]) and max(a[0], b[0]) <= win[1] and win[2] <= min(a[1], b[1]) and max(a[1], b[1]) <= win[3]):
                    continue
                if bed_y is not None and abs(a[1] - bed_y) < 0.02 and abs(b[1] - bed_y) < 0.02:
                    continue
                ang = float(np.degrees(np.arcsin(min(1.0, -ny))))
                if Ln >= 0.02:
                    worst = max(worst, ang)
                ax.plot([a[0], b[0]], [a[1], b[1]], color=("#1f9a3a" if ang <= 45.5 else "#e0201a"), lw=lw, zorder=z, solid_capstyle="butt")
    return worst


def compose(fa, fb, fc_, out):
    ia = Image.open(fa).convert("RGB"); ib = Image.open(fb).convert("RGB"); ic = Image.open(fc_).convert("RGB")
    W = 1300
    ib = ib.resize((W, int(ib.height * W / ib.width)), Image.LANCZOS)
    ic = ic.resize((2 * W, int(ic.height * 2 * W / ic.width)), Image.LANCZOS)
    H1 = max(ia.height, ib.height)
    sh = Image.new("RGB", (2 * W, H1 + ic.height), "white")
    sh.paste(ia, (0, 0)); sh.paste(ib, (W, 0)); sh.paste(ic, (0, H1))
    sh = sh.resize((int(sh.width * 0.6), int(sh.height * 0.6)), Image.LANCZOS)
    sh.save(out)
    for f in (fa, fb, fc_):
        Path(f).unlink()


def cut3d(meshes, crop_M, ext, keep_n, plane_o, cam, foc, scale, title, out):
    crop = trimesh.creation.box(extents=ext); crop.apply_transform(crop_M)
    pl = pv.Plotter(off_screen=True, window_size=(1300, 1100), border=False)
    pl.set_background(BG)
    for m, col, nudge in meshes:
        mm = trimesh.boolean.intersection([m, crop], engine="manifold")
        if mm.is_empty:
            continue
        mm = trimesh.intersections.slice_mesh_plane(mm, plane_normal=keep_n, plane_origin=plane_o, cap=True)
        if nudge is not None:
            mm.apply_translation(nudge)
        if len(mm.faces):
            add(pl, mm, col)
    pl.camera_position = [cam, foc, (0, 0, 1)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = scale
    text(pl, title, 11)
    pl.screenshot(str(out)); pl.close()


# ---------------------------------------------------------------- arc snap (left side of the round end)
sd = "left"
s_ = P18.snap_geom(IN1, 19.25)[sd]
p0 = np.asarray(s_["wall_pt"]); n0 = np.asarray(s_["wall_n"]); t0 = np.array([-n0[1], n0[0]])
if t0[1] < 0:
    t0 = -t0
snapm = P.U(P.prism(s_["finger"], P18.Z_IN, P.RIM_Z), s_["bump"])
bkD = P.D(bk, snapm)
pr = lambda e_: np.c_[(e_[:, :2] - p0) @ n0, e_[:, 2]]
po = np.r_[p0, 0.0]; pn = np.r_[t0, 0.0]
gC = rings_of(cv, po, pn, pr); gB = rings_of(bk, po, pn, pr); gBm = rings_of(s_["bump"], po, pn, pr)
v17b = np.asarray(BL17["arc_snaps"]["params"]["BUMP_PROFILE_u_z"])
x = BLS["types"][TN]["arc_snaps"][sd]

c0 = np.r_[p0, 48.0]; keep_n = np.r_[-t0, 0.0]
Mb = np.eye(4); Mb[:3, 0] = np.r_[t0, 0]; Mb[:3, 1] = np.r_[n0, 0]; Mb[:3, 2] = [0, 0, 1]
if np.linalg.det(Mb[:3, :3]) < 0:
    Mb[:3, 1] = -Mb[:3, 1]
Mc = Mb.copy(); Mc[:3, 3] = c0 + keep_n * 8.0 + np.r_[-n0 * 1.3, 0.0] + np.r_[0, 0, -0.8]
fa = O / "_sc_a.png"
cut3d([(cv, COL["cover"], None), (bkD, COL["bracket"], None), (snapm, SNAPC, np.r_[-n0 * 0.02, -0.02] - keep_n * 0.02)], Mc, [18.0, 7.0, 9.0], keep_n,
      np.r_[p0, 0.0], c0 - keep_n * 100 + np.r_[-n0 * 30.0, 0.0] + np.r_[0, 0, -16.0], c0 + keep_n * 2 + np.r_[-n0 * 1.2, 0.0], 5.0,
      f"v18 arc snap (test sample {LAB[TN]}: new bracket in the v16 cover you printed - the cover is NOT changed), SEATED, cut through the\n"
      "bump centre, seen from inside. Blue = spring finger + bump; it now fills the existing groove in the cover wall. Wall at the top.", fa)

fig, ax = plt.subplots(figsize=(7.4, 5.6), dpi=200)
patch_geom(ax, gC, "#efe8d8", "#6b6458")
patch_geom(ax, gB, "#cfc4ac", "#5b5240")
patch_geom(ax, gBm, "#7fa6e6", "#1f4f9f", z=3)
ax.plot(np.r_[v17b[:, 0], v17b[0, 0]], np.r_[v17b[:, 1], v17b[0, 1]], color="#666666", lw=0.9, ls="--", zorder=6)
ax.axhline(50.0, color="#8a7f6c", lw=2.5); ax.text(-5.8, 50.45, "gallery wall (z 50)", fontsize=7, color="#5b5240")
ax.axvline(0.0, color="#999999", lw=0.4, ls=":")
ax.set_xlim(-6.0, 2.4); ax.set_ylim(44.5, 51.0); ax.set_aspect("equal"); ax.invert_yaxis()
ax.set_xlabel("mm outward from the cover's inner wall face (outside = right)"); ax.set_ylabel("z (mm from the front face)")
ax.set_title(f"v18 arc snap, section through the bump centre (seated) - cover groove unchanged.\nBump {P18.ENG:g} past the wall (v17 0.5, dashed), "
             f"no radial play, holding face {P18.FLANK_DEG:.0f}° (v17 32°) pressed {P18.PRELOAD_Z:g} into the groove top", fontsize=7)
ax.annotate("existing groove 0.6 deep\n(1.0 mm wall behind it, unchanged)", xy=(0.45, 46.9), xytext=(0.15, 45.0), **kw)
ax.annotate(f"bump fills the groove:\n{P18.ENG:g} past the wall, {P18.BUMP_W:g} long", xy=(0.4, 48.0), xytext=(-5.8, 46.0), **kw)
ax.annotate(f"holding face parallel to the groove top\n({P18.FLANK_DEG:.1f}°), small preload -> no rattle", xy=(0.2, 48.9), xytext=(-5.8, 49.4), **kw)
ax.annotate(f"spring finger {P18.FINGER_T:g} wide, {P18.PLATE_CLR:g} off the wall", xy=(-2.0, 47.6), xytext=(-5.8, 45.0), **kw)
ax.annotate("v17 bump (0.5, 32°)", xy=(-0.2, 49.15), xytext=(-2.6, 50.85), **kw)
fig.tight_layout(); fb = O / "_sc_b.png"; fig.savefig(fb); plt.close(fig)

fig, ax = plt.subplots(figsize=(8.6, 3.6), dpi=200)
zc = 0.5 * (P18._ZCB + P18._ZCT)
prp = lambda e_: np.c_[(e_[:, :2] - p0) @ t0, (e_[:, :2] - p0) @ n0]
po2 = np.r_[0, 0, zc]; pn2 = np.r_[0, 0, 1.0]
patch_geom(ax, rings_of(cv, po2, pn2, prp), "#efe8d8", "#6b6458")
patch_geom(ax, rings_of(bk, po2, pn2, prp), "#cfc4ac", "#5b5240")
patch_geom(ax, rings_of(s_["bump"], po2, pn2, prp), "#7fa6e6", "#1f4f9f", z=3)
ax.set_xlim(-24.0, 7.0); ax.set_ylim(-6.5, 2.4); ax.set_aspect("equal")
ax.set_xlabel("mm along the wall from the bump centre (+ = toward the tip)"); ax.set_ylabel("mm outward from the inner wall")
ax.set_title(f"plan section z {zc:.1f} (through the crest): finger {x['finger_arc_length_mm']:.1f} long on the arc (v17 ~20), {P18.FINGER_T:g} wide (v17 3.0); "
             f"slot {P18.FINGER_GAP:g} = hard stop; bump {P18.BUMP_W:g} long in the 6 mm groove\nstrain: full insertion {x['strain_full_insertion_pct']:.2f} %, "
             f"at the hard stop {x['strain_slot_stop_pct']:.2f} % (PETG limit 1.5 %, PLA 2 %);  pull-off per snap ~{SNN['PETG']['pull_off_force_per_snap_N']:.0f} N PETG / "
             f"~{SNN['PLA']['pull_off_force_per_snap_N']:.0f} N PLA (v17 ~{SNN['v17_PETG_pull_off_per_snap_N']:.1f} N PETG)", fontsize=6.6)
fig.tight_layout(); fc_ = O / "_sc_c.png"; fig.savefig(fc_); plt.close(fig)
compose(fa, fb, fc_, O / f"pinrose_v18_arc_snap_closeup_{TN}.png")
print("arc closeup", flush=True)

# click sequence
fig, axs = plt.subplots(1, 3, figsize=(12.0, 4.6), dpi=190)
gF = gB.intersection(Polygon([(-P18.PLATE_CLR - P18.FINGER_T - 0.05, 40), (1.0, 40), (1.0, 51), (-P18.PLATE_CLR - P18.FINGER_T - 0.05, 51)]))
gRest = gB.difference(gF.buffer(0.01))
dz_pass = 49.6 - 0.5 * (P18._ZCB + P18._ZCT)
for ax, (dz_, du, ttl) in zip(axs, ((50.0 - (P18._ZLB + P18.PLATE_CLR * P18.RAMP) + 0.02, 0.0, "1. arriving: the 32° lead-in meets\nthe inner edge of the rim"),
                                    (dz_pass, -P18.ENG, f"2. passing: the finger is pushed in {P18.ENG:g} mm\n(strain {SNN['strain_at_full_insertion_pct']:.2f} %), the crest slides on the wall"),
                                    (0.0, -P18.PRELOAD_U, f"3. clicked: bump in the groove, no play;\nholding face {P18.FLANK_DEG:.0f}° pressed on the groove top"))):
    patch_geom(ax, gC, "#efe8d8", "#6b6458")
    patch_geom(ax, affinity.translate(gRest, 0, dz_), "#cfc4ac", "#5b5240", alpha=0.95)
    patch_geom(ax, affinity.translate(gF, du, dz_), "#7fa6e6", "#1f4f9f", z=3)
    patch_geom(ax, affinity.translate(gBm, du, dz_), "#7fa6e6", "#1f4f9f", z=3)
    ax.axhline(50.0 + dz_, color="#8a7f6c", lw=2.0); ax.text(-6.3, 50.0 + dz_ + 0.35, "gallery wall (bracket side)", fontsize=5.5, color="#5b5240")
    ax.set_xlim(-6.6, 2.2); ax.set_ylim(44.6, 54.0); ax.set_aspect("equal"); ax.invert_yaxis()
    ax.set_title(ttl, fontsize=7.5); ax.set_xlabel("mm outward from the inner wall", fontsize=7); ax.tick_params(labelsize=6)
axs[0].set_ylabel("z (cover frame)", fontsize=7)
fig.suptitle(f"v18 arc snap, type {LAB[TN]}: how it clicks (section through the bump centre; cover = cream, finger + bump = blue, rest of the bracket = tan "
             f"behind the {P18.FINGER_GAP:g} slot).\nThe finger is drawn shifted; really it bends about its root ~18 mm away and could go "
             f"{SNN['bump_deflection_at_slot_stop_mm'] - P18.ENG:.2f} mm further before the slot (hard stop) closes. Pull-off: the {P18.FLANK_DEG:.0f}° face cams out.", fontsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.86)); fig.savefig(O / f"pinrose_v18_arc_snap_click_{TN}.png"); plt.close(fig)
print("click", flush=True)

# ---------------------------------------------------------------- side clip (left)
g = P15.clip_from_json(CJS[TN]["clips"]["left"]); p, n, t = g["fr"]; sc = g["s_c"]
prc = lambda e_: np.c_[-((e_[:, :2] - p) @ n), e_[:, 2]]          # u outward
poc = np.r_[p + t * sc, 0.0]; pnc = np.r_[t, 0.0]
cgC = rings_of(cv, poc, pnc, prc); cgB = rings_of(bk, poc, pnc, prc); tooth = P15.tooth_mesh(g)
cgT = rings_of(tooth, poc, pnc, prc)
V = P18._V17; e17 = 0.25
z0_17 = V["TOOTH_Z0"]; tip17 = V["HOLD_Z"] - V["LEDGE_CHAMFER"]
t17 = np.array([(-(e17 + 0.3), z0_17), (-(e17 - 0.15), z0_17), (V["ENGAGE"], tip17), (V["ENGAGE"] - V["LEDGE_CHAMFER"], V["HOLD_Z"]), (-(e17 + 0.3), V["HOLD_Z"])])
fig, axs = plt.subplots(1, 2, figsize=(11.6, 5.2), dpi=190)
for ax, (du, ttl) in zip(axs, ((0.0, f"seated: tooth {P15.ENGAGE:g} past the inner wall (v17 {V['ENGAGE']:g}, dashed), tip {1.6 - P15.ENGAGE:.1f} under the outside"),
                               (-P15.STOP_G, f"released: tooth pressed in {P15.STOP_G:g} to the stop land - clears the lip by {P15.STOP_G - P15.ENGAGE:.1f}"))):
    patch_geom(ax, cgC, "#efe8d8", "#6b6458")
    gfin = cgB.intersection(Polygon([(-P15.PLATE_CLR - P15.CLIP_T - 0.05, 40), (2, 40), (2, 51), (-P15.PLATE_CLR - P15.CLIP_T - 0.05, 51)]))
    patch_geom(ax, cgB.difference(gfin.buffer(0.01)), "#cfc4ac", "#5b5240")
    patch_geom(ax, affinity.translate(gfin, du, 0), "#e08070", "#8a2a20", z=3)
    if du == 0.0:
        ax.plot(np.r_[t17[:, 0], t17[0, 0]], np.r_[t17[:, 1], t17[0, 1]], color="#555555", lw=0.9, ls="--", zorder=6)
        ax.annotate(f"window (unchanged) {P15.WIN_W:g} x {P15.WIN_TOP_Z - P15.WIN_BOT_Z:.1f}", xy=(0.9, 47.0), xytext=(-6.6, 44.2), **kw)
        ax.annotate(f"holding face 90° at z {P15.HOLD_Z:g} (same), flat {P15.ENGAGE - P15.LEDGE_CHAMFER:.1f} + 45° {P15.LEDGE_CHAMFER:g}", xy=(0.4, 48.3), xytext=(-6.6, 50.9), **kw)
        ax.annotate(f"lead-in {P15.LEAD_DEG:.0f}° (v17 30°)", xy=(0.6, 46.7), xytext=(1.0, 44.2), **kw)
    ax.axhline(50.0, color="#8a7f6c", lw=2.0)
    ax.axvline(0.0, color="#999999", lw=0.4, ls=":"); ax.axvline(1.6, color="#999999", lw=0.4, ls=":")
    ax.set_xlim(-6.8, 3.0); ax.set_ylim(43.8, 51.2); ax.set_aspect("equal"); ax.invert_yaxis()
    ax.set_title(ttl, fontsize=7.5); ax.set_xlabel("mm outward from the cover's inner wall face (dotted: inner / outer face)", fontsize=7)
axs[0].set_ylabel("z (mm from the front face)", fontsize=7)
fig.suptitle(f"v18 side clip, type {LAB[TN]} left, section through the tooth centre (cover = cream, finger + tooth = red). Finger {P15.CLIP_L:g} long "
             f"(v17 24), {P15.CLIP_T:g} wide; strain {CN['strain_at_engagement_pct']:.2f} % at {P15.ENGAGE:g}, {CN['strain_at_stop_pct']:.2f} % at the stop "
             f"(PETG 1.5 %, PLA 2 %).\nPress the tooth through the window with a fingertip or a pen: ~{CN['release_press_per_tooth_N']:.0f} N (PETG), "
             f"~{CN['v18']['PLA_release_press_per_tooth_N']:.0f} N (PLA).", fontsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.9)); fig.savefig(O / f"pinrose_v18_side_clip_closeup_{TN}.png"); plt.close(fig)
print("clip", flush=True)

# ---------------------------------------------------------------- print orientation (bracket: wall face down)
fB = lambda gg: affinity.scale(affinity.translate(gg, 0, -P.RIM_Z), 1.0, -1.0, origin=(0, 0))
fig, axs = plt.subplots(1, 2, figsize=(12.4, 5.4), dpi=190)
ax = axs[0]
gBp = fB(gB)
patch_geom(ax, gBp, "#cfc4ac", "#5b5240"); patch_geom(ax, fB(gBm).intersection(gBp.buffer(0.001)), "#7fa6e6", "#1f4f9f", z=3)
wB = overhang_edges(ax, gBp, bed_y=0.0, win=(-6.0, 1.6, -0.6, 7.0))
ax.axhspan(-0.6, 0.0, color="#555555"); ax.text(-5.6, -0.45, "print bed (the bracket's wall face)", fontsize=6.5, color="white")
ax.set_xlim(-6.0, 1.6); ax.set_ylim(-0.6, 6.0); ax.set_aspect("equal")
ax.set_xlabel("mm outward (toward the cover wall)"); ax.set_ylabel("print height (mm)")
ax.set_title(f"ARC BUMP as printed, section through its centre.\nDownward faces: green <= 45° from vertical, red more. Steepest: {wB:.1f}°", fontsize=7.5)
ax.annotate(f"holding face faces the bed at {P18.FLANK_DEG:.1f}°\n-> no support", xy=(0.25, 1.1), xytext=(-5.6, 2.6), **kw)
ax.annotate("lead-in faces up", xy=(0.2, 3.1), xytext=(-5.6, 5.0), **kw)
ax = axs[1]
cgBp = fB(cgB)
patch_geom(ax, cgBp, "#cfc4ac", "#5b5240"); patch_geom(ax, fB(cgT).intersection(cgBp.buffer(0.001)), "#e08070", "#8a2a20", z=3)
wT = overhang_edges(ax, cgBp, bed_y=0.0, win=(-6.0, 2.0, -0.6, 7.5))
ax.axhspan(-0.6, 0.0, color="#555555")
ax.set_xlim(-6.0, 2.0); ax.set_ylim(-0.6, 7.0); ax.set_aspect("equal")
ax.set_xlabel("mm outward (toward the cover wall)"); ax.set_ylabel("print height (mm)")
ax.set_title(f"SIDE-CLIP TOOTH as printed, section through its centre. Steepest: {wT:.1f}°\n(red = the short flat ledge under the holding face, "
             f"{P15.ENGAGE + P15.PLATE_CLR - P15.LEDGE_CHAMFER:.1f} mm over air - prints as a short bridge, as in v15-v17)", fontsize=7.5)
ax.annotate(f"45° chamfer {P15.LEDGE_CHAMFER:g}", xy=(1.2, 1.9), xytext=(-5.6, 0.6), **kw)
fig.tight_layout(); f1 = O / "_po_a.png"; fig.savefig(f1); plt.close(fig)


def angle_scalars(m, up):
    nz = m.face_normals @ up
    ang = np.degrees(np.arcsin(np.clip(-nz, 0, 1)))
    s = np.zeros(len(m.faces)); s[(nz < -1e-3)] = 1; s[(nz < -1e-3) & (ang > 45.5)] = 2
    return s


files = []
up = np.array([0, 0, -1.0])
for name, cen, tt, nn in (("arc bump", np.r_[p0, 47.5], t0, n0), ("side tooth", np.r_[p + t * sc, 47.0], t, -n)):
    Mq = np.eye(4); Mq[:3, 0] = np.r_[tt, 0]; Mq[:3, 1] = np.r_[nn, 0]; Mq[:3, 2] = [0, 0, 1]
    if np.linalg.det(Mq[:3, :3]) < 0:
        Mq[:3, 1] = -Mq[:3, 1]
    Mq[:3, 3] = cen + np.r_[-nn * 2.0, 0.0]
    cr = trimesh.creation.box(extents=[12.0, 8.0, 10.0]); cr.apply_transform(Mq)
    mm = trimesh.boolean.intersection([bk, cr], engine="manifold")
    sc_ = angle_scalars(mm, up)
    cc = mm.triangles_center; loc = (cc - Mq[:3, 3]) @ Mq[:3, :3]
    on_box = (np.abs(np.abs(loc[:, 0]) - 6.0) < 1e-3) | (np.abs(np.abs(loc[:, 1]) - 4.0) < 1e-3) | (np.abs(np.abs(loc[:, 2]) - 5.0) < 1e-3)
    sc_[on_box | (np.abs(cc[:, 2] - P.RIM_Z) < 1e-3)] = 0
    pm = pvm(mm); pm.cell_data["c"] = sc_
    pl = pv.Plotter(off_screen=True, window_size=(1000, 850), border=False)
    pl.set_background("#ffffff")
    pl.add_mesh(pm, scalars="c", cmap=["#d8d2c4", "#33b050", "#e0201a"], clim=[0, 2], show_scalar_bar=False, smooth_shading=False, ambient=0.35, diffuse=0.75)
    cam = cen - np.r_[tt * 30.0, 0.0] + np.r_[nn * 40.0, 0.0] - up * 22.0
    pl.camera_position = [cam, cen + np.r_[-nn * 1.0, 0.0], tuple(up)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 5.5
    big = (sc_ == 2) & (mm.area_faces > 1e-3)
    text(pl, f"BRACKET as printed (wall face down), {name}, seen from outside + below the bed level.\nDownward faces: green <= 45°, red > 45°. "
             f"Red here: {mm.area_faces[sc_ == 2].sum():.2f} mm2" + (" (the tooth's short flat ledge)" if name == "side tooth" else ""), 10)
    fn = O / f"_po_{name[:3]}.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)
ims = [Image.open(f_).convert("RGB") for f_ in files]
row = Image.new("RGB", (sum(i.width for i in ims), max(i.height for i in ims)), "white")
xx = 0
for i in ims:
    row.paste(i, (xx, 0)); xx += i.width
row.save(O / "_po_b.png")
for f_ in files:
    f_.unlink()
ims = [Image.open(f_).convert("RGB") for f_ in (f1, O / "_po_b.png")]
W = 2000
ims = [i.resize((W, int(i.height * W / i.width)), Image.LANCZOS) for i in ims]
sh = Image.new("RGB", (W, sum(i.height for i in ims)), "white"); yy = 0
for i in ims:
    sh.paste(i, (0, yy)); yy += i.height
sh = sh.resize((int(sh.width * 0.6), int(sh.height * 0.6)), Image.LANCZOS); sh.save(O / f"pinrose_v18_print_orientation_{TN}.png")
for f_ in (f1, O / "_po_b.png"):
    Path(f_).unlink()
print("print orientation", wB, wT, flush=True)

# ---------------------------------------------------------------- all 9 from the room (9-type set, v17 covers)
CLIPS = {tn: {k: P15.clip_from_json(c) for k, c in CJ[tn]["clips"].items()} for tn in TY}
imgs = []
for tn in TY:
    C_ = trimesh.load(A / f"cover_{tn}.stl"); B_ = trimesh.load(A / f"bracket_{tn}.stl"); ring = trimesh.load(A / "ring.stl")
    SN = {k: P18.snap_geom(IN1, float(v["y"]))[k] for k, v in BL["types"][tn]["arc_snaps"].items() if v["y"] is not None}
    SM = [P.U(P.prism(s["finger"], P18.Z_IN, P.RIM_Z), s["bump"]) for s in SN.values()]
    CM = [P.U(P.prism(g_["finger"], P15.CLIP_Z0, P.RIM_Z), P15.tooth_mesh(g_)) for g_ in CLIPS[tn].values()]
    d = np.asarray(CJ[tn]["d"]); d = -d if d[0] < 0 else d; nrm = np.array([-d[1], d[0]])
    foc = np.r_[C_.bounds.mean(0)[:2], 25.0]
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    w = trimesh.creation.box(extents=[460, 460, 2.0]); w.apply_translation([foc[0], foc[1], 51.0]); add(pl, w, WALL)
    for k in ("left", "right"):
        add(pl, trimesh.load(A / f"channel_{tn}_{k}.stl"), PVC, sil=True)
    add(pl, P.D(B_, *CM, *SM), COL["bracket"])
    for m in CM:
        add(pl, m, CLIPC)
    for m in SM:
        add(pl, m, SNAPC)
    add(pl, C_, COL["cover"], opacity=0.28); add(pl, ring, COL["ring"], opacity=0.5)
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 105
    text(pl, f"type {LAB[tn]}  pinruswall_{tn} (v18) in the existing v17 cover_{tn}", 18)
    text(pl, "v18 bracket only: side clips red (tooth 1.4), arc snaps blue (fill the groove)", 14, "lower_left")
    fn = O / f"_front_{tn}.png"; pl.screenshot(str(fn)); pl.close(); imgs.append(fn)
ims = [Image.open(f_).convert("RGB") for f_ in imgs]
w0, h0 = ims[0].width, ims[0].height
sh = Image.new("RGB", (w0 * 3, h0 * 3), "white")
for k, i in enumerate(ims):
    sh.paste(i, ((k % 3) * w0, (k // 3) * h0))
sh.resize((int(sh.width * 0.5), int(sh.height * 0.5)), Image.LANCZOS).save(O / "pinrose_v18_front_all9.png")
for f_ in imgs:
    f_.unlink()
print("done")
