"""Version 7 - the MEASURED space (media/measured/space_measured_2026-12.jpg, metres) -> sim/room_v7.json + grid_v7_measured.json

Room: closed plan polygon from the written numbers (closure reported), heights H 286 / grid 273 (foyer 234 / 224).
Ceiling grid: the two real fields (cell sizes in blue, profile 2.8 cm, 1 m from the walls), real cell lines.
Wall grid (V5 principle, artist answers 23.12): thick verticals = every real ceiling-grid line continued onto the wall it
reaches; thick runs 2 cm above the socket plates (48.5) and 40 cm below the ceiling (246); thin = 3x3 of each cell (3 rows between
the runs, each bay between thick verticals in 3); floor / ceiling spill as V5; thick ceiling links from the field to the wall.
Sockets: 11 plates (22 x 17 cm, bottom 28 cm above the floor), gaps read as edge-to-edge from the corner, in the order written.
Units: the 60 Version 6 Pinroses (9 v17 types) re-mapped proportionally into the matching new cells, their channel point
put onto the nearest grid line of their own direction, crowding resolved, then nudged <= 10 cm along their line off sockets.
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(os.path.dirname(HERE))
r1 = lambda v: round(float(v), 1)
r2 = lambda v: round(float(v), 2)
REPORT = []
def rep(*a):
    s = ' '.join(str(x) for x in a); REPORT.append(s); print(s)

# ------------------------------------------------------------------ room polygon (cm)
H, HGRID, HF, HFGRID = 286.0, 273.0, 234.0, 224.0
LEFT_TOTAL, LEFT_STRAIGHT, CHAMFER = 835.0, 571.7, 366.5
TOP_W, TOP_E, RIGHT = 597.6, 987.9, 835.0
BOT_L, D2761, D3655, STUB, OPEN5400 = 636.4, 276.1, 365.5, 152.0, 540.0
DIV = 519.6
ch_dy = LEFT_TOTAL - LEFT_STRAIGHT
ch_dx = math.sqrt(CHAMFER ** 2 - ch_dy ** 2)
XDIV = ch_dx + TOP_W
XE = XDIV + TOP_E
Y = LEFT_TOTAL
B = np.array([BOT_L, Y])
E36 = np.array([XE - OPEN5400 - STUB, Y])     # foot of the 3.655 diagonal (start of the 1.520 stub)
G = np.array([XE - OPEN5400, Y])              # end of the stub
# the column C where the 2.761 opening and the 3.655 wall meet: two circles (|C-B| = 276.1, |C-E36| = 365.5)
d = float(np.linalg.norm(E36 - B)); a = (d * d + D2761 ** 2 - D3655 ** 2) / (2 * d); hh = math.sqrt(D2761 ** 2 - a * a)
C = np.array([B[0] + a, Y - hh])
rep(f"chamfer: dy = 8.350 - 5.717 = {ch_dy/100:.3f} m, dx from its 3.665 length = {ch_dx/100:.3f} m")
rep(f"x: top 2.549(chamfer dx) + 5.976 + 9.879 = {XE/100:.3f} m; bottom 6.364 + {(C[0]-B[0])/100:.3f} + {(E36[0]-C[0])/100:.3f} + 1.520 + 5.400 = {(BOT_L + (E36[0]-B[0]) + STUB + OPEN5400)/100:.3f} m")
rep(f"y: left 2.633 + 5.717 = 8.350 = right 8.35 -> the bottom-left wall, the 1.520 stub and the 5.400 line lie on one line (0 mm)")
rep(f"polygon closes exactly (0 mm): the only free point is the column C = ({C[0]/100:.3f}, {C[1]/100:.3f}) m, solved from 2.761 and 3.655")
rep(f"  check vs the inner line: 5.976 puts it at x = {XDIV/100:.3f}, the column face is {abs(XDIV-C[0]):.1f} cm west of it and {C[1]-DIV:.0f} cm below its 5.196 end (drawn pier ~0.9 m)")
rep(f"  2.761 runs at {math.degrees(math.atan2(Y-C[1], C[0]-B[0])):.1f} deg, 3.655 at {math.degrees(math.atan2(Y-C[1], E36[0]-C[0])):.1f} deg (drawn ~45 deg; the numbers win)")
# facade (glass, 8.700) and the storage diagonal: not dimensioned except 8.700 -> read off the drawing
SE = np.array([XE, 905.0])
ang = math.radians(11.6)
S2 = SE + 870.0 * np.array([-math.cos(ang), math.sin(ang)])
GF = np.array([G[0], SE[1] + (SE[0] - G[0]) * math.tan(ang)])
rep(f"facade 8.700 from the SE corner (east wall to y 9.05 m, read off the drawing) at 11.6 deg -> west end ({S2[0]/100:.2f}, {S2[1]/100:.2f}); storage wall {np.linalg.norm(S2-B)/100:.2f} m (plan-estimate; 3.256 not used)")
P = lambda p: [r1(p[0]), r1(p[1])]

def wall(id_, label, kind, pts, side='right', th=25, src='dimension', note=''):
    return dict(id=id_, label=label, kind=kind, side=side, thickness=th, points=[P(p) for p in pts], source=src, note=note)

walls = [
    wall('W-chamfer', 'NW diagonal 3.665', 'target', [(0, ch_dy), (ch_dx, 0)], note='3.665; dx from 8.350 - 5.717'),
    wall('N-west', 'Top wall, west 5.976', 'target', [(ch_dx, 0), (XDIV, 0)], note='5.976'),
    wall('N-east', 'Top wall, east 9.879', 'target', [(XDIV, 0), (XE, 0)], note='9.879'),
    wall('E', 'Right wall 8.35', 'target', [(XE, 0), (XE, Y)], note='8.35'),
    wall('E-stub', 'Right wall below the 5.400 line (pillar)', 'excluded', [(XE, Y), SE], src='plan-estimate'),
    wall('S-vitrine', 'Glass facade 8.700, east part', 'glass', [SE, GF], th=10, src='dimension', note='8.700 total'),
    wall('S-vitrine-foyer', 'Glass facade 8.700, entrance part', 'glass', [GF, S2], th=10, src='dimension'),
    wall('X-storage-diag', 'Foyer / storage diagonal', 'excluded', [S2, B], src='plan-estimate'),
    wall('X-pier', 'Column at the end of the 5.196 inner line', 'excluded', [(XDIV, DIV), C], side='left', th=30, src='plan-estimate'),
    wall('X-3655', 'Foyer diagonal 3.655', 'excluded', [C, E36], side='left', note='3.655'),
    wall('X-stub', 'Stub 1.520', 'excluded', [E36, G], side='left', note='1.520'),
    wall('S-west', 'Bottom-left wall 6.364', 'target', [B, (0, Y)], note='6.364'),
    wall('W-south', 'Left wall, below the window', 'target', [(0, Y), (0, 477)], note='5.717 total (left wall); window position read off the drawing'),
    wall('W-window', 'Left wall with the window', 'target', [(0, 477), (0, 392)], src='plan-estimate'),
    wall('W-north', 'Left wall, above the window', 'target', [(0, 392), (0, ch_dy)]),
]
WD = {}
for w in walls:
    p = np.array(w['points'], float); segs = []; s0 = 0
    for i in range(len(p) - 1):
        L = float(np.linalg.norm(p[i + 1] - p[i])); u = (p[i + 1] - p[i]) / L
        n = np.array([u[1], -u[0]]) if w['side'] == 'left' else np.array([-u[1], u[0]])
        segs.append(dict(a=p[i], b=p[i + 1], u=u, n=n, len=L, s0=s0)); s0 += L
    WD[w['id']] = dict(w, segs=segs, L=s0)
ORDER = ['W-chamfer', 'N-west', 'N-east', 'E', 'S-west', 'W-south', 'W-north']
for k in ORDER + ['W-window']: rep(f"  wall {k}: {WD[k]['L']/100:.3f} m")

# ------------------------------------------------------------------ ceiling grid fields (line centres)
PR = 2.8
def lines_from(start, cells, step=+1):
    out = [start]
    for c in cells: out.append(out[-1] + step * (c * 100 + PR))
    return out
xL = lines_from(100 + PR / 2, [(2.040 + 2.043) / 2, (2.045 + 2.046) / 2, 2.059])
yL = lines_from(100 + PR / 2, [1.956, 2.166, 2.158])
xR = lines_from(XE - 100 - PR / 2, [2.488, 2.439, 2.473], -1)[::-1]
yR = lines_from(100 + PR / 2, [1.968, 2.147, 2.151])
polyL = [(xL[1], yL[0]), (xL[3], yL[0]), (xL[3], yL[2]), (xL[2], yL[3]), (xL[0], yL[3]), (xL[0], yL[1])]
polyR = [(xR[0], yR[0]), (xR[3], yR[0]), (xR[3], yR[3]), (xR[1], yR[3]), (xR[0], yR[2])]
gap = (xR[0] - PR / 2) - (xL[3] + PR / 2)
rep(f"ceiling grid: left field x {xL[0]-1.4:.1f}..{xL[3]+1.4:.1f}, y ..{yL[3]+1.4:.1f} (bottom gap to the wall {Y-yL[3]-1.4:.1f} cm, drawn ~1 m)")
rep(f"  right field x {xR[0]-1.4:.1f}..{xR[3]+1.4:.1f}, y ..{yR[3]+1.4:.1f} (bottom gap {Y-yR[3]-1.4:.1f} cm)")
rep(f"  gap between the fields {gap/100:.3f} m (drawn 2.637, diff {abs(gap-263.7)*10:.0f} mm); inner line -> right field {(xR[0]-1.4-XDIV)/100:.3f} m (drawn 1.341)")
nC = np.array([ch_dy, ch_dx]) / CHAMFER
dch = lambda p: float(nC @ np.array(p) - nC @ np.array([0, ch_dy]))
rep(f"  left field top-left chamfer (cell diagonal) is {dch((xL[1], yL[0])):.0f} / {dch((xL[0], yL[1])):.0f} cm from the 3.665 wall (drawn 1 m); top row taken 1.956 (1.390 would leave 1.52 m at the bottom)")
u36 = (E36 - C) / np.linalg.norm(E36 - C); n36 = np.array([u36[1], -u36[0]])
rep(f"  right field bottom-left chamfer (cell diagonal) is {n36 @ (np.array((xR[0], yR[2])) - C):.0f} / {n36 @ (np.array((xR[1], yR[3])) - C):.0f} cm from the 3.655 wall (drawn 1 m; the 3.655 angle from the numbers is flatter than drawn)")

def seg_hit(p, dv, a, b):
    e = b - a; den = dv[0] * e[1] - dv[1] * e[0]
    if abs(den) < 1e-9: return None
    r = a - p; t = (r[0] * e[1] - r[1] * e[0]) / den; s = (r[0] * dv[1] - r[1] * dv[0]) / den
    return (t, s) if t > 1e-6 and -1e-9 <= s <= 1 + 1e-9 else None

def in_poly(x, y, poly):
    ins = False
    for i in range(len(poly)):
        (xi, yi), (xj, yj) = poly[i], poly[i - 1]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi: ins = not ins
    return ins

def clip_axis(fixed, axis, poly):
    """the part of an axis line inside the polygon (incl. edge lines) -> (lo, hi) along the other axis"""
    ts = []
    for i in range(len(poly)):
        a, b = np.array(poly[i - 1], float), np.array(poly[i], float)
        k = 0 if axis == 'x' else 1
        if abs(a[k] - b[k]) < 1e-9:
            if abs(a[k] - fixed) < 1e-6: ts += [a[1 - k], b[1 - k]]
            continue
        t = (fixed - a[k]) / (b[k] - a[k])
        if -1e-9 <= t <= 1 + 1e-9: ts.append(a[1 - k] + t * (b[1 - k] - a[1 - k]))
    return (min(ts), max(ts)) if ts else None

# every axis line of both fields -> its two ends -> ray to the first wall
links = []          # (wall, s on the wall, plan point of the field end)
for poly, xs, ys in ((polyL, xL, yL), (polyR, xR, yR)):
    for axis, vals in (('x', xs), ('y', ys)):
        for v in vals:
            lo, hi = clip_axis(v, axis, poly)
            for end, sgn in ((lo, -1), (hi, 1)):
                p = np.array([v, end]) if axis == 'x' else np.array([end, v])
                dv = np.array([0, sgn]) if axis == 'x' else np.array([sgn, 0])
                best = None
                for w in WD.values():
                    for g in w['segs']:
                        h = seg_hit(p, dv, g['a'], g['b'])
                        if h and (best is None or h[0] < best[0]): best = (h[0], h[1], w, g)
                if not best or best[0] > 200 or best[2]['kind'] != 'target': continue
                t, s, w, g = best
                if (dv @ g['n']) > 0: continue          # reached the back of a wall
                links.append((w['id'], g['s0'] + s * g['len'], p))
V = {}
for wid, s, p in links: V.setdefault(wid, []).append((s, p))
for k in V: V[k].sort(key=lambda x: x[0])
rep('thick verticals (ceiling-grid lines continued onto the walls): ' + ', '.join(f"{k} {len(V.get(k, []))}" for k in ORDER))

# ------------------------------------------------------------------ the wall grid (V5 principle)
# artist (23.12, 2nd answer): "raise the bottom channel slightly ABOVE the sockets - I use some of them and an electrical
# outlet will go into the channels". Socket plates 28..45 cm; the thick run is 3.0 cm wide on the wall, so its centre goes
# at 45 + 2 (clearance) + 1.5 = 48.5 -> its lower edge 47.0 = 2 cm above the plate tops, on every wall. Top run stays 40
# below the ceiling.
SOCK_TOP, CLEAR, THICK_W = 28.0 + 17.0, 2.0, 3.0
HB, HT = SOCK_TOP + CLEAR + THICK_W / 2, H - 40.0
NH = 3; HM = (HT - HB) / NH
ROWS = [HB + HM * i for i in range(NH + 1)]
rep(f"rows: thick {HB:.1f} (lower edge {HB - THICK_W/2:.1f} = {CLEAR:.0f} cm above the socket tops at {SOCK_TOP:.0f}) / {HT:.0f} (40 below the ceiling), thin {ROWS[1]:.2f} / {ROWS[2]:.2f} (module {HM:.2f} cm)")
TARGET = HM

def frame(wid, s, d=0.0):
    w = WD[wid]; g = w['segs'][-1]
    for gg in w['segs']:
        if s <= gg['s0'] + gg['len']: g = gg; break
    t = s - g['s0']
    return g['a'] + g['u'] * t + g['n'] * d

def to_sd(wid, p):
    g = WD[wid]['segs'][0]
    r = np.array(p) - g['a']
    return float(r @ g['u']) + g['s0'], float(r @ g['n'])

lines = []
def add(wid, kind, surf, a, b):
    if surf == 'wall': A, Bp = dict(s=r2(a[0]), h=r2(a[1])), dict(s=r2(b[0]), h=r2(b[1]))
    else: A, Bp = dict(s=r2(a[0]), d=r2(a[1])), dict(s=r2(b[0]), d=r2(b[1]))
    lines.append(dict(id=f"L{len(lines)+1:03d}", wall=wid, kind=kind, surf=surf, a=A, b=Bp))

COLX = {}
for oi, wid in enumerate(ORDER):
    L = WD[wid]['L']; vs = [s for s, _ in V.get(wid, [])]
    for s in vs: add(wid, 'v', 'wall', (s, 0), (s, H))
    sub, mods = [], []
    for a_, b_ in zip(vs, vs[1:]):
        k = max(1, int(round((b_ - a_) / TARGET))); m = (b_ - a_) / k; mods.append(m)
        sub += [a_ + m * i for i in range(1, k)]
    m0 = mods[0] if mods else TARGET; m1 = mods[-1] if mods else TARGET
    if vs:
        x = vs[0] - m0
        while x > 20: sub.append(x); x -= m0
        x = vs[-1] + m1
        while x < L - 20: sub.append(x); x += m1
    else:
        k = max(1, int(round(L / TARGET))); sub = [L * i / k for i in range(1, k)]
    for s in sorted(sub): add(wid, 's', 'wall', (s, 0), (s, H))
    for i, y in enumerate(ROWS): add(wid, 'h' if i in (0, NH) else 't', 'wall', (0, y), (L, y))
    xs = sorted(vs + sub); COLX[wid] = xs
    # spill (V5 formulas): floor 1-2 squares, ceiling 1 square, links at every vertical
    cols = list(zip([0.0] + xs, xs + [L])); ph = oi * 1.7
    fl = [int(np.clip(round(1.0 + 1.2 * math.sin(0.85 * i + ph) + 0.6 * math.sin(2.1 * i + 2 * ph)), 0, 2)) for i in range(len(cols))]
    ce = [1 if math.sin(1.05 * i + 0.6 * ph + 1.0) + 0.5 * math.sin(2.7 * i) > -0.35 else 0 for i in range(len(cols))]
    d1, d2 = HM - HB, 2 * HM - HB          # floor rows: the wall lattice unfolded past the 40 run
    c1 = HT + HM - H                       # ceiling row: the lattice unfolded past the 246 run
    for i, (a_, b_) in enumerate(cols):
        if b_ - a_ < 20: continue
        if fl[i] >= 1: add(wid, 'f', 'floor', (a_, d1), (b_, d1))
        if fl[i] >= 2: add(wid, 'f', 'floor', (a_, d2), (b_, d2))
        if ce[i]: add(wid, 'c', 'ceiling', (a_, c1), (b_, c1))
    vset = {round(s, 3) for s in vs}
    for j, x in enumerate(xs):
        k = j + 1
        dl = max(fl[k - 1], fl[k]) if k < len(fl) else fl[k - 1]
        if dl: add(wid, 'f', 'floor', (x, 0), (x, [0, d1, d2][dl]))
        cl = max(ce[k - 1], ce[k]) if k < len(ce) else ce[k - 1]
        if round(x, 3) in vset:
            p = next(pp for ss, pp in V[wid] if abs(ss - x) < 1e-3)
            add(wid, 'cv', 'ceiling', (x, 0), to_sd(wid, p))     # along the REAL grid line, wall -> field
        elif cl: add(wid, 'c', 'ceiling', (x, 0), (x, c1))
nk = {}
for l in lines: nk[l['kind']] = nk.get(l['kind'], 0) + 1
rep(f"lines {len(lines)}: {nk}")

# ------------------------------------------------------------------ sockets (edge-to-edge gaps from the first corner)
SW, SHG, SB = 22.0, 17.0, 28.0
SOCK = []
def place(run, gaps, total, start_desc, walls_seq):
    tot = sum(gaps) * 100 + SW * (len(gaps) - 1)
    rep(f"sockets {run}: gaps {gaps} + {len(gaps)-1} x 0.22 = {tot/100:.3f} m vs wall {total/100:.3f} m ({(tot-total):+.1f} cm)")
    x = 0.0; out = []
    for g in gaps[:-1]:
        x += g * 100; out.append(x + SW / 2); x += SW
    for c in out:
        acc = 0.0
        for wid in walls_seq:
            L = WD[wid]['L']
            if c <= acc + L + 1e-6 or wid == walls_seq[-1]: SOCK.append((wid, c - acc)); break
            acc += L
    return out
TOPL = TOP_W + TOP_E
def top_wall(c):
    return ('N-west', c) if c <= TOP_W else ('N-east', c - TOP_W)
# top wall (artist correction, 2nd photo): 4 sockets. 0.05 | S | 4.17 | S | 1.30 | [0.10 pier, no socket] | 1.17 | S | 6.63 | S | 1.63
tot = (0.05 + 4.17 + 1.30 + 0.10 + 1.17 + 6.63 + 1.63) * 100 + 4 * SW
rep(f"sockets top: 0.05 + 4.17 + 1.30 + 0.10 (pier) + 1.17 + 6.63 + 1.63 + 4 x 0.22 = {tot/100:.3f} m vs wall {TOPL/100:.3f} m ({tot-TOPL:+.1f} cm)")
# artist (23.12): every number = edge-to-edge gap to the next item, first / last from the room corner; the 7.5 cm over is
# spread proportionally over the 6 gaps of that wall (the pier keeps its 0.10 width)
GT = [5, 417, 130, 117, 663, 163]
k = (TOPL - 4 * SW - 10) / sum(GT)
g = [x * k for x in GT]
rep(f"  the 6 gaps scaled by {k:.5f} (each {(1-k)*100:.2f} % shorter): " + ', '.join(f"{x/100:.3f}" for x in g))
c1 = g[0] + SW / 2; c2 = c1 + SW / 2 + g[1] + SW / 2
PIER0 = c2 + SW / 2 + g[2]; PIER1 = PIER0 + 10
c3 = PIER1 + g[3] + SW / 2; c4 = c3 + SW / 2 + g[4] + SW / 2
rep(f"  check: last gap {TOPL - c4 - SW/2:.2f} cm (= {g[5]:.2f}); pier {PIER0:.1f}..{PIER1:.1f} cm from the chamfer corner, its middle {((PIER0+PIER1)/2 - TOP_W):+.1f} cm from where the 5.196 inner line meets the top wall")
for c in (c1, c2, c3, c4): SOCK.append(top_wall(c))
PIER = dict(id='PIER1', type='pier', wall=top_wall((PIER0 + PIER1) / 2)[0], s=r1(top_wall((PIER0 + PIER1) / 2)[1]), h=H / 2, w=10.0, hgt=H, builtin=True,
            note='0.10 on the socket drawing: the pier where the inner line 5.196 meets the top wall, 10 cm along the wall')
place('right (from the top corner)', [0.95, 2.55, 2.61, 1.55], RIGHT, '', ['E'])
# left wall from the top (chamfer) corner: W-north (runs up) etc. -> place by plan y then convert
lw = [0.28, 3.44, 1.56]; tot = sum(lw) * 100 + 2 * SW
rep(f"sockets left (from the top corner): gaps {lw} + 2 x 0.22 = {tot/100:.3f} m vs wall {LEFT_STRAIGHT/100:.3f} m ({tot-LEFT_STRAIGHT:+.1f} cm)")
y = ch_dy
for g in lw[:-1]:
    y += g * 100; yc = y + SW / 2; y += SW
    for wid in ('W-north', 'W-window', 'W-south'):
        s, dd = to_sd(wid, (0, yc))
        if -1e-6 <= s <= WD[wid]['L'] + 1e-6: SOCK.append((wid, s)); break
bl = [0.43, 4.66, 0.84]; tot = sum(bl) * 100 + 2 * SW
rep(f"sockets bottom-left (from the left corner): gaps {bl} + 2 x 0.22 = {tot/100:.3f} m vs wall {BOT_L/100:.3f} m ({tot-BOT_L:+.1f} cm)")
x = 0.0
for g in bl[:-1]:
    x += g * 100; SOCK.append(('S-west', BOT_L - (x + SW / 2))); x += SW
rep(f"{len(SOCK)} socket plates (top 4, right 3, left 2, bottom-left 2)")
SH = SB + SHG / 2
sockets = [dict(id=f"S{i+1:02d}", type='socket', wall=w, s=r1(s), h=SH, w=SW, hgt=SHG, builtin=True) for i, (w, s) in enumerate(SOCK)]

# no channel over a socket plate: a vertical (thick v / thin s) that would cross a plate starts at the bottom run instead of
# the floor (the outlet feeds into the run above it); its floor-spill link at that foot goes too
cut = []
for l in lines:
    if l['surf'] != 'wall' or l['kind'] not in ('v', 's') or abs(l['a']['s'] - l['b']['s']) > 1e-6: continue
    half = (3.0 if l['kind'] == 'v' else 1.7) / 2
    for sk in [k for k in sockets if k['wall'] == l['wall']]:
        if abs(l['a']['s'] - sk['s']) < SW / 2 + half and min(l['a']['h'], l['b']['h']) < SB + SHG:
            lo = 'a' if l['a']['h'] < l['b']['h'] else 'b'
            l[lo]['h'] = r2(HB); cut.append((l['id'], l['kind'], l['wall'], sk['id'], l['a']['s'])); break
drop = {(w, round(s, 2)) for _, _, w, _, s in cut}
before = len(lines)
lines = [l for l in lines if not (l['surf'] == 'floor' and l['kind'] == 'f' and abs(l['a']['s'] - l['b']['s']) < 1e-6 and l['a']['d'] == 0 and (l['wall'], round(l['a']['s'], 2)) in drop)]
for i, l in enumerate(lines): l['id'] = f"L{i+1:03d}"
rep(f"verticals over a socket start at the bottom run ({HB:.1f}) instead of the floor: {len(cut)} - " + ', '.join(f"{k} {w} s {s:.1f} ({sid})" for _, k, w, sid, s in cut) + f"; floor links dropped with them: {before - len(lines)}")

# ------------------------------------------------------------------ units: Version 6 -> Version 7
old_room = json.load(open(f"{SIM}/room.json"))
OL = {w['id']: sum(math.dist(w['points'][i], w['points'][i + 1]) for i in range(len(w['points']) - 1)) for w in old_room['walls']}
v4 = json.load(open(f"{HERE}/grid_v4_square_spill.json"))
OV = {}
for l in v4['lines']:
    if l['kind'] == 'v' and l['surf'] == 'wall': OV.setdefault(l['wall'], set()).add(round(l['a']['s'], 2))
OV = {k: sorted(v) for k, v in OV.items()}
v6 = json.load(open(f"{HERE}/grid_v6_inner_square.json"))
def pw(x, X, Yv):
    return float(np.interp(x, X, Yv, left=None, right=None)) if X[0] <= x <= X[-1] else (Yv[0] + (x - X[0]) * (Yv[1] - Yv[0]) / (X[1] - X[0]) if x < X[0] else Yv[-1] + (x - X[-1]) * (Yv[-1] - Yv[-2]) / (X[-1] - X[-2]))
def smap(wid, s):
    o, n = OV.get(wid, []), [ss for ss, _ in V.get(wid, [])]
    if len(o) == len(n) and o: return pw(s, [0] + o + [OL[wid]], [0] + n + [WD[wid]['L']])
    return s * WD[wid]['L'] / OL[wid]
hmap = lambda h: pw(h, [0, 40, 130, 220, 310, 350], [0, HB, ROWS[1], ROWS[2], HT, H])
dmap = lambda dd: pw(dd, [0, 50, 140, 230], [0, d1, d2, d2 + HM])
rep('thick verticals old -> new count per wall: ' + ', '.join(f"{k} {len(OV.get(k, []))}->{len(V.get(k, []))}" for k in ORDER))

def unit_angle(u):
    tt = u['tip_toward']
    nv = (tt.get('ds', 0), tt.get('dh', 0)) if u['surf'] == 'wall' else (tt.get('ds', 0), (-1 if u['surf'] == 'floor' else 1) * tt.get('dd', 0))
    return math.degrees(math.atan2(nv[1], nv[0])) + u['tau']
FOOT = [(-4.08, -3.2), (4.08, -3.2), (4.08, 13.4), (-4.08, 13.4)]   # v17 cover bounds, unit frame (cm), y = tip axis
M = 7.1462
def footprint(c, angdeg):
    a = np.array([math.cos(math.radians(angdeg)), math.sin(math.radians(angdeg))]); pp = np.array([a[1], -a[0]])
    f = c - a * M
    return [f + pp * x + a * y for x, y in FOOT]
def sat(P1, P2):
    for poly in (P1, P2):
        for i in range(len(poly)):
            e = poly[i] - poly[i - 1]; n = np.array([-e[1], e[0]])
            a_ = [n @ p for p in P1]; b_ = [n @ p for p in P2]
            if max(a_) < min(b_) or max(b_) < min(a_): return False
    return True
def rect(s0, s1, h0, h1): return [np.array(p, float) for p in ((s0, h0), (s1, h0), (s1, h1), (s0, h1))]
def sock_rects(wid): return [(sk['id'], rect(sk['s'] - SW / 2, sk['s'] + SW / 2, SB, SB + SHG)) for sk in sockets if sk['wall'] == wid]

def line_options(u):
    """the grid lines of the unit's own direction on its surface: (fixed coord value, range along) in its unfolded frame"""
    wid, surf, ln = u['wall'], u['surf'], u['line']
    out = []
    for l in lines:
        if l['wall'] != wid or l['surf'] != surf: continue
        ya, yb = (l['a']['h'], l['b']['h']) if surf == 'wall' else (l['a']['d'], l['b']['d'])
        sa, sb = l['a']['s'], l['b']['s']
        if ln == 'h' and abs(ya - yb) < 1e-6: out.append(('y', ya, min(sa, sb), max(sa, sb)))
        if ln == 'v' and abs(sa - sb) < 1e-6: out.append(('s', sa, min(ya, yb), max(ya, yb)))
    return out

