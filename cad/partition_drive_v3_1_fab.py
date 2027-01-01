# Pinrose partition drive v3.1 - the artist's idea (2027-01-01): her C-clamp + a male ROD END (heim joint) screwed into the
# clamp's M8 SPINE hole is the tie-bar pin. No arm plates, no 750 arms, no bronze bushings.
# Reuses partition_drive_v3_fab (Fab, states, loads, clearances) by re-parametrising its module globals:
#   R_PIN = half panel 513 + spine 5 + eye centre 30 past the spine = 548 ; N_OFF = spine hole at mid-throat = -12.5 (S)
#   tie bar 80 mm WEST of the eye line (the panel corners reach 7 mm W of the eyes at 50/130 deg - a bar ON the eyes hits them)
#   2 clamps + 2 rod ends per panel (eyes at 2540 / 2660) on ONE vertical axis: this hinge stops the bar + tab rolling
#   about the ball line (5 balls in one line = free roll) and halves the shank bending.
# Frame as v2/v3: plan metres, x east, y north, N wall y = 0, partition line x = 8.525.
# Run: <cad venv>/bin/python cad/partition_drive_v3_1_fab.py   -> cad/out_partition_drive/v3_1_fab/_calc_v3_1.json
import math, json, os
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely import affinity
import partition_drive_v3_fab as V
PD = V.PD

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'out_partition_drive', 'v3_1_fab')
os.makedirs(OUT, exist_ok=True)
V.OUT = OUT

# ---------------------------------------------------------------- her parts (measured from photo 09 + SKF catalogue)
HALF = PD.HALF                      # 513 (1000 panel + 13 edge profile, conservative; measure on site)
SPINE_T = 0.005                     # clamp strip 5 mm
THROAT = 0.130                      # fixed flange inner face -> screw flange inner face (v3 model of her clamp)
CLAMP_H = 0.040                     # strip width (vertical)
FLANGE_L = 0.050                    # flanges reach 50 along the faces
SCREW_U = 0.025                     # M10 screw 25 from the edge, on the S (-N) flange
SCREW_OUT = 0.055                   # screw end + hex head stick out 55 past the S flange
# rod end, male, DIN ISO 12240-4 series K.  SA 8 E: d 8, d2 25, B 8, C1 6.5, h 42, l1 21, alpha 15, C 5.5 kN, C0 12.9 kN
RE = {'M8': dict(part='SKF SA 8 E', d=8, d2=25, B=8, C1=6.5, h=42, l1=21, alpha=15, C=5.5, C0=12.9, nut_t=5, nut_af=13, d3=6.466),
      'M10': dict(part='SKF SA 10 E', d=10, d2=30, B=9, C1=7.5, h=48, l1=26, alpha=12, C=8.15, C0=18.3, nut_t=6, nut_af=17, d3=8.160)}
SIZE = os.environ.get('PD_RE', 'M10')   # recommended M10 (spine re-tapped M10); her M8 parts = prototype / spares
R8 = RE[SIZE]
E_EYE = 0.030                       # eye centre -> spine outer face. SA 10 E: min 22 + 6 nut = 28, max 48 - 11 (spine + nut) = 37
R_PIN = HALF + SPINE_T + E_EYE      # 0.548
N_OFF = -(THROAT / 2 - 0.0525)      # spine hole at mid-spine: 12.5 mm S of the panel centre plane (fixed flange on the N face)
TIE_OFF = 0.090                     # tie-bar CL 90 W of the eye line (panel corners reach 15 W of the eyes at 50/130)
TIE_W = 0.040
EAR_R = 0.015; EAR_W = 0.030; EAR_T = 0.010   # ear flat 30x10, end R15 around the eye bolt
BACK_T = 0.008; BACK_W = 0.060      # back plate 8 thick, 60 wide (y)
SADDLE = dict(x=(-TIE_OFF - 0.020, -TIE_OFF + 0.020), y=(-0.050, 0.050))   # relative to the pin; on top of the bar, welded to the back plate
EYE_DZ = 0.120                      # the two eyes of one panel: 2540 / 2660
WASH = 2.0                          # spacer washer OD <= dk on each side of the inner ring

