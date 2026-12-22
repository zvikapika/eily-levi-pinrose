"""Renders for the common-gap study (reads out_gap_study/final_G<G>_<policy>.json):
 pinrose_gap_G<G>_front_all9_<A|B>.png  the 9 types from the room, cover see-through, all framed on the SAME wall gap (gap middle
                                       at the image centre, channel horizontal): channel stubs (white) G apart, longer bracket
                                       reliefs, side clips red, arc snaps blue, M = black dot, gap middle = red tick
 pinrose_gap_G<G>_wall_prep.png        how to prepare the wall: two channel ends G apart, then any type over it at its angle
                                       (scenario A offsets marked; scenario B = all centred)
"""
import sys, json, os
import numpy as np, trimesh, pyvista as pv
from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, FancyArrowPatch
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v14 as P14
import pinrose_v15 as P15
import pinrose_v16 as P16
import pinrose_v17 as P17
from pinrose_v7 import side_frames

G = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
POLICY = os.environ.get("GAP_POLICY", "strict_v17")
SCEN = [s for s in (sys.argv[2:] or ["A", "B"]) if s != "none"]
O = P.HERE / "out_gap_study"
RJ = json.loads((O / f"final_G{G:g}_{POLICY}.json").read_text())
pv.OFF_SCREEN = True
A17 = P17.OUT / "asm"
TY = list(P15.TYPES)
IN1, OUT1 = P17.IN1, P17.OUT1
FK = side_frames(OUT1, IN1)
CJ = json.loads((P17.OUT / "chans.json").read_text())
ld = lambda p: trimesh.load(p)
L = {n: ld(A17 / f"{n}.stl") for n in ["ring", "motor", "strap", "strap2"]}
COV = {tn: ld(P.HERE / "out_v19" / f"cover_{tn}.stl") for tn in TY}
BRK = {tn: ld(P.HERE / "out_v18" / "asm" / f"bracket_{tn}.stl") for tn in TY}
BG = "#e4e7eb"; WALL = "#b8b0a2"; PVC = "#ffffff"; CLIPC = "#d0302a"; SNAPC = "#2f6fd0"
LAB = {tn: P15.LABEL[tn] + "°" for tn in TY}


def pvm(m):
    f = np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64)
    return pv.PolyData(np.asarray(m.vertices), f)


def add(pl, m, col, opacity=1.0, sil=False):
    kw = dict(silhouette=dict(color="#6b6458", line_width=1.6)) if sil else {}
    pl.add_mesh(pvm(m), color=col, opacity=opacity, smooth_shading=False, specular=0.25, specular_power=20, ambient=0.3, diffuse=0.8, **kw)


def ends_for(tn, sc):
    ends, q, d = P17.end_data_v17(FK, tn)
    out = {}
    for r in ends.values():
        sd = r["E"].f["front_name"]
        out[sd] = dict(r, a_end=sc["sides"][sd]["a_end"])
    return out, np.asarray(q, float), np.asarray(d, float)


def clip_mesh(g):
    return P.U(P.prism(g["finger"], P15.CLIP_Z0, P.RIM_Z), P15.tooth_mesh(g))


