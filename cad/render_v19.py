"""v19 renders: boss close-up sections (v17 vs v19, nut + screw + strap ear) and 3D close-up / print orientation (pyvista)."""
import sys
from pathlib import Path
import numpy as np, trimesh, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, RegularPolygon, Circle
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as V
import pinrose_v19 as P
OUT = P.OUT
TN = sys.argv[1] if len(sys.argv) > 1 else "m40"
A18 = V.HERE / "out_v18" / "asm"
c17 = trimesh.load(P.REF17 / f"cover_{TN}.stl")
c19 = trimesh.load(OUT / f"cover_{TN}.stl")
strap = trimesh.load(A18 / "strap.stl"); strap2 = trimesh.load(A18 / "strap2.stl"); motor = trimesh.load(A18 / "motor.stl")
CV = "#efe9dc"; ST = "#cfe3f5"; MO = "#e8d0d0"
bx = V.AXIS_X + P.BOSS_X          # right-hand bosses (x = -27)
(y1, s1), (y2, s2) = P.STRAP_YS


def draw_sec(ax, m, origin, normal, col, proj, **kw):
    s = m.section(plane_origin=origin, plane_normal=normal)
    if s is None:
        return
    p2 = s.discrete
    for e in p2:
        e = np.asarray(e)
        ax.add_patch(MPoly(proj(e), closed=True, fc=col, ec="#333", lw=0.6, **kw))


def sec_filled(ax, m, origin, normal, col, proj):
    """even-odd fill: draw polygons_full of the section in the plane's own 2D frame via proj."""
    s = m.section(plane_origin=origin, plane_normal=normal)
    if s is None:
        return
    import shapely
    from shapely.geometry import Polygon
    from shapely.ops import unary_union
    polys = [Polygon(proj(np.asarray(e))) for e in s.discrete if len(e) > 3]
    g = None
    for p in polys:
        p = p.buffer(0)
        g = p if g is None else g.symmetric_difference(p)
    for q in getattr(g, "geoms", [g]):
        if q.is_empty:
            continue
        path_pts = [np.asarray(q.exterior.coords)] + [np.asarray(h.coords) for h in q.interiors]
        from matplotlib.path import Path as MPath
        from matplotlib.patches import PathPatch
        verts = np.vstack(path_pts); codes = []
        for pp in path_pts:
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(pp) - 2) + [MPath.CLOSEPOLY]
        ax.add_patch(PathPatch(MPath(verts, codes), fc=col, ec="#333", lw=0.6))


fig, axs = plt.subplots(3, 2, figsize=(15, 17))
for col_i, (cov, ver) in enumerate(((c17, "v17 (printed): round Ø10"), (c19, "v19: square 12 x 12"))):
    # row 0: plan at nut height
    ax = axs[0, col_i]
    sec_filled(ax, cov, [0, 0, 11.0], [0, 0, 1], CV, lambda e: e[:, :2])
    for yb in (y1, y2):
        ax.add_patch(RegularPolygon((bx, yb), 6, radius=P.NUT_CORNER, orientation=0.0, fc="#8a8a8a", ec="k", lw=0.8, zorder=5))
        ax.add_patch(Circle((bx, yb), 1.5, fc="#444", zorder=6))
        ax.add_patch(Rectangle((V.AXIS_X - 20, yb - 5), 40, 10, fill=False, ec="#2a6fb0", ls="--", lw=1, zorder=7))
    ax.add_patch(Rectangle((V.AXIS_X - 11, 55), 22, 60, fill=False, ec="#b03030", ls=":", lw=1.2))
    ax.text(V.AXIS_X, 100, "motor\n(r 11)", ha="center", color="#b03030", fontsize=9)
    ax.set_xlim(-45, -14); ax.set_ylim(55, 93); ax.set_aspect("equal"); ax.grid(lw=0.3)
    ax.set_title(f"{ver}\nPLAN at nut height (z 11), right-hand bosses; grey = M3 nut, blue dashed = strap ear", fontsize=10)
    # row 1: section along the slots (plane x = screw axis)
    ax = axs[1, col_i]
    sec_filled(ax, cov, [bx, 0, 0], [1, 0, 0], CV, lambda e: e[:, 1:3])
    for m in (strap, strap2):
        sec_filled(ax, m, [bx, 0, 0], [1, 0, 0], ST, lambda e: e[:, 1:3])
    for yb in (y1, y2):
        ax.add_patch(Rectangle((yb - P.NUT_CORNER, P.SLOT_TOP_Z - P.NUT_T), 2 * P.NUT_CORNER, P.NUT_T, fc="#8a8a8a", ec="k", zorder=5))
        ax.add_patch(Rectangle((yb - 1.5, P.EAR_TOP_Z - P.SCREW_L), 3.0, P.SCREW_L, fc="#444", alpha=0.75, zorder=6))
        ax.add_patch(Rectangle((yb - 2.75, P.EAR_TOP_Z), 5.5, 1.8, fc="#444", alpha=0.75, zorder=6))
    ax.annotate("2.6 above the nut\n(unchanged)", xy=(y2 + 3.3, 13.7), xytext=(y2 + 7, 22), fontsize=8, arrowprops=dict(arrowstyle="->"))
    ax.set_xlim(54, 94); ax.set_ylim(-1, 31); ax.set_aspect("equal"); ax.grid(lw=0.3)
    ax.set_title("SECTION along the slots (x = screw axis): M3x10 + nut, strap ear above\nstrap 1 slot opens toward the cup (left), strap 2 toward the tip (right)", fontsize=10)
    # row 2: section across a slot (plane y = strap 2 screw)
    ax = axs[2, col_i]
    sec_filled(ax, cov, [0, y2 + 1.8, 0], [0, 1, 0], CV, lambda e: e[:, [0, 2]])
    sec_filled(ax, motor, [0, y2 + 1.8, 0], [0, 1, 0], MO, lambda e: e[:, [0, 2]])
    sec_filled(ax, strap2, [0, y2 + 1.8, 0], [0, 1, 0], ST, lambda e: e[:, [0, 2]])
    ax.add_patch(Rectangle((bx - 2.75, P.SLOT_TOP_Z - P.NUT_T), 5.5, P.NUT_T, fc="#8a8a8a", ec="k", zorder=5))
    ax.set_xlim(-46, -12); ax.set_ylim(-1, 31); ax.set_aspect("equal"); ax.grid(lw=0.3)
    ax.set_title("SECTION across the strap-2 slot (y = 82.8): side walls each side of the nut\nfront face at the bottom = the print bed", fontsize=10)
