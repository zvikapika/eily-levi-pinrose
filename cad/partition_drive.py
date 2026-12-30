# Pinrose partition drive - concept geometry + force/torque calc, v2 (no print files).
# Artist inputs (2026-12-30): panels 105 mm thick, hang from EXISTING soft-turning ceiling pivots at their centre
# (weight + axis already there), <= 10 mm between panel top and ceiling, nothing at the floor, 90 deg in 30 s with a
# soft mechanical reversal (no programming) -> crank-rocker. Her stainless C-clamp: 5 mm bar, 40 wide, flanges 50,
# opening 130, clamping range 99-123, M10 screw + swivel pad, M8 hole mid-spine, M10 hole in the fixed flange.
# Frame: Blender plan frame in METRES (x east, y north, N wall y=0), z up from the floor. Panel angle theta to the
# partition line (0 = closed in line); panel direction U = (sin t, -cos t), face normal N = (cos t, sin t).
# Run: <cad venv>/bin/python cad/partition_drive.py  -> cad/out_partition_drive/_calc.json
import math, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out_partition_drive')
os.makedirs(OUT, exist_ok=True)
LAYOUT = '/Users/zvika/.hermes/profiles/eily-levi-pinrose/cache/scratch/pr3'

# ---------------- site ----------------
PIV_X = 8.525
PITCH = float(os.environ.get('PD_PITCH', 1.130))      # PARAMETER: pivot spacing (layout3b: 1.130; GLB V7 = 1.039)
PIV1_Y = float(os.environ.get('PD_PIV1', -0.555))     # pivot 1 (layout3b -0.505 + 50 mm south so the tie-bar end clears the N wall at 130 deg)
PIV_Y = [PIV1_Y - k * PITCH for k in range(5)]        # pivots at each panel CENTRE (GLB V7 has them at the centre too)
PANEL_W = 1.000                                       # artist: 1.0 m
PANEL_HALF = 0.513                                    # 1000 + male/female edge profiles (~13 mm per end)
PANEL_T = 0.105                                       # artist, measured
CEIL = 2.860
PANEL_TOP = 2.850                                     # artist: <= 10 mm under the ceiling (GLB: 2.830)
TH0, TH1 = 40.0, 130.0
LINE_END_Y = -5.196                                   # partition line ends at the column
GRID_X = (7.244, 9.906)                               # grid edge pipes, both spaces (nothing over the line)
PIPE_Z = 2.723
PIER = [(8.525, -5.196), (8.364, -6.447), (11.484, -8.350)]   # column/pier face + foyer diagonal (room_v7 X-pier, X-3655)
OUTER_PIPES = [((9.906, -1.028), (9.906, -5.171)), ((9.920, -5.185), (17.376, -5.185)), ((9.917, -5.194), (12.396, -7.355))]
HANGERS = [(7.95, -0.085), (7.85, -0.96), (7.85, -2.30), (8.00, -2.00), (8.00, -3.05),
           (9.05, -0.96), (9.05, -2.16), (9.05, -3.19)]          # cable pulley hangers (render layout round 3)

# ---------------- the arm (crank arm per panel) ----------------
LEV = 0.700              # pin 700 mm from the pivot axis, along the panel (+U = the end that is EAST at every angle)
ARM_N = 0.0525 + 0.005 + 0.004   # arm = 40x8 flat on the clamp's fixed flange: face 52.5 + flange 5 + half arm 4 (on the +N face)
CLAMPS_R = (0.150, 0.450)          # 2 clamps per panel, both on the +U half, clear of the central hanger
Z = dict(ceiling=2.860, panel_top=PANEL_TOP, spine=(2.850, 2.855), arm=(2.805, 2.845), lug=(2.797, 2.805),
         tie=(2.787, 2.795), rod=(2.777, 2.785), crank=(2.767, 2.775), motor_plate=(2.745, 2.755))
TIE_W = 0.040

def rotv(a_deg, r=1.0):
    a = math.radians(a_deg); return np.array([math.sin(a), -math.cos(a)]) * r
def U(th): return rotv(th)
def N(th): t = math.radians(th); return np.array([math.cos(t), math.sin(t)])
def O(k): return np.array([PIV_X, PIV_Y[k]])
def pin(k, th): return O(k) + U(th) * LEV + N(th) * ARM_N
def lever_vec(th): return U(th) * LEV + N(th) * ARM_N

def panel_rect(k, th, half=PANEL_HALF, t=PANEL_T):
    c = O(k); u = U(th); n = N(th)
    return np.array([c + u * half + n * t / 2, c - u * half + n * t / 2, c - u * half - n * t / 2, c + u * half - n * t / 2])

