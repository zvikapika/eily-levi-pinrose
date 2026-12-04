"""Renders for Pinrose v9: band close-ups (outside / inside with ticks / cut for tilt 20), pass-through at tilt 0 / +20 / -20
assembled (see-through, with the wire path), bracket relief v8 vs v9, exploded."""
import sys, json
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v8 as P8
import pinrose_v9 as P9

pv.OFF_SCREEN = True
O = P9.OUT; A = O / "asm"
L = {n: trimesh.load(A / f"{n}.stl") for n in
     ["cover", "bracket", "strap", "strap2", "ring", "motor", "flange", "shaft", "coupler", "crank"]}
B8 = trimesh.load(P8.OUT / "asm" / "bracket.stl")
BL = json.loads((O / "build_log.json").read_text())
WPJ = json.loads((O / "wirepath.json").read_text()) if (O / "wirepath.json").exists() else dict(paths={}, results={})
COL = dict(cover="#f4f1ea", bracket="#e2dccf", strap="#f7f5f0", strap2="#f7f5f0", ring="#efe9dc", motor="#9ea4ab",
           flange="#8a9097", shaft="#6d7279", coupler="#c9a23a", crank="#3a3a3a")
CH = "#7fb3d5"; WIRE = "#d0402a"
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
F = {f["front_name"]: f for f in FK.values()}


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


def opened(tk):
    cut = [P9.band_open(FK[k], *sd["cut_s"]) for k, sd in BL["passthrough"][tk]["sides"].items()]
    return trimesh.boolean.difference([L["cover"]] + cut, engine="manifold")


def chans(tk):
    return [trimesh.load(A / f"channel_pass{tk}_{F[FK[k]['front_name']]['front_name']}.stl") for k in BL["passthrough"][tk]["sides"]]


def wire(pl, tk, r=4.0):
    p = WPJ["paths"].get(tk)
    if not p:
        return
    p = np.asarray(p)
    k = max(1, len(p) // 60)
    q = p[::k]
    if len(q) < 4:
        return
    # light smoothing for display
    qs = q.copy()
    for _ in range(3):
        qs[1:-1] = (qs[:-2] + qs[1:-1] * 2 + qs[2:]) / 4
    sp = pv.Spline(qs, 200).tube(radius=r)
    pl.add_mesh(sp, color=WIRE, opacity=0.9, smooth_shading=True)


tilt_side = {}   # (tilt, side) -> cut name
for tk, ptd in BL["passthrough"].items():
    for k, sd in ptd["sides"].items():
        tilt_side[(tk, FK[k]["front_name"])] = sd

# ---------- 1. band close-ups per side: outside / inside (ticks) / cut for tilt 20 (steep side) with channel + bracket
for k in ("left", "right"):
    f = F[k]
    c = pt(f, 0, 0.8, 41)
    pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(2400, 900), border=False)
    pl.set_background("white")
    pl.subplot(0, 0)
    add(pl, L["cover"], COL["cover"])
    hw, zb, wo = P9.BAND_W / 2, P.RIM_Z - P9.BAND_D, f["wall"] + 0.25
    q = [pt(f, -hw, wo, P.RIM_Z), pt(f, -hw, wo, zb), pt(f, hw, wo, zb), pt(f, hw, wo, P.RIM_Z)]
    pl.add_lines(np.array([q[0], q[1], q[1], q[2], q[2], q[3]]), color="#d04020", width=2)
    view(pl, c, odir(f) + np.r_[0, 0, 0.45] + np.r_[f["t"] * 0.25, 0], 250)
    pl.add_text(f"1. {k} side, outside, as printed: wall unchanged\n(red line = the {P9.BAND_W:g} mm thin band; not printed)", font_size=10, color="black")
    pl.subplot(0, 1)
    add(pl, L["cover"], COL["cover"])
    for s, Lt in P9.TICKS:
        lab = {0.0: "0", 10.5: "+10.5", -10.5: "-10.5", 7.0: "+7", 21.0: "+21", -21.0: "-21"}[s]
        pl.add_point_labels([pt(f, s, -1.5, zb - Lt - 2.0)], [lab], font_size=14, point_size=1, shape_opacity=0.0,
                            text_color="#b03018", always_visible=True, show_points=False)
    view(pl, c + np.r_[0, 0, -4], -odir(f) + np.r_[0, 0, 0.5] + np.r_[f["t"] * 0.1, 0], 135)
    pl.add_text("2. inside: 42 x 17.5 band, 0.8 mm skin; ticks below it (+ = toward the tip):\n"
                "0 centre, +-10.5 tilt-0 cut, +7 tilt-20 steep cut end, +-21 band edges", font_size=10, color="black")
    pl.subplot(0, 2)
    # tilt where this side is the steep one
    tk = next(t for t in ("+20", "-20") if tilt_side[(t, k)]["cut"] == "tilt20_steep")
    add(pl, opened(tk), COL["cover"])
    add(pl, L["bracket"], COL["bracket"])
    ch = [m for m, kk in zip(chans(tk), [FK[x]["front_name"] for x in BL["passthrough"][tk]["sides"]]) if kk == k][0]
    add(pl, ch, CH, opacity=0.75)
    sd = tilt_side[(tk, k)]
    view(pl, c, odir(f) + np.r_[0, 0, 0.75] + np.r_[f["t"] * 0.35, 0], 280)
    pl.add_text(f"3. tilt {tk}: this side is hit at {sd['incidence_deg']:.0f} deg -> cut from -21 to +7\n"
                f"(28 mm); channel (blue) 10 mm inside, clear of the bracket", font_size=10, color="black")
    pl.screenshot(O / f"pinrose_v9_band_{k}.png"); pl.close()

