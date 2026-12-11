"""Pinrose unit v14 = v13 with ONE straight channel line through the unit centre for every type (Eily, Dec 11).

Eily on v13: "the channels always continue in a straight line, no zig-zag like you did" (and before: "the notch should pass through
the middle of the Pinrose, the centre of the diagonal lines"). v14 changes ONLY the notch placement: per type the channel is ONE line
through M = midpoint between the middles of the two outer straight lines, at the type's angle. Both notches sit where that line
crosses the straight sides (symmetric about M; at 0 deg exactly on the side middles), collinear, faces parallel to the channel.
Everything placed off the notches (bracket reliefs, lock-rib split, tip-screw side/position, wall screw 2, labels) follows them.
The v13 text below is kept for the rest of the design; its "centred on the middle of each side" paragraph is superseded.

--- v13 docstring ---
Pinrose unit v13 = v7 logic per angle + a screwed cover-to-bracket closure (Eily, Dec 11).

Eily on v12: "not good. I need a file like v7, but with the notch open in the cover too, for the 7 angles. The snap between the
wall part and the cover does not close well (motor weight + motion + any position on the wall). Something small may show."

7 TYPES 0, +12, -14, +25, -27, +38, -40 deg = the channel angle vs square-to-the-unit's-axis (sign as v10: +tau = seen from the
room with the channel horizontal, the unit is turned counter-clockwise). ARTIST CORRECTION (Dec 11): on BOTH sides the notch is
centred on the MIDDLE of the outer straight line (v7 NOTCH_AT 0.5) for every type; only its angle changes. So each side has its own
channel line through that middle point: the left and right channels are parallel but in general NOT collinear (offset logged per
type as left_right_channel_line_offset_mm). Per type a cover AND its own bracket; strap + ring common.

CHANNEL (v7 logic): the straight-cut 17 x 17 channel comes INTO the unit through each straight side and ENDS inside, 10 mm past
  the inner wall face on its centre line (CH_IN). Where the type's incidence is so steep that the short-edge corner would stop
  short of the inner face (the open notch would show a gap), that side's insertion is lengthened until both corners are at least
  CORNER_MIN inside. No tunnel, no pass-through, no stubs.
COVER (`cover_<type>.stl`) = v6 shell + per straight side an OPEN U-notch at that type's angle: side faces parallel to the channel,
  0.5 play per side (NOTCH_CLR, as v7), 17.5 deep from the rim. + 2 screw pads inside the wall (45 deg undersides) with a
  countersunk teardrop clearance hole each + the type text embossed on the inner floor.
  Prints front face down / rim up: notches open upward, pads and holes self-supporting -> no supports.
BRACKET (`pinruswall_<type>.stl`) = v6 plate + v9 stiffeners + v10 web, then
  RELIEF per side (v7 style) = the channel end footprint inside the unit + 1.0 side margin over the 0.5 play (20 wide square to
  the channel) and 0.5 past the end face, cut through the plate and everything below it;
  LOCK RIBS split per type >= RIB_GAP clear of the relief (v10/v12 logic); on the side of the tip screw the screw block takes the
  place of the tip-side piece when they would collide;
  2 SCREW BLOCKS (closure): one at the round end on the axis, one on a straight side near the tip (side + position chosen per type
  off the notches and so the screwdriver's path outside is not crossed by that type's channel), each with a teardrop pilot hole;
  wall screws y 15.5 / y 95 kept unless the relief comes within SCREW_RELIEF_MIN of a countersink (then y 95 moves on the axis);
  type text embossed on the inner face.
CLOSURE: 2 x ST2.9 x 9.5 countersunk self-tapping screws (ISO 7050 / DIN 7982 C, = #4 x 3/8" flat head), through the cover side
  wall (flush heads, ~5.5 mm) into the bracket blocks. The in-plane snaps stay as locators with a lighter bump (BUMP_P 0.35).
Unchanged: shell outside (apart from the notches and the 2 countersinks), cup, motor housing, straps, nut bosses, wire gate, ring.

Run: bash scripts/run_all_v14.sh  (pinrose_v14.py -> checks_v14.py -> render_v14.py -> step_v14.py -> print/1_unit_v14)
"""
import json
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
from shapely import affinity
import pinrose_v2 as V
import pinrose_v6 as P6
import pinrose_v9 as P9
import pinrose_v10 as P10
import pinrose_v12 as P12
from pinrose_v7 import side_frames
from pinrose_v2 import U, D, I, prism, save, RIM_Z, AXIS_X, REF

