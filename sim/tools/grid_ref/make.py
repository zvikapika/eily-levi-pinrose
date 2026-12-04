import json, math, itertools, sys, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import Polygon, MultiPolygon, LineString
from shapely.ops import unary_union
from shapely import affinity

OUT = os.path.dirname(os.path.abspath(__file__))
SIM = "/Users/zvika/eily-levi-pinrose/sim"
LAY = sys.argv[1]
d = json.load(open(LAY))
room = json.load(open(f"{SIM}/room.json"))
side = {w["id"]: w.get("side") for w in room["walls"]}

WALL, WL, WH = "N-east", 994, 350
units = [u for u in d["units"] if u["wall"] == WALL and not u.get("hidden")]
A = math.radians(20.6)          # straight-side half angle (CAD)
TIP = 13.4
R = TIP * math.sin(math.radians(20.6))  # round-end radius so the straight sides match the CAD half-angle
SCALE_U = 1.6                    # draw units 1.6x for legibility
RISERS = [80, 358, 636, 914]     # existing vertical channels on this wall

BG, LINE, FAINT, UNIT, ACC = "#f2f0ea", "#3a3a3a", "#d6d2c8", "#ffffff", "#d0643a"


def axis_of(u):
    sg = -1 if side.get(u["wall"]) == "left" else 1
    r = math.radians(u["rot"])
    return np.array([-sg * math.sin(r), math.cos(r)])


def teardrop(c, ax, k=SCALE_U):
    c = np.array(c, float)
    tip = c + ax * TIP * k
    th = math.acos(R / TIP)
    a0 = math.atan2(ax[1], ax[0])
    pts = [tip]
    for t in np.linspace(a0 + th, a0 + 2 * math.pi - th, 50):
        pts.append(c + R * k * np.array([math.cos(t), math.sin(t)]))
    return np.array(pts)


def side_mid_n(c, ax, n, k=SCALE_U):
    c = np.array(c, float)
    tip = c + ax * TIP * k
    th = math.acos(R / TIP)
    a0 = math.atan2(ax[1], ax[0])
    best = None
    for sg in (1, -1):
        tp = c + R * k * np.array([math.cos(a0 + sg * th), math.sin(a0 + sg * th)])
        mid = (tip + tp) / 2
        score = np.dot(mid - c, n)
        if best is None or score > best[0]:
            best = (score, mid)
    return best[1]


def side_normals(ax):
    perp = np.array([ax[1], -ax[0]])
    return [k * perp * math.cos(A) + ax * math.sin(A) for k in (1, -1)]


def best_dir(ax, dirs_deg):
    best = None
    for a in dirs_deg:
        v = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        for n in side_normals(ax):
            ang = math.degrees(math.acos(np.clip(np.dot(v, n), -1, 1)))
            if best is None or ang < best[0]:
                best = (ang, a, v, n)
    return best


def frame(ax_, title, sub=None):
    ax_.set_xlim(-10, WL + 10); ax_.set_ylim(-10, WH + 10)
    ax_.set_aspect("equal"); ax_.axis("off")
    ax_.add_patch(plt.Rectangle((0, 0), WL, WH, fc=BG, ec="#999", lw=1))
    ax_.set_title(title, fontsize=17, loc="left", pad=10, color="#222")
    if sub:
        ax_.text(0, -28, sub, fontsize=11.5, color="#555", va="top")


def draw_unit(ax_, c, axv, highlight_n=None):
    ax_.add_patch(MPoly(teardrop(c, axv), closed=True, fc=UNIT, ec="#555", lw=0.9, zorder=5))


def ray_to(p, v, hit):
    """march from p along v until hit(x,y) or the wall edge"""
    t = 0
    while t < 1200:
        t += 1
        q = p + v * t
        if not (0 <= q[0] <= WL and 0 <= q[1] <= WH):
            return p + v * (t - 1)
        if hit(q):
            return q
    return q


