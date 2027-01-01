# Fabrication drawings for the Pinrose partition drive v3 -> cad/out_partition_drive/v3_fab/*.png + one multi-page PDF.
# All geometry/numbers come from partition_drive_v3_fab.py (which extends partition_drive_v2.py); BOM/joints from
# partition_drive_v3_bom.py. Run: <cad venv>/bin/python cad/partition_drive_v3_fab_draw.py
import math, os, sys, textwrap, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle, FancyBboxPatch, Arc
import partition_drive_v3_fab as V
import partition_drive_v3_bom as BM
PD = V.PD

for fp in ('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',):
    if os.path.exists(fp):
        font_manager.fontManager.addfont(fp)
        plt.rcParams['font.family'] = ['Arial', font_manager.FontProperties(fname=fp).get_name(), 'DejaVu Sans']   # Arial bold; fallback for Hebrew / symbols
try:
    from bidi.algorithm import get_display
except ImportError:                      # python-bidi lives in the scratch pylib on this Mac
    sys.path.insert(0, os.path.expanduser('~/.hermes/profiles/cad-executor/cache/scratch/pylib'))
    try:
        from bidi.algorithm import get_display
    except ImportError:
        get_display = None
def he(s):
    # matplotlib >= 3.10 lays out RTL text itself (libraqm); only older versions need python-bidi reordering
    if tuple(int(v) for v in matplotlib.__version__.split('.')[:2]) >= (3, 10): return s
    return get_display(s) if get_display else s

