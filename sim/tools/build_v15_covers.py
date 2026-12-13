#!/usr/bin/env python3
"""The v15 covers (one per printed angle type) as one GLB for the simulator's Version 5, plus the channel geometry per type.

Usage (from repo root):
    uv run --with trimesh --with numpy --with scipy --with networkx sim/tools/build_v15_covers.py [--src cad/out_v15] [--out sim/assets/unit_v15.glb]

Frame = the sim's unit frame (same as tools/build_unit_glb.py): metres, origin = funnel axis on the wall plane,
+X across, +Y toward the tip (roll 0), +Z out of the wall. The v15 covers are modelled in the v1 'pinrus' frame
(cup axis at x -43, y 15.5; rim on the wall at z 50), so the same transform as the v1/v4 cover applies.
Nodes: cover_t0, cover_p12, cover_m14, cover_p25, cover_m27, cover_p38, cover_m40.

unit_v15.json, per type (unit frame, cm): M = the point the channel line runs through (middle of the two straight-side
middles), d = the line direction, ends = the two channel END points (c0 + din * a_end from cad/out_v15/chans.json: the
17x17 channel goes ~10 mm into each open notch and stops there).

Also writes unit_v15_uncut.glb (node cover_uncut): the uncut v15 cover shell (no notches / windows / label), which
Version 5 draws for every unit since the artist asked for free placement (Dec 13).
"""
import argparse, json
import numpy as np
import trimesh

ap = argparse.ArgumentParser()
ap.add_argument('--src', default='cad/out_v15')
ap.add_argument('--out', default='sim/assets/unit_v15.glb')
a = ap.parse_args()

CUP = (-43.0, 15.5)
DEPTH = 50.0
TYPES = {'t0': 0, 'p12': 12, 'm14': -14, 'p25': 25, 'm27': -27, 'p38': 38, 'm40': -40}


def to_unit(v):  # pinrus frame (mm) -> unit frame (mm)
    v = np.atleast_2d(np.asarray(v, float))
    if v.shape[1] == 2:
        return np.c_[-(v[:, 0] - CUP[0]), v[:, 1] - CUP[1]]
    return np.c_[-(v[:, 0] - CUP[0]), v[:, 1] - CUP[1], DEPTH - v[:, 2]]


chans = json.load(open(f'{a.src}/chans.json'))
scene = trimesh.Scene()
meta = {'src': a.src, 'types': {}}
for tn, tilt in TYPES.items():
    m = trimesh.load(f'{a.src}/cover_{tn}.stl', force='mesh')
    mm = trimesh.Trimesh(vertices=to_unit(m.vertices) / 1000.0, faces=m.faces, process=True)
    mm.fix_normals()
    scene.add_geometry(mm, node_name=f'cover_{tn}', geom_name=f'cover_{tn}')
    c = chans[tn]
    M = to_unit(c['q'])[0] / 10.0
    d = np.array([-c['d'][0], c['d'][1]])          # direction: x flips with the frame
    ends = []
    for k, e in c['ends'].items():
        p = np.array(e['c0']) + np.array(e['din']) * e['a_end']
        ends.append({'side': e['front'], 'p': (to_unit(p)[0] / 10.0).round(4).tolist(), 'outer': (to_unit(e['c0'])[0] / 10.0).round(4).tolist(), 'insert_mm': round(e['a_end'], 2)})
    meta['types'][str(tilt)] = {'name': tn, 'tris': int(len(mm.faces)), 'bounds_mm': (mm.bounds * 1000).round(2).tolist(),
                                'M': M.round(4).tolist(), 'd': d.round(6).tolist(), 'angle_deg': round(float(np.degrees(np.arctan2(d[1], d[0]))), 3), 'ends': ends}
scene.export(a.out)
with open(a.out.replace('.glb', '.json'), 'w') as fh:
    json.dump(meta, fh, indent=1)
# the UNCUT v15 cover (Version 5 free placement, artist Dec 13: no notches drawn): the v6 shell without snap grooves that
# every v15 type is cut from (pinrose_v15.export -> asm/cover_base_v6_nosnap.stl) - no notches, no clip windows, no label.
# Same outer shape for all 7 types, so one node: cover_uncut.
un = trimesh.load(f'{a.src}/asm/cover_base_v6_nosnap.stl', force='mesh')
um = trimesh.Trimesh(vertices=to_unit(un.vertices) / 1000.0, faces=un.faces, process=True)
um.fix_normals()
su = trimesh.Scene(); su.add_geometry(um, node_name='cover_uncut', geom_name='cover_uncut')
su.export(a.out.replace('.glb', '_uncut.glb'))
print('uncut cover', len(um.faces), 'tris', (um.bounds * 1000).round(2).tolist(), '->', a.out.replace('.glb', '_uncut.glb'))
print(json.dumps({k: (v['name'], v['tris'], v['M'], v['angle_deg'], [e['p'] for e in v['ends']]) for k, v in meta['types'].items()}, indent=1))