# ---------------- crank-rocker on one arm pin ----------------
def fourbar(C0, Bf):
    B1, B2 = Bf(TH0), Bf(TH1)
    d1, d2 = np.linalg.norm(B1 - C0), np.linalg.norm(B2 - C0)
    return abs(d2 - d1) / 2, (d1 + d2) / 2

def solve(C0, r, c, Oc, psi, prefer):
    """rocker centre Oc, rocker 'radius vector' = lever_vec(theta). returns theta, B, C"""
    C = C0 + r * np.array([math.cos(psi), math.sin(psi)])
    R = np.linalg.norm(lever_vec(90))
    d = C - Oc; dist = np.linalg.norm(d)
    a = (R * R - c * c + dist * dist) / (2 * dist); h2 = R * R - a * a
    if h2 < 0: return None
    h = math.sqrt(h2); m = Oc + a * d / dist; p = np.array([-d[1], d[0]]) / dist
    phi0 = math.degrees(math.atan2(lever_vec(0)[0], -lever_vec(0)[1]))       # angle of the lever at theta=0
    best = None
    for B in (m + h * p, m - h * p):
        v = B - Oc; ang = math.degrees(math.atan2(v[0], -v[1])) - phi0
        da = (ang - prefer + 540) % 360 - 180
        if best is None or abs(da) < abs(best[0]): best = (da, prefer + da, B)
    return best[1], best[2], C

def sweep(C0, k, n=720):
    Oc = O(k) + TAB_OFF; Bf = lambda t: tab(t)
    r, c = fourbar(C0, Bf)
    psis = np.linspace(0, 2 * math.pi, n, endpoint=False)
    th, dev, Bs, Cs = [], [], [], []
    prev = (TH0 + TH1) / 2
    for p in psis:
        s = solve(C0, r, c, Oc, p, prev)
        if s is None: return None
        t, B, C = s; prev = t
        lev = B - Oc; rod = B - C
        cosm = abs(np.dot(np.array([-lev[1], lev[0]]), rod)) / (np.linalg.norm(lev) * np.linalg.norm(rod))
        dev.append(math.degrees(math.acos(min(1.0, cosm)))); th.append(t); Bs.append(B); Cs.append(C)
    th = np.array(th); dth = np.gradient(np.radians(th), psis)
    return dict(C0=C0, k=k, r=r, c=c, psi=psis, th=th, dev=np.array(dev), dth=dth, B=np.array(Bs), C=np.array(Cs))

def seg_dist(p, a, b):
    ab = b - a; t = np.clip(np.dot(p - a, ab) / np.dot(ab, ab), 0, 1); return np.linalg.norm(p - (a + t * ab))

def poly_seg_dist(P, a, b):
    from shapely.geometry import Polygon, LineString
    return Polygon(P).distance(LineString([a, b]))

TAB_OFF = np.array([0.600, 0.0])     # drive tab = rigid L-bracket at the tie bar S end, 600 mm east of pin 5
ROD_T = 0.500                        # crank centre 500 mm beyond the tab's 40-deg position, on its chord line (time ratio 1)

def tab(th): return pin(4, th) + TAB_OFF
def drive_place():
    B1, B2 = tab(TH0), tab(TH1)
    e = (B1 - B2) / np.linalg.norm(B1 - B2)
    return B1 + e * ROD_T

def cable_curves(frac=0.30):
    sys.path.insert(0, LAYOUT); import layout3 as L3
    C = L3.cables(); ths = np.linspace(TH0, TH1, 181); out = {}
    for key, zp in (('1A', 2.60), ('1B', 2.60), ('2A', 2.52), ('2B', 2.52), ('4A', 2.60), ('4B', 2.60)):
        k = int(key[0]); side = -1 if key[1] == 'A' else 1
        p0 = np.array([*C[key]['pul'][0], zp]); l = []
        for t in ths:
            e = O(k - 1) + side * U(t) * frac + side * N(t) * (PANEL_T / 2 + 0.008)
            l.append(np.linalg.norm(np.array([e[0], e[1], 2.25]) - p0))
        l = np.array(l); out[key] = dict(l=l, dl=np.gradient(l, np.radians(ths)))
    return ths, out

# loads (artist 2026-12-30 + my assumptions)
LOADS = {'1': ('lattice lift', 5.0), '2': ('funnel + water', 2.0), '4': ('brass bob 2.4x', 2.0)}   # kg per cable (each of A, B)

