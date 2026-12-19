"""Grid v6 sketch: thick grid as is, original thin 3x3 grid kept, and in every cell that holds a Pinrose the SAME
principle one level down (thirds) -> the cell's middle third closes an inner square; the Pinrose sits on one of
its sides, and that side runs on across the cell to the cell's frame (so the channel reaches it on grid lines).
60 Pinroses: ~54 on walls, 6 on the floor spill (which 'pull' the floor squares out). 9 types x 4 tip directions."""
import json, math, os, random
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP

SRC = "/Users/zvika/eily-levi-pinrose/sim/tools/grid_ref/grid_v4_square_spill.json"
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(SRC))
TYPES = [0, 12, -14, 25, -27, 38, -40, 45, 50]
WH, HB, HT = 350.0, 40.0, 310.0
random.seed(7)

walls = sorted({l["wall"] for l in D["lines"]})
WL = {w: max(max(l["a"]["s"], l["b"]["s"]) for l in D["lines"] if l["wall"] == w and l["kind"] in ("h",)) for w in walls}


def P(pt):            # unfolded: floor below (y = -d), ceiling above (y = 350 + d)
    if pt.get("surf", "wall") == "floor" or ("d" in pt and pt.get("surf") == "floor"): return pt["s"], -pt["d"]
    if "d" in pt: return pt["s"], WH + pt["d"]
    return pt["s"], pt["h"]


def lines_of(w):
    out = []
    for l in D["lines"]:
        if l["wall"] != w: continue
        a = dict(l["a"]); b = dict(l["b"])
        a.setdefault("surf", l["surf"]); b.setdefault("surf", l["surf"])
        out.append((l["kind"], P(a), P(b)))
    return out


def cells_of(w, L):
    xs = sorted({round(p[0], 2) for k, p, q in L if k in ("v", "s") and abs(p[0] - q[0]) < 1e-6 and p[1] >= 0 - 1 and q[1] > 300})
    rows = [(40, 130), (130, 220), (220, 310)]
    wall = [(x0, y0, x1, y1) for x0, x1 in zip(xs, xs[1:]) for y0, y1 in rows if x1 - x0 > 60]
    # floor cells from the f lines: squares between d 50..140 and 0..50 where lines exist
    fl = [(p, q) for k, p, q in L if k == "f"]
    fxs = sorted({round(p[0], 2) for p, q in fl if abs(p[0] - q[0]) < 1e-6})
    floor = []
    for x0, x1 in zip(fxs, fxs[1:]):
        if x1 - x0 > 60:
            depth = min(max(-p[1], -q[1]) for p, q in fl if abs(p[0] - q[0]) < 1e-6 and round(p[0], 2) in (x0, x1))
            if depth >= 139: floor.append((x0, -140.0, x1, -50.0))
    return wall, floor


def unit(ax, c, line_dir, tau, tip, size=1.0):
    # channel (line) direction; at type 0 the unit axis is square to the channel; tilt by tau; tip = +1/-1
    lx, ly = line_dir
    nx, ny = -ly, lx
    t = math.radians(tau)
    axx, axy = nx * math.cos(t) - ny * math.sin(t), nx * math.sin(t) + ny * math.cos(t)
    axx, axy = axx * tip, axy * tip
    r = 4.0 * size; Ltip = 12.0 * size
    cx, cy = c[0] - axx * 3.5, c[1] - axy * 3.5           # round end centre (the unit centre is between the straight sides)
    px, py = -axy, axx
    pts = [(cx + px * r, cy + py * r), (cx + axx * Ltip, cy + axy * Ltip), (cx - px * r, cy - py * r)]
    ax.add_patch(MP(pts, fc="#b07a4a", ec="#5a3a20", lw=0.5, zorder=6))
    ax.add_patch(plt.Circle((cx, cy), r, fc="#b07a4a", ec="#5a3a20", lw=0.5, zorder=6))


# ---- choose 60 cells -------------------------------------------------------------------------------
allwall, allfloor = [], []
for w in walls:
    L = lines_of(w); wc, fc = cells_of(w, L)
    allwall += [(w, c) for c in wc]; allfloor += [(w, c) for c in fc]
random.shuffle(allwall); random.shuffle(allfloor)


def far(sel, w, c, mind=1):
    for w2, c2 in sel:
        if w2 == w and abs(c2[0] - c[0]) < (c[2] - c[0]) * (mind + 0.5) and abs(c2[1] - c[1]) < (c[3] - c[1]) * (mind + 0.5) and (c2[0] == c[0] or c2[1] == c[1]):
            return False
    return True


selw = []
for w, c in allwall:
    if len(selw) >= 54: break
    if far(selw, w, c): selw.append((w, c))
for w, c in allwall:
    if len(selw) >= 54: break
    if (w, c) not in selw: selw.append((w, c))
self_ = []
for w, c in allfloor:
    if len(self_) < 6 and w not in [x[0] for x in self_]: self_.append((w, c))
for w, c in allfloor:
    if len(self_) < 6 and (w, c) not in self_: self_.append((w, c))
combos = [(t, s) for t in TYPES for s in range(4)]        # 9 types x 4 (side / tip) = 36
random.shuffle(combos)
units = []
for i, (w, c) in enumerate(selw + self_):
    t, s = combos[i % len(combos)]
    units.append(dict(wall=w, cell=c, tau=t, side=s, floor=(i >= len(selw))))

