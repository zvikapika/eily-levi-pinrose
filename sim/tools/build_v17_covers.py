#!/usr/bin/env python3
"""The v17 covers (all 9 printed angle types, incl. the new +45 / +50) as one decimated GLB for the simulator's
Version 6, plus the channel geometry per type and the uncut v17 shell.

Usage (from repo root):
    uv run --with trimesh --with numpy --with scipy --with networkx --with fast-simplification \
        sim/tools/build_v17_covers.py [--target 6000]

Sources: print/1_unit_v17/type_<t>/cover_<t>.stl (the printed covers), cad/out_v17/chans.json (channel line per type),
cad/out_v17/asm/cover_base_v6_nosnap.stl (the uncut shell every type is cut from).
Frame = the sim's unit frame (same as build_v15_covers.py): metres, origin = funnel axis on the wall plane, +X across,
+Y toward the tip (roll 0), +Z out of the wall.

Outputs:
  sim/assets/unit_v17.glb        nodes cover_t0, cover_p12, cover_m14, cover_p25, cover_m27, cover_p38, cover_m40,
                                 cover_p45, cover_p50 (each decimated to ~target triangles)
  sim/assets/unit_v17_uncut.glb  node cover_uncut (the v17 shell, decimated)
  sim/assets/unit_v17.json       per type (unit frame, cm): M = the point the channel line runs through (between the
                                 straight sides), d = line direction, ends = the channel end points inside the notches
"""
import argparse, json
import numpy as np
import trimesh

ap = argparse.ArgumentParser()
ap.add_argument('--print', dest='prn', default='print/1_unit_v17')
ap.add_argument('--cad', default='cad/out_v17')
ap.add_argument('--out', default='sim/assets/unit_v17.glb')
ap.add_argument('--target', type=int, default=6000)
a = ap.parse_args()

CUP = (-43.0, 15.5)
DEPTH = 50.0
TYPES = {'t0': 0, 'p12': 12, 'm14': -14, 'p25': 25, 'm27': -27, 'p38': 38, 'm40': -40, 'p45': 45, 'p50': 50}


def to_unit(v):  # pinrus frame (mm) -> unit frame (mm)
    v = np.atleast_2d(np.asarray(v, float))
    if v.shape[1] == 2:
        return np.c_[-(v[:, 0] - CUP[0]), v[:, 1] - CUP[1]]
    return np.c_[-(v[:, 0] - CUP[0]), v[:, 1] - CUP[1], DEPTH - v[:, 2]]


def load(path):
    m = trimesh.load(path, force='mesh')
    n0 = len(m.faces)
    if n0 > a.target:
        import fast_simplification
        v, f = fast_simplification.simplify(np.asarray(m.vertices, np.float32), np.asarray(m.faces), target_reduction=1 - a.target / n0)
        m = trimesh.Trimesh(vertices=v, faces=f, process=True)
    mm = trimesh.Trimesh(vertices=to_unit(m.vertices) / 1000.0, faces=m.faces, process=True)
    mm.fix_normals()
    return mm, n0


chans = json.load(open(f'{a.cad}/chans.json'))
scene = trimesh.Scene()
meta = {'src': a.prn, 'chans': f'{a.cad}/chans.json', 'types': {}}
for tn, tilt in TYPES.items():
    mm, n0 = load(f'{a.prn}/type_{tn}/cover_{tn}.stl')
    scene.add_geometry(mm, node_name=f'cover_{tn}', geom_name=f'cover_{tn}')
    c = chans[tn]
    M = to_unit(c['q'])[0] / 10.0
    d = np.array([-c['d'][0], c['d'][1]])          # x flips with the frame
    ends = []
    for e in c['ends'].values():
        p = np.array(e['c0']) + np.array(e['din']) * e['a_end']
        ends.append({'side': e['front'], 'p': (to_unit(p)[0] / 10.0).round(4).tolist(), 'insert_mm': round(e['a_end'], 2)})
    meta['types'][str(tilt)] = {'name': tn, 'tris_src': n0, 'tris': int(len(mm.faces)), 'bounds_mm': (mm.bounds * 1000).round(2).tolist(),
                                'M': M.round(4).tolist(), 'd': d.round(6).tolist(), 'angle_deg': round(float(np.degrees(np.arctan2(d[1], d[0]))), 3), 'ends': ends}
    print(tn, n0, '->', len(mm.faces), 'tris; M', M.round(3).tolist(), 'd', d.round(4).tolist())
scene.export(a.out)
um, n0 = load(f'{a.cad}/asm/cover_base_v6_nosnap.stl')
su = trimesh.Scene(); su.add_geometry(um, node_name='cover_uncut', geom_name='cover_uncut')
su.export(a.out.replace('.glb', '_uncut.glb'))
meta['uncut'] = {'tris_src': n0, 'tris': int(len(um.faces)), 'bounds_mm': (um.bounds * 1000).round(2).tolist()}
print('uncut', n0, '->', len(um.faces), 'tris', meta['uncut']['bounds_mm'])
with open(a.out.replace('.glb', '.json'), 'w') as fh:
    json.dump(meta, fh, indent=1)
