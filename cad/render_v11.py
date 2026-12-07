"""Renders for Pinrose v11 (printed channel stubs):
 (a) ONE unit alone (type +25), no outside channels: front (from the room), side, stub end-on, back (from the wall) + iso
 (b) all 7 types from the front, each on a horizontal real channel
 (c) close-up: neck sliding into the real channel (channel cut open along its axis), and seated against the shoulder
 (d) exploded view (type +25)"""
import sys, json
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v11 as P11

pv.OFF_SCREEN = True
O = P11.OUT; A = O / "asm"
L = {n: trimesh.load(A / f"{n}.stl") for n in ["bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
C = {tn: trimesh.load(A / f"cover_{tn}.stl") for tn in P11.TYPES}
BL = json.loads((O / "build_log.json").read_text())
WPJ = json.loads((O / "wirepath.json").read_text()) if (O / "wirepath.json").exists() else dict(paths={})
COL = dict(cover="#f4f1ea", bracket="#d9d1c0", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
PVC = "#ffffff"; WALL = "#b8b0a2"; WIRE = "#d0402a"; CUT = "#9cc7e6"
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
LABEL = P11.LABEL
STUBS = {tn: P11.stubs_for(tn, FK, in1, out1) for tn in P11.TYPES}


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0), sil=False):
    mm = m.copy(); mm.apply_translation(offset)
    kw = dict(silhouette=dict(color="#6b6458", line_width=1.6)) if sil else {}
    pl.add_mesh(pvm(mm), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20,
                ambient=0.3, diffuse=0.8, **kw)


def wall_plane(c, size=460):
    w = trimesh.creation.box(extents=[size, size, 2.0]); w.apply_translation([c[0], c[1], 51.0]); return w


def axis_frame(tn):
    s = STUBS[tn]["left"]
    d = s.dout
    if d[0] < 0:
        d = -d
    nrm = np.array([-d[1], d[0]])
    mid = (STUBS[tn]["left"].Q(0, 0) + STUBS[tn]["right"].Q(0, 0)) / 2
    return d, nrm, mid


def wire(pl, tn, r=4.0):
    p = WPJ["paths"].get(tn)
    if not p:
        return
    p = np.asarray(p); q = p[::max(1, len(p) // 60)]
    if len(q) < 4:
        return
    for _ in range(3):
        q[1:-1] = (q[:-2] + q[1:-1] * 2 + q[2:]) / 4
    pl.add_mesh(pv.Spline(q, 200).tube(radius=r), color=WIRE, opacity=0.95, smooth_shading=True)


def text(pl, t, size=13, pos="upper_left"):
    pl.add_text(t, font_size=size, color="#222222", position=pos)


# ---------- (a) one unit alone, type +25, no outside channels
tn = "p25"
d, nrm, mid = axis_frame(tn)
d3, n3 = np.r_[d, 0.0], np.r_[nrm, 0.0]
foc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
BG = "#e4e7eb"
s_ = STUBS[tn]["left"] if np.dot(STUBS[tn]["left"].dout, d) > 0 else STUBS[tn]["right"]
ptip = np.r_[s_.Q(P11.A_TIP, 0.0), 41.5]
views = {
    "front": ([foc + np.array([0, 0, -600.0]), foc, tuple(n3)], 100, "FRONT (from the room): the two printed stubs leave the outline, 20 mm on the stub axis"),
    "side": ([foc - n3 * 600, foc, (0, 0, 1)], 100, "SIDE, wall at the top: the stubs are 17 deep (= the channel) and sit on the wall"),
    "end": ([ptip + d3 * 600, ptip, (0, 0, 1)], 16, "END-ON along the channel line, wall at the top: 3-sided stub (open to the wall), neck inside"),
    "back": ([foc + np.array([0, 0, 600.0]), foc, tuple(n3)], 100, "BACK (from the wall): one bracket for all types, open stubs and necks"),
}
panel = []
for k, (cam, sc, lab) in views.items():
    pl = pv.Plotter(off_screen=True, window_size=(1400, 1000), border=False)
    pl.set_background(BG)
    add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
    if k in ("back", "side", "end"):
        add(pl, L["bracket"], COL["bracket"], sil=True)
    pl.camera_position = cam
    pl.enable_parallel_projection(); pl.camera.parallel_scale = sc
    text(pl, f"type {LABEL[tn]} (cover_{tn}) - one unit, no outside channels", 15)
    text(pl, lab, 12, "lower_left")
    fn = O / f"pinrose_v11_unit_p25_{k}.png"
    pl.screenshot(str(fn)); pl.close(); panel.append(fn)
    print("unit", k, flush=True)
pl = pv.Plotter(off_screen=True, window_size=(1600, 1200), border=False)
pl.set_background(BG)
add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
pl.camera_position = [foc + np.array([0, 0, -520.0]) - n3 * 300 + d3 * 60, foc, tuple(n3)]
pl.camera.zoom(1.9)
text(pl, f"type {LABEL[tn]}: one unit with its two printed channel stubs (front-oblique)", 15)
pl.screenshot(str(O / "pinrose_v11_unit_p25_iso.png")); pl.close()
ims = [Image.open(f) for f in panel]
w0, h0 = ims[0].size
sheet = Image.new("RGB", (w0 * 2, h0 * 2), "white")
for i, im in enumerate(ims):
    sheet.paste(im, ((i % 2) * w0, (i // 2) * h0))
sheet = sheet.resize((sheet.width * 3 // 4, sheet.height * 3 // 4), Image.LANCZOS)
sheet.save(O / "pinrose_v11_unit_p25_views.png")

# ---------- (b) all 7 front views on a horizontal real channel
imgs = []
for tn in P11.TYPES:
    d, nrm, mid = axis_frame(tn)
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    add(pl, wall_plane(np.r_[mid, 0]), WALL)
    for s in STUBS[tn].values():
        add(pl, trimesh.load(A / f"realchannel_{tn}_{s.e.f['front_name']}.stl"), PVC, sil=True)
        add(pl, s.real_channel(length=200.0, hollow=False), PVC)
    add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
    foc = np.array([mid[0], mid[1], 25.0])
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 120
    text(pl, f"type {LABEL[tn]}  (cover_{tn})   {BL['types'][tn]['units']} units", 20)
    text(pl, "from the room: printed stubs + real channel cut square at the stub shoulder", 11, "lower_left")
    fn = O / f"pinrose_v11_front_{tn}.png"
    pl.screenshot(str(fn)); pl.close(); imgs.append(fn)
    print("front", tn, flush=True)
ims = [Image.open(f) for f in imgs]
NC = 4
w0, h0 = ims[0].size
strip = Image.new("RGB", (w0 * NC, h0 * ((len(ims) + NC - 1) // NC)), "white")
for k, i in enumerate(ims):
    strip.paste(i, ((k % NC) * w0, (k // NC) * h0))
strip = strip.resize((strip.width // 2, strip.height // 2), Image.LANCZOS)
strip.save(O / "pinrose_v11_front_all7.png")

# ---------- (c) neck close-up: real channel cut open along its axis, 6 mm before seating, seated, and a straight section
tn = "p25"
s = STUBS[tn]["left"]
d3 = np.r_[s.dout, 0.0]; x3 = np.r_[s.Q(0, 1.0) - s.Q(0, 0.0), 0.0]
pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2600, 1200), border=False)
for j, gap in enumerate((6.0, 0.0)):
    pl.subplot(0, j); pl.set_background(BG)
    ch = s.real_channel(length=45.0, gap=gap, cut_half=True)
    add(pl, C[tn], COL["cover"], sil=True)
    add(pl, ch, CUT, sil=True)
    c = np.r_[s.Q(P11.A_SH + 3.0, 0.0), 41.0]
    pl.camera_position = [c - x3 * 95 + np.array([0, 0, -75.0]) + d3 * 110, c, (0, 0, 1)]
    pl.camera.zoom(1.5)
    text(pl, ("sliding in: 6 mm to go" if gap else "seated: the real channel butts the stub shoulder")
         + f"  (type {LABEL[tn]}, {s.e.f['front_name']} stub; blue = real channel, cut open along its axis)", 12)
    text(pl, f"neck {P11.NECK_W:.1f} x {P11.NECK_Z1 - P11.NECK_Z0:.1f} in an assumed 15 x 15 bore (0.15 a side), {P11.NECK_L:.0f} long, "
             f"{P11.NECK_CHAMFER} lead-in, crush ribs {P11.CRUSH_PROUD} proud", 10, "lower_left")
pl.screenshot(str(O / "pinrose_v11_neck_closeup.png")); pl.close()
print("neck", flush=True)

# ---------- (c2) true sections (matplotlib): along the stub axis, and square to it through the stub and the neck
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Polygon as SP
from shapely.ops import unary_union as UU
xd = s.Q(0, 1.0) - s.Q(0, 0.0)
Tm = np.eye(4)
Tm[0, :2] = s.dout; Tm[1, :2] = xd
Tm[0, 3] = -np.dot(s.Q(0, 0), s.dout); Tm[1, 3] = -np.dot(s.Q(0, 0), xd)       # world -> (u, x, z)
chs = s.real_channel(length=45.0)


def sect(m, origin, normal, axes):
    mm = m.copy(); mm.apply_transform(Tm)
    sc = mm.section(plane_origin=origin, plane_normal=normal)
    if sc is None:
        return SP()
    ps = []
    for e in sc.discrete:
        if len(e) >= 3:
            ps.append(SP(e[:, axes]).buffer(0))
    # even-odd
    out = SP()
    for p in ps:
        out = out.symmetric_difference(p)
    return out


def fill(ax, g, col, ec="#333333"):
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        xs, ys = p.exterior.xy
        ax.fill(xs, ys, color=col, ec=ec, lw=0.6)
        for r in p.interiors:
            xs, ys = r.xy
            ax.fill(xs, ys, color="white", ec=ec, lw=0.6)


fig, axs = plt.subplots(1, 3, figsize=(19, 6.2), gridspec_kw=dict(width_ratios=[2.4, 1, 1]))
ax = axs[0]
xs_ = 3.0
fill(ax, sect(chs, [0, xs_, 0], [0, 1, 0], [0, 2]), CUT)
fill(ax, sect(C[tn], [0, xs_, 0], [0, 1, 0], [0, 2]), "#e9e2d0")
ax.axhline(50, color="#7a6f5c", lw=3); ax.text(-8, 50.6, "wall", color="#7a6f5c", fontsize=10)
ax.axvline(0, color="#999", lw=0.6, ls="--"); ax.text(0.3, 30.6, "axis leaves the\ncover outline", fontsize=8, color="#555")
ax.axvline(P11.A_SH, color="#c0392b", lw=0.8, ls="--"); ax.text(P11.A_SH + 0.3, 30.6, "shoulder = cut line\nof the real channel", fontsize=8, color="#c0392b")
ax.annotate("", (0, 31.5), (P11.A_SH, 31.5), arrowprops=dict(arrowstyle="<->", color="#333")); ax.text(P11.A_SH / 2 - 4, 31.9, f"{P11.STUB_VIS:.0f} visible", fontsize=9)
ax.annotate("", (P11.A_SH, 52.5), (P11.A_TIP, 52.5), arrowprops=dict(arrowstyle="<->", color="#333")); ax.text(P11.A_SH + 3, 52.9, f"neck {P11.NECK_L:.0f}", fontsize=9)
ax.set_xlim(-12, P11.A_TIP + 14); ax.set_ylim(54, 29); ax.set_aspect("equal")
ax.set_xlabel("along the stub axis, outward (mm)"); ax.set_ylabel("z (mm): 33 = channel front face, 50 = wall")
ax.set_title(f"section along the stub axis (x = {xs_:+.0f} mm off the axis), type {LABEL[tn]} {s.e.f['front_name']} stub, seated", fontsize=10)
for k, (u, ttl) in enumerate(((P11.A_SH - 8.0, "stub, 12 mm from the shoulder: 17 x 17 outer, 3 faces,\nopen to the wall, 1.6 walls, lid-groove line"),
                              (P11.A_SH + 6.0, "neck inside the real channel (assumed 1.0 wall):\n14.7 x 14.7, 0.15 a side, crush ribs 0.3 proud"))):
    ax = axs[k + 1]
    if u > P11.A_SH:
        fill(ax, sect(chs, [u, 0, 0], [1, 0, 0], [1, 2]), CUT)
    fill(ax, sect(C[tn], [u, 0, 0], [1, 0, 0], [1, 2]), "#e9e2d0")
    ax.axhline(50, color="#7a6f5c", lw=3)
    ax.set_xlim(-11, 11); ax.set_ylim(51.5, 31); ax.set_aspect("equal"); ax.set_title(ttl, fontsize=9)
    ax.set_xlabel("across the stub (mm)")
fig.suptitle("Pinrose v11: printed stub + neck in the real 17 x 17 channel (true sections from the print mesh)", fontsize=12)
fig.tight_layout(); fig.savefig(O / "pinrose_v11_neck_section.png", dpi=130); plt.close(fig)
print("sections", flush=True)

# ---------- (d) exploded (type +25)
tn = "p25"
d, nrm, mid = axis_frame(tn)
pl = pv.Plotter(off_screen=True, window_size=(1900, 1400), border=False)
pl.set_background(BG)
off = dict(ring=(0, 0, -45), cover=(0, 0, 0), motor=(0, 0, 25), flange=(0, 0, 25), shaft=(0, 0, 25), coupler=(0, 0, 25), crank=(0, 0, 25),
           strap=(0, 0, 55), strap2=(0, 0, 55), bracket=(0, 0, 95))
add(pl, C[tn], COL["cover"], offset=off["cover"], sil=True)
for n in ("ring", "motor", "flange", "shaft", "coupler", "crank", "strap", "strap2", "bracket"):
    add(pl, L[n], COL[n], offset=off[n])
for st in STUBS[tn].values():
    sh = np.r_[st.dout * 35.0, 0.0]
    add(pl, st.real_channel(length=60.0), CUT, offset=tuple(sh), sil=True)
foc = np.array([mid[0], mid[1], 55.0])
pl.camera_position = [foc + np.array([-260.0, -330.0, 260.0]), foc, (0, 0, 1)]
pl.camera.zoom(0.85)
text(pl, f"exploded, type {LABEL[tn]}: ring - cover with its 2 printed stubs - motor - straps - bracket (same for all types); "
         "blue = the real channels, pulled off the necks", 12)
pl.screenshot(str(O / "pinrose_v11_exploded.png")); pl.close()

# ---------- extra: inside from the wall (bracket off) with the wire path, type +25 and -40
for tn in ("p25", "m40"):
    d, nrm, mid = axis_frame(tn)
    pl = pv.Plotter(off_screen=True, window_size=(1400, 1300), border=False)
    pl.set_background(BG)
    add(pl, C[tn], COL["cover"], sil=True)
    for n in ("motor", "flange", "shaft", "coupler", "strap", "strap2", "crank"):
        add(pl, L[n], COL[n])
    for st in STUBS[tn].values():
        add(pl, st.real_channel(length=40.0), CUT, opacity=0.5)
    wire(pl, tn)
    foc = np.array([mid[0], mid[1], 35.0])
    pl.camera_position = [foc + np.array([0, 0, 400.0]), foc, (nrm[0], nrm[1], 0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 95
    wp = WPJ.get("results", {}).get(tn, {})
    text(pl, f"type {LABEL[tn]} from the wall, bracket off: wire path (red, Ø8) stub - wall opening - over the motor - stub; "
             f"widest bundle {wp.get('max_bundle_diameter_mm', '?')} mm", 12)
    pl.screenshot(str(O / f"pinrose_v11_inside_{tn}.png")); pl.close()
print("done")