# ---------------- idea 1: triangular grid ----------------
def idea1():
    fig, ax_ = plt.subplots(figsize=(22, 9.2), dpi=110)
    frame(ax_, "Idea 1 - triangular grid: vertical + two diagonals at ±30° from vertical (wall N-east, your units)",
          "thin lines = the full grid (60 cm), dark lines = the channels actually used. Units drawn 1.6x size.")
    P = 60.0  # perpendicular spacing
    # three families: directions 90, 30, 150 deg
    for dirdeg in (90, 30, 150):
        dv = np.array([math.cos(math.radians(dirdeg)), math.sin(math.radians(dirdeg))])
        nv = np.array([-dv[1], dv[0]])
        off0 = np.dot(nv, [80, 0])
        for k in range(-40, 60):
            off = off0 + k * P
            p0 = nv * off
            seg = LineString([p0 - dv * 3000, p0 + dv * 3000]).intersection(
                Polygon([(0, 0), (WL, 0), (WL, WH), (0, WH)]))
            if not seg.is_empty:
                xs, ys = seg.xy
                ax_.plot(xs, ys, color=FAINT, lw=0.8, zorder=1)
    for x in RISERS:
        ax_.plot([x, x], [0, WH], color=LINE, lw=3, zorder=3, solid_capstyle="butt")
    dirs = [90, 270, 30, 210, 150, 330]
    for u in units:
        axv = axis_of(u); c = (u["s"], u["h"])
        ang, a, v, n = best_dir(axv, dirs)
        start = side_mid_n(c, axv, n)
        if a in (90, 270):
            end = np.array([start[0], WH if a == 90 else 0])
        else:
            end = ray_to(start, v, lambda q: any(abs(q[0] - x) < 0.8 for x in RISERS))
        ax_.plot([start[0], end[0]], [start[1], end[1]], color=LINE, lw=3, zorder=3, solid_capstyle="butt")
        draw_unit(ax_, c, axv)
        ax_.text(c[0] + 9, c[1] - 14, f"{u['id']}  {ang:.0f}°", fontsize=9.5, color=ACC, zorder=6)
    fig.savefig(f"{OUT}/idea1_triangular_grid.png", bbox_inches="tight", facecolor="white")


# ---------------- Menger slice ----------------
def menger_cubes(level):
    cubes = [(0, 0, 0, 1.0)]
    for _ in range(level):
        nxt = []
        for x, y, z, s in cubes:
            t = s / 3
            for i, j, k in itertools.product(range(3), repeat=3):
                if (i == 1) + (j == 1) + (k == 1) >= 2:
                    continue
                nxt.append((x + i * t, y + j * t, z + k * t, t))
        cubes = nxt
    return cubes


def menger_section(level, c0=1.5):
    e1 = np.array([1, -1, 0]) / math.sqrt(2)
    e2 = np.array([1, 1, -2]) / math.sqrt(6)
    polys = []
    for x, y, z, s in menger_cubes(level):
        lo, hi = x + y + z, x + y + z + 3 * s
        if not (lo < c0 < hi):
            continue
        corners = [np.array([x + i * s, y + j * s, z + k * s]) for i, j, k in itertools.product((0, 1), repeat=3)]
        pts = []
        for a, b in itertools.combinations(range(8), 2):
            pa, pb = corners[a], corners[b]
            if np.sum(np.abs(pa - pb) > 1e-12) != 1:
                continue
            fa, fb = pa.sum() - c0, pb.sum() - c0
            if fa * fb < 0:
                t = fa / (fa - fb)
                q = pa + t * (pb - pa) - np.array([0.5, 0.5, 0.5])
                pts.append((float(q @ e1), float(q @ e2)))
        if len(pts) >= 3:
            polys.append(Polygon(pts).convex_hull)
    u = unary_union([p.buffer(1e-9) for p in polys]).buffer(-1e-9)
    return u.simplify(1e-5)


def outlines(geom):
    gs = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    for g in gs:
        yield g.exterior
        for r in g.interiors:
            yield r


