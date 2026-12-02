"""Renders for Pinrose v8: band close-ups (outside / inside / cut for 45 deg), bracket relief v7 vs v8, channel at 0 / +-45
assembled (both sides), exploded."""
import sys
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v8 as P8

pv.OFF_SCREEN = True
O = P8.OUT; A = O / "asm"
L = {n: trimesh.load(A / f"{n}.stl") for n in
     ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
B7 = trimesh.load(P7.OUT / "asm" / "bracket.stl")
COL = dict(cover="#f4f1ea", bracket="#e2dccf", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
CH = "#7fb3d5"
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
F = {f["front_name"]: f for f in P7.side_frames(out1, in1).values()}


def ch(k, a):
    return trimesh.load(A / f"channel_{k}_{a:+.0f}.stl")


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0)):
    mm = m.copy(); mm.apply_translation(offset)
    pl.add_mesh(pvm(mm), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20,
                ambient=0.28, diffuse=0.8)


def view(pl, focal, dirv, dist, up=(0, 0, 1), zoom=1.0):
    focal = np.asarray(focal, float); d = np.asarray(dirv, float); d /= np.linalg.norm(d)
    pl.camera_position = [focal + d * dist, focal, up]
    pl.camera.zoom(zoom)


def pt(f, s, w, z):
    return (P7.lmat(f) @ np.r_[s, w, z, 1.0])[:3]


def odir(f):
    return np.r_[-f["n"], 0.0]


def cut45(f, k):
    """cover with the opening a +45 channel needs (what Eily would cut), for the 3rd panel."""
    lo, hi = P8.admissible(f, 45.0)
    c = (lo + hi) / 2
    hw = P8.CONDUIT_W / 2 / np.cos(np.radians(45)); sh = f["wall"]
    s0, s1 = c - hw - P8.CONDUIT_CLR, c + hw + sh + P8.CONDUIT_CLR
    return trimesh.boolean.difference([L["cover"], P7.box_l(f, s0, s1, -1.0, f["wall"] + 1, P.RIM_Z - P8.BAND_D, P.RIM_Z + 1)], engine="manifold")


# ---------- 1. band close-ups per side: outside / inside / cut for 45 deg + channel + bracket
for k in ("left", "right"):
    f = F[k]
    c = pt(f, 0, 0.8, 41)
    pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(2400, 900), border=False)
    pl.set_background("white")
    pl.subplot(0, 0)
    add(pl, L["cover"], COL["cover"])
    hw, zb, wo = P8.BAND_W / 2, P.RIM_Z - P8.BAND_D, f["wall"] + 0.25
    q = [pt(f, -hw, wo, P.RIM_Z), pt(f, -hw, wo, zb), pt(f, hw, wo, zb), pt(f, hw, wo, P.RIM_Z)]
    pl.add_lines(np.array([q[0], q[1], q[1], q[2], q[2], q[3]]), color="#d04020", width=2)
    view(pl, c, odir(f) + np.r_[0, 0, 0.45] + np.r_[f["t"] * 0.25, 0], 230)
    pl.add_text("1. outside, as printed: wall looks unchanged\n(red line = where the thin band is; not printed)", font_size=10, color="black")
    pl.subplot(0, 1)
    add(pl, L["cover"], COL["cover"])
    view(pl, c, -odir(f) + np.r_[0, 0, 0.55] + np.r_[f["t"] * 0.2, 0], 120)
    pl.add_text(f"2. inside: {P8.BAND_W:g} x {P8.BAND_D:g} band thinned to {P8.BAND_SKIN:g} mm,\nticks below it at centre, 18 mm and 27 mm", font_size=10, color="black")
    pl.subplot(0, 2)
    add(pl, cut45(f, k), COL["cover"])
    add(pl, L["bracket"], COL["bracket"])
    add(pl, ch(k, 45.0), CH, opacity=0.75)
    view(pl, c, odir(f) + np.r_[0, 0, 0.75] + np.r_[f["t"] * 0.35, 0], 260)
    pl.add_text("3. cut for a channel at 45 deg (26.6 mm), bracket on:\nchannel (blue) 10 mm inside, clear of the bracket", font_size=10, color="black")
    pl.screenshot(O / f"pinrose_v8_band_{k}.png"); pl.close()

# ---------- 2. bracket relief: v7 vs v8 (inner side, toward the cover), with the +-45 channels on v8
pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2200, 1300), border=False)
pl.set_background("white")
pl.subplot(0, 0)
add(pl, B7, COL["bracket"])
view(pl, [-43, 80, 45], [0.15, -0.35, -1.0], 330, up=(0, 1, 0))
pl.add_text("v7 bracket: 20 x 10.5 relief, one rib ('cube') per side", font_size=10, color="black")
pl.subplot(0, 1)
add(pl, L["bracket"], COL["bracket"])
for k in ("left", "right"):
    for a in (45.0, -45.0):
        add(pl, ch(k, a), CH, opacity=0.35)
view(pl, [-43, 80, 45], [0.15, -0.35, -1.0], 330, up=(0, 1, 0))
pl.add_text("v8 bracket: relief = room for the channel at any angle -45..+45 deg (blue, 10 mm in),\neach rib split in two (above + below the band), stiffening ribs along the axis", font_size=10, color="black")
pl.screenshot(O / "pinrose_v8_bracket_relief.png"); pl.close()

# ---------- 3. assembled from the wall side (see-through) with the channels at 0, +45, -45
pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(2700, 1100), border=False)
pl.set_background("white")
for i, a in enumerate((0.0, 45.0, -45.0)):
    pl.subplot(0, i)
    add(pl, L["cover"], COL["cover"], opacity=0.35)
    add(pl, L["bracket"], COL["bracket"], opacity=0.6)
    for n in ("strap", "strap2", "motor", "flange", "shaft", "coupler", "crank", "ring"):
        add(pl, L[n], COL[n])
    for k in ("left", "right"):
        add(pl, ch(k, a), CH, opacity=0.7)
    view(pl, [-43, 80, 30], [0.0, -0.15, 1.0], 330, up=(0, 1, 0))
    pl.add_text(f"channel at {a:+.0f} deg, both sides (wall side view, see-through)", font_size=10, color="black")
pl.screenshot(O / "pinrose_v8_channels_assembled.png"); pl.close()

# ---------- 4. exploded (toward the wall)
off = dict(cover=0, crank=55, coupler=55, shaft=55, flange=55, motor=55, strap=95, strap2=95, ring=125, bracket=150)
pl = pv.Plotter(off_screen=True, window_size=(1600, 1400), border=False)
pl.set_background("white")
for n, dz in off.items():
    add(pl, L[n], COL[n], offset=(0, 0, dz))
view(pl, [-43, 65, 100], [-1.0, -0.75, 0.5], 520)
pl.add_text("v8 exploded (toward the wall): band cover | motor + crank | straps | ring | relieved bracket", font_size=10, color="black")
pl.screenshot(O / "pinrose_v8_exploded.png"); pl.close()
print("renders ok")
