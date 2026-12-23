#!/usr/bin/env python3
"""Re-import the SketchUp exports (sim/export/*.dae) with an independent COLLADA parser (pycollada) and check them
against the sim's numbers (sim/export/*.stats.json, written by tools/export_sketchup.mjs):

  - <unit meter="1"/> and Z_UP; every node transform is rigid (no scale / shear -> SketchUp measures true size)
  - object count per category (= the sim: 60 Pinroses by type, 278 channels thick / thin, 11 sockets, 19 ceiling-grid bars ...)
  - floor bounding box = the measured floor polygon; walls 0 .. 2.86 m high
  - every channel cross-section is 17 x 17 or 17 x 30 mm
  - lengths: every one-piece vertical wall channel = its run in the layout (h_b - h_a) + the joint overlap (w), and every
    3D-space segment = its node-to-node length + w, i.e. 1 m in the sim = 1 m in the file

Usage: uv run --with pycollada --with numpy --with trimesh sim/tools/verify_export.py [sim/export/pinrose_V7.dae ...]
"""
import json, sys, pathlib
import numpy as np
import collada
from collada import scene as cs

ROOT = pathlib.Path(__file__).resolve().parents[1]
files = sys.argv[1:] or [str(ROOT / 'export/pinrose_V7.dae'), str(ROOT / 'export/pinrose_V7_3Ddemo.dae')]
LAYOUT = json.load(open(ROOT / 'tools/grid_ref/grid_v7_measured.json'))
fails = 0
ntri = {}


def ok(name, cond, extra=''):
    global fails
    if not cond:
        fails += 1
    print(('PASS ' if cond else 'FAIL ') + name + (('  ' + extra) if extra else ''))


def node_matrix(n):
    M = np.eye(4)
    for t in n.transforms:
        M = M @ t.matrix
    return M


def walk(n, M, out, path):
    """collect (path, world matrix, local vertices) for every geometry under node n"""
    if isinstance(n, cs.NodeNode):
        walk(n.node, M, out, path)
    elif isinstance(n, cs.Node):
        M = M @ node_matrix(n)
        nm = n.xmlnode.get('name') or n.id or ''
        for c in n.children:
            walk(c, M, out, path + [nm])
    elif isinstance(n, cs.GeometryNode):
        for prim in n.geometry.primitives:
            V = np.asarray(prim.vertex)
            ntri[id(V)] = len(prim)
            out.append((path, M, V))


def rigid(M):
    R = M[:3, :3]
    return np.allclose(R @ R.T, np.eye(3), atol=1e-5) and abs(np.linalg.det(R) - 1) < 1e-5