# ============================== v14 PARAMETERS ==============================
TYPES = P10.TYPES                 # {"t0": 0, "p12": 12, "m14": -14, "p25": 25, "m27": -27, "p38": 38, "m40": -40}
OFFSETS = P10.OFFSETS             # v10/v12 line placement
COUNTS = P10.COUNTS               # her Version 2: 8 / 12 / 5 / 4 / 4 / 6 / 11
LABEL = P12.LABEL
CH_W, CH_H, CH_WALL = P10.CH_W, P10.CH_H, P10.CH_WALL     # 17 x 17 channel (1.0 wall assumed)
NOTCH_CLR = 0.5                   # play per side, square to the channel faces (v7)
NOTCH_D = 17.5                    # notch depth from the rim (17 + 0.5)
CH_IN = 10.0                      # channel end past the inner wall face, on its centre line (v7 CONDUIT_IN)
CORNER_MIN = 2.0                  # both end corners at least this far past the inner face (else that side goes deeper)
REL_SIDE = 1.0                    # bracket relief side margin beyond the 0.5 play (v7 RELIEF_SIDE) -> 20 square to the channel
REL_END = 0.5                     # relief past the channel end face (v7: 10 + 0.5 = 10.5)
RIB_GAP, RIB_PIECE_L = P10.RIB_GAP, P10.RIB_PIECE_L
WEB_H, WEB_Y, WEB_HALF_W = P10.WEB_H, P10.WEB_Y, P10.WEB_HALF_W
SCREW_ACCESS_R = 5.75             # wall-screw head/driver access kept free round each wall screw
SCREW_RELIEF_MIN = 2.0            # wall-screw countersink rim <-> relief
SCREW2_Y_PREF = 95.0
SCREW1_MIN_DY = 25.0
# ---- closure screws (cover side wall -> bracket block)
CS_NAME = "ST2.9 x 9.5 countersunk self-tapping screw, ISO 7050 / DIN 7982 C (= #4 x 3/8\" flat head), stainless A2"
CS_D = 2.9                        # thread major diameter
CS_L = 9.5                        # overall length (countersunk: measured incl. the head)
CS_HEAD_D = 5.5                   # head diameter (ISO 7050 dk max)
CS_HEAD_K = 1.3                   # cone height of a 90 deg head from 5.5 to the 2.9 shank
CS_CLR_D = 3.2                    # clearance hole in the cover (teardrop, tip up)
CS_CSK_D = 5.8                    # 90 deg countersink diameter at the outer face -> head 0.15 under flush
PILOT_D = 2.4                     # pilot in the bracket block for ST2.9 in PLA/PETG (teardrop, tip toward the bed)
SCR_Z = 42.0                      # screw axis height (rim = wall at z 50): 8 mm in front of the wall
WALL_T = P6.WALL_T                # 1.6
PAD_T = 1.2                       # cover pad inside the wall at each screw -> 2.8 mm of plastic under the head
PAD_W = 12.0                      # pad length along the wall
PAD_Z = (35.5, 46.6)              # pad bottom at the wall (45 deg underside rising inward), top 0.4 under the plate
GAP = 0.2                         # pad face <-> bracket block face
BLK_W = 9.0                       # block width along the wall
BLK_D = 8.5                       # block depth from its face (pilot 7.5 deep, 1.0 floor)
BLK_Z0 = 36.5                     # block bottom (plate inner face is z 47)
PILOT_DEPTH = 7.5
DRIVER_R = 3.0                    # screwdriver shaft radius for the access check outside the unit
DRIVER_L = 100.0                  # straight free length wanted in front of each closure screw
TIP_S_RANGE = (26.0, 50.0)        # candidate positions of the tip screw on a straight side (s from the side's middle)
GATE_MIN = 1.0                    # tip block <-> wire gate slot
TIP_S_PREF = 40.0                 # preferred tip-screw position (s ~ 40 = y ~ 125, 23 mm from the tip)
SNAP_BUMP_P = 0.35                # in-plane snap engagement (v6: 0.5): goes on lighter; the screws do the holding
PLATE_CLR = 0.25                  # bracket plate edge <-> cover inner wall (v6: 0 = line-to-line, a press fit once printed)
RIB_WALL_CLR = 0.3                # lock-rib outer face <-> cover inner wall (v6 ribs stood 1.2-1.3 off the wall: no location)
TIP_RIB_X = (3.2, 4.8)            # 2 ribs either side of the wire gate (x from the axis), 1.6 wide
TIP_RIB_Y = (124.0, 146.0)
TIP_RIB_H = 4.0
# ============================================================================
OUT = V.HERE / "out_v14"
OUT.mkdir(exist_ok=True)
P10.NOTCH_CLR = NOTCH_CLR         # End.notch_plan / side_report read the module value
P6.BUMP_P = SNAP_BUMP_P           # P6.build -> inplane_snap reads the module value


# ---------------------------------------------------------------- local frames / tools
def lframe(p, n_in):
    """screw frame: origin p (point on the INNER face), w along n_in (into the unit), s along t, z up."""
    n_in = np.asarray(n_in, float) / np.linalg.norm(n_in)
    t = np.array([n_in[1], -n_in[0]])
    return np.asarray(p, float), n_in, t


def lpoly(fr, s0, s1, w0, w1):
    p, n, t = fr
    P = lambda s, w: p + t * s + n * w
    return Polygon([P(s0, w0), P(s1, w0), P(s1, w1), P(s0, w1)])


def wz_prism(fr, pts_wz, s0, s1):
    """polygon in (w, z) extruded along s0..s1."""
    p, n, t = fr
    poly = Polygon(pts_wz)
    if not poly.exterior.is_ccw:
        poly = Polygon(list(poly.exterior.coords)[::-1])
    m = trimesh.creation.extrude_polygon(poly, s1 - s0)
    M = np.eye(4)
    M[:3, 0] = [n[0], n[1], 0]; M[:3, 1] = [0, 0, 1]; M[:3, 2] = [t[0], t[1], 0]
    M[:3, 3] = [p[0] + t[0] * s0, p[1] + t[1] * s0, 0]
    m.apply_transform(M)
    if m.volume < 0:
        m.invert()
    return m