units = []
moves = []
for u in v6['units']:
    wid, surf = u['wall'], u['surf']
    s = smap(wid, u['s'])
    if surf == 'wall': yv = hmap(u['h'])
    else: yv = dmap(u['d'])
    nu = dict(id=u['id'], wall=wid, surf=surf, line=u['line'], tau=u['tau'], tip_toward=u['tip_toward'], s=s, y=yv, s0=s, y0=yv)
    opts = line_options(nu)
    best = None
    for k, val, lo, hi in opts:
        if k == 'y' and lo - 1 <= s <= hi + 1: dist = abs(yv - val)
        elif k == 's' and lo - 1 <= yv <= hi + 1: dist = abs(s - val)
        else: continue
        if best is None or dist < best[0]: best = (dist, k, val, lo, hi)
    if best:
        _, k, val, lo, hi = best
        if k == 'y': nu['y'] = val
        else: nu['s'] = val
        nu['rng'] = (k, lo, hi)
    units.append(nu)

def uv(u):  # unfolded (s, y): wall y = h, floor y = -d
    return np.array([u['s'], u['y'] if u['surf'] == 'wall' else (-u['y'] if u['surf'] == 'floor' else H + u['y'])])
def along(u):  # unit direction along its line in its own coords
    return np.array([1.0, 0.0]) if u['line'] == 'h' else np.array([0.0, 1.0])
