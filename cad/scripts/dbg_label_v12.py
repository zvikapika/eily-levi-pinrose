"""debug: free floor region for the v12 cover label"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pinrose_v12 as P12
import pinrose_v6 as P6
import pinrose_v2 as V
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import trimesh

cov = trimesh.load(P6.OUT / "asm" / "cover.stl")
c, b, _ = V.load_refs()
o0, i0 = P6.shell_outlines(c); _, in1 = P6.grow(o0, i0)
fig, axs = plt.subplots(1, 3, figsize=(15, 8))
for ax, z in zip(axs, (3.3, 4.0, 6.0)):
    fr = P12.free_region(cov, z, in1.buffer(-1.0))
    for g in getattr(fr, "geoms", [fr]):
        xs, ys = g.exterior.xy; ax.fill(xs, ys, alpha=0.5)
        for r in g.interiors:
            xs, ys = r.xy; ax.plot(xs, ys, "k-", lw=0.5)
    xs, ys = in1.exterior.xy; ax.plot(xs, ys, "r-")
    g = P12.text_polys("+25", 8.0, (V.AXIS_X, 125.0))
    for p in getattr(g, "geoms", [g]):
        xs, ys = p.exterior.xy; ax.plot(xs, ys, "b-")
    ax.set_aspect("equal"); ax.set_title(f"z {z}")
    print(z, fr.geom_type, round(fr.area, 1), g.bounds)
fig.savefig(P12.OUT / "_dbg_floor.png", dpi=80)
