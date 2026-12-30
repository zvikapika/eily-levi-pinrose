# Drawings for the Pinrose partition drive concept (v2) -> cad/out_partition_drive/*.png
# All geometry and numbers come from partition_drive.py (pivot spacing PD_PITCH env, default 1150 mm).
import math, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle
import partition_drive as PD

OUT = PD.OUT
rep, sw = PD.main(search=False)
C0, rc, cc = sw['C0'], sw['r'], sw['c']
COL = {40: '#b5651d', 85: '#3d6fa3', 130: '#3c8c3c'}
STEEL = '#55595f'; ALU = '#9aa0a6'; CORK = '#c8a27a'; NOTE = '#333333'; RED = '#c0392b'
P = PD.PITCH * 1000

def L(p):
    p = np.asarray(p, float)
    if p.ndim == 1: return np.array([(p[0] - PD.PIV_X) * 1000, p[1] * 1000])
    return np.c_[(p[:, 0] - PD.PIV_X) * 1000, p[:, 1] * 1000]

def dim(ax, a, b, off, text, fs=8, col='k', toff=None):
    a = np.array(a, float); b = np.array(b, float); d = b - a; n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
    a2, b2 = a + n * off, b + n * off
    ax.plot([a[0], a2[0]], [a[1], a2[1]], color=col, lw=0.4); ax.plot([b[0], b2[0]], [b[1], b2[1]], color=col, lw=0.4)
    ax.annotate('', xy=b2, xytext=a2, arrowprops=dict(arrowstyle='<|-|>', color=col, lw=0.7, mutation_scale=7, shrinkA=0, shrinkB=0))
    m = (a2 + b2) / 2 + n * (toff if toff is not None else 0)
    ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    ax.text(m[0], m[1], text, fontsize=fs, ha='center', va='center', rotation=ang, color=col, bbox=dict(fc='white', ec='none', pad=0.5, alpha=0.9), zorder=20)

def bar(a, b, w):
    a = np.asarray(a, float); b = np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * w / 2
    return np.array([a + n, b + n, b - n, a - n])

def psi_for(th):
    """crank index for theta on the opening stroke"""
    if th <= PD.TH0 + 0.01: return int(np.argmin(sw['th']))
    if th >= PD.TH1 - 0.01: return int(np.argmax(sw['th']))
    m = (sw['dth'] > 0); i = np.where(m)[0]
    return int(i[np.argmin(np.abs(sw['th'][i] - th))])

def draw_state(ax, th, alpha=1.0, lab=True, ls='-'):
    col = COL.get(int(round(th)), '#888')
    for k in range(5):
        ax.add_patch(MPoly(L(PD.panel_rect(k, th)), closed=True, fc=CORK, ec=col, lw=1.2, alpha=alpha, zorder=3, ls=ls))
        c = PD.O(k); u = PD.U(th); n = PD.N(th)
        for r in PD.CLAMPS_R:          # clamps: 40 along the panel, 140 across (incl. flanges)
            q = [c + u * (r + 0.02) + n * 0.0575, c + u * (r - 0.02) + n * 0.0575, c + u * (r - 0.02) - n * 0.0825, c + u * (r + 0.02) - n * 0.0825]
            ax.add_patch(MPoly(L(np.array(q)), closed=True, fc='#e3e6ea', ec='k', lw=0.4, alpha=alpha, zorder=4))
        a, b = c + u * 0.10 + n * PD.ARM_N, PD.pin(k, th)
        ax.add_patch(MPoly(bar(L(a), L(b), 8), closed=True, fc=STEEL, ec='k', lw=0.4, alpha=alpha, zorder=5))
        ax.add_patch(Circle(L(c), 22, fc='#777', ec='k', lw=0.4, zorder=6, alpha=alpha))     # existing ceiling pivot
        ax.add_patch(Circle(L(b), 14, fc='w', ec='k', lw=0.8, zorder=8, alpha=alpha))
        if lab: ax.text(*(L(c) + np.array([-260, 40])), str(k + 1), fontsize=10, weight='bold', zorder=9, bbox=dict(boxstyle='circle', fc='w', ec='k', lw=0.6))
    p1, p5 = PD.pin(0, th) + [0, 0.03], PD.pin(4, th) - [0, 0.03]
    ax.add_patch(MPoly(bar(L(p1), L(p5), 40), closed=True, fc='#2b2b2b', ec='k', lw=0.4, alpha=0.85 * alpha, zorder=6))
    t = PD.tab(th); p5 = PD.pin(4, th)
    ax.add_patch(MPoly(L(np.array([p5, t, p5 + [0, 0.40]])), closed=True, fc='none', ec='#2b2b2b', lw=2.5, alpha=alpha, zorder=6))
    i = psi_for(th); C = sw['C'][i]; B = sw['B'][i]
    ax.plot(*zip(L(C0), L(C)), color=RED, lw=3, zorder=7, alpha=alpha); ax.plot(*zip(L(C), L(B)), color=RED, lw=2, zorder=7, alpha=alpha)
    for q in (C, B): ax.add_patch(Circle(L(q), 14, fc='w', ec=RED, zorder=8, alpha=alpha))