def idea2():
    fig, axs = plt.subplots(1, 2, figsize=(22, 8.4), dpi=110, gridspec_kw={"width_ratios": [1, 2.75]})
    sec1 = affinity.rotate(menger_section(1), 90, origin=(0, 0))
    sec2 = affinity.rotate(menger_section(2), 90, origin=(0, 0))
    # left: what the slice looks like (level 2, filled)
    a0 = axs[0]; a0.set_aspect("equal"); a0.axis("off")
    for g in (sec2.geoms if isinstance(sec2, MultiPolygon) else [sec2]):
        a0.add_patch(MPoly(np.array(g.exterior.coords), fc="#2b2b2b", ec="none"))
        for r in g.interiors:
            a0.add_patch(MPoly(np.array(r.coords), fc="white", ec="none"))
    b = sec2.bounds; a0.set_xlim(b[0] - .05, b[2] + .05); a0.set_ylim(b[1] - .05, b[3] + .05)
    a0.set_title("The slice through Menger's sponge\n(white = holes: six-pointed stars)", fontsize=14, loc="left")

    # right: the slice outlines as channels on the wall
    ax_ = axs[1]
    frame(ax_, "Idea 2 - the slice as the composition (wall N-east)",
          "dark lines = channels along the edges of the slice (big star + the small stars inside it); units sit on the star points. Units 1.6x.")
    bx = sec1.bounds; hgt = bx[3] - bx[1]
    k = 300 / hgt
    cx = WL / 2
    placed = []
    for geom, lw, col in ((sec2, 1.6, "#8a8780"), (sec1, 3.2, LINE)):
        g2 = affinity.scale(geom, k, k, origin=(0, 0))
        g2 = affinity.translate(g2, cx - (g2.bounds[0] + g2.bounds[2]) / 2, 175 - (g2.bounds[1] + g2.bounds[3]) / 2)
        for ring in outlines(g2):
            xs, ys = ring.xy
            ax_.plot(xs, ys, color=col, lw=lw, zorder=3 if col == LINE else 2)
        if col == LINE:
            main = g2
        else:
            fine = g2
    # star points of the level-1 holes = candidate unit spots
    cand = []
    gs = [main, fine]
    for g in gs:
        for r in list(g.interiors) + [g.exterior]:
            cs = np.array(r.coords)[:-1]
            for i in range(len(cs)):
                p, q, s_ = cs[i - 1], cs[i], cs[(i + 1) % len(cs)]
                v1, v2 = p - q, s_ - q
                ang = math.degrees(math.acos(np.clip(np.dot(v1, v2) / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1)))
                if ang < 70:   # sharp star points
                    bis = -(v1 / np.linalg.norm(v1) + v2 / np.linalg.norm(v2))
                    cand.append((q, bis / np.linalg.norm(bis)))
    cand = sorted(cand, key=lambda p: (round(p[0][1] / 10), p[0][0]))
    sel = []
    for p in cand:
        if all(np.linalg.norm(p[0] - q[0]) > 30 for q in sel):
            sel.append(p)
    rng = np.random.default_rng(3)
    idx = rng.choice(len(sel), size=min(len(units), len(sel)), replace=False)
    for u, i in zip(units, idx):
        p, bis = sel[i]
        draw_unit(ax_, p, bis)
    # side walls of the composition: keep the existing risers as feed
    for x in (80, 914):
        ax_.plot([x, x], [0, WH], color=LINE, lw=3, zorder=3)
    fig.savefig(f"{OUT}/idea2_menger_slice.png", bbox_inches="tight", facecolor="white")


# ---------------- idea 3: the practical bonus ----------------
def idea3():
    rows = []
    for u in d["units"]:
        if u.get("hidden"):
            continue
        axv = axis_of(u)
        hv = best_dir(axv, [0, 90, 180, 270])
        tri = best_dir(axv, [90, 270, 30, 210, 150, 330])
        rows.append((u, axv, hv, tri))
    rows.sort(key=lambda r: -r[2][0])
    show = rows[:6]
    fig = plt.figure(figsize=(22, 10.5), dpi=110)
    fig.suptitle("Idea 3 - why the triangular grid helps the opening: the branch meets the straight side closer to square",
                 x=0.02, ha="left", fontsize=17, y=0.99)
    for j, (u, axv, hv, tri) in enumerate(show):
        for row, (lab, b, col) in enumerate((("today: horizontal / vertical", hv, "#777"), ("triangular grid", tri, ACC))):
            a = fig.add_axes([0.02 + j * 0.163, 0.47 - row * 0.40, 0.15, 0.36])
            a.set_aspect("equal"); a.axis("off"); a.set_xlim(-30, 30); a.set_ylim(-30, 30)
            a.add_patch(MPoly(teardrop((0, 0), axv, k=1.4), fc="white", ec="#555", lw=1.2))
            ang, dd, v, n = b
            # mid of side: approx point on the side
            mid = side_mid_n((0, 0), axv, n, k=1.4)
            a.plot([mid[0], mid[0] + v[0] * 40], [mid[1], mid[1] + v[1] * 40], color=col, lw=6, solid_capstyle="butt")
            a.plot([mid[0], mid[0] + n[0] * 16], [mid[1], mid[1] + n[1] * 16], color="#333", lw=1, ls="--")
            a.text(-29, -29, f"{ang:.0f}°", fontsize=20, color=col, weight="bold")
            if row == 0:
                a.set_title(f"{u['id']} ({u['wall']})", fontsize=12)
            if j == 0:
                a.text(-29, 27, lab, fontsize=11, color=col)
    hv_all = [r[2][0] for r in rows]; tri_all = [r[3][0] for r in rows]
    fig.text(0.02, 0.025,
             f"All {len(rows)} visible units, best branch direction:   today max {max(hv_all):.0f}°, {sum(x <= 15 for x in hv_all)} units within 15°"
             f"    |    triangular grid max {max(tri_all):.0f}°, {sum(x <= 15 for x in tri_all)} units within 15°.   "
             "Dashed = square to the side. Smaller angle = narrower, cleaner cut in the 27 mm band.",
             fontsize=12.5, color="#333")
    fig.savefig(f"{OUT}/idea3_angles.png", bbox_inches="tight", facecolor="white")


idea1(); idea2(); idea3()
print("ok")
