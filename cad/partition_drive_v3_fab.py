# Pinrose partition drive v3 - FABRICATION geometry, joints, forces, motor check, clearances (extends partition_drive_v2).
# v3 (artist approved the v2 concept, 2027-01-01): exact parts for a metalworker, fixed vs moving joints with bearing part
# numbers, height stack set from HER CLAMPS (not from the pipe), motor bracket hung from the dark grid pipe x 7.244 with
# a height-ADJUSTABLE hanger (pipe centre unknown, 2620-2760), Israeli-sourced gearmotor + VFD, BOM.
# Frame (as v2): plan metres, x east, y north, N wall y = 0, partition line x = 8.525. Local drawing mm: x from the line,
# y from the N wall. z = height above the floor (mm in the Z table).
# Run: <cad venv>/bin/python cad/partition_drive_v3_fab.py   -> cad/out_partition_drive/v3_fab/_calc_v3.json
import math, json, os
import numpy as np
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
import partition_drive_v2 as PD

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out_partition_drive', 'v3_fab')
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- fixed inputs
YS = [-0.885, -1.845, -2.655, -3.465, -4.275]      # existing ceiling pivots (artist), x = 8.525
T0, T1 = 50.0, 130.0
PANEL_OF = {'1': 1, '2': 2, '4': 4}

# ---------------------------------------------------------------- v3 part geometry (m unless noted)
R_PIN = 0.750                  # pin radius along the panel (-U), as v2
PLATE_N = (0.0575, 0.0655)     # clamp plate 8 mm on the clamp's fixed flange (+N face), flange outer face N 57.5
ARM_N = (0.0655, 0.1055)       # arm RHS 40x20x2, laid flat, welded on the plate's outer face
N_OFF = (ARM_N[0] + ARM_N[1]) / 2   # 85.5 mm: pin offset from the panel centre plane
PD.N_OFF = N_OFF; PD.R_PIN = R_PIN  # the v2 kinematics (lever, Drive) use these module globals
PLATE_U = (0.443, 0.543)       # clamp plate along -U (inner end .. 30 mm past the 513 edge)
BOLT_U = 0.488                 # M10 through her clamp's fixed-flange hole (25 from the edge, MATCH-DRILL to the clamp)
ARM_U0 = 0.443                 # arm RHS starts at the plate's inner end
TIP_L = 0.050                  # tip block 40x20 flat bar, rounded R20 around the pin
TIE_OFF = 0.050                # tie-bar centreline 50 mm WEST of the pins (it translates, never rotates)
TIE_W = 0.040
TIE_END = 0.100                # tie bar runs 100 past pin 1 / pin 5
PINPL = dict(x=(-0.075, 0.015), y=(-0.050, 0.050))   # pin plate 90 x 100 x 8 relative to the pin
SLEEVE_R = 0.011               # sleeve tube 22 x 4 (bore 14 H7 for the bushings)
TAB_HALF = 0.250               # tab base points on the tie bar at yB +- 250
MOTOR_X = 7.244 - 0.130; MOTOR_Y = -2.000    # crank axis (v2), 130 W of the dark-grid pipe x 7.244
PIPE_X = 7.244
PIPE_ZC = (2.620, 2.760)       # artist: grid pipe height unknown, ~2.62-2.76 (centre); v2 survey 2.716
PIPE_R = 0.024
TL_R = 0.064                   # torque-limiter hub envelope radius (Tsubaki TL500-1 class)
ETA = 0.8

# Height stack (mm). DATUM = her clamps on the panel (clamp B bottom 2520, clamp A top 2680). Everything moving is set from
# the clamps; only the motor bracket relates to the pipe, through its +-70 slotted hanger.
Z = dict(slab=2860, panel_top=2850, clampA=(2640, 2680), clampB=(2520, 2560), plate=(2515, 2685), bolts=(2540, 2660),
         arm=(2600, 2620), ptfe=(2596, 2599), flange_top=(2594, 2596), sleeve=(2574, 2594), flange_bot=(2572, 2574),
         washer=(2570, 2572), screw_head=(2563, 2570), pinplate=(2584, 2592), tie=(2564, 2584), tab_plate=(2556, 2564),
         tab=(2536, 2556), tab_tip=(2548, 2556), rod_axis=2541.5, rod=(2526, 2557), crank=(2525, 2535),
         crank_band=(2518, 2560), tl=(2512, 2590), gearbox=(2595, 2715), motor=(2620, 2720), bracket=(2585, 2795),
         slot=(2620, 2760), pipe_band=(int(PIPE_ZC[0] * 1000 - 24), int(PIPE_ZC[1] * 1000 + 24)), cables_dark_max=2500)

