# Pinrose partition drive v2 - geometry + safety gaps + cable strokes + loads + crank-rocker (concept, no print files).
# v2 changes (artist 2026-12-30): the C-clamp grips the panel's VERTICAL edge (nothing over the top: <= 10 mm under the
# slab), the WHOLE mechanism is on the DARK (west) side, PARAMETRIC panel count / pivots / swing, max-safe swing search,
# cable strokes per eye radius (+ 2:1 movable pulley), motor / crank check per option.
# Frame: plan metres, x east, y north, N wall y = 0, partition line x = 8.525 (from the N wall to the X-pier at y -5.196).
# Panel angle theta to the line; U = (sin t, -cos t) points to the EAST (+U, lit) edge for 0 < t < 180, so the -U edge is
# ALWAYS the west (dark) edge -> the clamp + arm go on the -U edge.
# Run: <cad venv>/bin/python cad/partition_drive_v2.py   (env: PD_N, PD_TH0, PD_TH1, PD_PIVOTS="-0.93,-2.0,...")
import math, json, os
import numpy as np
from shapely.geometry import Polygon, LineString, Point

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out_partition_drive', 'v2')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- site (room_v7 / layout3b)
LINE_X = 8.525; LINE_END = -5.196
CEIL = 2.860; PANEL_TOP = 2.850
HALF = 0.513           # 1000 panel + ~13 mm edge profile per end (conservative)
T = 0.105              # artist, measured
_pu = (8.364 - 8.525, -6.447 + 5.196); _pl = math.hypot(*_pu); _pn = (_pu[1] / _pl, -_pu[0] / _pl)
_pn = (-abs(_pn[0]), _pn[1] if _pn[0] < 0 else -_pn[1])
PIER_PTS = [(8.525, -5.196), (8.364, -6.447), (8.364 + 0.30 * _pn[0], -6.447 + 0.30 * _pn[1]), (8.525 + 0.30 * _pn[0], -5.196 + 0.30 * _pn[1])]
PIER = Polygon(PIER_PTS)                       # X-pier: 30 cm column body WEST of the line, from the line end south
NWALL = LineString([(5.0, 0.0), (12.0, 0.0)])
PIPE_Z = 2.716; PIPE_D = 0.048                 # grid pipes (layout3b), bottom 2.692
DARK_PIPES = [((7.244, -1.028), (7.244, -5.178)), ((7.23, -1.014), (3.098, -1.014)), ((7.23, -2.998), (1.028, -2.998)),
              ((7.23, -5.192), (1.028, -5.192)), ((5.157, -7.364), (5.157, -1.028)), ((5.167, -7.368), (7.234, -5.202))]
LIT_PIPES = [((9.906, -1.028), (9.906, -5.171)), ((9.92, -1.014), (12.4, -1.014)), ((9.92, -3.01), (12.4, -3.01)),
             ((9.92, -5.185), (12.4, -5.185)), ((9.917, -5.194), (12.396, -7.355))]
GAP_MIN = 0.50                                 # artist rule: >= 0.5 m free everywhere
TUBE_MIN = 0.10                                # my rule: the funnel tube (gap 1/2) keeps >= 10 cm from every panel
TUBE_R = 0.010

# ---------------------------------------------------------------- parameters
NP = int(os.environ.get('PD_N', 5))
DEG = np.arange(25, 156)                       # angle grid for the searches

def U(t): t = math.radians(t); return np.array([math.sin(t), -math.cos(t)])
def N(t): t = math.radians(t); return np.array([math.cos(t), math.sin(t)])
def O(y): return np.array([LINE_X, y])
def rect(y, t, half=HALF, th=T):
    c = O(y); u = U(t) * half; n = N(t) * th / 2
    return Polygon([c + u + n, c - u + n, c - u - n, c + u - n])
def ext(t): t = math.radians(t); return HALF * abs(math.cos(t)) + T / 2 * math.sin(t)