OUT = V.OUT
rep, F = V.analyse()
json.dump(rep, open(os.path.join(OUT, '_calc_v3.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
YS = V.YS; T0, T1 = V.T0, V.T1; LK = rep['links']; ST = rep['states']; CL = rep['clear']; LD = rep['loads']; SF = rep['safety']; Z = V.Z
A3 = (16.54, 11.69); DPI = 130
STEEL = '#55595f'; CORK = '#c8a27a'; RED = '#c0392b'; BLUE = '#1f5fa8'; ORANGE = '#e67e22'; GREEN = '#1e8449'; CLAMPC = '#e3e6ea'; GRID = '#c8c8c8'
PAGES = []
NSHEETS = 12

def Lm(p):
    p = np.asarray(p, float)
    if p.ndim == 1: return np.array([(p[0] - PD.LINE_X) * 1000, p[1] * 1000])
    return np.c_[(p[:, 0] - PD.LINE_X) * 1000, p[:, 1] * 1000]
def poly(ax, P, **kw): ax.add_patch(MPoly(Lm(np.array(P.exterior.coords)), closed=True, **kw))

def dim(ax, a, b, off, text, fs=7.5, col='k', toff=0, lw=0.6):
    a = np.array(a, float); b = np.array(b, float); d = b - a; L = np.linalg.norm(d)
    if L < 1e-9: return
    n = np.array([-d[1], d[0]]) / L; a2, b2 = a + n * off, b + n * off
    ax.plot([a[0], a2[0]], [a[1], a2[1]], color=col, lw=0.35); ax.plot([b[0], b2[0]], [b[1], b2[1]], color=col, lw=0.35)
    ax.annotate('', xy=b2, xytext=a2, arrowprops=dict(arrowstyle='<|-|>', color=col, lw=lw, mutation_scale=6, shrinkA=0, shrinkB=0))
    m = (a2 + b2) / 2 + n * toff; ang = math.degrees(math.atan2(d[1], d[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    ax.text(m[0], m[1], text, fontsize=fs, ha='center', va='center', rotation=ang, color=col, bbox=dict(fc='white', ec='none', pad=0.3, alpha=0.9), zorder=40)

def note(ax, xy, xyt, text, fs=7.5, col='k', ha='left'):
    ax.annotate(text, xy=xy, xytext=xyt, fontsize=fs, color=col, ha=ha, va='center', zorder=45,
                arrowprops=dict(arrowstyle='-', lw=0.5, color=col, shrinkA=0, shrinkB=1), bbox=dict(fc='white', ec='none', pad=0.2, alpha=0.85))

def sheet(title, n):
    fig = plt.figure(figsize=A3)
    fig.text(0.012, 0.975, title, fontsize=15, weight='bold', va='top')
    fig.add_artist(Rectangle((0.005, 0.005), 0.99, 0.99, transform=fig.transFigure, fill=False, lw=1.2))
    fig.add_artist(Rectangle((0.74, 0.005), 0.255, 0.045, transform=fig.transFigure, fill=False, lw=0.8))
    fig.text(0.745, 0.037, 'Eily Levi - Pinrose partition drive v3  FABRICATION', fontsize=8.5, weight='bold')
    fig.text(0.745, 0.016, f'sheet {n}/{NSHEETS}  |  all dims mm, angles deg  |  2027-01-01  |  cad/partition_drive_v3_fab.py', fontsize=7)
    return fig

def save(fig, name):
    p = os.path.join(OUT, name); fig.savefig(p, dpi=DPI); PAGES.append(fig); print(p); return p

def ground(ax, xy, s=60, col='k'):
    x, y = xy
    ax.add_patch(MPoly([(x, y), (x - s * 0.6, y - s), (x + s * 0.6, y - s)], closed=True, fc=col, ec=col, zorder=50))
    for k in range(5): ax.plot([x - s * 0.8 + k * s * 0.4, x - s * 0.8 + k * s * 0.4 - s * 0.3], [y - s * 1.05, y - s * 1.35], color=col, lw=0.8, zorder=50)

JCOL = {'plain': BLUE, 'rodend': RED, 'slip': ORANGE, 'rigid': '#444'}
def jmark(ax, xy, kind, r=30, lab=None, off=(60, 60), fs=8):
    c = JCOL[kind]
    if kind == 'rigid': ax.add_patch(Rectangle((xy[0] - r * 0.6, xy[1] - r * 0.6), r * 1.2, r * 1.2, fc=c, ec='k', zorder=52))
    else: ax.add_patch(Circle(xy, r, fc='white', ec=c, lw=2.2, zorder=52)); ax.add_patch(Circle(xy, r * 0.35, fc=c, ec=c, zorder=53))
    if lab: ax.text(xy[0] + off[0], xy[1] + off[1], lab, fontsize=fs, weight='bold', color=c, zorder=55, bbox=dict(fc='white', ec=c, lw=0.6, pad=0.15, boxstyle='round'))

# ---------------------------------------------------------------- plan drawing of the whole mechanism
def draw_site(ax):
    ax.plot([-2300, 1300], [0, 0], color='k', lw=4, zorder=2); ax.text(900, 60, 'N wall', fontsize=8)
    ax.add_patch(MPoly(Lm(np.array(PD.PIER_PTS)), closed=True, fc='#888', ec='k', hatch='xx', zorder=2))
    ax.plot([0, 0], [0, -5196], color='k', lw=0.6, ls='-.', zorder=2); ax.text(15, -5150, 'partition line x 8.525', fontsize=6.5, rotation=90, va='bottom')
    for a, b in PD.DARK_PIPES + PD.LIT_PIPES:
        P = Lm(np.array([a, b])); ax.plot(P[:, 0], P[:, 1], color=GRID, lw=4, solid_capstyle='round', zorder=1)
    for y in YS: ax.add_patch(Circle(Lm(PD.O(y)), PD.HALF * 1000, fc='none', ec='#d8d8d8', lw=0.5, ls=':', zorder=1))

def draw_mech(ax, t, i=None, alpha=1.0, joints=True, labels=False):
    for k, y in enumerate(YS):
        poly(ax, PD.rect(y, t), fc=CORK, ec='#7a5a3a', lw=0.8, alpha=alpha, zorder=3)
        poly(ax, V.clamp_poly(y, t), fc=CLAMPC, ec='k', lw=0.3, alpha=alpha, zorder=5)
        poly(ax, V.plate_poly(y, t), fc=STEEL, ec='k', lw=0.3, alpha=alpha, zorder=6)
        poly(ax, V.arm_poly(y, t), fc='#7d838a', ec='k', lw=0.4, alpha=alpha, zorder=7)
        poly(ax, V.pinplate_poly(y, t), fc='#9aa0a6', ec='k', lw=0.3, alpha=alpha, zorder=6)
        ax.text(*(Lm(PD.O(y)) + [120, 70]), str(k + 1), fontsize=9, weight='bold', zorder=9, bbox=dict(boxstyle='circle', fc='w', ec='k', lw=0.5))
        if joints:
            ground(ax, Lm(PD.O(y)), s=40); jmark(ax, Lm(V.pin(y, t)), 'plain', r=22)
    poly(ax, V.tie_poly(t), fc='#2b2b2b', ec='k', lw=0.3, alpha=0.9 * alpha, zorder=5)
    mem, tip, bp = F.tab_polys(t)
    for m in mem: poly(ax, m, fc='#3b3b3b', ec='k', lw=0.3, alpha=alpha, zorder=5)
    if i is None: i = F.idx(t)
    C = F.sw['C'][i]; B = F.sw['B'][i]
    ax.plot(*zip(Lm(F.C0), Lm(C)), color=ORANGE, lw=4, zorder=8, alpha=alpha, solid_capstyle='round')
    ax.plot(*zip(Lm(C), Lm(B)), color=RED, lw=2.2, zorder=8, alpha=alpha)
    ax.add_patch(Circle(Lm(F.C0), F.d.r * 1000, fc='none', ec=ORANGE, lw=0.6, ls='--', zorder=4))
    c = Lm(F.C0)
    ax.add_patch(Rectangle(c + [-90, -100], 160, 200, fc='#202226', ec='k', alpha=0.9, zorder=7))
    ax.add_patch(Rectangle(c + [-60, 100], 120, 300, fc='#2e3136', ec='k', alpha=0.9, zorder=7))
    ax.add_patch(Rectangle(Lm([V.PIPE_X - 0.074, F.C0[1] - 0.15]), 10, 300, fc=STEEL, ec='k', zorder=7))
    if joints:
        ground(ax, c, s=45); jmark(ax, c, 'slip', r=24); jmark(ax, Lm(C), 'rodend', r=24); jmark(ax, Lm(B), 'rodend', r=24)
        ground(ax, Lm([V.PIPE_X, F.C0[1] + 0.11]), s=35); ground(ax, Lm([V.PIPE_X, F.C0[1] - 0.11]), s=35)
    if labels:
        y3 = YS[2]
        jmark(ax, Lm(V.pin(y3, t)), 'plain', r=22, lab='J2 x5', off=(-330, 90))
        jmark(ax, Lm(B), 'rodend', r=24, lab='J5', off=(-200, -140)); jmark(ax, Lm(C), 'rodend', r=24, lab='J6', off=(-220, 80))
        jmark(ax, c, 'slip', r=24, lab='G2 + J7', off=(80, -170))
        ax.text(*(Lm(PD.O(YS[4])) + [80, -160]), 'G1 x5', fontsize=8, weight='bold', bbox=dict(fc='w', ec='k', lw=0.6, boxstyle='round', pad=0.15))
        ax.text(*(Lm([V.PIPE_X, F.C0[1]]) + [60, 250]), 'G3 x2', fontsize=8, weight='bold', bbox=dict(fc='w', ec='k', lw=0.6, boxstyle='round', pad=0.15))
    return C, B

def legend_joints(fig, x=0.012, y=0.115):
    ax = fig.add_axes([x, y - 0.09, 0.42, 0.1]); ax.set_xlim(0, 100); ax.set_ylim(0, 24); ax.axis('off')
    ground(ax, (3, 20), s=3); ax.text(6, 19, 'FIXED pivot / ground (G1 existing ceiling pivots, G2 crank axis, G3 pipe clamps)', fontsize=8, va='center')
    for k, (kind, t) in enumerate((('plain', 'MOVING joint - PLAIN bronze bushing pair + shoulder screw (J2)'), ('rodend', 'MOVING joint - ROD END, spherical (J5 SAL 10 E, J6 SA 10 E)'),
                                   ('slip', 'SLIP joint - torque limiter Tsubaki TL500-1 on the gearbox shaft (J7)'))):
        c = JCOL[kind]; ax.add_patch(Circle((3, 14 - k * 5), 1.6, fc='w', ec=c, lw=2)); ax.add_patch(Circle((3, 14 - k * 5), 0.6, fc=c, ec=c)); ax.text(6, 14 - k * 5, t, fontsize=8, va='center')

def sheet1():
    fig = sheet('1  GENERAL ARRANGEMENT - top view at 50 / 90 / 130 deg (dark side, whole mechanism W of the panels)', 1)
    views = [('50', T0, True), ('90 opening', 90, True), ('130', T1, True)]
    for j, (key, th, up) in enumerate(views):
        ax = fig.add_axes([0.005 + j * 0.33, 0.13, 0.325, 0.8]); draw_site(ax)
        i = F.idx(th, up); C, B = draw_mech(ax, float(F.sw['th'][i]), i=i, labels=(j == 1))
        s = ST[key]
        ax.set_title(f'{s["theta"]:.1f}\u00b0 to the line   (crank \u03c8 {s["psi_deg_from_north"]:.0f}\u00b0 from N)', fontsize=11, weight='bold', color=[RED, BLUE, GREEN][j])
        ax.text(-2250, -5600, f'arm bearing {s["arm_bearing_deg"]:.0f}\u00b0 (arm/tie-bar angle {s["arm_to_tiebar_deg"]:.0f}\u00b0)\nrod bearing {s["rod_bearing_deg"]:.1f}\u00b0, rod/crank {s["rod_to_crank_deg"]:.0f}\u00b0\n'
                f'transmission angle {s["transmission_angle_deg"]:.0f}\u00b0   d\u03b8/d\u03c8 {s["dth_dpsi"]:.2f}\npin 1 at ({s["pin1_local_mm"][0]}, {s["pin1_local_mm"][1]})  B ({s["B_local_mm"][0]}, {s["B_local_mm"][1]})  C ({s["C_local_mm"][0]}, {s["C_local_mm"][1]})',
                fontsize=7.5, va='top', family=plt.rcParams['font.family'])
        ax.set_xlim(-2350, 1300); ax.set_ylim(-6100, 350); ax.set_aspect('equal'); ax.axis('off')
        if j == 1:
            t = float(F.sw['th'][i])
            for k in range(4): dim(ax, (700, YS[k] * 1000), (700, YS[k + 1] * 1000), 0, f'{(YS[k]-YS[k+1])*1000:.0f}')
            dim(ax, (700, 0), (700, YS[0] * 1000), 0, f'{-YS[0]*1000:.0f}')
            y = YS[3]; dim(ax, Lm(PD.O(y)), Lm(PD.O(y) - PD.U(t) * V.R_PIN), 150, 'R 750 + 85.5 off', fs=7)
            x = V.tie_x(t); dim(ax, Lm([x, -0.2]), Lm([F.sw['B'][i][0], -0.2]), 0, f'tab {LK["tab"]["reach_W_of_tiebar_mm"]:.0f}', fs=7)
            dim(ax, Lm(F.C0), Lm(C), -90, f'crank {LK["crank_mm"]:.1f}', fs=7); dim(ax, Lm(C), Lm(B), 110, f'rod {LK["rod_cc_mm"]:.1f} c-c', fs=7)
            dim(ax, (Lm(F.C0)[0], 0), Lm(F.C0), 120, f'{-LK["C0_local_mm"][1]:.0f}', fs=7); dim(ax, (0, -5350), (Lm(F.C0)[0], -5350), 0, f'crank axis {-LK["C0_local_mm"][0]:.0f} W of the line', fs=7)
    legend_joints(fig)
    fig.text(0.44, 0.125, f'Tie bar = parallelogram: the 5 pins stay {V.TIE_OFF*1000:.0f} mm E of the bar and keep the panels parallel. The tab is rigid on the bar, so its tip B moves on a\n'
             f'circle R {LK["arm_effective_mm"]} around a virtual centre (x {LK["virtual_rocker_centre_local_mm"][0]:.0f}, y {LK["virtual_rocker_centre_local_mm"][1]:.0f}). Crank-rocker: 1 crank turn = 50\u2192130\u219250 in 60 s, soft stops, no switches.\n'
             f'Clearances over the full turn: tie bar \u2192 panels {CL["tie_bar->panels"]}, tab \u2192 panels {CL["tab->panels"]}, rod \u2192 panels {CL["rod->panels"]}, arm \u2192 other panels {CL["arm/plate/clamp->other panels"]},\n'
             f'tie bar \u2192 N wall {CL["tie_bar->N_wall"]} / pier {CL["tie_bar->pier"]}. Local coords: x from the partition line (W = \u2212), y from the N wall (S = \u2212).', fontsize=7.6, va='top')
    return save(fig, '01_GA_top_50_90_130.png')

def wrap(s, w): return '\n'.join(textwrap.wrap(str(s), w))

def table(ax, rows, cols, widths, fs=7.5, wraps=None, hdr='#dde3ea', row_h=None):
    if wraps: rows = [[wrap(c, w) if w else c for c, w in zip(r, wraps)] for r in rows]
    tb = ax.table(cellText=rows, colLabels=cols, colWidths=widths, loc='upper center', cellLoc='left')
    tb.auto_set_font_size(False); tb.set_fontsize(fs)
    for (r, c), cell in tb.get_celld().items():
        cell.set_linewidth(0.4)
        if r == 0: cell.set_facecolor(hdr); cell.set_text_props(weight='bold')
        else:
            nl = max(str(x).count('\n') for x in rows[r - 1]) + 1; cell.set_height((row_h or 0.022) * nl + 0.006)
    return tb

def sheet2():
    fig = sheet('2  LINKS (lengths, hole-to-hole, angles at 50 / 90 / 130) and JOINTS (fixed vs moving, bearing type + part number, why)', 2)
    ax = fig.add_axes([0.01, 0.50, 0.98, 0.42]); ax.axis('off')
    s50, s90, s130, s90b = ST['50'], ST['90 opening'], ST['130'], ST['90 closing']
    rows = [
        ['M1 arm x5', 'panel axis \u2192 pin: 750 along the panel + 85.5 off its centre plane (effective 754.9, 6.5\u00b0)', f'{s50["arm_bearing_deg"]:.0f}\u00b0', f'{s90["arm_bearing_deg"]:.0f}\u00b0', f'{s130["arm_bearing_deg"]:.0f}\u00b0', 'same as the panel; arm/tie-bar angle = panel angle 50 \u2192 90 \u2192 130'],
        ['M3 tie bar', f'hole pitch {" / ".join(str(v) for v in LK["tie_bar_hole_spacing_mm"])} (= pivot pitch), length {LK["tie_bar_len_mm"]}', '0\u00b0 (N-S)', '0\u00b0', '0\u00b0', 'translates only (never turns), 50 W of the pins'],
        ['M4 tab', f'tip B {LK["tab"]["reach_W_of_tiebar_mm"]:.0f} W of the bar, base 500 at {LK["tab"]["base_y_from_pin1_mm"][0]:.0f} / {LK["tab"]["base_y_from_pin1_mm"][1]:.0f} from pin 1, diagonals {LK["tab"]["diag_len_mm"]:.0f}', '-90\u00b0 (W)', '-90\u00b0', '-90\u00b0', f'rigid on the bar, included angle {LK["tab"]["included_angle_deg"]:.0f}\u00b0'],
        ['M6 rod', f'{LK["rod_cc_mm"]:.1f} c-c (rod ends), adjust \u00b110', f'{s50["rod_bearing_deg"]:.1f}\u00b0', f'{s90["rod_bearing_deg"]:.1f}\u00b0 / {s90b["rod_bearing_deg"]:.1f}\u00b0', f'{s130["rod_bearing_deg"]:.1f}\u00b0',
         f'rod/tab {s50["rod_to_tab_axis_deg"]:.0f} / {s90["rod_to_tab_axis_deg"]:.0f} / {s130["rod_to_tab_axis_deg"]:.0f}\u00b0; transmission {s50["transmission_angle_deg"]:.0f} / {s90["transmission_angle_deg"]:.0f} / {s130["transmission_angle_deg"]:.0f}\u00b0 (min {rep["transmission"]["min_overall_deg"]:.0f})'],
        ['M5 crank', f'{LK["crank_mm"]:.1f} c-c (gearbox axis \u2192 pin C)', f'\u03c8 {s50["psi_deg_from_north"]:.0f}\u00b0', f'\u03c8 {s90["psi_deg_from_north"]:.0f}\u00b0 / {s90b["psi_deg_from_north"]:.0f}\u00b0', f'\u03c8 {s130["psi_deg_from_north"]:.0f}\u00b0',
         f'rod/crank 180\u00b0 at 50 and 0\u00b0 at 130 (dead points = soft stops); {s90["rod_to_crank_deg"]:.0f}\u00b0 at 90'],
        ['ground', f'crank axis x {LK["C0_local_mm"][0]:.0f}, y {LK["C0_local_mm"][1]:.0f} (130 W of the pipe x 7.244)', '', '', '', 'bracket hung from the grid pipe'],
    ]
    table(ax, rows, ['link', 'length / hole-to-hole (mm)', 'at 50\u00b0', 'at 90\u00b0 (open / close)', 'at 130\u00b0', 'notes'], [0.07, 0.33, 0.07, 0.11, 0.07, 0.35],
          fs=8.5, wraps=[None, 70, None, None, None, 75], row_h=0.05)
    tt = lambda k: (ST[k]['crank_time_s'] - ST['50']['crank_time_s']) % 60
    ax.text(0, 1.02, f'Plan angles = bearing from NORTH (0\u00b0 N, +90\u00b0 E, \u221290\u00b0 W). \u03c8 = crank direction. Time from 50\u00b0 at 1 rpm: 90\u2191 at {tt("90 opening"):.1f} s, 130\u00b0 at {tt("130"):.1f} s, '
            f'90\u2193 at {tt("90 closing"):.1f} s, back at 50\u00b0 at 60 s.', fontsize=8.5, transform=ax.transAxes)
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.42]); ax.axis('off')
    rows = [list(j[:7]) + [j[7]] for j in BM.JOINTS]
    tb = table(ax, rows, ['id', 'between', 'FIXED / MOVING', 'motion', 'type', 'part number', 'qty', 'why'], [0.03, 0.11, 0.11, 0.09, 0.13, 0.18, 0.03, 0.32],
               fs=7.5, wraps=[None, 22, 22, 18, 26, 36, None, 72], row_h=0.03)
    for (r, c), cell in tb.get_celld().items():
        if r > 0 and c == 2:
            t = rows[r - 1][2]; cell.set_facecolor('#f4d6d6' if t.startswith('MOVING') else ('#fbe3c8' if t.startswith('SLIP') else ('#d9e6f5' if t.startswith('FIXED') else '#eeeeee')))
    return save(fig, '02_links_and_joints.png')

# ---------------------------------------------------------------- side elevation + heights
def sheet3():
    fig = sheet('3  SIDE ELEVATION - all heights, set from HER CLAMPS; grid pipe height unknown (2620-2760): hanger adjusts \u00b170', 3)
    ax = fig.add_axes([0.01, 0.55, 0.98, 0.38]); t = 90.0
    H = lambda y: -y * 1000
    ax.add_patch(Rectangle((-300, 2860), 6100, 90, fc='#e0e0e0', ec='k', hatch='//', lw=0.5)); ax.text(5000, 2905, 'CEILING SLAB 2860', fontsize=8, ha='center')
    ax.add_patch(Rectangle((-300, -60), 6100, 60, fc='#e0e0e0', ec='k', hatch='\\\\', lw=0.5)); ax.text(2600, -30, 'floor 0 - nothing at the floor', fontsize=8, ha='center', va='center', bbox=dict(fc='w', ec='none'))
    ax.add_patch(Rectangle((-250, -60), 250, 3010, fc='#d0d0d0', ec='k', hatch='xx', lw=0.5)); ax.add_patch(Rectangle((5196, -60), 300, 2920, fc='#d0d0d0', ec='k', hatch='xx', lw=0.5))
    ax.axhspan(Z['pipe_band'][0], Z['pipe_band'][1], xmin=0.03, xmax=0.97, color='#bbbbbb', alpha=0.25, zorder=0)
    ax.text(2600, 2800, 'dark-grid pipe \u00d848: centre anywhere 2620-2760 (band)', fontsize=7.5, ha='center', color='#555')
    for k, y in enumerate(YS):
        c = H(y)
        ax.add_patch(Rectangle((c - 52.5, 20), 105, 2830, fc=CORK, ec='#7a5a3a', lw=0.8, zorder=2))
        ax.add_patch(Rectangle((c - 30, 2850), 60, 10, fc='#777', ec='k', lw=0.4, zorder=3))
        ax.text(c, 1400, str(k + 1), fontsize=12, weight='bold', ha='center', bbox=dict(boxstyle='circle', fc='w', ec='k'), zorder=5)
        for z0, z1 in (Z['clampA'], Z['clampB']): ax.add_patch(Rectangle((c - 57.5, z0), 115, z1 - z0, fc=CLAMPC, ec='k', lw=0.4, zorder=4))
        ax.add_patch(Rectangle((c + 57.5, Z['plate'][0]), 8, Z['plate'][1] - Z['plate'][0], fc=STEEL, ec='k', lw=0.3, zorder=5))
    p1, p5 = V.pin(YS[0], t), V.pin(YS[-1], t)
    ax.add_patch(Rectangle((H(p1[1]) - 100, Z['tie'][0]), H(p5[1]) - H(p1[1]) + 200, 20, fc='#2b2b2b', ec='k', zorder=7))
    cy = H(F.C0[1])
    ax.add_patch(Rectangle((cy - 100, Z['gearbox'][0]), 200, Z['gearbox'][1] - Z['gearbox'][0], fc='#202226', ec='k', zorder=8))
    ax.add_patch(Rectangle((cy - 60, Z['crank'][0]), 485 * 0.9, 10, fc=ORANGE, ec='k', zorder=8))
    ax.text(cy, 2250, 'gearbox + crank\n(beside pipe x 7.244)', fontsize=7.5, ha='center', bbox=dict(fc='w', ec='none', alpha=0.8))
    ax.axhline(2400, color='k', lw=0.5, ls=':'); ax.text(5300, 2405, 'reach 2400', fontsize=7)
    for k in range(4): dim(ax, (H(YS[k]), 3000), (H(YS[k + 1]), 3000), 0, f'{(YS[k]-YS[k+1])*1000:.0f}', fs=7.5)
    dim(ax, (0, 3000), (H(YS[0]), 3000), 0, f'{-YS[0]*1000:.0f}', fs=7.5)
    ax.set_xlim(-320, 5550); ax.set_ylim(-80, 3080); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('looking EAST from the dark space, panels at 90\u00b0 (you see their WEST edges); mechanism band 2512-2685 under the 10 mm gap', fontsize=10, loc='left')
    # ---- zoom A: W edge + J2 stack
    # section along the arm of a panel at 90 deg, looking NORTH: horizontal = distance WEST of the panel edge (west to the right)
    ax = fig.add_axes([0.005, 0.05, 0.40, 0.47])
    ax.add_patch(Rectangle((-260, 2860), 760, 20, fc='#e0e0e0', ec='k', hatch='//', lw=0.5))
    ax.add_patch(Rectangle((-250, 2440), 250, 410, fc=CORK, ec='#7a5a3a')); ax.text(-125, 2470, 'panel face\n(W end)', ha='center', fontsize=7)
    ax.add_patch(Rectangle((-30, 2850), 30, 10, fc='#777', ec='none'))
    for z0, z1 in (Z['clampA'], Z['clampB']): ax.add_patch(Rectangle((-50, z0), 55, z1 - z0, fc=CLAMPC, ec='k', lw=0.5, zorder=4))
    ax.add_patch(Rectangle((-70, Z['plate'][0]), 100, Z['plate'][1] - Z['plate'][0], fc=STEEL, ec='k', zorder=5, alpha=0.9))
    for zb in Z['bolts']: ax.add_patch(Circle((-25, zb), 8.5, fc='#aaa', ec='k', lw=0.5, zorder=6))
    px = 237
    ax.add_patch(Rectangle((-70, Z['arm'][0]), px + 20 + 70, 20, fc='#7d838a', ec='k', zorder=6))
    ax.add_patch(Rectangle((px - 11, Z['sleeve'][0]), 22, 20, fc='#9aa0a6', ec='k', zorder=6))
    for fz in (Z['flange_top'], Z['flange_bot']): ax.add_patch(Rectangle((px - 9, fz[0]), 18, 2, fc='#c9a227', ec='k', lw=0.3, zorder=7))
    ax.add_patch(Rectangle((px - 8, Z['screw_head'][0]), 16, 7, fc='#555', ec='k', zorder=7))
    ax.add_patch(Rectangle((px - 10, Z['ptfe'][0]), 20, 3, fc='w', ec='k', lw=0.3, zorder=7))
    ax.add_patch(Rectangle((px - 15, Z['pinplate'][0]), 90, 8, fc='#9aa0a6', ec='k', zorder=5))
    ax.add_patch(Rectangle((px + 30, Z['tie'][0]), 40, 20, fc='#2b2b2b', ec='k', zorder=5))
    ax.add_patch(Rectangle((px + 70, Z['tab'][0]), 200, 20, fc='#3b3b3b', ec='k', zorder=4)); ax.add_patch(Rectangle((px + 20, Z['tab_plate'][0]), 60, 8, fc='#9aa0a6', ec='k', zorder=5))
    ax.add_patch(Rectangle((px + 60, Z['rod_axis'] - 10), 200, 20, fc=RED, ec='k', zorder=3, alpha=0.5, ls='--'))
    ax.axhline(Z['cables_dark_max'], color='#6a3d9a', lw=0.7, ls='--'); ax.text(-250, 2505, 'dark cables \u2264 2500', fontsize=7, color='#6a3d9a')
    ax.plot([0, 0], [2440, 2860], color='k', lw=0.5, ls='-.'); ax.text(3, 2445, 'W edge', fontsize=6.5)
    dim(ax, (0, 2455), (px, 2455), 0, '237 (pin 750 from the pivot)', fs=6.5)
    calls = [((-15, 2855), 'slab 2860 / panel top 2850: the 10 mm gap stays EMPTY'), ((-50, 2660), 'clamp A 2640-2680 (her clamp = DATUM)'),
             ((-50, 2540), 'clamp B 2520-2560 (her clamp = DATUM)'), ((20, 2685), 'clamp plate 8 mm 2515-2685, M10x30 at 2540 / 2660'),
             ((100, 2620), 'arm RHS 40x20x2 flat 2600-2620, pin at 237 W of the edge'), ((px, 2599), 'PTFE 2596-2599, bushing flanges 2594-96 / 2572-74'),
             ((px + 11, 2580), 'sleeve 2574-2594 (2 bronze bushings)'), ((px, 2563), 'shoulder screw head 2563-2570 carries the tie bar'),
             ((px + 60, 2592), 'pin plate 2584-2592, bolted on the tie bar'), ((px + 50, 2564), 'tie bar RHS 40x20x2 2564-2584 (seen end-on)'),
             ((px + 200, 2536), 'tab RHS 30x20 2536-2556 (plates 2556-2564)'), ((px + 160, 2532), 'rod axis 2541.5 (beyond, at the tab tip 932 W)'),
             ((-70, 2515), 'lowest moving: plate 2515 (TL hub at the motor 2512)')]
    for k, (xy, tt) in enumerate(calls):
        ax.text(xy[0], xy[1], str(k + 1), fontsize=6.5, color='w', weight='bold', ha='center', va='center', zorder=60, bbox=dict(boxstyle='circle,pad=0.15', fc=BLUE, ec='none'))
    ax.set_xlim(-260, 520); ax.set_ylim(2440, 2885); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('ZOOM A: section ALONG an arm (panel at 90\u00b0, looking N, W to the right), true scale', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.405, 0.05, 0.16, 0.45]); ax.axis('off')
    ax.text(0, 1, '\n'.join(f'{k + 1}  {wrap(tt, 34)}'.replace('\n', '\n     ') for k, (xy, tt) in enumerate(calls)), fontsize=7.3, va='top', transform=ax.transAxes, linespacing=1.3)
    # ---- zoom B: motor bracket with pipe range
    ax = fig.add_axes([0.565, 0.05, 0.215, 0.47])
    ax.add_patch(Rectangle((-420, 2860), 700, 20, fc='#e0e0e0', ec='k', hatch='//', lw=0.5))
    for zc, al, lab in ((2620, 0.5, 'pipe LOW 2620'), (2716, 0.9, 'survey 2716'), (2760, 0.5, 'pipe HIGH 2760')):
        ax.add_patch(Circle((0, zc), 24, fc='#ccc', ec='k', alpha=al, lw=0.6, zorder=3)); ax.text(35, zc, lab, fontsize=6.5, va='center')
    ax.add_patch(Rectangle((-74, Z['bracket'][0]), 10, Z['bracket'][1] - Z['bracket'][0], fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((-71, Z['slot'][0] - 5.5), 4, Z['slot'][1] - Z['slot'][0] + 11, fc='w', ec='k', lw=0.4, zorder=6))
    ax.plot([-64, -24], [2716, 2716], color='k', lw=3, zorder=4); ax.text(-44, 2735, 'clamp\nboss + M10', fontsize=5.5, ha='center')
    dim(ax, (-250, Z['slot'][0]), (-250, Z['slot'][1]), 0, 'slot \u00b170: pipe 2620-2760', fs=6.5)
    ax.plot([-250, -74], [Z['slot'][0], Z['slot'][0]], color='k', lw=0.3, ls=':'); ax.plot([-250, -74], [Z['slot'][1], Z['slot'][1]], color='k', lw=0.3, ls=':')
    ax.add_patch(Rectangle((-210, Z['gearbox'][0]), 136, Z['gearbox'][1] - Z['gearbox'][0], fc='#202226', ec='k', zorder=5)); ax.text(-142, 2660, 'NMRV\n040/075', color='w', fontsize=7, ha='center', zorder=6)
    ax.plot([-130, -130], [2480, 2600], color='k', lw=0.5, ls='-.')
    ax.add_patch(Rectangle((-130 - 64, Z['tl'][0]), 128, Z['tl'][1] - Z['tl'][0], fc='none', ec=ORANGE, lw=1.0, ls='--', zorder=6)); ax.text(-130, 2583, 'TL500-1', fontsize=6, ha='center', color=ORANGE)
    ax.add_patch(Rectangle((-130, Z['crank'][0]), -280, 10, fc=ORANGE, ec='k', zorder=7)); ax.text(-300, 2515, 'crank 2525-2535', fontsize=6.5, ha='center')
    ax.axhline(Z['pipe_band'][0], color='k', lw=0.4, ls=':'); ax.axhline(Z['crank_band'][1], color='k', lw=0.4, ls=':')
    dim(ax, (200, Z['crank_band'][1]), (200, Z['pipe_band'][0]), 0, f'{CL["z: crank/rod top 2560 -> lowest pipe bottom"]} min', fs=6.5)
    dim(ax, (-130, 2800), (0, 2800), 0, '130', fs=6.5)
    ax.set_xlim(-430, 290); ax.set_ylim(2440, 2890); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('ZOOM B: motor hanger on pipe x 7.244 (looking N)', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.79, 0.06, 0.205, 0.46]); ax.axis('off')
    txt = ('CLEARANCES (min over a full turn)\n'
           f'10 mm top gap: EMPTY (nothing over the panels)\n'
           f'moving steel top 2685 \u2192 slab: {CL["z: moving parts top 2685 -> slab"]}\n'
           f'gearbox top 2715 \u2192 slab: {CL["z: gearbox top 2715 -> slab"]}\n'
           f'crank / rod top 2560 \u2192 pipe bottom\n   (worst: pipe centre 2620): {CL["z: crank/rod top 2560 -> lowest pipe bottom"]}\n'
           f'tab 2536-2564 under pipes: \u2265 32 (plan crossing)\n'
           f'arms \u2192 pipes (plan): {CL["arms->pipes (plan)"]}\n'
           f'tie bar \u2192 pipes (plan): {CL["tie_bar->pipes (plan)"]}\n'
           f'tie bar \u2192 panels: {CL["tie_bar->panels"]}\n'
           f'pin plates \u2192 panels: {CL["pin_plates->panels"]}\n'
           f'tab \u2192 panels: {CL["tab->panels"]}\n'
           f'rod / crank \u2192 panels: {CL["rod->panels"]} / {CL["crank->panels"]}\n'
           f'arm \u2192 other panels: {CL["arm/plate/clamp->other panels"]}\n'
           f'tie bar \u2192 N wall / pier: {CL["tie_bar->N_wall"]} / {CL["tie_bar->pier"]}\n'
           f'rod \u2192 tab members (same height): \u2265 {CL["rod (mid 88%)->tab members (z overlap)"] + 5}\n'
           f'lowest moving 2512 \u2192 dark cables 2500: {CL["z: lowest moving (TL hub 2512) -> dark cables 2500"]}\n\n'
           'RULE: the moving band is fixed by the CLAMPS\n(clamp B bottom 2520 = datum). Only the\nmotor bracket follows the pipe, through its\nslots. If the pipe centre is below 2620,\nmove the crank plane or ask me.')
    ax.text(0, 1, txt, fontsize=8, va='top', transform=ax.transAxes, linespacing=1.35)
    return save(fig, '03_side_elevation_heights.png')

# ---------------------------------------------------------------- part drawings
def sheet4():
    fig = sheet('4  PART M1 - ARM weldment x5 (clamp-to-arm plate + arm + tip block), steel S235, primer + matte black', 4)
    # plan (panel frame: x along -U outward = to the right, y = N from the centre plane)
    ax = fig.add_axes([0.01, 0.45, 0.62, 0.47])
    ax.add_patch(Rectangle((300, -52.5), 213, 105, fc=CORK, ec='#7a5a3a')); ax.text(380, -30, 'panel (105 thick)', ha='center', fontsize=8)
    ax.add_patch(Rectangle((513, -82.5), 5, 140, fc=CLAMPC, ec='k', lw=0.5)); ax.add_patch(Rectangle((463, 52.5), 50, 5, fc=CLAMPC, ec='k', lw=0.5)); ax.add_patch(Rectangle((463, -57.5), 50, 5, fc=CLAMPC, ec='k', lw=0.5))
    ax.text(470, -95, 'her clamp', fontsize=7)
    ax.add_patch(Rectangle((443, 57.5), 100, 8, fc=STEEL, ec='k')); ax.add_patch(Rectangle((443, 65.5), 277, 40, fc='#9aa0a6', ec='k'))
    ax.add_patch(Rectangle((720, 65.5), 30, 40, fc='#777', ec='k')); ax.add_patch(matplotlib.patches.Wedge((750, 85.5), 20, -90, 90, fc='#777', ec='k'))
    ax.add_patch(Circle((750, 85.5), 4, fc='w', ec='k', zorder=5)); ax.add_patch(Circle((488, 61.5), 5.5, fc='w', ec='k', zorder=5))
    ax.plot([0, 800], [0, 0], color='k', lw=0.4, ls='-.'); ax.text(305, 5, 'panel centre plane', fontsize=6.5)
    dim(ax, (300, 0), (513, 0), -140, '513 = half panel incl. 13 edge profile (from the pivot axis)', fs=7)
    dim(ax, (513, 150), (750, 150), 0, '237', fs=7.5); dim(ax, (443, 125), (543, 125), 0, 'plate 100', fs=7)
    dim(ax, (443, 185), (720, 185), 0, 'RHS 40x20x2  277', fs=7.5); dim(ax, (720, 185), (770, 185), 0, 'tip 50', fs=7)
    dim(ax, (780, 0), (780, 85.5), 0, '85.5', fs=7.5); dim(ax, (800, 65.5), (800, 105.5), 0, '40', fs=7); dim(ax, (830, 57.5), (830, 65.5), 0, '8', fs=7)
    dim(ax, (488, -20), (513, -20), 0, '25*', fs=7, col=RED)
    ax.text(300, 235, 'PIN CENTRE = 750.0 from the panel pivot axis along the panel, 85.5 N of the centre plane\n(= 237 past the edge). Tip end R20 concentric with the pin hole. Pin hole M8 tapped THROUGH the tip block,\nsquare to the arm (\u00b10.5\u00b0): the shoulder screw hangs the tie bar.',
            fontsize=8, va='bottom')
    ax.text(300, -200, '* 25 = position of the M10 hole in HER clamp flange: measure the real clamp and match-drill the plate (\u00d711).', fontsize=7.5, color=RED)
    ax.set_xlim(290, 900); ax.set_ylim(-230, 300); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('PLAN (1:2.5 on A3) - panel frame, x along the panel to the WEST edge', fontsize=9.5, loc='left', weight='bold')
    # plate face view (looking from N onto the plate)
    ax = fig.add_axes([0.64, 0.45, 0.35, 0.47])
    ax.add_patch(Rectangle((443, 2515), 100, 170, fc=STEEL, ec='k', alpha=0.9)); ax.add_patch(Rectangle((443, 2600), 327, 20, fc='#9aa0a6', ec='k', zorder=4))
    for zb in Z['bolts']: ax.add_patch(Circle((488, zb), 5.5, fc='w', ec='k', zorder=5))
    ax.add_patch(Circle((750, 2610), 4, fc='w', ec='k', zorder=5))
    dim(ax, (420, 2515), (420, 2685), 0, '170', fs=7.5); dim(ax, (560, 2540), (560, 2660), 0, '120', fs=7.5)
    dim(ax, (600, 2515), (600, 2540), 0, '25', fs=7); dim(ax, (800, 2600), (800, 2620), 0, '20', fs=7)
    dim(ax, (443, 2495), (488, 2495), 0, '45', fs=7); dim(ax, (780, 2515), (780, 2600), 0, '85', fs=7)
    ax.text(443, 2720, 'Plate face (from N): 2 holes \u00d711 for M10x30 8.8 + nylock\nthrough both clamps\' fixed-flange M10 holes.\nArm welded on the plate between the bolts:\nfillet a3 all round, both sides of the RHS.', fontsize=7.5, va='bottom')
    ax.set_xlim(380, 860); ax.set_ylim(2480, 2800); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('VIEW ON PLATE (z absolute, clamp datum)', fontsize=9.5, loc='left', weight='bold')
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.36]); ax.axis('off')
    rows = [['1', 'clamp plate', 'flat 100x8 S235', '170 (vertical)', '2 x \u00d711 at 25 from the edge line*, z 2540 / 2660 (120 apart)', '5'],
            ['2', 'arm', 'RHS 40x20x2 S235, laid flat (40 horizontal)', '277', 'welded to the plate outer face, z 2600-2620, ends square', '5'],
            ['3', 'tip block', 'flat bar 40x20 S235', '50', 'butt-welded to the RHS end; end R20 around the pin; M8 tapped through at 750.0', '5'],
            ['4', 'bolts', 'M10x30 8.8 + nylock + 2 washers 10.5x20', '-', 'plate to each clamp flange (2 per arm)', '10']]
    table(ax, rows, ['pos', 'piece', 'material / section', 'length', 'holes / notes', 'qty'], [0.04, 0.09, 0.22, 0.08, 0.5, 0.04], fs=8.5, wraps=[None, None, 40, None, 95, None], row_h=0.075)
    ax.text(0, 0.40, 'JIG: weld all 5 arms on ONE jig (plate hole line \u2192 pin centre 262.0 along, 24.0 out (85.5-61.5)) so every arm is identical \u00b10.5 mm. '
            f'Check: pin to plate-hole line {V.R_PIN*1000 - V.BOLT_U*1000:.0f} mm along the panel.\nLoads: running tip force \u2264 {round(LD["sum_of_peaks_Nm"]/LK["arm_effective_mm"]*1000)} N, slip case {SF["arm_tip_force_at_slip_N"]} N, design 500 N \u2192 '
            f'root bending {rep["strength"]["arm_stress_MPa"]} MPa (S235: \u00d7{rep["strength"]["arm_SF_S235"]}); twist on the clamp pair {rep["strength"]["clamp_pair_twist_Nm"]} N\u00b7m \u2192 {rep["strength"]["bolt_pair_shear_N"]} N per bolt at 500 N (M10 8.8 ok).\n'
            'The panel still turns ONLY on its existing ceiling pivot. Nothing goes over the top edge. M8 spine hole of the clamp stays free.', fontsize=8.5, va='top', transform=ax.transAxes)
    return save(fig, '04_part_M1_arm.png')

def sheet5():
    fig = sheet('5  PARTS M2 pin plate + joint J2 (x5) and M3 TIE BAR (hole spacing)', 5)
    ax = fig.add_axes([0.01, 0.48, 0.36, 0.44])
    ax.add_patch(Rectangle((-75, -50), 90, 100, fc='#9aa0a6', ec='k')); ax.add_patch(Circle((0, 0), 11, fc='#bbb', ec='k', zorder=4)); ax.add_patch(Circle((0, 0), 7, fc='w', ec='k', zorder=5))
    for yy in (30, -30): ax.add_patch(FancyBboxPatch((-50 - 4.5, yy - 14.5), 9, 29, boxstyle='round,pad=0,rounding_size=4.5', fc='w', ec='k', zorder=5))
    ax.add_patch(Rectangle((-70, -70), 40, 140, fc='none', ec='k', ls='--', lw=0.7)); ax.text(-50, -82, 'tie bar below', fontsize=7, ha='center')
    dim(ax, (-75, 62), (15, 62), 0, '90', fs=7.5); dim(ax, (28, -50), (28, 50), 0, '100', fs=7.5); dim(ax, (-50, -58), (0, -58), 0, '50 (tie bar CL \u2192 pin)', fs=7)
    dim(ax, (-100, -30), (-100, 30), 0, '60', fs=7); dim(ax, (-50, 80), (0, 80), 0, '', fs=7)
    ax.text(-75, 95, 'flat 100x8 S235, 90 long\nslots 9 x 29 (\u00b110 along the bar) at the bar CL\nsleeve tube \u00d722x4, 20 long, welded, centre 15 from the E end\nbore \u00d714 H7 reamed AFTER welding', fontsize=7.5, va='bottom')
    ax.set_xlim(-120, 60); ax.set_ylim(-100, 160); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M2 PIN PLATE - plan (1:1 on A3)', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.38, 0.48, 0.30, 0.44])
    ax.add_patch(Rectangle((-40, 2600), 90, 20, fc='#7d838a', ec='k')); ax.text(10, 2610, 'arm tip block (M8 tapped)', fontsize=6.5, ha='center', va='center', color='w')
    ax.add_patch(Rectangle((-10, 2596), 20, 3, fc='w', ec='k', lw=0.5)); ax.add_patch(Rectangle((-11, 2574), 22, 20, fc='#bbb', ec='k'))
    for fz in ((2594, 2596), (2572, 2574)): ax.add_patch(Rectangle((-9, fz[0]), 18, 2, fc='#c9a227', ec='k', lw=0.4))
    ax.add_patch(Rectangle((-7, 2576), 2, 16, fc='#c9a227', ec='none')); ax.add_patch(Rectangle((5, 2576), 2, 16, fc='#c9a227', ec='none'))
    ax.add_patch(Rectangle((-5, 2570), 10, 30, fc='#888', ec='k', lw=0.5, zorder=4)); ax.add_patch(Rectangle((-4, 2600), 8, 13, fc='#aaa', ec='k', lw=0.4, zorder=4))
    ax.add_patch(Rectangle((-10, 2570), 20, 2, fc='#666', ec='k', lw=0.4)); ax.add_patch(Rectangle((-8, 2563), 16, 7, fc='#444', ec='k'))
    ax.add_patch(Rectangle((-75, 2584), 64, 8, fc='#9aa0a6', ec='k')); ax.add_patch(Rectangle((-70, 2564), 40, 20, fc='#2b2b2b', ec='k'))
    ax.add_patch(Rectangle((-54, 2552), 8, 48, fc='#aaa', ec='k', lw=0.4))
    calls = [((0, 2606), 'M8 thread of the shoulder screw + Loctite 243, into the tip block'), ((-10, 2597.5), 'PTFE washer 10.5x20x3 (1 mm axial play)'),
             ((9, 2595), 'bronze flanged bushing 10x14x10, flange 18x2 (top)'), ((-11, 2580), 'sleeve tube \u00d722x4, bore 14 H7, welded in the pin plate'),
             ((9, 2573), 'bronze bushing (bottom): carries the tie bar'), ((-10, 2571), 'steel washer 10.5x20x2'), ((0, 2566.5), 'shoulder screw ISO 7379 \u00d710 f9 x 30, 12.9 (head 16x7)'),
             ((-45, 2588), 'pin plate 8 mm (slots 9x29)'), ((-65, 2574), 'tie bar RHS 40x20x2'), ((-50, 2556), 'M8x50 8.8 + nylock')]
    for k, (xy, tt) in enumerate(calls):
        ax.text(xy[0], xy[1], str(k + 1), fontsize=6.5, color='w', weight='bold', ha='center', va='center', zorder=60, bbox=dict(boxstyle='circle,pad=0.12', fc=BLUE, ec='none'))
    ax.text(-85, 2548, '\n'.join(f'{k + 1}  {tt}' for k, (xy, tt) in enumerate(calls)), fontsize=6.6, va='top', linespacing=1.25)
    ax.set_xlim(-85, 45); ax.set_ylim(2505, 2625); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('JOINT J2 - section (\u22482:1 on A3), z absolute', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.70, 0.48, 0.29, 0.44]); ax.axis('off')
    ax.text(0, 1, 'WHY plain bushings at J2 (not 608ZZ / F688):\n\u2022 the joint only OSCILLATES \u00b140\u00b0 at ~0.05 Hz with 0.1-0.5 kN.\n  Rolling bearings in short-arc oscillation fret and brinell;\n  oil-impregnated sintered bronze is the standard for this, no grease.\n\u2022 Two bushings 20 apart make a vertical-axis HINGE: it holds the\n  tie bar + 0.93 m tab level (a spherical GE10 / rod end would let\n  the bar roll and the tab droop).\n\u2022 Shoulder screw f9 in 10 bore: 0.02-0.07 clearance = enough float\n  for the soft ceiling pivots.\n\nASSEMBLY: ream the sleeve \u00d714 H7 after welding, press the 2\nbushings in from both ends (flanges out), shoulder screw from\nbelow through washer + bushings + PTFE washer into the tip block.\nTorque M8 12.9 to 25 N\u00b7m with Loctite 243. The sleeve must turn\nby hand with the screw tight.\n\n'
            f'bushing pressure at 500 N: {rep["strength"]["bushing_pressure_MPa"]} MPa (limit ~10)\nshoulder bending at 500 N: {rep["strength"]["shoulder_screw_stress_MPa"]} MPa (12.9: 1080 yield)', fontsize=8.2, va='top', transform=ax.transAxes)
    # tie bar
    ax = fig.add_axes([0.01, 0.08, 0.98, 0.36])
    Lt = LK['tie_bar_len_mm']; xs = [100 + (YS[0] - y) * 1000 for y in YS]
    ax.add_patch(Rectangle((0, 0), Lt, 40, fc='#cfd3d8', ec='k'))
    for x in xs:
        for dy in (-30, 30): ax.add_patch(Circle((x + dy, 20), 4.5, fc='w', ec='k', zorder=5))
        ax.plot([x, x], [-10, 50], color='k', lw=0.4, ls='-.')
    tb = [LK['tab']['base_y_from_pin1_mm'][0], LK['tab']['base_y_from_pin1_mm'][1]]
    for yb in tb:
        x = 100 - yb
        for dy in (-25, 25): ax.add_patch(Circle((x + dy, 20), 5.5, fc='#fde3c0', ec='k', zorder=5))
        ax.plot([x, x], [-10, 50], color=ORANGE, lw=0.5, ls='-.')
    for k in range(4): dim(ax, (xs[k], 60), (xs[k + 1], 60), 0, f'{xs[k+1]-xs[k]:.0f}', fs=8)
    dim(ax, (0, 60), (xs[0], 60), 0, '100', fs=7.5); dim(ax, (xs[-1], 60), (Lt, 60), 0, '100', fs=7.5)
    cum = [round(x) for x in xs]; dim(ax, (0, -60), (Lt, -60), 0, f'RHS 40x20x2 S235, L = {Lt}', fs=8.5)
    dim(ax, (xs[0], -25), (100 - tb[0], -25), 0, f'{-tb[0]:.0f}', fs=7.5, col=ORANGE); dim(ax, (100 - tb[0], -25), (100 - tb[1], -25), 0, '500', fs=7.5, col=ORANGE)
    ax.text(0, 105, f'Pin stations from the N end: {", ".join(str(c) for c in cum)} (pitch = pivot pitch 960/810/810/810). At each station 2 holes \u00d79 at \u00b130 along the bar, vertical through both walls, for M8x50 (pin plate M2).  '
            f'Tab holes (orange) 2 x \u00d711 at \u00b125 around {100 - tb[0]:.0f} and {100 - tb[1]:.0f}, for M10x35 (tab base plates under the bar).\n'
            'DRILL THE PIN-STATION HOLES ON SITE: hang the 5 arms, set all panels at exactly 90\u00b0 (sheet 11), lay the bar with the 5 pin plates on it and mark through the slots (mid-slot).  '
            f'Bar z 2564-2584. Max force {LD["rod_force_max_N"]} N running; buckling between pins {rep["strength"]["tie_bar_buckling_kN"]} kN. Ends capped (plastic caps 40x20).', fontsize=8, va='bottom')
    ax.set_xlim(-60, Lt + 60); ax.set_ylim(-90, 200); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M3 TIE BAR - top view, N end on the left (scale ~1:12)', fontsize=9.5, weight='bold', loc='left')
    return save(fig, '05_part_M2_pin_joint_M3_tie_bar.png')