for mod in (PD, V):
    mod.R_PIN = R_PIN; mod.N_OFF = N_OFF
V.TIE_OFF = TIE_OFF
V.TAB_HALF = 0.200                  # tab base +-200 (v3 +-250): keeps the tab base plates clear of the pin-4 bracket saddle
V.ETA = 0.8

Z = dict(V.Z)
_b = R8['B'] / 2; _e = EAR_T * 1000; _nut = R8['nut_af'] * 1.155 / 2
Z.update(clampA=(2640, 2680), clampB=(2520, 2560), eyeA=2660, eyeB=2540, ringA=(2660 - _b, 2660 + _b), ringB=(2540 - _b, 2540 + _b),
         earB=(2540 + _b + WASH, 2540 + _b + WASH + _e), earA=(2660 - _b - WASH - _e, 2660 - _b - WASH),
         saddle=(2584, 2592), tie=(2564, 2584),
         boltB_head=(round(2540 - _b - WASH - 6.4, 1), 2540 - _b - WASH), boltA_head=(2660 + _b + WASH, round(2660 + _b + WASH + 6.4, 1)),
         nutB_in=(2540 + _b + WASH + _e, 2540 + _b + WASH + _e + 10), nutA_in=(2660 - _b - WASH - _e - 10, 2660 - _b - WASH - _e),
         nutA=(2660 - _nut, 2660 + _nut), nutB=(2540 - _nut, 2540 + _nut), housing_halfwidth=R8['C1'] / 2)
Z['back'] = (Z['earB'][0], Z['earA'][1])
Z['moving_top'] = math.ceil(Z['boltA_head'][1]); Z['moving_low_at_panels'] = math.floor(Z['boltB_head'][0])
for k in ('plate', 'bolts', 'arm', 'ptfe', 'flange_top', 'sleeve', 'flange_bot', 'washer', 'screw_head', 'pinplate'):
    Z.pop(k, None)
Z['plate'] = (Z['boltB_head'][0], Z['moving_top'])     # V.clearances uses Z['plate'][1] as "moving top"
V.Z = Z

# ---------------------------------------------------------------- plan bodies (panel frame a = along -U from the axis, b = along N)
def pframe(y, t, pts): return V.pframe(y, t, pts)
def clamp_poly(y, t):
    h = HALF; nN = 0.0525; nS = 0.0525 - THROAT
    pts = [(h + SPINE_T, nN + SPINE_T), (h - FLANGE_L, nN + SPINE_T), (h - FLANGE_L, nN), (h, nN), (h, nS), (h - FLANGE_L, nS),
           (h - FLANGE_L, nS - SPINE_T), (h + SPINE_T, nS - SPINE_T)]
    return Polygon(pframe(y, t, pts))
def screw_poly(y, t):
    h = HALF; nS = 0.0525 - THROAT - SPINE_T; u = h - SCREW_U
    return Polygon(pframe(y, t, [(u - 0.010, nS), (u + 0.010, nS), (u + 0.010, nS - SCREW_OUT), (u - 0.010, nS - SCREW_OUT)]))
def clampset_poly(y, t): return unary_union([clamp_poly(y, t), screw_poly(y, t)])
def nut_poly(y, t):
    """jam nut on the spine outer face (across corners, full height +-AF*1.155/2 about the eye axis)"""
    a0 = HALF + SPINE_T; a1 = a0 + R8['nut_t'] / 1000; w = R8['nut_af'] / 2000 * 1.155
    return Polygon(pframe(y, t, [(a0, N_OFF - w), (a1, N_OFF - w), (a1, N_OFF + w), (a0, N_OFF + w)]))
