"""Wire path for v11: same voxel EDT + widest path as wirepath_v9, but with separate SEED bodies (the real channel bores
beyond the neck tips), so the bundle has to pass the necks, the stubs, the wall openings and the inside of the unit.
The grid is widened to the stubs + real channels (module globals of wirepath_v9 are set before the call)."""
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import Point
import wirepath_v9 as WP


def set_grid(x0, x1, y0, y1, z0=0.0, z1=50.0):
    WP.X0, WP.X1, WP.Y0, WP.Y1, WP.Z0, WP.Z1 = x0, x1, y0, y1, z0, z1


def wire_path(solids, free_extra, seeds, out1, static_occ=None):
    H = WP.H
    xs, ys, zs = WP.grid()
    occ = np.zeros((len(xs), len(ys), len(zs)), bool) if static_occ is None else static_occ.copy()
    for m in solids.values():
        occ |= WP.raster(m, xs, ys, zs)
    inside = WP.plan_mask(out1, xs, ys)[:, :, None] & np.ones(len(zs), bool)[None, None, :]
    fx = np.zeros_like(occ)
    for m in free_extra:
        fx |= WP.raster(m, xs, ys, zs)
    free = (inside | fx) & ~occ
    pad = np.pad(free, 1, constant_values=False)
    edt = ndimage.distance_transform_edt(pad, sampling=H)[1:-1, 1:-1, 1:-1]
    seedA = WP.raster(seeds[0], xs, ys, zs) & free
    seedB = WP.raster(seeds[1], xs, ys, zs) & free

    def connects(r):
        lab, _ = ndimage.label(edt >= r)
        a = set(np.unique(lab[seedA & (edt >= r)])) - {0}
        b = set(np.unique(lab[seedB & (edt >= r)])) - {0}
        return len(a & b) > 0
    lo, hi = 0.0, float(edt.max())
    if not connects(lo + 1e-6):
        return dict(connected=False), None, edt
    for _ in range(14):
        mid = (lo + hi) / 2
        if connects(mid):
            lo = mid
        else:
            hi = mid
    rb = lo
    sel = edt >= rb - 1e-6
    idx = -np.ones(sel.shape, np.int64); n = int(sel.sum()); idx[sel] = np.arange(n)
    rows, cols, w = [], [], []
    ev = edt[sel]
    for ax in range(3):
        a = np.take(sel, range(sel.shape[ax] - 1), axis=ax) & np.take(sel, range(1, sel.shape[ax]), axis=ax)
        i0 = np.take(idx, range(sel.shape[ax] - 1), axis=ax)[a]; i1 = np.take(idx, range(1, sel.shape[ax]), axis=ax)[a]
        c = H * (1.0 + 3.0 / np.minimum(ev[i0], ev[i1]))
        rows += [i0, i1]; cols += [i1, i0]; w += [c, c]
    src = n
    sa = idx[seedA & sel]
    rows.append(np.full(len(sa), src)); cols.append(sa); w.append(np.full(len(sa), 1e-6))
    G = coo_matrix((np.concatenate(w), (np.concatenate(rows), np.concatenate(cols))), shape=(n + 1, n + 1)).tocsr()
    dist, pred = dijkstra(G, indices=src, return_predecessors=True)
    sb = idx[seedB & sel]
    tgt = sb[np.argmin(dist[sb])]
    path = []
    cur = tgt
    while cur != src and cur >= 0:
        path.append(cur); cur = pred[cur]
    coords = np.argwhere(sel)[path[::-1]]
    pts = np.c_[xs[coords[:, 0]], ys[coords[:, 1]], zs[coords[:, 2]]]
    ins = np.array([out1.contains(Point(p[:2])) for p in pts])
    res = dict(connected=True, bottleneck_edt_mm=round(rb, 2), max_bundle_diameter_mm=round(2 * (rb - H / 2), 1),
               clearance_for_8mm_bundle_mm=round(rb - H / 2 - 4.0, 2),
               path_len_mm=round(float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()), 1),
               path_z_range_inside=np.round([pts[ins, 2].min(), pts[ins, 2].max()], 1).tolist() if ins.any() else None,
               voxel_mm=H)
    return res, pts, edt
