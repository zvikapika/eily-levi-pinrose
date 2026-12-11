"""Renders for Pinrose v14 (v7 logic per angle + screwed closure):
 front_all7      all 7 types from the room, each with its two short 17x17 channel ends entering both sides (sheet + per type)
 unit_<type>     per type, one unit alone, no channels: front (room) / side / back (wall side, with its bracket)
 closure         close-up: the 2 screws, pads in the cover, blocks on the bracket, sections through both screws (type -40)
 exploded        type -40: ring - cover - motor - straps - bracket - screws - channel ends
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
import pinrose_v14 as P14

pv.OFF_SCREEN = True
O = P14.OUT; A = O / "asm"
TY = list(P14.TYPES)
L = {n: trimesh.load(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
C = {tn: trimesh.load(A / f"cover_{tn}.stl") for tn in TY}
B = {tn: trimesh.load(A / f"bracket_{tn}.stl") for tn in TY}
CH = {tn: [trimesh.load(A / f"channel_{tn}_{s}.stl") for s in ("left", "right")] for tn in TY}
S = {tn: {nm: trimesh.load(A / f"screw_{tn}_{nm}.stl") for nm in ("round_end", "tip")} for tn in TY}
BL = json.loads((O / "build_log.json").read_text())
CJ = json.loads((O / "chans.json").read_text())
CK = json.loads((O / "checks.json").read_text()) if (O / "checks.json").exists() else {}
COL = dict(cover="#f4f1ea", bracket="#d9d1c0", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
PVC = "#ffffff"; WALL = "#b8b0a2"; SCREW = "#5a6470"; BG = "#e4e7eb"
LAB = {tn: P14.LABEL[tn] + "°" for tn in TY}


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0), sil=False):
    mm = m.copy(); mm.apply_translation(offset)
    kw = dict(silhouette=dict(color="#6b6458", line_width=1.6)) if sil else {}
    pl.add_mesh(pvm(mm), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20, ambient=0.3, diffuse=0.8, **kw)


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
    ims = [Image.open(f) for f in files]
    w0, h0 = ims[0].size
    s = Image.new("RGB", (w0 * nc, h0 * ((len(ims) + nc - 1) // nc)), "white")
    for k, i in enumerate(ims):
        s.paste(i, ((k % nc) * w0, (k // nc) * h0))
    s = s.resize((int(s.width * scale), int(s.height * scale)), Image.LANCZOS)
    s.save(out)


def side_txt(tn):
    out = []
    for sd in ("left", "right"):
        x = BL["types"][tn]["sides"][sd]
        out.append(f"{sd}: {x['incidence_deg']:.0f}° to the side, {x['insertion_centreline_past_inner_face_mm']:g} in, corners "
                   f"{x['corner_insertion_past_inner_face_mm'][0]:g}/{x['corner_insertion_past_inner_face_mm'][1]:g}")
    return "   ".join(out)


# ---------- all 7 from the front, each with two short channel ends entering both sides
imgs = []
for tn in TY:
    d, nrm = frame(tn)
    foc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    add(pl, wall_plane(foc), WALL)
    for ch in CH[tn]:
        add(pl, ch, PVC, sil=True)
    # v14: the ONE straight channel line through M (thin red line drawn just in front of everything) + M marker
    Mq = np.asarray(BL["types"][tn]["unit_centre_M"]); dq = np.asarray(CJ[tn]["d"])
    ln = pv.Line(np.r_[Mq - dq * 200, -1.0], np.r_[Mq + dq * 200, -1.0])
    pl.add_mesh(ln, color="#d0302a", line_width=2.5)
    pl.add_mesh(pv.Sphere(radius=1.6, center=np.r_[Mq, -1.0]), color="#d0302a")
    add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
    for sm in S[tn].values():
        add(pl, sm, SCREW)
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 105
    text(pl, f"type {LAB[tn]}  (cover_{tn} + pinruswall_{tn})   {BL['types'][tn]['units']} units", 18)
    ns = BL["types"][tn]["notch_shift"]
    text(pl, "from the room: ONE straight channel (red line through the unit centre M) enters both open notches and ends inside\n"
         + f"notch moved from the side middle: left {ns['left']['notch_centre_moved_from_side_middle_mm']:+.1f} mm, right "
         f"{ns['right']['notch_centre_moved_from_side_middle_mm']:+.1f} mm (+ = toward the tip)\n" + side_txt(tn), 10, "lower_left")
    fn = O / f"pinrose_v14_front_{tn}.png"
    pl.screenshot(str(fn)); pl.close(); imgs.append(fn)
    print("front", tn, flush=True)
sheet(imgs, 4, O / "pinrose_v14_front_all7.png")

# ---------- per type: one unit, no channels: front / side / back
for tn in TY:
    d, nrm = frame(tn)
    d3, n3 = np.r_[d, 0.0], np.r_[nrm, 0.0]
    foc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
    cl = BL["types"][tn]["closure"]
    views = {
        "front": ([foc + np.array([0, 0, -600.0]), foc, tuple(n3)], 100, "FRONT (from the room): the two open notches; screw heads flush"),
        "side": ([foc - d3 * 600, foc, (0, 0, 1)], 100, "SIDE, along the channel line, wall at the top: notch 18 x 17.5"),
        "back": ([foc + np.array([0, 0, 600.0]), foc, tuple(n3)], 100, f"BACK (from the wall): pinruswall_{tn}, relief behind each notch"),
    }
    files = []
    for k, (cam, sc, lab) in views.items():
        pl = pv.Plotter(off_screen=True, window_size=(1200, 1100), border=False)
        pl.set_background(BG)
        add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
        for sm in S[tn].values():
            add(pl, sm, SCREW)
        if k in ("back", "side"):
            add(pl, B[tn], COL["bracket"], sil=True)
        pl.camera_position = cam
        pl.enable_parallel_projection(); pl.camera.parallel_scale = sc
        text(pl, f"type {LAB[tn]} - one unit, no channels.  tip screw on the {cl['tip']['side']} side", 14)
        text(pl, lab, 11, "lower_left")
        fn = O / f"_unit_{tn}_{k}.png"
        pl.screenshot(str(fn)); pl.close(); files.append(fn)
    sheet(files, 3, O / f"pinrose_v14_unit_{tn}.png", 0.6)
    for f in files:
        f.unlink()
    print("unit", tn, flush=True)

# ---------- closure close-up (type -40)
tn = "m40"
fr = {nm: P14.lframe(s["p"], s["n"]) for nm, s in CJ[tn]["screws"].items()}
files = []
# (a) cover from the wall side, bracket off: the two pads + countersunk holes
pl = pv.Plotter(off_screen=True, window_size=(1300, 1100), border=False)
pl.set_background(BG)
add(pl, C[tn], COL["cover"], sil=True)
for sm in S[tn].values():
    add(pl, sm, SCREW)
foc = np.r_[C[tn].bounds.mean(0)[:2], 40.0]
pl.camera_position = [foc + np.array([60.0, -160.0, 330.0]), foc, (0, 0, -1)]
pl.camera.zoom(1.25)
text(pl, f"cover_{tn} from the wall side (bracket off): 2 pads (wall 1.6 + 1.2) with countersunk holes", 12)
fn = O / "_cl_a.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)
# (b) bracket from the cover side: the two blocks with their pilots
pl = pv.Plotter(off_screen=True, window_size=(1300, 1100), border=False)
pl.set_background(BG)
add(pl, B[tn], COL["bracket"], sil=True)
for sm in S[tn].values():
    add(pl, sm, SCREW)
foc = np.r_[B[tn].bounds.mean(0)[:2], 44.0]
pl.camera_position = [foc + np.array([90.0, -200.0, -300.0]), foc, (0, 0, -1)]
pl.camera.zoom(1.25)
text(pl, f"pinruswall_{tn} from the cover side: 2 screw blocks (9 x 8.5 x 13.5) with Ø2.4 pilots, screws shown", 12)
fn = O / "_cl_b.png"; pl.screenshot(str(fn)); pl.close(); files.append(fn)


def section_fig(nm, fn, title):
    p, n, t = fr[nm]
    fig, ax = plt.subplots(figsize=(6.5, 5.5), dpi=200)
    for m, col, ec in ((C[tn], "#efe8d8", "#6b6458"), (B[tn], "#cfc4ac", "#5b5240"), (S[tn][nm], "#5a6470", "#222222")):
        s = m.section(plane_origin=[p[0], p[1], P14.SCR_Z], plane_normal=[t[0], t[1], 0.0])
        if s is None:
            continue
        g = Polygon()
        for e_ in s.discrete:
            if len(e_) < 4:
                continue
            q = np.c_[(e_[:, :2] - p) @ n, e_[:, 2]]
            g = g.symmetric_difference(Polygon(q).buffer(0))
        for poly in getattr(g, "geoms", [g]):
            if poly.is_empty or poly.geom_type != "Polygon":
                continue
            poly = orient(poly)
            verts, codes = [], []
            for ring in [poly.exterior, *poly.interiors]:
                c = np.asarray(ring.coords)
                verts += c.tolist(); codes += [MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts, codes), facecolor=col, edgecolor=ec, lw=0.6))
    ax.axhline(50.0, color="#8a7f6c", lw=2.5)
    ax.text(-5.6, 50.4, "gallery wall (z 50)", fontsize=7, color="#5b5240")
    ax.set_xlim(-6, 14); ax.set_ylim(30, 52); ax.set_aspect("equal"); ax.invert_yaxis()
    ax.set_xlabel("mm inward from the cover's inner wall face (screw axis)"); ax.set_ylabel("z (mm from the front face)")
    k = CK.get("closure", {}).get(tn, {}).get(nm, {})
    ax.set_title(title, fontsize=8.5)
    ax.annotate("ST2.9 x 9.5 countersunk,\nhead flush (%.2f under)" % k.get("head_below_flush_mm", 0.15), xy=(-1.2, 42), xytext=(-5.8, 33.5), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("cover wall 1.6 + pad 1.2\n(45° underside)", xy=(0.6, 37.5), xytext=(1.5, 31.8), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("gap 0.2", xy=(1.3, 45.5), xytext=(-5.5, 47.5), fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.annotate("bracket block + plate\n(pilot Ø2.4 x 7.5, %.1f mm of thread)" % k.get("thread_engaged_in_block_mm", 0), xy=(7.0, 39.0), xytext=(6.0, 33.0), fontsize=7,
                arrowprops=dict(arrowstyle="->", lw=0.6))
    fig.tight_layout(); fig.savefig(fn); plt.close(fig)


cl = BL["types"][tn]["closure"]
section_fig("round_end", O / "_cl_c.png", f"section through the round-end screw (axis, y {cl['round_end']['head_centre_outer'][1]:g})")
section_fig("tip", O / "_cl_d.png", f"section through the tip screw ({cl['tip']['side']} side, s {cl['tip']['s_from_side_middle']:g} from the side middle)")
ims = [Image.open(f).convert("RGB") for f in files]
secs = [Image.open(O / "_cl_c.png").convert("RGB"), Image.open(O / "_cl_d.png").convert("RGB")]
W = 1300
secs = [s.resize((W, int(s.height * W / s.width)), Image.LANCZOS) for s in secs]
H1 = max(i.height for i in ims); H2 = max(s.height for s in secs)
sh = Image.new("RGB", (2 * W, H1 + H2), "white")
sh.paste(ims[0], (0, 0)); sh.paste(ims[1], (W, 0)); sh.paste(secs[0], (0, H1)); sh.paste(secs[1], (W, H1))
sh = sh.resize((int(sh.width * 0.6), int(sh.height * 0.6)), Image.LANCZOS)
sh.save(O / "pinrose_v14_closure.png")
for f in list(files) + [O / "_cl_c.png", O / "_cl_d.png"]:
    f.unlink()
print("closure", flush=True)

# ---------- exploded (type -40)
tn = "m40"
pl = pv.Plotter(off_screen=True, window_size=(1900, 1400), border=False)
pl.set_background(BG)
off = dict(ring=(0, 0, -45), cover=(0, 0, 0), motor=(0, 0, 25), flange=(0, 0, 25), shaft=(0, 0, 25), coupler=(0, 0, 25), crank=(0, 0, 25),
           strap=(0, 0, 55), strap2=(0, 0, 55), bracket=(0, 0, 100), channel=(0, 0, 150))
add(pl, C[tn], COL["cover"], offset=off["cover"], sil=True)
for n in ("ring", "motor", "flange", "shaft", "coupler", "crank", "strap", "strap2"):
    add(pl, L[n], COL[n], offset=off[n])
add(pl, B[tn], COL["bracket"], offset=off["bracket"], sil=True)
for ch in CH[tn]:
    add(pl, ch, "#9cc7e6", offset=off["channel"], sil=True)
for nm, s in CJ[tn]["screws"].items():
    nn = np.asarray(s["n"])
    add(pl, S[tn][nm], SCREW, offset=(-nn[0] * 30, -nn[1] * 30, 0))
foc = np.array([C[tn].bounds.mean(0)[0], C[tn].bounds.mean(0)[1], 70.0])
pl.camera_position = [foc + np.array([-420.0, -300.0, 120.0]), foc, (0, 0, 1)]
pl.camera.zoom(0.95)
text(pl, f"exploded, type {LAB[tn]}: ring - cover (open notches, 2 screw pads) - motor - straps - its own bracket (relief, 2 screw blocks) - "
         "channel ends (blue, on the wall); the 2 screws (grey) pulled out along their axes", 11)
pl.screenshot(str(O / "pinrose_v14_exploded.png")); pl.close()
print("done")