# ---------------------------------------------------------------- safety gaps (exact, shapely) over a swing
def gaps(ys, t0, t1, parked=None, n=46):
    ths = np.linspace(t0, t1, n); g = dict(wall=9.0, pier=9.0, pp=9.0, tube=9.0)
    ym = (ys[0] + ys[1]) / 2; tl = LineString([(6.7, ym), (10.5, ym)])
    for t in ths:
        R = [rect(y, t) for y in ys]
        first = rect(*parked) if parked else None
        g['wall'] = min(g['wall'], (first or R[0]).distance(NWALL))
        g['pier'] = min(g['pier'], R[-1].distance(PIER))
        g['pp'] = min(g['pp'], min(R[i].distance(R[i + 1]) for i in range(len(R) - 1)))
        if parked: g['pp'] = min(g['pp'], first.distance(R[0]))
        g['tube'] = min(g['tube'], R[0].distance(tl) - TUBE_R, R[1].distance(tl) - TUBE_R)
    return {k: round(v, 3) for k, v in g.items()}

_PIER_TAB = None
def pier_tab():
    """D[i, j] = gap from a panel at pivot y = YG[i], angle DEG[j], to the X-pier."""
    global _PIER_TAB
    if _PIER_TAB is None:
        YG = np.round(np.arange(-3.5, -5.2, -0.005), 3)
        D = np.array([[rect(y, t).distance(PIER) for t in DEG] for y in YG])
        _PIER_TAB = (YG, D)
    return _PIER_TAB

def layout(n, t0, t1, parked_end=None):
    """best pivots for n moving panels over t0..t1: gap 1/2 carries the tube, the others equal.
    Maximises the smallest gap (wall, pier, panel-panel) with tube >= TUBE_MIN. parked_end: a 5th panel parked OPEN (90 deg)
    at the N wall (its own wall gap = GAP_MIN) -> returns (ys, parked_y)."""
    YG, D = pier_tab()
    sel = (DEG >= t0) & (DEG <= t1)
    pier_min = D[:, sel].min(axis=1)
    e = max(ext(t) for t in np.linspace(t0, t1, 91)); smin = min(math.sin(math.radians(t)) for t in np.linspace(t0, t1, 91))
    top = 0.0; py = None
    if parked_end:
        py = -(GAP_MIN + T / 2); top = -py + T / 2          # parked at 90 deg: plank across the line, 52.5 mm half thickness in y
    best = None
    for i, ylast in enumerate(YG):
        gp = pier_min[i]
        span = -ylast - top
        # free variables: wall gap gw (-> y1), s12, s ;  y1 = top + gw + e ; s12 + (n-2) s = span - gw - e
        for gw in np.arange(0.40, 1.20, 0.005):
            rest = span - gw - e
            if rest <= 0: continue
            # s12 >= 2 (e + TUBE_R + TUBE_MIN); choose s maximal with s12 = max(tube need, s)
            s12_need = 2 * (e + TUBE_R + TUBE_MIN)
            s = rest / (n - 1) if n > 1 else 0
            if s < s12_need:
                s = (rest - s12_need) / (n - 2) if n > 2 else 0; s12 = s12_need
            else:
                s12 = s
            if n > 1 and s <= 0: continue
            pp = s * smin - T
            key = min(gw, gp, pp)
            if best is None or key > best[0] + 1e-9:
                y1 = -(top + gw + e)
                ys = [y1] + [y1 - s12 - k * s for k in range(n - 1)] if n > 1 else [y1]
                best = (key, ys)
    ys = [round(y, 4) for y in best[1]]
    return ys, py

def max_range(n, parked_end=False, centre_pref=88.0):
    """largest swing t0..t1 (1-deg steps) with every gap >= GAP_MIN and tube >= TUBE_MIN (analytic + pier table, then exact check)."""
    YG, D = pier_tab(); res = []
    top = (GAP_MIN + T) if parked_end else 0.0
    for t0 in range(30, 80):
        for t1 in range(100, 151):
            if t1 - t0 < 40: continue
            sel = (DEG >= t0) & (DEG <= t1)
            ok = YG[D[:, sel].min(axis=1) >= GAP_MIN]
            if len(ok) == 0: continue
            ylast = ok.min()
            e = max(ext(t) for t in np.linspace(t0, t1, 46)); smin = min(math.sin(math.radians(t)) for t in (t0, t1, 90) if t0 <= t <= t1)
            s = (GAP_MIN + T) / smin; s12 = max(s, 2 * (e + TUBE_R + TUBE_MIN))
            need = top + GAP_MIN + e + s12 + (n - 2) * s
            if need <= -ylast + 1e-9: res.append((t1 - t0, -abs((t0 + t1) / 2 - centre_pref), t0, t1, round(-ylast - need, 3)))
    res.sort(reverse=True)
    return res

