"""Renders for Pinrose v10: front views of the 5 types on a horizontal channel (as seen from the room), outside close-ups of
the notches, inside views (channel ends, guide fins, stops, crush ribs, wire path), exploded view."""
import sys, json
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v10 as P10

pv.OFF_SCREEN = True
O = P10.OUT; A = O / "asm"
L = {n: trimesh.load(A / f"{n}.stl") for n in ["bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
C = {tn: trimesh.load(A / f"cover_{tn}.stl") for tn in P10.TYPES}
BL = json.loads((O / "build_log.json").read_text())
WPJ = json.loads((O / "wirepath.json").read_text()) if (O / "wirepath.json").exists() else dict(paths={})
COL = dict(cover="#f4f1ea", bracket="#d9d1c0", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
PVC = "#ffffff"; WALL = "#b8b0a2"; WIRE = "#d0402a"; NEW = "#e0a050"
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
LABEL = {"t0": "0°", "p12": "+12°", "m14": "-14°", "p25": "+25°", "m27": "-27°", "p38": "+38°", "m40": "-40°"}


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0), edges=False):
    mm = m.copy(); mm.apply_translation(offset)
    pl.add_mesh(pvm(mm), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20,
                ambient=0.3, diffuse=0.8, show_edges=edges, edge_color="#bbbbbb", line_width=0.3)


def ends(tn):
    E, q, d = P10.ends_for(FK, P10.TYPES[tn], BL["types"][tn]["line_offset_mm"])
    return E, q, d


def channel_full(tn, outside=140.0, hollow=True):
    """the two real channel pieces: from far outside to the square end inside the unit (hollow U open to the wall + lid)."""
    E, q, d = ends(tn)
    ms = []
    for e in E.values():
        o = P.prism(e.poly(-outside, e.a_end, -8.5, 8.5), 33.0, 50.0)
        if hollow:
            b = P.prism(e.poly(-outside - 1, e.a_end + 1, -7.5, 7.5), 34.0, 49.0)
            o = trimesh.boolean.difference([o, b], engine="manifold")
        ms.append(o)
    return ms


def wall_plane(c, size=420):
    w = trimesh.creation.box(extents=[size, size, 2.0]); w.apply_translation([c[0], c[1], 51.0]); return w


def stop_parts(tn):
    """fins/stops/ribs of a type = cover minus the bare v9-shell (for highlighting)."""
    E, q, d = ends(tn)
    from shapely.ops import unary_union
    gs = []
    for e in E.values():
        fins, ribs = e.fin_plans(in1)
        gs += fins + ribs
    u = unary_union([g.buffer(0.02, join_style="mitre") for g in gs]).simplify(0.01)
    ms = [P.prism(g, 0.0, P10.FIN_TOP + 0.02) for g in getattr(u, "geoms", [u])]
    ms = [m for m in ms if m.is_volume]
    hl = trimesh.boolean.union(ms, engine="manifold")
    return trimesh.boolean.intersection([C[tn], hl], engine="manifold")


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


# ---------- 1. front views (from the room), channel horizontal
centre = np.array([P.AXIS_X, 75.0, 25.0])
imgs = []
for tn, tau in P10.TYPES.items():
    E, q, d = ends(tn)
    nrm = np.array([-d[1], d[0]])
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background("white")
    add(pl, wall_plane(centre), WALL)
    for m in channel_full(tn):
        add(pl, m, PVC)
    add(pl, C[tn], COL["cover"]); add(pl, L["ring"], COL["ring"])
    pl.add_mesh(pvm(C[tn]), color=COL["cover"], silhouette=dict(color="#6b6458", line_width=2.0), opacity=1.0, ambient=0.3)
    foc = np.r_[q, 25.0] * 0 + np.array([q[0], q[1], 25.0])
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 130
    pl.add_text(f"type {LABEL[tn]}  (cover_{tn})   {BL['types'][tn]['units']} units", font_size=20, color="#222222", position="upper_left")
    pl.add_text("front view from the room: the channel runs straight into the unit's outline, its square end is hidden inside", font_size=11,
                color="#444444", position="lower_left")
    fn = O / f"pinrose_v10_front_{tn}.png"
    pl.screenshot(str(fn)); pl.close(); imgs.append(fn)
    print("front", tn, flush=True)
from PIL import Image
ims = [Image.open(f) for f in imgs]
NC = 4
w0, h0 = ims[0].width, ims[0].height
strip = Image.new("RGB", (w0 * NC, h0 * ((len(ims) + NC - 1) // NC)), "white")
for k, i in enumerate(ims):
    strip.paste(i, ((k % NC) * w0, (k // NC) * h0))
strip = strip.resize((strip.width // 2, strip.height // 2), Image.LANCZOS)
strip.save(O / "pinrose_v10_front_all7.png")

# ---------- 2. outside close-up of both notches (front-oblique, wall removed so the notch shape reads)
for tn in ("t0", "m40"):
    E, q, d = ends(tn)
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2400, 1100), border=False)
    for j, e in enumerate(E.values()):
        pl.subplot(0, j); pl.set_background("white")
        add(pl, C[tn], COL["cover"])
        for m in channel_full(tn, outside=60.0):
            add(pl, m, PVC, opacity=1.0)
        c = np.r_[e.c0, 41.0]
        out = np.r_[-e.din, 0.0]
        nrm3 = np.r_[-d[1], d[0], 0.0]
        pl.camera_position = [c + out * 150 + np.array([0, 0, -190.0]) + nrm3 * 70, c + np.array([0, 0, -10.0]), tuple(nrm3)]
        pl.camera.zoom(1.0)
        pl.add_text(f"{LABEL[tn]}  {e.f['front_name']} side: incidence {e.inc:.1f}°, notch {e.s1 - e.s0:.1f} mm along the wall", font_size=14, color="#222222")
    pl.screenshot(str(O / f"pinrose_v10_notch_{tn}.png")); pl.close()
    print("notch", tn, flush=True)

# ---------- 3. inside views: channel ends, fins, stop lips, ribs, wire path (view from the wall side, bracket hidden)
for tn in ("t0", "p25", "p38", "m40"):
    E, q, d = ends(tn)
    hl = stop_parts(tn)
    pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2400, 1150), border=False)
    for j in range(2):
        pl.subplot(0, j); pl.set_background("white")
        add(pl, C[tn], COL["cover"], opacity=1.0)
        add(pl, hl, NEW)
        for n in ("motor", "flange", "shaft", "coupler", "strap", "strap2", "crank"):
            add(pl, L[n], COL[n])
        for m in channel_full(tn, outside=50.0):
            add(pl, m, "#9cc7e6", opacity=0.55 if j == 1 else 1.0)
        if j == 1:
            wire(pl, tn)
        foc = np.array([q[0], q[1], 35.0])
        if j == 0:
            pl.camera_position = [foc + np.array([-80.0, -150.0, 210.0]), foc, (0, 1, 0)]
            pl.camera.zoom(1.5)
            pl.add_text(f"{LABEL[tn]}: inside, seen from the wall (bracket off). Orange = new guide fins, stop lips, crush ribs", font_size=13, color="#222222")
        else:
            pl.camera_position = [foc + np.array([0, 0, 400.0]), foc, (0, 1, 0)]
            pl.enable_parallel_projection(); pl.camera.parallel_scale = 70
            pl.add_text(f"from the wall, straight on: gap between the 2 channel ends {BL['types'][tn]['end_gap_between_channel_ends_mm']:.1f} mm, "
                        f"wire path (red, Ø8)", font_size=13, color="#222222")
    pl.screenshot(str(O / f"pinrose_v10_inside_{tn}.png")); pl.close()
    print("inside", tn, flush=True)

# ---------- 4. bracket (one for all types) with every type's channel ends
pl = pv.Plotter(off_screen=True, window_size=(1400, 1400), border=False)
pl.set_background("white")
add(pl, L["bracket"], COL["bracket"])
cols = dict(t0="#4f8fc0", p12="#57a773", m14="#a7c957", p25="#e07a5f", m27="#9b5de5", p38="#f2b134", m40="#c0392b")
for tn in P10.TYPES:
    for m in channel_full(tn, outside=8.0, hollow=False):
        add(pl, m, cols[tn], opacity=0.35)
foc = np.array([P.AXIS_X, 70.0, 45.0])
pl.camera_position = [foc + np.array([0, 0, 400.0]), foc, (0, 1, 0)]
pl.enable_parallel_projection(); pl.camera.parallel_scale = 90
pl.add_text("bracket, seen from the wall: one bracket for all 7 types; colour = channel ends of the 7 types", font_size=12, color="#222222")
pl.screenshot(str(O / "pinrose_v10_bracket.png")); pl.close()
print("bracket", flush=True)

# ---------- 5. exploded (type +36)
tn = "m40"
pl = pv.Plotter(off_screen=True, window_size=(1800, 1400), border=False)
pl.set_background("white")
off = dict(ring=(0, 0, -45), cover=(0, 0, 0), motor=(0, 0, 25), flange=(0, 0, 25), shaft=(0, 0, 25), coupler=(0, 0, 25), crank=(0, 0, 25),
           strap=(0, 0, 55), strap2=(0, 0, 55), bracket=(0, 0, 95), channel=(0, 0, 135))
add(pl, C[tn], COL["cover"], offset=off["cover"])
add(pl, stop_parts(tn), NEW, offset=off["cover"])
for n in ("ring", "motor", "flange", "shaft", "coupler", "crank", "strap", "strap2", "bracket"):
    add(pl, L[n], COL[n], offset=off[n])
for m in channel_full(tn, outside=40.0):
    add(pl, m, "#9cc7e6", offset=off["channel"])
foc = np.array([P.AXIS_X, 65.0, 65.0])
pl.camera_position = [foc + np.array([-260.0, -330.0, 260.0]), foc, (0, 0, 1)]
pl.camera.zoom(0.8)
pl.add_text("exploded, type -40: ring - cover (orange: fins / stops) - motor - straps - bracket - the 2 channel ends (on the wall)", font_size=13, color="#222222")
pl.screenshot(str(O / "pinrose_v10_exploded.png")); pl.close()
print("done")