def site(ax):
    ax.plot([-1600, 1700], [0, 0], color='k', lw=4, zorder=2); ax.text(1250, 60, 'N wall', fontsize=8)
    pier = L(np.array(PD.PIER)); ax.plot(pier[:, 0], pier[:, 1], color='k', lw=6, zorder=2)
    ax.text(pier[1, 0] - 60, pier[1, 1] + 300, 'column /\npier', fontsize=7, ha='right')
    ax.plot([0, 0], [0, -5196], color='k', lw=0.6, ls='-.', zorder=2)
    for gx in PD.GRID_X:
        x = (gx - PD.PIV_X) * 1000; ax.plot([x, x], [-1028, -5178], color='#c4c4c4', lw=5, solid_capstyle='round', zorder=1)
    for gy in (-1014, -3010, -5185):
        ax.plot([-1600, -1281], [gy, gy], color='#c4c4c4', lw=5, zorder=1); ax.plot([1381, 1700], [gy, gy], color='#c4c4c4', lw=5, zorder=1)
    d = L(np.array([(9.917, -5.194), (12.396, -7.355)])); ax.plot(d[:, 0], d[:, 1], color='#c4c4c4', lw=5, zorder=1)
    for k in range(5): ax.add_patch(Circle(L(PD.O(k)), PD.PANEL_HALF * 1000, fc='none', ec='#cccccc', lw=0.6, ls=':', zorder=1))
    for h in PD.HANGERS:
        bad = list(h) in [list(x) for x in rep['hangers_in_band']]
        ax.plot(*L(h), marker='x' if bad else 'o', ms=7 if bad else 4, mew=2, color=RED if bad else '#1f77b4', zorder=9)
    ax.add_patch(Rectangle(L(C0) - 90, 180, 180, fc='#202226', ec='k', alpha=0.9, zorder=4))
    ax.add_patch(Circle(L(C0), rc * 1000, fc='none', ec=RED, lw=0.7, ls='--', zorder=4))

def fig_top():
    fig, axs = plt.subplots(1, 3, figsize=(22, 15))
    for ax, th in zip(axs, (40, 85, 130)):
        site(ax); draw_state(ax, th)
        ax.set_xlim(-1650, 1750); ax.set_ylim(-6800, 700); ax.set_aspect('equal'); ax.axis('off')
        ax.set_title(f'{th}\u00b0 to the partition line', fontsize=15, color=COL[th], weight='bold')
        ax.text(-1600, -6750, '\u2190 INNER (dark) space', fontsize=9); ax.text(500, -6750, 'OUTER (lit) space \u2192', fontsize=9)
    ax = axs[1]; th = 85
    dim(ax, (0, 0), L(PD.O(0)), 1350, f'{-PD.PIV_Y[0]*1000:.0f}', fs=8)
    for k in range(4): dim(ax, L(PD.O(k)), L(PD.O(k + 1)), 1350, f'{P:.0f} pitch (param.)', fs=8)
    c = PD.O(2); u = PD.U(th)
    dim(ax, L(c - u * 0.5), L(c + u * 0.5), 260, 'panel 1000 x 105', fs=8)
    dim(ax, L(c), L(PD.pin(2, th)), -150, f'arm {PD.LEV*1000:.0f}', fs=8)
    dim(ax, (-1281, -2300), (0, -2300), 0, '1281 to inner-grid pipe', fs=7)
    dim(ax, (0, -3500), (1381, -3500), 0, '1381 to outer-grid pipe', fs=7)
    dim(ax, L(C0), L(C0) + [rc * 1000, 0], 0, f'crank r {rc*1000:.0f}', fs=7, toff=60)
    ax.text(*(L(C0) + [-700, 330]), f'gear motor axis\nx +{L(C0)[0]:.0f}, y {L(C0)[1]:.0f}\nrod {cc*1000:.0f} c-c', fontsize=8, ha='center', zorder=9)
    axs[0].text(-1600, 650, 'Panels hang on their EXISTING ceiling pivots (grey dot, panel centre). Per panel: 2 of her C-clamps on the\n'
                'top edge (r 150 / 450) + a 40x8 steel arm bolted through the clamps\' M10 flange holes, along the panel face,\n'
                f'out to a pin {PD.LEV*1000:.0f} mm from the axis. ONE tie bar (dark) joins the 5 pins beside the panels ->\n'
                'parallelogram: all panels always at the same angle. Red = crank + rod of the gear motor (black box).',
                fontsize=8, va='top', color=NOTE)
    axs[1].text(-1600, 650, f'mm; x from the partition line (+ east), y from the N wall. Pivot spacing is a PARAMETER (drawn {P:.0f};\n'
                'the tie bar is a slot profile, pins slide to any spacing). Grey = the 2 ceiling grids (pipes \u00d848 @ z 2723,\n'
                'nothing over the line). Red x = planned pulley hangers INSIDE the tie-bar band: move them east >= 0.3 m.',
                fontsize=8, va='top', color=NOTE)
    ox, oy = rep['pin_offset_x_mm'], rep['pin_offset_y_mm']
    axs[2].text(-1600, 650, f'Tie bar (and every pin) moves on a {PD.LEV*1000:.0f} mm circle: x +{ox[0]}..+{ox[1]}, y {oy[0]:+d}..{oy[1]:+d} mm.\n'
                f'It stays >= {rep["tie_bar_to_panels_min_mm"]} mm outside every panel at every angle. The crank turns ONE way and the\n'
                f'geometry itself stops at 40\u00b0 and 130\u00b0 (checked over a full turn: {rep["drive"]["theta"][0]:.1f}\u00b0..{rep["drive"]["theta"][1]:.1f}\u00b0).',
                fontsize=8, va='top', color=NOTE)
    fig.suptitle(f'Pinrose partition drive - TOP VIEW at 40\u00b0 / 85\u00b0 / 130\u00b0 (concept, mm, pivot spacing {P:.0f})', fontsize=17, weight='bold', y=0.995)
    fig.tight_layout(rect=(0, 0, 1, 0.975))
    p = os.path.join(OUT, '01_top_view_40_85_130.png'); fig.savefig(p, dpi=105); plt.close(fig); return p