def fp(u): return footprint(uv(u), unit_angle(u))
def inside_ok(u):
    P_ = fp(u); L = WD[u['wall']]['L']
    if u['surf'] == 'wall': return all(3 <= p[0] <= L - 3 and 2 <= p[1] <= H - 2 for p in P_)
    return all(3 <= p[0] <= L - 3 for p in P_)
def clash(u, others):
    return [o['id'] for o in others if o is not u and o['wall'] == u['wall'] and o['surf'] == u['surf'] and sat(fp(u), fp(o))]
def sock_hit(u):
    if u['surf'] != 'wall': return []
    return [sid for sid, R in sock_rects(u['wall']) if sat(fp(u), R)]
def shift(u, t):
    v = dict(u)
    if u['line'] == 'h': v['s'] = u['s'] + t
    else: v['y'] = u['y'] + t
    return v

# keep each unit inside its wall, apart from the others (slide along its own line)
placed = []
for u in units:
    best = None
    for t in sorted(np.arange(-60, 60.5, 1.0), key=abs):
        v = shift(u, t)
        if not inside_ok(v) or clash(v, placed): continue
        best = v; break
    if best is None: best = u
    placed.append(best)
units = placed
# sockets: nudge <= 10 cm along the line
socket_moves, socket_left = [], []
for i, u in enumerate(units):
    hit = sock_hit(u)
    if not hit: continue
    done = False
    for t in sorted(np.arange(-10, 10.5, 0.5), key=abs):
        v = shift(u, t)
        if inside_ok(v) and not sock_hit(v) and not clash(v, units[:i] + units[i + 1:]):
            units[i] = v; socket_moves.append((u['id'], hit, float(t))); done = True; break
    if not done: socket_left.append((u['id'], hit))