# ---------- 2. bracket relief: v8 vs v9 (inner side, toward the cover), with the pass-through channels on v9
pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(3000, 1300), border=False)
pl.set_background("white")
pl.subplot(0, 0)
add(pl, B8, COL["bracket"])
view(pl, [-43, 80, 45], [0.15, -0.35, -1.0], 330, up=(0, 1, 0))
pl.add_text("v8 bracket: relief for a 27 mm band", font_size=10, color="black")
pl.subplot(0, 1)
add(pl, L["bracket"], COL["bracket"])
view(pl, [-43, 80, 45], [0.15, -0.35, -1.0], 330, up=(0, 1, 0))
pl.add_text("v9 bracket: relief for the 42 mm band, lock ribs moved out,\n5 x 6 mm extra rib on the axis (y 101.5-116)", font_size=10, color="black")
pl.subplot(0, 2)
add(pl, L["bracket"], COL["bracket"])
for k in ("left", "right"):
    for a in (45.0, -45.0):
        for nm in ("lo", "hi"):
            add(pl, trimesh.load(A / f"channel_single_{k}_{a:+.0f}_{nm}.stl"), CH, opacity=0.25)
view(pl, [-43, 80, 45], [0.15, -0.35, -1.0], 330, up=(0, 1, 0))
pl.add_text("v9 bracket: relief = room for the channel anywhere in the 42 mm band at 0..45 deg (blue = the extremes),\n"
            "lock ribs split and moved 10 mm past the band edges, stiffening ribs along the axis", font_size=10, color="black")
pl.screenshot(O / "pinrose_v9_bracket_relief.png"); pl.close()

# ---------- 3. pass-through at tilt 0 / +20 / -20, from the wall side (see-through), wire path in red
pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(2700, 1150), border=False)
pl.set_background("white")
for i, tk in enumerate(("+0", "+20", "-20")):
    pl.subplot(0, i)
    add(pl, opened(tk), COL["cover"], opacity=0.35)
    add(pl, L["bracket"], COL["bracket"], opacity=0.5)
    for n in ("strap", "strap2", "motor", "flange", "shaft", "coupler", "crank", "ring"):
        add(pl, L[n], COL[n])
    for m in chans(tk):
        add(pl, m, CH, opacity=0.7)
    wire(pl, tk)
    r = WPJ["results"].get(tk, {})
    view(pl, [-43, 80, 30], [0.0, -0.15, 1.0], 340, up=(0, 1, 0))
    pl.add_text(f"tilt {tk} deg: channel through both sides (wall side view, see-through)\n"
                f"red = 8 mm wire bundle path; widest bundle that passes: {r.get('max_bundle_diameter_mm', '?')} mm", font_size=10, color="black")
pl.screenshot(O / "pinrose_v9_passthrough_assembled.png"); pl.close()

# 3b. same, oblique from the side to show the bundle height vs motor and bracket
pl = pv.Plotter(off_screen=True, shape=(1, 3), window_size=(2700, 1000), border=False)
pl.set_background("white")
for i, tk in enumerate(("+0", "+20", "-20")):
    pl.subplot(0, i)
    add(pl, opened(tk), COL["cover"], opacity=0.25)
    add(pl, L["bracket"], COL["bracket"], opacity=0.45)
    for n in ("strap", "strap2", "motor", "flange", "shaft", "coupler", "crank", "ring"):
        add(pl, L[n], COL[n])
    for m in chans(tk):
        add(pl, m, CH, opacity=0.6)
    wire(pl, tk)
    view(pl, [-43, 85, 30], [0.25, -1.0, 0.55], 260, up=(0, 0, 1))
    pl.add_text(f"tilt {tk}: wires (red, 8 mm) over the motor, under the bracket", font_size=10, color="black")
pl.screenshot(O / "pinrose_v9_passthrough_side.png"); pl.close()

# ---------- 4. exploded (toward the wall)
off = dict(cover=0, crank=55, coupler=55, shaft=55, flange=55, motor=55, strap=95, strap2=95, ring=125, bracket=150)
pl = pv.Plotter(off_screen=True, window_size=(1600, 1400), border=False)
pl.set_background("white")
for n, dz in off.items():
    add(pl, L[n], COL[n], offset=(0, 0, dz))
view(pl, [-43, 65, 100], [-1.0, -0.75, 0.5], 540)
pl.add_text("v9 exploded (toward the wall): 42 mm band cover | motor + crank | straps | ring | relieved bracket", font_size=10, color="black")
pl.screenshot(O / "pinrose_v9_exploded.png"); pl.close()
print("renders ok")
