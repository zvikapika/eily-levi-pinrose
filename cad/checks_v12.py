"""Checks for Pinrose v12 (7 unit sets: cover + own bracket per type, exact U-notches, continuous straight 17x17 channel through
the unit, bracket tunnel). Writes out_v12/checks.json; ALL_OK must be true."""
import json, sys, time
import numpy as np, trimesh
from pathlib import Path
from trimesh.proximity import ProximityQuery
from shapely.geometry import Polygon, Point, LineString, box as sbox
from shapely.ops import unary_union
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7
import pinrose_v9 as P9
import pinrose_v10 as P10
import pinrose_v12 as P12

T0 = time.time()
OUT = P12.OUT; A = OUT / "asm"; A6 = P6.OUT / "asm"; A9 = P9.OUT / "asm"
ld = lambda p: trimesh.load(p)
L = {n: ld(A / f"{n}.stl") for n in ["strap", "strap2", "ring", "motor", "flange", "shaft", "coupler_sweep", "crank_sweep"]}
C = {tn: ld(A / f"cover_{tn}.stl") for tn in P12.TYPES}
B = {tn: ld(A / f"bracket_{tn}.stl") for tn in P12.TYPES}
CHM = {tn: ld(A / f"channel_{tn}.stl") for tn in P12.TYPES}
L6 = {n: ld(A6 / f"{n}.stl") for n in ["cover", "bracket"]}
L9 = {n: ld(A9 / f"{n}.stl") for n in ["cover", "bracket"]}
BL = json.loads((OUT / "build_log.json").read_text())
CJ = json.loads((OUT / "chans.json").read_text())
for c in CJ.values():
    for k in ("q", "d", "nrm"):
        c[k] = np.asarray(c[k])
R = {}; ok = True; fails = []
cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
FK = P7.side_frames(out1, in1)
motor = trimesh.boolean.union([L["motor"], L["flange"], L["shaft"]], engine="manifold")
OTH = dict(strap=L["strap"], strap2=L["strap2"], ring=L["ring"], motor=motor, coupler_sweep=L["coupler_sweep"], crank_sweep=L["crank_sweep"])


def need(cond, what):
    global ok
    if not cond:
        fails.append(what)
    ok &= bool(cond)


def ivol(a, b):
    r = trimesh.boolean.intersection([a, b], engine="manifold")
    if r.is_empty or len(r.faces) == 0:
        return 0.0
    return float(r.volume)


def symd(a, b):
    return float(trimesh.boolean.difference([a, b], engine="manifold").volume + trimesh.boolean.difference([b, a], engine="manifold").volume)


def mind(src, dst, n=20000):
    pts, _ = trimesh.sample.sample_surface_even(src, n, seed=1)
    d = ProximityQuery(dst).on_surface(pts)[1]
    return round(float(d.min()), 3)


def hits(mesh, o, dvec):
    loc, _, _ = mesh.ray.intersects_location([o], [dvec])
    return sorted(np.round((np.asarray(loc).reshape(-1, 3) - o) @ np.asarray(dvec), 3).tolist())


def box(x0, y0, z0, x1, y1, z1):
    b = trimesh.creation.box(extents=[x1 - x0, y1 - y0, z1 - z0]); b.apply_translation([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2]); return b


# 1. printable STLs
R["stl"] = {}
for f in [f"cover_{t}.stl" for t in P12.TYPES] + [f"pinruswall_{t}.stl" for t in P12.TYPES] + ["motor_strap_v12.stl", "pinruso.stl"]:
    m = ld(OUT / f)
    nb = len(m.split(only_watertight=False))
    nm = int((np.bincount(m.edges_unique_inverse, minlength=len(m.edges_unique)) > 2).sum())
    binary = (OUT / f).read_bytes()[:5] != b"solid"
    R["stl"][f] = dict(watertight=bool(m.is_watertight), bodies=nb, non_manifold_edges=nm, binary=binary,
                       volume=round(float(m.volume), 1), size=np.round(m.extents, 2).tolist(), MB=round((OUT / f).stat().st_size / 1e6, 2),
                       fits_UM2plus_223x223x205=bool(sorted(m.extents)[-1] < 205))
    need(m.is_watertight and nb == 1 and nm == 0 and binary, f"stl {f}")
print("stl", f"{time.time() - T0:.0f}s", flush=True)

