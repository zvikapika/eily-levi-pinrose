"""Pinrose gallery V7 photoreal scene builder + renderer.
blender -b -P scene.py -- <shot> <width> <samples> <outfile> [lit=L|R|both]
"""
import bpy, sys, math, random, mathutils, os
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SHOT = argv[0] if argv else 'int1'
WIDTH = int(argv[1]) if len(argv) > 1 else 800
SAMPLES = int(argv[2]) if len(argv) > 2 else 32
OUT = argv[3] if len(argv) > 3 else f'/tmp/{SHOT}.png'
LIT = argv[4] if len(argv) > 4 else 'both'
GLB = '/Users/zvika/work/eily-levi-pinrose/sim/export/pinrose_V7.glb'
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=GLB)

# ---------- checks ----------
units = [o for o in sc.objects if o.type == 'EMPTY' and o.name.startswith('Pinrose_') and '_U' in o.name]
n_thick = sum(1 for o in sc.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'Channel_thick_17x30')
n_thin = sum(1 for o in sc.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'Channel_thin_17x17')
print(f'CHECK units={len(units)} thick={n_thick} thin={n_thin} ch3d={sum(1 for o in sc.objects if "3D" in o.name)}')

# ---------- artist rule: thin to >= THIN m centre-to-centre (3D distance, so corners/floor count too) ----------
THIN = float(os.environ.get('THIN', '0'))
if THIN > 0:
    def _cen(u):
        ws = [c.matrix_world @ Vector(v) for c in u.children_recursive if c.type == 'MESH' for v in c.bound_box]
        return sum(ws, Vector()) / len(ws) if ws else u.matrix_world.translation.copy()
    cand = [(u, _cen(u)) for u in units]
    rng = random.Random(int(os.environ.get('THINSEED', '3')))
    rng.shuffle(cand)
    cand.sort(key=lambda t: 0 if t[1].z < 0.15 else 1)   # floor units first, so a few always stay
    kept, dropped = [], []
    for u, c in cand:
        (kept if all((c - k).length >= THIN for _, k in kept) else dropped).append((u, c))
    for u, _ in dropped:
        for ch in list(u.children_recursive) + [u]:
            bpy.data.objects.remove(ch, do_unlink=True)
    units = [u for u, _ in kept]
    nL = sum(1 for _, c in kept if c.x < 8.53); nF = sum(1 for _, c in kept if c.z < 0.15)
    print(f'THIN {THIN} kept={len(kept)} (left={nL} right={len(kept)-nL} floor={nF}) dropped={len(dropped)}')
    md = min(((a - b).length for i, (_, a) in enumerate(kept) for _, b in kept[i + 1:]), default=0)
    print(f'THIN min_cc={md:.3f}')
    if os.environ.get('THINONLY'):
        print('THINLIST', sorted((round(c.x, 2), round(c.y, 2), round(c.z, 2)) for _, c in kept)); sys.exit(0)

# ---------- artist round 3: RANDOM layout - irregular distances (variable-radius Poisson on the V7 nodes, min 1.5 m),
# all 9 types, extra 0/90/180/270 spin about the wall normal so neighbours never share an orientation ----------
RAND = int(os.environ.get('RAND', '0'))
if RAND and not THIN:
    import re
    def _cen(u):
        ws = [c.matrix_world @ Vector(v) for c in u.children_recursive if c.type == 'MESH' for v in c.bound_box]
        return sum(ws, Vector()) / len(ws)
    info = []
    for u in units:
        mt = re.search(r'Pinrose_([-+]?\d+)_U\d+ \((\S+) .*rot (-?\d+)\)', u.name)
        info.append(dict(u=u, c=_cen(u), typ=mt.group(1), wall=mt.group(2), rot=int(mt.group(3))))
    FORCE = [s for s in os.environ.get('RANDFORCE', '').split(',') if s]
    def trial(seed):
        rng = random.Random(seed)
        cand = info[:]; rng.shuffle(cand)
        cand.sort(key=lambda d: 0 if any(d['u'].name.split(' ')[0].endswith('_' + f) for f in FORCE) else (1 if d['wall'] == 'FLOOR' and rng.random() < 0.5 else 2))
        # deliberate empty stretches: 2 gap centres per space (no units within GAPR)
        gaps = [rng.choice([d['c'] for d in info if d['c'].x < 8.53]), rng.choice([d['c'] for d in info if d['c'].x >= 8.53])]
        kept = []
        for d in cand:
            forced = any(d['u'].name.split(' ')[0].endswith('_' + f) for f in FORCE)
            if not forced and any((d['c'] - g).length < 1.6 for g in gaps): continue
            r = rng.choice([1.5, 1.6, 1.7, 2.2, 2.8, 3.5])   # variable radius -> mix of near-min pairs and big gaps
            d = dict(d, r=r)
            if all((d['c'] - k['c']).length >= max(1.5, min(r, k['r']) if not forced else 1.5) for k in kept):
                kept.append(d)
        return kept
    best = None
    for seed in range(RAND, RAND + 400):
        k = trial(seed)
        types = {d['typ'] for d in k}
        nL = sum(1 for d in k if d['c'].x < 8.53); nF = sum(1 for d in k if d['wall'] == 'FLOOR')
        zs = [d['c'].z for d in k if d['wall'] != 'FLOOR']
        ok = len(types) == 9 and 7 <= nL <= 11 and 7 <= len(k) - nL <= 12 and 2 <= nF <= 4 and min(zs) < 0.7 and max(zs) > 2.1
        if ok and (best is None or len(k) > len(best[1])): best = (seed, k)
        if ok and len(k) >= 18: break
    seed, kept = best
    ADD = int(os.environ.get('RANDADD', '0'))
    if ADD:
        # artist: double the count - keep these units, add ADD more from the remaining V7 nodes in random order,
        # with the largest min spacing that still fits ADD (and >=1 extra floor unit when available)
        rest = [d for d in info if d['u'] not in {k['u'] for k in kept}]
        ra = random.Random(seed + 7)
        for D in [x / 100 for x in range(150, 60, -5)]:
            best_x = None
            for t in range(int(os.environ.get("ADDTRIES", "60"))):
                cand = rest[:]; ra.shuffle(cand); cand.sort(key=lambda d: 0 if d['wall'] == 'FLOOR' and ra.random() < 0.6 else 1)
                ex = []
                for d in cand:
                    if len(ex) >= ADD: break
                    if all((d['c'] - k['c']).length >= D for k in kept + ex): ex.append(dict(d, r=D))
                if len(ex) >= ADD: best_x = ex; break
            if best_x: break
        print(f'RANDADD added={len(best_x)} at min {D:.2f}')
        kept = kept + best_x
    keptu = {d['u'] for d in kept}
    for d in info:
        if d['u'] not in keptu:
            for ch in list(d['u'].children_recursive) + [d['u']]: bpy.data.objects.remove(ch, do_unlink=True)
    # spins: greedy, each unit's final in-plane angle must differ >= 35 deg from every kept unit within 4 m on the same wall plane
    rngs = random.Random(seed + 1)
    def adiff(a, b): x = abs((a - b) % 360); return min(x, 360 - x)
    for d in kept:
        nb = [e for e in kept if 'fin' in e and e['wall'] == d['wall'] and (e['c'] - d['c']).length < 4.0]
        opts = [0, 90, 180, 270]; rngs.shuffle(opts)
        best_k = max(opts, key=lambda k: min([adiff(d['rot'] + k, e['fin']) for e in nb] or [999]))
        d['spin'] = best_k; d['fin'] = (d['rot'] + best_k) % 360
        if best_k:
            d['u'].matrix_world = d['u'].matrix_world @ mathutils.Matrix.Rotation(math.radians(best_k), 4, 'Y')
    units = [d['u'] for d in kept]
    dists = [(a['c'] - b['c']).length for i, a in enumerate(kept) for b in kept[i + 1:]]
    nn = [min((a['c'] - b['c']).length for b in kept if b is not a) for a in kept]
    nL = sum(1 for d in kept if d['c'].x < 8.53); nF = sum(1 for d in kept if d['wall'] == 'FLOOR')
    print(f'RAND seed={seed} kept={len(kept)} (left={nL} right={len(kept)-nL} floor={nF}) types={len({d["typ"] for d in kept})} '
          f'min_cc={min(dists):.2f} nn_range={min(nn):.2f}-{max(nn):.2f} spins={[d["spin"] for d in kept]}')
    for d in sorted(kept, key=lambda d: (d['wall'], d['c'].x, d['c'].y)):
        print('RANDU', d['wall'], d['typ'], tuple(round(x, 2) for x in d['c']), 'rot', d['rot'], '+', d['spin'], '=', d['fin'])
    if os.environ.get('THINONLY'): sys.exit(0)