def axial_prism(fr, sec_uv, w0, w1, z=SCR_Z):
    """cross-section in (u = -s, v = z - SCR_Z) extruded along the screw axis (w) from w0 to w1."""
    p, n, t = fr
    poly = sec_uv if isinstance(sec_uv, Polygon) else Polygon(sec_uv)
    m = trimesh.creation.extrude_polygon(poly, w1 - w0)
    u = np.array([-t[0], -t[1], 0.0])       # u x z = n  (right-handed)
    M = np.eye(4)
    M[:3, 0] = u; M[:3, 1] = [0, 0, 1]; M[:3, 2] = [n[0], n[1], 0]
    M[:3, 3] = [p[0] + n[0] * w0, p[1] + n[1] * w0, z]
    m.apply_transform(M)
    if m.volume < 0:
        m.invert()
    return m


def teardrop(r, up=True, res=48):
    c = Point(0, 0).buffer(r, res)
    k = 1 if up else -1
    tip = Polygon([(-r / np.sqrt(2), k * r / np.sqrt(2)), (r / np.sqrt(2), k * r / np.sqrt(2)), (0, k * r * np.sqrt(2))])
    return c.union(tip).simplify(0.002)


def cone_along(fr, w_base, r_base, w_apex, z=SCR_Z, sections=64):
    p, n, t = fr
    c = trimesh.creation.cone(radius=r_base, height=w_apex - w_base, sections=sections)
    u = np.array([-t[0], -t[1], 0.0])
    M = np.eye(4)
    M[:3, 0] = u; M[:3, 1] = [0, 0, 1]; M[:3, 2] = [n[0], n[1], 0]
    M[:3, 3] = [p[0] + n[0] * w_base, p[1] + n[1] * w_base, z]
    c.apply_transform(M)
    return c


def screw_frames_round_end(in1):
    """round-end screw: on the axis at the round end, screwed in along +y."""
    ymin = in1.bounds[1]
    seg = in1.intersection(LineString([(AXIS_X, ymin - 5), (AXIS_X, ymin + 30)]))
    p = np.array([AXIS_X, seg.bounds[1]])
    return lframe(p, (0.0, 1.0))


def tip_frame(f, s):
    return lframe(np.asarray(f["p_in"]) + np.asarray(f["t"]) * s, f["n"])


def pad_plan(fr, in1):
    ring = in1.buffer(0.6, join_style="mitre").difference(in1.buffer(-PAD_T, join_style="mitre"))
    return ring.intersection(lpoly(fr, -PAD_W / 2, PAD_W / 2, -2.0, PAD_T + 2.0)).buffer(0)


def block_plan(fr, in1):
    g = in1.buffer(-(PAD_T + GAP), join_style="mitre").intersection(lpoly(fr, -BLK_W / 2, BLK_W / 2, -2.0, PAD_T + GAP + BLK_D))
    if g.geom_type != "Polygon":
        g = max(getattr(g, "geoms", [g]), key=lambda q: q.area)
    return g.simplify(0.005)


def pad_mesh(fr, in1):
    pl = pad_plan(fr, in1)
    m = prism(pl, PAD_Z[0] - 2.0, PAD_Z[1])
    # 45 deg underside: keep z >= PAD_Z[0] + w  (w from the inner face, inward +)
    hs = wz_prism(fr, [(-6.0, PAD_Z[0] - 6.0), (PAD_T + 6.0, PAD_Z[0] + PAD_T + 6.0), (PAD_T + 6.0, 60.0), (-6.0, 60.0)], -PAD_W, PAD_W)
    return I(m, hs)


def cover_screw_cuts(fr):
    """teardrop clearance hole (tip +z: the cover prints rim up) through wall + pad, 90 deg countersink at the outer face."""
    hole = axial_prism(fr, teardrop(CS_CLR_D / 2, up=True), -WALL_T - 1.0, PAD_T + 0.5)
    e = 1.0
    csk = cone_along(fr, -WALL_T - e, CS_CSK_D / 2 + e, -WALL_T - e + CS_CSK_D / 2 + e)
    return [hole, csk]


def block_mesh(fr, in1, z_in):
    return prism(block_plan(fr, in1), BLK_Z0, z_in + 0.3)


def pilot_cut(fr):
    w0 = PAD_T + GAP
    return axial_prism(fr, teardrop(PILOT_D / 2, up=False), w0 - 0.5, w0 + PILOT_DEPTH)


def _ring_pts(fr, w, r, n_=40, z=SCR_Z):
    p, n, t = fr
    a = np.linspace(0, 2 * np.pi, n_, endpoint=False)
    c = p[None, :] + n[None, :] * w + t[None, :] * (r * np.cos(a))[:, None]
    return np.c_[c, z + r * np.sin(a)]


def frustum(fr, w0, r0, w1, r1):
    return trimesh.convex.convex_hull(np.vstack([_ring_pts(fr, w0, r0), _ring_pts(fr, w1, r1)]))


def screw_model(fr):
    """the screw as installed (for checks/renders): head top 0.15 under flush, shank = major diameter, blunt tip."""
    w_top = -WALL_T + (CS_CSK_D - CS_HEAD_D) / 2
    w_tip = w_top + CS_L
    head = frustum(fr, w_top, CS_HEAD_D / 2 - 0.05, w_top + CS_HEAD_K, CS_D / 2)
    shank = frustum(fr, w_top + CS_HEAD_K - 0.3, CS_D / 2, w_tip - 0.8, CS_D / 2)
    tipc = frustum(fr, w_tip - 0.9, CS_D / 2, w_tip, 0.6)
    return U(head, shank, tipc), dict(head_top_w=w_top, tip_w=w_tip, engaged_mm=round(w_tip - (PAD_T + GAP), 2))