# 2. interference, assembled, per type (cover + ITS bracket)
ref_cb = ivol(L6["cover"], L6["bracket"])
R["interference"] = dict(coverxbracket_v6_ref_snap_contact_mm3=round(ref_cb, 3))
for tn in P12.TYPES:
    cv, bk = C[tn], B[tn]
    e = dict(cover_x_own_bracket=round(ivol(cv, bk), 3))
    need(abs(e["cover_x_own_bracket"] - ref_cb) < 0.05, f"{tn} cover x bracket contact = v6 (snap only)")
    for n, m in OTH.items():
        e[f"cover_x_{n}"] = round(ivol(cv, m), 3); need(e[f"cover_x_{n}"] < 0.01, f"{tn} cover x {n}")
        e[f"bracket_x_{n}"] = round(ivol(bk, m), 3); need(e[f"bracket_x_{n}"] < 0.01, f"{tn} bracket x {n}")
    e["gap_bracket_to_straps_mm"] = min(mind(bk, L["strap"]), mind(bk, L["strap2"]))
    e["gap_bracket_to_motor_mm"] = mind(bk, motor)
    e["gap_bracket_to_coupler_crank_sweeps_mm"] = min(mind(bk, L["coupler_sweep"]), mind(bk, L["crank_sweep"]))
    need(e["gap_bracket_to_straps_mm"] >= 0.9 and e["gap_bracket_to_motor_mm"] >= 2.0, f"{tn} tunnel clear of straps/motor")
    # each bracket fits ONLY its own cover? (info: other covers' notches differ; the bracket itself never touches the cover walls)
    R["interference"][tn] = e
print("interference", f"{time.time() - T0:.0f}s", flush=True)

