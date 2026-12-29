"""Renders for Pinrose v21 (easier nut insertion). Reads out_v20 + out_v21 covers.
 out_v21/pinrose_v21_bosses_before_after.png  close-up 3D of one boss pair (left side, strap 1 + strap 2), v20 (top) vs v21 (bottom),
                                              looking into the strap-1 mouth (toward the cup) and into the strap-2 mouth (toward the tip);
                                              cover lying face down as when you insert the nuts; new landings blue, M3 nuts grey
 out_v21/pinrose_v21_slot_section.png        sections through the slots: side cut along the slot axis (x = -59) and plan cut at
                                              nut height (z 10.7), v20 vs v21, with the nut seated / on the landing and the numbers
"""
import sys
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import Polygon, MultiPolygon, box as sbox
from shapely.ops import unary_union
from shapely import affinity
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v21 as P21
import pinrose_v19 as P19

pv.OFF_SCREEN = True
O20, O = P21.REF20, P21.OUT
TN = sys.argv[1] if len(sys.argv) > 1 else "t0"
c20 = trimesh.load(O20 / f"cover_{TN}.stl"); c21 = trimesh.load(O / f"cover_{TN}.stl")
RIM = P19.inner_outline(c20)
BOS = {n: (bx, yb, sy) for n, bx, yb, sy in P21.bosses()}
LEFT = [n for n, (bx, yb, sy) in BOS.items() if bx < P21.V.AXIS_X]
BX = BOS[LEFT[0]][0]
CROP = P21.tbox(BX - 13.5, BX + 13.5, 44.0, 100.0, -0.1, 30.0)
BG = "#e4e7eb"; PLA = "#ece7dc"; NEW = "#8fb8e0"; NUTC = "#80868f"


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def hexa(rot=0.0):
    a = np.radians(90 + rot + np.arange(6) * 60)
    return Polygon(np.c_[P21.NUT_CORNER * np.cos(a), P21.NUT_CORNER * np.sin(a)])


def nut_mesh(x, y, z0):
    m = P21.prism(affinity.translate(hexa(), x, y), z0, z0 + P21.NUT_T)
    h = trimesh.creation.cylinder(radius=1.25, height=10, sections=32); h.apply_translation([x, y, z0])
    return P21.D(m, h)


def landings():
    return [P21.landing(bx, yb, sy, RIM) for bx, yb, sy in BOS.values()]


def nut_spots(ver):
    """(x, y, z0) of the nut shown in front of each left mouth: v21 on the landing, v20 on the front-face floor."""
    r = []
    for n in LEFT:
        bx, yb, sy = BOS[n]
        f = P21.face_y(yb, sy)
        d = (min(P21.LAND_L[sy] - P21.NUT_CORNER - 0.6, 4.3) if ver == 21 else P21.NUT_CORNER + 2.9)
        r.append((bx, f + sy * d, P21.SLOT_BOT_Z + 0.02 if ver == 21 else P21.V.FLOOR_T + 0.02))
    return r


def scene(ver, view):
    c = c21 if ver == 21 else c20
    crop = CROP if view == "cup" else P21.tbox(BX - 13.5, BX + 13.5, 44.0, 97.8, -0.1, 30.0)   # tip view: cut before saddle 2
    cc = P21.I(c, crop)
    pl = pv.Plotter(off_screen=True, window_size=(1000, 900), border=False)
    pl.set_background(BG)
    kw = dict(smooth_shading=False, specular=0.25, specular_power=20, ambient=0.32, diffuse=0.78)
    if ver == 21:
        L = P21.I(P21.U(*landings()), crop)
        pl.add_mesh(pvm(P21.D(cc, L)), color=PLA, **kw)
        pl.add_mesh(pvm(P21.I(L, cc)), color=NEW, **kw)
    else:
        pl.add_mesh(pvm(cc), color=PLA, **kw)
    for x, y, z in nut_spots(ver):
        pl.add_mesh(pvm(nut_mesh(x, y, z)), color=NUTC, specular=0.6, specular_power=30, ambient=0.3, diffuse=0.8)
    n1, n2 = LEFT                      # strap 1 (mouth -y), strap 2 (mouth +y)
    n = n1 if view == "cup" else n2
    bx, yb, sy = BOS[n]
    tgt = np.array([bx, P21.face_y(yb, sy) + sy * 2.0, 9.5])
    pos = tgt + np.array([20.0, sy * 36.0, 26.0])   # in front of the mouth, above, a little from the motor side
    pl.camera_position = [tuple(pos), tuple(tgt), (0, 0, 1)]
    pl.camera.view_angle = 30
    img = pl.screenshot(return_img=True)
    pl.close()
    return Image.fromarray(img)