def U(t): return PD.U(t)
def N(t): return PD.N(t)
def O(y): return PD.O(y)
def lever(t): return PD.lever(t)
def pin(y, t): return O(y) + lever(t)
def pframe(y, t, pts):
    c = O(y); u = U(t); n = N(t)
    return np.array([c - u * a + n * b for a, b in pts])      # a = distance along -U (west edge direction), b = along N

# ---------------------------------------------------------------- bodies (plan polygons) at panel angle t / crank state
def clamp_poly(y, t):
    h = PD.HALF
    pts = [(h + 0.005, 0.0575), (h - 0.05, 0.0575), (h - 0.05, 0.0525), (h, 0.0525), (h, -0.0525), (h - 0.05, -0.0525),
           (h - 0.05, -0.0825), (h + 0.005, -0.0825)]
    return Polygon(pframe(y, t, pts))
def plate_poly(y, t):
    return Polygon(pframe(y, t, [(PLATE_U[0], PLATE_N[0]), (PLATE_U[1], PLATE_N[0]), (PLATE_U[1], PLATE_N[1]), (PLATE_U[0], PLATE_N[1])]))
def arm_poly(y, t):
    a0, a1 = ARM_U0, R_PIN
    pts = [(a0, ARM_N[0]), (a1, ARM_N[0])] + [(a1 + 0.020 * math.cos(p), N_OFF - 0.020 * math.sin(p)) for p in np.linspace(math.pi / 2, -math.pi / 2, 13)][1:-1] + [(a1, ARM_N[1]), (a0, ARM_N[1])]
    return Polygon(pframe(y, t, pts))
def tie_x(t): return pin(YS[0], t)[0] - TIE_OFF
def tie_poly(t):
    x = tie_x(t); y1 = pin(YS[0], t)[1] + TIE_END; y5 = pin(YS[-1], t)[1] - TIE_END
    return Polygon([(x - TIE_W / 2, y1), (x + TIE_W / 2, y1), (x + TIE_W / 2, y5), (x - TIE_W / 2, y5)])
def pinplate_poly(y, t):
    p = pin(y, t); (x0, x1), (y0, y1) = PINPL['x'], PINPL['y']
    return Polygon([p + [x0, y0], p + [x1, y0], p + [x1, y1], p + [x0, y1]])
def sleeve_poly(y, t): return Point(pin(y, t)).buffer(SLEEVE_R)

class Fab:
    def __init__(self):
        d = PD.Drive(YS, T0, T1)
        self.r_exact, self.c_exact = d.r, d.c
        d.r = round(d.r * 2000) / 2000; d.c = round(d.c * 2000) / 2000   # drill-able: 0.5 mm
        self.d = d; self.sw_sum = d.sweep(n=2880); self.sw = d.sw
        self.Bc = d.Bc; self.C0 = d.C0
        self.tab_off = d.Bc - O(YS[0])                      # tab tip B = pin1(t) + (Bc - O(y1) - lever... ) -> B(t) = Bc + lever(t)
    def B(self, t): return self.Bc + lever(t)
    def tab_base(self, t):
        B = self.B(t); x = tie_x(t)
        return np.array([x, B[1] + TAB_HALF]), np.array([x, B[1] - TAB_HALF])
    def tab_polys(self, t):
        B = self.B(t); b1, b2 = self.tab_base(t)
        mem = [LineString([b1, B]).buffer(0.015, cap_style=2), LineString([b2, B]).buffer(0.015, cap_style=2)]
        tip = Point(B).buffer(0.045); bp = [Point(b1).buffer(0.040), Point(b2).buffer(0.040)]
        return mem, tip, bp
    def idx(self, th, up=True):
        s = self.sw; th_ = s['th']
        if th <= th_.min() + 0.01: return int(np.argmin(th_))
        if th >= th_.max() - 0.01: return int(np.argmax(th_))
        i = np.where(s['dth'] > 0)[0] if up else np.where(s['dth'] < 0)[0]
        return int(i[np.argmin(np.abs(th_[i] - th))])
    def state(self, i):
        s = self.sw; t = float(s['th'][i]); C = s['C'][i]; B = s['B'][i]
        return dict(i=i, psi=float(s['psi'][i]), t=t, C=C, B=B)

