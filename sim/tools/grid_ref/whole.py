"""Whole-space sponge grid, units sitting ON the channels (pass-through, no branches).

- one continuous grid wraps the gallery perimeter (walls in order round the room), so squares carry over corners
- main grid 110 cm (T/3), fine grid 36.7 cm (T/9) in every 110 square that is not a big hole (whole space)
- big hole = centre square of each 330 face: empty; small hole = centre 37 cell of each 110 square: empty inside
- each 110 square keeps its number of units from Version 2
- a unit always sits at the MIDDLE of a 36.7 cm channel segment, tip square to the channel:
  the channel enters one straight side and leaves the other at 20.6 deg -> one standard cut for every unit
  and only two channel piece lengths (full 36.7 cm segment, or a segment split by a unit)
- units of a big-hole square sit on the segments that border the big hole
"""
import json, math, sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = "/Users/zvika/eily-levi-pinrose/sim"
d = json.load(open(sys.argv[1]))
room = json.load(open(f"{SIM}/room.json"))
import math as _m
WLEN = {}
for w in room["walls"]:
    p = w["points"]; WLEN[w["id"]] = sum(_m.dist(p[i], p[i + 1]) for i in range(len(p) - 1))
ORDER = ["W-chamfer", "N-west", "N-east", "E", "S-west", "W-south", "W-window", "W-north"]
WH = 350.0
T = 330.0; M = T / 9; Y0 = 10.0
TIP = 13.4; A = math.radians(20.6); R = TIP * math.sin(A); KU = 1.6
LINE, FINE, HOLE, BG = "#2f2f2f", "#5b5b5b", "#e3ddd0", "#f3f1eb"

off = {}; acc = 0.0
for w in ORDER:
    off[w] = acc; acc += WLEN[w]


def teardrop(c, ax, k=KU):
    c = np.array(c, float); tip = c + ax * TIP * k
    th = math.acos(R / TIP); a0 = math.atan2(ax[1], ax[0])
    pts = [tip] + [c + R * k * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(a0 + th, a0 + 2 * math.pi - th, 50)]
    return np.array(pts)