# ---------- materials ----------
def P(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes['Principled BSDF']

def setp(name, col, rough=0.7, **kw):
    m, b = P(name)
    b.inputs['Base Color'].default_value = (*col, 1)
    b.inputs['Roughness'].default_value = rough
    for k, v in kw.items():
        b.inputs[k].default_value = v
    return m

def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)

wall = setp('Walls', srgb('f2f2f0'), 0.92)
setp('Walls_excluded', srgb('ecebe7'), 0.92)
setp('Channel_thick_17x30', srgb('f4f3ef'), 0.42, **{'Specular IOR Level': 0.45})
setp('Channel_thin_17x17', srgb('f4f3ef'), 0.42, **{'Specular IOR Level': 0.45})
setp('Pinrose_cover', srgb('f2f1ec'), 0.55)
setp('Pinrose_bracket', srgb('f2f1ec'), 0.55)
setp('Pinrose_ring', srgb('ebe8df'), 0.5)
setp('Skirting', srgb('4a4b4d'), 0.6)
setp('Sockets', srgb('e9e9e6'), 0.4)
setp('Socket_holes', srgb('2b2c2e'), 0.5)
setp('Partition_aluminium', srgb('a9acb0'), 0.35, Metallic=1.0)
setp('Partition_steel', srgb('2a2b2d'), 0.4, Metallic=0.8)
setp('Partition_motor', srgb('202020'), 0.5)
setp('Pier', srgb('ecebe7'), 0.92)
setp('Window_frame', srgb('5a5c5e'), 0.4, Metallic=0.6)
setp('CeilingGrid', srgb(os.environ.get('PIPECOL', 'f0efeb')), float(os.environ.get('PIPEROUGH', '0.35')))
# latex cup: cream, subsurface
m, b = P('Pinrose_funnel')
b.inputs['Base Color'].default_value = (*srgb('e9dcae'), 1)
b.inputs['Roughness'].default_value = 0.38
b.inputs['Subsurface Weight'].default_value = 0.6
b.inputs['Subsurface Radius'].default_value = (0.004, 0.0025, 0.0012)
b.inputs['Subsurface Scale'].default_value = 1.0
# window: grey roller blind
setp('Window', srgb('8d8f8f'), 0.9)
_wb = bpy.data.materials['Window'].node_tree.nodes['Principled BSDF']
_wb.inputs['Emission Color'].default_value = (0.86, 0.90, 0.95, 1); _wb.inputs['Emission Strength'].default_value = 0.9  # soft daylight through the blind, no bloom
# glass
m, b = P('Glass_vitrine'); b.inputs['Base Color'].default_value = (0.85, 0.9, 0.9, 1)
b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Roughness'].default_value = 0.03; b.inputs['IOR'].default_value = 1.5
m, b = P('Glass_doors'); b.inputs['Base Color'].default_value = (*srgb('3b3127'), 1); b.inputs['Metallic'].default_value = 0.7; b.inputs['Roughness'].default_value = 0.35

# partition panels: light brown wood-tone MDF with grain
m, b = P('Partition_cork')
nt = m.node_tree
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 40)
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 8
if os.environ.get('MDFPLAIN'):
    # plain fine painted-MDF grain: isotropic (no stretched streaks), very low contrast
    mp.inputs['Scale'].default_value = (1, 1, 1); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 3
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*srgb(os.environ.get('MDF0','bfa27f')), 1); cr.color_ramp.elements[1].color = (*srgb(os.environ.get('MDF1','d3bb98')), 1)
nt.links.new(tc.outputs['Object'], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs[0]); nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.55