def neck_poly(y, t):
    """jam nut + shank + housing neck, from the spine outer face to the eye (eye disc excluded)"""
    a0 = HALF + SPINE_T; a1 = R_PIN - R8['d2'] / 2000 + 0.003; w = R8['nut_af'] / 2000 * 1.155
    return Polygon(pframe(y, t, [(a0, N_OFF - w), (a1, N_OFF - w), (a1, N_OFF + w), (a0, N_OFF + w)]))
def eye_poly(y, t): return Point(V.pin(y, t)).buffer(R8['d2'] / 2000)
def rodend_poly(y, t): return unary_union([neck_poly(y, t), eye_poly(y, t)])
# bar-frame parts (translate with the pin, never turn)
def _rel(y, t, g): p = V.pin(y, t); return affinity.translate(g, p[0], p[1])
EAR0 = unary_union([box(-TIE_OFF + 0.020 + BACK_T, -EAR_W / 2, 0.0, EAR_W / 2), Point(0, 0).buffer(EAR_R)])
BACK0 = box(-TIE_OFF + 0.020, -BACK_W / 2, -TIE_OFF + 0.020 + BACK_T, BACK_W / 2)
SADDLE0 = box(SADDLE['x'][0], SADDLE['y'][0], SADDLE['x'][1], SADDLE['y'][1])
def ear_poly(y, t): return _rel(y, t, EAR0)
def back_poly(y, t): return _rel(y, t, BACK0)
def saddle_poly(y, t): return _rel(y, t, SADDLE0)
def bracket_poly(y, t): return unary_union([ear_poly(y, t), back_poly(y, t), saddle_poly(y, t)])

# re-point the v3 helpers used by V.clearances / drawings: "arm" = rod end neck, "plate" = clamp screw, "pin plate" = bracket
V.clamp_poly = clamp_poly; V.arm_poly = rodend_poly; V.plate_poly = screw_poly; V.pinplate_poly = bracket_poly; V.sleeve_poly = eye_poly

def zov(a, b): return a[0] < b[1] and b[0] < a[1]

def own_checks(F):
    """z-aware plan gaps between the bar-frame parts and the panel-frame parts, over a full crank turn (all 5 panels)."""
    s = F.sw; res = {}
    def upd(k, v): res[k] = min(res.get(k, 9.0), v)
    bar_parts = dict(earA=(ear_poly, Z['earA']), earB=(ear_poly, Z['earB']), back=(back_poly, Z['back']), saddle=(saddle_poly, Z['saddle']))
    for i in range(0, len(s['psi']), 4):
        t = float(s['th'][i]); tie = V.tie_poly(t)
        for j, y in enumerate(V.YS):
            P = PD.rect(y, t)
            pan = dict(clampA=(clampset_poly(y, t), Z['clampA']), clampB=(clampset_poly(y, t), Z['clampB']),
                       nutA=(nut_poly(y, t), Z['nutA']), nutB=(nut_poly(y, t), Z['nutB']))
            upd('tie bar -> panels (plan, full height)', P.distance(tie))
            for bn, (fn, zb) in bar_parts.items():
                for k, yk in enumerate(V.YS):
                    g = fn(yk, t)
                    upd('bracket M2 -> panels (plan, full height)', P.distance(g))
                    for pn, (pg, zp) in pan.items():
                        if not zov(zb, zp): continue
                        d = pg.distance(g)
                        upd(f'bracket M2 -> clamps/screws/nuts (same z){" own" if k == j else " other"}', d)
            for pn, (pg, zp) in pan.items():
                if zov(Z['tie'], zp): upd('tie bar -> clamps (same z)', pg.distance(tie))
    return {k: round(v * 1000, 1) for k, v in res.items()}