def sq_of(gx, y):
    return int(gx // (3 * M)), max(0, min(2, int((y - Y0) // (3 * M))))


def big_hole(ci, cj):
    return ci % 3 == 1 and cj == 1


units = [u for u in d["units"] if not u.get("hidden") and u["wall"] in off]
by_sq = {}
for u in units:
    by_sq.setdefault(sq_of(off[u["wall"]] + u["s"], u["h"]), []).append(u)


def segs_for(ci, cj):
    """candidate 36.7 cm segments (global module coords): (i, j, 'h'|'v')"""
    i0, j0 = ci * 3, cj * 3
    S = []
    if big_hole(ci, cj):
        for t in range(3):
            S += [(i0 + t, j0, "h"), (i0 + t, j0 + 3, "h"), (i0, j0 + t, "v"), (i0 + 3, j0 + t, "v")]
    else:
        for a in (1, 2):
            for t in range(3):
                S += [(i0 + t, j0 + a, "h"), (i0 + a, j0 + t, "v")]
    return S


def seg_mid(s):
    i, j, k = s
    return (i * M + (M / 2 if k == "h" else 0), Y0 + j * M + (M / 2 if k == "v" else 0))


placed = []
for (ci, cj), us in by_sq.items():
    cand = segs_for(ci, cj)
    free = list(cand)
    for u in sorted(us, key=lambda u: u["id"]):
        g = (off[u["wall"]] + u["s"], u["h"])
        s = min(free, key=lambda s: math.dist(seg_mid(s), g)); free.remove(s)
        # tip square to the channel, on the side nearest the unit's Version-2 tip direction
        r = math.radians(u["rot"]); ax0 = np.array([-math.sin(r), math.cos(r)])
        if s[2] == "h":
            ax = np.array([0, 1.0]) if ax0[1] >= 0 else np.array([0, -1.0])
        else:
            ax = np.array([1.0, 0]) if ax0[0] >= 0 else np.array([-1.0, 0])
        mx, my = seg_mid(s)
        # both side middles sit on the channel line: they are 0.5*TIP from the centre along the axis
        th = math.acos(R / TIP); a0 = math.atan2(ax[1], ax[0])
        tp = np.array([math.cos(a0 + th), math.sin(a0 + th)]) * R * KU
        midside = (ax * TIP * KU + tp) / 2
        c = np.array([mx, my]) - ax * np.dot(midside, ax)
        placed.append(dict(id=u["id"], seg=s, c=c, ax=ax, sq=(ci, cj)))

# channel edges, whole space
E = set()
NI = int(math.ceil(acc / M)) + 1
for ci in range(int(math.ceil(acc / (3 * M)))):
    for cj in range(3):
        i0, j0 = ci * 3, cj * 3
        for t in range(3):
            E |= {(i0 + t, j0, "h"), (i0 + t, j0 + 3, "h"), (i0, j0 + t, "v"), (i0 + 3, j0 + t, "v")}
        if not big_hole(ci, cj):
            for a in (1, 2):
                for t in range(3):
                    E |= {(i0 + t, j0 + a, "h"), (i0 + a, j0 + t, "v")}
main = {e for e in E if (e[2] == "v" and e[0] % 3 == 0) or (e[2] == "h" and e[1] % 3 == 0)}

COLS = [["N-east", "E", "W-chamfer", "W-window"], ["N-west", "S-west", "W-south", "W-north"]]
FW = 24.0; colw = 11.6; sc = colw / 994.0          # inches per cm
rowh = WH * sc + 0.55
FH = 4 * rowh + 1.2
fig = plt.figure(figsize=(FW, FH), dpi=120)
fig.suptitle("Sponge grid over the whole gallery - units sit ON the channels (no branches). The grid runs on round the room, over the corners.",
             x=0.01, ha="left", fontsize=16, y=0.995)
for c_, col in enumerate(COLS):
  for r_, w in enumerate(col):
      L = WLEN[w]
      left = (0.2 + c_ * (colw + 0.4)) / FW
      bottom = (FH - 0.7 - (r_ + 1) * rowh) / FH
      a = fig.add_axes([left, bottom, L * sc / FW, WH * sc / FH])
      a.set_xlim(0, L); a.set_ylim(0, WH); a.axis("off")
      a.add_patch(Rectangle((0, 0), L, WH, fc=BG, ec="#999", lw=1))
      g0 = off[w]
      # holes
      for ci in range(int(g0 // (3 * M)) - 1, int((g0 + L) // (3 * M)) + 2):
          for cj in range(3):
              if big_hole(ci, cj):
                  a.add_patch(Rectangle((ci * 3 * M - g0, Y0 + cj * 3 * M), 3 * M, 3 * M, fc=HOLE, ec="none", zorder=1))
              else:
                  a.add_patch(Rectangle(((ci * 3 + 1) * M - g0, Y0 + (cj * 3 + 1) * M), M, M, fc=HOLE, ec="none", zorder=1))
      for (i, j, k) in E:
          x0 = i * M - g0; y0 = Y0 + j * M
          x1, y1 = (x0 + M, y0) if k == "h" else (x0, y0 + M)
          if x1 < -1 or x0 > L + 1:
              continue
          xa, xb = max(0, x0), min(L, x1)
          if k == "h" and xb <= xa:
              continue
          if k == "v" and not (0 <= x0 <= L):
              continue
          ism = (i, j, k) in main
          a.plot([xa, xb] if k == "h" else [x0, x0], [y0, y1], color=LINE if ism else FINE, lw=2.6 if ism else 1.4, zorder=2, solid_capstyle="butt")
      if w == "W-window":
          a.add_patch(Rectangle((0, 150), 90, 100, fc="#cfe3ee", ec="#7aa", zorder=3))
          a.text(45, 200, "window", ha="center", va="center", fontsize=9, zorder=4)
      n = 0
      for p in placed:
          cx = p["c"][0] - g0
          if 0 <= cx <= L:
              a.add_patch(MPoly(teardrop((cx, p["c"][1]), p["ax"]), closed=True, fc="white", ec="#c0562e", lw=1.3, zorder=5)); n += 1
      a.text(0, WH + 8, f"{w}   {L/100:.1f} m   {n} units", fontsize=12, va="bottom", weight="bold")
fig.text(0.01, 0.004, "dark = main channels (110 cm squares), grey = fine channels (36.7 cm). Shaded = holes (big 110 cm in the middle of each 3.3 m face, small 37 cm in each square). "
         "Every 110 cm square keeps its number of units. Each unit sits in the middle of a 36.7 cm piece, tip square to the channel: the same cut (20 mm, 20.6 deg) on every unit. Units drawn 1.6x.",
         fontsize=11, color="#333")
fig.savefig(os.path.join(HERE, "sponge_whole_space.png"), bbox_inches="tight", facecolor="white")

# stats
mods = len(E)
unit_segs = {p["seg"] for p in placed}
print("units", len(placed), "of", len(units), "| channel m", round(mods * M / 100), "| segments", mods, "| split by unit", len(unit_segs),
      "| dup segs", len(placed) - len(unit_segs))
