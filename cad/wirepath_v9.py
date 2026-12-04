"""Free wire path through the Pinrose cover: voxel EDT + widest-path (bottleneck) search between the two channel ends.

free = (inside the cover's outer outline, 0 < z < 50) U (inside the channel test bodies), minus every solid
(cover with the standard cuts opened, bracket, motor+flange+shaft, straps, ring, coupler sweep, crank sweep).
The bundle centre must stay >= r from every solid; the largest r that still connects the channel outside one side to
the channel outside the other side is the bottleneck. EDT is between voxel centres, so the reported clearance is
EDT - H/2 (conservative by up to H/2).
"""
import numpy as np
import trimesh
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from shapely.geometry import Point
from shapely import contains_xy

H = 0.5
X0, X1, Y0, Y1, Z0, Z1 = -110.0, 25.0, -20.0, 160.0, 0.0, 50.0


def grid():
    xs = np.arange(X0 + H / 2, X1, H); ys = np.arange(Y0 + H / 2, Y1, H); zs = np.arange(Z0 + H / 2, Z1, H)
    return xs, ys, zs


def raster(mesh, xs, ys, zs):
    """solid occupancy [nx, ny, nz] by z slices (even-odd over every section loop)."""
    occ = np.zeros((len(xs), len(ys), len(zs)), bool)
    zlo, zhi = mesh.bounds[0][2], mesh.bounds[1][2]
    for k, z in enumerate(zs):
        if z < zlo or z > zhi:
            continue
        s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            continue
        m = np.zeros((len(ys), len(xs)), bool)
        for e in s.discrete:
            if len(e) < 3:
                continue
            px = (e[:, 0] - X0) / H - 0.5; py = (e[:, 1] - Y0) / H - 0.5
            img = Image.new("1", (len(xs), len(ys)), 0)
            ImageDraw.Draw(img).polygon(list(zip(px.tolist(), py.tolist())), fill=1)
            m ^= np.asarray(img, bool)
        occ[:, :, k] |= m.T
    return occ


def plan_mask(poly, xs, ys):
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    return contains_xy(poly, X, Y)


def wire_path(solids, channels, out1, static_occ=None):
    """solids: dict name -> mesh; channels: [meshA, meshB]. Returns dict + path points (mm)."""
    xs, ys, zs = grid()
    occ = np.zeros((len(xs), len(ys), len(zs)), bool) if static_occ is None else static_occ.copy()
    for m in solids.values():
        occ |= raster(m, xs, ys, zs)
    inside = plan_mask(out1, xs, ys)[:, :, None] & np.ones(len(zs), bool)[None, None, :]
    chs = [raster(c, xs, ys, zs) for c in channels]
    outside_unit = ~plan_mask(out1.buffer(1.0), xs, ys)[:, :, None]
    free = (inside | chs[0] | chs[1]) & ~occ
    pad = np.pad(free, 1, constant_values=False)
    edt = ndimage.distance_transform_edt(pad, sampling=H)[1:-1, 1:-1, 1:-1]
    seedA = chs[0] & outside_unit & free
    seedB = chs[1] & outside_unit & free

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
    # path at the bottleneck: dijkstra on voxels with edt >= rb, cost favours clearance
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
    pe = edt[tuple(coords.T)]
    # keep only the part inside the unit (+2 mm) for reporting
    ins = np.array([out1.buffer(2.0).contains(Point(p[:2])) for p in pts])
    res = dict(connected=True, bottleneck_edt_mm=round(rb, 2), max_bundle_diameter_mm=round(2 * (rb - H / 2), 1),
               clearance_for_8mm_bundle_mm=round(rb - H / 2 - 4.0, 2), path_len_inside_mm=round(float(
                   np.linalg.norm(np.diff(pts[ins], axis=0), axis=1).sum()), 1) if ins.sum() > 1 else 0.0,
               path_z_range_inside=np.round([pts[ins, 2].min(), pts[ins, 2].max()], 1).tolist() if ins.any() else None,
               voxel_mm=H)
    return res, pts, edt


def static_occupancy(solids):
    xs, ys, zs = grid()
    occ = np.zeros((len(xs), len(ys), len(zs)), bool)
    for m in solids.values():
        occ |= raster(m, xs, ys, zs)
    return occ