def deg(v): return math.degrees(math.atan2(v[0], v[1]))    # plan bearing, 0 = north, +90 = east

def analyse():
    F = Fab(); d = F.d; s = F.sw
    rep = dict(inputs=dict(pivots_y_mm=[round(y * 1000) for y in YS], pitch_mm=[round((YS[i] - YS[i + 1]) * 1000) for i in range(4)],
                           theta=[T0, T1], R_pin_mm=R_PIN * 1000, N_off_mm=round(N_OFF * 1000, 1)))
    Rl = float(np.linalg.norm(lever(90)))
    rep['links'] = dict(
        arm_pin_radius_mm=R_PIN * 1000, arm_pin_offset_N_mm=round(N_OFF * 1000, 1), arm_effective_mm=round(Rl * 1000, 1),
        arm_lever_angle_to_panel_deg=round(math.degrees(math.atan2(N_OFF, R_PIN)), 2),
        tie_bar_hole_spacing_mm=rep['inputs']['pitch_mm'], tie_bar_len_mm=round((YS[0] - YS[-1] + 2 * TIE_END) * 1000),
        tie_bar_offset_W_of_pins_mm=TIE_OFF * 1000,
        crank_mm=round(d.r * 1000, 1), crank_exact_mm=round(F.r_exact * 1000, 2), rod_cc_mm=round(d.c * 1000, 1), rod_exact_mm=round(F.c_exact * 1000, 2),
        C0_local_mm=[round((F.C0[0] - PD.LINE_X) * 1000, 1), round(F.C0[1] * 1000, 1)],
        virtual_rocker_centre_local_mm=[round((F.Bc[0] - PD.LINE_X) * 1000, 1), round(F.Bc[1] * 1000, 1)],
        tab_tip_from_pin3_mm=[round((F.Bc - O(YS[2]))[0] * 1000, 1), round((F.Bc - O(YS[2]))[1] * 1000, 1)])
    # tab geometry relative to the tie-bar centreline (constant, the tie bar does not rotate)
    B90 = F.B(90); b1, b2 = F.tab_base(90)
    rep['links']['tab'] = dict(reach_W_of_tiebar_mm=round((tie_x(90) - B90[0]) * 1000, 1), base_spacing_mm=2 * TAB_HALF * 1000,
                               diag_len_mm=round(float(np.linalg.norm(B90 - b1)) * 1000, 1),
                               B_y_from_pin1_mm=round((B90[1] - pin(YS[0], 90)[1]) * 1000, 1),
                               base_y_from_pin1_mm=[round((b1[1] - pin(YS[0], 90)[1]) * 1000, 1), round((b2[1] - pin(YS[0], 90)[1]) * 1000, 1)],
                               included_angle_deg=round(2 * math.degrees(math.atan2(TAB_HALF, tie_x(90) - B90[0])), 1))
    rep['sweep'] = F.sw_sum
    # ------------------------------------------------ states at 50 / 90 up / 130 / 90 down
    st = {}
    for key, th, up in (('50', T0, True), ('90 opening', 90, True), ('130', T1, True), ('90 closing', 90, False)):
        S = F.state(F.idx(th, up)); t = S['t']; C, B = S['C'], S['B']
        rod = B - C; crank = C - F.C0; rock = B - F.Bc
        mu = math.degrees(math.acos(abs(np.dot(rod, rock)) / (np.linalg.norm(rod) * np.linalg.norm(rock))))   # rod vs rocker arm
        cr = math.degrees(math.acos(np.clip(np.dot(rod, crank) / (np.linalg.norm(rod) * np.linalg.norm(crank)), -1, 1)))
        st[key] = dict(theta=round(t, 2), psi_deg_from_north=round(deg(crank), 1), crank_time_s=round(math.degrees(S['psi']) / 6, 1),
                       arm_bearing_deg=round(deg(-U(t)), 1), arm_to_tiebar_deg=round(t, 1),
                       rod_bearing_deg=round(deg(rod), 1), rod_to_tab_axis_deg=round(abs((deg(rod) - 90 + 180) % 360 - 180), 1),
                       rod_to_crank_deg=round(cr, 1), transmission_angle_deg=round(mu if mu <= 90 else 180 - mu, 1),
                       pin1_local_mm=[round((pin(YS[0], t)[0] - PD.LINE_X) * 1000), round(pin(YS[0], t)[1] * 1000)],
                       B_local_mm=[round((B[0] - PD.LINE_X) * 1000), round(B[1] * 1000)], C_local_mm=[round((C[0] - PD.LINE_X) * 1000), round(C[1] * 1000)],
                       dth_dpsi=round(float(s['dth'][S['i']]), 3))
    rep['states'] = st
    # transmission angle over the working part + overall
    mus = []
    for i in range(len(s['psi'])):
        rod = s['B'][i] - s['C'][i]; rock = s['B'][i] - F.Bc
        mu = math.degrees(math.acos(abs(np.dot(rod, rock)) / (np.linalg.norm(rod) * np.linalg.norm(rock)))); mus.append(mu)
    mus = np.array(mus); k = float(np.max(np.abs(s['dth'])))
    rep['transmission'] = dict(min_overall_deg=round(float(mus.min()), 1), min_working_deg=round(float(mus[np.abs(s['dth']) > 0.5 * k].min()), 1),
                               at_50_deg=st['50']['transmission_angle_deg'], at_130_deg=st['130']['transmission_angle_deg'])
    # ------------------------------------------------ sensitivities for on-site setting
    sens = {}
    for nm, dr, dc in (('rod +1 mm', 0, 0.001), ('crank +1 mm', 0.001, 0)):
        d2 = PD.Drive(YS, T0, T1); d2.r = d.r + dr; d2.c = d.c + dc; q = d2.sweep(n=1440)
        sens[nm] = dict(theta_min=q['theta'][0], theta_max=q['theta'][1],
                        d_min=round(q['theta'][0] - F.sw_sum['theta'][0], 3), d_max=round(q['theta'][1] - F.sw_sum['theta'][1], 3))
    rep['sensitivity'] = sens
    # ------------------------------------------------ loads, rod force, crank torque over a full turn
    L = PD.loads(YS, PANEL_OF, T0, T1, 0.53); tau_bound = L['sum_of_peaks_Nm']
    thg = np.linspace(T0, T1, 181); net = np.abs(np.array(L['curve'])) + PD.CH_TORQUE + PD.PIVOT_FRIC * 5
    Fr, Tc, Tn = [], [], []
    for i in range(len(s['psi'])):
        rod = s['B'][i] - s['C'][i]; e = rod / np.linalg.norm(rod); rock = s['B'][i] - F.Bc; crank = s['C'][i] - F.C0
        arm_rock = abs(rock[0] * e[1] - rock[1] * e[0]); arm_crank = abs(crank[0] * e[1] - crank[1] * e[0])
        tau_n = float(np.interp(s['th'][i], thg, net))
        f = tau_bound / max(arm_rock, 1e-6); Fr.append(f); Tc.append(f * arm_crank / ETA); Tn.append(tau_n / max(arm_rock, 1e-6) * arm_crank / ETA)
    Fr = np.array(Fr); Tc = np.array(Tc); Tn = np.array(Tn)
    work = np.abs(s['dth']) > 0.05
    M2 = 371.0
    rep['loads'] = dict(per_job_peak_Nm=L['per_job_peak_Nm'], channels_Nm=L['channels_Nm'], pivots_Nm=L['pivots_Nm'],
                        sum_of_peaks_Nm=tau_bound, net_peak_Nm=L['net_peak_Nm'],
                        rod_force_max_N=round(float(Fr[work].max())), crank_torque_max_Nm=round(float(Tc.max()), 1),
                        crank_torque_net_max_Nm=round(float(Tn.max()), 1), motor_M2_Nm=M2,
                        safety_factor_design=round(M2 / float(Tc.max()), 2), safety_factor_net=round(M2 / float(Tn.max()), 2),
                        power_out_W=round(float(Tc.max()) * 2 * math.pi * 0.93 / 60, 1))
    rep['curves'] = dict(psi_deg=np.degrees(s['psi'])[::8].tolist(), th=s['th'][::8].tolist(), mu=mus[::8].tolist(),
                         rod_N=Fr[::8].tolist(), crank_Nm=Tc[::8].tolist(), crank_net_Nm=Tn[::8].tolist(), dth=s['dth'][::8].tolist())
    # slip setting and the forces that follow from it
    T_slip = float(min(max(1.3 * Tc.max(), 60), 180)); tip_slip = T_slip / k / Rl
    rep['safety'] = dict(slip_torque_set_Nm=round(T_slip), note='set on site to 1.3-1.5 x the measured running torque (expected 60-180)',
                         panel_torque_at_slip_mid_Nm=round(T_slip / k, 1), arm_tip_force_at_slip_N=round(tip_slip),
                         edge_force_at_slip_N=round(T_slip / k / PD.HALF),
                         edge_speed_peak_mm_s_1rpm=round(k * 2 * math.pi / 60 * PD.HALF * 1000, 1),
                         edge_speed_avg_mm_s_30s=round(math.radians(T1 - T0) / 30 * PD.HALF * 1000, 1),
                         rpm_for_peak_27=round(27 / (k * 2 * math.pi / 60 * PD.HALF * 1000), 3))
    rep['safety']['s_per_stroke_for_peak_27'] = round(30 / rep['safety']['rpm_for_peak_27'], 1)
    rep['safety']['vfd_Hz_for_peak_27'] = round(50 * rep['safety']['rpm_for_peak_27'] / 0.93, 1)
    rep['safety']['vfd_Hz_for_30s'] = round(50 * 1.0 / 0.93, 1)
    # strength (design tip force 500 N = 2x the slip case)
    Fd = 500.0
    W_arm = (20 * 40 ** 3 - 16 * 36 ** 3) / 12 / 20                  # RHS 40x20x2, bending about the vertical axis, mm^3
    M_arm = Fd * (R_PIN - PLATE_U[1]) * 1000
    I_tie = (40 * 20 ** 3 - 36 * 16 ** 3) / 12
    rep['strength'] = dict(design_tip_force_N=Fd, arm_root_moment_Nm=round(M_arm / 1000, 1), arm_stress_MPa=round(M_arm / W_arm, 1),
                           arm_SF_S235=round(235 / (M_arm / W_arm), 1),
                           tie_bar_buckling_kN=round(math.pi ** 2 * 210e3 * I_tie / (960 ** 2) / 1000, 1),
                           rod_buckling_kN=round(math.pi ** 2 * 210e3 * (math.pi / 64 * (20 ** 4 - 16 ** 4)) / ((d.c * 1000) ** 2) / 1000, 1),
                           bushing_pressure_MPa=round(Fd / (10 * 10 * 2), 2), shoulder_screw_stress_MPa=round(Fd * 15 / (math.pi * 10 ** 3 / 32), 1),
                           crank_stress_at_180Nm_MPa=round(180e3 / (10 * 50 ** 2 / 6), 1),
                           clamp_pair_twist_Nm=round(Fd * (R_PIN - BOLT_U), 1),
                           bolt_pair_shear_N=round(Fd * (R_PIN - BOLT_U) / 0.120 + Fd / 2),
                           linkage_weight_per_panel_kg=3.5)
    # ------------------------------------------------ clearances over a full crank turn, with height bands
    rep['clear'] = clearances(F)
    rep['setting_marks'] = {f'{th:.0f}': dict(west_edge_end_from_pivot_mm=[round(-PD.HALF * math.sin(math.radians(th)) * 1000), round(PD.HALF * math.cos(math.radians(th)) * 1000)],
                                              pin_from_pivot_mm=[round(lever(th)[0] * 1000), round(lever(th)[1] * 1000)])
                            for th in (T0, 90, T1)}
    return rep, F