def fig_elev():
    fig = plt.figure(figsize=(22, 17))
    ax = fig.add_axes([0.01, 0.40, 0.98, 0.56])
    th = 40.0
    H = lambda y: y * 1000          # looking WEST from the outer space: north on the right
    ax.add_patch(Rectangle((-6900, 2860), 7300, 110, fc='#e0e0e0', ec='k', hatch='//', lw=0.6)); ax.text(-6000, 2905, 'CEILING SLAB  z 2860', ha='center', fontsize=9)
    ax.add_patch(Rectangle((-6900, -90), 7300, 90, fc='#e0e0e0', ec='k', hatch='\\\\', lw=0.6)); ax.text(-6000, -50, 'FLOOR z 0 (nothing at the floor)', ha='center', fontsize=9, bbox=dict(fc='w', ec='none'))
    ax.add_patch(Rectangle((0, -90), 250, 3060, fc='#d0d0d0', ec='k', hatch='xx', lw=0.6)); ax.text(125, 1400, 'N wall', rotation=90, ha='center', va='center')
    ax.plot([-5171, -1028], [2723, 2723], color='#bbbbbb', lw=6, zorder=7, alpha=0.8)
    ax.text(-5100, 2610, 'outer-grid edge pipe \u00d848 @ z 2723 (1381 E of the line - IN FRONT of the tie bar in this view)', fontsize=8, color='#666')
    for k in range(5):
        y = PD.PIV_Y[k]; c = H(y); u = PD.U(th)
        half = abs(u[1]) * 513 + abs(PD.N(th)[1]) * 52.5
        ax.add_patch(Rectangle((c - half, 30), 2 * half, PD.PANEL_TOP * 1000 - 30, fc=CORK, ec='#7a5a3a', lw=1, zorder=2))
        ax.add_patch(Rectangle((c - 35, 2850), 70, 10, fc='#777', ec='k', lw=0.5, zorder=3))
        ax.plot([c, c], [0, 2860], color='k', lw=0.5, ls='-.', zorder=3)
        ax.text(c, 1500, str(k + 1), fontsize=15, weight='bold', ha='center', bbox=dict(boxstyle='circle', fc='w', ec='k'), zorder=5)
        for r in PD.CLAMPS_R:
            yy = H(y + u[1] * r); ax.add_patch(Rectangle((yy - 20, 2800), 40, 55, fc='#e3e6ea', ec='k', lw=0.5, zorder=4))
        a, b = H(y + u[1] * 0.10), H(PD.pin(k, th)[1]); ax.add_patch(Rectangle((min(a, b), 2805), abs(b - a), 40, fc=STEEL, ec='k', lw=0.4, zorder=5))
    p1, p5 = PD.pin(0, th), PD.pin(4, th)
    ax.add_patch(Rectangle((H(p5[1]) - 30, 2777), H(p1[1]) - H(p5[1]) + 60, 20, fc='#2b2b2b', ec='k', zorder=6))
    cy = H(C0[1])
    ax.add_patch(Rectangle((cy - 150, 2747), 300, 8, fc=STEEL, ec='k', zorder=6))
    ax.add_patch(Rectangle((cy - 70, 2580), 140, 167, fc='#202226', ec='k', zorder=6)); ax.add_patch(Rectangle((cy - 55, 2420), 110, 160, fc='#2e3136', ec='k', zorder=6))
    for dx in (-130, 130): ax.plot([cy + dx, cy + dx], [2755, 2860], color=STEEL, lw=2.5, zorder=6)
    ax.add_patch(Rectangle((cy - 20, 2757), rc * 1000 * 0.3 + 20, 8, fc=RED, ec='k', zorder=7))
    ax.text(cy + 120, 2450, 'gear motor\n(in the lit space,\nS of panel 5)', fontsize=8, ha='left')
    # height dims
    for x0, z0, z1, t in ((-6600, 0, 2860, 'floor-ceiling 2860'), (-6300, 30, PD.PANEL_TOP * 1000, f'panel z 30..{PD.PANEL_TOP*1000:.0f} (unchanged)')):
        ax.annotate('', xy=(x0, z1), xytext=(x0, z0), arrowprops=dict(arrowstyle='<|-|>', lw=0.7, mutation_scale=7))
        ax.text(x0 - 40, (z0 + z1) / 2, t, rotation=90, ha='right', va='center', fontsize=9)
    for k in range(4):
        dim(ax, (H(PD.PIV_Y[k + 1]), 3060), (H(PD.PIV_Y[k]), 3060), 0, f'{P:.0f}', fs=9)
    dim(ax, (H(PD.PIV_Y[0]), 3060), (0, 3060), 0, f'{-PD.PIV_Y[0]*1000:.0f}', fs=9)
    ax.annotate('top band: see the zoom below', xy=(H(PD.PIV_Y[1]), 2800), xytext=(-2900, 2150), fontsize=11, arrowprops=dict(arrowstyle='->', lw=0.8))
    ax.set_xlim(-6950, 450); ax.set_ylim(-120, 3200); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('SIDE ELEVATION looking west from the outer (lit) space, panels at 40\u00b0 - mm', fontsize=14, weight='bold')
    # zoom of the top band at one arm tip
    ax = fig.add_axes([0.03, 0.02, 0.94, 0.34])
    ax.add_patch(Rectangle((-120, 2860), 520, 18, fc='#e0e0e0', ec='k', hatch='//', lw=0.6))
    ax.add_patch(Rectangle((-120, 2650), 150, 200, fc=CORK, ec='#7a5a3a', lw=1, zorder=2)); ax.text(-45, 2700, 'panel\nend', ha='center', fontsize=8)
    ax.add_patch(Rectangle((-60, 2800), 40, 55, fc='#e3e6ea', ec='k', lw=0.5, zorder=4)); ax.text(-40, 2827, 'C', ha='center', fontsize=8, zorder=6)
    ax.add_patch(Rectangle((-110, 2805), 380, 40, fc=STEEL, ec='k', lw=0.6, zorder=5))
    ax.add_patch(Rectangle((230, 2797), 60, 8, fc=STEEL, ec='k', lw=0.6, zorder=5))
    ax.add_patch(Rectangle((200, 2777), 200, 20, fc='#2b2b2b', ec='k', zorder=6))
    ax.add_patch(Rectangle((255, 2760), 10, 50, fc='#bbb', ec='k', lw=0.5, zorder=7))
    ax.add_patch(Rectangle((150, 2767), 110, 8, fc='#e07060', ec='k', zorder=6))
    ax.add_patch(Circle((330, 2723), 24, fc='#cccccc', ec='k', zorder=3)); ax.text(330, 2675, 'grid pipe level\n(not under the bar)', fontsize=7, ha='center')
    items = [(2860, 'slab 2860'), (2855, 'clamp spine 2850-2855 (5 mm free)'), (2850, 'panel top 2850 (<= 10 mm gap)'),
             (2825, 'arm 40x8 on edge, z 2805-2845 (M10 at 2825 = clamp flange hole)'), (2801, 'pin lug 8 mm, 2797-2805'),
             (2787, 'tie bar alu slot profile 40x20, 2777-2797'), (2771, 'rod (only at panel 5 / drive), 2767-2775'), (2747, 'grid pipe top 2747')]
    for (z, t), zt in zip(items, np.linspace(2900, 2560, len(items))):
        ax.plot([400, 470, 500], [z, zt, zt], color='k', lw=0.4); ax.text(505, zt, t, fontsize=10, va='center')
    ax.plot([260, 260], [2740, 2880], color='k', lw=0.5, ls='-.'); ax.text(262, 2885, 'pin axis', fontsize=7)
    ax.set_xlim(-130, 1050); ax.set_ylim(2540, 2920); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('ZOOM: heights at an arm tip (true scale, mm)', fontsize=12, weight='bold')
    p = os.path.join(OUT, '02_side_elevation.png'); fig.savefig(p, dpi=105); plt.close(fig); return p