fig.suptitle(f"Pinrose v19 strap boss, type {P.LABEL[TN]}: square 12x12 + 2 mm root flare, nut slot 6.0 x 3.1 with 0.5 entry chamfer, "
             "nut height and screw M3x10 unchanged", fontsize=12)
fig.tight_layout(rect=[0, 0, 1, 0.98])
fig.savefig(OUT / f"pinrose_v19_boss_sections_{TN}.png", dpi=110)
print("sections ok")

# ---------------- 3D close-up + print orientation (pyvista)
import pyvista as pv
pv.OFF_SCREEN = True


def pvm(m):
    f = np.c_[np.full(len(m.faces), 3), m.faces].ravel()
    return pv.PolyData(np.asarray(m.vertices), f)


box = trimesh.creation.box(extents=[40, 44, 20]); box.apply_translation([bx - 2, 73.5, 9])
nuts = []
for yb, sy in P.STRAP_YS:
    for sx in (-1, 1):
        n = trimesh.creation.cylinder(radius=P.NUT_CORNER, height=P.NUT_T, sections=6)
        n.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 6, [0, 0, 1]))     # corners along y, flats facing the slot walls
        n.apply_translation([V.AXIS_X + sx * P.BOSS_X, yb + sy * 5.0, P.SLOT_TOP_Z - P.NUT_T / 2 - 0.35])   # nut half way in
        nuts.append(n)
pl = pv.Plotter(off_screen=True, shape=(1, 2), window_size=(2000, 950))
for i, cov in enumerate((c17, c19)):
    pl.subplot(0, i)
    cl = trimesh.boolean.intersection([cov, box], engine="manifold")
    pl.add_mesh(pvm(cl), color="#efe9dc", smooth_shading=False, specular=0.2)
    for n in nuts:
        n2 = n.copy()
        pl.add_mesh(pvm(n2), color="#7d7d7d")
    pl.add_text(["v17: round Ø10 bosses", "v19: square 12x12, wider slot with chamfered mouth"][i], font_size=12)
    pl.camera_position = [(bx + 30, 30, 60), (bx - 2, 73, 8), (0, 0, 1)]
pl.screenshot(OUT / f"pinrose_v19_boss_closeup3d_{TN}.png")
pl.close()

# print orientation: front face on the bed, rim up; bosses highlighted
pl = pv.Plotter(off_screen=True, window_size=(1600, 1100))
zone = trimesh.boolean.union([trimesh.creation.box(extents=[2 * P.ZONE_HALF, 2 * P.ZONE_HALF, 15.2], transform=trimesh.transformations.translation_matrix([x, y, 7.6]))
                               for _, x, y, _s in P.bosses()], engine="manifold")
boss_part = trimesh.boolean.intersection([trimesh.boolean.difference([c19, c17], engine="manifold"), zone], engine="manifold")
boss_part = trimesh.util.concatenate([b for b in boss_part.split(only_watertight=False) if abs(b.volume) > 0.5])
rest = trimesh.boolean.difference([c19, boss_part], engine="manifold")
pl.add_mesh(pvm(rest), color="#efe9dc", opacity=1.0)
pl.add_mesh(pvm(boss_part), color="#d9534f")
bed = pv.Plane(center=(c19.bounds.mean(0)[0], c19.bounds.mean(0)[1], -0.2), direction=(0, 0, 1), i_size=200, j_size=240)
pl.add_mesh(bed, color="#3a3a3a")
pl.add_text(f"v19 cover {P.LABEL[TN]}: print FRONT FACE DOWN, rim up, no supports.\nRed = material added for the 4 square strap bosses (nut slots open sideways; "
            "slot roof = 6.0 mm flat bridge, mouths 45 deg)", font_size=11)
pl.camera_position = [(-43 + 70, -40, 230), (-43, 70, 10), (0, 0, 1)]
pl.screenshot(OUT / f"pinrose_v19_print_orientation_{TN}.png")
pl.close()
print("3d ok")