# ---------------------------------------------------------------- mechanism (dark side)
R_PIN = float(os.environ.get('PD_R', 0.750))   # pin radius from the panel axis, along -U (arm sticks out 237 mm past the edge)
N_OFF = 0.0525 + 0.005 + 0.004                 # arm (8 mm) flat on the clamp's fixed flange (5 mm) on the +N face
Z = dict(slab=2.860, panel_top=2.850, pipe=(2.692, 2.740), arm=(2.645, 2.685), clampA=(2.640, 2.680), lug=(2.637, 2.645),
         tie=(2.617, 2.637), rod=(2.568, 2.588), crank=(2.555, 2.565), clampB=(2.520, 2.560), root=(2.515, 2.685),
         gearbox=(2.575, 2.770), dark_cables_max=2.50)
TIE_W = 0.040
MOTOR_X = 7.244 - 0.130                        # crank axis: gearbox on a bracket beside the dark-grid pipe x 7.244 (W side)
MOTOR_Y = float(os.environ.get('PD_MOTOR_Y', -2.00))
ROD_T = float(os.environ.get('PD_ROD_T', 0.80))  # crank centre beyond the tab's 40-deg end, on its chord (time ratio 1:1)

def lever(t): return -U(t) * R_PIN + N(t) * N_OFF
def pin(y, t): return O(y) + lever(t)

class Drive:
    def __init__(self, ys, t0, t1):
        self.ys, self.t0, self.t1 = ys, t0, t1
        l0, l1 = lever(t0), lever(t1); e = (l0 - l1) / np.linalg.norm(l0 - l1)      # chord direction (north)
        self.e = e; self.chord = float(np.linalg.norm(l0 - l1))
        # tab = rigid bracket on the tie bar; its point B(t) = pin_ref(t) + TAB ; C0 = B(t0) + e*ROD_T = (MOTOR_X, MOTOR_Y)
        self.C0 = np.array([MOTOR_X, MOTOR_Y])
        self.Bc = self.C0 - e * ROD_T - l0              # virtual rocker centre of the tab point
        self.r = self.chord / 2; self.c = ROD_T + self.chord / 2
    def B(self, t): return self.Bc + lever(t)
    def solve(self, psi, prefer):
        C = self.C0 + self.r * np.array([math.cos(psi), math.sin(psi)])
        Rl = np.linalg.norm(lever(90)); d = C - self.Bc; dist = np.linalg.norm(d)
        a = (Rl * Rl - self.c ** 2 + dist * dist) / (2 * dist); h2 = Rl * Rl - a * a
        if h2 < 0: return None
        h = math.sqrt(h2); m = self.Bc + a * d / dist; p = np.array([-d[1], d[0]]) / dist
        l0 = lever(0); phi0 = math.degrees(math.atan2(l0[0], -l0[1])); best = None
        for Bp in (m + h * p, m - h * p):
            v = Bp - self.Bc; ang = math.degrees(math.atan2(v[0], -v[1])) - phi0
            da = (ang - prefer + 540) % 360 - 180
            if best is None or abs(da) < abs(best[0]): best = (da, prefer + da, Bp)
        return best[1], best[2], C
    def sweep(self, n=1440):
        psis = np.linspace(0, 2 * math.pi, n, endpoint=False); prev = (self.t0 + self.t1) / 2
        th, dev, Bs, Cs = [], [], [], []
        for p in psis:
            t, Bp, C = self.solve(p, prev); prev = t
            lv = Bp - self.Bc; rod = Bp - C
            cosm = abs(np.dot(np.array([-lv[1], lv[0]]), rod)) / (np.linalg.norm(lv) * np.linalg.norm(rod))
            dev.append(math.degrees(math.acos(min(1.0, cosm)))); th.append(t); Bs.append(Bp); Cs.append(C)
        th = np.array(th); dth = np.gradient(np.radians(th), psis)
        self.sw = dict(psi=psis, th=th, dev=np.array(dev), dth=dth, B=np.array(Bs), C=np.array(Cs))
        k = float(np.max(np.abs(dth)))
        return dict(crank_r_mm=round(self.r * 1000), rod_mm=round(self.c * 1000), theta=[round(float(th.min()), 2), round(float(th.max()), 2)],
                    dth_dpsi_max=round(k, 3), dev_max=round(float(np.max(dev)), 1),
                    dev_working=round(float(np.max(np.array(dev)[np.abs(dth) > 0.5 * k])), 1),
                    transmission_min_deg=round(90 - float(np.max(np.array(dev)[np.abs(dth) > 0.5 * k])), 1),
                    time_ratio=round(float(np.mean(dth > 0)), 3),
                    C0=[round(float(self.C0[0]), 3), round(float(self.C0[1]), 3)],
                    C0_local_mm=[round((self.C0[0] - LINE_X) * 1000), round(self.C0[1] * 1000)],
                    tab_offset_from_pin1_mm=[round(float((self.Bc - O(self.ys[0]))[0]) * 1000), round(float((self.Bc - O(self.ys[0]))[1]) * 1000)])