def clamp_sec(ax, ztop=2850):
    """her C-clamp across the 105 panel, spine on the top edge; fixed flange on the +N face (arm side, right)."""
    t, fl = 5, 50
    xr = 52.5; xl = 52.5 - 130          # fixed flange inner face on the +N face (x = +52.5), opening 130 -> screw flange at -77.5
    pts = [(xr + t, ztop - fl), (xr + t, ztop + t), (xl - t, ztop + t), (xl - t, ztop - fl), (xl, ztop - fl), (xl, ztop), (xr, ztop), (xr, ztop - fl)]
    ax.add_patch(MPoly(pts, closed=True, fc='#e3e6ea', ec='k', lw=0.8, zorder=5))
    zs = ztop - 25
    ax.add_patch(Rectangle((xl - 45, zs - 5), -xl + 45 - 52.5, 10, fc='#b0b5ba', ec='k', lw=0.5, zorder=4))
    ax.add_patch(MPoly([(-52.5, zs - 12), (-60, zs - 5), (-60, zs + 5), (-52.5, zs + 12)], closed=True, fc='#b0b5ba', ec='k', lw=0.5, zorder=5))
    ax.add_patch(Rectangle((xl - 13, zs - 9), 8, 18, fc='#b0b5ba', ec='k', lw=0.5, zorder=5)); ax.add_patch(Rectangle((xl - 40, zs - 9), 7, 18, fc='#b0b5ba', ec='k', lw=0.5, zorder=5))
    return xl, xr