def sheet6():
    fig = sheet('6  PARTS M4 TAB, M5 CRANK, M6 CONNECTING ROD (with length adjustment)', 6)
    ax = fig.add_axes([0.01, 0.40, 0.48, 0.52])
    reach = LK['tab']['reach_W_of_tiebar_mm']; half = 250
    ax.add_patch(Rectangle((-20, -400), 40, 800, fc='#cfd3d8', ec='k', ls='--')); ax.text(30, 380, 'tie bar (above)', fontsize=7)
    for s_ in (1, -1):
        a = np.array([0, s_ * half]); b = np.array([-reach, 0]); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * 15
        ax.add_patch(MPoly([a + n, b + n, b - n, a - n], closed=True, fc='#555', ec='k', alpha=0.9))
        ax.add_patch(Rectangle((-30, s_ * half - 40), 60, 80, fc='#9aa0a6', ec='k', zorder=3))
        for dy in (-25, 25): ax.add_patch(Circle((0, s_ * half + dy), 5.5, fc='w', ec='k', zorder=4))
    ax.add_patch(Rectangle((-reach - 50, -40), 100, 80, fc='#9aa0a6', ec='k', zorder=3)); ax.add_patch(Circle((-reach, 0), 5.25, fc='w', ec='k', zorder=4))
    dim(ax, (-reach, -120), (0, -120), 0, f'{reach:.1f} (B to tie-bar CL)', fs=8); dim(ax, (60, -half), (60, half), 0, '500', fs=8)
    dim(ax, (-reach, 0), (0, half), 40, f'{LK["tab"]["diag_len_mm"]:.0f} c-c', fs=7.5)
    ax.text(-reach, 80, f'B: \u00d710.5 for M10x45 + rod end SAL 10 E UNDER the tip plate\nB is {-LK["tab"]["B_y_from_pin1_mm"]:.0f} S of pin 1 (y)', fontsize=7.5)
    ax.text(-reach, -300, 'diagonals RHS 30x20x2 S235 (flat), tip plate 100x80x8,\nbase plates 80x60x8 (2 x \u00d711 at \u00b125) bolted UNDER the tie bar\nwith M10x35 + nylock. Diagonals z 2536-2556, plates 2556-2564.\nWeld on a flat table; B must be square to the bar CL (\u00b11 mm).', fontsize=7.5)
    ax.set_xlim(-reach - 120, 160); ax.set_ylim(-420, 420); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M4 TAB - plan, N up', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.51, 0.55, 0.48, 0.37])
    r = LK['crank_mm']
    ax.add_patch(Rectangle((0, -25), r, 50, fc=ORANGE, ec='k', alpha=0.85)); ax.add_patch(Circle((0, 0), 45, fc=ORANGE, ec='k', alpha=0.85)); ax.add_patch(matplotlib.patches.Wedge((r, 0), 25, -90, 90, fc=ORANGE, ec='k', alpha=0.85))
    ax.add_patch(Circle((0, 0), 30, fc='w', ec='k')); ax.text(0, 0, 'TL500-1\ncentre\nmember\nbore', fontsize=5.5, ha='center', va='center')
    for rr, ls in ((r, '-'), (r - 15, ':'), (r + 15, ':')): ax.add_patch(Circle((rr, 0), 5.25, fc='w', ec='k', ls=ls, zorder=4))
    dim(ax, (0, 60), (r, 60), 0, f'{r:.1f} \u00b10.2', fs=8.5); dim(ax, (r - 15, -50), (r, -50), 0, '15', fs=7); dim(ax, (r, -50), (r + 15, -50), 0, '15', fs=7)
    ax.text(0, -95, f'flat 50x10 S355 (hub end \u00d790); main pin hole \u00d710.5 at {r:.1f}. Optional trim holes at {r-15:.0f} / {r+15:.0f}: swing \u22123\u00b0 / +3\u00b0 (0.2\u00b0 per mm).\nHub bore = centre-member bore of the Tsubaki TL500-1 (bush OD, per the Tsubaki table), faces flat and parallel 0.05.\nRod end SA 10 E ON TOP of the crank with washer 2, bolt M10x45 8.8 from below, nylock on top. z 2525-2535.', fontsize=7.5, va='top')
    ax.set_xlim(-70, r + 60); ax.set_ylim(-170, 110); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M5 CRANK', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.51, 0.40, 0.48, 0.14])
    c = LK['rod_cc_mm']; tl = c - 60
    ax.add_patch(Rectangle((30, -10), tl, 20, fc=RED, ec='k', alpha=0.8))
    for x0, s_ in ((0, 1), (c, -1)):
        ax.add_patch(Circle((x0, 0), 15, fc='#ddd', ec='k', zorder=4)); ax.add_patch(Circle((x0, 0), 5, fc='w', ec='k', zorder=5))
        ax.add_patch(Rectangle((x0 + s_ * 15, -6.5) if s_ > 0 else (x0 - 33, -6.5), 18, 13, fc='#ddd', ec='k', zorder=3))
    dim(ax, (0, 30), (c, 30), 0, f'{c:.1f} c-c  (adjust \u00b110: turn the tube, 3.0 mm per turn)', fs=8); dim(ax, (30, -25), (30 + tl, -25), 0, f'tube \u00d720x2  L {tl:.0f}', fs=7.5)
    dim(ax, (0, -25), (30, -25), 0, '30', fs=6.5)
    ax.text(0, -45, 'C end: SA 10 E (RH) into plug M10 RH  |  B end: SAL 10 E (LH) into plug M10 LH (mark the LH end with a groove).\nPlugs: round \u00d716x30, tapped 25 deep, plug-welded. '
            'Nominal: each rod end screwed in 18 (centre to tube end 30), engagement min 13.\nLock with the 2 thin jam nuts (DIN 439, RH + LH) after setting.', fontsize=7.5, va='top')
    ax.set_xlim(-30, c + 30); ax.set_ylim(-80, 50); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M6 CONNECTING ROD (turnbuckle)', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.30]); ax.axis('off')
    rows = [[p[0], p[1], p[2], p[3], p[4]] for p in BM.PARTS]
    table(ax, rows, ['part', 'name', 'qty', 'material / section', 'key dimension'], [0.04, 0.22, 0.04, 0.45, 0.25], fs=8, wraps=[None, 40, None, 90, 48], row_h=0.07)
    return save(fig, '06_part_M4_tab_M5_crank_M6_rod.png')