def direct_on_eyes():
    """artist's literal proposal: the tie bar straight over the eyes (TIE_OFF 0). Min plan gap bar -> panels over 50..130."""
    out = {}
    for off in (0.0, 0.030, 0.050, TIE_OFF):
        m = 9.0
        for t in np.linspace(V.T0, V.T1, 161):
            x = V.pin(V.YS[0], t)[0] - off
            bar = box(x - TIE_W / 2, V.pin(V.YS[-1], t)[1] - 0.1, x + TIE_W / 2, V.pin(V.YS[0], t)[1] + 0.1)
            m = min(m, min(PD.rect(y, t).distance(bar) for y in V.YS))
            if m <= 0: m = -min(PD.rect(y, t).intersection(bar).area for y in V.YS); m = min(m, 0)
        out[f'bar CL {off*1000:.0f} W of the eyes'] = round(m * 1000, 1) if m > 0 else 'COLLIDES'
    # how far the panel corner reaches W of the eye line
    reach = max((V.pin(0, t)[0] - min(c[0] for c in PD.rect(0, t).exterior.coords)) for t in np.linspace(V.T0, V.T1, 161))
    out['panel corner reaches W of the eye line, max over 50-130 (mm)'] = round(reach * 1000, 1)
    return out

def r_table():
    """crank / rod for the real pin radius (measure: half panel + spine + eye), same crank axis, exact 50-130."""
    rows = []
    save = (PD.R_PIN, PD.N_OFF)
    for R in (0.535, 0.541, 0.548, 0.554, 0.561):
        PD.R_PIN = R
        d = PD.Drive(V.YS, V.T0, V.T1); d.r = round(d.r * 2000) / 2000; d.c = round(d.c * 2000) / 2000; q = d.sweep(n=1440)
        rows.append(dict(R_pin_mm=round(R * 1000), crank_mm=round(d.r * 1000, 1), rod_mm=round(d.c * 1000, 1), theta=q['theta'],
                         transmission_min=q['transmission_min_deg']))
    PD.R_PIN, PD.N_OFF = save
    return rows

