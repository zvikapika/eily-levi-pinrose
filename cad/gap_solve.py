"""Solve the common gap G from out_gap_study/limits*.json (see gap_study.py).
Per type, side '+' = the end on the +t side of M (t along d), side '-' the other.  An end may sit between t_req (insertion rule,
farthest from M) and t_deep (deepest clash-free).  With the gap middle at t = g:  t+ = g + G/2,  t- = g - G/2.
M offset from the gap middle = -g (reported as mm toward the left/right channel end as seen from the room)."""
import json, sys
import numpy as np
from pathlib import Path
O = Path(__file__).resolve().parent / "out_gap_study"
RELAX_SETS = {"strict_v17": set(), "relax_t0_p12_m14": {"t0", "p12", "m14"}, "relax_all": None}
G_MIN_BRACKET = 12.0          # both reliefs end 0.5 past the ends: keep >= 11 mm of bracket plate between them


def sides(Lt, relax):
    S = {}
    for sd, s in Lt["sides"].items():
        sg = "+" if s["din_dot_d"] < 0 else "-"
        treq = s["t_relaxed"] if relax else s["t_v17"]
        S[sg] = dict(name=sd, t_req=treq, t_deep=s["t_deepest_clear"], s=s)
    return S


def interval(S, G):
    lo = max(S["+"]["t_deep"] - G / 2, S["-"]["t_req"] + G / 2)
    hi = min(S["+"]["t_req"] - G / 2, S["-"]["t_deep"] + G / 2)
    return lo, hi


def solve(L, policy, G):
    rs = RELAX_SETS[policy]
    out = {}
    for tn, Lt in L.items():
        relax = True if rs is None else tn in rs
        S = sides(Lt, relax)
        lo, hi = interval(S, G)
        if lo > hi + 1e-9:
            out[tn] = dict(ok=False, lo=lo, hi=hi)
            continue
        g = float(np.clip(0.0, lo, hi))
        r = dict(ok=True, g=round(g, 3), g_range=[round(lo, 3), round(hi, 3)], relaxed=relax)
        for sg, x in S.items():
            t = g + G / 2 if sg == "+" else g - G / 2
            extra = abs(t - x["s"]["t_v17"])            # deeper than v17 (or shallower if relaxed: negative below)
            deeper = (x["s"]["t_v17"] - t) if sg == "+" else (t - x["s"]["t_v17"])
            r[x["name"]] = dict(t_end=round(t, 3), dist_from_M=round(abs(t), 3), deeper_than_v17=round(deeper, 3),
                                centreline_insertion=round(x["s"]["centreline_insertion_v17"] + deeper, 3),
                                a_end=round(x["s"]["a_v17"] + deeper, 3), margin_to_deepest=round(abs(x["t_deep"] - t), 3),
                                margin_to_rule=round(abs(x["t_req"] - t), 3))
        out[tn] = r
    return out


if __name__ == "__main__":
    for fn in ("limits.json", "limits_noclip.json"):
        if not (O / fn).exists():
            continue
        L = json.loads((O / fn).read_text())
        print("=====", fn)
        for pol in RELAX_SETS:
            Gs = np.arange(G_MIN_BRACKET, 40.01, 0.1)
            feas = [G for G in Gs if all(v["ok"] for v in solve(L, pol, G).values())]
            if not feas:
                print(pol, "no common G"); continue
            print(pol, f"G range {min(feas):.1f} .. {max(feas):.1f}")
            for G in sorted(set([round(min(feas), 1), round(max(feas), 1)] + [x for x in (16.0, 18.0, 20.0, 21.0, 21.5, 22.0, 23.0, 23.5, 24.0, 25.0, 25.5) if min(feas) <= x <= max(feas)])):
                s = solve(L, pol, G)
                print(f"  G {G:5.1f}  |offset| per type:", {tn: round(abs(v['g']), 2) for tn, v in s.items()}, " max", round(max(abs(v['g']) for v in s.values()), 2))