def sheet7():
    fig = sheet('7  PART M7 MOTOR BRACKET + pipe hangers (height adjustable \u00b170) + crank / torque limiter stack', 7)
    ax = fig.add_axes([0.01, 0.38, 0.40, 0.54])
    ax.add_patch(Rectangle((-150, 2585), 300, 210, fc='#9aa0a6', ec='k'))
    for yy in (-110, 110): ax.add_patch(FancyBboxPatch((yy - 5.5, 2620 - 5.5), 11, 151, boxstyle='round,pad=0,rounding_size=5.5', fc='w', ec='k'))
    for yy, zz in ((-45, 2610), (45, 2610), (-45, 2690), (45, 2690)): ax.add_patch(Circle((yy, zz), 4.5, fc='#fde3c0', ec='k'))
    ax.add_patch(Rectangle((-100, 2595), 200, 120, fc='none', ec='k', ls='--')); ax.text(0, 2700, 'gearbox face (behind)', fontsize=6.5, ha='center')
    dim(ax, (-150, 2570), (150, 2570), 0, '300', fs=7.5); dim(ax, (-175, 2585), (-175, 2795), 0, '210', fs=7.5)
    dim(ax, (-110, 2810), (110, 2810), 0, '220', fs=7.5); dim(ax, (170, 2620), (170, 2760), 0, 'stud 2620-2760 (\u00b170)', fs=7)
    ax.text(-150, 2840, 'plate 10 S235, 2 slots 11 x 151 (R5.5 ends); 4 holes to the NMRV075 housing pattern\n(drill from the supplier drawing; orange = placeholder). 2 gussets 8 mm to a 60x10 foot\nunder the gearbox if the supplier asks for it.', fontsize=7.5, va='bottom')
    ax.set_xlim(-220, 260); ax.set_ylim(2540, 2920); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M7 bracket - view from W (onto the plate), z absolute', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.42, 0.38, 0.57, 0.54])
    for zc, al in ((2620, 0.35), (2716, 0.9), (2760, 0.35)): ax.add_patch(Circle((0, zc), 24, fc='#ccc', ec='k', alpha=al, zorder=3))
    ax.add_patch(matplotlib.patches.Annulus((0, 2716), 29, 5, fc='#777', ec='k', zorder=4)); ax.add_patch(Rectangle((-40, 2709), 16, 14, fc='#777', ec='k', zorder=4))
    ax.plot([-74, -24], [2716, 2716], color='k', lw=2.5, zorder=5); ax.text(-50, 2740, 'M10 stud + nuts\n(E-W adjust \u00b120)', fontsize=6.5, ha='center')
    ax.add_patch(Rectangle((-74, 2585), 10, 210, fc='#9aa0a6', ec='k', zorder=4))
    ax.add_patch(Rectangle((-198, 2595), 124, 120, fc='#202226', ec='k', zorder=3)); ax.text(-136, 2670, 'NMRV-P\n040/075\nout. shaft\nDOWN', fontsize=7, color='w', ha='center', zorder=6)
    ax.add_patch(Rectangle((-198 + 20, 2720), 90, 70, fc='#2e3136', ec='k', zorder=3)); ax.text(-133, 2755, 'motor 56B4\n(along the pipe)', fontsize=6, color='w', ha='center', zorder=6)
    ax.add_patch(Rectangle((-144, 2540), 28, 55, fc='#aaa', ec='k', zorder=3)); ax.text(-110, 2600, '\u00d728 plug-in shaft', fontsize=6.5)
    ax.add_patch(Rectangle((-130 - 64, 2512), 128, 14, fc='#f0c27a', ec='k', zorder=4)); ax.add_patch(Rectangle((-130 - 45, 2535), 90, 40, fc='#f0c27a', ec='k', zorder=4))
    ax.add_patch(Rectangle((-130, 2525), -330, 10, fc=ORANGE, ec='k', zorder=5)); ax.add_patch(Rectangle((-130 - 45, 2525), 90, 10, fc=ORANGE, ec='k', zorder=5))
    ax.add_patch(Rectangle((-430, 2537), 30, 9, fc='#ddd', ec='k', zorder=6)); ax.plot([-415, -415], [2518, 2560], color='k', lw=2, zorder=7)
    ax.plot([-130, -130], [2490, 2800], color='k', lw=0.5, ls='-.')
    for z, tt in ((2519, 'TL hub flange (bottom) \u2265 2512'), (2530, 'crank = centre member, 2525-2535'), (2555, 'pressure plate + disc spring + nut up to ~2590'), (2541, 'rod end SA 10 E on the crank (z 2541.5)')):
        note(ax, (-130 if 'rod' not in tt else -415, z), (120, z - (2545 - z) * 1.5), tt, fs=7)
    ax.axhline(2596, color='k', lw=0.4, ls=':'); ax.text(150, 2598, 'lowest pipe bottom 2596', fontsize=6.5)
    dim(ax, (-130, 2830), (0, 2830), 0, '130 (axis \u2192 pipe centre)', fs=7)
    ax.set_xlim(-480, 330); ax.set_ylim(2480, 2880); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('SECTION looking N through the crank axis (true scale)', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.29]); ax.axis('off')
    ax.text(0, 1, 'HANGER (G3): 2 steel pipe clamps for \u00d748 with an M10 nut boss, 220 apart on pipe x 7.244, bosses pointing WEST. An M10x80 8.8 stud from each boss goes through a\n'
            'vertical slot of the bracket, nuts + 30 mm washers on both sides. Slide the bracket up/down until the CRANK is at z 2525-2535 (crank plane = clamp datum + 5),\n'
            'whatever the pipe height (pipe centre 2620-2760 fits the \u00b170 slots). Nuts on the stud set the axis 130 W of the pipe centre (\u00b120). No rubber lining in the clamps.\n'
            'Safety sling: \u00d74 wire rope from the bracket top hole around the pipe, slack 20 mm. Loads on the pipe: ~25 kg static + reaction \u2264 slip torque / 0.22 = '
            f'{round(SF["slip_torque_set_Nm"]/0.22)} N per stud (E-W, through the pipe axis).\n\n'
            'GEARBOX ORDER TEXT: "Motovario NMRV-P 040/075, i = 1500, motor 56B4 0.09 kW 4-pole 230/400 V 50 Hz B14, single plug-in output shaft \u00d728 on the LOWER side with\n'
            '80 mm protrusion + key 8x7, mounting position: output axis VERTICAL down, motor horizontal, synthetic oil for that position." (or the same size from DBY Motors).\n'
            'If the supplier only has i = 1200 (1.17 rpm) or 1800 (0.78 rpm): fine - the VFD sets the speed (sheet 8). Do NOT use a smaller gearbox than 040/075 (M2 \u2265 280).', fontsize=8.5, va='top', transform=ax.transAxes)
    return save(fig, '07_part_M7_motor_bracket_hangers.png')

