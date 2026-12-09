"""Renders for Pinrose v12 (7 unit sets, continuous channel through each unit):
 front_all7     all 7 types from the room, each on ONE straight horizontal real channel that runs through the unit
 unit_<type>    per type, one unit alone, no outside channels: front (room) / side / back (wall side, with its bracket)
 exploded       type +25: ring - cover - motor - straps - bracket - channel
 inside_m40     steepest type -40: from the wall with the bracket off (channel through the cover) + its bracket from the cover side
"""
import sys, json
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v12 as P12

pv.OFF_SCREEN = True
O = P12.OUT; A = O / "asm"
L = {n: trimesh.load(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
C = {tn: trimesh.load(A / f"cover_{tn}.stl") for tn in P12.TYPES}
B = {tn: trimesh.load(A / f"bracket_{tn}.stl") for tn in P12.TYPES}
CH = {tn: trimesh.load(A / f"channel_{tn}.stl") for tn in P12.TYPES}
BL = json.loads((O / "build_log.json").read_text())
CJ = json.loads((O / "chans.json").read_text())
COL = dict(cover="#f4f1ea", bracket="#d9d1c0", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
PVC = "#ffffff"; WALL = "#b8b0a2"; CUT = "#9cc7e6"; BG = "#e4e7eb"
LAB = {tn: (P12.LABEL[tn] if P12.LABEL[tn] == "0" else P12.LABEL[tn]) + "°" for tn in P12.TYPES}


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
    nrm = np.array([-d[1], d[0]])
    a0, a1 = CJ[tn]["a_in"]
    mid = np.asarray(CJ[tn]["q"]) + np.asarray(CJ[tn]["d"]) * (a0 + a1) / 2
    return d, nrm, mid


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


# ---------- all 7 from the front, each on one horizontal straight channel through the unit
imgs = []
for tn in P12.TYPES:
    d, nrm, mid = frame(tn)
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    add(pl, wall_plane(np.r_[mid, 0]), WALL)
    add(pl, CH[tn], PVC, sil=True)
    add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
    foc = np.array([mid[0], mid[1], 25.0])
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 120
    text(pl, f"type {LAB[tn]}  (cover_{tn} + pinruswall_{tn})   {BL['types'][tn]['units']} units", 18)
    text(pl, "from the room: one straight channel, in one side and out the other, not cut at the unit", 11, "lower_left")
    fn = O / f"pinrose_v12_front_{tn}.png"
    pl.screenshot(str(fn)); pl.close(); imgs.append(fn)
    print("front", tn, flush=True)
sheet(imgs, 4, O / "pinrose_v12_front_all7.png")

# ---------- per type: one unit, no outside channels: front / side / back
for tn in P12.TYPES:
    d, nrm, mid = frame(tn)
    d3, n3 = np.r_[d, 0.0], np.r_[nrm, 0.0]
    foc = np.r_[C[tn].bounds.mean(0)[:2], 25.0]
    views = {
        "front": ([foc + np.array([0, 0, -600.0]), foc, tuple(n3)], 100, "FRONT (from the room): the two notches, nothing sticks out"),
        "side": ([foc - d3 * 600, foc, (0, 0, 1)], 100, "SIDE, along the channel line, wall at the top: the notch (17.6 x 17.5)"),
        "back": ([foc + np.array([0, 0, 600.0]), foc, tuple(n3)], 100, f"BACK (from the wall): pinruswall_{tn} with its own channel tunnel"),
    }
    files = []
    for k, (cam, sc, lab) in views.items():
        pl = pv.Plotter(off_screen=True, window_size=(1200, 1100), border=False)
        pl.set_background(BG)
        add(pl, C[tn], COL["cover"], sil=True); add(pl, L["ring"], COL["ring"])
        if k in ("back", "side"):
            add(pl, B[tn], COL["bracket"], sil=True)
        pl.camera_position = cam
        pl.enable_parallel_projection(); pl.camera.parallel_scale = sc
        text(pl, f"type {LAB[tn]} - one unit, no outside channels", 15)
        text(pl, lab, 11, "lower_left")
        fn = O / f"_unit_{tn}_{k}.png"
        pl.screenshot(str(fn)); pl.close(); files.append(fn)
    sheet(files, 3, O / f"pinrose_v12_unit_{tn}.png", 0.6)
    for f in files:
        f.unlink()
    print("unit", tn, flush=True)

# ---------- exploded (type +25)
tn = "p25"
d, nrm, mid = frame(tn)
pl = pv.Plotter(off_screen=True, window_size=(1900, 1400), border=False)
pl.set_background(BG)
off = dict(ring=(0, 0, -45), cover=(0, 0, 0), motor=(0, 0, 25), flange=(0, 0, 25), shaft=(0, 0, 25), coupler=(0, 0, 25), crank=(0, 0, 25),
           strap=(0, 0, 55), strap2=(0, 0, 55), bracket=(0, 0, 100), channel=(0, 0, 150))
add(pl, C[tn], COL["cover"], offset=off["cover"], sil=True)
for n in ("ring", "motor", "flange", "shaft", "coupler", "crank", "strap", "strap2"):
    add(pl, L[n], COL[n], offset=off[n])
add(pl, B[tn], COL["bracket"], offset=off["bracket"], sil=True)
chs = P12.prism(P12.strip(np.asarray(CJ[tn]["q"]), np.asarray(CJ[tn]["d"]), np.asarray(CJ[tn]["nrm"]), P12.CH_W / 2, L=200.0), P12.RIM_Z - P12.CH_H, P12.RIM_Z)
add(pl, chs, CUT, offset=off["channel"], sil=True)
foc = np.array([mid[0], mid[1], 70.0])
pl.camera_position = [foc + np.array([-420.0, -300.0, 120.0]), foc, (0, 0, 1)]
pl.camera.zoom(0.95)
text(pl, f"exploded, type {LAB[tn]}: ring - cover (notches) - motor - straps - its own bracket (tunnel over the channel) - "
         "the straight channel on the wall (blue)", 12)
pl.screenshot(str(O / "pinrose_v12_exploded.png")); pl.close()
print("exploded", flush=True)

# ---------- inside, steepest type -40
tn = "m40"
d, nrm, mid = frame(tn)
pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2600, 1300), border=False)
pl.subplot(0, 0); pl.set_background(BG)
add(pl, C[tn], COL["cover"], sil=True)
for n in ("motor", "flange", "shaft", "coupler", "strap", "strap2", "crank"):
    add(pl, L[n], COL[n])
add(pl, CH[tn], CUT, opacity=0.55)
foc = np.array([mid[0], mid[1], 35.0])
pl.camera_position = [foc + np.array([0, 0, 400.0]), foc, (nrm[0], nrm[1], 0)]
pl.enable_parallel_projection(); pl.camera.parallel_scale = 100
c = CHK = BL["types"][tn]
text(pl, f"type {LAB[tn]} from the wall, bracket off: the 17x17 channel (blue) runs straight through, 7.0 mm over the motor", 12)
pl.subplot(0, 1); pl.set_background(BG)
add(pl, B[tn], COL["bracket"], sil=True)
add(pl, CH[tn], CUT, opacity=0.35)
pl.camera_position = [foc + np.array([0, 0, -400.0]) + np.r_[nrm, 0] * -150 + np.r_[d, 0] * 60, foc, (0, 0, -1)]
pl.camera.zoom(1.6)
text(pl, f"pinruswall_{tn} seen from the cover side: tunnel 18 x 17.5 over the channel, lead window, "
         f"2nd screw at y {c['second_wall_screw_y']:g}, label '{P12.LABEL[tn]}'", 12)
pl.screenshot(str(O / "pinrose_v12_inside_m40.png")); pl.close()
print("done")