for f in files:
    print(f'\n=== {pathlib.Path(f).name}  ({pathlib.Path(f).stat().st_size / 1e6:.2f} MB)')
    st = json.load(open(f.replace('.dae', '.stats.json')))
    ex, by = st['expect'], st['stats']['by']
    col = collada.Collada(f, ignore=[collada.common.DaeUnsupportedError, collada.common.DaeBrokenRefError])
    ok('unit = 1 metre, up axis Z_UP', abs(col.assetInfo.unitmeter - 1.0) < 1e-12 and col.assetInfo.upaxis == 'Z_UP', f'{col.assetInfo.unitmeter} {col.assetInfo.upaxis}')
    top = col.scene.nodes
    cats = {n.xmlnode.get('name'): n for n in top}
    counts = {k: len([c for c in n.children if isinstance(c, cs.Node)]) for k, n in cats.items()}
    ok('categories = the sim export (names + object counts)', counts == by, json.dumps(counts))
    pin = {k: v for k, v in counts.items() if k.startswith('Pinrose_')}
    exp_types = {('Pinrose_0' if int(t) == 0 else f'Pinrose_{int(t):+d}'): c for t, c in ex['types'].items()}
    ok(f"{ex['units']} Pinroses, by type = the layout", sum(pin.values()) == ex['units'] and pin == exp_types, json.dumps(pin))
    nthick = sum(v for k, v in counts.items() if k.startswith('Channel_thick')); nthin = sum(v for k, v in counts.items() if k.startswith('Channel_thin'))
    ok(f"{ex['lines']} wall / floor / ceiling channels ({ex['thick']} thick 17x30 + {ex['lines'] - ex['thick']} thin 17x17)", nthick == ex['thick'] and nthin == ex['lines'] - ex['thick'], f'{nthick} + {nthin}')
    ok(f"{ex['paths']} 3D-space channel structures", counts.get('Channel_3D', 0) == ex['paths'], str(counts.get('Channel_3D', 0)))
    ok(f"{ex['sockets']} sockets, {ex['ceilGrid']} ceiling-grid bars, pier, window", counts.get('Sockets') == ex['sockets'] and counts.get('CeilingGrid') == ex['ceilGrid'] and counts.get('Pier') == 1 and counts.get('Window') == 1)
    # Pinroses: instances of one shared definition per type (SketchUp components)
    defs = {n.id for n in col.nodes}
    ok('each Pinrose type is ONE shared definition (library_nodes / instance_node = SketchUp component)', len(defs) == len(pin), f'{len(defs)} definitions: {sorted(defs)}')

    geo = []
    for n in top:
        walk(n, np.eye(4), geo, [])
    allrigid = all(rigid(M) for _, M, _ in geo)
    ok('every transform is rigid (no scale): sizes in SketchUp = the file', allrigid)
    world = lambda M, V: (np.c_[V.reshape(-1, 3), np.ones(V.reshape(-1, 3).shape[0])] @ M.T)[:, :3]
    allv = np.vstack([world(M, V) for _, M, V in geo])
    lo, hi = allv.min(0), allv.max(0)
    print(f'     whole model bbox: x {lo[0]:.3f}..{hi[0]:.3f}  y {lo[1]:.3f}..{hi[1]:.3f}  z {lo[2]:.3f}..{hi[2]:.3f} m  ({hi[0]-lo[0]:.3f} x {hi[1]-lo[1]:.3f} x {hi[2]-lo[2]:.3f})')
    # floor = the measured polygon (plan cm, y south -> SketchUp y = -plan y)
    fp = np.array(ex['floorPolygon']) / 100
    fv = np.vstack([world(M, V) for p, M, V in geo if p and p[0] == 'Floor'])
    flo, fhi = fv.min(0), fv.max(0)
    exp_lo, exp_hi = np.array([fp[:, 0].min(), -fp[:, 1].max()]), np.array([fp[:, 0].max(), -fp[:, 1].min()])
    ok(f'floor bbox = the measured floor: {exp_hi[0]-exp_lo[0]:.3f} x {exp_hi[1]-exp_lo[1]:.3f} m at z 0', np.allclose(flo[:2], exp_lo, atol=1e-4) and np.allclose(fhi[:2], exp_hi, atol=1e-4) and abs(flo[2]) < 1e-6 and abs(fhi[2]) < 1e-6,
       f'{fhi[0]-flo[0]:.4f} x {fhi[1]-flo[1]:.4f} m')
    wv = np.vstack([world(M, V) for p, M, V in geo if p and p[0] == 'Walls'])
    # not mirrored: the W-chamfer wall (plan NW corner, x 0..2.55, y 0..2.63 south) must be at SketchUp x > 0, y < 0 (north = +y)
    cv = np.vstack([world(M, V) for p, M, V in geo if len(p) > 1 and p[0] == 'Walls' and p[1].startswith('W-chamfer')]).mean(0)
    ok('not mirrored: the chamfer wall sits in the north-west corner (SketchUp +y = plan north)', 0 < cv[0] < 2 and -2 < cv[1] < 0, f'centre x {cv[0]:.2f} y {cv[1]:.2f}')
    ok(f"walls 0 .. {ex['H'] / 100:.2f} m high (Z up)", abs(wv[:, 2].min()) < 1e-6 and abs(wv[:, 2].max() - ex['H'] / 100) < 1e-6, f'{wv[:, 2].min():.4f} .. {wv[:, 2].max():.4f}')
    # channel cross-sections + lengths (local box extents)
    secs, lens = set(), {}
    for p, M, V in geo:
        if len(p) < 2 or not p[0].startswith('Channel'):
            continue
        e = np.ptp(V.reshape(-1, 3), axis=0)
        secs.add(tuple(sorted(np.round(e[1:] * 1000, 2))))
        lens.setdefault(tuple(p[:2]), []).append((p, e[0]))
    ok('every channel cross-section is 17 x 17 or 17 x 30 mm', secs <= {(17.0, 17.0), (17.0, 30.0)}, str(sorted(secs)))
    # vertical one-piece wall channels vs the layout
    lines = {l['id']: l for l in LAYOUT['lines']}
    errs = []
    for (c, name), parts in lens.items():
        if not c.startswith('Channel_t'):
            continue
        lid = name.split(' ')[0]; l = lines.get(lid)
        if not l or l['surf'] != 'wall' or len(parts) != 1 or abs(l['a']['s'] - l['b']['s']) > 1e-6:
            continue
        w = ex['lineDims'][lid][0]
        # the sim nudges each end 1e-4 of the run inward to pick the wall segment (v4.boxesOf) -> 0.02 % shorter run
        exp = (abs(l['b']['h'] - l['a']['h']) * (1 - 2e-4) + w) / 100
        errs.append((abs(parts[0][1] - exp), lid, parts[0][1], exp))
    if errs:
        e = max(errs)
        ok(f'{len(errs)} one-piece vertical wall channels: length = run + joint overlap (max error {e[0] * 1000:.4f} mm)', e[0] < 1e-5, f'e.g. {errs[0][1]}: {errs[0][2]:.4f} m in the file = {errs[0][3]:.4f} m in the layout')
    else:
        print('     (no one-piece vertical wall channel to compare - all are split by Pinroses)')
    if ex['paths']:
        errs3 = []
        for P in ex['pathList']:
            segs = [x for (c, n), v in lens.items() if c == 'Channel_3D' and n.startswith(P['id'] + ' ') for x in v]
            for i, (pth, L) in enumerate(sorted(segs, key=lambda x: int(x[0][2].split('_')[1]) if len(x[0]) > 2 else 1)):
                a, b = np.array(P['nodes'][i]), np.array(P['nodes'][i + 1])
                errs3.append((abs(L - (np.linalg.norm(b - a) + P['dims'][0]) / 100), P['id'], i + 1, np.linalg.norm(b - a) / 100, L))
        e = max(errs3)
        sample = min(errs3, key=lambda x: abs(x[3] - 1))
        ok(f'{len(errs3)} 3D-space segments: length = node-to-node + joint overlap (max error {e[0] * 1000:.4f} mm)', e[0] < 1e-5, f'e.g. {sample[1]} seg {sample[2]}: nodes {sample[3]:.4f} m apart -> box {sample[4]:.4f} m')
    tris = sum(ntri.get(id(V), 0) for _, _, V in geo)
    ok(f'file size < 30 MB', pathlib.Path(f).stat().st_size < 30e6, f'{tris} triangles after instancing expanded')
    # the GLB next to it (trimesh): same extent (glTF is Y up, metres)
    g = pathlib.Path(f.replace('.dae', '.glb'))
    if g.exists():
        import trimesh
        sc = trimesh.load(str(g))
        e = sc.extents
        ok(f'{g.name}: same size as the DAE (glTF Y up, metres)', np.allclose([e[0], e[2], e[1]], hi - lo, atol=1e-3), f'{e[0]:.3f} x {e[2]:.3f} x {e[1]:.3f} m, {len(sc.graph.nodes_geometry)} mesh nodes')

print('\nALL PASS' if not fails else f'\n{fails} FAIL')
sys.exit(1 if fails else 0)
