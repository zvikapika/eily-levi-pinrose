// Sponge grid "B" - pure 2D geometry (no three.js), a 1:1 port of sim/tools/grid_ref/whole.py + elbow.py (part B).
// Walls: one continuous coordinate g (cm) runs round the room in ORDER, so the squares carry over the corners.
// Floor: g = plan x, v = -plan y (so a floor unit's 2D frame has the same handedness as a wall unit seen from the room).

export const ORDER = ['W-chamfer', 'N-west', 'N-east', 'E', 'S-west', 'W-south', 'W-window', 'W-north'];
export const T = 330;           // one sponge face (cm)
export const SQ = T / 3;        // main square 110 cm (thick channels)
export const M = T / 9;         // fine module 36.67 cm (thin channels)
export const Y0 = 10;           // wall grid starts 10 cm above the floor, ends at Y0 + T = 340
export const TIP = 13.4;        // unit: centre -> tip (cm)
export const A = (20.6 * Math.PI) / 180;
export const R = TIP * Math.sin(A);
export const TH = Math.acos(R / TIP);
export const THICK_MM = [30, 17];  // width on the surface, depth
export const THIN_MM = [17, 17];
export const TILTS = [0, 20, -20];

// big hole = centre 110 square of every 330 face
export const bigHoleWall = (ci, cj) => ci % 3 === 1 && cj === 1;
const mod3 = (k) => ((k % 3) + 3) % 3;
export const bigHoleFloor = (ci, cj) => mod3(ci) === 1 && mod3(cj) === 1;

export function wallOffsets(wallLen) {
  const off = {};
  let acc = 0;
  for (const w of ORDER) { off[w] = acc; acc += wallLen[w] ?? 0; }
  return { off, acc };
}

// ---- squares / segments. A segment = [i, j, k]: module coords, k 'h' (along g) or 'v' (along v); j counts from the grid origin
export const sqOfWall = (g, y) => [Math.floor(g / SQ), Math.max(0, Math.min(2, Math.floor((y - Y0) / SQ)))];
export const sqOfFloor = (g, v) => [Math.floor(g / SQ), Math.floor(v / SQ)];

export function segsFor(ci, cj, big) {
  const i0 = ci * 3, j0 = cj * 3, S = [];
  if (big) {
    for (let t = 0; t < 3; t++) S.push([i0 + t, j0, 'h'], [i0 + t, j0 + 3, 'h'], [i0, j0 + t, 'v'], [i0 + 3, j0 + t, 'v']);
  } else {
    for (const a of [1, 2]) for (let t = 0; t < 3; t++) S.push([i0 + t, j0 + a, 'h'], [i0 + a, j0 + t, 'v']);
  }
  return S;
}
export const segMid = (s, y0 = Y0) => [s[0] * M + (s[2] === 'h' ? M / 2 : 0), y0 + s[1] * M + (s[2] === 'v' ? M / 2 : 0)];
export const segEnds = (s, y0 = Y0) => {
  const a = [s[0] * M, y0 + s[1] * M];
  return [a, s[2] === 'h' ? [a[0] + M, a[1]] : [a[0], a[1] + M]];
};
export const segKey = (s) => `${s[0]},${s[1]},${s[2]}`;
export const isMain = (s) => (s[2] === 'v' && mod3(s[0]) === 0) || (s[2] === 'h' && mod3(s[1]) === 0);
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

// ---- channel lines of the wall grid, in (g, y): {a:[g,y], b:[g,y], thick}
export function wallGridLines(acc) {
  const out = [], nc = Math.ceil(acc / SQ);
  for (let j = 0; j <= 9; j += 3) out.push({ a: [0, Y0 + j * M], b: [acc, Y0 + j * M], thick: true });
  for (let ci = 0; ci <= nc; ci++) { const g = ci * SQ; if (g <= acc + 1e-6) out.push({ a: [g, Y0], b: [g, Y0 + T], thick: true }); }
  for (let ci = 0; ci < nc; ci++) for (let cj = 0; cj < 3; cj++) {
    if (bigHoleWall(ci, cj)) continue;
    const g0 = ci * SQ, y0 = Y0 + cj * SQ;
    for (const t of [1, 2]) {
      out.push({ a: [g0, y0 + t * M], b: [Math.min(acc, g0 + SQ), y0 + t * M], thick: false });
      if (g0 + t * M <= acc + 1e-6) out.push({ a: [g0 + t * M, y0], b: [g0 + t * M, y0 + SQ], thick: false });
    }
  }
  return out.filter((l) => dist(l.a, l.b) > 1e-6);
}