# concrete floor
m, b = P('Floor')
nt = m.node_tree; N = nt.nodes; L = nt.links
tc = N.new('ShaderNodeTexCoord')
n1 = N.new('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 0.6; n1.inputs['Detail'].default_value = 10; n1.inputs['Roughness'].default_value = 0.6
n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 9; n2.inputs['Detail'].default_value = 12; n2.inputs['Roughness'].default_value = 0.7
vor = N.new('ShaderNodeTexVoronoi'); vor.feature = 'DISTANCE_TO_EDGE'; vor.inputs['Scale'].default_value = 0.35; vor.inputs['Randomness'].default_value = 1.0
n3 = N.new('ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 3.0; n3.inputs['Detail'].default_value = 4
for n in (n1, n2, n3): L.new(tc.outputs['Object'], n.inputs['Vector'])
# warp voronoi for cracks
mixv = N.new('ShaderNodeMix'); mixv.data_type = 'VECTOR'; mixv.inputs['Factor'].default_value = 0.08
L.new(tc.outputs['Object'], mixv.inputs[4]); L.new(n3.outputs['Color'], mixv.inputs[5]); L.new(mixv.outputs[1], vor.inputs['Vector'])
crack = N.new('ShaderNodeMapRange'); crack.inputs['From Min'].default_value = 0.0; crack.inputs['From Max'].default_value = 0.0035
crack.inputs['To Min'].default_value = 0.0; crack.inputs['To Max'].default_value = 1.0
L.new(vor.outputs['Distance'], crack.inputs['Value'])
ramp = N.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.3; ramp.color_ramp.elements[0].color = (*srgb('77787a'), 1)
ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (*srgb('a2a3a3'), 1)
L.new(n1.outputs['Fac'], ramp.inputs[0])
# fleck / fine variation
mix1 = N.new('ShaderNodeMix'); mix1.data_type = 'RGBA'; mix1.blend_type = 'OVERLAY'; mix1.inputs['Factor'].default_value = 0.35
L.new(ramp.outputs[0], mix1.inputs[6]); L.new(n2.outputs['Color'], mix1.inputs[7])
mix2 = N.new('ShaderNodeMix'); mix2.data_type = 'RGBA'; mix2.blend_type = 'MULTIPLY'; mix2.inputs[7].default_value = (*srgb('4e4c49'), 1)
inv = N.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0
L.new(crack.outputs[0], inv.inputs[1])
fm = N.new('ShaderNodeMath'); fm.operation = 'MULTIPLY'; fm.inputs[1].default_value = float(os.environ.get('FLOORCRACK', '0.22'))  # 0 = no voronoi crack lines (they read as mesh seams)
L.new(inv.outputs[0], fm.inputs[0]); L.new(fm.outputs[0], mix2.inputs['Factor'])
L.new(mix1.outputs[2], mix2.inputs[6]); L.new(mix2.outputs[2], b.inputs['Base Color'])
rr = N.new('ShaderNodeMapRange'); rr.inputs['To Min'].default_value = 0.42; rr.inputs['To Max'].default_value = 0.78
L.new(n2.outputs['Fac'], rr.inputs['Value']); L.new(rr.outputs[0], b.inputs['Roughness'])
bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.08
L.new(n2.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs[0], b.inputs['Normal'])

# ---------- added architecture ----------
def box(name, lo, hi, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + c) / 2 for a, c in zip(lo, hi)])
    o = bpy.context.object; o.name = name
    o.scale = [c - a for a, c in zip(lo, hi)]
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat if isinstance(mat, bpy.types.Material) else bpy.data.materials[mat])
    return o

def cyl(name, p0, p1, r, mat, verts=16):
    p0, p1 = Vector(p0), Vector(p1); d = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=d.length, location=(p0 + p1) / 2)
    o = bpy.context.object; o.name = name
    o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    o.data.materials.append(bpy.data.materials[mat] if isinstance(mat, str) else mat)
    bpy.ops.object.shade_smooth()
    return o

DARK = os.environ.get('DARK', '')   # the inner space (far from the glass doors) is dark, Pinroses glow
for o in list(sc.objects):
    if DARK and not os.environ.get('PARTGLB') and o.name.startswith(('Partition_1', 'Partition_2', 'Partition_3', 'Partition_4', 'Partition_5', 'Partition_mechanism')):
        o.hide_render = True
    if DARK == 'L' and (o.name.startswith('Window_WIN1') or (o.parent and o.parent.name.startswith('Window_WIN1'))):
        o.hide_render = True
PX = 8.53; PW = 1.04; PT = 0.05
def panel(y_hinge, ang_deg):
    # panel hinged at (PX, y_hinge), extending towards -y, rotated about z
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -PW / 2, 1.43))
    o = bpy.context.object; o.name = 'PartPanel'; o.scale = (PT, PW - 0.006, 2.86); bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(bpy.data.materials['Partition_cork'])
    for yy in (-0.012, -PW + 0.012):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, yy, 1.43)); e = bpy.context.object; e.scale = (PT + 0.004, 0.024, 2.80)
        bpy.ops.object.transform_apply(scale=True); e.data.materials.append(bpy.data.materials['Partition_aluminium']); e.parent = o
    o.rotation_euler = (0, 0, math.radians(ang_deg)); o.location = (PX, y_hinge, 0)
FOLD = int(os.environ.get('FOLD', '0'))
if DARK and os.environ.get('PARTGLB'):
  print('PARTGLB: V7 Partitions group used as exported')
elif DARK and FOLD:
  # artist: folding/sliding wall - panels move TOGETHER. FOLD = panels still closed in line from the north end;
  # the rest are pushed to the south (foyer) end and parked perpendicular to the track, stacked in a slight zig-zag
  # (as in media/space_photos/04.jpg) -> open gap between the closed run and the stack
  for i in range(FOLD):
    panel(-0.02 - i * PW, 0)
  yend = -0.02 - 5 * PW
  for j in range(5 - FOLD):
    ang = 90 + (6 if j % 2 else -6)
    yy = yend + 0.06 + j * 0.13
    # panel() hinges at one edge; place its middle on the track
    a = math.radians(ang)
    panel(yy, ang)
    o = [x for x in sc.objects if x.name.startswith('PartPanel')][-1]
    o.location = (PX - (PW / 2) * math.sin(a) * 1.0, yy + (PW / 2) * math.cos(a) * 0 , 0)
    o.location.x = PX - (PW / 2) * math.sin(a); o.location.y = yy + (PW / 2) * math.cos(a)
  print('FOLD closed', FOLD, 'stacked', 5 - FOLD, 'gap y', round(-0.02 - FOLD * PW, 2), '->', round(yend + 0.06 + (4 - FOLD) * 0.13 + 0.03, 2))
elif DARK:
  for i in range(4):
    panel(-0.02 - i * PW, 0)
  panel(-0.02 - 4 * PW, float(os.environ.get('PANG', '38')))   # last panel swung open -> gap to the foyer side
ceilmat = setp('Ceiling', srgb('f1f0ec'), 0.9)
exterior = SHOT.startswith('ext')
if not exterior:
    box('Ceiling', (-0.3, -9.1, 2.86), (18.7, 0.3, 2.9), ceilmat)
    box('Ceiling_foyer', (6.2, -11.1, 2.34), (18.7, -9.05, 2.38), ceilmat)

# ceiling grid -> white round pipes on drop rods (keep the exported bars, hide under pipe)
pipe_r = 0.022
grid = [o for o in sc.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name == 'CeilingGrid']
gridsegs = []
for o in grid:
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(v[i] for v in ws) for i in range(3)]); hi = Vector([max(v[i] for v in ws) for i in range(3)])
    o.hide_render = True
    z = 2.716
    if hi.x - lo.x > hi.y - lo.y:
        y = (lo.y + hi.y) / 2; a, bb = Vector((lo.x, y, z)), Vector((hi.x, y, z))
    else:
        x = (lo.x + hi.x) / 2; a, bb = Vector((x, lo.y, z)), Vector((x, hi.y, z))
    gridsegs.append((a, bb))
    cyl('Pipe', a, bb, pipe_r, 'CeilingGrid')
    n = max(2, int((bb - a).length / 1.2) + 1)
    for i in range(n + 1):
        p = a.lerp(bb, i / n)
        cyl('Rod', p, p + Vector((0, 0, 0.15)), 0.004, 'CeilingGrid', 8)