def front(tn, scen, fn):
    sc = RJ["types"][tn][scen]
    ends, q, d = ends_for(tn, sc)
    if d[0] < 0:
        pass
    nrm = np.array([-d[1], d[0]])
    gm = q + d * sc["g"]                                         # gap middle (wall point)
    clips = {sd: P15.clip_from_json(c) for sd, c in CJ[tn]["clips"].items()}
    old = {}
    for sd, m in (sc.get("clips_moved") or {}).items():
        f = next(ff for ff in FK.values() if ff["front_name"] == sd)
        old[sd] = clips[sd]
        clips[sd] = P15.clip_geom(f, m["s_c_new"], m["root_dir"])
    snaps = {sd: P16.snap_geom(IN1, float(v))[sd] for sd, v in CJ[tn]["arc_snaps"].items() if v is not None}
    rel = [P.prism(P14.relief_plan(r), 30.0, 52.0) for r in ends.values()]
    oldc = [P.prism(g["zone"].buffer(0.3), 30.0, 52.0) for g in list(old.values())]
    cur = [P.prism(g["zone"].buffer(0.3), 30.0, 52.0) for g in CJ_clips_now(tn)] + [P.prism(s["zone"].buffer(0.3), 30.0, 52.0) for s in snaps.values()]
    bd = P.D(BRK[tn], *rel, *cur, *oldc)
    pl = pv.Plotter(off_screen=True, window_size=(1200, 1200), border=False)
    pl.set_background(BG)
    w = trimesh.creation.box(extents=[460, 460, 2.0]); w.apply_translation([gm[0], gm[1], 51.0]); add(pl, w, WALL)
    for r in ends.values():
        add(pl, P14.channel_end_mesh(r, a_out=-80.0), PVC, sil=True)
    add(pl, bd, "#d9d1c0")
    for g in clips.values():
        add(pl, clip_mesh(g), CLIPC)
    for s in snaps.values():
        add(pl, P.U(P.prism(s["finger"], P16.Z_IN, P.RIM_Z), s["bump"]), SNAPC)
    add(pl, COV[tn], "#f4f1ea", opacity=0.28)
    add(pl, L["ring"], "#efe9dc", opacity=0.5)
    pl.add_mesh(pv.Line(np.r_[gm - nrm * 22, -2.0], np.r_[gm + nrm * 22, -2.0]), color="#d0302a", line_width=4)
    pl.add_mesh(pv.Sphere(radius=1.6, center=np.r_[q, -3.0]), color="#111111")
    foc = np.r_[gm, 25.0]
    pl.camera_position = [foc + np.array([0, 0, -600.0]), foc, (nrm[0], nrm[1], 0.0)]
    pl.enable_parallel_projection(); pl.camera.parallel_scale = 105
    off = sc["M_offset_from_gap_middle_mm"]
    otxt = "M centred on the gap" if off < 0.05 else ("M %.1f mm %s of the gap middle" % (off, "RIGHT" if sc["g"] > 0 else "LEFT"))
    pl.add_text(f"{scen}: type {LAB[tn]}   gap {G:g} mm   {otxt}", font_size=22, color="#222222", position="upper_left")
    s = sc["sides"]
    lines = [f"{sd}: channel {s[sd]['centreline_insertion']:.1f} in (corner min {s[sd]['min_corner_insertion']:.1f}), "
             f"{s[sd]['deeper_than_v17']:+.1f} vs now, clear >= {s[sd]['min_clearance_to_internals']:.1f}" for sd in ("left", "right")]
    if sc.get("clips_moved"):
        lines += [f"{sd} side clip moved {m['moved_mm']:.1f} mm (window y {m['window_centre_y_old']:.0f} -> {m['window_centre_y_new']:.0f})"
                  for sd, m in sc["clips_moved"].items() if m]
    pl.add_text("\n".join(lines), font_size=17, color="#222222", position="lower_left")
    pl.screenshot(str(fn)); pl.close()


