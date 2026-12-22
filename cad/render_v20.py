"""Renders for Pinrose v20 (common channel gap G = 20 mm, option B: every type centred). Reads the v20 build (out_v20).
 out_v20/pinrose_v20_front_all9.png  the 9 types from the room on the SAME wall gap (gap middle at the image centre, channel
                                     horizontal), cover see-through: channel stubs (white) 20 apart, bracket with the longer reliefs,
                                     side clips red (moved clip: dashed outline of the v19 place), arc snaps blue, M = black dot,
                                     gap middle = red tick, wall screws = dark rings
 out_v20/pinrose_v20_wall_prep.png   how to prepare the wall: two straight-cut channel ends 20 apart, mark the gap middle; then any
                                     type over it, its centre on the mark
"""
import sys, json
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v20 as P20
import pinrose_v2 as P
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
import pinrose_v18 as P18

pv.OFF_SCREEN = True
O = P20.OUT; A = O / "asm"
TY = P20.TYPES; G = P20.G
FK = P20.FK; IN1, OUT1 = P20.IN1, P20.OUT1
CJ = json.loads((O / "chans.json").read_text())
CJ17 = json.loads((P.HERE / "out_v17" / "chans.json").read_text())
BL = json.loads((O / "build_log.json").read_text())
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["ring"]}
BG = "#e4e7eb"; WALL = "#b8b0a2"; PVC = "#ffffff"; CLIPC = "#d0302a"; SNAPC = "#2f6fd0"
LAB = {tn: P15.LABEL[tn] + "°" for tn in TY}
GR = {tn: BL["v20"]["types"][tn]["gap"] for tn in TY}


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, sil=False):
    kw = dict(silhouette=dict(color="#6b6458", line_width=1.6)) if sil else {}
    pl.add_mesh(pvm(m), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20, ambient=0.3, diffuse=0.8, **kw)


def ends_q_d(tn):
    ends, q, d = P14.end_data(FK, tn)
    return {r["E"].f["front_name"]: r for r in ends.values()}, np.asarray(q, float), np.asarray(d, float)


def clip_mesh(g):
    return P.U(P.prism(g["finger"], P15.CLIP_Z0, P.RIM_Z), P15.tooth_mesh(g))


def front(tn, fn):
    ends, q, d = ends_q_d(tn)
    nrm = np.array([-d[1], d[0]])
    gm = q + d * GR[tn]["gap_middle_t_from_M_mm"]
    clips = {sd: P15.clip_from_json(c) for sd, c in CJ[tn]["clips"].items()}
    snaps = {sd: P18.snap_geom(IN1, float(v["y"]))[sd] for sd, v in BL["types"][tn]["arc_snaps"].items() if v.get("y") is not None}
    cur = [P.prism(g["zone"].buffer(0.3), 30.0, 52.0) for g in clips.values()] + [P.prism(s["zone"].buffer(0.3), 30.0, 52.0) for s in snaps.values()]
    bd = P.D(ld(A / f"bracket_{tn}.stl"), *cur)
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    w = trimesh.creation.box(extents=[460, 460, 2.0]); w.apply_translation([gm[0], gm[1], 51.0]); add(pl, w, WALL)
    for r in ends.values():
        add(pl, P14.channel_end_mesh(r, a_out=-80.0), PVC, sil=True)
    add(pl, bd, "#d9d1c0")
    for g in clips.values():
        add(pl, clip_mesh(g), CLIPC)
    for sd, c in P20.CLIPS20[tn].items():
        if c["moved"]:
            g0 = P15.clip_from_json(CJ17[tn]["clips"][sd])
            xy = np.asarray(g0["window"].buffer(0.6).exterior.coords)
            pl.add_mesh(pv.lines_from_points(np.c_[xy, np.full(len(xy), -1.0)]), color="#7a1d18", line_width=3)
    for s in snaps.values():
        add(pl, P.U(P.prism(s["finger"], P16.Z_IN, P.RIM_Z), s["bump"]), SNAPC)
    add(pl, ld(O / f"cover_{tn}.stl"), "#f4f1ea", opacity=0.28)
    add(pl, L["ring"], "#efe9dc", opacity=0.5)
    for y in (P.WALL_SCREW_Y[0], CJ[tn]["y2"]):
        pl.add_mesh(pv.Disc(center=(P.AXIS_X, y, -1.5), inner=1.6, outer=3.2, c_res=40), color="#333333")
    pl.add_mesh(pv.Line(np.r_[gm - nrm * 22, -2.0], np.r_[gm + nrm * 22, -2.0]), color="#d0302a", line_width=4)
    pl.add_mesh(pv.Sphere(radius=1.6, center=np.r_[q, -3.0]), color="#111111")
    foc = np.r_[gm, 25.0]
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 105
    off = GR[tn]["M_offset_from_gap_middle_mm"]
    otxt = "centre on the gap middle" if off < 0.05 else f"centre {off:.1f} mm from the gap middle"
    pl.add_text(f"v20 type {LAB[tn]}   gap {G:g} mm   {otxt}", font_size=22, color="#222222", position="upper_left")
    s = GR[tn]["sides"]
    lines = [f"{sd}: channel {s[sd]['centreline_insertion_mm']:.1f} in (corner min {s[sd]['min_corner_insertion_mm']:.1f}), "
             f"{s[sd]['deeper_than_v19_mm']:+.1f} vs v19" for sd in ("left", "right")]
    lines += [f"{sd} side clip moved {c['moved_mm']:.1f} mm (window y {c['report']['window_centre_y']:.1f}; dark outline = v19 place)"
              for sd, c in P20.CLIPS20[tn].items() if c["moved"]]
    lines.append(f"wall screws y {P.WALL_SCREW_Y[0]:g} / {CJ[tn]['y2']:g}")
    pl.add_text("\n".join(lines), font_size=17, color="#222222", position="lower_left")
    pl.screenshot(str(fn)); pl.close()