def driver_clear(fr, strips, out1, L=DRIVER_L):
    """free straight length outside the unit in front of the screw head (the type's channel strips are on the wall at the
    screw height: z 33..50 covers z 42)."""
    p, n, t = fr
    o = p - n * WALL_T
    best = L
    for st in strips:
        ray = LineString([o - n * 0.05, o - n * (L + 0.05)]).buffer(DRIVER_R, cap_style=2)
        hit = ray.intersection(st.difference(out1.buffer(0.05)))
        if hit.is_empty:
            continue
        pts = np.asarray([c for g in getattr(hit, "geoms", [hit]) for c in getattr(g, "exterior", g).coords])
        dmin = float(np.min((o - pts) @ n)) - 0.05
        best = min(best, max(0.0, dmin))
    return round(best, 2)


# ---------------------------------------------------------------- channel ends
def unit_centre(F):
    """M = midpoint between the middles of the two outer straight lines."""
    return 0.5 * (np.asarray(F["xneg"]["p_out"], float) + np.asarray(F["xpos"]["p_out"], float))


def end_data(F, tn):
    """v14: ONE channel line through M (unit_centre) with direction d = (cos tau, sin tau); each side's channel end/notch is
    centred where that line crosses the side's outer straight line (P10.End intersects (q, din) with the outer line)."""
    tau = TYPES[tn]
    d, nrm = P10.dirs(tau)
    h = CH_W / 2
    q = unit_centre(F)
    res = {}
    for k, f in F.items():
        e = P10.End(f, q, d, nrm)
        a_c = e.a_in(0.0)
        a_edges = sorted([e.a_in(h), e.a_in(-h)])
        a_end = max(a_c + CH_IN, a_edges[1] + CORNER_MIN)
        res[k] = dict(E=e, a_end=a_end, a_in_c=a_c, a_edges=a_edges, extended=bool(a_end > a_c + CH_IN + 1e-6))
    return res, q, d


def line_offset(F, tn):
    """perpendicular offset between the left and right channel centre lines (0 = collinear; v13 had the side middles)."""
    ends, q, d = end_data(F, tn)
    nrm = np.array([-d[1], d[0]])
    return float(np.dot(ends["xpos"]["E"].c0 - ends["xneg"]["E"].c0, nrm))


def inner_straight(in1):
    """the two inner straight segments (same picking rule as side_frames)."""
    c = np.asarray(in1.simplify(0.05).exterior.coords)
    segs = sorted([(np.linalg.norm(c[i + 1] - c[i]), c[i], c[i + 1]) for i in range(len(c) - 1)], key=lambda s: -s[0])[:2]
    res = {}
    for L_, a, b in segs:
        if a[1] > b[1]:
            a, b = b, a
        res["xneg" if (a[0] + b[0]) / 2 < AXIS_X else "xpos"] = (a, b)
    return res


def notch_shift_report(F, tn, in1):
    """per side: how far the notch centre moved from the side middle (along the outer line, + toward the tip), and the margins
    of the opening (incl. the 0.5 play, on both the outer and inner face lines) to the ends of the straight lines."""
    ends, q, d = end_data(F, tn)
    IS = inner_straight(in1)
    out = {}
    for k, r in ends.items():
        e, f = r["E"], F[k]
        s_c = float(np.dot(e.c0 - np.asarray(f["p_out"]), f["t"]))
        a, b = (np.asarray(x, float) for x in f["outer_seg"])
        so = sorted([float(np.dot(a - f["p_out"], f["t"])), float(np.dot(b - f["p_out"], f["t"]))])
        ai, bi = IS[k]
        si = sorted([float(np.dot(ai - f["p_out"], f["t"])), float(np.dot(bi - f["p_out"], f["t"]))])
        out[f["front_name"]] = dict(
            notch_centre_moved_from_side_middle_mm=round(s_c, 2),
            direction=("toward the tip" if s_c > 0.005 else "toward the round end" if s_c < -0.005 else "none"),
            opening_s=[round(e.s0, 2), round(e.s1, 2)],
            outer_straight_s=[round(so[0], 2), round(so[1], 2)], inner_straight_s=[round(si[0], 2), round(si[1], 2)],
            margin_to_straight_end_outer_mm=round(min(e.s0 - so[0], so[1] - e.s1), 2),
            margin_to_straight_end_inner_mm=round(min(e.s0 - si[0], si[1] - e.s1), 2))
    return out


def channel_end_plan(r, a_out=-40.0, grow=0.0):
    e = r["E"]
    return e.poly(a_out, r["a_end"] + grow, -CH_W / 2 - grow, CH_W / 2 + grow)


def relief_plan(r):
    e = r["E"]
    hw = CH_W / 2 + NOTCH_CLR + REL_SIDE
    return e.poly(-40.0, r["a_end"] + REL_END, -hw, hw)