def sheet8():
    fig = sheet('8  MOTOR + TORQUE CHECK with the crank geometry (transmission angle, rod force, crank torque, speed)', 8)
    cv = rep['curves']; tsec = np.array(cv['psi_deg']) / 6
    axs = [fig.add_axes([0.05 + (k % 3) * 0.32, 0.55 - (k // 3) * 0.0, 0.27, 0.36]) for k in range(3)]
    ax = axs[0]; ax.plot(tsec, cv['th'], color=BLUE, lw=2); ax.set_xlabel('time (s) at 1 rpm'); ax.set_ylabel('panel angle (deg)'); ax.grid(alpha=0.3)
    ax.axhline(T0, color='k', lw=0.4, ls=':'); ax.axhline(T1, color='k', lw=0.4, ls=':'); ax.set_title(f'{rep["sweep"]["theta"][0]:.1f}\u00b0 \u2192 {rep["sweep"]["theta"][1]:.1f}\u00b0, soft stops', fontsize=9.5)
    ax = axs[1]; mu = np.array(cv['mu']); ax.plot(tsec, np.where(mu > 90, 180 - mu, mu), color=GREEN, lw=2); ax.axhline(40, color=RED, lw=0.6, ls='--'); ax.text(1, 41, 'good \u2265 40\u00b0', fontsize=7, color=RED)
    ax.set_xlabel('time (s)'); ax.set_ylabel('transmission angle (deg)'); ax.grid(alpha=0.3)
    ax.set_title(f'transmission: min {rep["transmission"]["min_overall_deg"]:.0f}\u00b0, at 50\u00b0 / 130\u00b0: {rep["transmission"]["at_50_deg"]:.0f}\u00b0 / {rep["transmission"]["at_130_deg"]:.0f}\u00b0', fontsize=9.5)
    ax = axs[2]; ax.plot(tsec, cv['crank_Nm'], color=RED, lw=2, label='design (sum of peaks)'); ax.plot(tsec, cv['crank_net_Nm'], color=ORANGE, lw=1.5, label='expected (net, lit/dark balance)')
    ax.axhline(LD['motor_M2_Nm'], color='k', lw=1.2); ax.text(1, LD['motor_M2_Nm'] - 18, f'NMRV-P 040/075 i1500 56B4: M2 {LD["motor_M2_Nm"]:.0f} N\u00b7m', fontsize=7.5)
    ax.axhline(SF['slip_torque_set_Nm'], color=ORANGE, lw=0.8, ls='--'); ax.text(1, SF['slip_torque_set_Nm'] + 5, f'slip setting \u2264 {SF["slip_torque_set_Nm"]} N\u00b7m (set on site)', fontsize=7, color=ORANGE)
    ax.set_ylim(0, 400); ax.set_xlabel('time (s)'); ax.set_ylabel('crank torque (N\u00b7m)'); ax.grid(alpha=0.3); ax.legend(fontsize=7, loc='center right')
    ax.set_title(f'crank torque max {LD["crank_torque_max_Nm"]:.0f} (net {LD["crank_torque_net_max_Nm"]:.0f}) \u2192 SF \u00d7{LD["safety_factor_design"]} (\u00d7{LD["safety_factor_net"]})', fontsize=9.5)
    ax = fig.add_axes([0.02, 0.06, 0.96, 0.42]); ax.axis('off')
    ax.text(0, 1,
            f'TORQUE RECHECK. Loads (v2 estimate, edge eyes 1:1): lattice {LD["per_job_peak_Nm"]["1"]}, funnels {LD["per_job_peak_Nm"]["2"]}, bobs {LD["per_job_peak_Nm"]["4"]}, panel-5 channels {LD["channels_Nm"]}, pivots {LD["pivots_Nm"]} N\u00b7m at the panels '
            f'\u2192 design = sum of peaks {LD["sum_of_peaks_Nm"]} N\u00b7m (no credit for balance), net {LD["net_peak_Nm"]}.\n'
            f'Rod force = panel torque / (754.9 x sin transmission) \u2264 {LD["rod_force_max_N"]} N. Crank torque = rod force x crank lever / 0.8 \u2264 {LD["crank_torque_max_Nm"]} N\u00b7m (at the ends d\u03b8/d\u03c8 \u2192 0, so the torque falls to 0 - the soft stops).\n'
            f'Gearmotor M2 {LD["motor_M2_Nm"]:.0f} N\u00b7m at 0.93 rpm \u2192 SAFETY FACTOR \u00d7{LD["safety_factor_design"]} on the design load, \u00d7{LD["safety_factor_net"]} on the expected load. Output power {LD["power_out_W"]} W (motor 90 W, double worm \u03b7 ~0.2).\n\n'
            'MOTOR (chosen, 230 V AC): Motovario NMRV-P 040/075 double worm, i = 1500, 56B4 0.09 kW 3~ \u2192 0.93 rpm, 371 N\u00b7m, self-locking. Israel: G.G. Yarom (Getter group, Motovario + Inovance rep) gg.co.il;\n'
            'equivalent NMRV 040/075 from DBY Motors (Be\'er Ya\'akov, dbymotors.co.il, 050-8335566). ~2,800 ILS (estimate - ask for a quote).\n'
            'DRIVE: Inovance MD200S0.4B-INT inverter, 1~230 V in / 3~230 V out. Speed = frequency: 50 Hz \u2192 0.93 rpm = 32 s per stroke; '
            f'{SF["vfd_Hz_for_30s"]} Hz \u2192 30 s; {SF["vfd_Hz_for_peak_27"]} Hz \u2192 {SF["s_per_stroke_for_peak_27"]} s (edge PEAK \u2264 27 mm/s).\n'
            f'Set: accel/decel 2 s, current limit ~120 % motor rating (electronic overload), terminal start only, NO auto-restart after power loss.\n'
            f'SPEED: at 30 s per stroke the panel edge averages {SF["edge_speed_avg_mm_s_30s"]} mm/s but peaks {SF["edge_speed_peak_mm_s_1rpm"]} mm/s mid-stroke (crank-rocker is sinusoidal). If 2.7 cm/s is a PEAK limit, run {SF["vfd_Hz_for_peak_27"]} Hz.\n\n'
            'NO chain / belt / coupling needed: the crank sits on the gearbox output shaft through the TORQUE LIMITER Tsubaki TL500-1 (47-210 N\u00b7m, bore 28 H7 + key).\n'
            f'Set the slip torque on site to 1.3-1.5 x the running torque (expected 60-180 N\u00b7m). At {SF["slip_torque_set_Nm"]} N\u00b7m a HELD panel sees \u2264 {SF["edge_force_at_slip_N"]} N at its edge mid-stroke (less with a lower setting).\n'
            'E-STOP: red mushroom (2 NC) opens the contactor that feeds the inverter AND the RUN input; restart only by the key switch + start button. Key switch + E-stop on the wall, dark side, N end, 1.2 m.\n'
            'DC ALTERNATIVE (fallback): NMRV030/063 i1500 + 24 V DC 90 W motor (AliExpress), Mean Well LRS-150-24 supply, PWM controller with current limit, E-stop in the 24 V line. I prefer the AC set: local, standard, spares.',
            fontsize=8.3, va='top', transform=ax.transAxes, linespacing=1.4)
    return save(fig, '08_motor_torque_check.png')

def sheet9():
    fig = sheet('9  BOM (EN) - items, spec, qty, where to buy in Israel, approx. price ILS (estimates, not quotes)', 9)
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.86]); ax.axis('off')
    rows = [[str(k + 1), b[0], b[1], str(b[2]), b[3], f'{b[4]:,}'] for k, b in enumerate(BM.BOM)]
    tot = sum(b[4] for b in BM.BOM)
    rows.append(['', 'TOTAL (approx.)', 'incl. VAT where retail; metalwork and electrician are rough', '', '', f'~{tot:,}'])
    tb = table(ax, rows, ['#', 'item', 'spec / part number', 'qty', 'where in Israel', 'ILS'], [0.025, 0.13, 0.42, 0.03, 0.34, 0.055], fs=7.3, wraps=[None, 26, 95, None, 75, None], row_h=0.02)
    for (r, c), cell in tb.get_celld().items():
        if r == len(rows): cell.set_text_props(weight='bold'); cell.set_facecolor('#e3f4e3')
    return save(fig, '09_BOM_EN.png'), tot

def sheet10(tot):
    fig = sheet('10  BOM (HE)', 10)
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.86]); ax.axis('off')
    rows = []
    for k, (b, h) in enumerate(zip(BM.BOM, BM.BOM_HE)):
        rows.append([f'{b[4]:,}', he(h[2]), str(b[2]), he(h[1]), he(h[0]), str(k + 1)])
    rows.append([f'~{tot:,}', '', '', he('סה"כ משוער (לא הצעת מחיר)'), he('סה"כ'), ''])
    tb = ax.table(cellText=rows, colLabels=[he('₪ בערך'), he('איפה לקנות'), he('כמות'), he('מפרט / מק"ט'), he('פריט'), '#'],
                  colWidths=[0.06, 0.25, 0.04, 0.42, 0.2, 0.03], loc='upper center', cellLoc='right')
    tb.auto_set_font_size(False); tb.set_fontsize(8.5)
    for (r, c), cell in tb.get_celld().items():
        cell.set_linewidth(0.4); cell.set_height(0.036)
        if r == 0: cell.set_facecolor('#dde3ea'); cell.set_text_props(weight='bold')
        if r == len(rows): cell.set_facecolor('#e3f4e3'); cell.set_text_props(weight='bold')
    return save(fig, '10_BOM_HE.png')