# ---- draw ------------------------------------------------------------------------------------------
order = walls
SC = 0.0125                                   # inch per cm
colw = max(WL.values()) * SC + 0.4
rowh = (WH + 240) * SC + 0.5
nrow = (len(order) + 1) // 2 + 1
FW, FH = 2 * colw + 0.4, nrow * rowh + 0.8
fig = plt.figure(figsize=(FW, FH), dpi=110)
axs = []
for i, w in enumerate(order):
    r, cidx = divmod(i, 2)
    x = 0.2 + cidx * (colw + 0.1); y = FH - 0.8 - (r + 1) * rowh
    axs.append(fig.add_axes([x / FW, y / FH, (WL[w] * SC + 0.1) / FW, (rowh - 0.35) / FH]))
thin_extra = 0.0
for ax, w in zip(axs, order):
    L = lines_of(w)
    ax.add_patch(plt.Rectangle((0, -150), WL[w], 150, fc="#e6e1d7", ec="none"))
    ax.add_patch(plt.Rectangle((0, 0), WL[w], WH, fc="#f4f1ea", ec="none"))
    ax.add_patch(plt.Rectangle((0, WH), WL[w], 85, fc="#eceae4", ec="none"))
    for k, p, q in L:
        dark = k in ("v", "h", "cv")
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#2a2a2a" if dark else "#6b6b6b", lw=3.2 if dark else 1.1, zorder=3, solid_capstyle="butt")
    for u in [u for u in units if u["wall"] == w]:
        x0, y0, x1, y1 = u["cell"]; cw, ch = x1 - x0, y1 - y0
        a, b = x0 + cw / 3, x0 + 2 * cw / 3; cdn, cup = y0 + ch / 3, y0 + 2 * ch / 3
        sq = [(a, cdn), (b, cdn), (b, cup), (a, cup), (a, cdn)]
        ax.plot([p[0] for p in sq], [p[1] for p in sq], color="#6b6b6b", lw=1.1, zorder=4)
        s = u["side"]
        # the side carrying the Pinrose continues to the cell frame on both ends
        if s in (0, 1):  # bottom / top side (horizontal line)
            y = cdn if s == 0 else cup
            ax.plot([x0, x1], [y, y], color="#6b6b6b", lw=1.1, zorder=4)
            unit(ax, ((a + b) / 2, y), (1, 0), u["tau"], -1 if s == 0 else 1)
            thin_extra += cw + 2 * (cup - cdn)
        else:            # left / right side (vertical line)
            x = a if s == 2 else b
            ax.plot([x, x], [y0, y1], color="#6b6b6b", lw=1.1, zorder=4)
            unit(ax, (x, (cdn + cup) / 2), (0, 1), u["tau"], 1 if s == 2 else -1)
            thin_extra += ch + 2 * (b - a)
    n = len([u for u in units if u["wall"] == w])
    ax.set_title(f"wall {w}  -  {n} Pinroses", loc="left", fontsize=13)
    ax.text(4, -12, "floor", fontsize=8, color="#888"); ax.text(4, WH + 70, "ceiling", fontsize=8, color="#888")
    ax.set_xlim(-5, WL[w] + 5); ax.set_ylim(-152, WH + 88); ax.set_aspect("equal"); ax.axis("off")
fig.suptitle("Grid v6: thick grid as is · thin grid = the same 3x3 rule · where a Pinrose is, its cell is divided again in 3 and the middle square closes around it (60 Pinroses, 6 on the floor)",
             x=0.01, y=0.995, ha="left", va="top", fontsize=15)
# close-up of the rule in the last free slot
i = len(order); r, cidx = divmod(i, 2)
x = 0.2 + cidx * (colw + 0.1); y = FH - 0.8 - (r + 1) * rowh
ax = fig.add_axes([x / FW, y / FH, (colw - 0.2) / FW, (rowh - 0.35) / FH])
x0, y0, x1, y1 = 0, 0, 79.3, 90
for X in (x0, x1): ax.plot([X, X], [y0 - 20, y1 + 20], color="#6b6b6b", lw=2)
for Y in (y0, y1): ax.plot([x0 - 20, x1 + 20], [Y, Y], color="#6b6b6b", lw=2)
a, b, cdn, cup = x1 / 3, 2 * x1 / 3, y1 / 3, 2 * y1 / 3
for X in (a, b): ax.plot([X, X], [y0, y1], color="#cccccc", lw=1, ls=":")
for Y in (cdn, cup): ax.plot([x0, x1], [Y, Y], color="#cccccc", lw=1, ls=":")
ax.plot([a, b, b, a, a], [cdn, cdn, cup, cup, cdn], color="#555", lw=2)
ax.plot([x0, x1], [cup, cup], color="#555", lw=2)
unit(ax, ((a + b) / 2, cup), (1, 0), 25, 1, size=1.0)
ax.text(x1 + 25, y1 - 5, "How to read it:", fontsize=12, weight="bold")
ax.text(x1 + 25, y1 - 18, "1. a thin cell of the original grid (79 x 90)\n   = 1/3 of a ceiling bay\n2. the same rule again: divide it in 3\n   (dotted - not built)\n3. the middle square closes around the Pinrose\n4. the Pinrose's side runs on to the cell frame\n   = the channel reaches it on grid lines", fontsize=10.5, va="top")
ax.set_xlim(-25, 260); ax.set_ylim(-25, 115); ax.set_aspect("equal"); ax.axis("off")
fig.savefig(os.path.join(HERE, "grid_v6_inner.png"), facecolor="white")
# one-wall close-up for reading the rule
from collections import Counter
cnt = Counter(u["tau"] for u in units)
print("units", len(units), "floor", sum(u["floor"] for u in units), "types", dict(sorted(cnt.items())), "extra thin m", round(thin_extra / 100, 1))
json.dump([dict(u, cell=list(u["cell"])) for u in units], open(os.path.join(HERE, "grid_v6_units.json"), "w"), indent=0)