# 3. the continuous channel per type
CHK = {}
for tn in P12.TYPES:
    c = CJ[tn]; cv, bk, ch = C[tn], B[tn], CHM[tn]
    tau = P12.TYPES[tn]
    E, _, _ = P10.ends_for(FK, tau, P12.OFFSETS[tn])
    e = dict(mode=BL["types"][tn]["mode"], channel_length_modelled_mm=320.0)
    e["channel_x_cover_mm3"] = round(ivol(ch, cv), 4)
    e["channel_x_bracket_mm3"] = round(ivol(ch, bk), 4)
    for n, m in OTH.items():
        e[f"channel_x_{n}_mm3"] = round(ivol(ch, m), 4)
    g = P12.channel_mesh(c, grow=0.25)
    e["channel_grown0p25_x_cover_mm3"] = round(ivol(g, cv), 4)
    e["channel_grown0p25_x_bracket_mm3"] = round(ivol(g, bk), 4)
    e["gap_to_cover_mm"] = mind(ch, cv); e["gap_to_bracket_mm"] = mind(ch, bk)
    e["gap_to_motor_mm"] = mind(ch, motor)
    e["gap_to_straps_mm"] = min(mind(ch, L["strap"]), mind(ch, L["strap2"]))
    e["gap_to_coupler_crank_sweeps_mm"] = min(mind(ch, L["coupler_sweep"]), mind(ch, L["crank_sweep"]))
    hole1 = Point(P.AXIS_X, P.WALL_SCREW_Y[0]); hole2 = Point(P.AXIS_X, c["y2"])
    cpl = P12.strip(c["q"], c["d"], c["nrm"], P12.CH_W / 2, L=320.0)
    e["channel_to_screw_csk_rims_mm"] = [round(hole1.buffer(P.WALL_SCREW_CSK_D / 2).distance(cpl), 2), round(hole2.buffer(P.WALL_SCREW_CSK_D / 2).distance(cpl), 2)]
    # it is ONE straight line through the unit: both ends of the modelled piece are outside the outline, the piece crosses both sides
    ln = LineString([c["q"] - c["d"] * 160, c["q"] + c["d"] * 160])
    e["line_crosses_outer_outline_times"] = len(getattr(ln.intersection(out1.exterior), "geoms", [None]))
    need(all(e[k] == 0 for k in e if k.startswith("channel_x_")), f"{tn} channel x parts")
    need(e["channel_grown0p25_x_cover_mm3"] < 0.001 and e["channel_grown0p25_x_bracket_mm3"] < 0.001, f"{tn} channel clearances")
    need(e["gap_to_cover_mm"] >= 0.28 and e["gap_to_bracket_mm"] >= 0.45, f"{tn} channel gaps")
    need(e["line_crosses_outer_outline_times"] == 2, f"{tn} line through both sides")
    # notches: faces parallel to the channel, half width 8.8 at both wall faces, z 40 and 48; bottom at z 32.5
    sides = {}
    for en in E.values():
        rays = []
        hn = P10.CH_W / 2 + P10.NOTCH_CLR
        for sg in (1, -1):
            ao, ai = en.a_out(sg * hn), en.a_in(sg * hn)
            for a in (ao + 0.05 * (ai - ao), (ao + ai) / 2, ai - 0.05 * (ai - ao)):
                for zz in (40.0, 48.0):
                    o = np.r_[en.P(a, 0.0), zz]
                    hh = [h for h in hits(cv, o, np.r_[en.e * sg, 0.0]) if h > 0]
                    rays.append(round(hh[0], 3) if hh else None)
        o = np.r_[en.P(P10.cross(en.c0, en.din, en.f["p_in"], en.f["t"]) - 0.8, 0.0), 49.0]
        nb = round(49.0 - [h for h in hits(cv, o, [0, 0, -1]) if h > 0][0], 3)
        r = dict(BL["types"][tn]["sides"][en.f["front_name"]])
        r.update(notch_half_width_rays_mm=rays, notch_bottom_z=nb)
        sides[en.f["front_name"]] = r
        need(all(x is not None and abs(x - hn) < 0.02 for x in rays), f"{tn} {en.f['front_name']} notch faces")
        need(abs(nb - (P.RIM_Z - P10.NOTCH_D)) < 0.02, f"{tn} {en.f['front_name']} notch depth")
    e["notches"] = sides
    # bracket relief / tunnel: vertical rays along the channel axis inside the unit -> first bracket hit = roof underside z 32.5
    a0, a1 = c["a_in"]
    zs, side_w = [], []
    for a in np.linspace(a0 + 2.0, a1 - 2.0, 11):
        if abs(a - c["win_a"]) < P12.WIN_L / 2 + 0.5:
            continue
        p = c["q"] + c["d"] * a
        hz = [h for h in hits(bk, np.r_[p, 49.9], [0, 0, -1]) if h > 0]
        zs.append(round(49.9 - hz[0], 3) if hz else None)
        for sg in (1, -1):
            hs = [h for h in hits(bk, np.r_[p, 40.0], np.r_[c["nrm"] * sg, 0.0]) if h > 0]
            side_w.append(round(hs[0], 3) if hs else None)
    e["relief_depth_rays_first_hit_z"] = zs
    e["relief_half_width_rays_mm(None = beyond the tunnel end, near the cover wall)"] = side_w
    need(all(z is not None and abs(z - P12.Z_ROOF1) < 0.02 for z in zs), f"{tn} relief 17.5 deep (roof)")
    need(all(w is None or abs(w - (P12.CH_W / 2 + P12.REL_CLR)) < 0.02 for w in side_w) and sum(w is not None for w in side_w) >= len(side_w) * 0.6,
         f"{tn} relief width 18")
    pw = c["q"] + c["d"] * c["win_a"]
    e["lead_window_centre"] = np.round(pw, 2).tolist()
    e["lead_window_vertical_ray_hits_bracket"] = hits(bk, np.r_[pw, 20.0], [0, 0, 1])
    need(len(e["lead_window_vertical_ray_hits_bracket"]) == 0, f"{tn} lead window open")
    e["motor_cap_to_window_mm"] = round(float(np.linalg.norm(np.r_[pw - np.asarray(P12.MOTOR_CAP), 31.0 - P.MOTOR_AXIS_Z])), 1)
    bore = P12.channel_mesh(c, bore=True)
    e["channel_bore_free_x_all_mm3"] = round(sum(ivol(bore, m) for m in [cv, bk, *OTH.values()]), 4)
    need(e["channel_bore_free_x_all_mm3"] == 0, f"{tn} bore")
    CHK[tn] = e
    print("channel", tn, f"{time.time() - T0:.0f}s", flush=True)
R["channel"] = CHK

# 4. unchanged vs v6 away from the notches / labels
O4 = {}
pts, _ = trimesh.sample.sample_surface_even(L6["cover"], 80000, seed=1)
near = np.array([out1.exterior.distance(Point(p[:2])) < 0.05 for p in pts])
po = pts[near]
for tn, cv in C.items():
    E, _, _ = P10.ends_for(FK, P12.TYPES[tn], P12.OFFSETS[tn])
    nz = unary_union([e.notch_plan() for e in E.values()]).buffer(0.5)
    away = np.array([not (nz.contains(Point(p[:2])) and p[2] > P.RIM_Z - P10.NOTCH_D - 0.5) for p in po])
    d = ProximityQuery(cv).on_surface(po[away])[1]
    O4[f"{tn}_outer_face_max_change_vs_v6_mm"] = round(float(d.max()), 4)
    need(d.max() < 0.01, f"{tn} outer face")
