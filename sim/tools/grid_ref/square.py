"""Calm wall grid that grows out of the ceiling grid; units sit ON the lines keeping their own rotation.

- verticals = the ceiling-grid lines continued down the walls (Eily's own Version-2 lines)
- two horizontals she already had: 40 cm and 310 cm (top run joins the verticals under the ceiling)
- inside every full ceiling bay: one X of diagonals (echoes the cut diagonal corners of the ceiling grid)
- every unit keeps its Version-2 angle if a line runs within +-20 deg of square to it (v9 band);
  otherwise it turns the least it must. It slides onto the nearest such line.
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
WLEN = {w["id"]: sum(math.dist(w["points"][i], w["points"][i + 1]) for i in range(len(w["points"]) - 1)) for w in room["walls"]}
side = {w["id"]: w.get("side") for w in room["walls"]}
ORDER = ["W-chamfer", "N-west", "N-east", "E", "S-west", "W-south", "W-north"]
WH = 350.0; HB, HT = 40.0, 310.0
TIP = 13.4; A = math.radians(20.6); R = TIP * math.sin(A); TH = math.acos(R / TIP); KU = 1.6
CH = 7.0            # cm from unit centre to the chord joining its two side-middles (real cover)
TMAX = float(os.environ.get("TMAX", 20.0))
MINBAY = 150.0

V = {}
for l in d["lines"]:
    s = l.get("surf")
    if s in WLEN and l["a"][0] == l["b"][0] and abs(l["a"][1] - l["b"][1]) > 300:
        V.setdefault(s, []).append(float(l["a"][0]))
for k in V:
    V[k].sort()


TARGET = float(os.environ.get("MOD", 90))
NH = int(round((HT - HB) / TARGET)); HM = (HT - HB) / NH


def wall_lines(w):
    L = WLEN[w]; out = []
    xs = V.get(w, [])
    for x in xs:
        out.append(("v", (x, 0.0), (x, WH)))
    sub = []
    mods = []
    for a, b in zip(xs, xs[1:]):
        k = max(1, int(round((b - a) / TARGET))); m = (b - a) / k; mods.append(m)
        sub += [a + m * i for i in range(1, k)]
    m0 = mods[0] if mods else TARGET; m1 = mods[-1] if mods else TARGET
    if xs:
        x = xs[0] - m0
        while x > 20: sub.append(x); x -= m0
        x = xs[-1] + m1
        while x < L - 20: sub.append(x); x += m1
    for x in sub:
        out.append(("s", (x, HB), (x, HT)))
    for i in range(NH + 1):
        y = HB + HM * i
        out.append(("h" if i in (0, NH) else "t", (0.0, y), (L, y)))
    return out


def axis_of(u):
    sg = -1 if side.get(u["wall"]) == "left" else 1
    r = math.radians(u["rot"])
    return np.array([-sg * math.sin(r), math.cos(r)])


def rot_of(ax, wall):  # inverse of axis_of
    sg = -1 if side.get(wall) == "left" else 1
    return math.degrees(math.atan2(-sg * ax[0], ax[1]))


def wrap90(a):
    return (a + 90) % 180 - 90


def teardrop(c, ax, k=KU):
    a0 = math.atan2(ax[1], ax[0]); tip = c + ax * TIP * k
    return np.array([tip] + [c + R * k * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(a0 + TH, a0 + 2 * math.pi - TH, 50)])


units = [u for u in d["units"] if not u.get("hidden") and u["wall"] in ORDER]
TURNW = float(os.environ.get("TURNW", 6.0))
EXTRA = {}
_base = wall_lines


def wall_lines(w):
    return _base(w) + EXTRA.get(w, [])


def seat(u, lines, placed):
    c = np.array([u["s"], u["h"]]); ax = axis_of(u)
    best = None
    for kind, p, q in lines:
        p, q = np.array(p), np.array(q); dv = (q - p) / np.linalg.norm(q - p); n = np.array([-dv[1], dv[0]])
        tau = wrap90(math.degrees(math.atan2(ax[1], ax[0]) - math.atan2(n[1], n[0])))
        turn = 0.0 if abs(tau) <= TMAX else (abs(tau) - TMAX) * (1 if tau > 0 else -1)
        a_new = math.atan2(ax[1], ax[0]) - math.radians(turn); axn = np.array([math.cos(a_new), math.sin(a_new)])
        M = c + axn * CH
        t = float(np.dot(M - p, dv)); Lseg = float(np.linalg.norm(q - p))
        t = min(max(t, 15.0), Lseg - 15.0)
        foot = p + dv * t; move = foot - M; cnew = c + move
        crowd = min([float(np.linalg.norm(cnew - r["c"])) for r in placed if r["wall"] == u["wall"]] + [1e9])
        cost = np.linalg.norm(move) + TURNW * abs(turn) + (1e4 if crowd < 30 else 0)
        if best is None or cost < best[0]:
            best = (cost, cnew, axn, turn, float(np.linalg.norm(move)), kind, tau - turn, dv)
    return dict(id=u["id"], wall=u["wall"], c=best[1], ax=best[2], turn=best[3], move=best[4], kind=best[5], tilt=best[6], c0=c, ax0=ax, dv=best[7])


def cells(w):
    L = WLEN[w]; base = _base(w)
    xs = sorted({p[0] for k, p, q in base if k in "vs"}); ys = [HB + HM * i for i in range(NH + 1)]
    return xs, ys


res = []
for u in sorted(units, key=lambda u: u["id"]):
    res.append(seat(u, wall_lines(u["wall"]), res))
if os.environ.get("DIAG", "1") == "1":
    for r, u in zip(res, sorted(units, key=lambda u: u["id"])):
        if abs(r["turn"]) < 0.5: continue
        xs, ys = cells(u["wall"]); cx, cy = u["s"], min(max(u["h"], HB + 1), HT - 1)
        i = max([k for k in range(len(xs) - 1) if xs[k] <= cx] + [-1]); j = max(k for k in range(len(ys) - 1) if ys[k] <= cy)
        if i < 0 or i >= len(xs) - 1: continue
        x0, x1, y0, y1 = xs[i], xs[i + 1], ys[j], ys[j + 1]
        opts = [("d", (x0, y0), (x1, y1)), ("d", (x0, y1), (x1, y0))]
        tr = [seat(u, [o], []) for o in opts]
        k = min(range(2), key=lambda k: abs(tr[k]["turn"]))
        if abs(tr[k]["turn"]) < abs(r["turn"]) and opts[k] not in EXTRA.get(u["wall"], []):
            EXTRA.setdefault(u["wall"], []).append(opts[k])
    res = []
    for u in sorted(units, key=lambda u: u["id"]):
        res.append(seat(u, wall_lines(u["wall"]), res))

def clip_half(P, A_, B_, C_):
    out = []
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]
        fp, fq = A_ * p[0] + B_ * p[1] - C_, A_ * q[0] + B_ * q[1] - C_
        if fp >= 0: out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def clip_seg(p, q, P):
    # clip segment to convex polygon P (ccw or cw)
    t0, t1 = 0.0, 1.0
    n = len(P); cx = sum(x for x, _ in P) / n; cy = sum(y for _, y in P) / n
    for i in range(n):
        a_, b_ = P[i], P[(i + 1) % n]
        nx_, ny_ = -(b_[1] - a_[1]), b_[0] - a_[0]
        if nx_ * (cx - a_[0]) + ny_ * (cy - a_[1]) < 0: nx_, ny_ = -nx_, -ny_
        fp = nx_ * (p[0] - a_[0]) + ny_ * (p[1] - a_[1]); fq = nx_ * (q[0] - a_[0]) + ny_ * (q[1] - a_[1])
        if fp < 0 and fq < 0: return None
        if fp < 0: t0 = max(t0, fp / (fp - fq))
        elif fq < 0: t1 = min(t1, fp / (fp - fq))
    if t1 <= t0: return None
    return [(p[0] + t0 * (q[0] - p[0]), p[1] + t0 * (q[1] - p[1])), (p[0] + t1 * (q[0] - p[0]), p[1] + t1 * (q[1] - p[1]))]


FW = 24.0; colw = 11.4; sc = colw / 994.0; rowh = (WH + 40) * sc + 0.25
COLS = [["N-west", "N-east", "E"], ["W-chamfer", "W-north", "W-south", "S-west"]]
planh = 5.2
FH = planh + 0.6 + max(sum(rowh for _ in c) for c in COLS) + 0.8
fig = plt.figure(figsize=(FW, FH), dpi=110)
fig.suptitle("Square grid that grows out of the ceiling grid - the units sit ON the lines",
             x=0.01, ha="left", fontsize=17, y=0.998)
# plan
pa = fig.add_axes([0.01, (FH - 0.5 - planh) / FH, 0.5, planh / FH])
pa.set_aspect("equal"); pa.axis("off"); pa.invert_yaxis()
for w in room["walls"]:
    P = w["points"]; tgt = w.get("kind") == "target"
    for i in range(len(P) - 1):
        pa.plot([P[i][0], P[i + 1][0]], [P[i][1], P[i + 1][1]], color="#222" if tgt else "#bbb", lw=3 if tgt else 1.5)
    if tgt and w["id"] in ORDER:
        m = np.mean(np.array(P), axis=0); pa.text(m[0], m[1] - 25, w["id"], fontsize=10, ha="center", color="#555")
for zid, g in room["ceilingGrid"]["zones"].items():
    poly = [(g["x0"], g["y0"]), (g["x1"], g["y0"]), (g["x1"], g["y1"]), (g["x0"], g["y1"])]
    for k_ in g.get("keep", []): poly = clip_half(poly, *k_)
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; pa.plot([p[0], q[0]], [p[1], q[1]], color="#b07a2a", lw=2.2)
    for i in range(1, g["nx"]):
        x = g["x0"] + (g["x1"] - g["x0"]) * i / g["nx"]; sgm = clip_seg((x, -1e4), (x, 1e4), poly)
        if sgm: pa.plot([sgm[0][0], sgm[1][0]], [sgm[0][1], sgm[1][1]], color="#b07a2a", lw=2.2)
    for i in range(1, g["ny"]):
        y = g["y0"] + (g["y1"] - g["y0"]) * i / g["ny"]; sgm = clip_seg((-1e4, y), (1e4, y), poly)
        if sgm: pa.plot([sgm[0][0], sgm[1][0]], [sgm[0][1], sgm[1][1]], color="#b07a2a", lw=2.2)
for l in d["lines"]:
    if l.get("surf") == "CEIL":
        pa.plot([l["a"][0], l["b"][0]], [l["a"][1], l["b"][1]], color="#b07a2a", lw=1.6, ls=(0, (3, 2)))
pa.set_title("Ceiling grid (brown) and its short links to the walls (dashed): each link comes down the wall as a vertical", fontsize=12, loc="left")
pa.text(0.58, 0.02, "", transform=fig.transFigure)
fig.text(0.53, (FH - 1.2) / FH,
         "How it works\n\n"
         "- Dark verticals = the ceiling-grid lines continued down the wall\n  (brown arrows on top of each wall).\n"
         "- Dark runs at 40 and 310 cm (you already had them).\n"
         f"- Grey = each ceiling bay split into squares of about {TARGET:.0f} cm\n  (3 across, 3 up).\n\n"
         f"- {sum(abs(r['turn']) < 0.5 for r in res)} of {len(res)} units keep their exact angle (orange).\n"
         f"  The other {sum(abs(r['turn']) >= 0.5 for r in res)} turn a little (purple).\n"
         + (f"- Brown = a diagonal only in the {sum(len(v) for v in EXTRA.values())} squares where a unit stands\n  at about 45 deg, so the units can point every way round.\n" if EXTRA else "- No diagonals.\n") +
         f"- Each unit slides onto the nearest line and keeps its angle:\n  up to {TMAX:.0f} deg off square - the channel still goes in one\n  straight side and out the other (needs a ~72 mm band).\n"
         "- Units drawn 1.6x.",
         fontsize=12.5, va="top", family="DejaVu Sans")
ca = fig.add_axes([0.80, (FH - 0.6 - planh) / FH, 0.17, planh / FH * 0.95], projection="polar")
ang = [math.atan2(r["ax"][1], r["ax"][0]) for r in res]
for t in ang:
    ca.plot([t, t], [0, 1], color="#c0562e", lw=1.6)
ca.set_yticks([]); ca.set_xticks(np.radians(range(0, 360, 45))); ca.set_xticklabels([])
ca.set_title(f"Where the 50 tips point\n({len({int(((math.degrees(t) % 360) // 10)) for t in ang})} of 36 ten-degree directions used)", fontsize=11.5)
y_top = FH - 0.6 - planh - 0.3
for ci, col in enumerate(COLS):
    y = y_top
    for w in col:
        L = WLEN[w]
        y -= rowh
        a = fig.add_axes([(0.2 + ci * (colw + 0.6)) / FW, y / FH, L * sc / FW, (WH + 40) * sc / FH])
        a.set_xlim(0, L); a.set_ylim(0, WH + 40); a.axis("off")
        a.add_patch(Rectangle((0, 0), L, WH, fc="#f3f1eb", ec="#999", lw=1))
        for kind, p, q in wall_lines(w):
            colr, lw = {"v": ("#2f2f2f", 2.6), "h": ("#2f2f2f", 2.6), "s": ("#7a7a7a", 1.4), "t": ("#7a7a7a", 1.4), "d": ("#b07a2a", 1.6)}[kind]
            a.plot([p[0], q[0]], [p[1], q[1]], color=colr, lw=lw, zorder=6, solid_capstyle="butt")
        for x in V.get(w, []):
            a.annotate("", xy=(x, WH + 26), xytext=(x, WH + 2), arrowprops=dict(arrowstyle="-|>", color="#b07a2a", lw=1.6))
        n = 0
        for r in res:
            if r["wall"] != w: continue
            n += 1
            colu = "#c0562e" if abs(r["turn"]) < 0.5 else "#7a3fb0"
            a.add_patch(MPoly(teardrop(r["c"] + r["ax"] * CH - r["ax"] * CH * KU, r["ax"]), closed=True, fc="white", ec=colu, lw=1.5, zorder=5))
            Md = r["c"] + r["ax"] * CH; e = r["dv"] * 16
            a.plot([Md[0] - e[0], Md[0] + e[0]], [Md[1] - e[1], Md[1] + e[1]], color="#2f2f2f", lw=3.2, zorder=7, solid_capstyle="butt")
        a.text(L * 0.0 + 4, WH + 28, f"{w}  {L/100:.1f} m  {n} units", fontsize=11.5, weight="bold", va="bottom")
fig.savefig(os.path.join(HERE, "square_grid.png"), facecolor="white")

# channel length
tot = {"v": 0, "h": 0, "s": 0, "t": 0, "d": 0}
for w in ORDER:
    for kind, p, q in wall_lines(w):
        tot[kind] += math.dist(p, q)
kept = sum(abs(r["turn"]) < 0.5 for r in res)
print("units", len(res), "kept angle", kept, "turned", [(r["id"], round(r["turn"])) for r in res if abs(r["turn"]) >= 0.5])
print("move cm: median", round(float(np.median([r["move"] for r in res]))), "max", round(max(r["move"] for r in res)),
      "| on: ", {k: sum(r["kind"] == k for r in res) for k in "vhstd"})
print("metres", {k: round(v / 100) for k, v in tot.items()}, "total", round(sum(tot.values()) / 100))
# crowding: units closer than 20 cm (centre)
close = [(a["id"], b["id"], round(float(np.linalg.norm(a["c"] - b["c"])))) for i, a in enumerate(res) for b in res[i + 1:]
         if a["wall"] == b["wall"] and np.linalg.norm(a["c"] - b["c"]) < 22]
print("too close", close)
json.dump([dict(id=r["id"], wall=r["wall"], s=float(r["c"][0]), h=float(r["c"][1]), rot=rot_of(r["ax"], r["wall"]), turn=r["turn"], move=r["move"], line=r["kind"]) for r in res],
          open(os.path.join(HERE, "square_grid_units.json"), "w"), indent=1)

# check: chord middle of every unit lies on a drawn line that runs within 20 deg of square
bad = []
for r in res:
    M = r["c"] + r["ax"] * CH; ok = False
    for kind, p, q in wall_lines(r["wall"]):
        p, q = np.array(p), np.array(q); dv = (q - p) / np.linalg.norm(q - p); n = np.array([-dv[1], dv[0]])
        t = float(np.dot(M - p, dv)); dist = abs(float(np.dot(M - p, n)))
        tau = wrap90(math.degrees(math.atan2(r["ax"][1], r["ax"][0]) - math.atan2(n[1], n[0])))
        if dist < 0.5 and 0 <= t <= np.linalg.norm(q - p) and abs(tau) <= TMAX + 0.5: ok = True
    if not ok: bad.append(r["id"])
print("NOT on a line:", bad)

# drawn-shape check: the chosen line must cross both straight sides of the DRAWN teardrop
def seg_x(p1, p2, a, b):
    d1, d2 = p2 - p1, b - a; den = d1[0] * d2[1] - d1[1] * d2[0]
    if abs(den) < 1e-9: return None
    t = ((a - p1)[0] * d2[1] - (a - p1)[1] * d2[0]) / den; u = ((a - p1)[0] * d1[1] - (a - p1)[1] * d1[0]) / den
    return (t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None
badd = []
for r in res:
    poly = teardrop(r["c"] + r["ax"] * CH - r["ax"] * CH * KU, r["ax"])
    tip, s1, s2 = poly[0], poly[1], poly[-1]
    hit = False
    for kind, p, q in wall_lines(r["wall"]):
        p, q = np.array(p, float), np.array(q, float)
        if seg_x(tip, s1, p, q) and seg_x(tip, s2, p, q): hit = True
    if not hit: badd.append(r["id"])
print("drawn shape not crossed on both straight sides:", badd)