def mech_clearances(ys, t0, t1, drv):
    ths = np.linspace(t0, t1, 46); g = {}
    tieL = lambda t: LineString([pin(ys[0], t) + [0, 0.04], pin(ys[-1], t) - [0, 0.04]]).buffer(TIE_W / 2, cap_style=2)
    arm = lambda y, t: LineString([O(y) - U(t) * (HALF - 0.05) + N(t) * N_OFF, pin(y, t) - U(t) * 0.02]).buffer(0.004 + 0.002)
    g['tie_bar_to_panels'] = min(tieL(t).distance(rect(y, t)) for t in ths for y in ys)
    g['arm_to_other_panels'] = min(arm(ys[i], t).distance(rect(ys[j], t)) for t in ths for i in range(len(ys)) for j in range(len(ys)) if i != j)
    g['tie_bar_to_N_wall'] = min(tieL(t).distance(NWALL) for t in ths)
    g['tie_bar_to_pier'] = min(tieL(t).distance(PIER) for t in ths)
    gx = min(LineString(p).distance(tieL(t)) for t in ths for p in DARK_PIPES)
    g['tie_bar_to_dark_grid_pipes_plan'] = gx
    sw = drv.sw; pp = []; disc = Point(drv.C0).buffer(drv.r + 0.03)
    for i in range(0, len(sw['psi']), 12):
        t = sw['th'][i]; rodl = LineString([sw['C'][i], sw['B'][i]]).buffer(0.015)
        tab = LineString([sw['B'][i], pin(ys[0], t) + (drv.Bc - O(ys[0])) * 0 + (sw['B'][i] - drv.B(t)) * 0]).buffer(0.01)
        for y in ys:
            Pl = rect(y, t); pp.append(min(Pl.distance(rodl), Pl.distance(disc)))
    g['crank_rod_to_panels'] = min(pp)
    g['crank_disc_to_N_wall'] = disc.distance(NWALL); g['crank_disc_to_pier'] = disc.distance(PIER)
    # tab bracket: from the tie bar (2 points) to B ; check vs panels
    tb = []
    for t in ths:
        Bp = drv.B(t); yb = Bp[1]; pt = np.array([pin(ys[0], t)[0], yb])
        br = Polygon([Bp, pt + [0, 0.25], pt - [0, 0.25]]).buffer(0.02)
        tb.append(min(br.distance(rect(y, t)) for y in ys))
    g['tab_bracket_to_panels'] = min(tb)
    return {k: round(v * 1000) for k, v in g.items()}