zone = box(-143, -25, 0, 57, 30, 80)          # snap zone y -25..30
cut = lambda m: trimesh.boolean.intersection([m, zone], engine="manifold")
for tn in P12.TYPES:
    O4[f"{tn}_cover_snap_zone_symdiff_vs_v6_mm3"] = round(symd(cut(C[tn]), cut(L6["cover"])), 4)
    O4[f"{tn}_bracket_snap_zone_symdiff_vs_v6_mm3"] = round(symd(cut(B[tn]), cut(L6["bracket"])), 4)
    need(O4[f"{tn}_cover_snap_zone_symdiff_vs_v6_mm3"] < 0.01 and O4[f"{tn}_bracket_snap_zone_symdiff_vs_v6_mm3"] < 0.01, f"{tn} snap zone")
for tn, cv in C.items():
    lc = BL["types"][tn]["cover_label_centre"]
    low = trimesh.boolean.difference([box(-143, -40, 0, 57, 160, 26), box(lc[0] - 16, lc[1] - 7, 2.5, lc[0] + 16, lc[1] + 7, 4.0)], engine="manifold")
    O4[f"{tn}_below_z26_symdiff_vs_v6_mm3(label zone excluded)"] = round(symd(trimesh.boolean.intersection([cv, low], engine="manifold"),
                                                                             trimesh.boolean.intersection([L6["cover"], low], engine="manifold")), 4)
    need(O4[f"{tn}_below_z26_symdiff_vs_v6_mm3(label zone excluded)"] < 0.01, f"{tn} motor housing unchanged")
ins = {}
for dz in [0.3, 1, 2, 4]:
    row = []
    for cvm, bkm in [(L6["cover"], L6["bracket"])] + [(C[t], B[t]) for t in P12.TYPES]:
        bb = bkm.copy(); bb.apply_translation([0, 0, dz]); row.append(round(ivol(bb, cvm), 3))
    ins[dz] = row
O4["snap_insertion_overlap_by_dz[v6, then each type]"] = ins
need(all(max(abs(x - v[0]) for x in v[1:]) < 0.05 for v in ins.values()), "snap insertion")
# full insertion path of the bracket (tunnel included) into its cover: lifted 5..25 mm, no contact beyond the snap
for tn in P12.TYPES:
    vs = []
    for dz in (6.0, 12.0, 20.0):
        bb = B[tn].copy(); bb.apply_translation([0, 0, dz]); vs.append(round(ivol(bb, C[tn]), 3))
    O4[f"{tn}_insertion_path_overlap_dz6_12_20"] = vs
    need(max(vs) < 0.01, f"{tn} bracket insertion path")
R["unchanged"] = O4
print("unchanged", f"{time.time() - T0:.0f}s", flush=True)

# 5. printability
PR = {}


def down_faces(m, up=-1, thr=np.sin(np.radians(45.5))):
    """faces that face the bed (overhang) for build direction 'up' along z (+1: bed at z=0, -1: bed at z=50)."""
    nz = m.face_normals[:, 2] * (-up)
    c = m.triangles_center
    bed = (c[:, 2] > 0.05) if up > 0 else (c[:, 2] < P.RIM_Z - 0.05)
    return (nz > thr) & bed