# ---------- lighting ----------
track_mat = setp('Track', srgb('1d1d1e'), 0.45)
spot_body = setp('SpotBody', srgb('1a1a1b'), 0.35, Metallic=0.6)

def kelvin(k):
    # simple approximation (tanner helland) -> linear
    t = k / 100
    r = 255 if t <= 66 else 329.7 * ((t - 60) ** -0.1332)
    g = 99.47 * math.log(t) - 161.1 if t <= 66 else 288.1 * ((t - 60) ** -0.0755)
    bl = 255 if t >= 66 else (0 if t <= 19 else 138.5 * math.log(t - 10) - 305.0)
    c = [max(0, min(255, v)) / 255 for v in (r, g, bl)]
    return tuple(x ** 2.2 for x in c)

WARM = kelvin(4000)
spaces = {
    'L': dict(x0=0.0, x1=8.2, y0=-8.35, y1=0.0),
    'R': dict(x0=8.86, x1=18.4, y0=-8.35, y1=0.0),
}
def lit(space):
    if os.environ.get('LITOFF'): return False
    return LIT == 'both' or LIT == space

def spot(name, pos, target, power, space, size=40):
    ld = bpy.data.lights.new(name, 'SPOT'); ld.energy = power if lit(space) else 0.0
    ld.spot_size = math.radians(size); ld.spot_blend = 0.75; ld.color = WARM; ld.shadow_soft_size = 0.03
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.location = pos
    if os.environ.get('LEVEL') and not fstop:
        # architectural framing: level camera (plumb verticals), the original pitch becomes a lens shift
        dv = Vector(target) - Vector(pos); hd = dv.xy.length
        cd.shift_y = (dv.z / hd) * lens / 36.0
        target = (target[0], target[1], pos[2])
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    # fixture body
    d = (Vector(target) - Vector(pos)).normalized()
    cyl('SpotHead', Vector(pos) - d * 0.02, Vector(pos) - d * 0.13, 0.035, spot_body, 20)
    return o

# black tracks parallel to the perimeter pipes, spots aimed at walls
for a, bb in (gridsegs if os.environ.get('SPOTS') == '1' else []):
    mid = (a + bb) / 2
    sp = 'L' if mid.x < 8.5 else 'R'
    S = spaces[sp]
    horiz = abs(bb.x - a.x) > abs(bb.y - a.y)
    # which wall is nearest / does this pipe face a wall
    if horiz:
        dn = mid.y - S['y0']; up = S['y1'] - mid.y
        if min(dn, up) > 1.6: continue
        wy = S['y1'] if up < dn else S['y0']
        off = 0.10 if wy > mid.y else -0.10
        ta, tb = a + Vector((0, off, 0)), bb + Vector((0, off, 0))
        box('Track', (min(ta.x, tb.x), ta.y - 0.017, 2.665), (max(ta.x, tb.x), ta.y + 0.017, 2.70), track_mat)
        L_ = abs(tb.x - ta.x); n = max(2, int(L_ / 1.35))
        for i in range(n):
            p = ta.lerp(tb, (i + 0.5) / n); p.z = 2.64
            spot('Spot', p, (p.x + random.uniform(-0.2, 0.2), wy, 1.35), 70, sp)
    else:
        dl = mid.x - S['x0']; dr = S['x1'] - mid.x
        if min(dl, dr) > 1.6: continue
        wx = S['x0'] if dl < dr else S['x1']
        off = -0.10 if wx < mid.x else 0.10
        ta, tb = a + Vector((off, 0, 0)), bb + Vector((off, 0, 0))
        box('Track', (ta.x - 0.017, min(ta.y, tb.y), 2.665), (ta.x + 0.017, max(ta.y, tb.y), 2.70), track_mat)
        L_ = abs(tb.y - ta.y); n = max(2, int(L_ / 1.35))
        for i in range(n):
            p = ta.lerp(tb, (i + 0.5) / n); p.z = 2.64
            spot('Spot', p, (wx, p.y + random.uniform(-0.2, 0.2), 1.35), 70, sp)