def analyse():
    rep, F = V.analyse()
    rep['version'] = 'v3.1 (artist: clamp + rod end as the pin)'
    rep['inputs']['R_pin_mm'] = round(R_PIN * 1000, 1); rep['inputs']['N_off_mm'] = round(N_OFF * 1000, 1)
    Rl = float(np.linalg.norm(PD.lever(90)))
    LK = rep['links']
    LK['pin'] = dict(half_panel_mm=HALF * 1000, spine_mm=SPINE_T * 1000, eye_past_spine_mm=E_EYE * 1000, R_pin_mm=round(R_PIN * 1000, 1),
                     N_off_mm=round(N_OFF * 1000, 1), effective_mm=round(Rl * 1000, 1), eyes_z=[Z['eyeB'], Z['eyeA']],
                     eye_range_mm=[R8['h'] - R8['l1'] + R8['nut_t'], R8['h'] - 10])
    for k in [k for k in list(LK) if k.startswith('arm_')]: LK.pop(k)
    # ------------------------------------------------ forces (v3 loads, new lever)
    L = rep['loads']; S = rep['safety']
    ths = np.linspace(V.T0, V.T1, 91)
    s_min = min(abs(PD.lever(t)[0]) / np.linalg.norm(PD.lever(t)) for t in ths)
    tau_panel = max(max(L['per_job_peak_Nm'].values()), L['channels_Nm'])
    k = float(np.max(np.abs(F.sw['dth']))); T_slip = S['slip_torque_set_Nm']
    F_run = tau_panel / (Rl * s_min)                  # one panel, running (bar force along the bar)
    F_slip = T_slip / k / (Rl * s_min)                # whole slip torque on ONE held panel, worst lever angle
    R3 = 0.7549
    # roll: bar + tab weight about the ball line (needs the 2-eye hinge)
    m_tab = 2 * 1.43 * 0.965 + 0.5 + 2 * 0.3 + 0.7; x_tab = LK['tab']['reach_W_of_tiebar_mm'] / 2000 + TIE_OFF
    m_bar = 1.75 * LK['tie_bar_len_mm'] / 1000; m_br = 5 * 0.55
    M_roll = 9.81 * (m_tab * x_tab + m_bar * TIE_OFF + m_br * TIE_OFF / 2)
    F_roll_eye = M_roll / 5 / (EYE_DZ)
    def eye_load(F_panel, n_eyes, roll=True):
        f = F_panel / n_eyes
        return math.hypot(f, F_roll_eye if roll else 0)
    def shank(size, F_eye):
        d3 = RE[size]['d3']; W = math.pi * d3 ** 3 / 32; lb = E_EYE * 1000 - RE[size]['nut_t']     # ball centre -> jam-nut face
        return round(F_eye * lb / W, 1)
    e2r, e2s = eye_load(F_run, 2), eye_load(F_slip, 2)
    YIELD, FAT_AMP = 350.0, 50.0     # conservative: rod-end housing steel (C45-class) yield; thread fatigue amplitude (ISO 898 rolled ~50)
    opts = {}
    for size in ('M8', 'M10'):
        for n in (1, 2):
            run = eye_load(F_run, n, roll=(n == 2)); slip = eye_load(F_slip, n, roll=(n == 2))
            amp = shank(size, F_run / n); sl = shank(size, slip)
            opts[f'{size} x{n}/panel'] = dict(part=RE[size]['part'], eye_load_running_N=round(run), eye_load_slip_N=round(slip),
                                           shank_alt_MPa=amp, shank_running_MPa=shank(size, run), shank_slip_MPa=sl,
                                           SF_static_slip=round(YIELD / sl, 1), SF_fatigue=round(FAT_AMP / amp, 2), C0_margin=round(RE[size]['C0'] * 1000 / slip),
                                           roll='held (hinge per panel)' if n == 2 else 'FREE - bar + tab roll about the ball line',
                                           ok=bool(n == 2 and YIELD / sl >= 2 and FAT_AMP / amp >= 1.5))
    rep['forces_v3_1'] = dict(
        panel_torque_running_max_Nm=round(tau_panel, 1), panel_torque_held_panel_at_slip_Nm=round(T_slip / k, 1),
        lever_sin_min=round(s_min, 3), pin_force_running_N=round(F_run), pin_force_slip_one_panel_held_N=round(F_slip),
        vs_v3_factor=round(R3 / Rl, 2), v3_same_case_N=[round(tau_panel / (R3 * s_min)), round(T_slip / k / (R3 * s_min))],
        rod_force_max_N=L['rod_force_max_N'], crank_torque_max_Nm=L['crank_torque_max_Nm'],
        note='same panel torques, same crank torque and work; pin and tie-bar forces x R_v3/R_v3.1')
    rep['roll'] = dict(tab_kg=round(m_tab, 1), tab_arm_mm=round(x_tab * 1000), bar_kg=round(m_bar, 1), roll_moment_Nm=round(M_roll, 1),
                       one_eye_per_panel='5 balls on ONE line: bar + tab turn freely about it -> the tab droops until the balls hit their tilt stop. NOT OK.',
                       two_eyes_per_panel=f'2 eyes 120 apart on one vertical axis = a hinge per panel: roll held by couples of {F_roll_eye:.0f} N per eye (5 panels share).',
                       F_roll_eye_N=round(F_roll_eye))
    rep['rod_end'] = dict(
        chosen=f'{R8["part"]} (male RH, steel/steel, relubricable) x10, C0 {R8["C0"]} kN, tilt {R8["alpha"]} deg', size=SIZE,
        eye_centre_past_spine_mm=E_EYE * 1000, shank_bending_arm_mm=E_EYE * 1000 - R8['nut_t'],
        allowable=f'housing steel yield taken {YIELD:.0f} MPa (conservative), thread fatigue amplitude {FAT_AMP:.0f} MPa',
        options=opts,
        verdict='2 rod ends per panel are REQUIRED (roll). With 2 per panel: M10 (SA 10 E) passes static and fatigue with margin; '
                'her M8 parts pass static but the fatigue margin is thin -> M10 recommended, M8 ok for the trial / spares.')
    rep['clamp'] = dict(pull_off_component_N=round(e2s * math.sin(math.radians(40))), clamp_hold_N='>= 1000 (M10 screw hand-tight ~2-3 kN x mu 0.3 x 2 faces)',
                        edge_twist='force on each clamp is horizontal at the clamp height: across the panel it bears on a flange (no friction needed), along the panel it is friction; the 2 clamps act 120 apart, so the edge sees a couple of <= '
                        f'{round(F_roll_eye * 0.12 * 1, 1)} N.m - negligible for a 105 mm panel edge.')
    rep['own_clear_mm'] = own_checks(F)
    rep['direct_on_eyes'] = direct_on_eyes()
    rep['R_table'] = r_table()
    # strength of the remaining steel (bar/tab/rod as v3; bracket ear)
    Fd = 2 * e2s; ear_arm = TIE_OFF - 0.028
    rep['strength'] = dict(design_eye_force_N=round(Fd), ear_arm_mm=round(ear_arm * 1000), ear_root_moment_Nm=round(Fd * ear_arm, 2),
                           ear_stress_MPa=round(Fd * ear_arm * 1000 / (EAR_W * 1000 * (EAR_T * 1000) ** 2 / 6), 1),
                           bolt=f'M{R8["d"]} 8.8 bolt clamps the inner ring (ring must NOT turn on the bolt; the motion is in the ball)',
                           tie_bar_buckling_kN=rep['strength']['tie_bar_buckling_kN'], rod_buckling_kN=round(math.pi ** 2 * 210e3 * (math.pi / 64 * (20 ** 4 - 16 ** 4)) / ((F.d.c * 1000) ** 2) / 1000, 1),
                           crank_stress_at_180Nm_MPa=rep['strength']['crank_stress_at_180Nm_MPa'], linkage_weight_per_panel_kg=round((m_bar + m_tab) / 5 + 0.55 + 0.06, 1))
    # tidy the v3 clearance names that no longer apply
    C = rep['clear']; ren = {'arm/plate/clamp->other panels': 'clamp/rod end/screw -> other panels', 'arms->pipes (plan)': 'rod ends -> pipes (plan)',
                             'pin_plates->panels': 'brackets M2 -> panels', 'rod->pin sleeves/heads (plan, z gap 6)': 'rod -> eye brackets (plan)',
                             'crank->tie bar / pin plates (plan)': 'crank -> tie bar / brackets (plan)'}
    for a, b in ren.items():
        if a in C: C[b] = C.pop(a)
    for kk in [kk for kk in C if kk.startswith('arms->') or kk.startswith('z: moving parts top')]: C.pop(kk)
    C[f'z: moving top {Z["moving_top"]} -> slab'] = Z['slab'] - Z['moving_top']
    C[f'z: lowest moving at the panels (bolt head {Z["moving_low_at_panels"]}) -> dark cables 2500'] = Z['moving_low_at_panels'] - Z['cables_dark_max']
    rep['setting_marks'] = {f'{th:.0f}': dict(west_edge_end_from_pivot_mm=[round(-HALF * math.sin(math.radians(th)) * 1000), round(HALF * math.cos(math.radians(th)) * 1000)],
                                              eye_from_pivot_mm=[round(PD.lever(th)[0] * 1000), round(PD.lever(th)[1] * 1000)])
                            for th in (V.T0, 90, V.T1)}
    return rep, F

if __name__ == '__main__':
    rep, F = analyse()
    json.dump(rep, open(os.path.join(OUT, '_calc_v3_1.json'), 'w'), indent=1, default=lambda o: o.tolist() if hasattr(o, 'tolist') else str(o))
    pr = {k: v for k, v in rep.items() if k != 'curves'}
    print(json.dumps(pr, indent=1, default=str))
