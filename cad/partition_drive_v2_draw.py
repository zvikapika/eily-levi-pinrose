# Drawings for the Pinrose partition drive v2 -> cad/out_partition_drive/v2/*.png
# All geometry and numbers come from partition_drive_v2.py (parametric: PD_N, PD_TH0/1, pivots from the gap optimiser).
import math, os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle
import partition_drive_v2 as PD

OUT = PD.OUT
rep, LAY, drv = PD.main()
REC = rep['recommended']; YS = LAY[REC]; T0, T1 = rep['options'][REC]['theta']; TM = (T0 + T1) / 2
sw = drv.sw; C0 = drv.C0; RC = drv.r; RODL = drv.c
COLS = ['#b5651d', '#3d6fa3', '#3c8c3c']
STEEL = '#55595f'; ALU = '#9aa0a6'; CORK = '#c8a27a'; NOTE = '#333333'; RED = '#c0392b'; CLAMP = '#e3e6ea'; DARKC = '#6a3d9a'

def L(p):
    p = np.asarray(p, float)
    if p.ndim == 1: return np.array([(p[0] - PD.LINE_X) * 1000, p[1] * 1000])
    return np.c_[(p[:, 0] - PD.LINE_X) * 1000, p[:, 1] * 1000]

def dim(ax, a, b, off, text, fs=8, col='k', toff=0):
    a = np.array(a, float); b = np.array(b, float); d = b - a; n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    a2, b2 = a + n * off, b + n * off
    ax.plot([a[0], a2[0]], [a[1], a2[1]], color=col, lw=0.4); ax.plot([b[0], b2[0]], [b[1], b2[1]], color=col, lw=0.4)
    ax.annotate('', xy=b2, xytext=a2, arrowprops=dict(arrowstyle='<|-|>', color=col, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    m = (a2 + b2) / 2 + n * toff; ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    ax.text(m[0], m[1], text, fontsize=fs, ha='center', va='center', rotation=ang, color=col, bbox=dict(fc='white', ec='none', pad=0.4, alpha=0.9), zorder=30)

def bar(a, b, w):
    a = np.asarray(a, float); b = np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * w / 2
    return np.array([a + n, b + n, b - n, a - n])

def psi_for(th, d=None):
    s_ = (d or drv).sw; th_ = s_['th']
    if th <= th_.min() + 0.01: return int(np.argmin(th_))
    if th >= th_.max() - 0.01: return int(np.argmax(th_))
    i = np.where(s_['dth'] > 0)[0]; return int(i[np.argmin(np.abs(th_[i] - th))])

def clamp_poly(y, t):
    """plan footprint of her C-clamp on the -U (west) edge: spine 5 mm outside the edge, flanges 50 deep on both faces."""
    c = PD.O(y); u = PD.U(t); n = PD.N(t); h = PD.HALF
    pts = [(-h - 0.005, 0.0575), (-h + 0.05, 0.0575), (-h + 0.05, 0.0525), (-h, 0.0525), (-h, -0.0525), (-h + 0.05, -0.0525),
           (-h + 0.05, -0.0575), (-h - 0.005, -0.0575)]
    return np.array([c + u * a + n * b for a, b in pts])

def draw_panels(ax, ys, t, col='#8a6a4a', mech=True, lab=True, alpha=1.0, ls='-'):
    for k, y in enumerate(ys):
        ax.add_patch(MPoly(L(np.array(PD.rect(y, t).exterior.coords)), closed=True, fc=CORK, ec=col, lw=1.1, alpha=alpha, zorder=3, ls=ls))
        ax.add_patch(Circle(L(PD.O(y)), 22, fc='#777', ec='k', lw=0.4, zorder=6, alpha=alpha))
        if lab: ax.text(*(L(PD.O(y)) + np.array([150, 60])), str(k + 1), fontsize=10, weight='bold', zorder=9, bbox=dict(boxstyle='circle', fc='w', ec='k', lw=0.6))
        if mech:
            ax.add_patch(MPoly(L(clamp_poly(y, t)), closed=True, fc=CLAMP, ec='k', lw=0.4, alpha=alpha, zorder=5))
            a = PD.O(y) - PD.U(t) * (PD.HALF - 0.045) + PD.N(t) * PD.N_OFF; b = PD.pin(y, t)
            ax.add_patch(MPoly(bar(L(a), L(b), 8), closed=True, fc=STEEL, ec='k', lw=0.4, alpha=alpha, zorder=6))
            ax.add_patch(Circle(L(b), 14, fc='w', ec='k', lw=0.8, zorder=8, alpha=alpha))

def draw_mech(ax, ys, t, d=drv, alpha=1.0, lw=1.0):
    p1, pn = PD.pin(ys[0], t) + [0, 0.04], PD.pin(ys[-1], t) - [0, 0.04]
    ax.add_patch(MPoly(bar(L(p1), L(pn), 40), closed=True, fc='#2b2b2b', ec='k', lw=0.4, alpha=0.85 * alpha, zorder=7))
    B = d.B(t); xb = PD.pin(ys[0], t)[0]
    tri = np.array([B, [xb, B[1] + 0.25], [xb, B[1] - 0.25]])
    ax.add_patch(MPoly(L(tri), closed=True, fc='none', ec='#2b2b2b', lw=2.2 * lw, alpha=alpha, zorder=7))
    i = psi_for(t, d); C = d.sw['C'][i]; Bs = d.sw['B'][i]
    ax.plot(*zip(L(d.C0), L(C)), color=RED, lw=3 * lw, zorder=8, alpha=alpha); ax.plot(*zip(L(C), L(Bs)), color=RED, lw=2 * lw, zorder=8, alpha=alpha)
    for q in (C, Bs): ax.add_patch(Circle(L(q), 14, fc='w', ec=RED, zorder=9, alpha=alpha))

def draw_motor(ax, d=drv):
    c = L(d.C0)
    ax.add_patch(Rectangle(c - [90, 100], 180, 200, fc='#202226', ec='k', alpha=0.9, zorder=6))            # worm gearbox
    ax.add_patch(Rectangle(c + [-60, 100], 120, 260, fc='#2e3136', ec='k', alpha=0.9, zorder=6))           # motor (horizontal, along the pipe)
    ax.add_patch(Circle(c, RC * 1000, fc='none', ec=RED, lw=0.7, ls='--', zorder=4))

def site(ax, ys, t0=T0, t1=T1, cables=True, xl=(-2000, 1700)):
    ax.plot([xl[0], xl[1]], [0, 0], color='k', lw=4, zorder=2); ax.text(xl[1] - 400, 60, 'N wall', fontsize=8)
    ax.add_patch(MPoly(L(np.array(PD.PIER_PTS)), closed=True, fc='#888', ec='k', hatch='xx', zorder=2)); 
    ax.text(*(L(np.array(PD.PIER_PTS[1])) + [-40, 120]), 'X-pier', fontsize=8, ha='right')
    ax.plot([0, 0], [0, -5196], color='k', lw=0.6, ls='-.', zorder=2)
    for a, b in PD.DARK_PIPES + PD.LIT_PIPES:
        P = L(np.array([a, b])); ax.plot(P[:, 0], P[:, 1], color='#c8c8c8', lw=5, solid_capstyle='round', zorder=1)
    for y in ys:
        ax.add_patch(Circle(L(PD.O(y)), PD.HALF * 1000, fc='none', ec='#cccccc', lw=0.6, ls=':', zorder=1))
    ym = (ys[0] + ys[1]) / 2 * 1000
    ax.plot([6700 - 8525, 10500 - 8525], [ym, ym], color='#1f77b4', lw=1.5, ls=(0, (6, 3)), zorder=2)
    ax.text(-1950, ym + 50, 'funnel tube (low)', fontsize=7, color='#1f77b4')
    if cables:
        for (cab, side), q in PD.Q.items():
            ax.plot(*L(np.array(q)), marker='s', ms=5, color=DARKC if side == 'L' else '#1f9e89', zorder=9)

def fig_top(path, ys, ths, title, d=drv, mech=True, note=None, tag=None, gaps=None, parked=None):
    fig, axs = plt.subplots(1, 3, figsize=(23, 15))
    for ax, th, col in zip(axs, ths, COLS):
        site(ax, ys)
        if parked: ax.add_patch(MPoly(L(np.array(PD.rect(parked, 90).exterior.coords)), closed=True, fc='#ddd', ec='k', hatch='//', zorder=3))
        draw_panels(ax, ys, th, col=col, mech=mech)
        if mech: draw_mech(ax, ys, th, d); draw_motor(ax, d)
        ax.set_xlim(-2050, 1750); ax.set_ylim(-6200, 650); ax.set_aspect('equal'); ax.axis('off')
        ax.set_title(f'{th:.0f}\u00b0 to the partition line', fontsize=15, color=col, weight='bold')
        ax.text(-2000, -6150, '\u2190 DARK space (whole mechanism here)', fontsize=9); ax.text(380, -6150, 'LIT space \u2192', fontsize=9)
    # dims on the middle view
    ax = axs[1]
    dim(ax, (0, 0), (0, ys[0] * 1000), 1350 + 300, f'{-ys[0]*1000:.0f}', fs=8)
    for k in range(len(ys) - 1):
        dim(ax, (0, ys[k] * 1000), (0, ys[k + 1] * 1000), 1650, f'{(ys[k]-ys[k+1])*1000:.0f}', fs=8)
    dim(ax, (0, ys[-1] * 1000), (0, -5196), 1650, f'{(ys[-1]+5.196)*1000:.0f}', fs=8)
    if mech:
        t = ths[1]; y = ys[2]
        dim(ax, L(PD.O(y)), L(PD.O(y) - PD.U(t) * PD.R_PIN), 200, f'pin r {PD.R_PIN*1000:.0f}', fs=7)
        dim(ax, (L(d.C0)[0], L(d.C0)[1]), L(d.C0) + [0, RC * 1000], -260, f'crank {RC*1000:.0f}', fs=7)
        ax.text(*(L(d.C0) + [-30, -700]), f'gear motor beside the\ndark-grid pipe x 7.244\naxis {L(d.C0)[0]:.0f} / {L(d.C0)[1]:.0f}', fontsize=8, ha='center', zorder=12,
                bbox=dict(fc='w', ec='none', alpha=0.8))
    if gaps:
        txt = '  \u00b7  '.join(f'{k} {v}' for k, v in gaps.items())
        fig.text(0.5, 0.955, 'min free gaps over the swing (mm): ' + txt, fontsize=12, color='#0a5', weight='bold', ha='center')
    if note: axs[0].text(-2000, 620, note, fontsize=8.2, va='top', color=NOTE)
    fig.suptitle(title, fontsize=17, weight='bold', y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.95)); fig.savefig(path, dpi=100); plt.close(fig); return path

def fig_elev():
    fig = plt.figure(figsize=(23, 17))
    ax = fig.add_axes([0.01, 0.42, 0.98, 0.54]); t = 90.0
    H = lambda y: -y * 1000          # looking EAST from the dark space: north (N wall) on the LEFT
    ax.add_patch(Rectangle((-300, 2860), 6100, 110, fc='#e0e0e0', ec='k', hatch='//', lw=0.6)); ax.text(5200, 2905, 'CEILING SLAB z 2860', ha='center', fontsize=9)
    ax.add_patch(Rectangle((-300, -90), 6100, 90, fc='#e0e0e0', ec='k', hatch='\\\\', lw=0.6)); ax.text(2500, -50, 'FLOOR z 0 (nothing at the floor)', ha='center', fontsize=9, bbox=dict(fc='w', ec='none'))
    ax.add_patch(Rectangle((-250, -90), 250, 3060, fc='#d0d0d0', ec='k', hatch='xx', lw=0.6)); ax.text(-125, 1400, 'N wall', rotation=90, ha='center', va='center')
    ax.add_patch(Rectangle((5196, -90), 300, 2950, fc='#d0d0d0', ec='k', hatch='xx', lw=0.6)); ax.text(5346, 1400, 'X-pier', rotation=90, ha='center', va='center')
    ax.plot([1028, 5178], [2716, 2716], color='#bbbbbb', lw=6, zorder=9, alpha=0.8)
    ax.text(1100, 2770, 'dark-grid pipe x 7.244 (\u00d848, z 2716) - nearer than the panels in this view', fontsize=8, color='#666', zorder=12)
    for yy in (1014, 2998, 5192): ax.add_patch(Circle((yy, 2716), 24, fc='#ccc', ec='k', zorder=9))
    for k, y in enumerate(YS):
        c = H(y)
        ax.add_patch(Rectangle((c - 52.5, 30), 105, 2820, fc=CORK, ec='#7a5a3a', lw=1, zorder=2))
        ax.add_patch(Rectangle((c - 35, 2850), 70, 10, fc='#777', ec='k', lw=0.5, zorder=3))
        ax.text(c, 1500, str(k + 1), fontsize=14, weight='bold', ha='center', bbox=dict(boxstyle='circle', fc='w', ec='k'), zorder=5)
        for z0, z1 in (PD.Z['clampA'], PD.Z['clampB']):
            ax.add_patch(Rectangle((c - 57.5, z0 * 1000), 115, (z1 - z0) * 1000, fc=CLAMP, ec='k', lw=0.5, zorder=4))
        ax.add_patch(Rectangle((c - 0.0615 * 1000 - 4 - 30, PD.Z['root'][0] * 1000), 60, (PD.Z['root'][1] - PD.Z['root'][0]) * 1000, fc=STEEL, ec='k', lw=0.4, zorder=5, alpha=0.8))
        for z, colc in ((2470, '#d62728'), (2350, '#1f77b4'), (2230, '#2ca02c')):
            ax.plot(c, z, marker='o', ms=4, color=colc, zorder=6)
    p1, pn = PD.pin(YS[0], t), PD.pin(YS[-1], t)
    ax.add_patch(Rectangle((H(p1[1]) - 40, 2617), H(pn[1]) - H(p1[1]) + 80, 20, fc='#2b2b2b', ec='k', zorder=7))
    cy = H(C0[1])
    ax.add_patch(Rectangle((cy - 100, 2575), 200, 195, fc='#202226', ec='k', zorder=10)); ax.text(cy, 2672, 'gearbox', color='w', ha='center', fontsize=7, zorder=11)
    i = psi_for(t); C = sw['C'][i]; B = sw['B'][i]
    ax.plot([cy, H(C[1])], [2560, 2560], color=RED, lw=3, zorder=8); ax.plot([H(C[1]), H(B[1])], [2578, 2578], color='#e07060', lw=3, zorder=8)
    ax.text(cy, 2480, 'crank + rod\n(z 2555-2588)', fontsize=8, ha='center', color=RED)
    ax.axhspan(2200, 2500, xmin=0, xmax=1, color=DARKC, alpha=0.06, zorder=0)
    ax.text(4300, 2420, 'dark cables: pulleys at z <= 2500\n(layout3b dark levels -120 mm)', fontsize=8, color=DARKC)
    ax.axhline(2400, color='k', lw=0.6, ls=':'); ax.text(-280, 2405, 'reach limit 2400', fontsize=8, va='bottom')
    for x0, z0, z1, tt in ((-200 + 5700, 0, 2860, 'floor-slab 2860'),):
        ax.annotate('', xy=(x0, z1), xytext=(x0, z0), arrowprops=dict(arrowstyle='<|-|>', lw=0.7, mutation_scale=7))
    dim(ax, (0, 3060), (H(YS[0]), 3060), 0, f'{-YS[0]*1000:.0f}', fs=9)
    for k in range(len(YS) - 1): dim(ax, (H(YS[k]), 3060), (H(YS[k + 1]), 3060), 0, f'{(YS[k]-YS[k+1])*1000:.0f}', fs=9)
    dim(ax, (H(YS[-1]), 3060), (5196, 3060), 0, f'{(YS[-1]+5.196)*1000:.0f}', fs=9)
    ax.annotate('top band: see the zoom below', xy=(H(YS[1]), 2600), xytext=(1700, 2000), fontsize=11, arrowprops=dict(arrowstyle='->', lw=0.8))
    ax.set_xlim(-320, 5850); ax.set_ylim(-120, 3200); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f'SIDE ELEVATION looking EAST from the dark space, panels at 90\u00b0 (you look at their WEST edges) - mm', fontsize=14, weight='bold')
    # zoom
    ax = fig.add_axes([0.03, 0.02, 0.94, 0.37])
    ax.add_patch(Rectangle((-200, 2860), 1000, 20, fc='#e0e0e0', ec='k', hatch='//', lw=0.6))
    ax.add_patch(Rectangle((-52.5, 2150), 105, 700, fc=CORK, ec='#7a5a3a', lw=1, zorder=2)); ax.text(0, 2180, 'panel\nW edge', ha='center', fontsize=8)
    for z0, z1 in (PD.Z['clampA'], PD.Z['clampB']):
        ax.add_patch(Rectangle((-57.5, z0 * 1000), 115, (z1 - z0) * 1000, fc=CLAMP, ec='k', lw=0.6, zorder=4)); ax.plot(0, (z0 + z1) * 500, 'k+', zorder=5)
    ax.add_patch(Rectangle((57.5, PD.Z['root'][0] * 1000), 8, (PD.Z['root'][1] - PD.Z['root'][0]) * 1000, fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((57.5, 2645), 240, 40, fc=STEEL, ec='k', lw=0.6, zorder=5)); ax.text(200, 2665, 'arm 40x8 -> pin', fontsize=7, color='w', ha='center', zorder=6)
    ax.add_patch(Rectangle((255, 2637), 60, 8, fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((230, 2617), 300, 20, fc='#2b2b2b', ec='k', zorder=6))
    ax.add_patch(Rectangle((280, 2600), 10, 60, fc='#bbb', ec='k', lw=0.5, zorder=7))
    ax.add_patch(Rectangle((450, 2568), 300, 20, fc='#e07060', ec='k', zorder=6)); ax.add_patch(Rectangle((600, 2555), 200, 10, fc=RED, ec='k', zorder=6))
    ax.add_patch(Circle((700, 2716), 24, fc='#ccc', ec='k', zorder=3)); ax.text(700, 2760, 'grid pipe', fontsize=7, ha='center')
    for z, cc, nm in ((2470, '#d62728', 'eye cable 1 (lattice) 2470 -> pulley 2500'), (2350, '#1f77b4', 'eye cable 2 (funnel) 2350 -> 2380'), (2230, '#2ca02c', 'eye cable 4 (bob) 2230 -> 2260')):
        ax.plot([-52.5, -80], [z, z], color=cc, lw=2); ax.plot(-85, z, 'o', color=cc, ms=5); ax.plot([-85, -190], [z, z + 25], color=cc, lw=1)
        ax.text(-195, z + 25, nm, fontsize=7.5, ha='right', va='center', color=cc)
    items = [(2860, 'slab 2860  /  panel top 2850 (10 mm gap: nothing over the top)'), (2716, 'dark-grid pipe \u00d848 z 2692-2740'),
             (2665, 'clamp A 2640-2680 + arm 40x8 on edge 2645-2685'), (2641, 'pin lug 2637-2645'), (2627, 'tie bar 40x20 alu slot profile 2617-2637'),
             (2578, 'rod 2568-2588 (spring-overload link)'), (2560, 'crank 2555-2565 (only near the motor)'), (2540, 'clamp B 2520-2560; root plate 2515-2685'),
             (2500, 'dark cables <= 2500 (>= 15 mm under all steel, 55 mm under the moving rod/crank)'), (2400, 'reach limit 2400: nothing that moves is lower than 2515')]
    for (z, tt), zt in zip(items, np.linspace(2900, 2380, len(items))):
        ax.plot([810, 870, 900], [z, zt, zt], color='k', lw=0.4); ax.text(905, zt, tt, fontsize=9.5, va='center')
    ax.set_xlim(-560, 1900); ax.set_ylim(2140, 2920); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('ZOOM: heights at a WEST edge (true scale, mm)', fontsize=12, weight='bold')
    p = os.path.join(OUT, '02_side_elevation.png'); fig.savefig(p, dpi=100); plt.close(fig); return p

def fig_detail():
    fig = plt.figure(figsize=(23, 14))
    # (a) plan section at clamp height through the W edge
    ax = fig.add_axes([0.0, 0.40, 0.42, 0.56])
    ax.add_patch(Rectangle((0, -52.5), 420, 105, fc=CORK, ec='#7a5a3a', lw=1))       # panel, edge at x = 0 (x = along +U into the panel)
    ax.add_patch(Rectangle((0, -52.5), 13, 105, fc=ALU, ec='k', lw=0.5)); ax.add_patch(Rectangle((0, -11), 10, 22, fc='#3a3030', ec='none'))
    ax.annotate('edge profile (tongue/groove)', xy=(6, -30), xytext=(120, -100), fontsize=7, arrowprops=dict(arrowstyle='->', lw=0.6))
    # clamp: spine at x -5..0 (outside the edge), fixed flange on +N face (y +52.5..+57.5), screw flange on -N face
    sp = [(-5, -57.5 - 25), (-5, 57.5), (50, 57.5), (50, 52.5), (0, 52.5), (0, -52.5 - 25), (50, -52.5 - 25), (50, -57.5 - 25)]
    ax.add_patch(MPoly(sp, closed=True, fc=CLAMP, ec='k', lw=0.8, zorder=5))
    ax.add_patch(Rectangle((20, -77.5 - 45), 10, 70, fc='#b0b5ba', ec='k', lw=0.5, zorder=4))     # M10 screw
    ax.add_patch(MPoly([(13, -52.5), (37, -52.5), (32, -60), (18, -60)], closed=True, fc='#b0b5ba', ec='k', lw=0.5, zorder=6))   # swivel pad
    ax.add_patch(Rectangle((-250, 57.5), 300, 8, fc=STEEL, ec='k', zorder=6))            # root plate / arm along -U (to the left = outward)
    ax.add_patch(Rectangle((19, 50), 12, 26, fc='#888', ec='k', lw=0.5, zorder=7)); ax.text(25, 90, 'M10 x 25\nflange hole', fontsize=7, ha='center')
    ax.add_patch(Circle((-237, 61.5), 7, fc='w', ec='k', zorder=8)); ax.text(-237, 95, f'to pin r {PD.R_PIN*1000:.0f}\n(237 past the edge)', fontsize=7, ha='center')
    ax.plot([-5, -5], [-30, 30], color='k', lw=0); ax.text(-30, 0, 'spine\n(M8 hole\nfree)', fontsize=7, ha='right', va='center')
    dim(ax, (60, -52.5), (60, 52.5), 0, '105 panel', fs=8)
    dim(ax, (0, -140), (50, -140), 0, '50', fs=8); dim(ax, (13, -160), (50, -160), 0, 'flat face >= 37', fs=7, col=RED)
    ax.text(100, -175, 'pad centre ~25 from the spine: needs a FLAT face band\n~13-50 mm from the edge on both faces (check on site)', fontsize=8, color=RED, va='top')
    ax.text(-300, 160, '105 in her 99-123 range: 18 mm screw travel left, no packer.\nSpine stands 5 mm off the edge, pressed onto the 2 outer lips\nof the edge profile (they take the twist, with the flanges).',
            fontsize=8.5, va='bottom')
    ax.text(250, 0, 'PANEL (plan)\n\u2192 to the axis 513', fontsize=9, ha='center', va='center')
    ax.set_xlim(-320, 440); ax.set_ylim(-240, 230); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(a) PLAN SECTION at a clamp, panel WEST edge (1:2.5)', fontsize=11, weight='bold')
    # (b) elevation of the edge seen from the west (looking at the edge), and side view
    ax = fig.add_axes([0.43, 0.40, 0.25, 0.48])
    ax.add_patch(Rectangle((-52.5, 2150), 105, 700, fc=ALU, ec='k', lw=0.6)); ax.add_patch(Rectangle((-11, 2150), 22, 700, fc='#3a3030', ec='none'))
    for z0, z1 in (PD.Z['clampA'], PD.Z['clampB']):
        ax.add_patch(Rectangle((-57.5, z0 * 1000), 115 + 25, (z1 - z0) * 1000, fc=CLAMP, ec='k', lw=0.6, zorder=4)); ax.add_patch(Circle((0, (z0 + z1) * 500), 4, fc='w', ec='k', zorder=5))
    ax.add_patch(Rectangle((-57.5 - 8 - 4, PD.Z['root'][0] * 1000), 8, (PD.Z['root'][1] - PD.Z['root'][0]) * 1000, fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((-57.5 - 12 - 40, 2645), 40, 40, fc=STEEL, ec='k', zorder=6)); ax.text(-90, 2700, 'arm (section)', fontsize=7, ha='center')
    for z, cc in ((2470, '#d62728'), (2350, '#1f77b4'), (2230, '#2ca02c')): ax.add_patch(Circle((0, z), 9, fc='w', ec=cc, lw=2, zorder=6))
    ax.text(70, 2350, 'eye bolts for the\ndark cables, in the\nedge groove', fontsize=7.5, va='center')
    ax.add_patch(Rectangle((-150, 2850), 300, 10, fc='#e0e0e0', ec='k')); ax.add_patch(Rectangle((-200, 2860), 400, 20, fc='#e0e0e0', ec='k', hatch='//'))
    dim(ax, (110, 2850), (110, 2680), 0, '170', fs=7); dim(ax, (110, 2680), (110, 2515), 0, 'root 170', fs=7)
    ax.set_xlim(-200, 200); ax.set_ylim(2150, 2900); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(b) WEST edge from the west: 2 clamps + root plate (1:5)', fontsize=11, weight='bold')
    # (c) plan of one panel: arm + pin
    ax = fig.add_axes([0.69, 0.40, 0.30, 0.56])
    ax.add_patch(Rectangle((-513, -52.5), 1026, 105, fc=CORK, ec='#7a5a3a'))
    ax.add_patch(Circle((0, 0), 22, fc='#777', ec='k', zorder=6)); ax.text(0, -80, 'existing\nceiling pivot', ha='center', va='top', fontsize=7)
    ax.add_patch(Rectangle((-563, 57.5), 50 + 50 - 0, 8, fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((-PD.R_PIN * 1000 - 20, 57.5), PD.R_PIN * 1000 - 513 + 70, 8, fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((-518, -82.5), 55, 140, fc=CLAMP, ec='k', lw=0.5, zorder=4))
    ax.add_patch(Circle((-PD.R_PIN * 1000, 61.5), 14, fc='w', ec='k', zorder=7))
    dim(ax, (0, 160), (-PD.R_PIN * 1000, 160), 0, f'pin r {PD.R_PIN*1000:.0f}', fs=8); dim(ax, (0, -170), (-513, -170), 0, '513 (edge)', fs=8)
    dim(ax, (-513, -170), (-PD.R_PIN * 1000, -170), 0, f'{(PD.R_PIN-PD.HALF)*1000:.0f}', fs=7)
    ax.text(-PD.R_PIN * 1000, -110, 'WEST (dark)', ha='center', fontsize=9, color=DARKC); ax.text(450, -110, 'EAST (lit)', ha='center', fontsize=9)
    ax.set_xlim(-830, 560); ax.set_ylim(-260, 240); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(c) PLAN of a panel: arm only on the WEST edge (1:10)', fontsize=11, weight='bold')
    # (d) tie bar
    ax = fig.add_axes([0.03, 0.20, 0.94, 0.16])
    Lt = rep['tie_bar_len_mm']; xs = [40 + (YS[0] - y) * 1000 for y in YS]
    ax.add_patch(Rectangle((0, 0), Lt, 40, fc='#bfc3c8', ec='k')); ax.plot([0, Lt], [20, 20], color='k', lw=0.6, ls='--')
    for x in xs: ax.add_patch(Rectangle((x - 30, -4), 60, 48, fc=STEEL, ec='k', alpha=0.8)); ax.add_patch(Circle((x, 20), 7, fc='w', ec='k'))
    for i in range(len(xs) - 1): dim(ax, (xs[i], 55), (xs[i + 1], 55), 0, f'{xs[i+1]-xs[i]:.0f}', fs=8)
    yb = (drv.Bc[1] + PD.lever(TM)[1]); xbt = 40 + (YS[0] - yb) * 1000
    ax.add_patch(Rectangle((xbt - 250, -30), 500, 26, fc='none', ec='#2b2b2b', lw=1.5)); ax.text(xbt, -55, f'drive tab bracket (to the rod, {-drv.Bc[0]*1000+PD.LINE_X*1000-0:.0f} W)', fontsize=7, ha='center')
    dim(ax, (0, -85), (Lt, -85), 0, f'tie bar {Lt} (pins slide in the slot to any spacing, then lock)', fs=8)
    ax.set_xlim(-150, Lt + 150); ax.set_ylim(-120, 110); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(d) TIE BAR: aluminium slot profile 40x20 (slot 8), 5 pin blocks (2 x M6 T-nuts)', fontsize=11, weight='bold')
    ax = fig.add_axes([0.03, 0.0, 0.94, 0.18]); ax.axis('off'); f = rep['forces']; mc = rep['mech_clear_mm']
    ax.text(0, 1, f"Forces (edge eyes, 1:1): arm-tip {f['arm_tip_N']} N -> twist on the clamp pair {f['clamp_moment_Nm']} N\u00b7m (~{f['clamp_pair_bearing_N']} N edge/flange bearing per clamp pair, 140 mm lever). "
            f"Existing ceiling pivot ~{f['existing_pivot_side_load_N']} N sideways.\n"
            f"Tie bar max {f['tie_bar_max_N']} N (buckling > {f['tie_bar_buckling_N']/1000:.0f} kN). Rod max {f['rod_max_N']} N. "
            f"Clearances over the swing: tie bar -> panels {mc['tie_bar_to_panels']} mm, arm -> other panels {mc['arm_to_other_panels']} mm, tie bar -> N wall {mc['tie_bar_to_N_wall']} / pier {mc['tie_bar_to_pier']} / grid pipes {mc['tie_bar_to_dark_grid_pipes_plan']} mm (plan).\n"
            "Arm: 40x8 steel, welded to a 60x8x170 root plate bolted M10x25 through BOTH clamps' fixed-flange holes; round the tip R20. The M8 spine hole stays free.",
            fontsize=10, va='top')
    fig.suptitle('Pinrose partition drive v2 - her C-clamp on the panel\'s VERTICAL (west) edge + arm + tie bar, mm', fontsize=16, weight='bold')
    p = os.path.join(OUT, '03_detail_clamp_on_side.png'); fig.savefig(p, dpi=100); plt.close(fig); return p

def fig_motor():
    fig = plt.figure(figsize=(23, 13))
    ax = fig.add_axes([0.01, 0.04, 0.45, 0.88])
    site(ax, YS); draw_panels(ax, YS, TM, col=COLS[1]); draw_mech(ax, YS, TM); draw_motor(ax)
    for th, col in ((T0, COLS[0]), (T1, COLS[2])):
        draw_panels(ax, YS, th, col=col, mech=False, lab=False, alpha=0.35, ls='--')
        i = psi_for(th); ax.plot(*zip(L(C0), L(sw['C'][i])), color=col, lw=1.5, ls='--', zorder=9); ax.plot(*zip(L(sw['C'][i]), L(sw['B'][i])), color=col, lw=1.2, ls='--', zorder=9)
    Bp = L(np.array([drv.B(t) for t in np.linspace(T0, T1, 41)])); ax.plot(Bp[:, 0], Bp[:, 1], color=RED, lw=0.8, ls=':')
    dim(ax, L(C0), L(C0) + [0, RC * 1000], 250, f'crank r {RC*1000:.0f}', fs=8)
    dim(ax, (L(C0)[0], 0), (L(C0)[0], L(C0)[1]), -150, f'{-C0[1]*1000:.0f}', fs=8)
    dim(ax, (0, -1600), (L(C0)[0], -1600), 0, f'{-L(C0)[0]:.0f}', fs=8)
    ax.set_xlim(-2100, 900); ax.set_ylim(-3700, 200); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f'PLAN of the drive (dark side): {TM:.0f}\u00b0 solid, {T0:.0f}\u00b0 / {T1:.0f}\u00b0 dashed', fontsize=12, weight='bold')
    ax = fig.add_axes([0.49, 0.36, 0.50, 0.58])
    ax.add_patch(Rectangle((-700, 2860), 1700, 25, fc='#e0e0e0', ec='k', hatch='//', lw=0.6))
    ax.add_patch(Circle((130, 2716), 24, fc='#ccc', ec='k', zorder=5)); ax.annotate('grid pipe x 7.244\n(runs N-S, into the page)', xy=(130, 2740), xytext=(300, 2810), fontsize=7.5, arrowprops=dict(arrowstyle='->', lw=0.6))
    ax.add_patch(Rectangle((20, 2560 + 15), 8, 210, fc=STEEL, ec='k', zorder=6))           # bracket plate on the pipe (W side)
    for zz in (2700, 2732): ax.add_patch(Rectangle((28, zz - 6), 102, 12, fc='none', ec='k', lw=0.8, zorder=6))
    ax.text(160, 2650, '2 x \u00d848 half-coupler /\nU-bolt per side, 300 apart\n(scaffold clamp to the pipe)', fontsize=7.5, va='center')
    ax.add_patch(Rectangle((-100, 2575), 120, 195, fc='#202226', ec='k', zorder=6)); ax.text(-40, 2690, 'worm\ngear\nbox', color='w', ha='center', fontsize=7.5, zorder=7)
    ax.add_patch(Rectangle((-420, 2620), 320, 110, fc='#2e3136', ec='k', zorder=6)); ax.text(-260, 2675, '24 V DC motor', color='w', ha='center', fontsize=8, zorder=7)
    ax.add_patch(Rectangle((-15, 2566), 30, 9, fc='#c9a227', ec='k', zorder=7)); ax.text(-25, 2540, 'slip-clutch hub', fontsize=7, ha='right')
    ax.add_patch(Rectangle((0, 2555), -RC * 1000 * 0.9, 10, fc=RED, ec='k', zorder=6))
    ax.add_patch(Rectangle((-RC * 1000 * 0.9, 2568), -150, 20, fc='#e07060', ec='k', zorder=6)); ax.text(-RC * 900 - 60, 2600, f'rod {RODL*1000:.0f} c-c ->', fontsize=8, ha='center')
    ax.plot([0, 0], [2450, 2880], color='k', lw=0.5, ls='-.')
    ax.axhspan(2200, 2500, color=DARKC, alpha=0.07); ax.text(400, 2470, 'dark cables <= 2500', fontsize=8, color=DARKC)
    ax.axhline(2400, color='k', lw=0.6, ls=':'); ax.text(400, 2405, 'reach 2400', fontsize=8, va='bottom')
    dim(ax, (0, 2530), (-RC * 900, 2530), 0, f'crank r {RC*1000:.0f} (40x10 flat)', fs=8)
    dim(ax, (0, 2800), (130, 2800), 0, '130', fs=7)
    items = [(2860, 'slab 2860 (not touched)'), (2740, 'pipe 2692-2740'), (2700, 'bracket plate 8 mm on 2 pipe clamps, z 2575-2785'),
             (2672, 'gearbox (output shaft DOWN) 2575-2770, motor alongside'), (2578, 'rod 2568-2588'), (2560, 'crank 2555-2565'), (2555, 'lowest moving part 2555')]
    for (z, tt), zt in zip(items, np.linspace(2900, 2450, len(items))):
        ax.plot([560, 610, 640], [z, zt, zt], color='k', lw=0.4); ax.text(645, zt, tt, fontsize=9, va='center')
    ax.set_xlim(-720, 1450); ax.set_ylim(2190, 2920); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('MOTOR MOUNT on the dark-grid pipe - section looking north (1:5)', fontsize=12, weight='bold')
    ax = fig.add_axes([0.49, 0.02, 0.50, 0.32]); ax.axis('off'); m = rep['motor']; d = rep['drive']
    ax.text(0, 1, f"Crank-rocker: crank {d['crank_r_mm']} / rod {d['rod_mm']} / tab on the tie bar, checked over a full turn: panels {d['theta'][0]:.1f}\u00b0 -> {d['theta'][1]:.1f}\u00b0,\n"
            f"30 s each way at 1 rpm (time ratio 50/50), transmission angle >= {d['transmission_min_deg']:.0f}\u00b0, soft sinusoidal stop at both ends, no switches, no programming.\n"
            f"Gear motor: 24 V DC + self-locking worm, 1 rpm. Needed {m['T_crank_Nm']} N\u00b7m at the crank (sum of peak loads, edge eyes) -> choose >= {m['T_rated_min_Nm']} N\u00b7m rated (x2).\n"
            f"The 210 N\u00b7m motor of v1 still runs it ({210/m['T_crank_Nm']:.1f}x margin), but I would buy the next size up (NMRV 050/063 double worm, i ~1:1500-3000).\n"
            "Mount: an 8 mm steel plate on 2 \u00d848 pipe clamps on the dark-grid pipe x 7.244 (W side), gearbox hanging on it with the shaft DOWN,\n"
            "crank under the gearbox. Nothing on the slab, nothing on the lit side. Slip clutch on the crank hub (backup);\n"
            "spring-overload link in the rod = main force limit (see README). Key switch + E-stop on the wall, dark side, N end, 1.2 m high.",
            fontsize=10, va='top')
    fig.suptitle('Pinrose partition drive v2 - MOTOR on the DARK-side grid + crank / rod / tab (mm)', fontsize=16, weight='bold')
    p = os.path.join(OUT, '04_motor_mount_dark_grid.png'); fig.savefig(p, dpi=100); plt.close(fig); return p

def fig_calc():
    fig, axs = plt.subplots(1, 3, figsize=(22, 7))
    psi = np.degrees(sw['psi']); tsec = psi / 6.0
    ax = axs[0]; ax.plot(tsec, sw['th'], color=COLS[1], lw=2); ax.set_xlabel('time (s) at 1 rpm'); ax.set_ylabel('panel angle to the line (deg)')
    ax.axhline(T0, color='k', lw=0.5, ls=':'); ax.axhline(T1, color='k', lw=0.5, ls=':')
    ax.set_title(f'Motion: {T0:.0f}\u00b0 \u2192 {T1:.0f}\u00b0 in 30 s each way, soft stop', fontsize=11); ax.grid(alpha=0.3)
    ax = axs[1]; ax.plot(tsec, np.degrees(sw['dth'] * 2 * math.pi / 60), color=RED, lw=2); ax.set_xlabel('time (s)'); ax.set_ylabel('panel speed (deg/s)'); ax.grid(alpha=0.3)
    ax.set_title(f'Speed: panel edge peak {rep["safety"]["edge_speed_peak_mm_s"]:.0f} mm/s, avg {rep["safety"]["edge_speed_avg_mm_s"]:.0f}', fontsize=11)
    ax = axs[2]; Ld = rep['loads_rec']
    names = ['panel 1\nlattice 5 kg x2', 'panel 2\nfunnels 2 kg x2', 'panel 4\nbobs 2 kg x2', 'panel 5\nchannels\n(pencil, est.)', 'pivots (5)']
    vals = [Ld['per_job_peak_Nm']['1'], Ld['per_job_peak_Nm']['2'], Ld['per_job_peak_Nm']['4'], Ld['channels_Nm'], Ld['pivots_Nm']]
    ax.bar(range(5), vals, color=[COLS[1]] * 3 + ['#888', '#bbb']); ax.set_xticks(range(5)); ax.set_xticklabels(names, fontsize=8)
    for i, v in enumerate(vals): ax.text(i, v + 0.8, f'{v:.1f}', ha='center', fontsize=9)
    ax.set_ylabel('peak torque at the panel (N\u00b7m)'); ax.grid(alpha=0.3, axis='y')
    ax.set_title(f'Loads (edge eyes, 1:1): {Ld["sum_of_peaks_Nm"]:.0f} N\u00b7m sum of peaks\n(net {Ld["net_peak_Nm"]:.0f}: lit and dark objects balance) -> {rep["motor"]["T_crank_Nm"]} N\u00b7m at the crank', fontsize=10)
    fig.suptitle('Pinrose partition drive v2 - motion + loads (recommended: 5 panels, 50\u00b0 \u2192 130\u00b0)', fontsize=15, weight='bold')
    fig.tight_layout(); p = os.path.join(OUT, '05_motion_and_loads.png'); fig.savefig(p, dpi=100); plt.close(fig); return p

def fig_options():
    O_ = rep['options']
    keys = ['A_rec_5_50_130', 'C_5_40_130_layout3b', 'D_4_40_130', 'F_4+1parked_45_135']
    titles = {'A_rec_5_50_130': 'A  RECOMMENDED: 5 panels, 50\u00b0\u2192130\u00b0 (80\u00b0)', 'C_5_40_130_layout3b': 'C  5 panels 40\u00b0\u2192130\u00b0 (layout3b) - NOT SAFE',
              'D_4_40_130': 'D  4 panels 40\u00b0\u2192130\u00b0 (90\u00b0)', 'F_4+1parked_45_135': 'F  4 moving + panel 5 parked OPEN (90\u00b0), 45\u00b0\u2192135\u00b0'}
    fig, axs = plt.subplots(1, 4, figsize=(26, 13))
    for ax, k in zip(axs, keys):
        o = O_[k]; ys = LAY[k]; a, b = o['theta']
        site(ax, ys, cables=False)
        if 'parked' in o: ax.add_patch(MPoly(L(np.array(PD.rect(o['parked']['pivot_y_mm'] / 1000, 90).exterior.coords)), closed=True, fc='#ddd', ec='k', hatch='//', zorder=4)); ax.text(200, o['parked']['pivot_y_mm'] + 60, 'parked 90\u00b0', fontsize=8)
        for th, col, al in ((a, COLS[0], 0.9), (b, COLS[2], 0.5)):
            draw_panels(ax, ys, th, col=col, mech=False, lab=(th == a), alpha=al)
        g = o['gaps_mm']; bad = lambda v, lim=500: 'red' if v < lim - 0.5 else '#0a5'
        ax.text(-1950, -5650, f"N wall {g['wall']}\npanel-panel {g['pp']}\npier {g['pier']}\ntube {g['tube']} (>= 100)", fontsize=10, va='top', weight='bold',
                color='red' if min(g['wall'], g['pp'], g['pier']) < 499.5 else '#0a5')
        ax.text(-1950, 560, f"pivots y: {', '.join(str(v) for v in o['pivots_y_mm'])}\npitch: {', '.join(str(v) for v in o['pitch_mm'])}", fontsize=8, va='top')
        ax.set_xlim(-2000, 1750); ax.set_ylim(-6600, 650); ax.set_aspect('equal'); ax.axis('off')
        ax.set_title(titles[k], fontsize=11.5, weight='bold', color='#0a5' if k.startswith('A') else ('red' if k.startswith('C') else 'k'))
    mr = rep['max_range']
    fig.text(0.01, 0.015, f"Max SAFE swing (every gap >= 500 mm, tube >= 100): 5 panels {mr['5']['options'][0][0]}\u00b0\u2192{mr['5']['options'][0][1]}\u00b0 ({mr['5']['span']}\u00b0) \u00b7 "
             f"4 panels {mr['4']['options'][0][0]}\u00b0\u2192{mr['4']['options'][0][1]}\u00b0 ({mr['4']['span']}\u00b0) \u00b7 4 + 1 parked {mr['4+1 parked']['options'][0][0]}\u00b0\u2192{mr['4+1 parked']['options'][0][1]}\u00b0 ({mr['4+1 parked']['span']}\u00b0). "
             "Solid = start angle, faint = end angle. Panel 1000 + 13 mm profile per end, 105 thick.", fontsize=11)
    fig.suptitle('Pinrose partition - panel count / swing options with all gaps (mm, min over the swing)', fontsize=16, weight='bold')
    fig.tight_layout(rect=(0, 0.03, 1, 0.97)); p = os.path.join(OUT, '06_options_gaps.png'); fig.savefig(p, dpi=100); plt.close(fig); return p

def fig_tables():
    fig = plt.figure(figsize=(22, 15)); ax = fig.add_axes([0.01, 0.01, 0.98, 0.93]); ax.axis('off')
    S = rep['strokes']
    def row(opt, cab):
        r = {s['eye']: s for s in S if s['option'] == opt and s['cable'] == cab}
        e = r['edge 0.53']; f = r['face 0.30']; p = [v for k, v in r.items() if k.startswith('pin')][0]
        return [f"{f['stroke_cm']:.0f}", f"{e['stroke_cm']:.0f}", f"{e['stroke_2to1_cm']:.0f}", f"{p['stroke_cm']:.0f}" + ('' if cab.endswith('L') else '*')]
    hdr = ['cable', 'option', 'face eye r 0.30', 'EDGE eye r 0.53', 'edge + 2:1 pulley', f'arm-pin eye r {PD.R_PIN:.2f}']
    rows = []
    job = {'1': 'lattice', '2': 'funnel', '4': 'plumb bob'}
    for cab in ('1L', '1R', '2L', '2R', '4L', '4R'):
        for opt, lab in (('A_rec_5_50_130', 'A 5 panels 50-130 (REC)'), ('B_5_max', 'B 5 panels 49-131 (max)'), ('D_4_40_130', 'D 4 panels 40-130 (90\u00b0)'), ('E_4_max', 'E 4 panels 35-145 (max)')):
            rows.append([f"{job[cab[0]]} {'dark' if cab[1] == 'L' else 'lit'} ({cab})", lab] + row(opt, cab))
    tb = ax.table(cellText=rows, colLabels=hdr, loc='upper center', cellLoc='center', colWidths=[0.16, 0.22, 0.12, 0.14, 0.14, 0.14])
    tb.auto_set_font_size(False); tb.set_fontsize(10); tb.scale(1, 1.32)
    for (i, j), c in tb.get_celld().items():
        if i == 0: c.set_facecolor('#dde'); c.set_text_props(weight='bold')
        elif 'REC' in rows[i - 1][1]: c.set_facecolor('#e3f4e3')
        if j == 3 and i > 0: c.set_text_props(weight='bold')
    MO = rep['motor_options']
    mrows = []
    for k, v in MO.items():
        mrows.append([k.replace('_', ' '), f"{v['range'][0]}-{v['range'][1]}", f"{v['loads']['sum_of_peaks_Nm']:.0f} (net {v['loads']['net_peak_Nm']:.0f})",
                      f"{v['crank']['crank_r_mm']} / {v['crank']['rod_mm']}", f"{v['crank']['dth_dpsi_max']:.2f}", f"{v['crank']['transmission_min_deg']:.0f}\u00b0",
                      f"{v['motor']['T_crank_Nm']}", f"{v['motor']['T_rated_min_Nm']}", 'yes (x2)' if v['motor']['fits_210'] else (f"only x{210/v['motor']['T_crank_Nm']:.1f}" if v['motor']['T_crank_Nm'] < 210 else 'NO')])
    t2 = ax.table(cellText=mrows, colLabels=['option, tackle', 'swing', 'load N\u00b7m (sum of peaks)', 'crank / rod mm', 'd\u03b8/d\u03c8 max', 'transmission min', 'crank N\u00b7m', 'motor rated >= (x2)', '210 N\u00b7m motor ok?'],
                  loc='lower center', cellLoc='center')
    t2.auto_set_font_size(False); t2.set_fontsize(10); t2.scale(1, 1.4)
    for (i, j), c in t2.get_celld().items():
        if i == 0: c.set_facecolor('#dde'); c.set_text_props(weight='bold')
        elif mrows[i - 1][0].startswith('A rec') and mrows[i - 1][0].endswith('1:1'): c.set_facecolor('#e3f4e3')
    ax.text(0.0, 0.405, "Object height change per cable over the whole swing (cm). Lit objects rise and dark objects drop on the way 40\u2192130; they swap back on the return. "
            "Routes = layout3b first pulleys (dark pulley levels -120 mm).\n2:1 = a movable pulley on the object side doubles the travel and doubles the cable force. "
            "* arm-pin eye on the lit side would need a second arm on the EAST edge (not in this design). Edge eyes are the recommended eye.\n"
            "Motor: crank torque = (sum of the peak torques of all panels, no credit for the lit/dark balance) x d\u03b8/d\u03c8 / 0.8; 'rated >=' = x2. Transmission angle >= 40\u00b0 is good, ~30\u00b0 is poor.",
            fontsize=10.5, va='top', transform=ax.transAxes)
    fig.suptitle('Pinrose partition drive v2 - (b) object travel per cable and (c) motor / crank per option', fontsize=16, weight='bold')
    p = os.path.join(OUT, '07_cable_travel_and_motor_tables.png'); fig.savefig(p, dpi=100); plt.close(fig); return p

if __name__ == '__main__':
    mc = rep['mech_clear_mm']; g = rep['options'][REC]['gaps_mm']
    print(fig_top(os.path.join(OUT, '01_top_view_50_90_130.png'), YS, (T0, TM, T1),
                  f'Pinrose partition drive v2 - TOP VIEW at {T0:.0f}\u00b0 / {TM:.0f}\u00b0 / {T1:.0f}\u00b0 (RECOMMENDED: 5 panels, mechanism on the DARK side, mm)',
                  note=('Panels turn on their EXISTING ceiling pivots (grey dot). Per panel: 2 of her C-clamps on the WEST vertical edge (z 2520-2680)\n'
                        f'+ a 40x8 arm out to a pin {PD.R_PIN*1000:.0f} mm from the axis. ONE tie bar (dark) joins the 5 pins WEST of the panels -> parallelogram:\n'
                        'all panels always at the same angle. Red = crank + rod; black boxes = worm gearbox + motor on the dark-grid pipe x 7.244.\n'
                        f'Tie bar >= {mc["tie_bar_to_panels"]} mm from every panel; crank/rod >= {mc["crank_rod_to_panels"]} mm. Squares = first cable pulleys (layout3b).'),
                  gaps=dict(**{'N wall': g['wall'], 'panel-panel': g['pp'], 'pier': g['pier'], 'tube': g['tube']})))
    print(fig_elev()); print(fig_detail()); print(fig_motor()); print(fig_calc()); print(fig_options()); print(fig_tables())
    D = rep['options']['D_4_40_130']; ys4 = LAY['D_4_40_130']
    d4 = PD.Drive(ys4, 40, 130); d4.sweep(n=720)
    print(fig_top(os.path.join(OUT, '08_compare_top_view_4_panels_40_130.png'), ys4, (40, 85, 130),
                  'COMPARISON - 4 panels, 40\u00b0 / 85\u00b0 / 130\u00b0 (same dark-side mechanism, pins re-spaced) - mm', d=d4,
                  gaps={'N wall': D['gaps_mm']['wall'], 'panel-panel': D['gaps_mm']['pp'], 'pier': D['gaps_mm']['pier'], 'tube': D['gaps_mm']['tube']},
                  note='4 panels at ~1.07 m pitch: jobs 1 lattice, 2 water, 3 bobs, 4 floor channels + arcs. Same clamp / arm / tie bar / motor, the tie bar is shorter.'))