rep(f"units {len(units)} (wall {sum(u['surf']=='wall' for u in units)}, floor {sum(u['surf']=='floor' for u in units)}); types " +
    str({t: sum(u['tau'] == t for u in units) for t in sorted({u['tau'] for u in units})}))
mv = [float(np.linalg.norm(uv(u) - np.array([u['s0'], u['y0'] if u['surf'] == 'wall' else -u['y0']]))) for u in units]
rep(f"proportional position -> onto its line + spacing: median {np.median(mv):.1f} cm, max {max(mv):.1f} cm")
rep(f"nudged off sockets: {[(a, b, f'{c:+.1f} cm') for a, b, c in socket_moves]}")
rep(f"still on a socket after a 10 cm nudge: {socket_left}")
cl = [(u['id'], clash(u, units)) for u in units if clash(u, units)]
rep(f"overlapping units: {cl}")

# channels over sockets (static report; the sim lists them live)
chan_sock = []
for l in lines:
    if l['surf'] != 'wall': continue
    w_ = 1.5 if l['kind'] in ('v', 'h') else 0.85
    p, q = np.array([l['a']['s'], l['a']['h']]), np.array([l['b']['s'], l['b']['h']])
    dvv = (q - p) / np.linalg.norm(q - p); nn = np.array([-dvv[1], dvv[0]])
    box = [p - nn * w_, q - nn * w_, q + nn * w_, p + nn * w_]
    for sid, R in sock_rects(l['wall']):
        if sat(box, R): chan_sock.append((l['id'], l['kind'], l['wall'], sid))