// remove the parts of an axis-aligned segment inside rectangles [s0, s1, h0, h1] -> list of [a, b]
export function clipOutRects(a, b, rects) {
  let parts = [[a, b]];
  for (const [x0, x1, y0, y1] of rects) {
    const next = [];
    for (const [p, q] of parts) {
      const hor = Math.abs(p[1] - q[1]) < 1e-9;
      const c = hor ? p[1] : p[0];                    // fixed coordinate
      const [lo, hi] = hor ? [y0, y1] : [x0, x1];     // rect range across the line
      if (c <= lo || c >= hi) { next.push([p, q]); continue; }
      const k = hor ? 0 : 1, [r0, r1] = hor ? [x0, x1] : [y0, y1];
      const m0 = Math.min(p[k], q[k]), m1 = Math.max(p[k], q[k]);
      const mk = (v) => (hor ? [v, c] : [c, v]);
      if (r0 > m0) next.push([mk(m0), mk(Math.min(m1, r0))]);
      if (r1 < m1) next.push([mk(Math.max(m0, r1)), mk(m1)]);
    }
    parts = next.filter(([p, q]) => dist(p, q) > 1e-6);
  }
  return parts;
}

// global grid lines -> per-wall pieces {wall, a:[s,h], b:[s,h], thick}, cut at the corners and at the windows
export function wallPieces(wallLen, windows = []) {
  const { off, acc } = wallOffsets(wallLen);
  const rects = {};
  for (const f of windows) (rects[f.wall] ??= []).push([f.s - f.w / 2, f.s + f.w / 2, f.h - f.hgt / 2, f.h + f.hgt / 2]);
  const out = [];
  for (const l of wallGridLines(acc)) {
    const hor = Math.abs(l.a[1] - l.b[1]) < 1e-9;
    for (let wi = 0; wi < ORDER.length; wi++) {
      const w = ORDER[wi], o = off[w], L = wallLen[w];
      let a, b;
      if (hor) {
        const g0 = Math.max(o, Math.min(l.a[0], l.b[0])), g1 = Math.min(o + L, Math.max(l.a[0], l.b[0]));
        if (g1 - g0 < 1e-6) continue;
        a = [g0 - o, l.a[1]]; b = [g1 - o, l.a[1]];
      } else {
        const g = l.a[0];
        // a vertical exactly on a corner belongs to the wall that starts there (the last wall keeps its end)
        if (!(g >= o - 1e-6 && (g < o + L - 1e-6 || (wi === ORDER.length - 1 && g <= o + L + 1e-6)))) continue;
        a = [g - o, l.a[1]]; b = [g - o, l.b[1]];
      }
      for (const [p, q] of clipOutRects(a, b, rects[w] ?? [])) out.push({ wall: w, a: p, b: q, thick: l.thick });
      if (!hor) break;
    }
  }
  return out;
}

export function lengthsCm(pieces) {
  const per = {}; let thick = 0, thin = 0;
  for (const p of pieces) {
    const L = dist(p.a, p.b), k = p.wall ?? 'FLOOR';
    per[k] ??= { thick: 0, thin: 0 };
    per[k][p.thick ? 'thick' : 'thin'] += L;
    if (p.thick) thick += L; else thin += L;
  }
  return { per, thick, thin };
}

// ---- floor sponge grid (for snapping / the overlay): lines in (x, v) over a box, clipped later by the caller
export function floorGridLines(x0, x1, v0, v1) {
  const out = [];
  const ci0 = Math.floor(x0 / SQ), ci1 = Math.ceil(x1 / SQ), cj0 = Math.floor(v0 / SQ), cj1 = Math.ceil(v1 / SQ);
  for (let ci = ci0; ci < ci1; ci++) for (let cj = cj0; cj < cj1; cj++) {
    const S = segsFor(ci, cj, bigHoleFloor(ci, cj));
    // outline of the square (thick) + inner thin lines (segsFor gives the inner ones / the hole border)
    const i0 = ci * 3, j0 = cj * 3;
    for (let t = 0; t < 3; t++) S.push([i0 + t, j0, 'h'], [i0, j0 + t, 'v']);
    for (const s of S) out.push({ s, thick: isMain(s) });
  }
  const seen = new Set();
  return out.filter((e) => { const k = segKey(e.s); if (seen.has(k)) return false; seen.add(k); return true; });
}