def channel_end_mesh(r, a_out=-40.0, grow=0.0, bore=False):
    if bore:
        e = r["E"]
        return prism(e.poly(a_out, r["a_end"], -CH_W / 2 + CH_WALL, CH_W / 2 - CH_WALL), RIM_Z - CH_H + CH_WALL, RIM_Z - CH_WALL)
    return prism(channel_end_plan(r, a_out, grow), RIM_Z - CH_H - grow, RIM_Z)


def gate_plan():
    gw, gt = V.LEAD_W + 2 * V.GATE_CLR, V.LEAD_T + 2 * V.GATE_CLR
    return LineString([(AXIS_X - (gw - gt) / 2, V.GATE_Y), (AXIS_X + (gw - gt) / 2, V.GATE_Y)]).buffer(gt / 2 + V.GATE_CHAMFER, 32)


# ---------------------------------------------------------------- build
def build():
    parts, ph, M, brf6, log6, (out0, in0, out1, in1) = P6.build()
    Minv = np.linalg.inv(M)

    def tf(m):
        m = m.copy(); m.apply_transform(Minv); return m
    F = side_frames(out1, in1)
    log = dict(v6=dict(snap_y=log6["snap_y"], snap=log6["snap"]))
    log["params"] = dict(CH=[CH_W, CH_H, CH_WALL], NOTCH_CLR=NOTCH_CLR, NOTCH_D=NOTCH_D, CH_IN=CH_IN, CORNER_MIN=CORNER_MIN,
                         RELIEF_square_to_channel=CH_W + 2 * (NOTCH_CLR + REL_SIDE), REL_END=REL_END, TYPES=TYPES,
                         notch_centre="v14: one straight channel line through M = midpoint of the two outer side middles, at the type angle; notches where it crosses the sides",
                         COUNTS=COUNTS, LABEL=LABEL, SNAP_BUMP_P=SNAP_BUMP_P,
                         closure=dict(screw=CS_NAME, clearance=CS_CLR_D, csk=CS_CSK_D, pilot=PILOT_D, pilot_depth=PILOT_DEPTH, z=SCR_Z,
                                      pad=[PAD_T, PAD_W, list(PAD_Z)], gap=GAP, block=[BLK_W, BLK_D, BLK_Z0]),
                         sign="+tau = seen from the front with the channel horizontal, unit turned counter-clockwise by tau")
    cover6 = parts["cover"]
    brc6 = parts["bracket"]
    floor_free = P12.free_region(cover6, V.FLOOR_T + 0.3, in1.buffer(-1.0))
    sec = brc6.section(plane_origin=[0, 0, 40.0], plane_normal=[0, 0, 1])
    v6ribs = [Polygon(e[:, :2]) for e in sec.discrete]
    v6ribs = [r if r.exterior.is_ccw else Polygon(list(r.exterior.coords)[::-1]) for r in v6ribs]
    log["v6_lock_rib_gap_to_cover_wall_mm"] = [round(float(in1.exterior.distance(r)), 3) for r in v6ribs]
    zr0 = float(brc6.bounds[0][2])
    z_in = RIM_Z - V.BRACKET_T
    fr_round = screw_frames_round_end(in1)
    gate = gate_plan()
    covers, brackets, types, chans = {}, {}, {}, {}
    for tn, tau in TYPES.items():
        ends, q, d = end_data(F, tn)
        rec = {}
        # ---------------------------------------------- relief + channel
        rel = unary_union([relief_plan(r) for r in ends.values()]).intersection(out1.buffer(5.0))
        notch_plans = [r["E"].notch_plan() for r in ends.values()]
        for k, r in ends.items():
            e = r["E"]
            sr = e.side_report()
            for x in ("short_edge", "insertion_short_edge_mm", "insertion_long_edge_mm", "rule_17tan_plus8_mm"):
                sr.pop(x, None)
            sr.update(front_view=e.f["front_name"], insertion_centreline_past_inner_face_mm=round(r["a_end"] - r["a_in_c"], 2),
                      corner_insertion_past_inner_face_mm=[round(r["a_end"] - r["a_edges"][1], 2), round(r["a_end"] - r["a_edges"][0], 2)],
                      corner_insertion_past_outer_face_mm=sorted([round(r["a_end"] - e.a_out(CH_W / 2), 2), round(r["a_end"] - e.a_out(-CH_W / 2), 2)]),
                      lengthened_for_short_corner=r["extended"],
                      relief_depth_past_inner_face_on_centreline_mm=round(r["a_end"] + REL_END - r["a_in_c"], 2))
            rec[e.f["front_name"]] = sr
        # ---------------------------------------------- wall screw 2: y 95 unless the relief comes too close
        def scr_ok(y):
            return Point(AXIS_X, y).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel) >= SCREW_RELIEF_MIN
        if scr_ok(SCREW2_Y_PREF):
            y2 = SCREW2_Y_PREF
        else:
            cand = [y for y in np.arange(40.0, 140.0, 0.25) if abs(y - V.WALL_SCREW_Y[0]) >= SCREW1_MIN_DY and abs(y - V.GATE_Y) >= 8.0
                    and scr_ok(y) and in1.buffer(-2.0).contains(Point(AXIS_X, y).buffer(V.WALL_SCREW_CSK_D / 2))]
            y2 = float(min(cand, key=lambda y: abs(y - SCREW2_Y_PREF)))
        scr2 = Point(AXIS_X, y2)
        wall_scr = dict(y1=V.WALL_SCREW_Y[0], y2=y2, moved=bool(y2 != SCREW2_Y_PREF),
                        csk_rim_to_relief_mm=[round(Point(AXIS_X, yy).buffer(V.WALL_SCREW_CSK_D / 2).distance(rel), 2) for yy in (V.WALL_SCREW_Y[0], y2)])
        # ---------------------------------------------- closure screws: round end fixed, tip screw chosen per type
        strips = [P12.strip(q, d, np.array([-d[1], d[0]]), CH_W / 2, L=900.0)]      # v14: ONE straight channel through M
        cands = []
        for side, f in F.items():
            for s in np.arange(TIP_S_RANGE[0], TIP_S_RANGE[1] + 1e-6, 0.5):
                fr = tip_frame(f, s)
                if s + PAD_W / 2 > f["outer_len"] / 2 - 1.0:
                    continue
                bp = block_plan(fr, in1)
                if bp.area < 0.9 * BLK_W * BLK_D:
                    continue
                if bp.buffer(1.5).intersects(rel) or pad_plan(fr, in1).buffer(1.0).intersects(unary_union(notch_plans)):
                    continue
                if bp.distance(gate) < GATE_MIN or bp.distance(scr2.buffer(SCREW_ACCESS_R)) < 0.5:
                    continue
                dc = driver_clear(fr, strips, out1)
                cands.append((dc >= DRIVER_L, -abs(s - TIP_S_PREF) if dc >= DRIVER_L else dc, side, float(s), dc))
        assert cands, tn
        cands.sort(key=lambda c: (c[0], c[1], c[2] == "xneg"), reverse=True)
        _, _, tside, ts, tdc = cands[0]
        fr_tip = tip_frame(F[tside], ts)
        frs = dict(round_end=fr_round, tip=fr_tip)
        clos = {}
        for nm, fr in frs.items():
            clos[nm] = dict(p_inner=np.round(fr[0], 3).tolist(), axis_in=np.round(fr[1], 4).tolist(),
                            head_centre_outer=np.round(fr[0] - fr[1] * WALL_T, 2).tolist(), z=SCR_Z,
                            driver_free_length_mm=driver_clear(fr, strips, out1),
                            block_to_relief_mm=round(block_plan(fr, in1).distance(rel), 2),
                            pad_to_notch_mm=round(pad_plan(fr, in1).distance(unary_union(notch_plans)), 2))
        clos["tip"].update(side=F[tside]["front_name"], s_from_side_middle=ts,
                           block_to_gate_mm=round(block_plan(fr_tip, in1).distance(gate), 2))
        # ---------------------------------------------- cover
        cov = U(cover6, pad_mesh(fr_round, in1), pad_mesh(fr_tip, in1))
        cuts = [prism(pl, RIM_Z - NOTCH_D, RIM_Z + 1) for pl in notch_plans]
        cuts += cover_screw_cuts(fr_round) + cover_screw_cuts(fr_tip)
        cov = D(cov, *cuts)
        cands_l = [(AXIS_X, y) for y in np.arange(125.0, 100.0, -0.5)]
        lg, lc = P12.place_label(LABEL[tn], P12.LBL_H_COVER, floor_free, cands_l)
        cov = U(cov, *P12.label_prisms(lg, V.FLOOR_T - P12.LBL_SINK, V.FLOOR_T + P12.LBL_PROUD))
        covers[tn] = cov
        # ---------------------------------------------- bracket
        blocks = {nm: block_plan(fr, in1) for nm, fr in frs.items()}
        tip_block_keep = blocks["tip"].buffer(1.0)
        rem, add, rib_log = [], [], {}
        for r in v6ribs:
            side = "xneg" if r.centroid.x < AXIS_X else "xpos"
            f = F[side]
            T = np.c_[f["t"], -f["n"]]
            loc = Polygon((np.asarray(r.exterior.coords) - f["p_in"]) @ T)
            loc = affinity.translate(loc, 0, -RIB_WALL_CLR - loc.bounds[3])     # out to RIB_WALL_CLR from the wall
            g = relief_plan(ends[side]).intersection(out1.buffer(5.0))           # THIS side's relief only
            rl = Polygon((np.asarray(g.exterior.coords) - f["p_in"]) @ T).intersection(sbox(-200, -30, 200, 2))
            s0, s1 = loc.bounds[0], loc.bounds[2]
            pieces = {}
            if rl.is_empty:
                rs0 = rs1 = 0.5 * (s0 + s1)
            else:
                rs0, rs1 = rl.bounds[0], rl.bounds[2]
            for name, win, sgn in (("round_end", (s0, s0 + RIB_PIECE_L), -1), ("tip", (s1 - RIB_PIECE_L, s1), 1)):
                pc = loc.intersection(sbox(win[0], -50, win[1], 50)).minimum_rotated_rectangle

                def ok_at(sh):
                    qq = affinity.translate(pc, sgn * sh, 0)
                    side_ok = qq.bounds[2] <= rs0 if sgn < 0 else qq.bounds[0] >= rs1
                    return (rl.is_empty or qq.distance(rl) >= RIB_GAP) and side_ok
                if ok_at(0.0):
                    sh = 0.0
                else:
                    lo_, hi_ = 0.0, 80.0
                    for _ in range(60):
                        mid = (lo_ + hi_) / 2
                        if ok_at(mid):
                            hi_ = mid
                        else:
                            lo_ = mid
                    sh = hi_
                pc2 = affinity.translate(pc, sgn * sh, 0)
                pcc = P9.to_cover_poly(f, pc2)
                piece = dict(s=np.round([pc2.bounds[0], pc2.bounds[2]], 2).tolist(), y_cover=np.round([pcc.bounds[1], pcc.bounds[3]], 2).tolist(),
                             gap_to_relief_mm=(round(pc2.distance(rl), 2) if not rl.is_empty else None), length=round(pc2.bounds[2] - pc2.bounds[0], 2),
                             end_to_straight_end_mm=round(f["outer_len"] / 2 - max(abs(pc2.bounds[0]), abs(pc2.bounds[2])), 2))
                if pcc.intersects(tip_block_keep) or pcc.distance(blocks["round_end"]) < 1.0:
                    piece["replaced_by_screw_block"] = True
                else:
                    add.append(trimesh.convex.convex_hull(prism(pcc, zr0, z_in + 0.3).vertices))
                pieces[name] = piece
            rem.append(prism(r.buffer(0.3, join_style="mitre"), zr0 - 1, z_in))
            rib_log[f["front_name"]] = dict(v6_rib_s=np.round([s0, s1], 2).tolist(), relief_s=np.round([rs0, rs1], 2).tolist(), pieces=pieces)
        stiff = [prism(p, z_in - h, z_in + 0.3) for p, h in P9.stiffener_polys()]
        # tip-end ribs either side of the wire gate (v7 had more plate there: the 0.25 edge clearance took it back)
        for sx in (-1, 1):
            tr = sbox(AXIS_X + sx * TIP_RIB_X[0], TIP_RIB_Y[0], AXIS_X + sx * TIP_RIB_X[1], TIP_RIB_Y[1]).intersection(in1.buffer(-1.0, join_style="mitre"))
            if tr.area > 5.0:
                stiff.append(prism(tr.minimum_rotated_rectangle if tr.geom_type != "Polygon" else tr, z_in - TIP_RIB_H, z_in + 0.3))
        web = sbox(AXIS_X - WEB_HALF_W, WEB_Y[0], AXIS_X + WEB_HALF_W, WEB_Y[1]).intersection(in1.buffer(-1.0))
        web = web.difference(rel.buffer(0.5)).difference(scr2.buffer(SCREW_ACCESS_R))
        web = web.buffer(-0.05, join_style="mitre").buffer(0.05, join_style="mitre").simplify(0.01)
        stiff += [m for m in (prism(g, z_in - WEB_H, z_in + 0.3) for g in getattr(web, "geoms", [web]) if g.area > 5.0) if m.is_volume]
        blk = [block_mesh(fr, in1, z_in) for fr in frs.values()]
        bad = [(i, np.round(m.bounds, 1).tolist()) for i, m in enumerate(add + stiff + blk) if not m.is_volume]
        assert not bad, (tn, bad)
        # everything below the plate keeps GAP off the cover pads (insertion path), the wall screws keep their access columns
        pads_keep = [prism(pad_plan(fr, in1).buffer(GAP, join_style="mitre"), zr0 - 5, z_in - 0.001) for fr in frs.values()]
        # plate edge PLATE_CLR off the cover wall everywhere except the two snap bumps (they keep their v6 position)
        sy = log6["snap_y"]
        ring = in1.buffer(3.0, join_style="mitre").difference(in1.buffer(-PLATE_CLR, join_style="mitre"))
        ring = ring.difference(sbox(-200, sy - P6.BUMP_W / 2 - 0.6, 200, sy + P6.BUMP_W / 2 + 0.6))
        pads_keep += [prism(g, zr0 - 1, RIM_Z + 1) for g in getattr(ring, "geoms", [ring]) if g.area > 0.01]
        acc = []
        for yy in (V.WALL_SCREW_Y[0], y2):
            acc.append(prism(Point(AXIS_X, yy).buffer(SCREW_ACCESS_R, 64), zr0 - 8, z_in - 0.6))
        scr_cuts = []
        if y2 != SCREW2_Y_PREF:
            cone = trimesh.creation.cone(radius=V.WALL_SCREW_CSK_D / 2 + 1.0, height=V.WALL_SCREW_CSK_D / 2 + 1.0, sections=64)
            cone.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
            cone.apply_translation([AXIS_X, y2, z_in - 1.0])
            scr_cuts = [V.b2t(V.zcyl(AXIS_X, y2, V.WALL_SCREW_D, z_in - 1, RIM_Z + 1)), cone]
        fill95 = [prism(Point(AXIS_X, V.WALL_SCREW_Y[1]).buffer(V.WALL_SCREW_CSK_D / 2 + 1.5), z_in, RIM_Z)] if y2 != SCREW2_Y_PREF else []
        relief = [prism(g, zr0 - 2, RIM_Z + 1) for g in getattr(rel, "geoms", [rel])]
        pil = [pilot_cut(fr) for fr in frs.values()]
        brf = D(brf6, *[tf(m) for m in rem])
        brf = U(brf, *[tf(m) for m in add + stiff + blk + fill95])
        brf = D(brf, *[tf(m) for m in relief + scr_cuts + pads_keep + acc + pil])
        brc_tmp = brf.copy(); brc_tmp.apply_transform(M)
        bfree = P12.free_region(brc_tmp, z_in - 0.3, in1.buffer(-1.5),
                                keep_out=[rel.buffer(1.0), scr2.buffer(SCREW_ACCESS_R + 1.0), Point(AXIS_X, V.WALL_SCREW_Y[0]).buffer(SCREW_ACCESS_R + 1.0),
                                          *[b.buffer(1.0) for b in blocks.values()]])
        cands_b = [(AXIS_X + dx, y) for y in list(np.arange(30.0, 80.0, 1.0)) + list(np.arange(140.0, 95.0, -1.0)) for dx in np.arange(-24.0, 24.1, 2.0)]
        cands_b.sort(key=lambda c: abs(c[0] - AXIS_X) * 0.5 + abs(c[1] - 45.0) * 0.1)
        bg, bc = P12.place_label(LABEL[tn], P12.LBL_H_BRACKET, bfree, cands_b, mirror_x=True)
        brf = U(brf, *[tf(m) for m in P12.label_prisms(bg, z_in - P12.LBL_PROUD, z_in + P12.LBL_SINK)])
        bb = brf.split(only_watertight=False)
        dropped = [round(float(b.volume), 2) for b in bb if b.volume < 50.0]
        brf = trimesh.util.concatenate([b for b in bb if b.volume >= 50.0])
        brc = brf.copy(); brc.apply_transform(M)
        brackets[tn] = (brf, brc)
        chans[tn] = dict(q=q.tolist(), d=d.tolist(), y2=y2, ends={k: dict(c0=r["E"].c0.tolist(), din=r["E"].din.tolist(), e=r["E"].e.tolist(),
                                                                               a_end=r["a_end"], front=r["E"].f["front_name"]) for k, r in ends.items()},
                         screws={nm: dict(p=fr[0].tolist(), n=fr[1].tolist()) for nm, fr in frs.items()})
        types[tn] = dict(tau=tau, label=LABEL[tn], units=COUNTS[tn], d=np.round(d, 5).tolist(),
                         notch_centres="where ONE straight line through M (midpoint of the two side middles) at the type angle crosses each outer straight line",
                         unit_centre_M=np.round(q, 3).tolist(),
                         left_right_channel_line_offset_mm=round(line_offset(F, tn), 4),
                         notch_shift=notch_shift_report(F, tn, in1),
                         mode="v7 logic: channel ends inside the unit (no pass-through)",
                         channel_end_gap_mm=round(float(channel_end_plan(ends["xneg"]).distance(channel_end_plan(ends["xpos"]))), 2),
                         notch_margin_to_straight_end_mm=round(min(r["E"].f["outer_len"] / 2 - max(abs(r["E"].s0), abs(r["E"].s1)) for r in ends.values()), 2),
                         wall_screws=wall_scr, closure=clos, tip_candidates_checked=len(cands),
                         cover_label_centre=list(map(float, lc)), bracket_label_centre=list(map(float, bc)),
                         bracket_islands_dropped_mm3=dropped, ribs_split=rib_log, sides=rec)
        print(tn, "built", "tip screw", F[tside]["front_name"], ts, "driver", tdc, flush=True)
    log["types"] = types
    parts = dict(parts)
    return parts, ph, M, covers, brackets, chans, F, log, (out0, in0, out1, in1)