rep(f"channels over a socket: {len(chan_sock)} - " + ', '.join(f"{a}({b}) {d}" for a, b, c, d in chan_sock))

# ------------------------------------------------------------------ write
out_units = []
for u in units:
    j = dict(id=u['id'], wall=u['wall'], surf=u['surf'], s=r2(u['s']))
    j.update({'h': r2(u['y'])} if u['surf'] == 'wall' else {'d': r2(u['y'])})
    j.update(line=u['line'], tau=u['tau'], tip_toward=u['tip_toward'])
    out_units.append(j)
grid = dict(
    _doc=["Version 7 - measured space (media/measured/space_measured_2026-12.jpg) - made by sim/tools/grid_ref/grid_v7.py; room = sim/room_v7.json.",
          f"Wall grid (V5 principle): thick v = every real ceiling-grid line continued onto the wall it reaches (+ thick cv ceiling link from the field to the wall, along the real line); thick h runs at {HB:.1f} (lower edge 2 cm above the socket plates) and {HT:.0f} cm (40 below the ceiling); verticals over a socket start at the bottom run; thin s/t = 3x3 of each cell; f floor spill, c ceiling spill.",
          "Coords as Version 6: wall s,h; floor / ceiling s,d (d = cm out from that wall). Units as Version 6 (channel point, line, tau, tip_toward)."],
    version=7, room='v7', types=[0, 12, -14, 25, -27, 38, -40, 45, 50],
    rows=dict(wall=ROWS, floor=[0, d1, d2], ceiling=[0, c1]),
    lines=lines, units=out_units, nodesS={k: [r2(x) for x in v] for k, v in COLX.items()},
    sockets_report=dict(nudged=[dict(id=a, sockets=b, move_cm=c) for a, b, c in socket_moves], left=[dict(id=a, sockets=b) for a, b in socket_left]))