ov6 = down_faces(L6["cover"], up=1)
for tn, cv in C.items():
    sel = down_faces(cv, up=1)
    cc = cv.triangles_center[sel]
    d = ProximityQuery(L6["cover"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    PR[f"cover_{tn}"] = dict(orientation="front face down, rim up", new_overhang_area_mm2=round(float(cv.area_faces[sel][new].sum()), 3),
                             support_needed=bool(cv.area_faces[sel][new].sum() > 0.01), bridges=0)
    need(not PR[f"cover_{tn}"]["support_needed"], f"cover {tn} printable without supports")
for tn, bk in B.items():
    sel = down_faces(bk, up=-1)
    cc = bk.triangles_center[sel]
    d = ProximityQuery(L6["bracket"]).on_surface(cc)[1] if len(cc) else np.zeros(0)
    new = d > 0.02
    c = CJ[tn]
    rel = P12.strip(c["q"], c["d"], c["nrm"], P12.CH_W / 2 + P12.REL_CLR + 0.02, L=320.0)
    is_roof = np.array([abs(p[2] - P12.Z_ROOF1) < 0.02 and rel.contains(Point(p[:2])) for p in cc]) if len(cc) else np.zeros(0, bool)
    other = new & ~is_roof
    PR[f"bracket_{tn}"] = dict(orientation="wall face down (z 50 on the bed)", new_overhang_area_mm2=round(float(bk.area_faces[sel][new].sum()), 2),
                               of_which_tunnel_roof_bridge_mm2=round(float(bk.area_faces[sel][new & is_roof].sum()), 2),
                               bridge_span_between_tunnel_walls_mm=P12.CH_W + 2 * P12.REL_CLR,
                               other_new_overhang_mm2=round(float(bk.area_faces[sel][other].sum()), 3),
                               other_new_overhang_where=np.round(cc[other][:8], 2).tolist(),
                               support_needed=bool(bk.area_faces[sel][other].sum() > 0.1))
    need(not PR[f"bracket_{tn}"]["support_needed"], f"bracket {tn} printable without supports (roof = bridge)")
PR["note"] = ("covers: notches open upward, label on the upward inner floor: no support, no bridge. brackets: the tunnel roof is an "
              "18 mm bridge between its two walls (bridging, no support); everything else grows from the plate.")
R["print"] = PR
print("print", f"{time.time() - T0:.0f}s", flush=True)

# 6. bracket: lock ribs, screws, sections, labels
BB = {}
F = {f["front_name"]: f for f in FK.values()}


def ribs_at(m, z=40.0, rel=None):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    ps = [Polygon(e[:, :2]).buffer(0) for e in s.discrete]
    out = []
    for p in ps:
        if not (30 < p.area < 200):
            continue
        out.append(p)
    return out


def rib_list(m, rel, tun=None):
    out = []
    for p in ribs_at(m):
        if tun is not None and p.intersects(tun):
            continue                                  # a tunnel wall section, not a lock rib
        side = "right" if p.centroid.x < P.AXIS_X else "left"
        f = F[side]; T = np.c_[f["t"], -f["n"]]
        lp = Polygon((np.asarray(p.exterior.coords) - f["p_in"]) @ T)
        out.append(dict(side=side, s=np.round([lp.bounds[0], lp.bounds[2]], 2).tolist(), length=round(lp.bounds[2] - lp.bounds[0], 2),
                        gap_to_relief_mm=round(p.distance(rel), 2) if rel is not None else None))
    return out


r9 = rib_list(L9["bracket"], None)
BB["ribs_v9_z40"] = r9
for tn, bk in B.items():
    c = CJ[tn]
    rel = P12.strip(c["q"], c["d"], c["nrm"], P12.CH_W / 2 + P12.REL_CLR, L=320.0)
    tun = P12.strip(c["q"], c["d"], c["nrm"], P12.CH_W / 2 + P12.REL_CLR + P12.TUN_WALL + 0.05, L=320.0)
    rl = rib_list(bk, rel, tun)
    e = dict(ribs_z40=rl)
    for side in ("left", "right"):
        a = [r for r in rl if r["side"] == side]; b9 = [r for r in r9 if r["side"] == side]
        e[f"lock_length_{side}_v9_v12_mm"] = [round(sum(r["length"] for r in b9), 2), round(sum(r["length"] for r in a), 2)]
        need(len(a) == 2 and e[f"lock_length_{side}_v9_v12_mm"][1] >= e[f"lock_length_{side}_v9_v12_mm"][0] - 0.05, f"{tn} rib count/length {side}")
        need(all(r["gap_to_relief_mm"] >= P12.RIB_GAP - 0.05 for r in a), f"{tn} rib gap {side}")
    for _side, _r in BL["types"][tn]["ribs_split"].items():
        for _pn, _pc in _r["pieces"].items():
            need(_pc["end_to_straight_end_mm"] > 2.0, f"{tn} lock rib {_side} {_pn} on the straight wall")
    for wy in (P.WALL_SCREW_Y[0], c["y2"]):
        h = hits(bk, np.array([P.AXIS_X, wy, 20.0]), [0, 0, 1])
        e[f"screw_y{wy:g}_axis_hits"] = h
        need(len(h) == 0, f"{tn} screw hole open y{wy:g}")
        # head access: a Ø11 driver column from the front to the countersink is free of bracket material (except the csk cone itself)
        col = P.prism(Point(P.AXIS_X, wy).buffer(P12.SCREW_ACCESS_R - 0.3), 20.0, P.RIM_Z - P.BRACKET_T - 0.7)
        e[f"screw_y{wy:g}_driver_column_x_bracket_mm3"] = round(ivol(col, bk), 3)
        need(e[f"screw_y{wy:g}_driver_column_x_bracket_mm3"] < 0.01, f"{tn} screw head access y{wy:g}")
    e["second_screw_y"] = c["y2"]
    e["csk_rims_to_relief_mm"] = [round(Point(P.AXIS_X, wy).buffer(P.WALL_SCREW_CSK_D / 2).distance(rel), 2) for wy in (P.WALL_SCREW_Y[0], c["y2"])]
    need(min(e["csk_rims_to_relief_mm"]) >= 1.0, f"{tn} csk vs relief")
    # labels: embossed volume = text area x proud height
    lc = BL["types"][tn]["cover_label_centre"]; g = P12.text_polys(P12.LABEL[tn], lc[2], lc[:2])
    v = ivol(C[tn], P.prism(g.buffer(0.05).envelope.buffer(1.0), P.FLOOR_T + 0.02, P.FLOOR_T + P12.LBL_PROUD + 0.5))
    e["cover_label"] = dict(text=P12.LABEL[tn], cap_h=lc[2], centre=lc[:2], emboss_mm3=round(v, 2), expected_mm3=round(g.area * (P12.LBL_PROUD - 0.02), 2))
    need(abs(v - g.area * (P12.LBL_PROUD - 0.02)) < 0.05 * g.area * P12.LBL_PROUD, f"{tn} cover label")
    bc = BL["types"][tn]["bracket_label_centre"]; gb = P12.text_polys(P12.LABEL[tn], bc[2], bc[:2], mirror_x=True)
    zi = P.RIM_Z - P.BRACKET_T
    vb = ivol(bk, P.prism(gb.buffer(0.05).envelope.buffer(1.0), zi - P12.LBL_PROUD - 0.5, zi - 0.02))
    e["bracket_label"] = dict(text=P12.LABEL[tn], cap_h=bc[2], centre=bc[:2], emboss_mm3=round(vb, 2), expected_mm3=round(gb.area * (P12.LBL_PROUD - 0.02), 2),
                              reads="mirrored in the cover frame = reads correctly looking at the bracket's inner face (the side the cover goes on)")
    need(abs(vb - gb.area * (P12.LBL_PROUD - 0.02)) < 0.05 * gb.area * P12.LBL_PROUD, f"{tn} bracket label")
    BB[tn] = e


def sec_props(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None:
        return 0.0, 0.0
    g = Polygon()
    for e in s.discrete:
        if len(e) >= 4:
            g = g.symmetric_difference(Polygon(np.c_[e[:, 0], e[:, 2]]).buffer(0))
    zc = g.centroid.y; I_ = 0.0
    for z0 in np.arange(g.bounds[1], g.bounds[3], 0.05):
        I_ += g.intersection(sbox(-200, z0, 200, z0 + 0.05)).area * (z0 + 0.025 - zc) ** 2
    return g.area, I_


ys = np.arange(20.0, 140.01, 1.0)
p9 = [sec_props(L9["bracket"], y) for y in ys]
i9 = int(np.argmin([p[1] for p in p9]))
BB["min_I_section_v9(y, area, I)"] = [float(ys[i9]), round(p9[i9][0], 1), round(p9[i9][1], 1)]
for tn, bk in B.items():
    pv_ = [sec_props(bk, y) for y in ys]
    i = int(np.argmin([p[1] for p in pv_]))
    j = int(np.argmin([p[0] for p in pv_]))
    BB[tn]["min_I_section(y, area, I)"] = [float(ys[i]), round(pv_[i][0], 1), round(pv_[i][1], 1)]
    BB[tn]["min_area_section(y, area, I)"] = [float(ys[j]), round(pv_[j][0], 1), round(pv_[j][1], 1)]
    BB[tn]["min_I_ratio_vs_v9"] = round(pv_[i][1] / p9[i9][1], 3)
    need(BB[tn]["min_I_ratio_vs_v9"] >= 0.999, f"{tn} bracket section >= v9")
R["bracket"] = BB
print("bracket", f"{time.time() - T0:.0f}s", flush=True)
R["fails"] = fails
R["ALL_OK"] = bool(ok)
(OUT / "checks.json").write_text(json.dumps(R, indent=1, default=float))
print(json.dumps(dict(fails=fails, ALL_OK=ok), indent=1))
print(f"checks done {time.time() - T0:.0f}s")