def export(parts, ph, covers, brackets, chans, F, log, in1):
    asm = OUT / "asm"; asm.mkdir(exist_ok=True)
    for n, m in {**parts, **ph}.items():
        if n in ("cover", "bracket"):
            continue
        save(m, asm / f"{n}.stl")
    for tn in TYPES:
        save(covers[tn], asm / f"cover_{tn}.stl")
        save(covers[tn], OUT / f"cover_{tn}.stl")
        brf, brc = brackets[tn]
        save(brc, asm / f"bracket_{tn}.stl")
        save(brf, OUT / f"pinruswall_{tn}.stl")
        ends, _, _ = end_data(F, tn)
        for k, r in ends.items():
            save(channel_end_mesh(r, a_out=-40.0), asm / f"channel_{tn}_{r['E'].f['front_name']}.stl")
        for nm, s in chans[tn]["screws"].items():
            m, _ = screw_model(lframe(s["p"], s["n"]))
            save(m, asm / f"screw_{tn}_{nm}.stl")
    import shutil
    shutil.copyfile(REF / "pinruso.stl", OUT / "pinruso.stl")
    s = parts["strap"].copy()
    s.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    s.apply_translation(-s.bounds[0])
    save(s, OUT / "motor_strap_v14.stl")
    (OUT / "chans.json").write_text(json.dumps(chans, indent=1, default=float))
    (OUT / "build_log.json").write_text(json.dumps(log, indent=1, default=float))


if __name__ == "__main__":
    import time
    t = time.time()
    parts, ph, M, covers, brackets, chans, F, log, (o0, i0, o1, in1) = build()
    export(parts, ph, covers, brackets, chans, F, log, in1)
    for tn in TYPES:
        for n, m in ((f"cover_{tn}", covers[tn]), (f"bracket_{tn}", brackets[tn][1])):
            print(f"{n:12s} wt={m.is_watertight} bodies={len(m.split(only_watertight=False))} vol={m.volume:.0f} bounds={np.round(m.bounds, 2).tolist()}")
    print(json.dumps({tn: {k: v for k, v in ty.items() if k not in ("ribs_split",)} for tn, ty in log["types"].items()}, indent=1, default=float))
    print(f"done {time.time() - t:.1f}s")