def zover(a, b): return a[0] < b[1] and b[0] < a[1]
def zgap(a, b): return max(b[0] - a[1], a[0] - b[1])

def clearances(F):
    s = F.sw; res = {}
    pipes = [LineString(p) for p in PD.DARK_PIPES]
    def upd(k, v):
        res[k] = min(res.get(k, 9.0), v)
    walls = dict(N_wall=PD.NWALL, pier=PD.PIER)
    gb = Polygon([(F.C0[0] - 0.090, F.C0[1] - 0.100), (F.C0[0] + 0.070, F.C0[1] - 0.100), (F.C0[0] + 0.070, F.C0[1] + 0.100), (F.C0[0] - 0.090, F.C0[1] + 0.100)])
    mot = Polygon([(F.C0[0] - 0.060, F.C0[1] + 0.100), (F.C0[0] + 0.060, F.C0[1] + 0.100), (F.C0[0] + 0.060, F.C0[1] + 0.400), (F.C0[0] - 0.060, F.C0[1] + 0.400)])
    br = Polygon([(PIPE_X - 0.074, F.C0[1] - 0.150), (PIPE_X - 0.064, F.C0[1] - 0.150), (PIPE_X - 0.064, F.C0[1] + 0.150), (PIPE_X - 0.074, F.C0[1] + 0.150)])
    fixed_motor = unary_union([gb, mot, br])
    for i in range(0, len(s['psi']), 4):
        t = float(s['th'][i]); C = s['C'][i]; B = s['B'][i]
        P = [PD.rect(y, t) for y in YS]
        tie = tie_poly(t); pps = [pinplate_poly(y, t) for y in YS]; slv = [sleeve_poly(y, t) for y in YS]
        arms = [arm_poly(y, t) for y in YS]; plates = [plate_poly(y, t) for y in YS]; cl = [clamp_poly(y, t) for y in YS]
        mem, tip, bp = F.tab_polys(t); tab = unary_union(mem + [tip] + bp)
        rod = LineString([C, B]).buffer(0.015); crank = LineString([F.C0, C]).buffer(0.025).union(Point(F.C0).buffer(TL_R))
        rod_mid = LineString([C + (B - C) * 0.06, B - (B - C) * 0.06]).buffer(0.015)
        drive = [('tie_bar', tie), ('pin_plates', unary_union(pps)), ('tab', tab), ('rod', rod), ('crank', crank)]
        for j, Pl in enumerate(P):
            for nm, g in drive: upd(f'{nm}->panels', Pl.distance(g))
            upd('motor+bracket->panels', Pl.distance(fixed_motor))
            for k in range(5):
                if k != j:
                    upd('arm/plate/clamp->other panels', Pl.distance(unary_union([arms[k], plates[k], cl[k]])))
        for nm, g in drive + [('arms', unary_union(arms))]:
            for wn, w in walls.items(): upd(f'{nm}->{wn}', g.distance(w))
        upd('tie_bar->pipes (plan)', min(p.distance(tie) for p in pipes))
        upd('arms->pipes (plan)', min(p.distance(unary_union(arms)) for p in pipes))
        upd('tab->pipes (plan)', min(p.distance(tab) for p in pipes))
        # same-height pairs inside the drive
        upd('rod (mid 88%)->tab members (z overlap)', rod_mid.difference(Point(B).buffer(0.08)).distance(unary_union(mem).difference(Point(B).buffer(0.08))) if not rod_mid.difference(Point(B).buffer(0.08)).is_empty else 9)
        upd('crank->tab (z overlap)', crank.distance(tab))
        upd('crank->tie bar / pin plates (plan)', crank.distance(unary_union([tie] + pps)))
        upd('rod->pin sleeves/heads (plan, z gap 6)', rod_mid.distance(unary_union(slv)))
        upd('rod->tie bar (plan, z gap 7)', rod_mid.distance(tie))
        upd('rod->motor/gearbox (plan)', rod_mid.distance(fixed_motor))
        upd('crank tip->gearbox/bracket (plan)', Point(C).buffer(0.025).distance(br))
    out = {k: round(v * 1000) for k, v in res.items()}
    out['z: crank/rod top 2560 -> lowest pipe bottom'] = Z['pipe_band'][0] - Z['crank_band'][1]
    out['z: moving parts top 2685 -> slab'] = Z['slab'] - Z['plate'][1]
    out['z: panel top 2850 -> slab (nothing in the 10 mm gap)'] = Z['slab'] - Z['panel_top']
    out['z: gearbox top 2715 -> slab'] = Z['slab'] - Z['gearbox'][1]
    out['z: lowest moving (TL hub 2512) -> dark cables 2500'] = Z['tl'][0] - Z['cables_dark_max']
    return out

if __name__ == '__main__':
    rep, F = analyse()
    json.dump(rep, open(os.path.join(OUT, '_calc_v3.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pr = {k: v for k, v in rep.items() if k != 'curves'}
    print(json.dumps(pr, indent=1, default=str))
