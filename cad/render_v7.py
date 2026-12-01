"""Renders for Pinrose v7: opening close-ups (outside + inside), bracket relief, exploded, alt open variants."""
import sys
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7

pv.OFF_SCREEN = True
O = P7.OUT; A = O / "asm"
L = {n: trimesh.load(A / f"{n}.stl") for n in
     ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank",
      "cover_open_left", "cover_open_right", "conduit_test_left", "conduit_test_right"]}
B6 = trimesh.load(P6.OUT / "asm" / "bracket.stl")
COL = dict(cover="#f4f1ea", bracket="#e2dccf", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a", conduit="#ffffff")
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
F = {f["front_name"]: f for f in P7.side_frames(out1, in1).values()}


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, offset=(0, 0, 0), edges=False):
    mm = m.copy(); mm.apply_translation(offset)
    pl.add_mesh(pvm(mm), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20,
                ambient=0.28, diffuse=0.8, show_edges=edges, edge_color="#999999", line_width=0.3)


def view(pl, focal, dirv, dist, up=(0, 0, 1), zoom=1.0):
    focal = np.asarray(focal, float); d = np.asarray(dirv, float); d /= np.linalg.norm(d)
    pl.camera_position = [focal + d * dist, focal, up]
    pl.camera.zoom(zoom)


def pt(f, s, w, z):
    return (P7.lmat(f) @ np.r_[s, w, z, 1.0])[:3]


def out_dir(f):
    return np.r_[-f["n"], 0.0]


# ---------- 1. opening close-ups: KO cover outside / inside, knocked-out + channel
for k in ("left", "right"):
    f = F[k]
    c = pt(f, 0, 0.8, 41)
    pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(2400, 900), border=False)
    pl.set_background("white")
    pl.subplot(0, 0)
    add(pl, L["cover"], COL["cover"])
    hw, zb, wo = P7.NOTCH_W / 2, P.RIM_Z - P7.NOTCH_D, f["wall"] + 0.25
    ring_pts = np.array([pt(f, -hw, wo, P.RIM_Z), pt(f, -hw, wo, zb), pt(f, hw, wo, zb), pt(f, hw, wo, P.RIM_Z)])
    pl.add_lines(np.array([ring_pts[0], ring_pts[1], ring_pts[1], ring_pts[2], ring_pts[2], ring_pts[3]]), color="#d04020", width=2)
    view(pl, c, out_dir(f) * 1.0 + np.r_[0, 0, 0.45] + np.r_[f["t"] * 0.25, 0], 230, up=(0, 0, 1))
    pl.add_text(f"1. outside, as printed: wall unchanged\n(red line = where the hidden score is; not printed)", font_size=10, color="black")
    pl.subplot(0, 1)
    add(pl, L["cover"], COL["cover"])
    view(pl, c, -out_dir(f) * 1.0 + np.r_[0, 0, 0.55] + np.r_[f["t"] * 0.2, 0], 140, up=(0, 0, 1))
    pl.add_text(f"2. inside: U-score 1.0 wide, 0.8 deep\n(0.8 mm skin left), outlines {P7.NOTCH_W:g} x {P7.NOTCH_D:g}", font_size=10, color="black")
    pl.subplot(0, 2)
    add(pl, L[f"cover_open_{k}"], COL["cover"])
    add(pl, L["bracket"], COL["bracket"])
    add(pl, L[f"conduit_test_{k}"], "#7fb3d5", opacity=0.75)
    view(pl, c, out_dir(f) * 1.0 + np.r_[0, 0, 0.75] + np.r_[f["t"] * 0.35, 0], 260, up=(0, 0, 1))
    pl.add_text(f"3. panel knocked out, bracket on (wall side up): a {P7.CONDUIT_W:g} x {P7.CONDUIT_H:g}\nchannel (blue) passes under the bracket relief, {P7.CONDUIT_IN:g} mm inside", font_size=10, color="black")
    pl.screenshot(O / f"pinrose_v7_opening_{k}.png"); pl.close()

# ---------- 2. bracket relief: v6 vs v7 bracket from the inner side (toward the cover)
pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2200, 1300), border=False)
pl.set_background("white")
for i, (m, t) in enumerate(((B6, "v6 bracket (inner side): side ribs ('cubes') at y 59-80"),
                            (L["bracket"], "v7 bracket: 20 x 10.5 relief on both sides, ribs moved 6-7 mm,\n2 stiffening ribs beside the y 95 wall screw"))):
    pl.subplot(0, i)
    add(pl, m, COL["bracket"], edges=False)
    view(pl, [-43, 70, 45], [0.15, -0.35, -1.0], 330, up=(0, 1, 0), zoom=1.0)
    pl.add_text(t, font_size=10, color="black")
pl.screenshot(O / "pinrose_v7_bracket_relief.png"); pl.close()

# ---------- 3. assembled from the wall side, see-through, with both channels
pl = pv.Plotter(off_screen=True, window_size=(1600, 1400), border=False)
pl.set_background("white")
add(pl, L["cover"], COL["cover"], opacity=0.35)
add(pl, L["bracket"], COL["bracket"], opacity=0.55)
for n in ("strap", "strap2", "motor", "flange", "shaft", "coupler", "crank", "ring"):
    add(pl, L[n], COL[n])
for k in ("left", "right"):
    add(pl, L[f"conduit_test_{k}"], "#7fb3d5", opacity=0.6)
view(pl, [-43, 65, 30], [-0.35, -0.45, 1.0], 360, up=(0, 1, 0))
pl.add_text("v7 from the wall side (see-through): channel test bodies (blue) at the middle of both straight sides", font_size=10, color="black")
pl.screenshot(O / "pinrose_v7_assembled_channels.png"); pl.close()

# ---------- 4. exploded (toward the wall)
off = dict(cover=0, crank=55, coupler=55, shaft=55, flange=55, motor=55, strap=95, strap2=95, ring=125, bracket=150)
pl = pv.Plotter(off_screen=True, window_size=(1600, 1400), border=False)
pl.set_background("white")
for n, dz in off.items():
    add(pl, L[n], COL[n], offset=(0, 0, dz))
view(pl, [-43, 65, 100], [-1.0, -0.75, 0.5], 520, up=(0, 0, 1))
pl.add_text("v7 exploded (toward the wall): knock-out cover | motor + crank | straps | ring | relieved bracket", font_size=10, color="black")
pl.screenshot(O / "pinrose_v7_exploded.png"); pl.close()

# ---------- 5. alt: the open-side pair from the front (tip up)
pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(1800, 1300), border=False)
pl.set_background("white")
for i, k in enumerate(("left", "right")):
    pl.subplot(0, i)
    add(pl, L[f"cover_open_{k}"], COL["cover"])
    view(pl, [-43, 67, 25], [0.9 if k == "left" else -0.9, -0.3, -0.75], 340, up=(0, 1, 0))
    pl.add_text(f"alternative: pinrus_v7_open_{k}.stl\n(seen from the front, tip up: opening on the {k})", font_size=11, color="black")
pl.screenshot(ALT := (P7.ALT / "pinrose_v7_open_pair_front.png")); pl.close()
print("renders ok")
