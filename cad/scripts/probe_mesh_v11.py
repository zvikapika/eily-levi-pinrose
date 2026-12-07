import sys, numpy as np, trimesh
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pinrose_v11 as P11
for tn in P11.TYPES:
    m = trimesh.load(P11.OUT / "asm" / f"cover_{tn}.stl")
    e = m.edges_unique_length
    a = m.area_faces
    # vertex pairs closer than 1e-3 that are not merged
    from scipy.spatial import cKDTree
    t = cKDTree(m.vertices)
    pr = t.query_pairs(2e-3)
    print(tn, "faces", len(m.faces), "minedge", round(float(e.min()), 6), "edges<1e-3", int((e < 1e-3).sum()), "area<1e-6", int((a < 1e-6).sum()),
          "area<1e-4", int((a < 1e-4).sum()), "close vertex pairs<2e-3", len(pr))