ASSEMBLY_EN = [
    'ASSEMBLY SEQUENCE',
    '1  Shop: make M1-M7 (sheets 4-7). Weld the 5 arms on ONE jig. Ream the 5 sleeves 14 H7 after welding. Primer + matte black. Do NOT drill the tie-bar pin holes yet.',
    '2  Site: mark the floor under each pivot (plumb) and the 3 setting marks per panel (table right). Check the pipe height at x 7.244, y -2.00.',
    '3  Clamps: 2 of her clamps per panel on the WEST vertical edge, clamp A top at 2680, clamp B bottom at 2520 (an 80 mm spacer block between the two clamps). Fixed flange (M10 hole) on the N face, screw on the S face.',
    '4  Arms: bolt each M1 through both clamps (M10x30 + nylock, 40 N.m). Check pin height 2610 and pin 750 / 85.5 with a tape from the pivot.',
    '5  Set ALL panels at exactly 90 deg (west edge end 513 W of the pivot, on the pivot E-W line; use a laser line along the partition line). Tape/wedge them.',
    '6  Lay the tie bar on stands at z 2564; fit the 5 pin plates + J2 joints to the arm tips (shoulder screws hand-tight), mark the 10 holes mid-slot, drill 9, bolt M8x50.',
    '7  Tab under the bar (M10x35). Bracket on the pipe: clamps + studs, slide until the crank plane is 2525-2535; gearbox axis 130 W of the pipe. Safety sling.',
    '8  Gearbox + TL500-1 + crank. Turn the crank by hand (motor OFF, TL loose) to the 50 deg point (crank points N, psi 6.5 deg).',
    '9  Rod: set 1285.0 c-c, fit SA 10 E on the crank, SAL 10 E under the tab tip (M10x45 + nylock). Turn the crank by hand through 2 full turns: nothing binds, nothing touches.',
    'ADJUSTMENT',
    'A  Both ends move together with the ROD: 1 turn of the tube = 3.0 mm = 0.3 deg (longer rod -> both ends +0.1 deg/mm).',
    'B  The SWING (80 deg) is set by the CRANK: 0.2 deg per mm (trim holes at 470 / 500 = -3 / +3 deg).',
    'C  Drive to the 50 end by hand; measure the W edge end mark (393 W, 330 N of the pivot). Correct with the rod. Check 130 (393 W, 330 S). Lock the jam nuts.',
    'D  Slip torque: start with the TL500-1 nut loose, tighten until it runs a full cycle without slipping, then add 1/4 turn (~1.3-1.5x). Mark nut + hub with paint.',
    'E  VFD: 54 Hz = 30 s per stroke, 34 Hz = 48 s (edge peak <= 27 mm/s). Accel/decel 2 s, current limit, no auto-restart.',
    'MAINTENANCE / SAFETY CHECKLIST',
    'weekly: E-stop test (must stop at once, restart only by key + start) | listen for new noises | look at the TL paint mark (slipped?)',
    'monthly: all nylocks and jam nuts (paint marks) | rod ends: few drops of oil / grease (or none if SAKAC) | clamp screws on the panels | gearbox oil leaks',
    'every 6 months: J2 sleeves turn freely, play < 0.3 mm | pipe clamps + studs tight, safety sling present | TL slip test with a torque wrench on the crank',
    'always: nobody on a ladder in the dark zone while running | keep >= 0.5 m gaps clear | E-stop + key switch reachable, dark side, N end, 1.2 m',
]
ASSEMBLY_HE = [
    'סדר הרכבה',
    '1  בסדנה: מכינים את M1–M7. מרתכים את 5 הזרועות על אותו ג\'יג. לא קודחים עדיין את חורי הפינים במוט המחבר.',
    '2  באתר: מסמנים על הרצפה את הנקודה מתחת לכל ציר ואת 3 סימני הכיוון של כל לוח. מודדים את גובה הצינור.',
    '3  קלמפים: 2 קלמפים שלך על הקצה האנכי המערבי, קלמפ A למעלה ב-2680, קלמפ B למטה ב-2520.',
    '4  זרועות: מבריגים כל זרוע דרך שני הקלמפים (M10x30 + אום נעילה). בודקים פין בגובה 2610, במרחק 750 מהציר.',
    '5  מעמידים את כל הלוחות בדיוק ב-90° (קצה מערבי 513 מ"מ ממערב לציר) ומקבעים זמנית.',
    '6  מניחים את המוט המחבר, מחברים את 5 לוחיות הפין לזרועות, מסמנים באמצע החריצים, קודחים ומבריגים M8.',
    '7  מבריגים את הזיז מתחת למוט. תולים את תושבת המנוע על הצינור ומזיזים בחריצים עד שהארכובה בגובה 2525–2535. כבל ביטחון.',
    '8  גיר + מצמד החלקה + ארכובה. מסובבים ביד לנקודת 50°.',
    '9  מוט: 1285 מ"מ בין המרכזים. מסובבים ביד שני סיבובים מלאים: שום דבר לא נתקע ולא נוגע.',
    'כיוון',
    'א  שני הקצוות זזים יחד עם אורך המוט: סיבוב של הצינור = 3 מ"מ = 0.3°.',
    'ב  טווח התנועה (80°) נקבע ע"י הארכובה: 0.2° למ"מ (חורי כיוון ב-470/500 = ‎-3°/+3°).',
    'ג  בודקים את סימני הרצפה ב-50° וב-130°, מתקנים באורך המוט ונועלים באומים.',
    'ד  מצמד ההחלקה: מהדקים עד שהמנגנון עובר סיבוב מלא בלי להחליק, ועוד רבע סיבוב. מסמנים בצבע.',
    'ה  ממיר התדר: 54 הרץ = 30 שניות לכיוון; 34 הרץ = 48 שניות (שיא 2.7 ס"מ/ש\').',
    'תחזוקה ובטיחות',
    'כל שבוע: בדיקת מפסק חירום | רעשים חדשים | סימן הצבע על המצמד',
    'כל חודש: אומים וסימני צבע | שמן לראשי המוט | ברגי הקלמפים | דליפת שמן בגיר',
    'כל חצי שנה: המפרקים מסתובבים חופשי | חבקי הצינור וכבל הביטחון | בדיקת החלקה עם מפתח מומנט',
    'תמיד: אף אחד על סולם באזור החשוך בזמן תנועה | מרווחים של 0.5 מ\' פנויים | מפסק חירום נגיש',
]

