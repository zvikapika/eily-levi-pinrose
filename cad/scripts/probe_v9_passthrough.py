"""Probe: real-geometry pass-through of a straight 17 mm channel at tilt 0 / +-20 (unit axis = cover y)."""
import sys
from pathlib import Path
import numpy as np
from shapely.geometry import Polygon, LineString, box as sbox
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pinrose_v2 as P
import pinrose_v6 as P6
import pinrose_v7 as P7

cov, br, _ = P.load_refs()
o0, i0 = P6.shell_outlines(cov); _, in1 = P6.grow(o0, i0); out1 = in1.buffer(P6.WALL_T, 64)
F = P7.side_frames(out1, in1)
for k, f in F.items():
    t = f["t"]; print(k, f["front_name"], "t", np.round(t, 4), "angle to y deg", round(np.degrees(np.arctan2(t[0], t[1])), 2),
                      "wall", round(f["wall"], 3), "p_out", np.round(f["p_out"], 2), "len", round(f["outer_len"], 2))
W, CLR = 17.0, 0.5


def footprint(f, d, q):
    """s-range on the side (outer+inner face) of the channel strip, centre line through q with direction d."""
    nrm = np.array([-d[1], d[0]])
    strip = Polygon([q - d * 400 - nrm * W / 2, q + d * 400 - nrm * W / 2, q + d * 400 + nrm * W / 2, q - d * 400 + nrm * W / 2])
    T = np.c_[f["t"], -f["n"]]
    loc = Polygon((np.asarray(strip.exterior.coords) - f["p_in"]) @ T)
    wallband = loc.intersection(sbox(-60, 0, 60, f["wall"]))
    if wallband.is_empty:
        return None
    s0, _, s1, _ = wallband.bounds
    inc = np.degrees(np.arccos(abs(np.dot(d, f["n"]))))
    return s0, s1, inc


def solve(tau, band):
    d = np.array([np.cos(np.radians(tau)), np.sin(np.radians(tau))])
    nrm = np.array([-d[1], d[0]])
    best = None
    base = np.array([-43.0, 87.0])
    for off in np.arange(-30, 30, 0.02):
        q = base + nrm * off
        r = [footprint(f, d, q) for f in F.values()]
        if any(x is None for x in r):
            continue
        m = min(band / 2 - CLR - max(abs(x[0]), abs(x[1])) for x in r)
        if best is None or m > best[0]:
            best = (m, off, r)
    return best


for tau in (0, 20, -20):
    for band in (27, 39, 40):
        m, off, r = solve(tau, band)
        print(f"tau {tau:+d} band {band}: margin {m:.2f} off {off:.2f} ",
              {f["front_name"]: (round(x[0] - CLR, 2), round(x[1] + CLR, 2), round(x[2], 1)) for f, x in zip(F.values(), r)})
