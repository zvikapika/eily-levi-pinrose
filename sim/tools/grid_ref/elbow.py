"""N-east wall: (A) tunnel squares + 45 deg elbow units, (B) units tilted on straight fine channels."""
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
ORDER = ["W-chamfer", "N-west", "N-east", "E", "S-west", "W-south", "W-window", "W-north"]
off = {}; acc = 0.0
for w in ORDER:
    off[w] = acc; acc += WLEN[w]
WALL = "N-east"; WL = WLEN[WALL]; G0 = off[WALL]; WH = 350.0
T = 330.0; M = T / 9; Y0 = 10.0
TIP = 13.4; A = math.radians(20.6); R = TIP * math.sin(A); TH = math.acos(R / TIP); KU = 1.6
LINE, FINE, HOLE, BG, UC = "#2f2f2f", "#5b5b5b", "#e3ddd0", "#f3f1eb", "#c0562e"


def wcut(phi):  # opening width mm for incidence phi (rad)
    return 17 / math.cos(phi) + 1 + 1.6 * math.tan(phi)


def sides(c, axang, k=1.0):
    ax = np.array([math.cos(axang), math.sin(axang)]); tip = c + ax * TIP * k
    return [(tip, c + R * k * np.array([math.cos(axang + sg * TH), math.sin(axang + sg * TH)])) for sg in (1, -1)]


def teardrop(c, axang, k=KU):
    c = np.array(c, float); ax = np.array([math.cos(axang), math.sin(axang)]); tip = c + ax * TIP * k
    return np.array([tip] + [c + R * k * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(axang + TH, axang + 2 * math.pi - TH, 50)])


def hit(p0, p1, o, dv):
    Mx = np.array([p1 - p0, -dv]).T
    try:
        s, t = np.linalg.solve(Mx, o - p0)
    except np.linalg.LinAlgError:
        return None
    return (s, t) if 0 <= s <= 1 and t >= 0 else None


def score(c, a, rays, band=27.0):
    """unit in cm; margins in mm"""
    S = sides(c, a); best = None
    for perm in ((0, 1), (1, 0)):
        ms = []
        for si, ri in zip(perm, (0, 1)):
            p0, p1 = S[si]; o, dv = rays[ri]
            h = hit(p0, p1, o, dv)
            if h is None:
                ms = None; break
            s, _ = h; L = np.linalg.norm(p1 - p0); sv = (p1 - p0) / L
            inc = math.pi / 2 - math.acos(min(1, abs(float(np.dot(sv, dv)))))
            if inc > math.radians(45):
                ms = None; break
            ms.append((band / 2 - abs(s * L - L / 2) * 10 - wcut(inc) / 2, math.degrees(inc)))
        if ms:
            m = min(x[0] for x in ms)
            if best is None or m > best[0]:
                best = (m, ms)
    return best


def solve(rays, a_range, band=27.0, xr=(-8, 8), yr=(-14, 14), step=0.4):
    best = None
    for a in a_range:
        for cx in np.arange(xr[0], xr[1] + 1e-9, step):
            for cy in np.arange(yr[0], yr[1] + 1e-9, step):
                r = score(np.array([cx, cy]), a, rays, band)
                if r and (best is None or r[0] > best[0]):
                    best = (r[0], a, np.array([cx, cy]), r[1])
    return best


# canonical elbow: path comes along -x into node, leaves at +45 deg
can = solve([(np.zeros(2), np.array([-1.0, 0])), (np.zeros(2), np.array([math.cos(math.pi / 4), math.sin(math.pi / 4)]))],
            np.radians(np.arange(0, 360, 2)))
print("elbow canonical margin mm", round(can[0], 1), "axis", round(math.degrees(can[1])), "c", can[2], "inc", [round(x[1], 1) for x in can[3]])
U1 = np.array([-1.0, 0]); U2 = np.array([math.cos(math.pi / 4), math.sin(math.pi / 4)])


def place_elbow(node, r1, r2):
    Q = np.column_stack([r1, r2]) @ np.linalg.inv(np.column_stack([U1, U2]))
    c = np.array(node) + KU * (Q @ can[2])
    ax = Q @ np.array([math.cos(can[1]), math.sin(can[1])])
    return c, math.atan2(ax[1], ax[0])


# canonical tilted unit on a straight line (line = x axis), tilt tau from square
tilt_can = {}
for tau in (0, 20):
    b = solve([(np.zeros(2), np.array([-1.0, 0])), (np.zeros(2), np.array([1.0, 0]))], [math.radians(90 + tau)], band=39.0,
              xr=(-4, 4), yr=(-14, 2), step=0.2)
    tilt_can[tau] = b
    print("tilt", tau, "margin with 39 mm band", round(b[0], 1), "inc", [round(x[1], 1) for x in b[3]])
    b27 = solve([(np.zeros(2), np.array([-1.0, 0])), (np.zeros(2), np.array([1.0, 0]))], [math.radians(90 + tau)], band=27.0,
                xr=(-4, 4), yr=(-14, 2), step=0.2)
    print("   with 27 mm band", round(b27[0], 1))