# ---------------------------------------------------------------- cables (layout3b routes, first pulley Q frozen in q3b.json)
Q = {('1', 'L'): (7.244, -4.778), ('2', 'L'): (6.954, -5.496), ('4', 'L'): (7.244, -5.192),
     ('1', 'R'): (9.906, -4.767), ('2', 'R'): (9.906, -5.185), ('4', 'R'): (9.6, -6.5)}
LEVEL = {('1', 'R'): 2.62, ('2', 'R'): 2.50, ('4', 'R'): 2.38,          # lit: layout3b, unchanged
         ('1', 'L'): 2.50, ('2', 'L'): 2.38, ('4', 'L'): 2.26}          # dark: layout3b - 120 mm, UNDER the mechanism band (>= 2.515)
EYE_DZ = 0.03
KG = {'1': 5.0, '2': 2.0, '4': 2.0}             # per cable: lattice (assumed), funnel + water, brass bob 2.4x
NAME = {'1': 'lattice', '2': 'funnel', '4': 'plumb bob'}
EYE_R = {'old 0.30 (face)': 0.30, 'EDGE 0.53': 0.53}
def cable_len(y, side, t, r, cab):
    s = 1 if side == 'R' else -1; zl = LEVEL[(cab, side)]
    e = O(y) + s * U(t) * r
    q = Q[(cab, side)]
    return math.sqrt((e[0] - q[0]) ** 2 + (e[1] - q[1]) ** 2 + EYE_DZ ** 2)

def strokes(ys, panel_of, t0, t1, radii):
    out = {}
    ths = np.linspace(t0, t1, 181)
    for cab in ('1', '2', '4'):
        k = panel_of[cab]
        for side in ('L', 'R'):
            for nm, r in radii.items():
                if r is None: continue
                Ls = np.array([cable_len(ys[k - 1], side, t, r, cab) for t in ths])
                d = np.gradient(Ls, np.radians(ths))
                mono = bool(np.all(d > 0) or np.all(d < 0))
                out[(cab, side, nm)] = dict(stroke=float(Ls[-1] - Ls[0]), dLdth_max=float(np.max(np.abs(d))), curve=d, mono=mono)
    return out

CH_TORQUE = 40.1     # panel with the 2 floor channels (pencil drag, estimate from v1)
PIVOT_FRIC = 0.5     # per panel
ETA = 0.8

def loads(ys, panel_of, t0, t1, r_eye, tackle=1):
    st = strokes(ys, panel_of, t0, t1, {'e': r_eye}); g = 9.81
    per = {}; tot = np.zeros(181)
    for cab in ('1', '2', '4'):
        pk = 0
        for side in ('L', 'R'):
            s = st[(cab, side, 'e')]
            tot += KG[cab] * g * s['curve'] * tackle; pk += KG[cab] * g * s['dLdth_max'] * tackle
        per[cab] = round(pk, 1)
    bound = sum(per.values()) + CH_TORQUE + PIVOT_FRIC * len(ys)
    return dict(per_job_peak_Nm=per, channels_Nm=CH_TORQUE, pivots_Nm=PIVOT_FRIC * len(ys), sum_of_peaks_Nm=round(bound, 1),
                net_peak_Nm=round(float(np.max(np.abs(tot))) + CH_TORQUE + PIVOT_FRIC * len(ys), 1), curve=tot.tolist())

def motor_check(bound, k):
    T_need = bound * k / ETA
    return dict(T_crank_Nm=round(T_need), T_rated_min_Nm=int(math.ceil(2 * T_need / 10) * 10), fits_210=bool(2 * T_need <= 210),
                P_out_W=round(T_need * 2 * math.pi / 60, 1))

# ---------------------------------------------------------------- run one option
def option(n, t0, t1, parked=False, motor_y=None):
    ys, py = layout(n, t0, t1, parked_end=parked)
    g = gaps(ys, t0, t1, parked=(py, 90.0) if parked else None)
    out = dict(n_moving=n, theta=[t0, t1], swing_deg=t1 - t0, pivots_y_mm=[round(y * 1000) for y in ys],
               pitch_mm=[round((ys[i] - ys[i + 1]) * 1000) for i in range(n - 1)], gaps_mm={k: round(v * 1000) for k, v in g.items()})
    if parked: out['parked'] = dict(pivot_y_mm=round(py * 1000), angle_deg=90)
    return out, ys

