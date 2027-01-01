# Fabrication drawings for the Pinrose partition drive v3.1 (artist's idea: her C-clamp + rod end in the spine hole = the
# tie-bar pin, no arms) -> cad/out_partition_drive/v3_1_fab/*.png + one multi-page PDF.
# Derived from partition_drive_v3_fab_draw.py. Geometry/numbers: partition_drive_v3_1_fab.py (re-parametrises v3 / v2);
# BOM/joints: partition_drive_v3_1_bom.py. Run: <cad venv>/bin/python cad/partition_drive_v3_1_fab_draw.py
import math, os, sys, textwrap, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MPoly, Rectangle, Circle, FancyBboxPatch, Arc
import partition_drive_v3_1_fab as W
import partition_drive_v3_1_bom as BM
V = W.V
PD = V.PD
RE = W.R8; DRE = RE['d']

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

OUT = W.OUT
rep, F = W.analyse()
json.dump(rep, open(os.path.join(OUT, '_calc_v3_1.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
YS = V.YS; T0, T1 = V.T0, V.T1; LK = rep['links']; ST = rep['states']; CL = rep['clear']; LD = rep['loads']; SF = rep['safety']; Z = W.Z
PIN = LK['pin']; FO = rep['forces_v3_1']; RO = rep['rod_end']; OC = rep['own_clear_mm']; DE = rep['direct_on_eyes']
RPIN = PIN['R_pin_mm']; TOFF = W.TIE_OFF * 1000
BM.PARTS = [p if p[0] != 'M4' else (p[0], p[1], p[2], p[3].replace('RHS 30x20x2', f'RHS 30x20x2 ({LK["tab"]["diag_len_mm"]:.0f} c-c)'), f'tip {LK["tab"]["reach_W_of_tiebar_mm"]:.0f} W of the tie bar, base {LK["tab"]["base_spacing_mm"]:.0f}') for p in BM.PARTS]
assert abs(LK['crank_mm'] - 352.5) < 0.01 and abs(LK['rod_cc_mm'] - 1152.5) < 0.01, 'update the M5/M6 numbers in partition_drive_v3_1_bom.PARTS'
A3 = (16.54, 11.69); DPI = 130
STEEL = '#55595f'; CORK = '#c8a27a'; RED = '#c0392b'; BLUE = '#1f5fa8'; ORANGE = '#e67e22'; GREEN = '#1e8449'; CLAMPC = '#e3e6ea'; GRID = '#c8c8c8'
PAGES = []
NSHEETS = 12

def Lm(p):
    p = np.asarray(p, float)
    if p.ndim == 1: return np.array([(p[0] - PD.LINE_X) * 1000, p[1] * 1000])
    return np.c_[(p[:, 0] - PD.LINE_X) * 1000, p[:, 1] * 1000]
def poly(ax, P, **kw):
    for g in (getattr(P, 'geoms', None) or [P]):
        ax.add_patch(MPoly(Lm(np.array(g.exterior.coords)), closed=True, **kw))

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
    fig.text(0.745, 0.037, 'Eily Levi - Pinrose partition drive v3.1  FABRICATION', fontsize=8.5, weight='bold')
    fig.text(0.745, 0.016, f'sheet {n}/{NSHEETS}  |  all dims mm, angles deg  |  2027-01-01  |  cad/partition_drive_v3_1_fab.py', fontsize=7)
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
        poly(ax, W.clamp_poly(y, t), fc=CLAMPC, ec='k', lw=0.3, alpha=alpha, zorder=5)
        poly(ax, W.screw_poly(y, t), fc='#888', ec='k', lw=0.3, alpha=alpha, zorder=6)
        poly(ax, W.rodend_poly(y, t), fc='#c9a227', ec='k', lw=0.3, alpha=alpha, zorder=7)
        poly(ax, W.bracket_poly(y, t), fc='#9aa0a6', ec='k', lw=0.3, alpha=alpha, zorder=6)
        ax.text(*(Lm(PD.O(y)) + [120, 70]), str(k + 1), fontsize=9, weight='bold', zorder=9, bbox=dict(boxstyle='circle', fc='w', ec='k', lw=0.5))
        if joints:
            ground(ax, Lm(PD.O(y)), s=40); jmark(ax, Lm(V.pin(y, t)), 'rodend', r=22)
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
        jmark(ax, Lm(V.pin(y3, t)), 'rodend', r=22, lab='J2 x10 (2 per panel)', off=(-620, 90))
        jmark(ax, Lm(B), 'rodend', r=24, lab='J5', off=(-200, -140)); jmark(ax, Lm(C), 'rodend', r=24, lab='J6', off=(-220, 80))
        jmark(ax, c, 'slip', r=24, lab='G2 + J7', off=(80, -170))
        ax.text(*(Lm(PD.O(YS[4])) + [80, -160]), 'G1 x5', fontsize=8, weight='bold', bbox=dict(fc='w', ec='k', lw=0.6, boxstyle='round', pad=0.15))
        ax.text(*(Lm([V.PIPE_X, F.C0[1]]) + [60, 250]), 'G3 x2', fontsize=8, weight='bold', bbox=dict(fc='w', ec='k', lw=0.6, boxstyle='round', pad=0.15))
    return C, B

def legend_joints(fig, x=0.012, y=0.115):
    ax = fig.add_axes([x, y - 0.09, 0.42, 0.1]); ax.set_xlim(0, 100); ax.set_ylim(0, 24); ax.axis('off')
    ground(ax, (3, 20), s=3); ax.text(6, 19, 'FIXED pivot / ground (G1 existing ceiling pivots, G2 crank axis, G3 pipe clamps)', fontsize=8, va='center')
    for k, (kind, t) in enumerate((('rodend', f'MOVING joint - ROD END = the PIN: her clamp + {RE["part"]}, 2 per panel on one vertical axis (J2 x10)'), ('rodend', 'MOVING joint - ROD END, spherical (J5 SAL 10 E, J6 SA 10 E)'),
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
        ax.text(-2250, -5600, f'eye bearing {s["arm_bearing_deg"]:.0f}\u00b0 (eye/tie-bar angle {s["arm_to_tiebar_deg"]:.0f}\u00b0)\nrod bearing {s["rod_bearing_deg"]:.1f}\u00b0, rod/crank {s["rod_to_crank_deg"]:.0f}\u00b0\n'
                f'transmission angle {s["transmission_angle_deg"]:.0f}\u00b0   d\u03b8/d\u03c8 {s["dth_dpsi"]:.2f}\npin 1 at ({s["pin1_local_mm"][0]}, {s["pin1_local_mm"][1]})  B ({s["B_local_mm"][0]}, {s["B_local_mm"][1]})  C ({s["C_local_mm"][0]}, {s["C_local_mm"][1]})',
                fontsize=7.5, va='top', family=plt.rcParams['font.family'])
        ax.set_xlim(-2350, 1300); ax.set_ylim(-6100, 350); ax.set_aspect('equal'); ax.axis('off')
        if j == 1:
            t = float(F.sw['th'][i])
            for k in range(4): dim(ax, (700, YS[k] * 1000), (700, YS[k + 1] * 1000), 0, f'{(YS[k]-YS[k+1])*1000:.0f}')
            dim(ax, (700, 0), (700, YS[0] * 1000), 0, f'{-YS[0]*1000:.0f}')
            y = YS[3]; dim(ax, Lm(PD.O(y)), Lm(V.pin(y, t)), 150, f'eye R {RPIN:.0f}', fs=7)
            x = V.tie_x(t); dim(ax, Lm([x, -0.2]), Lm([F.sw['B'][i][0], -0.2]), 0, f'tab {LK["tab"]["reach_W_of_tiebar_mm"]:.0f}', fs=7)
            dim(ax, Lm(F.C0), Lm(C), -90, f'crank {LK["crank_mm"]:.1f}', fs=7); dim(ax, Lm(C), Lm(B), 110, f'rod {LK["rod_cc_mm"]:.1f} c-c', fs=7)
            dim(ax, (Lm(F.C0)[0], 0), Lm(F.C0), 120, f'{-LK["C0_local_mm"][1]:.0f}', fs=7); dim(ax, (0, -5350), (Lm(F.C0)[0], -5350), 0, f'crank axis {-LK["C0_local_mm"][0]:.0f} W of the line', fs=7)
    legend_joints(fig)
    fig.text(0.44, 0.125, f'v3.1 = HER IDEA, no arms: the eye of a rod end in her clamp\'s spine is the pin ({RPIN:.0f} from the pivot, 2 per panel). Tie bar {TOFF:.0f} W of the eyes = parallelogram,\n'
             f'all 5 panels stay parallel. Tab tip B moves on a circle R {PIN["effective_mm"]} around a virtual centre (x {LK["virtual_rocker_centre_local_mm"][0]:.0f}, y {LK["virtual_rocker_centre_local_mm"][1]:.0f}). 1 crank turn = 50\u2192130\u219250 in 60 s.\n'
             f'Clearances over the full turn: tie bar \u2192 panels {CL["tie_bar->panels"]}, tab \u2192 panels {CL["tab->panels"]}, eye brackets \u2192 panels {OC["bracket M2 -> panels (plan, full height)"]:.0f} (constant, at the eye), '
             f'rod \u2192 panels {CL["rod->panels"]},\nclamp/rod end \u2192 other panels {CL["clamp/rod end/screw -> other panels"]}, tie bar \u2192 N wall {CL["tie_bar->N_wall"]} / pier {CL["tie_bar->pier"]}. Local coords: x from the partition line (W = \u2212), y from the N wall (S = \u2212).', fontsize=7.6, va='top')
    return save(fig, '01_GA_top_50_90_130.png')

def wrap(s, w): return '\n'.join(textwrap.wrap(str(s), w))

def table(ax, rows, cols, widths, fs=7.5, wraps=None, hdr='#dde3ea', row_h=None):
    if wraps: rows = [[wrap(c, w) if w else c for c, w in zip(r, wraps)] for r in rows]
    tb = ax.table(cellText=rows, colLabels=cols, colWidths=widths, loc='upper center', cellLoc='left')
    tb.auto_set_font_size(False); tb.set_fontsize(fs)
    for (r, c), cell in tb.get_celld().items():
        cell.set_linewidth(0.4)
        if r == 0:
            cell.set_facecolor(hdr); cell.set_text_props(weight='bold')
            nh = max(str(x).count('\n') for x in cols) + 1
            if nh > 1: cell.set_height(0.03 * nh + 0.01)
        else:
            nl = max(str(x).count('\n') for x in rows[r - 1]) + 1; cell.set_height((row_h or 0.022) * nl + 0.006)
    return tb

def sheet2():
    fig = sheet('2  LINKS (lengths, hole-to-hole, angles at 50 / 90 / 130) and JOINTS (fixed vs moving, bearing type + part number, why)', 2)
    ax = fig.add_axes([0.01, 0.50, 0.98, 0.42]); ax.axis('off')
    s50, s90, s130, s90b = ST['50'], ST['90 opening'], ST['130'], ST['90 closing']
    rows = [
        ['M1 pin x10', f'her clamp + {RE["part"]}: eye centre {RPIN:.0f} from the pivot axis (513 half panel + 5 spine + 30), {PIN["N_off_mm"]:+.1f} off the centre plane (spine hole mid-throat)', f'{s50["arm_bearing_deg"]:.0f}\u00b0', f'{s90["arm_bearing_deg"]:.0f}\u00b0', f'{s130["arm_bearing_deg"]:.0f}\u00b0', 'fixed to the panel; eye/tie-bar angle = panel angle 50 \u2192 90 \u2192 130; eyes z 2540 + 2660 on one axis'],
        ['M3 tie bar', f'hole pitch {" / ".join(str(v) for v in LK["tie_bar_hole_spacing_mm"])} (= pivot pitch), length {LK["tie_bar_len_mm"]}', '0\u00b0 (N-S)', '0\u00b0', '0\u00b0', f'translates only (never turns), {TOFF:.0f} W of the eyes'],
        ['M4 tab', f'tip B {LK["tab"]["reach_W_of_tiebar_mm"]:.0f} W of the bar, base {LK["tab"]["base_spacing_mm"]:.0f} at {LK["tab"]["base_y_from_pin1_mm"][0]:.0f} / {LK["tab"]["base_y_from_pin1_mm"][1]:.0f} from pin 1, diagonals {LK["tab"]["diag_len_mm"]:.0f}', '-90\u00b0 (W)', '-90\u00b0', '-90\u00b0', f'rigid on the bar, included angle {LK["tab"]["included_angle_deg"]:.0f}\u00b0'],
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
    fig = sheet('3  SIDE ELEVATION - all heights, set from HER CLAMPS (2 per panel = 2 eyes); grid pipe height unknown (2620-2760): hanger adjusts \u00b170', 3)
    ax = fig.add_axes([0.01, 0.55, 0.98, 0.38]); t = 90.0
    H = lambda y: -y * 1000
    ax.add_patch(Rectangle((-300, 2860), 6100, 90, fc='#e0e0e0', ec='k', hatch='//', lw=0.5)); ax.text(5000, 2905, 'CEILING SLAB 2860', fontsize=8, ha='center')
    ax.add_patch(Rectangle((-300, -60), 6100, 60, fc='#e0e0e0', ec='k', hatch='\\\\', lw=0.5)); ax.text(2600, -30, 'floor 0 - nothing at the floor', fontsize=8, ha='center', va='center', bbox=dict(fc='w', ec='none'))
    ax.add_patch(Rectangle((-250, -60), 250, 3010, fc='#d0d0d0', ec='k', hatch='xx', lw=0.5)); ax.add_patch(Rectangle((5196, -60), 300, 2920, fc='#d0d0d0', ec='k', hatch='xx', lw=0.5))
    ax.axhspan(Z['pipe_band'][0], Z['pipe_band'][1], xmin=0.03, xmax=0.97, color='#bbbbbb', alpha=0.25, zorder=0)
    ax.text(2600, 2800, 'dark-grid pipe \u00d848: centre anywhere 2620-2760 (band)', fontsize=7.5, ha='center', color='#555')
    for k, y in enumerate(YS):
        c = H(y); e = H(V.pin(y, t)[1])
        ax.add_patch(Rectangle((c - 52.5, 20), 105, 2830, fc=CORK, ec='#7a5a3a', lw=0.8, zorder=2))
        ax.add_patch(Rectangle((c - 30, 2850), 60, 10, fc='#777', ec='k', lw=0.4, zorder=3))
        ax.text(c, 1400, str(k + 1), fontsize=12, weight='bold', ha='center', bbox=dict(boxstyle='circle', fc='w', ec='k'), zorder=5)
        for z0, z1 in (Z['clampA'], Z['clampB']): ax.add_patch(Rectangle((c - 57.5, z0), 140, z1 - z0, fc=CLAMPC, ec='k', lw=0.4, zorder=4))
        ax.add_patch(Rectangle((e - 30, Z['back'][0]), 60, Z['back'][1] - Z['back'][0], fc='#9aa0a6', ec='k', lw=0.3, zorder=6))
        for ze in (Z['eyeA'], Z['eyeB']): ax.add_patch(Rectangle((e - 15, ze - 4), 30, 8, fc='#c9a227', ec='k', lw=0.3, zorder=7))
    p1, p5 = V.pin(YS[0], t), V.pin(YS[-1], t)
    ax.add_patch(Rectangle((H(p1[1]) - 100, Z['tie'][0]), H(p5[1]) - H(p1[1]) + 200, 20, fc='#2b2b2b', ec='k', zorder=7))
    cy = H(F.C0[1])
    ax.add_patch(Rectangle((cy - 100, Z['gearbox'][0]), 200, Z['gearbox'][1] - Z['gearbox'][0], fc='#202226', ec='k', zorder=8))
    ax.add_patch(Rectangle((cy - 60, Z['crank'][0]), LK['crank_mm'] * 0.9, 10, fc=ORANGE, ec='k', zorder=8))
    ax.text(cy, 2250, 'gearbox + crank\n(beside pipe x 7.244)', fontsize=7.5, ha='center', bbox=dict(fc='w', ec='none', alpha=0.8))
    ax.axhline(2400, color='k', lw=0.5, ls=':'); ax.text(5300, 2405, 'reach 2400', fontsize=7)
    for k in range(4): dim(ax, (H(YS[k]), 3000), (H(YS[k + 1]), 3000), 0, f'{(YS[k]-YS[k+1])*1000:.0f}', fs=7.5)
    dim(ax, (0, 3000), (H(YS[0]), 3000), 0, f'{-YS[0]*1000:.0f}', fs=7.5)
    ax.set_xlim(-320, 5550); ax.set_ylim(-80, 3080); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(f'looking EAST from the dark space, panels at 90\u00b0 (you see their WEST edges); mechanism band {Z["moving_low_at_panels"]}-{Z["moving_top"]} at the panels, under the 10 mm gap', fontsize=10, loc='left')
    # ---- zoom A: section through the eye axis, looking N; horizontal = mm WEST of the panel edge (spine inner face = 0)
    ax = fig.add_axes([0.005, 0.05, 0.40, 0.47])
    ex = 5 + W.E_EYE * 1000; bx0 = ex + TOFF - 28; b = RE['B'] / 2; d2 = RE['d2'] / 2; dk = 8.0
    ax.add_patch(Rectangle((-160, 2860), 480, 20, fc='#e0e0e0', ec='k', hatch='//', lw=0.5))
    ax.add_patch(Rectangle((-150, 2480), 150, 370, fc=CORK, ec='#7a5a3a')); ax.text(-75, 2490, 'panel\n(W end)', ha='center', fontsize=7)
    ax.add_patch(Rectangle((-30, 2850), 30, 10, fc='#777', ec='none'))
    for (z0, z1), ze in ((Z['clampA'], Z['eyeA']), (Z['clampB'], Z['eyeB'])):
        ax.add_patch(Rectangle((0, z0), 5, z1 - z0, fc=CLAMPC, ec='k', lw=0.6, zorder=4))
        ax.add_patch(Rectangle((-50, z0), 50, z1 - z0, fc='none', ec='k', lw=0.5, ls='--', zorder=4))
        ax.add_patch(Rectangle((5, ze - 8.5), RE['nut_t'], 17, fc='#999', ec='k', lw=0.4, zorder=5))
        ax.add_patch(Rectangle((0, ze - 5), ex - 22, 10, fc='#c9a227', ec='k', lw=0.4, zorder=4))
        ax.add_patch(Rectangle((ex - 22, ze - 6), 22 - d2 + 1, 12, fc='#c9a227', ec='k', lw=0.4, zorder=4))
        ax.add_patch(Rectangle((ex - d2, ze - RE['C1'] / 2), 2 * d2, RE['C1'], fc='#c9a227', ec='k', lw=0.5, zorder=5))
        ax.add_patch(Rectangle((ex - dk, ze - b), 2 * dk, 2 * b, fc='#e8e8e8', ec='k', lw=0.5, zorder=6))
        for wz in ((ze - b - 2, ze - b), (ze + b, ze + b + 2)): ax.add_patch(Rectangle((ex - dk, wz[0]), 2 * dk, 2, fc='#666', ec='k', lw=0.3, zorder=6))
    for (z0, z1) in (Z['earA'], Z['earB']): ax.add_patch(Rectangle((ex - 15, z0), bx0 + 8 - (ex - 15), z1 - z0, fc='#9aa0a6', ec='k', zorder=5))
    ax.add_patch(Rectangle((bx0, Z['back'][0]), 8, Z['back'][1] - Z['back'][0], fc='#9aa0a6', ec='k', zorder=5))
    for (z0, z1) in (Z['boltB_head'], Z['boltA_head']): ax.add_patch(Rectangle((ex - 8.5, z0), 17, z1 - z0, fc='#444', ec='k', zorder=7))
    for (z0, z1) in (Z['nutB_in'], Z['nutA_in']): ax.add_patch(Rectangle((ex - 8, z0), 16, z1 - z0, fc='#777', ec='k', zorder=7))
    ax.plot([ex, ex], [Z['boltB_head'][0] - 8, Z['boltA_head'][1] + 8], color='k', lw=0.6, ls='-.', zorder=8)
    tb0 = bx0 + 8
    ax.add_patch(Rectangle((tb0, Z['tie'][0]), 40, 20, fc='#2b2b2b', ec='k', zorder=5))
    ax.add_patch(Rectangle((tb0, Z['saddle'][0]), 40, 8, fc='#9aa0a6', ec='k', zorder=5))
    ax.add_patch(Rectangle((tb0 + 20 - 25, Z['tab_plate'][0]), 50, 8, fc='none', ec='k', ls='--', lw=0.6, zorder=4)); ax.add_patch(Rectangle((tb0 + 40, Z['tab'][0]), 120, 20, fc='none', ec='k', ls='--', lw=0.6, zorder=4))
    ax.axhline(Z['cables_dark_max'], color='#6a3d9a', lw=0.7, ls='--'); ax.text(-150, 2503, 'dark cables \u2264 2500', fontsize=7, color='#6a3d9a')
    ax.plot([0, 0], [2480, 2860], color='k', lw=0.5, ls='-.')
    dim(ax, (0, 2700), (5, 2700), 12, '5', fs=6); dim(ax, (5, 2700), (ex, 2700), 0, f'{W.E_EYE*1000:.0f}', fs=6.5)
    dim(ax, (ex, 2700), (tb0 + 20, 2700), 0, f'{TOFF:.0f} (eye \u2192 bar CL)', fs=6.5)
    dim(ax, (-100, Z['eyeB']), (-100, Z['eyeA']), 0, f'{Z["eyeA"]-Z["eyeB"]} (clamp spacer 80)', fs=6.5)
    dim(ax, (ex, 2495), (bx0, 2495), 0, f'{bx0-ex:.0f}', fs=6.5)
    calls = [((-15, 2855), 'slab 2860 / panel top 2850: the 10 mm gap stays EMPTY'),
             ((2, Z['clampA'][1] - 5), f'her clamp A {Z["clampA"][0]}-{Z["clampA"][1]}, spine on the edge (DATUM)'), ((2, Z['clampB'][0] + 5), f'her clamp B {Z["clampB"][0]}-{Z["clampB"][1]} (80 spacer block between A and B)'),
             ((8, Z['eyeA'] + 10), f'jam nut DIN 439 M{DRE} on the spine; shank cut flush inside the spine'),
             ((ex + 12, Z['eyeA'] - 1), f'{RE["part"]}: eye {Z["eyeA"]} / {Z["eyeB"]}, bore VERTICAL, {W.E_EYE*1000:.0f} past the spine'),
             ((ex, Z['boltA_head'][1] + 3), f'M{DRE}x35 8.8 head {Z["boltA_head"][0]:.1f}-{Z["boltA_head"][1]:.1f} + spacer 16x10.5x2 (inner ring only)'),
             ((ex + 30, Z['earA'][0] + 5), f'upper ear 30x10 {Z["earA"][0]:.1f}-{Z["earA"][1]:.1f}, nylock under it'),
             ((ex + 30, Z['earB'][0] + 5), f'lower ear 30x10 {Z["earB"][0]:.1f}-{Z["earB"][1]:.1f}, nylock on it'),
             ((bx0 + 4, 2610), f'back plate 60x8 {Z["back"][0]:.1f}-{Z["back"][1]:.1f} (M2)'),
             ((tb0 + 20, Z['saddle'][1] + 4), f'saddle 2584-2592 on the tie bar, M8x50 in slots \u00b110'),
             ((tb0 + 20, Z['tie'][0] + 10), 'tie bar RHS 40x20x2 2564-2584 (seen end-on)'),
             ((tb0 + 100, Z['tab'][0] + 10), f'(dashed, at its own stations) tab RHS 30x20 {Z["tab"][0]}-{Z["tab"][1]} (plates {Z["tab_plate"][0]}-{Z["tab_plate"][1]}); rod axis {Z["rod_axis"]} at the tip {LK["tab"]["reach_W_of_tiebar_mm"]:.0f} W'),
             ((ex, Z['boltB_head'][0] - 4), f'lowest moving at the panels: bolt head {Z["moving_low_at_panels"]} (TL hub at the motor 2512)')]
    for k, (xy, tt) in enumerate(calls):
        ax.text(xy[0], xy[1], str(k + 1), fontsize=6.5, color='w', weight='bold', ha='center', va='center', zorder=60, bbox=dict(boxstyle='circle,pad=0.15', fc=BLUE, ec='none'))
    ax.set_xlim(-160, 320); ax.set_ylim(2480, 2885); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title('ZOOM A: section through the EYE AXIS (panel at 90\u00b0, looking N, W to the right), true scale', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.405, 0.05, 0.16, 0.45]); ax.axis('off')
    ax.text(0, 1, '\n'.join(f'{k + 1}  {wrap(tt, 34)}'.replace('\n', '\n     ') for k, (xy, tt) in enumerate(calls)), fontsize=7.1, va='top', transform=ax.transAxes, linespacing=1.25)
    # ---- zoom B: motor bracket with pipe range (unchanged from v3)
    ax = fig.add_axes([0.565, 0.05, 0.215, 0.47])
    ax.add_patch(Rectangle((-420, 2860), 700, 20, fc='#e0e0e0', ec='k', hatch='//', lw=0.5))
    for zc, al, lab in ((2620, 0.5, 'pipe LOW 2620'), (2716, 0.9, 'survey 2716'), (2760, 0.5, 'pipe HIGH 2760')):
        ax.add_patch(Circle((0, zc), 24, fc='#ccc', ec='k', alpha=al, lw=0.6, zorder=3)); ax.text(35, zc, lab, fontsize=6.5, va='center')
    ax.add_patch(Rectangle((-74, Z['bracket'][0]), 10, Z['bracket'][1] - Z['bracket'][0], fc=STEEL, ec='k', zorder=5))
    ax.add_patch(Rectangle((-71, Z['slot'][0] - 5.5), 4, Z['slot'][1] - Z['slot'][0] + 11, fc='w', ec='k', lw=0.4, zorder=6))
    ax.plot([-64, -24], [2716, 2716], color='k', lw=3, zorder=4); ax.text(-44, 2735, 'clamp\nboss + M10', fontsize=5.5, ha='center')
    dim(ax, (-250, Z['slot'][0]), (-250, Z['slot'][1]), 0, 'slot \u00b170: pipe 2620-2760', fs=6.5)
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
           '10 mm top gap: EMPTY (nothing over the panels)\n'
           f'moving top {Z["moving_top"]} \u2192 slab: {Z["slab"] - Z["moving_top"]}\n'
           f'gearbox top 2715 \u2192 slab: {CL["z: gearbox top 2715 -> slab"]}\n'
           f'crank / rod top 2560 \u2192 pipe bottom\n   (worst: pipe centre 2620): {CL["z: crank/rod top 2560 -> lowest pipe bottom"]}\n'
           f'tie bar \u2192 panels: {CL["tie_bar->panels"]}\n'
           f'eye brackets \u2192 panels: {OC["bracket M2 -> panels (plan, full height)"]:.0f} (constant)\n'
           f'ears \u2192 own jam nut / clamp: {OC["bracket M2 -> clamps/screws/nuts (same z) own"]:.0f}\n'
           f'tab \u2192 panels: {CL["tab->panels"]}\n'
           f'rod / crank \u2192 panels: {CL["rod->panels"]} / {CL["crank->panels"]}\n'
           f'clamp/rod end \u2192 other panels: {CL["clamp/rod end/screw -> other panels"]}\n'
           f'tie bar \u2192 pipes (plan): {CL["tie_bar->pipes (plan)"]}\n'
           f'tie bar \u2192 N wall / pier: {CL["tie_bar->N_wall"]} / {CL["tie_bar->pier"]}\n'
           f'rod \u2192 tab members (same height): \u2265 {CL["rod (mid 88%)->tab members (z overlap)"] + 5}\n'
           f'lowest moving 2512 (TL hub) \u2192 dark cables 2500: {CL["z: lowest moving (TL hub 2512) -> dark cables 2500"]}\n\n'
           'RULE: the moving band is fixed by the CLAMPS\n(clamp B bottom 2520 = datum). Only the\nmotor bracket follows the pipe, through its\nslots. If the pipe centre is below 2620,\nmove the crank plane or ask me.')
    ax.text(0, 1, txt, fontsize=8, va='top', transform=ax.transAxes, linespacing=1.35)
    return save(fig, '03_side_elevation_heights.png')

# ---------------------------------------------------------------- part drawings
def sheet4():
    fig = sheet(f'4  PART M1 = HER CLAMP + ROD END {RE["part"]} (the pin) x10 - nothing to weld, 4 steps to prepare; rod-end size check', 4)
    ax = fig.add_axes([0.01, 0.47, 0.50, 0.45])
    no = PIN['N_off_mm']; ue = RPIN; h = 513
    ax.add_patch(Rectangle((330, -52.5), h - 330, 105, fc=CORK, ec='#7a5a3a')); ax.text(400, -30, 'panel (105 thick)', ha='center', fontsize=8)
    ax.add_patch(Rectangle((h, -82.5), 5, 140, fc=CLAMPC, ec='k', lw=0.6, zorder=4))
    ax.add_patch(Rectangle((h - 50, 52.5), 50, 5, fc=CLAMPC, ec='k', lw=0.6)); ax.add_patch(Rectangle((h - 50, -82.5), 50, 5, fc=CLAMPC, ec='k', lw=0.6))
    ax.add_patch(Rectangle((h - 25 - 5, -137.5), 10, 60, fc='#888', ec='k', lw=0.5)); ax.add_patch(Rectangle((h - 25 - 9.8, -147.5), 19.6, 10, fc='#666', ec='k', lw=0.5))
    ax.add_patch(matplotlib.patches.Ellipse((h - 25, -65), 26, 25, fc='#bbb', ec='k', lw=0.5)); ax.text(h - 60, -68, 'pad', fontsize=6.5, ha='right')
    ax.add_patch(Rectangle((h + 5, no - 8.5), RE['nut_t'], 17, fc='#999', ec='k', lw=0.5, zorder=5))
    ax.add_patch(Rectangle((h, no - 5), ue - 22 - h, 10, fc='#c9a227', ec='k', lw=0.5, zorder=4))
    ax.add_patch(Rectangle((ue - 22, no - 6), 22 - RE['d2'] / 2 + 1, 12, fc='#c9a227', ec='k', lw=0.5, zorder=4))
    ax.add_patch(Circle((ue, no), RE['d2'] / 2, fc='#c9a227', ec='k', zorder=5)); ax.add_patch(Circle((ue, no), 8, fc='#e8e8e8', ec='k', zorder=6)); ax.add_patch(Circle((ue, no), RE['d'] / 2, fc='w', ec='k', zorder=7))
    ax.add_patch(Rectangle((h - 13, no - 5), 13, 10, fc='none', ec=RED, lw=0.8, ls='--', zorder=6)); ax.text(h - 16, no + 14, 'CUT (13)', fontsize=6.5, color=RED, ha='right')
    ax.plot([300, 640], [0, 0], color='k', lw=0.4, ls='-.'); ax.text(335, 4, 'panel centre plane', fontsize=6.5)
    ax.plot([ue, ue], [-160, 120], color='k', lw=0.4, ls='-.')
    dim(ax, (330, 95), (h, 95), 0, '513 = half panel incl. edge profile (measure!)', fs=6.8); dim(ax, (h, 95), (h + 5, 95), 14, '5', fs=6.5); dim(ax, (h + 5, 95), (ue, 95), 0, f'{W.E_EYE*1000:.0f}', fs=7)
    dim(ax, (330, 130), (ue, 130), 0, f'EYE CENTRE {ue:.0f} from the pivot axis', fs=7.5)
    dim(ax, (ue + 30, 0), (ue + 30, no), 0, f'{no:+.1f}', fs=6.5); dim(ax, (h + 30, 52.5), (h + 30, -77.5), 38, 'throat 130', fs=6.5)
    ax.text(335, -200, 'N face = FIXED flange on ALL 10 clamps (screw + pad on the S face), so all 10 eyes sit at the same offset.\n'
            f'Eye centre {W.E_EYE*1000:.0f} \u00b10.3 past the spine on all 10 (gauge block): the 5 pin radii must be equal for the parallelogram.', fontsize=7.5, va='top')
    ax.set_xlim(320, 660); ax.set_ylim(-235, 150); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('PLAN at an eye (panel frame, W edge to the right), 1:1.6 on A3', fontsize=9.5, loc='left', weight='bold')
    # view from W onto the edge
    ax = fig.add_axes([0.52, 0.47, 0.22, 0.45])
    ax.add_patch(Rectangle((-52.5, 2480), 105, 230, fc=CORK, ec='#7a5a3a', alpha=0.6))
    for (z0, z1), ze in ((Z['clampA'], Z['eyeA']), (Z['clampB'], Z['eyeB'])):
        ax.add_patch(Rectangle((-57.5, z0), 140, z1 - z0, fc=CLAMPC, ec='k', lw=0.6, zorder=3))
        ax.add_patch(Rectangle((-no - 8.5 * 1.155, ze - 8.5), 17 * 1.155, 17, fc='#999', ec='k', lw=0.4, zorder=4))
        ax.add_patch(Rectangle((-no - RE['d2'] / 2, ze - RE['C1'] / 2), RE['d2'], RE['C1'], fc='#c9a227', ec='k', lw=0.5, zorder=5))
    ax.add_patch(Rectangle((-37.5, Z['clampB'][1]), 100, Z['clampA'][0] - Z['clampB'][1], fc='#f4e9d8', ec='k', lw=0.4, ls='--')); ax.text(12.5, 2600, 'spacer\nblock 80\n(setting only)', fontsize=6, ha='center', va='center')
    dim(ax, (95, Z['eyeB']), (95, Z['eyeA']), 0, '120', fs=7); dim(ax, (-95, Z['clampB'][0]), (-95, Z['clampB'][1]), 0, '40', fs=6.5)
    dim(ax, (-95, Z['clampB'][1]), (-95, Z['clampA'][0]), 0, '80', fs=6.5)
    ax.text(-82, 2700, 'N face  \u2190', fontsize=6.5); ax.text(20, 2700, '\u2192  S face', fontsize=6.5)
    ax.set_xlim(-115, 110); ax.set_ylim(2470, 2720); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('VIEW FROM W onto the edge (z abs.)', fontsize=9.5, loc='left', weight='bold')
    ax = fig.add_axes([0.75, 0.47, 0.24, 0.45]); ax.axis('off')
    ax.text(0, 1, 'PREPARE EACH OF HER 10 CLAMPS\n\n'
            f'1  Re-tap the spine hole M8 \u2192 M{DRE}: HSS-Co drill 8.5\n   through the old thread, tap M{DRE}, cutting oil, slow.\n'
            f'2  Screw in {RE["part"]} from OUTSIDE with a thin jam\n   nut (DIN 439 M{DRE}). Set the eye centre {W.E_EYE*1000:.0f}.0 past the\n   spine outer face with a gauge block, eye bore VERTICAL\n   (spirit level on a bolt in the eye). Jam nut 25 N\u00b7m.\n'
            f'3  CUT the shank flush with the INSIDE of the spine: it\n   would stick 13 mm into the throat and dent the edge.\n   (Alternative: drill \u00d711 x 15 into the panel edge -\n   it also locates the clamp.) Paint-mark the jam nut.\n'
            '4  On site: fixed flange on the N face, spine flat on\n   the edge, clamp B bottom at 2520, 80 spacer, clamp A\n   on top (eyes 2540 / 2660 on ONE vertical line:\n   plumb-bob through both bores). M10 screw firm.\n\n'
            f'Her M8 rod ends (photo 09) fit the same way\n(M8 spine, no re-tap) and are fine for a TRIAL;\nfor the permanent install use {RE["part"]} (table below).', fontsize=8, va='top', transform=ax.transAxes, linespacing=1.3)
    # options table
    ax = fig.add_axes([0.01, 0.06, 0.98, 0.37]); ax.axis('off')
    rows = []
    for k, o in RO['options'].items():
        rows.append([k, o['part'], f'{o["eye_load_running_N"]} / {o["eye_load_slip_N"]}', f'{o["shank_alt_MPa"]:.0f}', f'{o["shank_slip_MPa"]:.0f}',
                     f'\u00d7{o["SF_static_slip"]}', f'\u00d7{o["SF_fatigue"]}', f'\u00d7{o["C0_margin"]}', o['roll'], 'YES (recommended)' if o['ok'] and k.startswith(f'M{DRE} x2') else ('yes' if o['ok'] else 'NO')])
    tb = table(ax, rows, ['option', 'rod end', 'load per eye N\nrunning / panel held', 'shank bending\nalternating MPa', 'shank at slip\nMPa', 'static SF\n(350 MPa)', 'fatigue SF\n(50 MPa amp.)', 'C0 / load', 'bar roll', 'OK?'],
               [0.08, 0.08, 0.11, 0.09, 0.08, 0.07, 0.08, 0.06, 0.24, 0.11], fs=8, row_h=0.05)
    for (r, c), cell in tb.get_celld().items():
        if r > 0 and c == 9: cell.set_facecolor('#d8f0d8' if rows[r - 1][9] != 'NO' else '#f4d6d6')
    ax.text(0, 0.50, f'Loads: panel torque \u2264 {FO["panel_torque_running_max_Nm"]} N\u00b7m running (design peak per panel), {FO["panel_torque_held_panel_at_slip_Nm"]} N\u00b7m on ONE held panel at the slip setting; '
            f'lever {RPIN:.0f} (v3: 755) \u2192 pin force {FO["pin_force_running_N"]} / {FO["pin_force_slip_one_panel_held_N"]} N = \u00d7{FO["vs_v3_factor"]} of v3. '
            f'The eye is loaded SIDEWAYS, so the shank bends\nover {RO["shank_bending_arm_mm"]:.0f} mm (eye centre \u2192 jam-nut face). '
            f'ROLL: with ONE eye per panel the 5 balls lie on one line and the bar + {rep["roll"]["tab_kg"]} kg tab can turn about it ({rep["roll"]["roll_moment_Nm"]} N\u00b7m) - the tab would droop. '
            f'Two eyes 120 apart per panel make a hinge\n(+{rep["roll"]["F_roll_eye_N"]} N per eye). '
            f'VERDICT: 2 clamps + 2 rod ends per panel (she has 10 clamps), {RE["part"]}. The clamp holds >= 1 kN against pull-off ({rep["clamp"]["pull_off_component_N"]} N max); '
            'panel-edge twist is negligible.\n'
            f'Her literal version (tie bar straight over the eyes): {DE["bar CL 0 W of the eyes"]} at 50\u00b0/130\u00b0 - the panel corner swings {DE["panel corner reaches W of the eye line, max over 50-130 (mm)"]:.0f} mm W of the eye line. '
            f'So the bar runs {TOFF:.0f} W of the eyes on 5 small brackets (M2): {DE[f"bar CL {TOFF:.0f} W of the eyes"]} mm clear.', fontsize=8, va='top', transform=ax.transAxes, linespacing=1.35)
    return save(fig, '04_part_M1_clamp_rod_end.png')

def sheet5():
    fig = sheet('5  PART M2 EYE BRACKET x5 (joins the 2 eyes of a panel to the tie bar) and M3 TIE BAR (hole spacing)', 5)
    # plan, bar frame, pin at (0,0), x E to the right, y N up
    ax = fig.add_axes([0.01, 0.48, 0.30, 0.44])
    s0, s1 = -TOFF - 20, -TOFF + 20; b0 = -TOFF + 20
    ax.add_patch(Rectangle((-TOFF - 20, -160), 40, 320, fc='none', ec='k', ls='--', lw=0.7)); ax.text(-TOFF, -172, 'tie bar', fontsize=7, ha='center')
    ax.add_patch(Rectangle((s0, -50), 40, 100, fc='#9aa0a6', ec='k', zorder=3))
    for yy in (30, -30): ax.add_patch(FancyBboxPatch((-TOFF - 4.5, yy - 14.5), 9, 29, boxstyle='round,pad=0,rounding_size=4.5', fc='w', ec='k', zorder=5))
    ax.add_patch(Rectangle((b0, -30), 8, 60, fc='#7d838a', ec='k', zorder=4))
    ax.add_patch(Rectangle((b0 + 8, -15), -b0 - 8, 30, fc='#b5bac0', ec='k', zorder=3)); ax.add_patch(matplotlib.patches.Wedge((0, 0), 15, -90, 90, fc='#b5bac0', ec='k', zorder=3))
    ax.add_patch(Circle((0, 0), (DRE + 0.5) / 2, fc='w', ec='k', zorder=5))
    dim(ax, (b0 + 8, 40), (0, 40), 0, f'{-(b0 + 8):.0f}', fs=7.5); dim(ax, (-TOFF, 75), (0, 75), 0, f'{TOFF:.0f} (bar CL \u2192 eye)', fs=7.5)
    dim(ax, (25, -15), (25, 15), 0, '30', fs=7); dim(ax, (s0, -70), (s1, -70), 0, '40', fs=7); dim(ax, (s0 - 20, -50), (s0 - 20, 50), 0, '100', fs=7)
    dim(ax, (b0 - 5, -95), (b0 + 8, -95), 0, '8', fs=6.5); dim(ax, (b0 + 25, -30), (b0 + 25, 30), 0, '60', fs=6.5)
    ax.text(-160, 110, f'saddle flat 100x8, 40 long, 2 slots 9x29 (\u00b110 along the bar)\nback plate flat 60x8, {Z["back"][1]-Z["back"][0]:.0f} tall\n2 ears flat 30x10, {-(b0 + 8) + 15:.0f} long, end R15, hole \u00d7{DRE + 0.5}', fontsize=7.5, va='bottom')
    ax.set_xlim(-170, 45); ax.set_ylim(-185, 165); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M2 - plan (N up, E right), 1:1.7 on A3', fontsize=9.5, weight='bold', loc='left')
    # elevation looking N
    ax = fig.add_axes([0.31, 0.48, 0.30, 0.44])
    ax.add_patch(Rectangle((-TOFF - 20, Z['tie'][0]), 40, 20, fc='#2b2b2b', ec='k', zorder=3)); ax.text(-TOFF, Z['tie'][0] - 8, 'tie bar', fontsize=6.5, ha='center')
    ax.add_patch(Rectangle((s0, Z['saddle'][0]), 40, 8, fc='#9aa0a6', ec='k', zorder=4))
    ax.add_patch(Rectangle((b0, Z['back'][0]), 8, Z['back'][1] - Z['back'][0], fc='#7d838a', ec='k', zorder=4))
    for (z0, z1) in (Z['earA'], Z['earB']): ax.add_patch(Rectangle((b0 + 8, z0), -b0 - 8 + 15, z1 - z0, fc='#b5bac0', ec='k', zorder=4))
    ax.plot([0, 0], [Z['back'][0] - 20, Z['back'][1] + 20], color='k', lw=0.6, ls='-.')
    for (z0, z1) in (Z['earA'], Z['earB']): ax.add_patch(Rectangle((-(DRE + 0.5) / 2, z0), DRE + 0.5, z1 - z0, fc='w', ec='k', lw=0.4, zorder=5))
    for ze in (Z['eyeA'], Z['eyeB']): ax.add_patch(Rectangle((-15, ze - RE['C1'] / 2), 30, RE['C1'], fc='none', ec='#c9a227', lw=1, ls='--', zorder=5))
    dim(ax, (30, Z['back'][0]), (30, Z['back'][1]), 0, f'{Z["back"][1]-Z["back"][0]:.0f}', fs=7); dim(ax, (45, Z['earB'][1]), (45, Z['earA'][0]), 0, f'{Z["earA"][0]-Z["earB"][1]:.0f} \u00b10.3', fs=7)
    dim(ax, (-TOFF - 40, Z['eyeB']), (-TOFF - 40, Z['eyeA']), 0, '120 (eyes)', fs=7)
    dim(ax, (b0 + 8, Z['back'][1] + 12), (0, Z['back'][1] + 12), 0, f'{-(b0 + 8):.0f}', fs=7)
    dim(ax, (-TOFF - 60, Z['saddle'][0]), (-TOFF - 60, Z['back'][1]), 0, f'{Z["back"][1]-Z["saddle"][0]:.1f}', fs=6.5)
    ax.text(-150, 2700, 'weld: back plate to saddle + both ears, fillet a4 all round.\nAFTER welding drill both ear holes \u00d7' f'{DRE + 0.5} IN ONE SETUP\n(coaxial \u00b10.2, square to the saddle \u00b10.3\u00b0). Ears parallel.', fontsize=7.5, va='bottom')
    ax.set_xlim(-160, 70); ax.set_ylim(2500, 2760); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M2 - elevation looking N (z absolute)', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.63, 0.48, 0.36, 0.44]); ax.axis('off')
    S = rep['strength']
    ax.text(0, 1, f'JOINT J2 = the eye of {RE["part"]} between an ear and a spacer:\n'
            f'bolt M{DRE}x35 8.8 from outside (head below the lower eye, above the\nupper eye), spacer washer 16x10.5x2 on both sides of the INNER\n'
            'RING ONLY, nylock on the inner side of the ear, 35 N\u00b7m.\n'
            'The inner ring is clamped and must not turn on the bolt - the\n+-40\u00b0 swing happens between the ball and the housing (steel/steel,\n'
            'grease through the nipple every 6 months; it is made for slow\noscillation). Tilt allowance 12\u00b0 takes the pivot misalignment.\n\n'
            'WHY A BRACKET AND NOT "BAR STRAIGHT ON THE EYES":\n'
            f'at 50\u00b0 and 130\u00b0 the panel corner swings {DE["panel corner reaches W of the eye line, max over 50-130 (mm)"]:.0f} mm W of the eye\nline, '
            f'so a bar ON the eyes hits the panels. With the bar {TOFF:.0f} W:\n{CL["tie_bar->panels"]} mm clear.\n\n'
            'WHY 2 EYES ON ONE BRACKET: one ball per panel = the bar + tab\ncan ROLL about the ball line. Two balls 120 apart = a hinge.\n\n'
            f'design eye force {S["design_eye_force_N"]} N (2 x held-panel case): ear root\n{S["ear_root_moment_Nm"]} N\u00b7m \u2192 {S["ear_stress_MPa"]} MPa (S235: \u00d7{235 / S["ear_stress_MPa"]:.1f})',
            fontsize=8.2, va='top', transform=ax.transAxes, linespacing=1.3)
    # tie bar (as v3)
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
    dim(ax, (xs[0], -25), (100 - tb[0], -25), 0, f'{-tb[0]:.0f}', fs=7.5, col=ORANGE); dim(ax, (100 - tb[0], -25), (100 - tb[1], -25), 0, f'{LK["tab"]["base_spacing_mm"]:.0f}', fs=7.5, col=ORANGE)
    ax.text(0, 105, f'Bracket stations from the N end: {", ".join(str(c) for c in cum)} (pitch = pivot pitch 960/810/810/810). At each station 2 holes \u00d79 at \u00b130 along the bar, vertical through both walls, for M8x50 (saddle of M2).  '
            f'Tab holes (orange) 2 x \u00d711 at \u00b125 around {100 - tb[0]:.0f} and {100 - tb[1]:.0f}, for M10x35 (tab base plates under the bar).\n'
            'DRILL THE STATION HOLES ON SITE: clamps + rod ends on all panels, all panels at exactly 90\u00b0 (sheet 11), hang the 5 brackets on their eyes, lay the bar under the saddles and mark through the slots (mid-slot).  '
            f'Bar z 2564-2584, {TOFF:.0f} W of the eyes. Max force {LD["rod_force_max_N"]} N running; buckling between stations {rep["strength"]["tie_bar_buckling_kN"]} kN. Ends capped.', fontsize=8, va='bottom')
    ax.set_xlim(-60, Lt + 60); ax.set_ylim(-90, 200); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M3 TIE BAR - top view, N end on the left (scale ~1:12)', fontsize=9.5, weight='bold', loc='left')
    return save(fig, '05_part_M2_eye_bracket_M3_tie_bar.png')

def sheet6():
    fig = sheet('6  PARTS M4 TAB, M5 CRANK, M6 CONNECTING ROD (with length adjustment)', 6)
    ax = fig.add_axes([0.01, 0.40, 0.48, 0.52])
    reach = LK['tab']['reach_W_of_tiebar_mm']; half = LK['tab']['base_spacing_mm'] / 2
    ax.add_patch(Rectangle((-20, -400), 40, 800, fc='#cfd3d8', ec='k', ls='--')); ax.text(30, 380, 'tie bar (above)', fontsize=7)
    for s_ in (1, -1):
        a = np.array([0, s_ * half]); b = np.array([-reach, 0]); d = (b - a) / np.linalg.norm(b - a); n = np.array([-d[1], d[0]]) * 15
        ax.add_patch(MPoly([a + n, b + n, b - n, a - n], closed=True, fc='#555', ec='k', alpha=0.9))
        ax.add_patch(Rectangle((-25, s_ * half - 40), 50, 80, fc='#9aa0a6', ec='k', zorder=3))
        for dy in (-25, 25): ax.add_patch(Circle((0, s_ * half + dy), 5.5, fc='w', ec='k', zorder=4))
    ax.add_patch(Rectangle((-reach - 50, -40), 100, 80, fc='#9aa0a6', ec='k', zorder=3)); ax.add_patch(Circle((-reach, 0), 5.25, fc='w', ec='k', zorder=4))
    dim(ax, (-reach, -120), (0, -120), 0, f'{reach:.1f} (B to tie-bar CL)', fs=8); dim(ax, (60, -half), (60, half), 0, f'{2 * half:.0f}', fs=8)
    dim(ax, (-reach, 0), (0, half), 40, f'{LK["tab"]["diag_len_mm"]:.0f} c-c', fs=7.5)
    ax.text(-reach, 80, f'B: \u00d710.5 for M10x45 + rod end SAL 10 E UNDER the tip plate\nB is {-LK["tab"]["B_y_from_pin1_mm"]:.0f} S of pin 1 (y)', fontsize=7.5)
    ax.text(-reach, -300, 'diagonals RHS 30x20x2 S235 (flat), tip plate 100x80x8,\nbase plates 80x50x8 (2 x \u00d711 at \u00b125) bolted UNDER the tie bar\nwith M10x35 + nylock. Diagonals z 2536-2556, plates 2556-2564.\nWeld on a flat table; B must be square to the bar CL (\u00b11 mm).', fontsize=7.5)
    ax.set_xlim(-reach - 120, 160); ax.set_ylim(-420, 420); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('M4 TAB - plan, N up', fontsize=9.5, weight='bold', loc='left')
    ax = fig.add_axes([0.51, 0.55, 0.48, 0.37])
    r = LK['crank_mm']
    ax.add_patch(Rectangle((0, -25), r, 50, fc=ORANGE, ec='k', alpha=0.85)); ax.add_patch(Circle((0, 0), 45, fc=ORANGE, ec='k', alpha=0.85)); ax.add_patch(matplotlib.patches.Wedge((r, 0), 25, -90, 90, fc=ORANGE, ec='k', alpha=0.85))
    ax.add_patch(Circle((0, 0), 30, fc='w', ec='k')); ax.text(0, 0, 'TL500-1\ncentre\nmember\nbore', fontsize=5.5, ha='center', va='center')
    for rr, ls in ((r, '-'), (r - 15, ':'), (r + 15, ':')): ax.add_patch(Circle((rr, 0), 5.25, fc='w', ec='k', ls=ls, zorder=4))
    dim(ax, (0, 60), (r, 60), 0, f'{r:.1f} \u00b10.2', fs=8.5); dim(ax, (r - 15, -50), (r, -50), 0, '15', fs=7); dim(ax, (r, -50), (r + 15, -50), 0, '15', fs=7)
    ax.text(0, -95, f'flat 50x10 S355 (hub end \u00d790); main pin hole \u00d710.5 at {r:.1f}. Optional trim holes at {r-15:.1f} / {r+15:.1f}: swing \u2212{30 * rep["sensitivity"]["crank +1 mm"]["d_max"]:.1f}\u00b0 / +{30 * rep["sensitivity"]["crank +1 mm"]["d_max"]:.1f}\u00b0 ({2 * rep["sensitivity"]["crank +1 mm"]["d_max"]:.2f}\u00b0 of swing per mm).\nHub bore = centre-member bore of the Tsubaki TL500-1 (bush OD, per the Tsubaki table), faces flat and parallel 0.05.\nRod end SA 10 E ON TOP of the crank with washer 2, bolt M10x45 8.8 from below, nylock on top. z 2525-2535.', fontsize=7.5, va='top')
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
            f'Rod force = panel torque / ({PIN["effective_mm"]} x sin transmission) \u2264 {LD["rod_force_max_N"]} N. Crank torque = rod force x crank lever / 0.8 \u2264 {LD["crank_torque_max_Nm"]} N\u00b7m (at the ends d\u03b8/d\u03c8 \u2192 0, so the torque falls to 0 - the soft stops).\n'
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
    '1  Shop: make M2-M7 (sheets 5-7). Drill the 2 ear holes of each M2 in ONE setup after welding (coaxial). Primer + matte black. Do NOT drill the tie-bar station holes yet. No arms, no jig.',
    f'2  Her 10 clamps (sheet 4): re-tap the spine hole M{DRE}, screw in {RE["part"]} + thin jam nut, eye centre {W.E_EYE*1000:.1f} past the spine (gauge block, all 10 within 0.3), bore vertical, cut the shank flush inside the spine.',
    '3  Site: plumb-mark each pivot on the floor and the 3 setting marks per panel (table right). Check the pipe height at x 7.244, y -2.00. Measure the real half panel (pivot axis to edge face): if it is not 513, take crank/rod from the R table.',
    '4  Clamps: 2 per panel on the WEST vertical edge, fixed flange on the N face: clamp B bottom at 2520, 80 mm spacer block, clamp A on top. Both eyes on ONE plumb line (plumb bob through both bores). M10 screws firm, then remove the spacer.',
    '5  Set ALL panels at exactly 90 deg (W edge end 513 W of the pivot, on its E-W line; laser line along the partition line). Wedge them.',
    f'6  Hang each M2 on the 2 eyes of its panel (M{DRE}x35 + spacer washers on the inner rings + nylock, hand-tight). Lay the tie bar on stands at z 2564 under the 5 saddles, mark the 10 holes mid-slot, drill 9, bolt M8x50. Then tighten the eye bolts to 35 N.m.',
    '7  Tab under the bar (M10x35). Bracket on the pipe: clamps + studs, slide until the crank plane is 2525-2535; gearbox axis 130 W of the pipe. Safety sling.',
    f'8  Gearbox + TL500-1 + crank {LK["crank_mm"]:.1f}. Turn the crank by hand (motor OFF, TL loose) to the 50 deg point (crank points N, psi {ST["50"]["psi_deg_from_north"]:.0f} deg).',
    f'9  Rod: set {LK["rod_cc_mm"]:.1f} c-c, SA 10 E on the crank, SAL 10 E under the tab tip (M10x45 + nylock). Turn the crank by hand through 2 full turns: nothing binds, nothing touches, the bar does not roll.',
    'ADJUSTMENT',
    f'A  Both ends move together with the ROD: 1 turn of the tube = 3.0 mm = {3 * rep["sensitivity"]["rod +1 mm"]["d_min"]:.1f} deg (longer rod -> both ends +{rep["sensitivity"]["rod +1 mm"]["d_min"]:.2f} deg/mm).',
    f'B  The SWING (80 deg) is set by the CRANK: +1 mm = {rep["sensitivity"]["crank +1 mm"]["d_min"]:+.2f} deg at 50 and {rep["sensitivity"]["crank +1 mm"]["d_max"]:+.2f} deg at 130 (trim holes at {LK["crank_mm"]-15:.1f} / {LK["crank_mm"]+15:.1f} = -/+ {abs(15*(rep["sensitivity"]["crank +1 mm"]["d_max"]-rep["sensitivity"]["crank +1 mm"]["d_min"])):.0f} deg of swing).',
    'C  Drive to the 50 end by hand; measure the W edge end mark (393 W, 330 N of the pivot). Correct with the rod. Check 130 (393 W, 330 S). Lock the jam nuts.',
    'D  Slip torque: start with the TL500-1 nut loose, tighten until it runs a full cycle without slipping, then add 1/4 turn (~1.3-1.5x). Mark nut + hub with paint.',
    f'E  VFD: {SF["vfd_Hz_for_30s"]} Hz = 30 s per stroke, {SF["vfd_Hz_for_peak_27"]} Hz = {SF["s_per_stroke_for_peak_27"]} s (edge peak <= 27 mm/s). Accel/decel 2 s, current limit, no auto-restart.',
    'MAINTENANCE / SAFETY CHECKLIST',
    'weekly: E-stop test (must stop at once, restart only by key + start) | listen for new noises | look at the TL paint mark (slipped?)',
    'monthly: nylocks, the 10 jam nuts on the clamps and the rod jam nuts (paint marks) | clamp screws on the panels | gearbox oil leaks',
    'every 6 months: 1 shot of grease in each of the 12 rod ends (nipple) | eye play: lift the bar end, < 0.3 mm | pipe clamps + studs, safety sling | TL slip test with a torque wrench',
    'always: nobody on a ladder in the dark zone while running | keep >= 0.5 m gaps clear | E-stop + key switch reachable, dark side, N end, 1.2 m',
]
ASSEMBLY_HE = [
    'סדר הרכבה',
    '1  בסדנה: מכינים את M2–M7. את שני החורים בכל תושבת עין קודחים יחד אחרי הריתוך. אין זרועות ואין ג\'יג. לא קודחים עדיין את המוט המחבר.',
    f'2  הקלמפים שלך (10): מרחיבים את החור בגב ל-M{DRE}, מבריגים ראש מוט עם אום נעילה, מרכז העין {W.E_EYE*1000:.0f} מ"מ מחוץ לגב, הקדח אנכי, וחותכים את הבורג בקו הפנימי של הגב.',
    '3  באתר: מסמנים על הרצפה את הנקודה מתחת לכל ציר ואת סימני הכיוון. מודדים את גובה הצינור ואת חצי רוחב הלוח (513?).',
    '4  קלמפים: 2 לכל לוח על הקצה המערבי, הלסת הקבועה בצד הצפוני. קלמפ B למטה ב-2520, בלוק מרווח 80, קלמפ A מעליו. שתי העיניים על אנך אחד.',
    '5  מעמידים את כל הלוחות בדיוק ב-90° (קצה מערבי 513 מ"מ ממערב לציר) ומקבעים זמנית.',
    '6  תולים כל תושבת על שתי העיניים של הלוח, מניחים את המוט המחבר מתחת, מסמנים באמצע החריצים, קודחים ומבריגים M8. אחר כך מהדקים את ברגי העיניים.',
    '7  מבריגים את הזיז מתחת למוט. תולים את תושבת המנוע על הצינור ומזיזים בחריצים עד שהארכובה בגובה 2525–2535. כבל ביטחון.',
    f'8  גיר + מצמד החלקה + ארכובה {LK["crank_mm"]:.1f}. מסובבים ביד לנקודת 50°.',
    f'9  מוט: {LK["rod_cc_mm"]:.1f} מ"מ בין המרכזים. מסובבים ביד שני סיבובים מלאים: שום דבר לא נתקע, לא נוגע, והמוט לא מתגלגל.',
    'כיוון',
    f'א  שני הקצוות זזים יחד עם אורך המוט: סיבוב של הצינור = 3 מ"מ = {3 * rep["sensitivity"]["rod +1 mm"]["d_min"]:.1f}°.',
    f'ב  טווח התנועה (80°) נקבע ע"י הארכובה: חורי כיוון ב-{LK["crank_mm"]-15:.0f}/{LK["crank_mm"]+15:.0f}.',
    'ג  בודקים את סימני הרצפה ב-50° וב-130°, מתקנים באורך המוט ונועלים באומים.',
    'ד  מצמד ההחלקה: מהדקים עד שהמנגנון עובר סיבוב מלא בלי להחליק, ועוד רבע סיבוב. מסמנים בצבע.',
    f'ה  ממיר התדר: {SF["vfd_Hz_for_30s"]} הרץ = 30 שניות לכיוון; {SF["vfd_Hz_for_peak_27"]} הרץ = {SF["s_per_stroke_for_peak_27"]} שניות (שיא 2.7 ס"מ/ש\').',
    'תחזוקה ובטיחות',
    'כל שבוע: בדיקת מפסק חירום | רעשים חדשים | סימן הצבע על המצמד',
    'כל חודש: אומים וסימני צבע, כולל 10 אומי הנעילה בקלמפים | ברגי הקלמפים | דליפת שמן בגיר',
    'כל חצי שנה: גריז בכל 12 ראשי המוט (פטמה) | חופש בעיניים < 0.3 מ"מ | חבקי הצינור וכבל הביטחון | בדיקת החלקה',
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
            y -= 0.034 if head else 0.0175 * len(w) + 0.008
    if not rtl:
        ax = fig.add_axes([0.70, 0.33, 0.28, 0.50]); ax.axis('off')
        sm = rep['setting_marks']
        rows = [[k + '\u00b0', f'{v["west_edge_end_from_pivot_mm"][0]} / {v["west_edge_end_from_pivot_mm"][1]:+d}', f'{v["eye_from_pivot_mm"][0]} / {v["eye_from_pivot_mm"][1]:+d}'] for k, v in sm.items()]
        table(ax, rows, ['angle', 'W edge end (x / y) from pivot', 'eye (x / y) from pivot'], [0.2, 0.42, 0.38], fs=8.5)
        ax.text(0, 1.03, 'FLOOR SETTING MARKS (plumb down), mm\nx + = east, y + = north, same for every panel', fontsize=9, weight='bold', transform=ax.transAxes)
        ax.text(0, 0.62, f'Sensitivities (computed):\nrod +1 mm \u2192 50\u00b0 end {rep["sensitivity"]["rod +1 mm"]["d_min"]:+.1f}\u00b0, 130\u00b0 end {rep["sensitivity"]["rod +1 mm"]["d_max"]:+.1f}\u00b0\n'
                f'crank +1 mm \u2192 {rep["sensitivity"]["crank +1 mm"]["d_min"]:+.1f}\u00b0 / {rep["sensitivity"]["crank +1 mm"]["d_max"]:+.1f}\u00b0\n'
                f'with {LK["crank_mm"]:.1f} / {LK["rod_cc_mm"]:.1f} the swing is {rep["sweep"]["theta"][0]:.1f}\u00b0 \u2192 {rep["sweep"]["theta"][1]:.1f}\u00b0', fontsize=8.5, va='top', transform=ax.transAxes)
        ax2 = fig.add_axes([0.70, 0.07, 0.28, 0.22]); ax2.axis('off')
        rows = [[f'{r["R_pin_mm"]}', f'{r["crank_mm"]:.1f}', f'{r["rod_mm"]:.1f}', f'{r["theta"][0]:.1f}-{r["theta"][1]:.1f}', f'{r["transmission_min"]:.0f}\u00b0'] for r in rep['R_table']]
        table(ax2, rows, ['eye radius R', 'crank', 'rod c-c', 'swing', 'min transm.'], [0.22, 0.18, 0.2, 0.22, 0.18], fs=8.5, row_h=0.1)
        ax2.text(0, 1.06, 'R TABLE: measure pivot axis \u2192 edge face (513?) + 5 spine\n+ 30 eye = R. Same crank axis, same tab; cut the crank / rod to this:', fontsize=8.5, weight='bold', transform=ax2.transAxes)
    return fig

def sheet11():
    fig = text_sheet(11, '11  ASSEMBLY SEQUENCE, SETTING 50 / 130 EXACTLY, ROD ADJUSTMENT, MAINTENANCE + SAFETY CHECKLIST', ASSEMBLY_EN)
    return save(fig, '11_assembly_adjustment_EN.png')
def sheet12():
    fig = text_sheet(12, '12  HE - assembly, adjustment, maintenance', ASSEMBLY_HE, rtl=True)
    return save(fig, '12_assembly_adjustment_HE.png')

if __name__ == '__main__':
    sheet1(); sheet2(); sheet3(); sheet4(); sheet5(); sheet6(); sheet7(); sheet8(); _, tot = sheet9(); sheet10(tot); sheet11(); sheet12()
    pdf = os.path.join(OUT, 'Pinrose_partition_drive_v3_1_FAB.pdf')
    with PdfPages(pdf) as pp:
        for f in PAGES: pp.savefig(f)
    print(pdf, 'BOM total', tot)
