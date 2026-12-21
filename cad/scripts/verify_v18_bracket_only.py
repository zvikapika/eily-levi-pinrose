"""Independent re-verification (t_a5c6cf0e) that v18 is BRACKET-ONLY against the UNCHANGED existing covers.
Uses only DELIVERED files: print/1_unit_v18 bracket print STLs vs the shipped covers print/1_unit_v17/type_<t>/cover_<t>.stl
(9 types) and print/1_unit_v16/type_m40/cover_m40.stl (the printed one, for the m40 sample).
The print STL is registered onto the build's cover-frame bracket (out_v18*/asm/bracket_<t>.stl) by ICP and the fit is proven by
symmetric difference ~0; then it is intersected with the shipped cover. Allowed overlap: the arc-snap preload only (small bodies
near the round end at the groove height). Writes cad/out_v18/verify_bracket_only.json."""
import json
from pathlib import Path
import numpy as np, trimesh

H = Path(__file__).resolve().parents[1]
R = H.parent
TYPES = "t0 p12 m14 p25 m27 p38 m40 p45 p50".split()


def symdiff(a, b):
    return float(trimesh.boolean.difference([a, b], engine="manifold").volume
                 + trimesh.boolean.difference([b, a], engine="manifold").volume)


def register(prt, asm):
    """Rigid fit print file -> cover-frame bracket: PCA frames (4 proper sign choices) as starts, then point-to-point ICP on
    the vertex sets (KD-tree); the best fit must have ~0 residual (the build only applies a rigid transform)."""
    from scipy.spatial import cKDTree
    a, b = np.asarray(prt.vertices), np.asarray(asm.vertices)
    ca, cb = a.mean(0), b.mean(0)
    _, _, Va = np.linalg.svd(a - ca, full_matrices=False); _, _, Vb = np.linalg.svd(b - cb, full_matrices=False)
    tree = cKDTree(b)
    best = None
    for s in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
        Rm = Vb.T @ np.diag(s) @ Va
        if np.linalg.det(Rm) < 0:
            Rm = Vb.T @ np.diag(np.array(s) * np.array([1, 1, -1])) @ Va
        M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = cb - Rm @ ca
        M2, _, cost = trimesh.registration.icp(a, b, initial=M, threshold=1e-9, max_iterations=60, reflection=False, scale=False)
        q = trimesh.transform_points(a, M2)
        d = float(tree.query(q)[0].max())
        if best is None or d < best[1]:
            best = (M2, d)
    assert best[1] < 0.01, best[1]
    q = prt.copy(); q.apply_transform(best[0])
    return q, best[1]


def _unused(prt, asm):
    A = prt.triangles[prt.area_faces > 1e-6].reshape(-1, 3); B = asm.triangles[asm.area_faces > 1e-6].reshape(-1, 3)
    assert A.shape == B.shape, (A.shape, B.shape)
    X = np.hstack([A, np.ones((len(A), 1))])
    T, *_ = np.linalg.lstsq(X, B, rcond=None)
    Rm = T[:3].T
    res = float(np.abs(X @ T - B).max())
    assert np.allclose(Rm @ Rm.T, np.eye(3), atol=1e-4) and abs(np.linalg.det(Rm) - 1) < 1e-4 and res < 1e-3, (Rm, res)
    M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = T[3]
    q = prt.copy(); q.apply_transform(M)
    return q, res


def pair(prt_path, asm_path, cover_path):
    prt, asm = (trimesh.load(p) for p in (prt_path, asm_path)); cov = trimesh.load(cover_path)
    p, cost = register(prt, asm)
    sd = symdiff(p, asm)
    r = trimesh.boolean.intersection([cov, p], engine="manifold")
    bodies = [] if (r.is_empty or len(r.faces) == 0) else r.split(only_watertight=False)
    bl = [dict(vol=round(abs(float(b.volume)), 4), bounds=np.round(b.bounds, 2).tolist()) for b in bodies]
    tot = sum(b["vol"] for b in bl)
    return dict(fit_max_residual_mm=round(float(cost), 6), print_vs_asm_symdiff_mm3=round(sd, 4),
                print_volume=round(float(prt.volume), 2), overlap_total_mm3=round(tot, 4), overlap_bodies=bl,
                cover_watertight=bool(cov.is_watertight), bracket_watertight=bool(prt.is_watertight))


res = {}
for t in TYPES:
    res[t] = pair(R / f"print/1_unit_v18/type_{t}/pinruswall_{t}.stl", H / f"out_v18/asm/bracket_{t}.stl",
                  R / f"print/1_unit_v17/type_{t}/cover_{t}.stl")
    print(t, json.dumps({k: v for k, v in res[t].items() if k != "overlap_bodies"}), len(res[t]["overlap_bodies"]), flush=True)
res["sample_m40_vs_printed_v16_cover"] = pair(
    R / "print/1_unit_v18/sample_m40_for_v16_cover/pinruswall_m40_v16cover.stl",
    H / "out_v18_m40_for_v16_cover/asm/bracket_m40.stl", R / "print/1_unit_v16/type_m40/cover_m40.stl")
# negative control: the 9-type m40 bracket on the printed v16 cover must NOT be clean (proves why the sample exists)
res["control_typeset_m40_on_v16_cover"] = pair(
    R / "print/1_unit_v18/type_m40/pinruswall_m40.stl", H / "out_v18/asm/bracket_m40.stl", R / "print/1_unit_v16/type_m40/cover_m40.stl")
# the shipped covers equal the build's reference covers (frame + identity)
res["shipped_cover_vs_build_reference_symdiff_mm3"] = {
    **{t: round(symdiff(trimesh.load(R / f"print/1_unit_v17/type_{t}/cover_{t}.stl"), trimesh.load(H / f"out_v18/asm/cover_{t}.stl")), 4) for t in TYPES},
    "v16_m40": round(symdiff(trimesh.load(R / "print/1_unit_v16/type_m40/cover_m40.stl"),
                             trimesh.load(H / "out_v18_m40_for_v16_cover/asm/cover_m40.stl")), 4)}
print(json.dumps({k: res[k] for k in ("sample_m40_vs_printed_v16_cover", "control_typeset_m40_on_v16_cover",
                                      "shipped_cover_vs_build_reference_symdiff_mm3")}, indent=1))
(H / "out_v18/verify_bracket_only.json").write_text(json.dumps(res, indent=1))