def fig_detail():
    fig = plt.figure(figsize=(22, 13))
    ax = fig.add_axes([0.00, 0.28, 0.43, 0.68])
    ax.add_patch(Rectangle((-160, 2860), 420, 20, fc='#e0e0e0', ec='k', hatch='//', lw=0.6))
    ax.add_patch(Rectangle((-52.5, 2690), 105, 160, fc=CORK, ec='#7a5a3a', lw=1, zorder=2))
    for xx in (-52.5, 42.5): ax.add_patch(Rectangle((xx, 2690), 10, 160, fc=ALU, ec='k', lw=0.4, zorder=3))
    xl, xr = clamp_sec(ax)
    ax.add_patch(Rectangle((xr + 5, 2805), 8, 40, fc=STEEL, ec='k', lw=0.6, zorder=6))
    ax.add_patch(Rectangle((xr - 3, 2820), 30, 10, fc='#888', ec='k', lw=0.5, zorder=7)); ax.add_patch(Rectangle((xr + 13, 2816), 8, 18, fc='#888', ec='k', lw=0.5, zorder=7))
    ax.plot([0, 0], [2680, 2880], color='k', lw=0.5, ls='-.')
    dim(ax, (-52.5, 2705), (52.5, 2705), 0, '105 panel', fs=8)
    dim(ax, (xl, 2770), (xr, 2770), 0, '130 opening', fs=8)
    dim(ax, (xr + 30, 2800), (xr + 30, 2850), 0, '50', fs=8, toff=12)
    dim(ax, (-140, 2850), (-140, 2860), 0, '10', fs=8, toff=-14)
    dim(ax, (xl - 45, 2740), (-52.5, 2740), 0, 'screw side gap 25', fs=7)
    stack = [(2860, 'slab 2860'), (2855, 'spine 2850-2855'), (2850, 'panel top 2850'), (2825, 'M10 x 25 through the flange hole\n+ arm 40x8 (on edge) z 2805-2845'), (2805, 'flange tip 2800')]
    for (z, t), zt in zip(stack, (2890, 2862, 2834, 2790, 2745)):
        ax.plot([95, 160, 175], [z, zt, zt], color='k', lw=0.4); ax.text(178, zt, t, fontsize=9, va='center', bbox=dict(fc='w', ec='none', pad=0.3))
    ax.text(-155, 2675, '105 panel in a 99-123 clamp: 18 mm of screw travel left - fits, no packer needed.\n'
            'Throat check: flange 50 deep, swivel pad centre ~25 mm under the top edge -> the top\n'
            '~45 mm of BOTH faces must be flat frame (no rib / chamfer under the pad or the flange).\n'
            'The M8 spine hole stays free: the panel already turns on its own ceiling pivot.\n'
            'Fixed flange on the arm side; screw + pad on the other face.', fontsize=8.5, va='top')
    ax.set_xlim(-160, 470); ax.set_ylim(2580, 2900); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(a) SECTION through a clamp, across the panel (1:2)', fontsize=11, weight='bold')
    # (b) plan of one panel at 85 deg
    ax = fig.add_axes([0.43, 0.50, 0.56, 0.44])
    th = 85.0; k = 2; c = PD.O(k); u = PD.U(th); n = PD.N(th)
    R = np.array([[u[0], n[0]], [u[1], n[1]]])     # draw in the panel frame: along = u, across = n
    pr = lambda p: (np.linalg.solve(R, np.asarray(p) - c)) * 1000
    ax.add_patch(Rectangle((-513, -52.5), 1026, 105, fc=CORK, ec='#7a5a3a', lw=1))
    for r in PD.CLAMPS_R:
        ax.add_patch(Rectangle((r * 1000 - 20, -82.5), 40, 140, fc='#e3e6ea', ec='k', lw=0.5, zorder=4))
        ax.add_patch(Rectangle((r * 1000 - 5, -125), 10, 45, fc='#b0b5ba', ec='k', lw=0.4, zorder=4))
    a = PD.ARM_N * 1000
    ax.add_patch(Rectangle((100, a - 4), PD.LEV * 1000 - 100 + 30, 8, fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Circle((PD.LEV * 1000, a), 14, fc='w', ec='k', zorder=7)); ax.add_patch(Circle((0, 0), 22, fc='#777', ec='k', zorder=6))
    ax.text(0, -90, 'existing\nceiling pivot', ha='center', va='top', fontsize=8)
    dim(ax, (0, 140), (150, 140), 0, '150', fs=8); dim(ax, (150, 140), (450, 140), 0, '300', fs=8); dim(ax, (0, 210), (PD.LEV * 1000, 210), 0, f'{PD.LEV*1000:.0f} pin', fs=8)
    dim(ax, (-513, -170), (513, -170), 0, '1000 + edge profiles', fs=8)
    dim(ax, (PD.LEV * 1000 + 60, 0), (PD.LEV * 1000 + 60, a), 0, f'{a:.1f}', fs=7, toff=-30)
    ax.text(560, -110, 'pin \u00d812 (M12 shoulder bolt) in a 60x40x8 lug\nwelded under the arm tip; tie bar pin block\nslides in the profile slot (2 x M6 T-nuts)', fontsize=8)
    ax.set_xlim(-560, 1050); ax.set_ylim(-260, 280); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(b) PLAN of one panel top (panel frame): 2 clamps + arm + pin (1:5)', fontsize=11, weight='bold')
    # (c) tie bar with sliding pin blocks
    ax = fig.add_axes([0.43, 0.30, 0.56, 0.17])
    Lt = rep['tie_bar']['len_mm']
    ax.add_patch(Rectangle((0, 0), Lt, 40, fc='#bfc3c8', ec='k')); ax.plot([0, Lt], [20, 20], color='k', lw=0.6, ls='--')
    for i in range(5):
        x = 30 + i * P; ax.add_patch(Rectangle((x - 30, -4), 60, 48, fc=STEEL, ec='k', alpha=0.8)); ax.add_patch(Circle((x, 20), 7, fc='w', ec='k'))
    for i in range(4): dim(ax, (30 + i * P, 55), (30 + (i + 1) * P, 55), 0, f'{P:.0f} (any)', fs=8)
    dim(ax, (0, -25), (Lt, -25), 0, f'tie bar {Lt:.0f} (+ the drive bracket at the S end)', fs=8)
    ax.set_xlim(-200, Lt + 300); ax.set_ylim(-80, 110); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('(c) TIE BAR: aluminium slot profile 40x20 (slot 8); 5 pin blocks slide to the real pivot spacing, then lock', fontsize=11, weight='bold')
    ax = fig.add_axes([0.43, 0.02, 0.56, 0.25]); ax.axis('off')
    cf = rep['clamp_force_N']
    ax.text(0, 1, f"Forces: peak arm-tip force {cf['arm_tip']} N (panel 5 channels, the biggest load). The arm is bolted to 2 clamps 300 mm apart, so the\n"
            f"clamps see {cf['outer']} N (outer) / {cf['inner']} N (inner) on the face: friction + flange bearing on the frame, fine for one M10 swivel pad each.\n"
            f"Existing ceiling pivot gets ~{rep['existing_pivot_side_load_N']} N sideways (ask: is it rated for that?).\n"
            f"Tie bar: max {rep['tie_bar']['F_max_N']} N push/pull; the 40x20 profile buckles at > 5 kN over {P:.0f} mm -> safety factor > 30.\n"
            "Ends: round the arm tips R20 and cap the tie-bar ends; everything moving is above 2.75 m (out of reach).",
            fontsize=10, va='top')
    fig.suptitle('Pinrose partition drive - CLAMP + ARM + TIE BAR detail (her C-clamp on the top edge), mm', fontsize=16, weight='bold')
    p = os.path.join(OUT, '03_detail_clamp_arm.png'); fig.savefig(p, dpi=105); plt.close(fig); return p

def fig_motor():
    fig = plt.figure(figsize=(22, 12))
    ax = fig.add_axes([0.01, 0.04, 0.46, 0.88])
    site(ax); draw_state(ax, 85)
    for th in (40, 130):
        p5 = PD.pin(4, th); t = PD.tab(th)
        ax.add_patch(MPoly(L(np.array([p5, t, p5 + [0, 0.40]])), closed=True, fc='none', ec=COL[th], lw=1.3, ls='--', zorder=6))
        i = psi_for(th); ax.plot(*zip(L(C0), L(sw['C'][i])), color=COL[th], lw=1.5, ls='--'); ax.plot(*zip(L(sw['C'][i]), L(sw['B'][i])), color=COL[th], lw=1.2, ls='--')
    tabs = L(np.array([PD.tab(t) for t in np.linspace(40, 130, 46)])); ax.plot(tabs[:, 0], tabs[:, 1], color=RED, lw=0.8, ls=':')
    dim(ax, L(PD.pin(4, 85)), L(PD.tab(85)), 120, f'{PD.TAB_OFF[0]*1000:.0f}', fs=8)
    dim(ax, L(PD.O(4)), L(C0), -150, f'{np.linalg.norm(C0 - PD.O(4))*1000:.0f}', fs=8)
    dim(ax, L(C0), L(C0) + [0, rc * 1000], 300, f'crank r {rc*1000:.0f}', fs=8)
    ax.text(*(L(C0) + [-120, -680]), f'motor axis +{L(C0)[0]:.0f} / {L(C0)[1]:.0f}\ncrank disc {rep["drive"]["crank_disc_to_pier_mm"]} mm from\nthe pier/foyer wall', fontsize=8, ha='center')
    ax.set_xlim(-900, 2000); ax.set_ylim(-7000, -3300); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('PLAN of the drive corner (S end, lit side): 85\u00b0 solid, 40\u00b0 / 130\u00b0 dashed', fontsize=12, weight='bold')
    ax = fig.add_axes([0.50, 0.36, 0.49, 0.56])
    ax.add_patch(Rectangle((-650, 2860), 1500, 25, fc='#e0e0e0', ec='k', hatch='//', lw=0.6))
    ax.add_patch(Rectangle((-200, 2747), 400, 8, fc=STEEL, ec='k'))
    for dx in (-180, 180): ax.add_patch(Rectangle((dx - 6, 2755), 12, 105, fc=STEEL, ec='k'))
    ax.add_patch(Rectangle((-70, 2580), 140, 167, fc='#202226', ec='k')); ax.add_patch(Rectangle((-55, 2420), 110, 160, fc='#2e3136', ec='k'))
    ax.text(0, 2660, 'worm\ngearbox', color='w', ha='center', fontsize=8); ax.text(0, 2500, '24 V DC\nmotor', color='w', ha='center', fontsize=8)
    ax.add_patch(Rectangle((-30, 2755), 60, 2, fc='#c9a227', ec='k'))
    ax.add_patch(Rectangle((-15, 2757), rc * 1000 + 15, 8, fc=RED, ec='k'))
    ax.add_patch(Rectangle((rc * 1000 - 10, 2767), 330, 8, fc='#e07060', ec='k')); ax.text(rc * 1000 + 160, 2740, f'rod {cc*1000:.0f} c-c ->', fontsize=8, ha='center')
    ax.plot([0, 0], [2400, 2880], color='k', lw=0.5, ls='-.')
    dim(ax, (0, 2800), (rc * 1000, 2800), 0, f'crank r {rc*1000:.0f} (40x10 flat)', fs=8)
    items = [(2860, 'slab 2860: 2 x M10 anchors + drop rods / angle legs'), (2771, 'rod 2767-2775 (spring-overload link)'), (2761, 'crank 2757-2765'),
             (2756, 'slip clutch hub on the output shaft'), (2751, 'motor plate 400x250x8, z 2747-2755'), (2420, 'motor bottom ~2420 (> 2.4 m: out of reach)')]
    for (z, t), zt in zip(items, np.linspace(2900, 2430, len(items))):
        ax.plot([560, 600, 620], [z, zt, zt], color='k', lw=0.4); ax.text(625, zt, t, fontsize=8.5, va='center')
    ax.set_xlim(-660, 1300); ax.set_ylim(2380, 2920); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('MOTOR MOUNT - elevation (1:5)', fontsize=12, weight='bold')
    ax = fig.add_axes([0.50, 0.02, 0.49, 0.32]); ax.axis('off'); m = rep['motor']
    ax.text(0, 1, f"Gear motor: 24 V DC + self-locking worm reducer, 1 rpm output (one turn = 40\u2192130\u219240 in 60 s = 90\u00b0 in 30 s).\n"
            f"Needed {m['T_nominal']} N\u00b7m at the crank (peak, estimated loads) -> choose >= {m['T_rated_min']} N\u00b7m rated, ~{m['P_out_W']:.0f} W out\n"
            "(e.g. 24 V 60-120 W brushed motor on a double worm gearbox, NMRV 030/050 class, i ~1:1500-1:3000, keyed shaft \u00d820-25).\n"
            "Power: 24 V PSU + ON/OFF key switch + mushroom E-STOP on the wall at the N end of the partition (inner side, 1.2 m high);\n"
            "optional PWM speed knob. No limit switches, no programming: the linkage reverses softly by itself.\n"
            f"Hung from the slab here (the outer grid's nearest pipes are {min(rep['drive']['C0_to_outer_pipes_mm'])} mm away; a Unistrut from the diagonal\n"
            "pipe with 2 \u00d848 swivel couplers + drop rods is the alternative if she wants it on the grid).\n"
            "Safety chain: slip clutch on the crank (backup) + spring-overload link in the rod (main force limit, see README).",
            fontsize=10, va='top')
    fig.suptitle('Pinrose partition drive - MOTOR MOUNT + crank/rod (mm)', fontsize=16, weight='bold')
    p = os.path.join(OUT, '04_motor_mount.png'); fig.savefig(p, dpi=105); plt.close(fig); return p

def fig_calc():
    import json
    d = json.load(open(os.path.join(OUT, '_calc.json')))
    fig, axs = plt.subplots(1, 3, figsize=(21, 6.5))
    psi = np.degrees(sw['psi']); tsec = psi / 6.0
    ax = axs[0]; ax.plot(tsec, sw['th'], color=COL[85], lw=2); ax.set_xlabel('time (s) at 1 rpm')
    ax.set_ylabel('panel angle to the line (deg)'); ax.axhline(40, color='k', lw=0.5, ls=':'); ax.axhline(130, color='k', lw=0.5, ls=':')
    ax.set_title('Motion: 30 s each way, soft stop at 40\u00b0 and 130\u00b0', fontsize=11); ax.grid(alpha=0.3)
    ax = axs[1]; ax.plot(tsec, np.degrees(sw['dth'] * 2 * math.pi / 60), color=RED, lw=2)
    ax.set_xlabel('time (s)'); ax.set_ylabel('panel speed (deg/s)'); ax.grid(alpha=0.3)
    ax.set_title(f'Speed: peak {rep["safety"]["edge_speed_peak_mm_s"]:.0f} mm/s at the panel edge, avg {rep["safety"]["edge_speed_avg_mm_s"]:.0f}', fontsize=11)
    ax = axs[2]; Ld = rep['loads']; tq = rep['torque_Nm']
    names = [f'panel 1\n{Ld["1"]["what"]}\n{Ld["1"]["kg_per_cable"]:.0f} kg x2', f'panel 2\n{Ld["2"]["what"]}\n{Ld["2"]["kg_per_cable"]:.0f} kg x2',
             f'panel 4\n{Ld["4"]["what"]}\n{Ld["4"]["kg_per_cable"]:.0f} kg x2', 'panel 5\n2 channels\n(pencil drag)', 'pivots\n(5)']
    vals = [Ld['1']['peak_Nm'], Ld['2']['peak_Nm'], Ld['4']['peak_Nm'], tq['panel5_channels'], tq['pivot_friction_all']]
    ax.bar(range(5), vals, color=[COL[85]] * 3 + ['#888', '#bbb']); ax.set_xticks(range(5)); ax.set_xticklabels(names, fontsize=8)
    for i, v in enumerate(vals): ax.text(i, v + 0.8, f'{v:.1f}', ha='center', fontsize=9)
    ax.set_ylabel('peak torque at the panel (N\u00b7m)'); ax.grid(alpha=0.3, axis='y')
    ax.set_title(f'Loads: {tq["sum_of_peaks"]:.0f} N\u00b7m total -> {rep["motor"]["T_nominal"]} N\u00b7m at the crank', fontsize=11)
    fig.suptitle('Pinrose partition drive - motion + load calculation', fontsize=15, weight='bold')
    fig.tight_layout(); p = os.path.join(OUT, '05_motion_and_loads.png'); fig.savefig(p, dpi=105); plt.close(fig); return p

if __name__ == '__main__':
    for f in (fig_top, fig_elev, fig_detail, fig_motor, fig_calc): print(f())