def text_sheet(n, title, lines, rtl=False):
    fig = sheet(title, n)
    ax = fig.add_axes([0.02, 0.06, 0.66 if not rtl else 0.96, 0.86]); ax.axis('off')
    y = 1.0
    HEADS = ('ASSEMBLY SEQUENCE', 'ADJUSTMENT', 'MAINTENANCE / SAFETY CHECKLIST')
    for ln in lines:
        if rtl:
            head = len(ln) < 20 and not ln[:1].isdigit()
            ax.text(1.0, y, he(ln), fontsize=11 if head else 9.5, weight='bold' if head else 'normal', ha='right', va='top', transform=ax.transAxes)
            y -= 0.05 if head else 0.043
        else:
            head = ln in HEADS; w = textwrap.wrap(ln, 118)
            if head: y -= 0.012
            ax.text(0, y, '\n'.join(w), fontsize=11 if head else 8.6, weight='bold' if head else 'normal', va='top', transform=ax.transAxes, linespacing=1.25)
            y -= 0.034 if head else 0.0215 * len(w) + 0.011
    if not rtl:
        ax = fig.add_axes([0.70, 0.33, 0.28, 0.50]); ax.axis('off')
        sm = rep['setting_marks']
        rows = [[k + '\u00b0', f'{v["west_edge_end_from_pivot_mm"][0]} / {v["west_edge_end_from_pivot_mm"][1]:+d}', f'{v["pin_from_pivot_mm"][0]} / {v["pin_from_pivot_mm"][1]:+d}'] for k, v in sm.items()]
        table(ax, rows, ['angle', 'W edge end (x / y) from pivot', 'pin (x / y) from pivot'], [0.2, 0.42, 0.38], fs=8.5)
        ax.text(0, 1.03, 'FLOOR SETTING MARKS (plumb down), mm\nx + = east, y + = north, same for every panel', fontsize=9, weight='bold', transform=ax.transAxes)
        ax.text(0, 0.62, f'Sensitivities (computed):\nrod +1 mm \u2192 50\u00b0 end {rep["sensitivity"]["rod +1 mm"]["d_min"]:+.1f}\u00b0, 130\u00b0 end {rep["sensitivity"]["rod +1 mm"]["d_max"]:+.1f}\u00b0\n'
                f'crank +1 mm \u2192 {rep["sensitivity"]["crank +1 mm"]["d_min"]:+.1f}\u00b0 / {rep["sensitivity"]["crank +1 mm"]["d_max"]:+.1f}\u00b0\n'
                f'with 485.0 / 1285.0 the swing is {rep["sweep"]["theta"][0]:.1f}\u00b0 \u2192 {rep["sweep"]["theta"][1]:.1f}\u00b0', fontsize=8.5, va='top', transform=ax.transAxes)
    return fig

def sheet11():
    fig = text_sheet(11, '11  ASSEMBLY SEQUENCE, SETTING 50 / 130 EXACTLY, ROD ADJUSTMENT, MAINTENANCE + SAFETY CHECKLIST', ASSEMBLY_EN)
    return save(fig, '11_assembly_adjustment_EN.png')
def sheet12():
    fig = text_sheet(12, '12  HE - assembly, adjustment, maintenance', ASSEMBLY_HE, rtl=True)
    return save(fig, '12_assembly_adjustment_HE.png')

if __name__ == '__main__':
    sheet1(); sheet2(); sheet3(); sheet4(); sheet5(); sheet6(); sheet7(); sheet8(); _, tot = sheet9(); sheet10(tot); sheet11(); sheet12()
    pdf = os.path.join(OUT, 'Pinrose_partition_drive_v3_FAB.pdf')
    with PdfPages(pdf) as pp:
        for f in PAGES: pp.savefig(f)
    print(pdf, 'BOM total', tot)