def main():
    rep = {}
    # 1) max safe swing per count
    for n, parked in ((5, False), (4, False), (4, True)):
        r = max_range(n, parked)
        key = f'{n}{"+1 parked" if parked else ""}'
        # best span; among the best spans prefer centre near 88 deg (artist's 40-130 centre 85)
        top = [x for x in r if x[0] == r[0][0]] if r else []
        rep.setdefault('max_range', {})[key] = dict(span=r[0][0], options=[[x[2], x[3]] for x in top][:6]) if r else None
    # 2) the options (layout per option = pivots optimised for that swing)
    REC = (int(os.environ.get('PD_N', 5)), float(os.environ.get('PD_TH0', 50)), float(os.environ.get('PD_TH1', 130)))
    opts = {}
    specs = {'A_rec_5_50_130': (5, 50, 130, False), 'B_5_max': (5, 49, 131, False), 'C_5_40_130_layout3b': None,
             'D_4_40_130': (4, 40, 130, False), 'E_4_max': (4, 35, 145, False), 'F_4+1parked_45_135': (4, 45, 135, True)}
    lay = {}
    for key, sp in specs.items():
        if sp is None:
            ys = [-0.770, -2.325, -3.0325, -3.740, -4.4475]
            g = gaps(ys, 40, 130)
            opts[key] = dict(n_moving=5, theta=[40, 130], swing_deg=90, pivots_y_mm=[round(y * 1000) for y in ys],
                             pitch_mm=[round((ys[i] - ys[i + 1]) * 1000) for i in range(4)], gaps_mm={k: round(v * 1000) for k, v in g.items()},
                             note='layout3b pivots, 40-130: NOT safe (gaps < 0.5 m)')
            lay[key] = ys; continue
        n, t0, t1, pk = sp
        opts[key], lay[key] = option(n, t0, t1, parked=pk)
        opts[key]['safe'] = all(v >= GAP_MIN * 1000 - 0.5 for k, v in opts[key]['gaps_mm'].items() if k != 'tube') and opts[key]['gaps_mm']['tube'] >= TUBE_MIN * 1000 - 0.5
    rep['options'] = opts
    # 3) recommended: drive + clearances + strokes + loads
    key = 'A_rec_5_50_130'; ys = lay[key]; n, t0, t1 = 5, 50.0, 130.0
    rep['recommended'] = key
    drv = Drive(ys, t0, t1); rep['drive'] = drv.sweep(); rep['mech_clear_mm'] = mech_clearances(ys, t0, t1, drv)
    rep['mechanism'] = dict(R_pin_mm=round(R_PIN * 1000), arm_past_edge_mm=round((R_PIN - HALF) * 1000), N_off_mm=round(N_OFF * 1000, 1), z=Z,
                            pin_x_local_mm=[round(min(pin(0, t)[0] for t in np.linspace(t0, t1, 91)) * 1000 - LINE_X * 1000),
                                            round(max(pin(0, t)[0] for t in np.linspace(t0, t1, 91)) * 1000 - LINE_X * 1000)])
    # strokes: per option range, eyes old 0.30 / edge 0.53 / pin
    panel_of5 = {'1': 1, '2': 2, '4': 4}; panel_of4 = {'1': 1, '2': 2, '4': 3}
    rad = {'face 0.30': 0.30, 'edge 0.53': 0.53, f'pin {R_PIN:.2f}': R_PIN}
    tab = []
    for okey, pof, (a, b) in (('A_rec_5_50_130', panel_of5, (50, 130)), ('B_5_max', panel_of5, (49, 131)), ('C_5_40_130_layout3b', panel_of5, (40, 130)),
                              ('D_4_40_130', panel_of4, (40, 130)), ('E_4_max', panel_of4, (35, 145))):
        st = strokes(lay[okey], pof, a, b, rad)
        for (cab, side, nm), v in st.items():
            tab.append(dict(option=okey, range=[a, b], job=NAME[cab], cable=cab + side, side='dark' if side == 'L' else 'lit', eye=nm,
                            stroke_cm=round(abs(v['stroke']) * 100, 1), stroke_2to1_cm=round(abs(v['stroke']) * 200, 1),
                            direction=('rises' if v['stroke'] > 0 else 'drops') + ' 40->130', monotonic=v['mono']))
    rep['strokes'] = tab
    # loads + motor per option (edge eyes = layout3b routes), 1:1 and 2:1
    mot = {}
    for okey, pof, (a, b) in (('A_rec_5_50_130', panel_of5, (50, 130)), ('B_5_max', panel_of5, (49, 131)),
                              ('D_4_40_130', panel_of4, (40, 130)), ('E_4_max', panel_of4, (35, 145))):
        d = Drive(lay[okey], a, b); s = d.sweep(n=720)
        for tk in (1, 2):
            L_ = loads(lay[okey], pof, a, b, 0.53, tackle=tk)
            m = motor_check(L_['sum_of_peaks_Nm'], s['dth_dpsi_max'])
            mot[f'{okey} {tk}:1'] = dict(range=[a, b], loads={k: v for k, v in L_.items() if k != 'curve'}, crank=s, motor=m)
    rep['motor_options'] = mot
    # forces in the recommended option (edge eyes, 1:1)
    L1 = loads(ys, panel_of5, t0, t1, 0.53); rep['loads_rec'] = {k: v for k, v in L1.items() if k != 'curve'}
    ths = np.linspace(t0, t1, 91)
    s_min = min(abs(lever(t)[0]) / np.linalg.norm(lever(t)) for t in ths)
    bound = L1['sum_of_peaks_Nm']; k = rep['drive']['dth_dpsi_max']
    tau_p = max(max(L1['per_job_peak_Nm'].values()), CH_TORQUE)
    F_tip = tau_p / (R_PIN * s_min)
    F_tie = bound / (R_PIN * s_min)
    I = 40 * 20 ** 3 / 12.0  # weak axis of the 40x20 profile approx (solid) - conservative use of alu E 70 GPa, 30 % of solid
    Pcr = 0.3 * math.pi ** 2 * 70e3 * I / (max(ys[i] - ys[i + 1] for i in range(len(ys) - 1)) * 1000) ** 2
    rod_F = bound / (np.linalg.norm(lever(90)) * math.cos(math.radians(rep['drive']['dev_working'])))
    rep['forces'] = dict(arm_tip_N=round(F_tip), clamp_moment_Nm=round(F_tip * (R_PIN - HALF + 0.025), 1),
                         clamp_pair_bearing_N=round(F_tip * (R_PIN - HALF + 0.025) / 0.14), tie_bar_max_N=round(F_tie),
                         tie_bar_buckling_N=round(Pcr), rod_max_N=round(rod_F), lever_sin_min=round(s_min, 3),
                         existing_pivot_side_load_N=round(F_tip))
    m = motor_check(bound, k); rep['motor'] = m
    w_pk = k * 2 * math.pi / 60.0
    F_lim = 1.5 * rod_F
    rep['safety'] = dict(edge_speed_peak_mm_s=round(w_pk * HALF * 1000, 1), edge_speed_avg_mm_s=round(math.radians(t1 - t0) / 30 * HALF * 1000, 1),
                         rod_spring_limit_N=round(F_lim), edge_force_if_held_N=round(F_lim * np.linalg.norm(lever(90)) / HALF))
    rep['tie_bar_len_mm'] = round((abs(ys[0] - ys[-1]) + 0.08) * 1000)
    json.dump(dict(rep=rep, sweep=dict(psi=drv.sw['psi'][::6].tolist(), th=drv.sw['th'][::6].tolist(), dth=drv.sw['dth'][::6].tolist(),
                                       dev=drv.sw['dev'][::6].tolist()), torque_curve=dict(th=np.linspace(t0, t1, 181).tolist(), total=L1['curve'])),
              open(os.path.join(OUT, '_calc.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pr = {k: v for k, v in rep.items() if k != 'strokes'}
    print(json.dumps(pr, indent=1, default=str))
    return rep, lay, drv

if __name__ == '__main__':
    main()