json.dump(grid, open(f"{HERE}/grid_v7_measured.json", 'w'), indent=1)

ceiling_fields = {
    'inner': dict(xs=[r2(v) for v in xL], ys=[r2(v) for v in yL], poly=[P(p) for p in polyL], note='left field: cells 2.040-2.059 x 1.956 / 2.166 / 2.158'),
    'outer': dict(xs=[r2(v) for v in xR], ys=[r2(v) for v in yR], poly=[P(p) for p in polyR], note='right field: cells 2.473 / 2.439 / 2.488 x 1.968 / 2.147 / 2.151'),
}
room = dict(
    _doc=["Pinrose gallery room - MEASURED (media/measured/space_measured_2026-12.jpg, Dec 2026). Made by sim/tools/grid_ref/grid_v7.py - edit there.",
          "Units: cm. Plan frame: origin = where the left wall line meets the top wall line; +x = right on the drawing, +y = down.",
          "Each wall is a polyline along its mounting face; side = which side of travel it faces; kind target / excluded / glass.",
          "Closure: " + ' | '.join(REPORT[:6])],
    id='v7', label='Measured space (Dec 2026)', wallHeightCm=H, defaultThicknessCm=20, walls=walls,
    dividers=[dict(id='divider', label='Inner line 5.196 between the two grids (not a wall)', points=[[r1(XDIV), 0], [r1(XDIV), r1(DIV)]])],
    floorPolygon=[P(p) for p in [(0, ch_dy), (ch_dx, 0), (XE, 0), SE, S2, B, (0, Y)]],
    zones=[dict(id='inner', label='Left space', polygon=[P(p) for p in [(0, ch_dy), (ch_dx, 0), (XDIV, 0), (XDIV, DIV), C, B, (0, Y)]]),
           dict(id='outer', label='Right space', polygon=[P(p) for p in [(XDIV, 0), (XE, 0), SE, GF, G, E36, C, (XDIV, DIV)]]),
           dict(id='foyer', label='Entrance (H 2.34, grid 2.24) - excluded', polygon=[P(p) for p in [B, C, E36, G, GF, S2]], ceilingCm=HF, gridCm=HFGRID, excluded=True)],
    glassDoors=[dict(id='entry', wall='S-vitrine-foyer', s=r1(np.linalg.norm(S2 - GF) / 2), widthCm=180, heightCm=230, leaves=2, note='position not on the drawing - assumed')],
    ceilingGrid=dict(_doc=["The real ceiling grid (blue on the drawing): two fields 1 m from the walls, profile 2.8 cm, hung at H-GRID 2.73 (ceiling 2.86).",
                           "Per field: xs / ys = the profile centre lines (cm), poly = the field outline (corners chamfered along the cell diagonals as drawn)."],
                     profileCm=PR, colour='#f4f4f2', heightCm=HGRID, insetCm=100, zones=ceiling_fields),
    partitions=dict(old_room['partitions'], line=[[r1(XDIV), 0], [r1(XDIV), r1(DIV)]]),
    wallProfiles=old_room['wallProfiles'], skirting=old_room['skirting'],
    wallFeatures=dict(_doc='The window (position read off the drawing) the pier zone (0.10) and the 11 socket plates from the drawing (22 x 17 cm, bottom 28 cm above the floor).',
                      items=[dict(id="WIN1", type="window", wall="W-window", s=42.5, h=200, w=85, hgt=100, builtin=True), PIER] + sockets),
    report=REPORT,
)
json.dump(room, open(f"{SIM}/room_v7.json", 'w'), indent=1)
print('wrote', f"{SIM}/room_v7.json", f"{HERE}/grid_v7_measured.json")