# recessed square LED panels (ceiling) as area lights + emissive panels
panel_mat = bpy.data.materials.new('LEDPanel'); panel_mat.use_nodes = True
pb = panel_mat.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value = (1, 1, 1, 1)
pb.inputs['Emission Color'].default_value = (*kelvin(int(os.environ.get('PANELK', '4300'))), 1); pb.inputs['Emission Strength'].default_value = 6.0
panel_off = bpy.data.materials.new('LEDPanelOff'); panel_off.use_nodes = True
panel_off.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.8, 0.8, 0.8, 1)
for sp, S in spaces.items():
    xs = [S['x0'] + (S['x1'] - S['x0']) * f for f in (0.3, 0.7)]
    ys = [S['y0'] + (S['y1'] - S['y0']) * f for f in (0.25, 0.75)]
    for x in xs:
        for y in ys:
            if not exterior:
                box('LED', (x - 0.3, y - 0.3, 2.855), (x + 0.3, y + 0.3, 2.86), panel_mat if lit(sp) else panel_off)
            ld = bpy.data.lights.new('Panel', 'AREA'); ld.shape = 'SQUARE'; ld.size = 0.6
            ld.energy = ((140 * (1.9 if DARK else 1.0)) if not exterior else (260 * (0.55 if DARK else 1.0))) if lit(sp) else 0.0; ld.color = kelvin(3700 if (exterior and DARK) else int(os.environ.get('PANELK', '4300')))
            o = bpy.data.objects.new('Panel', ld); sc.collection.objects.link(o); o.location = (x, y, float(os.environ.get('EXTPANELZ', '2.85')) if exterior else 2.85)
            if os.environ.get('PANELNOGLOSS'): o.visible_glossy = False   # no specular glint on the ceiling pipes
            if exterior and os.environ.get('PIPEUNLINK'):
                # the cutaway shows the pipe tops 11 cm under the panels -> hot streak; exclude pipes from panel lights
                pc = bpy.data.collections.get('PipesRx')
                if pc is None:
                    pc = bpy.data.collections.new('PipesRx')
                    for po in sc.objects:
                        if po.type == 'MESH' and po.name.startswith(('Pipe', 'Rod')): pc.objects.link(po)
                o.light_linking.receiver_collection = pc
                for it in pc.collection_objects: it.light_linking.link_state = 'EXCLUDE'
    if DARK and lit(sp) and not exterior:
        # big soft bounce fill so the lit walls read evenly (no scallops)
        ld = bpy.data.lights.new('Fill', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = S['x1'] - S['x0'] - 0.6; ld.size_y = 7.6
        ld.energy = float(os.environ.get('FILLW', '900')); ld.color = kelvin(int(os.environ.get('PANELK', '4300')))
        o = bpy.data.objects.new('Fill', ld); sc.collection.objects.link(o); o.location = ((S['x0'] + S['x1']) / 2, -4.2, 2.84)
        o.visible_camera = False; o.visible_glossy = False
    if not lit(sp) and not DARK:
        # faint residual glow so the dark space is not pure black
        ld = bpy.data.lights.new('Glow', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = S['x1'] - S['x0'] - 1; ld.size_y = 6
        ld.energy = 25 if not exterior else 2.5; ld.color = kelvin(5500)
        o = bpy.data.objects.new('Glow', ld); sc.collection.objects.link(o)
        o.location = ((S['x0'] + S['x1']) / 2, -4.2, 2.8)

# warm slice of light through the open partition panel (lit side -> dark floor)
if DARK and float(os.environ.get('GAPW', '0')) > 0:
    ld = bpy.data.lights.new('GapSpill', 'SPOT'); ld.energy = float(os.environ['GAPW']); ld.color = kelvin(3700)
    ld.spot_size = math.radians(float(os.environ.get('GAPANG', '50'))); ld.spot_blend = 0.3; ld.shadow_soft_size = 0.05
    o = bpy.data.objects.new('GapSpill', ld); sc.collection.objects.link(o)
    o.location = (10.2, -4.75, 2.3)
    o.rotation_euler = (Vector((6.0, -4.75, 0.0)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = False; o.visible_glossy = False
# daylight through the window (west wall) - subtle, blind half down
ld = bpy.data.lights.new('Window', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = 0.85; ld.size_y = 1.0; ld.energy = 0.0 if DARK == 'L' else (35 if lit('L') else 6)
ld.color = kelvin(6500)
o = bpy.data.objects.new('WindowLight', ld); sc.collection.objects.link(o); o.location = (0.03, -4.345, 2.0)
o.rotation_euler = (0, math.radians(-90), 0)  # shine into the room (+X)
try: o.visible_camera = False; o.visible_glossy = False
except Exception as e: print('vis n/a', e)

# ---------- Pinrose small lights in the dark space ----------
if DARK:
    S = spaces[DARK]
    gm = bpy.data.materials['Pinrose_funnel'].copy(); gm.name = 'Pinrose_funnel_glow'
    gb = gm.node_tree.nodes['Principled BSDF']
    gb.inputs['Emission Color'].default_value = (*kelvin(2600), 1); gb.inputs['Emission Strength'].default_value = float(os.environ.get('CUPEM', '3.0'))
    nglow = 0
    for u in units:
        ms = [c for c in u.children_recursive if c.type == 'MESH']
        ws = [c.matrix_world @ Vector(v) for c in ms for v in c.bound_box]
        if not ws: continue
        cen = sum(ws, Vector()) / len(ws)
        if not (S['x0'] - 0.3 < cen.x < S['x1'] + 0.1): continue
        fun = [c for c in ms if c.data.materials and c.data.materials[0].name == 'Pinrose_funnel']
        for c in fun:
            c.material_slots[0].link = 'OBJECT'; c.material_slots[0].material = gm
        fw = [c.matrix_world @ Vector(v) for c in fun for v in c.bound_box] or ws
        fc = sum(fw, Vector()) / len(fw)
        # push the light slightly out of the wall (away from the unit centre towards the room)
        rc = Vector(((S['x0'] + S['x1']) / 2, -4.2, fc.z)); d = (rc - fc); d.z = 0; d.normalize()
        ld = bpy.data.lights.new('PinLED', 'POINT'); ld.energy = float(os.environ.get('PINW', '0.6')); ld.color = kelvin(2600); ld.shadow_soft_size = 0.01
        LR = float(os.environ.get('LEDR', '0'))
        if LR > 0:
            # short-range LED: window the falloff so each glow pools locally (no summed 1/r^2 fill across the room)
            ld.use_nodes = True; lt = ld.node_tree; em = lt.nodes['Emission']
            lp = lt.nodes.new('ShaderNodeLightPath')
            dv = lt.nodes.new('ShaderNodeMath'); dv.operation = 'DIVIDE'; dv.inputs[1].default_value = LR
            pw = lt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0
            sb = lt.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; sb.inputs[0].default_value = 1.0; sb.use_clamp = True
            sq = lt.nodes.new('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 2.0
            lt.links.new(lp.outputs['Ray Length'], dv.inputs[0]); lt.links.new(dv.outputs[0], pw.inputs[0])
            lt.links.new(pw.outputs[0], sb.inputs[1]); lt.links.new(sb.outputs[0], sq.inputs[0]); lt.links.new(sq.outputs[0], em.inputs['Strength'])
        o = bpy.data.objects.new('PinLED', ld); sc.collection.objects.link(o); o.location = fc + d * 0.04
        nglow += 1
    print('GLOWS', nglow)
    DF = float(os.environ.get('DARKFILL', '0'))
    if DF > 0:
        # artist round 2: very low cool skylight-like ambient so the grid is faintly visible across the dark walls
        ld = bpy.data.lights.new('DarkFill', 'AREA'); ld.shape = 'RECTANGLE'; ld.size = S['x1'] - S['x0'] - 0.4; ld.size_y = 7.8
        ld.energy = DF; ld.color = kelvin(int(os.environ.get('DARKFILLK', '7000')))
        o = bpy.data.objects.new('DarkFill', ld); sc.collection.objects.link(o); o.location = ((S['x0'] + S['x1']) / 2, -4.2, 2.80)
        o.visible_camera = False; o.visible_glossy = False

# ---------- people (procedural, skin-modifier figures) ----------
def mat_col(name, hexc, rough=0.8, sheen=0.0, sss=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*srgb(hexc), 1)
    b.inputs['Roughness'].default_value = rough
    if sheen: b.inputs['Sheen Weight'].default_value = sheen
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Scale'].default_value = 0.01
    return m

def skin_obj(name, verts, edges, radii, mat, subd=2):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, edges, []); me.update()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    sk = o.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True
    for i, r in enumerate(radii):
        me.skin_vertices[0].data[i].radius = r
    me.skin_vertices[0].data[0].use_root = True
    s = o.modifiers.new('subd', 'SUBSURF'); s.levels = subd; s.render_levels = subd
    o.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o

NOFIG = os.environ.get('NOFIG') == '1'
def person(height, female, loc, yaw_deg, pose='stand', cols=None):
    if NOFIG: return []
    k = height / 1.75
    # joint positions in local space (y forward, x right), metres for 1.75 m person
    st = 0.0 if pose == 'stand' else 1.0
    J = {
        'pelvis': (0, 0, 0.98), 'waist': (0, 0.0, 1.10), 'chest': (0, 0.01, 1.32), 'neck': (0, 0.0, 1.50),
        'head': (0, 0.02, 1.63), 'crown': (0, 0.01, 1.74),
        'lhip': (-0.09, 0, 0.94), 'rhip': (0.09, 0, 0.94),
        'lknee': (-0.10, 0.02 + 0.12 * st, 0.52), 'rknee': (0.10, -0.03 - 0.06 * st, 0.51),
        'lankle': (-0.11, -0.02 + 0.18 * st, 0.08), 'rankle': (0.11, -0.04 - 0.22 * st, 0.09 + 0.03 * st),
        'ltoe': (-0.12, 0.13 + 0.18 * st, 0.03), 'rtoe': (0.12, 0.10 - 0.22 * st, 0.03 + 0.03 * st),
        'lsho': (-0.19, 0, 1.44), 'rsho': (0.19, 0, 1.44),
        'lelb': (-0.23, -0.03 - 0.06 * st, 1.15), 'relb': (0.23, 0.02 + 0.08 * st, 1.16),
        'lwri': (-0.25, 0.02 - 0.08 * st, 0.90), 'rwri': (0.24, 0.07 + 0.10 * st, 0.91),
        'lhand': (-0.255, 0.03 - 0.08 * st, 0.82), 'rhand': (0.245, 0.09 + 0.10 * st, 0.83),
    }
    if pose == 'look':  # hands behind back / one hand to chin variant
        J.update({'lelb': (-0.22, -0.10, 1.17), 'relb': (0.22, -0.10, 1.17), 'lwri': (-0.08, -0.15, 1.02), 'rwri': (0.08, -0.15, 1.02),
                  'lhand': (-0.02, -0.15, 0.99), 'rhand': (0.02, -0.15, 0.99)})
    if female:
        J['lsho'] = (-0.17, 0, 1.43); J['rsho'] = (0.17, 0, 1.43)
        J['lhip'] = (-0.10, 0, 0.94); J['rhip'] = (0.10, 0, 0.94)
    yaw = math.radians(yaw_deg)
    R = mathutils.Matrix.Rotation(yaw, 3, 'Z')
    def w(n):
        v = Vector(J[n]) * k
        return tuple(R @ v + Vector(loc))
    c = cols
    objs = []
    # torso (top)
    tn = ['pelvis', 'waist', 'chest', 'neck', 'lsho', 'lelb', 'lwri', 'rsho', 'relb', 'rwri']
    tr = [(0.15, 0.11), (0.135, 0.095), (0.17, 0.11), (0.06, 0.06), (0.06, 0.06), (0.045, 0.045), (0.035, 0.035), (0.06, 0.06), (0.045, 0.045), (0.035, 0.035)]
    if female:
        tr[0] = (0.165, 0.12); tr[1] = (0.12, 0.09); tr[2] = (0.15, 0.115)
    te = [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5), (5, 6), (2, 7), (7, 8), (8, 9)]
    objs.append(skin_obj('top', [w(n) for n in tn], te, [(a * k, b * k) for a, b in tr], c['top']))
    # legs
    ln = ['pelvis', 'lhip', 'lknee', 'lankle', 'rhip', 'rknee', 'rankle']
    lr = [(0.14, 0.10), (0.085, 0.085), (0.06, 0.06), (0.045, 0.045), (0.085, 0.085), (0.06, 0.06), (0.045, 0.045)]
    le = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 6)]
    objs.append(skin_obj('legs', [w(n) for n in ln], le, [(a * k, b * k) for a, b in lr], c['legs']))
    # shoes
    for s in 'lr':
        objs.append(skin_obj('shoe', [w(s + 'ankle'), w(s + 'toe')], [(0, 1)], [(0.045 * k, 0.04 * k), (0.042 * k, 0.03 * k)], c['shoes'], 1))
    # skin: neck/head/hands
    objs.append(skin_obj('head', [w('neck'), w('head'), w('crown')], [(0, 1), (1, 2)], [(0.05 * k, 0.05 * k), (0.085 * k, 0.095 * k), (0.07 * k, 0.07 * k)], c['skin']))
    for s in 'lr':
        objs.append(skin_obj('hand', [w(s + 'wri'), w(s + 'hand')], [(0, 1)], [(0.03 * k, 0.025 * k), (0.035 * k, 0.018 * k)], c['skin'], 1))
    # hair
    if female:
        hv = [tuple(Vector(w('crown')) + Vector((0, 0, 0.008)) * k), tuple(Vector(w('head')) + R @ Vector((0, -0.025, 0)) * k), tuple(Vector(w('head')) + R @ Vector((0, -0.07, -0.17)) * k)]
        objs.append(skin_obj('hair', hv, [(0, 1), (1, 2)], [(0.09 * k, 0.09 * k), (0.102 * k, 0.104 * k), (0.085 * k, 0.045 * k)], c['hair']))
    else:
        hv = [w('crown'), tuple(Vector(w('head')) + R @ Vector((0, -0.02, 0.03)) * k)]
        hv = [tuple(Vector(w('crown')) + R @ Vector((0, -0.01, 0.005)) * k), tuple(Vector(w('head')) + R @ Vector((0, -0.03, 0.02)) * k)]
        objs.append(skin_obj('hair', hv, [(0, 1)], [(0.088 * k, 0.088 * k), (0.096 * k, 0.10 * k)], c['hair']))
    if female and c.get('skirt'):
        p0 = Vector(w('waist')); p1 = Vector(w('pelvis')) - Vector((0, 0, 0.45 * k))
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.26 * k, radius2=0.14 * k, depth=(p0 - p1).length, location=(p0 + p1) / 2)
        o = bpy.context.object; o.data.materials.append(c['skirt']); bpy.ops.object.shade_smooth(); objs.append(o)
    return objs

WOMAN_C = dict(top=mat_col('w_top', 'e4ddd0', 0.85, 0.4), legs=mat_col('w_legs', '6b4a3a', 0.85, 0.4),
               shoes=mat_col('w_shoes', '2a2421', 0.45), skin=mat_col('skin_w', 'c99a7d', 0.5, sss=0.3), hair=mat_col('hair_w', '3a2a20', 0.55, 0.6))
MAN_C = dict(top=mat_col('m_top', '3e4a5a', 0.85, 0.4), legs=mat_col('m_legs', '5c574e', 0.8), shoes=mat_col('m_shoes', 'dddad3', 0.6),
             skin=mat_col('skin_m', 'b58468', 0.5, sss=0.3), hair=mat_col('hair_m', '2b2522', 0.6, 0.5))

# ---------- cameras ----------
def camera(pos, target, lens, fstop=None, focus=None):
    cd = bpy.data.cameras.new('Cam'); cd.lens = lens; cd.sensor_width = 36
    o = bpy.data.objects.new('Cam', cd); sc.collection.objects.link(o)
    o.location = pos
    if os.environ.get('LEVEL') and (not fstop or os.environ.get('LEVELDOF')):
        # architectural framing: level camera (plumb verticals), the original pitch becomes a lens shift
        dv = Vector(target) - Vector(pos); hd = dv.xy.length
        cd.shift_y = (dv.z / hd) * lens / 36.0
        target = (target[0], target[1], pos[2])
    o.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus if focus else (Vector(target) - Vector(pos)).length
    sc.camera = o
    return o

def unit_centres():
    out = []
    for u in units:
        cov = [c for c in u.children if c.type == 'MESH']
        if not cov: continue
        ws = []
        for c in cov:
            ws += [c.matrix_world @ Vector(v) for v in c.bound_box]
        out.append((u.name, sum(ws, Vector()) / len(ws)))
    return out

UC = unit_centres()
aspect = 3 / 2
if SHOT == 'ext':
    camera((4.0, -19.5, 15.0), (9.2, -3.9, 0.0), 30)
    aspect = 16 / 10
    person(1.65, True, (4.2, -2.4, 0), 120, 'look', WOMAN_C)
    person(1.80, False, (13.6, -3.6, 0), 30, 'walk', MAN_C)
elif SHOT == 'int1':  # long wall perspective (right space, north wall)
    camera(tuple(float(x) for x in os.environ.get('CAMPOS', '10.2,-6.9,1.6').split(',')), tuple(float(x) for x in os.environ.get('CAMTGT', '16.6,-0.6,1.25').split(',')), float(os.environ.get('LENS', '24')))
    person(1.65, True, (15.2, -1.3, 0), 15, 'look', WOMAN_C)
    person(1.80, False, (12.2, -3.1, 0), -40, 'walk', MAN_C)
elif SHOT == 'int2':  # corner where the wall grid meets the ceiling grid (left space SW corner)
    camera((6.4, -1.6, 1.6), (0.4, -7.6, 2.05), 24)
    person(1.80, False, (2.1, -6.3, 0), 215, 'look', MAN_C)
    person(1.65, True, (3.9, -4.6, 0), 190, 'walk', WOMAN_C)
elif SHOT == 'int3':  # close-up of a few Pinroses
    # densest eye-level cluster
    best = None
    for n, c in UC:
        if not (1.15 < c.z < 1.95): continue
        k = sum(1 for _, d in UC if (d - c).length < 1.1)
        if best is None or k > best[0]: best = (k, n, c)
    k, n, c = best
    print('CLOSEUP', n, c, k)
    # wall normal: nearest wall plane
    walls = {'W': (c.x, Vector((1, 0, 0))), 'E': (18.4 - c.x, Vector((-1, 0, 0))), 'N': (-c.y, Vector((0, -1, 0))), 'S': (c.y + 8.35, Vector((0, 1, 0)))}
    nrm = min(walls.values(), key=lambda t: t[0])[1]
    side = Vector((-nrm.y, nrm.x, 0))
    pos = c + nrm * 0.95 + side * 0.55 + Vector((0, 0, -0.08))
    camera(tuple(pos), tuple(c - side * 0.25), 35, fstop=2.8, focus=(c - pos).length)
elif SHOT == 'dark1':  # dramatic: inner (dark) space, N-west wall, low raking view, glowing Pinroses
    camera(tuple(float(x) for x in os.environ.get('CAMPOS', '2.1,-2.5,0.95').split(',')), tuple(float(x) for x in os.environ.get('CAMTGT', '5.4,0,1.45').split(',')), float(os.environ.get('LENS', '22')))
elif SHOT == 'dark2':  # dark space S-west wall, partition gap glow on the left
    camera(tuple(float(x) for x in os.environ.get('CAMPOS', '6.6,-4.6,1.1').split(',')), tuple(float(x) for x in os.environ.get('CAMTGT', '2.6,-8.3,1.4').split(',')), float(os.environ.get('LENS', '24')))
elif SHOT == 'lit2':  # lit side, looking along the partition, open panel shows the dark space beyond
    camera(tuple(float(x) for x in os.environ.get('CAMPOS', '11.2,-0.9,1.3').split(',')), tuple(float(x) for x in os.environ.get('CAMTGT', '8.4,-5.6,1.15').split(',')), float(os.environ.get('LENS', '24')))
elif SHOT == 'lit3':  # close lit frame: 3-4 wall units, 40-50 mm, level camera + shift, slight DOF
    # walls of the lit (right) space: N (y=0), E (x=18.4), S (y=-8.35); pick the wall cluster with most units
    wallsdef = {'N': (lambda c: -c.y, Vector((0, -1, 0)), lambda c: c.x),
                'E': (lambda c: 18.4 - c.x, Vector((-1, 0, 0)), lambda c: c.y),
                'S': (lambda c: c.y + 8.35, Vector((0, 1, 0)), lambda c: c.x)}
    cands = []
    for wn, (dist, nrm, along) in wallsdef.items():
        on = [(n, c) for n, c in UC if c.x > 8.9 and dist(c) < 0.15 and float(os.environ.get('CLZMIN', '0.3')) < c.z < 2.5]
        for n0, c0 in on:
            grp = [(n, c) for n, c in on if abs(along(c) - along(c0)) < float(os.environ.get('CLW', '0.9'))]
            hs = sorted(c.z for _, c in grp)
            cands.append((len(grp), hs[-1] - hs[0] if len(hs) > 1 else 0, wn, n0, grp))
    cands.sort(key=lambda t: (-t[0], -t[1]))
    for cc in cands[:8]: print('LIT3CAND', cc[2], cc[3], cc[0], 'hspread=%.2f' % cc[1], [(round(c.x, 2), round(c.y, 2), round(c.z, 2)) for _, c in cc[4]])
    pick = cands[int(os.environ.get('CLPICK', '0'))]
    k, hsp, wn, n0, grp = pick
    dist, nrm, along = wallsdef[wn]
    cen = sum((c for _, c in grp), Vector()) / len(grp)
    side = Vector((-nrm.y, nrm.x, 0))
    D = float(os.environ.get('CLD', '2.5')); off = float(os.environ.get('CLOFF', '0.9'))
    pos = Vector((cen.x, cen.y, 1.6)) + nrm * D + side * off
    tgt = Vector((cen.x, cen.y, cen.z))
    near = min((c for _, c in grp), key=lambda c: (c - pos).length)
    print('LIT3', wn, n0, 'units', k, 'cam', tuple(round(v, 2) for v in pos), 'focus', round((near - pos).length, 2))
    camera(tuple(pos), tuple(tgt), float(os.environ.get('LENS', '45')), fstop=float(os.environ.get('FSTOP', '4.0')), focus=(near - pos).length)
elif SHOT == 'int4':  # floor spill lines
    camera((15.6, -6.0, 1.6), (18.0, -1.5, 0.3), 26)
elif SHOT == 'int5':  # view across into the second space through the partition
    camera((3.2, -6.4, 1.6), (12.5, -1.8, 1.35), 28)
    person(1.65, True, (10.8, -2.4, 0), 70, 'look', WOMAN_C)
    person(1.80, False, (6.6, -2.3, 0), -70, 'walk', MAN_C)

# ---------- funnel tubes (artist: the soft tan latex "Penrose drain" hanging out of each cup; not in the GLB) ----------
if os.environ.get('FIGS'):   # explicit figures "h,f,x,y,yaw,pose;..." (used as SDXL guides; ignores NOFIG)
    NOFIG = False
    for spec in os.environ['FIGS'].split(';'):
        h, f, x, y, yw, ps = spec.split(',')
        person(float(h), f == '1', (float(x), float(y), 0), float(yw), ps, WOMAN_C if f == '1' else MAN_C)
        print('FIG', spec)
if os.environ.get('TUBES', '0') not in ('', '0'):
    tm = bpy.data.materials.new('Funnel_tube'); tm.use_nodes = True; tb = tm.node_tree.nodes['Principled BSDF']
    tb.inputs['Base Color'].default_value = (*srgb(os.environ.get('TUBECOL', 'd6bf92')), 1); tb.inputs['Roughness'].default_value = 0.42
    tb.inputs['Subsurface Weight'].default_value = 0.5; tb.inputs['Subsurface Radius'].default_value = (0.006, 0.004, 0.002)
    tb.inputs['Sheen Weight'].default_value = 0.15
    trng = random.Random(11); ntube = 0
    for u in units:
        M = u.matrix_world
        p0 = M @ Vector((0, -0.068, 0)); n = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        L = trng.uniform(0.10, 0.25); r = trng.uniform(0.010, 0.017)
        side = n.cross(Vector((0, 0, 1)));
        side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
        sw = trng.uniform(-0.5, 0.5)
        if n.z > 0.7:   # floor unit: short rise, then the tube flops over and lies along the floor
            d = Vector((math.cos(a := trng.uniform(0, 6.283)), math.sin(a), 0))
            pts = [p0, p0 + n * 0.03, p0 + n * 0.035 + d * 0.05, Vector((*(p0 + d * (0.05 + L * 0.5)).xy, r + 0.002)), Vector((*(p0 + d * (0.05 + L) + side * sw * 0.05).xy, r + 0.002))]
        else:           # wall unit: comes out along the normal, then droops under gravity, slight sideways twist
            g = Vector((0, 0, -1))
            pts = [p0, p0 + n * 0.035, p0 + n * 0.065 + g * 0.03 + side * sw * 0.02,
                   p0 + n * 0.075 + g * (0.03 + L * 0.5) + side * sw * 0.045, p0 + n * 0.07 + g * (0.03 + L) + side * sw * 0.06]
            pts = [Vector((p.x, p.y, max(p.z, r + 0.005))) for p in pts]
        cu = bpy.data.curves.new('FunnelTube', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
        cu.use_fill_caps = False; cu.resolution_u = 10
        sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
        tap = [1.0, 0.97, 0.9, 0.8, 0.72]
        for i, p in enumerate(pts): sp.points[i].co = (*p, 1); sp.points[i].radius = tap[i]
        sp.use_endpoint_u = True; sp.order_u = 3
        # taper: full at the cup, slightly narrower and flattened toward the end (soft latex)
        ob = bpy.data.objects.new('FunnelTube', cu); sc.collection.objects.link(ob)
        if DARK and p0.x < 8.53:   # dark space: LED inside the cup shines through the translucent latex, fading along the tube
            if 'Funnel_tube_glow' not in bpy.data.materials:
                gmt = tm.copy(); gmt.name = 'Funnel_tube_glow'; gnt = gmt.node_tree; gbb = gnt.nodes['Principled BSDF']
                gbb.inputs['Emission Color'].default_value = (*kelvin(2600), 1)
                sg = gnt.nodes.new('ShaderNodeSeparateXYZ'); tcx = gnt.nodes.new('ShaderNodeTexCoord')
                mr = gnt.nodes.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.0; mr.inputs['From Max'].default_value = 1.0
                mr.inputs['To Min'].default_value = float(os.environ.get('TUBEEM', '1.5')); mr.inputs['To Max'].default_value = 0.05
                gnt.links.new(tcx.outputs['Generated'], sg.inputs[0]); gnt.links.new(sg.outputs['X'], mr.inputs['Value'])
                gnt.links.new(mr.outputs['Result'], gbb.inputs['Emission Strength'])
            cu.materials.append(bpy.data.materials['Funnel_tube_glow'])
        else:
            cu.materials.append(tm)
        sol = ob.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.0015
        ntube += 1
    print('TUBES', ntube)

# ---------- world & render ----------
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.55, 0.56, 0.58, 1) if exterior else ((0.0, 0.0, 0.0, 1) if DARK else (0.25, 0.25, 0.25, 1))
bg.inputs['Strength'].default_value = 1.0
if exterior:
    bg.inputs['Strength'].default_value = float(os.environ.get('EXTBG', '0.08'))
    for o in sc.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].name in ('Glass_vitrine',): o.hide_render = True
    box('Ground', (-40, -40, -0.06), (60, 40, -0.02), setp('Ground', srgb('8a8986'), 0.9))
    # wall tops cap material: section cut look
    for o in sc.objects:
        if o.type == 'MESH' and o.data.materials and o.data.materials[0].name in ('Walls', 'Walls_excluded'):
            pass