// ================================================================ elbow.py part B: tilted unit on a straight line
// opening width (mm) a channel of width w (mm) needs in a side it meets at incidence phi (elbow.py: w = 17)
export const wcut = (phi, w = 17) => w / Math.cos(phi) + 1 + 1.6 * Math.tan(phi);

// The unit's two straight sides in its own frame (cm, tip along +y, centre = funnel axis), each [tip end, base end].
// Default = elbow.py's ideal teardrop (TIP 13.4, half-angle 20.6). The sim replaces it with the REAL cover outline
// from the GLB (setUnitSides): the printed cover is narrower (half-angle ~16 deg, sides end ~1.3 cm above the axis),
// and the offsets solved for the ideal teardrop put one crossing ~16 mm off the side middle on the real part.
let SIDES = [1, -1].map((sg) => [[0, TIP], [R * Math.cos(Math.PI / 2 + sg * TH), R * Math.sin(Math.PI / 2 + sg * TH)]]);
let _can = null;
export function setUnitSides(sides) {
  SIDES = sides.map(([a, b]) => (a[1] > b[1] ? [a, b] : [b, a]).map((p) => [p[0], p[1]]));
  _can = null;
}
export const unitSides = () => SIDES;

function sides(c, axang) {
  const r = axang - Math.PI / 2, cs = Math.cos(r), sn = Math.sin(r);
  const T = (p) => [c[0] + cs * p[0] - sn * p[1], c[1] + sn * p[0] + cs * p[1]];
  return SIDES.map(([a, b]) => [T(a), T(b)]);
}
function hit(p0, p1, o, dv) {
  // solve [p1-p0, -dv] [s t]^T = o - p0
  const a = p1[0] - p0[0], b = -dv[0], c = p1[1] - p0[1], d = -dv[1];
  const det = a * d - b * c;
  if (Math.abs(det) < 1e-12) return null;
  const rx = o[0] - p0[0], ry = o[1] - p0[1];
  const s = (rx * d - b * ry) / det, t = (a * ry - c * rx) / det;
  return s >= 0 && s <= 1 && t >= 0 ? [s, t] : null;
}
export function score(c, a, rays, band = 27, w = 17) {
  const S = sides(c, a);
  let best = null;
  for (const perm of [[0, 1], [1, 0]]) {
    let ms = [];
    for (let ri = 0; ri < 2; ri++) {
      const [p0, p1] = S[perm[ri]], [o, dv] = rays[ri];
      const hh = hit(p0, p1, o, dv);
      if (!hh) { ms = null; break; }
      const L = dist(p0, p1), sv = [(p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L];
      const inc = Math.PI / 2 - Math.acos(Math.min(1, Math.abs(sv[0] * dv[0] + sv[1] * dv[1])));
      if (inc > Math.PI / 4) { ms = null; break; }
      ms.push([band / 2 - Math.abs(hh[0] * L - L / 2) * 10 - wcut(inc, w) / 2, (inc * 180) / Math.PI]);
    }
    if (ms) {
      const m = Math.min(...ms.map((x) => x[0]));
      if (!best || m > best[0]) best = [m, ms];
    }
  }
  return best;
}
export function solve(rays, aRange, band = 27, xr = [-8, 8], yr = [-14, 14], step = 0.4, w = 17) {
  let best = null;
  const nx = Math.round((xr[1] - xr[0]) / step), ny = Math.round((yr[1] - yr[0]) / step);
  for (const a of aRange) for (let ix = 0; ix <= nx; ix++) for (let iy = 0; iy <= ny; iy++) {
    const c = [xr[0] + ix * step, yr[0] + iy * step];
    const r = score(c, a, rays, band, w);
    if (r && (!best || r[0] > best[0])) best = [r[0], a, c, r[1]];
  }
  return best && { margin: best[0], axis: best[1], c: best[2], inc: best[3].map((x) => x[1]) };
}
// the infinite line y = 0, as two rays coming in from far left / far right
const STRAIGHT = [[[-60, 0], [1, 0]], [[60, 0], [-1, 0]]];
// Canonical seat on a straight line (= x axis), tip up (+y), tilt tau (deg, + = counter-clockwise), channel width w
// (17 thin / 30 thick): unit centre c = [0, y]. Sliding a unit ALONG a straight line never changes where the line
// crosses its sides, so x is exactly 0 (the segment middle) and only y is solved (1D, 0.01 cm steps). +20 and -20 are
// solved separately (the real cover is not exactly symmetric).
export function tiltCanon(band = _can?.band ?? 40) {
  if (_can && _can.band === band) return _can;
  _can = { band };
  for (const w of [THIN_MM[0], THICK_MM[0]]) for (const tau of TILTS) {
    const a = ((90 + tau) * Math.PI) / 180;
    const b = solve(STRAIGHT, [a], band, [0, 0], [-14, 2], 0.01, w);
    b.margin27 = solve(STRAIGHT, [a], 27, [0, 0], [-14, 2], 0.01, w).margin;
    b.c = b.c.map((v) => Math.round(v * 100) / 100);
    b.w = w; b.tilt = tau;
    _can[`${tau}/${w}`] = b;
  }
  for (const tau of TILTS) _can[tau] = _can[`${tau}/${THIN_MM[0]}`]; // short keys = thin
  return _can;
}

const wrap = (x) => ((((x + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI;
// unit roll (deg, sim convention: tip axis = (-sin r, cos r) in the surface's 2D frame) <-> axis angle (rad)
export const axisOfRot = (rotDeg) => { const r = (rotDeg * Math.PI) / 180; return Math.atan2(Math.cos(r), -Math.sin(r)); };
export const rotOfAxis = (a) => { let d = ((a * 180) / Math.PI) - 90; d = ((((d + 180) % 360) + 360) % 360) - 180; return Math.round(d * 100) / 100; };

// side (+1 / -1: tip toward +normal of the line) nearest to an axis angle, and the nearest tilt
export function sideAndTilt(seg, axang) {
  const lineDir = seg[2] === 'h' ? 0 : Math.PI / 2;
  const opts = [lineDir + Math.PI / 2, lineDir - Math.PI / 2];
  const k = Math.abs(wrap(axang - opts[0])) <= Math.abs(wrap(axang - opts[1])) ? 0 : 1;
  const dt = (wrap(axang - opts[k]) * 180) / Math.PI;
  const tilt = TILTS.reduce((b, t) => (Math.abs(dt - t) < Math.abs(dt - b) ? t : b), 0);
  return { side: k === 0 ? 1 : -1, tilt };
}
// centre (2D, same frame as the segment) + axis angle of a unit seated on `seg` with side / tilt.
// Hole-border segments (isMain) are thick 30 mm channels and use the offset solved for 30 mm.
export function seatPose(seg, side, tilt, y0 = Y0) {
  const b = tiltCanon()[`${tilt}/${isMain(seg) ? THICK_MM[0] : THIN_MM[0]}`];
  const cc = b.c, axc = b.axis;
  const lineDir = seg[2] === 'h' ? 0 : Math.PI / 2;
  const rot = lineDir + (side > 0 ? 0 : Math.PI);
  const cs = Math.cos(rot), sn = Math.sin(rot);
  const m = segMid(seg, y0);
  return { c: [m[0] + cs * cc[0] - sn * cc[1], m[1] + sn * cc[0] + cs * cc[1]], axis: axc + rot };
}

// rule B for a set of units in one coordinate frame. items: [{u, g:[g, v], axis}] ; returns [{u, seg, side, tilt}]
// sqOf(g) -> [ci, cj]; big(ci, cj); allowed(seg) filters candidates (e.g. outside the walls / in a window)
export function seatAll(items, { sqOf, big, allowed = () => true, y0 = Y0 }) {
  const bySq = new Map();
  for (const it of items) { const k = sqOf(it.g).join(','); if (!bySq.has(k)) bySq.set(k, []); bySq.get(k).push(it); }
  const out = [], failed = [];
  for (const [k, us] of bySq) {
    const [ci, cj] = k.split(',').map(Number);
    const free = segsFor(ci, cj, big(ci, cj)).filter(allowed);
    for (const it of us.sort((a, b) => (a.u.id < b.u.id ? -1 : a.u.id > b.u.id ? 1 : 0))) {
      if (!free.length) { failed.push(it.u); continue; }
      let bi = 0;
      for (let i = 1; i < free.length; i++) if (dist(segMid(free[i], y0), it.g) < dist(segMid(free[bi], y0), it.g)) bi = i;
      const seg = free.splice(bi, 1)[0];
      out.push({ u: it.u, seg, ...sideAndTilt(seg, it.axis) });
    }
  }
  return { placed: out, failed };
}