def sheet(files, nc, out, scale=0.5):
    ims = [Image.open(f).convert("RGB") for f in files]
    w0, h0 = max(i.width for i in ims), max(i.height for i in ims)
    s = Image.new("RGB", (w0 * nc, h0 * ((len(ims) + nc - 1) // nc)), "white")
    for k, i in enumerate(ims):
        s.paste(i, ((k % nc) * w0, (k // nc) * h0))
    s = s.resize((int(s.width * scale), int(s.height * scale)), Image.LANCZOS)
    s.save(out)


def to_wall(pts, c, d):
    """cover-frame plan points -> wall drawing seen from the room: x to the right (= -d), y up (= nrm), origin = gap middle."""
    nrm = np.array([-d[1], d[0]])
    p = np.asarray(pts, float) - c
    return np.c_[-(p @ d), p @ nrm]


def wall_prep(out):
    from shapely.geometry import Polygon as SPoly
    fig = plt.figure(figsize=(16, 21.5))
    gs = fig.add_gridspec(4, 3, height_ratios=[0.5, 1, 1, 1], hspace=0.14, wspace=0.02)
    ax = fig.add_subplot(gs[0, :])
    for sgn in (-1, 1):
        x0 = sgn * G / 2
        ax.add_patch(MPoly([[x0, -8.5], [x0 + sgn * 90, -8.5], [x0 + sgn * 90, 8.5], [x0, 8.5]], closed=True, fc="#ffffff", ec="#444", lw=1.5))
    ax.annotate("", xy=(-G / 2, 14), xytext=(G / 2, 14), arrowprops=dict(arrowstyle="<->", lw=1.6))
    ax.text(0, 16.5, f"G = {G:g} mm", ha="center", va="bottom", fontsize=18, weight="bold")
    ax.plot([0, 0], [-11, 11], color="#d0302a", lw=2.2)
    ax.text(0, -13, "gap middle = Pinrose centre (mark it)", ha="center", va="top", fontsize=13, color="#d0302a", weight="bold")
    ax.text(-G / 2 - 45, 0, "channel 17 x 17\n(straight cut)", ha="center", va="center", fontsize=11)
    ax.text(G / 2 + 45, 0, "channel 17 x 17\n(straight cut)", ha="center", va="center", fontsize=11)
    ax.set_xlim(-110, 110); ax.set_ylim(-30, 30); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("1. Prepare the wall: cut EVERY channel line straight with a 20 mm gap between the two ends; mark the gap middle.\n"
                 "2. Later put any Pinrose type over the gap, turned to its angle, with its centre on the mark (same rule for all 9 types).",
                 fontsize=14, loc="left")
    for k, tn in enumerate(TY):
        ax = fig.add_subplot(gs[1 + k // 3, k % 3])
        ends, q, d = ends_q_d(tn)
        gm = q + d * GR[tn]["gap_middle_t_from_M_mm"]
        ol = to_wall(np.asarray(OUT1.exterior.coords), gm, d)
        il = to_wall(np.asarray(IN1.exterior.coords), gm, d)
        ax.add_patch(MPoly(ol, closed=True, fc="#f4f1ea", ec="#6b6458", lw=1.4, zorder=1))
        ax.plot(il[:, 0], il[:, 1], color="#b0a898", lw=0.8, zorder=2)
        olp = SPoly(ol)
        for sgn in (-1, 1):
            x0 = sgn * G / 2
            stub = SPoly([[x0, -8.5], [x0 + sgn * 110, -8.5], [x0 + sgn * 110, 8.5], [x0, 8.5]])
            for gg, kw in ((stub.difference(olp), dict(fc="#ffffff", ec="#444", lw=1.2, zorder=0.5)),
                           (stub.intersection(olp), dict(fc="#ffffff", ec="#444", lw=1.1, ls="--", alpha=0.75, zorder=3))):
                for pg in getattr(gg, "geoms", [gg]):
                    if pg.area > 0.5:
                        ax.add_patch(MPoly(np.asarray(pg.exterior.coords), closed=True, **kw))
        ax.plot([0, 0], [-11, 11], color="#d0302a", lw=2, zorder=4)
        Mw = to_wall([q], gm, d)[0]
        ax.plot(*Mw, "o", color="#111", ms=6, zorder=5)
        for sd, c in P20.CLIPS20[tn].items():
            g = P15.clip_from_json(CJ[tn]["clips"][sd])
            wv = to_wall(np.asarray(g["window"].buffer(0.8).exterior.coords), gm, d)
            ax.add_patch(MPoly(wv, closed=True, fc=CLIPC if c["moved"] else "#9a9a9a", ec="none", zorder=4))
        off = GR[tn]["M_offset_from_gap_middle_mm"]
        s = GR[tn]["sides"]
        t = "centre on the mark" if off < 0.05 else f"centre on the mark ({off:.1f} mm)"
        mv = [f"{sd} clip moved {c['moved_mm']:.1f} mm" for sd, c in P20.CLIPS20[tn].items() if c["moved"]]
        ax.set_title(f"type {LAB[tn]}   {t}" + ("\n" + mv[0] + " (red window)" if mv else "\ncover = v19"), fontsize=12.5)
        ax.text(0, -112, f"hidden inside: left {s['left']['centreline_insertion_mm']:.1f} / right {s['right']['centreline_insertion_mm']:.1f} mm",
                ha="center", va="bottom", fontsize=10.5, color="#444")
        ax.set_xlim(-110, 110); ax.set_ylim(-118, 118); ax.set_aspect("equal"); ax.axis("off")
    fig.text(0.5, 0.075, "Seen from the room. Black dot = Pinrose centre M (middle between the two notches). Red tick = gap middle. Dashed = channel "
             "hidden inside the Pinrose.\nSide-clip windows: grey = as v19, red = moved in v20 (+38 / -40 / +45 / +50). "
             "Rule kept: every channel end >= 10 mm inside on its centre line and >= 5.5 mm inside at every corner.", ha="center", fontsize=11.5)
    fig.savefig(out, dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    wall_prep(O / "pinrose_v20_wall_prep.png")
    print("wall prep", flush=True)
    imgs = []
    for tn in TY:
        fn = O / f"_front_{tn}.png"
        front(tn, fn); imgs.append(fn)
        print("front", tn, flush=True)
    sheet(imgs, 3, O / "pinrose_v20_front_all9.png")
    for f in imgs:
        f.unlink()
