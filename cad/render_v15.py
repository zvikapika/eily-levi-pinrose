"""Renders for Pinrose v15 (v14 + screw-free closure: one in-plane PETG clip per straight side + a window in the cover):
 front_all7      all 7 types from the room, cover SEE-THROUGH: bracket behind, the 2 clips (red) per type, channel ends + line through M
 unit_<type>     per type, one unit, no channels: front (see-through) / side on each straight side (window + tooth) / back (wall side)
 clip_closeup    type t0 left clip: 3D close-up cut through the tooth/window + section through the tooth centre + plan section z 48
 side_window     side view on a straight side: window with the tooth in it (+ 4x detail)
 exploded        type -40: ring - cover (2 windows) - motor - straps - bracket (2 clips) - channel ends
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
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v15 as P15

pv.OFF_SCREEN = True
O = P15.OUT; A = O / "asm"
TY = list(P15.TYPES)
L = {n: trimesh.load(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
C = {tn: trimesh.load(A / f"cover_{tn}.stl") for tn in TY}
B = {tn: trimesh.load(A / f"bracket_{tn}.stl") for tn in TY}
CH = {tn: [trimesh.load(A / f"channel_{tn}_{s}.stl") for s in ("left", "right")] for tn in TY}
BL = json.loads((O / "build_log.json").read_text())
CJ = json.loads((O / "chans.json").read_text())
CK = json.loads((O / "checks.json").read_text()) if (O / "checks.json").exists() else {}
CLIPS = {tn: {sd: P15.clip_from_json(c) for sd, c in CJ[tn]["clips"].items()} for tn in TY}
COL = dict(cover="#f4f1ea", bracket="#d9d1c0", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
PVC = "#ffffff"; WALL = "#b8b0a2"; CLIPC = "#d0302a"; BG = "#e4e7eb"
LAB = {tn: P15.LABEL[tn] + "°" for tn in TY}
CN = BL["clip_numbers"]


def clip_mesh(g):
    return P.U(P.prism(g["finger"], P15.CLIP_Z0, P.RIM_Z), P15.tooth_mesh(g))


CM = {tn: {sd: clip_mesh(g) for sd, g in CLIPS[tn].items()} for tn in TY}
BD = {tn: P.D(B[tn], *CM[tn].values()) for tn in TY}      # display only: bracket without the clips (drawn red on their own, no z-fighting)


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0), sil=False):
    kw = dict(silhouette=dict(color="#6b6458", line_width=1.6)) if sil else {}
    if isinstance(m, trimesh.Trimesh):
        mm = m.copy(); mm.apply_translation(offset); mm = pvm(mm)
    else:
        mm = m.translate(offset, inplace=False)
    pl.add_mesh(mm, color=col, opacity=opacity, smooth_shading=False, specular=0.25,
                specular_power=20, ambient=0.3, diffuse=0.8, **kw)


def frame(tn):
    d = np.asarray(CJ[tn]["d"])
    if d[0] < 0:
        d = -d
    return d, np.array([-d[1], d[0]])


def wall_plane(c, size=460):
    w = trimesh.creation.box(extents=[size, size, 2.0]); w.apply_translation([c[0], c[1], 51.0]); return w


def text(pl, t, size=13, pos="upper_left"):
    pl.add_text(t, font_size=size, color="#222222", position=pos)


def sheet(files, nc, out, scale=0.5):
    ims = [Image.open(f).convert("RGB") for f in files]
    w0, h0 = max(i.width for i in ims), max(i.height for i in ims)
    s = Image.new("RGB", (w0 * nc, h0 * ((len(ims) + nc - 1) // nc)), "white")
    for k, i in enumerate(ims):
        s.paste(i, ((k % nc) * w0, (k // nc) * h0))
    s = s.resize((int(s.width * scale), int(s.height * scale)), Image.LANCZOS)
    s.save(out)


def clip_txt(tn):
    out = []
    for sd in ("left", "right"):
        c = BL["types"][tn]["clips"][sd]
        out.append(f"{sd}: at the {c['at_piece'].replace('_', '-')} rib place, window y {c['window_centre_y_cover']:.0f}, "
                   f"{c['window_to_notch_plan_mm']:.1f} mm from the notch")
    return "   ".join(out)


def see_through(pl, tn, cover_op=0.28):
    add(pl, BD[tn], COL["bracket"])
    for m in CM[tn].values():
        add(pl, m, CLIPC)
    add(pl, C[tn], COL["cover"], opacity=cover_op)
    add(pl, L["ring"], COL["ring"], opacity=0.5)


# ---------- all 7 from the front, see-through, with the clips and channel ends
imgs = []
for tn in TY:
    d, nrm = frame(tn)
    foc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    add(pl, wall_plane(foc), WALL)
    for ch in CH[tn]:
        add(pl, ch, PVC, sil=True)
    Mq = np.asarray(BL["types"][tn]["unit_centre_M"]); dq = np.asarray(CJ[tn]["d"])
    pl.add_mesh(pv.Line(np.r_[Mq - dq * 200, -1.0], np.r_[Mq + dq * 200, -1.0]), color="#3060c0", line_width=2.0)
    see_through(pl, tn)
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 105
    text(pl, f"type {LAB[tn]}  (cover_{tn} + pinruswall_{tn})   {BL['types'][tn]['units']} units", 18)
    text(pl, "from the room, cover see-through: the 2 clips (red) - one on each straight side, no screws, nothing at the round end\n"
         + clip_txt(tn), 10, "lower_left")
    fn = O / f"_front_{tn}.png"
    pl.screenshot(str(fn)); pl.close(); imgs.append(fn)
    print("front", tn, flush=True)
sheet(imgs, 4, O / "pinrose_v15_front_all7.png")
for f in imgs:
    f.unlink()


def side_cam(g, dist=600.0):
    p, n, t = g["fr"]
    c = np.r_[p + t * g["s_c"] - n * P6_WALL, 47.0]
    return c, np.r_[n, 0.0]


P6_WALL = 1.6
# ---------- per type: front (see-through) / side on each straight side / back
for tn in TY:
    d, nrm = frame(tn)
    n3 = np.r_[nrm, 0.0]
    foc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
    files = []
    pl = pv.Plotter(off_screen=True, window_size=(1100, 1100), border=False)
    pl.set_background(BG); see_through(pl, tn)
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, tuple(n3)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 100
    text(pl, f"type {LAB[tn]}: FRONT, cover see-through, clips red", 14)
    fn = O / f"_u_{tn}_front.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)
    for sd in ("left", "right"):
        g = CLIPS[tn][sd]; c, nn = side_cam(g)
        pl = pv.Plotter(off_screen=True, window_size=(1100, 1100), border=False)
        pl.set_background(BG)
        add(pl, C[tn], COL["cover"], sil=True); add(pl, BD[tn], COL["bracket"])
        for m in CM[tn].values():
            add(pl, m, CLIPC)
        fc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
        pl.camera_position = [fc - nn * 600, fc, (0, 0, 1)]
        pl.enable_parallel_projection(); pl.camera.parallel_scale = 85
        text(pl, f"type {LAB[tn]}: {sd.upper()} straight side from outside (wall at the top): window + red tooth", 13)
        fn = O / f"_u_{tn}_{sd}.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)
    pl = pv.Plotter(off_screen=True, window_size=(1100, 1100), border=False)
    pl.set_background(BG)
    add(pl, C[tn], COL["cover"], sil=True); add(pl, BD[tn], COL["bracket"], sil=True)
    for m in CM[tn].values():
        add(pl, m, CLIPC)
    pl.camera_position = [foc + np.array([0, 0, 600.0]), foc, tuple(n3)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 100
    text(pl, f"type {LAB[tn]}: BACK (wall side): pinruswall_{tn}, the 2 spring fingers in the plate edge", 13)
    fn = O / f"_u_{tn}_back.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)
    sheet(files, 4, O / f"pinrose_v15_unit_{tn}.png", 0.5)
    for f in files:
        f.unlink()
    print("unit", tn, flush=True)


# ---------- side view on a straight side: the window with the tooth (t0 left), whole side + detail
def side_window(tn, sd, out):
    g = CLIPS[tn][sd]; p, n, t = g["fr"]; nn = np.r_[n, 0.0]
    c = np.r_[p + t * g["s_c"], 47.0]
    files = []
    for k, (sc, lab) in enumerate(((85, f"type {LAB[tn]}, {sd} straight side from outside (wall at the top)"),
                                    (9, f"detail: window {P15.WIN_W:g} x {P15.WIN_TOP_Z - P15.WIN_BOT_Z:.2f}, lip {P.RIM_Z - P15.WIN_TOP_Z:g} mm, tooth (red) "
                                        f"{P15.ENGAGE:g} mm into the wall, {CK.get('clips', {}).get(tn, {}).get(sd, {}).get('tooth_tip_below_outer_surface_mm', 0.4):.2f} under the surface"))):
        pl = pv.Plotter(off_screen=True, window_size=(1200, 900), border=False)
        pl.set_background(BG)
        add(pl, C[tn], COL["cover"], sil=(k == 0)); add(pl, BD[tn], COL["bracket"])
        for m in CM[tn].values():
            add(pl, m, CLIPC)
        cc = c if k else np.r_[C[tn].bounds.mean(0)[:2], 25.0]
        pl.camera_position = [cc - nn * 400, cc, (0, 0, 1)]
        pl.enable_parallel_projection(); pl.camera.parallel_scale = sc
        text(pl, lab, 13)
        fn = O / f"_sw{k}.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)
    sheet(files, 2, out, 0.6)
    for f in files:
        f.unlink()


side_window("t0", "left", O / "pinrose_v15_side_window.png")
print("side window", flush=True)


# ---------- clip close-up (t0 left): 3D cut through the tooth + section through the tooth centre + plan section
def poly_patches(ax, m, plane_o, plane_n, proj, col, ec):
    s = m.section(plane_origin=plane_o, plane_normal=plane_n)
    if s is None:
        return
    g = Polygon()
    for e_ in s.discrete:
        if len(e_) >= 4:
            g = g.symmetric_difference(Polygon(proj(e_)).buffer(0))
    for poly in getattr(g, "geoms", [g]):
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        poly = orient(poly)
        verts, codes = [], []
        for ring in [poly.exterior, *poly.interiors]:
            c = np.asarray(ring.coords)
            verts += c.tolist(); codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts, codes), facecolor=col, edgecolor=ec, lw=0.6))


tn, sd = "t0", "left"
g = CLIPS[tn][sd]; p, n, t = g["fr"]; sc = g["s_c"]
cv, bk = C[tn], B[tn]
# (a) 3D: crop both parts to a box round the clip (local frame), cut at the tooth centre plane (keep the root side)
c0 = np.r_[p + t * sc, 46.0]
keep_n = np.r_[-t * g["sgn"], 0.0]          # keep the half toward the root
Mb = np.eye(4); Mb[:3, 0] = np.r_[t, 0]; Mb[:3, 1] = np.r_[n, 0]; Mb[:3, 2] = [0, 0, 1]
if np.linalg.det(Mb[:3, :3]) < 0:
    Mb[:3, 1] = -Mb[:3, 1]
crop = trimesh.creation.box(extents=[22.0, 18.0, 14.0])
ctr = c0 + keep_n * 9.0 + np.r_[n * 3.0, 0.0] + np.r_[0, 0, -1.0]
Mb[:3, 3] = ctr; crop.apply_transform(Mb)
pl = pv.Plotter(off_screen=True, window_size=(1300, 1100), border=False)
pl.set_background(BG)
for m, col in ((cv, COL["cover"]), (BD[tn], COL["bracket"]), (CM[tn][sd], CLIPC)):
    mm = trimesh.boolean.intersection([m, crop], engine="manifold")
    if mm.is_empty:
        continue
    mm = trimesh.intersections.slice_mesh_plane(mm, plane_normal=keep_n, plane_origin=c0, cap=True)
    if len(mm.faces):
        add(pl, mm, col)
cam = c0 - keep_n * 100 + np.r_[n * 22.0, 0.0] + np.r_[0, 0, -18.0]
pl.camera_position = [cam, c0 + keep_n * 3 + np.r_[n * 1.5, 0.0], (0, 0, 1)]
pl.enable_parallel_projection(); pl.camera.parallel_scale = 8.5
text(pl, f"clip close-up (type {LAB[tn]}, {sd} side), cut through the tooth centre, seen from inside: finger + tooth (red) in the cover window; wall at the top", 11)
fa = O / "_cc_a.png"; pl.screenshot(str(fa)); pl.close()
# (b) section through the tooth centre (plane square to the wall, along the clip)
fig, ax = plt.subplots(figsize=(6.6, 5.4), dpi=200)
pr = lambda e_: np.c_[(e_[:, :2] - p) @ n, e_[:, 2]]
po = np.r_[p + t * sc, 0.0]; pn = np.r_[t, 0.0]
poly_patches(ax, cv, po, pn, pr, "#efe8d8", "#6b6458")
poly_patches(ax, bk, po, pn, pr, "#cfc4ac", "#5b5240")
poly_patches(ax, P15.tooth_mesh(g), po, pn, pr, "#e08070", "#8a2a20")
ax.axhline(50.0, color="#8a7f6c", lw=2.5); ax.text(4.2, 50.45, "gallery wall (z 50)", fontsize=7, color="#5b5240")
ax.set_xlim(-3.5, 9.0); ax.set_ylim(42.5, 51.0); ax.set_aspect("equal"); ax.invert_yaxis(); ax.invert_xaxis()
ax.set_xlabel("mm inward from the cover's inner wall face  (outside = right)"); ax.set_ylabel("z (mm from the front face)")
ax.set_title(f"section through the tooth centre: holding face 90° (z {P15.HOLD_Z:g}), lead-in {P15.LEAD_DEG:g}°, play {P15.PLAY_Z:g}", fontsize=8)
w_st = P15.PLATE_CLR + P15.CLIP_T + P15.STOP_G
kw = dict(fontsize=6.6, arrowprops=dict(arrowstyle="->", lw=0.6))
ax.annotate(f"window lip {P.RIM_Z - P15.WIN_TOP_Z:g} mm\n(cover, holds the tooth)", xy=(-0.8, 49.2), xytext=(-1.0, 51.0 - 0.3), **kw)
ax.annotate(f"tooth: {P15.ENGAGE:g} past the wall\n(flat {P15.ENGAGE - P15.LEDGE_CHAMFER:.1f} + 45° {P15.LEDGE_CHAMFER:g})", xy=(-0.6, 47.6), xytext=(-1.4, 44.0), **kw)
ax.annotate(f"spring finger {P15.CLIP_T:g} wide,\nz {P15.CLIP_Z0:g}-50", xy=(1.5, 46.0), xytext=(2.5, 43.3), **kw)
ax.annotate(f"hard stop: {P15.STOP_G:g} mm travel\n(= engagement + {P15.STOP_G - P15.ENGAGE:.2f})", xy=(w_st - 0.75, 48.2), xytext=(6.2, 45.5), **kw)
ax.annotate("bracket plate", xy=(7.5, 48.5), xytext=(8.8, 51.0 - 0.3), **kw)
fig.tight_layout(); fb = O / "_cc_b.png"; fig.savefig(fb); plt.close(fig)
# (c) plan section at z 48.0 (through plate, finger, tooth and window)
fig, ax = plt.subplots(figsize=(8.0, 3.6), dpi=200)
zc = 48.0
prp = lambda e_: np.c_[(e_[:, :2] - p) @ t, (e_[:, :2] - p) @ n]
po2 = np.r_[0, 0, zc]; pn2 = np.r_[0, 0, 1.0]
poly_patches(ax, cv, po2, pn2, prp, "#efe8d8", "#6b6458")
poly_patches(ax, bk, po2, pn2, prp, "#cfc4ac", "#5b5240")
poly_patches(ax, P15.tooth_mesh(g), po2, pn2, prp, "#e08070", "#8a2a20")
s_lo, s_hi = sorted([g["s_root"], g["s_end"]])
ax.set_xlim(s_lo - 4, s_hi + 4); ax.set_ylim(-2.4, 8.0); ax.set_aspect("equal"); ax.invert_yaxis()
ax.set_xlabel("mm along the straight side from its middle (+ = toward the tip)"); ax.set_ylabel("mm inward from the wall")
ax.set_title(f"plan section z {zc:g}: finger {P15.CLIP_L:g} long (root at s {g['s_root']:.1f}), slot {P15.SLOT_G:g}, stop {P15.STOP_G:g} behind the "
             f"tooth, end cut {P15.END_CUT:g}; window {P15.WIN_W:g} wide in the cover wall", fontsize=7)
fig.tight_layout(); fc_ = O / "_cc_c.png"; fig.savefig(fc_); plt.close(fig)
ia = Image.open(fa).convert("RGB"); ib = Image.open(fb).convert("RGB"); ic = Image.open(fc_).convert("RGB")
W = 1300
ib = ib.resize((W, int(ib.height * W / ib.width)), Image.LANCZOS)
ic = ic.resize((2 * W, int(ic.height * 2 * W / ic.width)), Image.LANCZOS)
H1 = max(ia.height, ib.height)
sh = Image.new("RGB", (2 * W, H1 + ic.height), "white")
sh.paste(ia, (0, 0)); sh.paste(ib, (W, 0)); sh.paste(ic, (0, H1))
sh = sh.resize((int(sh.width * 0.6), int(sh.height * 0.6)), Image.LANCZOS)
sh.save(O / "pinrose_v15_clip_closeup.png")
for f in (fa, fb, fc_):
    f.unlink()
print("closeup", flush=True)

# ---------- exploded (type -40)
tn = "m40"
pl = pv.Plotter(off_screen=True, window_size=(1900, 1400), border=False)
pl.set_background(BG)
off = dict(ring=(0, 0, -45), cover=(0, 0, 0), motor=(0, 0, 25), flange=(0, 0, 25), shaft=(0, 0, 25), coupler=(0, 0, 25), crank=(0, 0, 25),
           strap=(0, 0, 55), strap2=(0, 0, 55), bracket=(0, 0, 100), channel=(0, 0, 150))
add(pl, C[tn], COL["cover"], offset=off["cover"], sil=True)
for nm in ("ring", "motor", "flange", "shaft", "coupler", "crank", "strap", "strap2"):
    add(pl, L[nm], COL[nm], offset=off[nm])
add(pl, BD[tn], COL["bracket"], offset=off["bracket"], sil=True)
for m in CM[tn].values():
    add(pl, m, CLIPC, offset=off["bracket"])
for ch in CH[tn]:
    add(pl, ch, "#9cc7e6", offset=off["channel"], sil=True)
foc = np.array([C[tn].bounds.mean(0)[0], C[tn].bounds.mean(0)[1], 70.0])
pl.camera_position = [foc + np.array([-420.0, -300.0, 120.0]), foc, (0, 0, 1)]
pl.camera.zoom(0.95)
text(pl, f"exploded, type {LAB[tn]}: ring - cover (open notches, 2 small windows) - motor - straps - its own bracket (2 spring clips, red) - "
         "channel ends (blue, on the wall). No screws.", 11)
pl.screenshot(str(O / "pinrose_v15_exploded.png")); pl.close()
print("done")