sc.render.engine = 'CYCLES'
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = (d.type != "CPU")
sc.cycles.device = 'GPU'
print('DEVICE', sc.cycles.device, [d.name for d in prefs.devices if d.use])
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 8; sc.cycles.diffuse_bounces = int(os.environ.get('DIFFB', '5')); sc.cycles.glossy_bounces = 4; sc.cycles.transmission_bounces = 8
sc.cycles.sample_clamp_indirect = 8.0
sc.cycles.use_light_tree = True
sc.render.resolution_x = WIDTH; sc.render.resolution_y = int(WIDTH / aspect); sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = os.environ.get('LOOK', 'AgX - Base Contrast')
sc.view_settings.exposure = float(argv[5]) if len(argv) > 5 else (0.0 if not exterior else 0.3)
try:
    sc.view_settings.use_white_balance = True; sc.view_settings.white_balance_temperature = float(os.environ.get('WBT', '4600')); sc.view_settings.white_balance_tint = float(os.environ.get('WBTINT', '10'))
except Exception as e: print('WB n/a', e)
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'
sc.render.filepath = OUT
if '--save' in argv:
    bpy.ops.wm.save_as_mainfile(filepath=OUT.rsplit('.', 1)[0] + '.blend')
bpy.ops.render.render(write_still=True)
print('DONE', OUT)