def main(search=True):
    g = 9.81; rep = {}
    ths = np.linspace(TH0, TH1, 181)
    from shapely.geometry import Polygon, LineString, Point
    # tie bar vs panels (plan, full swing) - tie bar = segment pin1..pin5 widened by TIE_W
    cl = 9
    for t in ths:
        tb = LineString([pin(0, t), pin(4, t)]).buffer(TIE_W / 2, cap_style=2)
        for j in range(5): cl = min(cl, tb.distance(Polygon(panel_rect(j, t))))
    rep['tie_bar_to_panels_min_mm'] = round(cl * 1000)
    P = np.array([pin(0, t) - O(0) for t in ths])
    rep['pin_offset_x_mm'] = [round(P[:, 0].min() * 1000), round(P[:, 0].max() * 1000)]
    rep['pin_offset_y_mm'] = [round(P[:, 1].min() * 1000), round(P[:, 1].max() * 1000)]
    rep['pin1_to_N_wall_min_mm'] = round(-max(pin(0, t)[1] for t in ths) * 1000)
    rep['pin5_past_line_end_mm'] = round((LINE_END_Y - min(pin(4, t)[1] for t in ths)) * 1000)
    rep['pitch_mm'] = round(PITCH * 1000); rep['pivots_y_mm'] = [round(y * 1000) for y in PIV_Y]
    ext = [max(abs(PANEL_HALF * math.cos(math.radians(t))) + PANEL_T / 2 * abs(math.sin(math.radians(t))) for t in ths)][0]
    rep['panel1_to_N_wall_min_mm'] = round((-PIV_Y[0] - ext) * 1000)
    rep['panel5_past_line_end_mm'] = round((LINE_END_Y - (PIV_Y[4] - ext)) * 1000)
    rep['panel_gap_between_sweeps_mm'] = round((PITCH - 2 * ext) * 1000)
    rep['panel_to_grid_pipes_mm'] = [round(((PIV_X - GRID_X[0]) - PANEL_HALF) * 1000), round(((GRID_X[1] - PIV_X) - PANEL_HALF) * 1000)]
    rep['tie_band_to_outer_pipe_mm'] = round(((GRID_X[1] - PIV_X) - (P[:, 0].max() + TIE_W / 2)) * 1000)
    # arm tip vs neighbouring panel
    am = 9
    for t in ths:
        for j in range(5):
            arm = LineString([O(j) + U(t) * 0.10 + N(t) * ARM_N, pin(j, t)]).buffer(0.006)
            for i in range(5):
                if i != j: am = min(am, arm.distance(Polygon(panel_rect(i, t))))
    rep['arm_to_other_panels_min_mm'] = round(am * 1000)
    # hangers inside the tie-bar band
    band = [Point(h).distance(LineString([pin(0, t), pin(4, t)])) for h in HANGERS for t in ths]
    rep['hangers_in_band'] = [h for h in HANGERS if min(Point(h).distance(LineString([pin(0, t), pin(4, t)])) for t in ths) < 0.06]
    # ---- loads ----
    _, cc = cable_curves(0.30)
    tq = {}
    for k, (what, kg) in LOADS.items():
        a, b = cc[k + 'A']['dl'], cc[k + 'B']['dl']
        tq[k] = dict(what=what, kg=kg, peak=float(np.max(np.abs(a + b))) * kg * g, per_kg=float(np.max(np.abs(a + b))) * g,
                     travelA=float(cc[k + 'A']['l'][-1] - cc[k + 'A']['l'][0]), travelB=float(cc[k + 'B']['l'][-1] - cc[k + 'B']['l'][0]),
                     curve=((a + b) * kg * g).tolist())
    ch_m = 0.9 * 3.0; mu = 0.5; tau5 = 2 * mu * (ch_m * g / 2) * math.hypot(0.5, 2.985)
    fric = 0.5
    total_curve = sum(np.array(tq[k]['curve']) for k in tq)
    nominal = float(np.max(np.abs(total_curve))) + tau5 + 5 * fric
    bound = sum(tq[k]['peak'] for k in tq) + tau5 + 5 * fric
    rep['loads'] = {k: dict(what=v['what'], kg_per_cable=v['kg'], peak_Nm=round(v['peak'], 1), Nm_per_kg=round(v['per_kg'], 2),
                            cable_travel_mm=[round(v['travelA'] * 1000), round(v['travelB'] * 1000)]) for k, v in tq.items()}
    rep['torque_Nm'] = dict(panel5_channels=round(tau5, 1), pivot_friction_all=5 * fric, sum_peak_same_time=round(nominal, 1),
                            sum_of_peaks=round(bound, 1), design_x2=round(2 * bound))
    # ---- drive ----
    k = 4; C0 = drive_place()
    sw = sweep(np.array(C0), k, n=3600)
    kmax = float(np.max(np.abs(sw['dth'])))
    rep['drive'] = dict(arm_of_panel=k + 1, C0=[round(float(C0[0]), 3), round(float(C0[1]), 3)],
                        C0_local_mm=[round((C0[0] - PIV_X) * 1000), round(C0[1] * 1000)],
                        crank_r_mm=round(sw['r'] * 1000, 1), rod_mm=round(sw['c'] * 1000, 1),
                        theta=[round(float(sw['th'].min()), 2), round(float(sw['th'].max()), 2)],
                        dev_max=round(float(sw['dev'].max()), 1), dev_working=round(float(sw['dev'][np.abs(sw['dth']) > 0.5 * kmax].max()), 1),
                        dth_dpsi_max=round(kmax, 3), time_opening=round(float(np.mean(sw['dth'] > 0)), 3),
                        C0_to_nearest_pivot_mm=round(min(np.linalg.norm(np.array(C0) - O(j)) for j in range(5)) * 1000))
    from shapely.geometry import LineString as _LS, Point as _P, Polygon
    rep['drive']['crank_disc_to_pier_mm'] = round((_LS(PIER).distance(_P(C0)) - sw['r']) * 1000)
    pp = []
    for i in range(0, len(sw['psi']), 20):
        th = sw['th'][i]
        for j in range(5):
            Pj = Polygon(panel_rect(j, th))
            pp.append(min(Pj.distance(_LS([sw['C'][i], sw['B'][i]])), Pj.distance(_P(C0).buffer(sw['r'])),
                          Pj.distance(_LS([pin(4, th), tab(th), pin(4, th) + np.array([0, 0.40])]))))
    rep['drive']['crank_rod_bracket_to_panels_min_mm'] = round(min(pp) * 1000)
    rep['drive']['crank_disc_to_foyer_wall_mm'] = round((_LS(PIER[1:]).distance(_P(C0)) - sw['r']) * 1000)
    rep['drive']['C0_to_outer_pipes_mm'] = [round(_LS(a_b).distance(_P(C0)) * 1000) for a_b in OUTER_PIPES]
    # safety: edge speed + edge force if one panel is held, with a spring-overload rod set to F_lim
    w_pk = kmax * 2 * math.pi / 60.0
    rep['safety'] = dict(edge_speed_peak_mm_s=round(w_pk * PANEL_HALF * 1000, 1), edge_speed_avg_mm_s=round(math.radians(90) / 30 * PANEL_HALF * 1000, 1))
    eta = 0.8
    rep['motor'] = dict(T_nominal=round(nominal * kmax / eta), T_bound=round(bound * kmax / eta), T_rated_min=round(2 * bound * kmax / eta / 10) * 10,
                        rpm=1.0, P_out_W=round(bound * kmax / eta * 2 * math.pi / 60, 1))
    s_min = min(abs(lever_vec(t)[0]) / np.linalg.norm(lever_vec(t)) for t in ths)
    F_tie = bound / (LEV * s_min)
    I = 40 * 8 ** 3 / 12.0; Pcr = math.pi ** 2 * 210e3 * I / (PITCH * 1000) ** 2
    rep['tie_bar'] = dict(len_mm=round((np.linalg.norm(pin(0, 85) - pin(4, 85)) + 0.06) * 1000), F_max_N=round(F_tie),
                          Pcr_40x8_N=round(Pcr), SF=round(Pcr / F_tie, 1), lever_sin_min=round(s_min, 3))
    rep['rod_force_max_N'] = round(bound / (LEV * math.cos(math.radians(rep['drive']['dev_working']))))
    tau_p = max(max(v['peak'] for v in tq.values()), tau5)
    F_tip = tau_p / (LEV * s_min)
    d = CLAMPS_R[1] - CLAMPS_R[0]
    rep['clamp_force_N'] = dict(arm_tip=round(F_tip), outer=round(F_tip * (LEV - CLAMPS_R[0]) / d), inner=round(F_tip * (LEV - CLAMPS_R[1]) / d))
    rep['existing_pivot_side_load_N'] = round(F_tip)
    F_lim = 1.5 * rep['rod_force_max_N']
    rep['safety'].update(rod_spring_limit_N=round(F_lim), edge_force_if_held_N=round(F_lim * LEV / PANEL_HALF),
                         panel_gap_min_mm=round((PITCH * math.sin(math.radians(TH0)) - PANEL_T) * 1000))
    json.dump(dict(rep=rep, sweep=dict(psi=sw['psi'][::12].tolist(), th=sw['th'][::12].tolist(), dev=sw['dev'][::12].tolist(), dth=sw['dth'][::12].tolist()),
                   torque_curve=dict(th=ths.tolist(), total=(total_curve).tolist())),
              open(os.path.join(OUT, '_calc.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    return rep, sw

DRIVE_K, DRIVE_C0 = None, None
if __name__ == '__main__':
    main(search=True)