def CJ_clips_now(tn):
    return [P15.clip_from_json(c) for c in CJ[tn]["clips"].values()]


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
    fig = plt.figure(figsize=(16, 21))
    gs = fig.add_gridspec(4, 3, height_ratios=[0.45, 1, 1, 1], hspace=0.12, wspace=0.02)
    ax = fig.add_subplot(gs[0, :])
    for sgn in (-1, 1):
        x0 = sgn * G / 2
        ax.add_patch(MPoly([[x0, -8.5], [x0 + sgn * 90, -8.5], [x0 + sgn * 90, 8.5], [x0, 8.5]], closed=True, fc="#ffffff", ec="#444", lw=1.5))
    ax.annotate("", xy=(-G / 2, 14), xytext=(G / 2, 14), arrowprops=dict(arrowstyle="<->", lw=1.6))
    ax.text(0, 16.5, f"G = {G:g} mm", ha="center", va="bottom", fontsize=17, weight="bold")
    ax.plot([0, 0], [-11, 11], color="#d0302a", lw=2)
    ax.text(0, -13, "gap middle (mark it on the wall)", ha="center", va="top", fontsize=12, color="#d0302a")
    ax.text(-G / 2 - 45, 0, "channel 17 x 17\n(straight cut)", ha="center", va="center", fontsize=11)
    ax.text(G / 2 + 45, 0, "channel 17 x 17\n(straight cut)", ha="center", va="center", fontsize=11)
    ax.set_xlim(-110, 110); ax.set_ylim(-30, 30); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("1. Prepare the wall: every channel line stops with the SAME gap G between the two straight-cut ends.\n"
                 "2. Later, put any Pinrose type over the gap, turned to its angle; the hidden channel length inside differs per type.",
                 fontsize=14, loc="left")
    for k, tn in enumerate(TY):
        ax = fig.add_subplot(gs[1 + k // 3, k % 3])
        sc = RJ["types"][tn]["A"]; scb = RJ["types"][tn]["B"]
        ends, q, d = ends_for(tn, sc)
        gm = q + d * sc["g"]
        ol = to_wall(np.asarray(OUT1.exterior.coords), gm, d)
        il = to_wall(np.asarray(IN1.exterior.coords), gm, d)
        ax.add_patch(MPoly(ol, closed=True, fc="#f4f1ea", ec="#6b6458", lw=1.4, zorder=1))
        ax.plot(il[:, 0], il[:, 1], color="#b0a898", lw=0.8, zorder=2)
        from shapely.geometry import Polygon as SPoly
        olp = SPoly(ol)
        for sgn in (-1, 1):
            x0 = sgn * G / 2
            stub = SPoly([[x0, -8.5], [x0 + sgn * 110, -8.5], [x0 + sgn * 110, 8.5], [x0, 8.5]])
            for gg, kw in ((stub.difference(olp), dict(fc="#ffffff", ec="#444", lw=1.2, zorder=0.5)),
                           (stub.intersection(olp), dict(fc="#ffffff", ec="#444", lw=1.1, ls="--", alpha=0.75, zorder=3))):
                for pg in getattr(gg, "geoms", [gg]):
                    if pg.area > 0.5:
                        ax.add_patch(MPoly(np.asarray(pg.exterior.coords), closed=True, **kw))
            continue
        ax.plot([0, 0], [-11, 11], color="#d0302a", lw=2, zorder=4)
        Mw = to_wall([q], gm, d)[0]
        ax.plot(*Mw, "o", color="#111", ms=6, zorder=5)
        off = sc["M_offset_from_gap_middle_mm"]
        if off >= 0.05:
            ax.annotate("", xy=(Mw[0], -16), xytext=(0, -16), arrowprops=dict(arrowstyle="->", lw=2.0, color="#111", shrinkA=0, shrinkB=0), zorder=6)
            ax.plot([Mw[0], Mw[0]], [Mw[1], -16], color="#111", lw=0.8, ls=":", zorder=6)
            ax.text(Mw[0] / 2, -19, f"{off:.1f}", ha="center", va="top", fontsize=11, weight="bold", zorder=6)
            t = f"M {off:.1f} mm {'right' if sc['g'] > 0 else 'left'}"
        else:
            t = "M on the gap middle"
        tb = "B: centred" if scb.get("ok") and scb["M_offset_from_gap_middle_mm"] < 0.05 else ""
        ax.set_title(f"type {LAB[tn]}   A: {t}" + (f"   ({tb})" if tb and off >= 0.05 else ""), fontsize=13)
        ax.set_xlim(-110, 110); ax.set_ylim(-118, 118); ax.set_aspect("equal"); ax.axis("off")
    fig.text(0.5, 0.08, f"Seen from the room. Black dot = M (unit centre, the middle between the two notches). Red tick = gap middle. Dashed = channel "
             f"hidden inside the Pinrose.\nA = as the parts are now (only the bracket reliefs get longer). B = also move one side clip on +38 / -40 / +45 / +50 "
             f"-> every type centred on the gap.  Rule: {RJ['rule']}.", ha="center", fontsize=11.5)
    fig.savefig(out, dpi=110, bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    wall_prep(O / f"pinrose_gap_G{G:g}_wall_prep.png")
    print("wall prep", flush=True)
    for scen in SCEN:
        imgs = []
        for tn in TY:
            fn = O / f"_front_{tn}_{scen}.png"
            front(tn, scen, fn); imgs.append(fn)
            print("front", scen, tn, flush=True)
        sheet(imgs, 3, O / f"pinrose_gap_G{G:g}_front_all9_{scen}.png")
        for f in imgs:
            f.unlink()