def font(sz):
    for p in ("/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        try:
            return ImageFont.truetype(p, sz)
        except Exception:
            pass
    return ImageFont.load_default()


def before_after():
    tiles = {(v, w): scene(v, w) for v in (20, 21) for w in ("cup", "tip")}
    W, H = tiles[(20, "cup")].size
    top = 120; left = 0
    img = Image.new("RGB", (2 * W, top + 2 * (H + 60)), BG)
    d = ImageDraw.Draw(img)
    d.text((30, 20), f"Pinrose v21 - easier nut insertion (type {P21.LABEL[TN]}, left boss pair; every type is the same)", fill="black", font=font(40))
    d.text((30, 72), "cover face down, as when you put the nuts in.  grey = M3 nut   blue = new landing", fill="#333", font=font(30))
    cap = {20: "BEFORE v20: slot 6.0 x 3.1, 0.5 chamfer, nut has to be held at the slot height",
           21: "AFTER v21: slot 6.2 x 3.4 + funnel 7.9 x 4.5 + flat landing at the slot floor"}
    for r, v in enumerate((20, 21)):
        y0 = top + r * (H + 60)
        d.text((30, y0 + 8), cap[v], fill="#7a1d18" if v == 20 else "#14508a", font=font(32))
        for cI, w in enumerate(("cup", "tip")):
            img.paste(tiles[(v, w)], (left + cI * W, y0 + 60))
            d.text((left + cI * W + 20, y0 + 60 + H - 50), "strap 1 mouth (toward the cup)" if w == "cup" else "strap 2 mouth (toward the tip)",
                   fill="#222", font=font(28))
    p = O / "pinrose_v21_bosses_before_after.png"
    img.save(p)
    print(p)


def even_odd(loops):
    polys = [Polygon(l) for l in loops if len(l) >= 4]
    polys = [p.buffer(0) for p in polys if p.area > 1e-4]
    g = Polygon()
    for p in polys:
        g = g.symmetric_difference(p)
    return g


def sec(m, origin, normal, cols):
    s = m.section(plane_origin=origin, plane_normal=normal)
    if s is None:
        return Polygon()
    return even_odd([np.asarray(e)[:, cols] for e in s.discrete])


def fill(ax, g, col, ec="#333", lw=0.6, alpha=1.0, ls="-"):
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        ax.add_patch(MPoly(np.asarray(p.exterior.coords), closed=True, fc=col, ec=ec, lw=lw, alpha=alpha, ls=ls))
        for h in p.interiors:
            ax.add_patch(MPoly(np.asarray(h.coords), closed=True, fc="white", ec=ec, lw=lw, ls=ls))


def section_fig():
    n1, n2 = LEFT
    bx = BX
    fig, axs = plt.subplots(2, 2, figsize=(20, 15), gridspec_kw=dict(width_ratios=[1.35, 1]))
    for r, (v, c) in enumerate(((20, c20), (21, c21))):
        # side cut along the slot axis
        ax = axs[r, 0]
        g = sec(c, [bx, 0, 0], [1, 0, 0], [1, 2])
        g = g.intersection(sbox(44, -1, 100, 22))
        fill(ax, g, "#e6dfcf" if v == 20 else "#dfe7ef")
        if v == 21:
            L = unary_union([sbox(*(lambda a: (a[0], P21.LAND_Z0 + 0.5, a[1], P21.SLOT_BOT_Z))(P21.land_range(BOS[n][1], BOS[n][2])[0])) for n in LEFT])
            fill(ax, L.intersection(g), NEW, alpha=0.8)
        # nut seated in strap 1 (after the screw pulled it up), nut waiting in front of strap 2
        yb1 = BOS[n1][1]
        ax.add_patch(plt.Rectangle((yb1 - P21.NUT_CORNER, P21.SLOT_TOP_Z - P21.NUT_T), 2 * P21.NUT_CORNER, P21.NUT_T, fc=NUTC, ec="k", lw=0.8))
        ax.plot([yb1, yb1], [P21.EAR_TOP_Z - P21.SCREW_L, P21.EAR_TOP_Z], "k--", lw=1)
        ax.text(yb1, P21.EAR_TOP_Z + 0.3, "M3x10 screw axis", ha="center", fontsize=10)
        x2, y2, z2 = nut_spots(v)[1]
        ax.add_patch(plt.Rectangle((y2 - P21.NUT_CORNER, z2), 2 * P21.NUT_CORNER, P21.NUT_T, fc=NUTC, ec="k", lw=0.8))
        yb2 = BOS[n2][1]
        ax.annotate("", xy=(yb2 + 1.0, z2 + 1.2), xytext=(y2 - 1.0, z2 + 1.2), arrowprops=dict(arrowstyle="->", lw=2, color="#c0392b"))
        f1 = P21.face_y(yb1, -1); f2 = P21.face_y(yb2, 1)
        if v == 21:
            ax.annotate("slot 3.4 high\n(z 9.0 - 12.4)", xy=(yb1 + 2.0, 10.7), xytext=(yb1 + 3.0, 4.2), fontsize=10, arrowprops=dict(arrowstyle="->"))
            ax.annotate("funnel mouth 4.5 high\nroof 45 deg (no support)", xy=(f2 - 0.4, 13.1), xytext=(f2 + 2.5, 17.5), fontsize=10, arrowprops=dict(arrowstyle="->"))
            ax.annotate(f"landing, top = slot floor z 9.0\n{P21.LAND_L[1]:g} mm long", xy=(f2 + 6, 8.0), xytext=(f2 + 3.0, 3.8), fontsize=10, arrowprops=dict(arrowstyle="->"))
            ax.annotate(f"landing {P21.LAND_L[-1]:g} mm", xy=(f1 - 6, 8.0), xytext=(f1 - 9.5, 3.8), fontsize=10, arrowprops=dict(arrowstyle="->"))
            ax.annotate("2.6 above the nut (unchanged)", xy=(yb1 - 1.0, 13.7), xytext=(yb1 - 13.5, 18.0), fontsize=10, arrowprops=dict(arrowstyle="->"))
        else:
            ax.annotate("slot 3.1 high (z 9.3 - 12.4)", xy=(yb1 + 2.0, 10.8), xytext=(yb1 + 3.0, 4.2), fontsize=10, arrowprops=dict(arrowstyle="->"))
            ax.annotate("no landing: the nut has to be\nheld 6.3 mm above the floor", xy=(y2, z2 + 2.4), xytext=(f2 + 2.0, 17.0), fontsize=10, arrowprops=dict(arrowstyle="->"))
        ax.set_xlim(46, 99); ax.set_ylim(-0.5, 20.5); ax.set_aspect("equal"); ax.grid(True, lw=0.3)
        ax.set_xlabel("y (mm)  <- cup        tip ->"); ax.set_ylabel("z (mm, front face down)")
        ax.set_title(f"v{v}: side cut along the nut slots (x = {bx:g})  |  left: strap 1 (nut seated)   right: strap 2 (nut pushed in)", fontsize=12)
        # plan cut at nut height
        ax = axs[r, 1]
        zc = 10.7
        g = sec(c, [0, 0, zc], [0, 0, 1], [0, 1]).intersection(sbox(bx - 13, 44, bx + 13, 100))
        fill(ax, g, "#e6dfcf" if v == 20 else "#dfe7ef")
        if v == 21:
            gl = sec(c, [0, 0, P21.SLOT_BOT_Z - 0.1], [0, 0, 1], [0, 1]).intersection(sbox(bx - 13, 44, bx + 13, 100))
            for n in LEFT:
                (ya, yz), _ = P21.land_range(BOS[n][1], BOS[n][2])
                fill(ax, sbox(bx - P21.LAND_W / 2, ya, bx + P21.LAND_W / 2, yz).intersection(RIM.buffer(0.5)), NEW, alpha=0.35, ls="--")
            ax.text(bx + 4.6, f1 - 5, "landing\n(below)", fontsize=9, color="#14508a")
        for (x, y, z) in [(bx, yb1, 0)] + [nut_spots(v)[1]]:
            fill(ax, affinity.translate(hexa(), x, y), NUTC, alpha=0.9)
        for n in LEFT:
            ax.plot(bx, BOS[n][1], "k+", ms=10)
        w = P21.SLOT_W if v == 21 else P19.SLOT_W
        ax.annotate(f"slot {w:g} wide\nnut turns max {P21.max_turn_deg(w):.1f} deg\n(corner to corner 6.35: cannot spin)", xy=(bx + w / 2, yb1 + 1.5), xytext=(bx + 6.5, yb1 + 2.0),
                    fontsize=9, arrowprops=dict(arrowstyle="->"))
        if v == 21:
            ax.annotate("funnel 7.9 wide", xy=(bx - 3.9, f2 + 0.05), xytext=(bx - 12.5, f2 + 6.5), fontsize=9, arrowprops=dict(arrowstyle="->"))
        ax.set_xlim(bx - 13, bx + 13); ax.set_ylim(46, 99); ax.set_aspect("equal"); ax.grid(True, lw=0.3)
        ax.set_xlabel("x (mm)"); ax.set_title(f"v{v}: plan cut at nut height (z {zc:g})", fontsize=12)
    fig.suptitle(f"Pinrose v21 nut slots - type {P21.LABEL[TN]} (same on all 9 types, all 4 bosses)", fontsize=16)
    plt.tight_layout()
    p = O / "pinrose_v21_slot_section.png"
    fig.savefig(p, dpi=90)
    print(p)


if __name__ == "__main__":
    section_fig()
    before_after()