units = [u for u in d["units"] if not u.get("hidden") and u["wall"] == WALL]


def sq_of(gx, y):
    return int(gx // (3 * M)), max(0, min(2, int((y - Y0) // (3 * M))))


def big_hole(ci, cj):
    return ci % 3 == 1 and cj == 1


by_sq = {}
for u in units:
    by_sq.setdefault(sq_of(G0 + u["s"], u["h"]), []).append(u)
print("max per square", max(len(v) for v in by_sq.values()))
sq_range = range(int(G0 // (3 * M)) - 1, int((G0 + WL) // (3 * M)) + 2)


def X(gx):
    return gx - G0


def frame(a, title, sub):
    a.set_xlim(-10, WL + 10); a.set_ylim(-10, WH + 10); a.set_aspect("equal"); a.axis("off")
    a.add_patch(Rectangle((0, 0), WL, WH, fc=BG, ec="#999", lw=1))
    a.set_title(title, fontsize=16, loc="left", pad=10)
    a.text(0, -22, sub, fontsize=11.5, color="#444", va="top")


def seg(a, p, q, col=FINE, lw=1.6, z=2):
    xs = [X(p[0]), X(q[0])]; ys = [p[1], q[1]]
    if max(xs) < 0 or min(xs) > WL:
        return 0.0
    # clip to wall
    t0, t1 = 0.0, 1.0
    dx = xs[1] - xs[0]
    if abs(dx) > 1e-9:
        ta, tb = (0 - xs[0]) / dx, (WL - xs[0]) / dx
        t0, t1 = max(t0, min(ta, tb)), min(t1, max(ta, tb))
    elif not (0 <= xs[0] <= WL):
        return 0.0
    if t1 <= t0:
        return 0.0
    P0 = (xs[0] + dx * t0, ys[0] + (ys[1] - ys[0]) * t0); P1 = (xs[0] + dx * t1, ys[0] + (ys[1] - ys[0]) * t1)
    a.plot([P0[0], P1[0]], [P0[1], P1[1]], color=col, lw=lw, zorder=z, solid_capstyle="butt")
    return math.dist(P0, P1)


fig, axs = plt.subplots(2, 1, figsize=(22, 17), dpi=115)

# ---------------- A: tunnel squares + elbows ----------------
a = axs[0]
frame(a, "A - 'tunnel' squares: diagonals run from each square's corners into its hole; the units are 45° elbows where a diagonal turns into the hole's edge",
      "dark = main grid 110 cm, grey = diagonals + hole edges. No other channels. Every 110 cm square keeps its number of units. Each elbow: the channel enters almost square (0-3°) -> 18 mm cut, the same on every unit. Units 1.6x.")
Ltot = 0.0
for ci in sq_range:
    for cj in range(3):
        x0, y0 = ci * 3 * M, Y0 + cj * 3 * M; s3 = 3 * M
        if big_hole(ci, cj):
            a.add_patch(Rectangle((X(x0), y0), s3, s3, fc=HOLE, ec="none", zorder=1))
            continue
        a.add_patch(Rectangle((X(x0 + M), y0 + M), M, M, fc=HOLE, ec="none", zorder=1))
        us = sorted(by_sq.get((ci, cj), []), key=lambda u: u["id"])
        outer = [(x0, y0), (x0 + s3, y0), (x0 + s3, y0 + s3), (x0, y0 + s3)]
        inner = [(x0 + M, y0 + M), (x0 + 2 * M, y0 + M), (x0 + 2 * M, y0 + 2 * M), (x0 + M, y0 + 2 * M)]
        # pick corners nearest to the units' Version-2 places
        used = {}
        free = [0, 1, 2, 3]
        for u in us:
            g = (G0 + u["s"], u["h"])
            k = min(free, key=lambda k: math.dist(inner[k], g)); free.remove(k); used[k] = u
        for k in range(4):
            Ltot += seg(a, outer[k], inner[k])
            # inner edge k -> k+1 (counter-clockwise order of corners)
            p, q = np.array(inner[k]), np.array(inner[(k + 1) % 4])
            if (k + 1) % 4 in used:      # the edge arriving at a unit stops short of it
                q = q - (q - p) / np.linalg.norm(q - p) * 9.0
            Ltot += seg(a, p, q)
        for k, u in used.items():
            node = np.array(inner[k])
            r1 = (np.array(outer[k]) - node); r1 /= np.linalg.norm(r1)
            r2 = (np.array(inner[(k + 1) % 4]) - node); r2 /= np.linalg.norm(r2)
            c, axa = place_elbow(node, r1, r2)
            a.add_patch(MPoly(teardrop((X(c[0]), c[1]), axa), closed=True, fc="white", ec=UC, lw=1.4, zorder=5))
# main grid
for ci in sq_range:
    gx = ci * 3 * M
    Ltot += seg(a, (gx, Y0), (gx, Y0 + T), LINE, 3.0, 3)
for cj in range(4):
    Ltot += seg(a, (G0, Y0 + cj * 3 * M), (G0 + WL, Y0 + cj * 3 * M), LINE, 3.0, 3)
a.text(WL, -48, f"channel on this wall about {Ltot / 100:.0f} m", fontsize=14, ha="right", va="top", weight="bold")
LA = Ltot

# ---------------- B: tilted units on straight fine channels ----------------
a = axs[1]
frame(a, "B - units tilted on straight channels: three fixed tilts only (0°, +20°, -20°), each unit takes the one nearest its Version-2 angle",
      "dark = main grid 110 cm, grey = fine grid 36.7 cm. Units sit in the middle of a 36.7 cm piece. Three standard cuts. Needs the side band widened from 27 to about 40 mm (CAD change). Units 1.6x.")
Ltot = 0.0
for ci in sq_range:
    for cj in range(3):
        x0, y0 = ci * 3 * M, Y0 + cj * 3 * M
        if big_hole(ci, cj):
            a.add_patch(Rectangle((X(x0), y0), 3 * M, 3 * M, fc=HOLE, ec="none", zorder=1))
        else:
            a.add_patch(Rectangle((X(x0 + M), y0 + M), M, M, fc=HOLE, ec="none", zorder=1))
            for t in (1, 2):
                Ltot += seg(a, (x0 + t * M, y0), (x0 + t * M, y0 + 3 * M))
                Ltot += seg(a, (x0, y0 + t * M), (x0 + 3 * M, y0 + t * M))
for ci in sq_range:
    Ltot += seg(a, (ci * 3 * M, Y0), (ci * 3 * M, Y0 + T), LINE, 3.0, 3)
for cj in range(4):
    Ltot += seg(a, (G0, Y0 + cj * 3 * M), (G0 + WL, Y0 + cj * 3 * M), LINE, 3.0, 3)
tilts = []
for (ci, cj), us in by_sq.items():
    i0, j0 = ci * 3, cj * 3
    if big_hole(ci, cj):
        cand = [(i0 + t, j0, "h") for t in range(3)] + [(i0 + t, j0 + 3, "h") for t in range(3)] + \
               [(i0, j0 + t, "v") for t in range(3)] + [(i0 + 3, j0 + t, "v") for t in range(3)]
    else:
        cand = [(i0 + t, j0 + s_, "h") for s_ in (1, 2) for t in range(3)] + [(i0 + s_, j0 + t, "v") for s_ in (1, 2) for t in range(3)]
    mid = lambda s: (s[0] * M + (M / 2 if s[2] == "h" else 0), Y0 + s[1] * M + (M / 2 if s[2] == "v" else 0))
    free = list(cand)
    for u in sorted(us, key=lambda u: u["id"]):
        g = (G0 + u["s"], u["h"])
        s = min(free, key=lambda s: math.dist(mid(s), g)); free.remove(s)
        r = math.radians(u["rot"]); a0 = math.atan2(math.cos(r), -math.sin(r))   # Version-2 axis angle
        line_dir = 0.0 if s[2] == "h" else math.pi / 2
        # two square options (tip either side), pick the nearer, then tilt
        opts = [line_dir + math.pi / 2, line_dir - math.pi / 2]
        diff = lambda x: (x + math.pi) % (2 * math.pi) - math.pi
        base = min(opts, key=lambda o: abs(diff(a0 - o)))
        dt = math.degrees(diff(a0 - base))
        tau = min((0, 20, -20), key=lambda t: abs(dt - t))
        tilts.append(tau)
        b = tilt_can[abs(tau)]
        # canonical: line along x, axis 90+|tau|; mirror for negative tilt, rotate to base
        cc = b[2].copy(); axc = b[1]
        if tau < 0:
            cc[0] = -cc[0]; axc = math.pi - axc
        rot = base - math.pi / 2
        Rm = np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]])
        c = np.array(mid(s)) + KU * (Rm @ cc)
        a.add_patch(MPoly(teardrop((X(c[0]), c[1]), axc + rot), closed=True, fc="white", ec=UC, lw=1.4, zorder=5))
a.text(WL, -48, f"channel on this wall about {Ltot / 100:.0f} m", fontsize=14, ha="right", va="top", weight="bold")
plt.subplots_adjust(hspace=0.32)
fig.savefig(os.path.join(HERE, "elbow_vs_tilt_N-east.png"), bbox_inches="tight", facecolor="white")
print("A m", round(LA / 100), "B m", round(Ltot / 100), "tilts", {t: tilts.count(t) for t in set(tilts)})
