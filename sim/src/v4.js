// Version 4 "square grid": a ~90 cm square grid that grows out of the ceiling grid and spills onto the floor and the
// ceiling (sim/tools/grid_ref/spread7.py -> grid_v4_square_spill.json). Every line is the same 17x17 mm white PVC channel.
//
// Coordinates (same as the JSON): each line / unit belongs to a wall. On the wall: s = cm along the wall (room.json
// convention), h = cm up. On the floor / ceiling: d = cm out from that wall into the room. Internally every wall has one
// "unfolded" 2D frame (s, y), like the generator's picture: wall y = h, floor y = -d, ceiling y = H + d.
// Units: rot = sim roll; tip axis in the unfolded frame = (-sg sin rot, cos rot) (sg = -1 on 'left' walls); tilt = printed
// type (deg between the axis and the channel's normal). The channel crosses the unit CH cm out along the tip axis.
import * as THREE from 'three';
import { CM } from './room.js';

export const V4_NAME = 'Version 4 square grid';
// Version 5 = the same square grid, 50 Pinroses re-spread for the VERSION 9 cover: the channel passes straight through the
// unit (no printed stubs, no types), tilt continuous |tilt| <= TMAX (cut on site). Same class, state.ver = 5.
export const V5_NAME = 'Version 5 - v9 cover (straight through, up to 20°)';
export const TMAX = 20;
export const TYPES = [0, 12, -14, 25, -27, 38, -40];
export const TYPES_SORTED = [...TYPES].sort((a, b) => a - b);
export const CH = 7.0;            // cm, unit centre -> the channel (chord through the two straight-side middles, real cover)
export const W_CM = 1.7;          // channel 17 x 17 mm
const HB = 40, HM = 90;           // square rows: 40 + 90 k (wall), spill rows continue the same lattice
const DARK = new Set(['v', 'h', 'cv']);
const D2R = Math.PI / 180;
const wrap90 = (a) => ((((a + 90) % 180) + 180) % 180) - 90;
const wrap180 = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const r2 = (v) => Math.round(v * 100) / 100;
const deepCopy = (o) => JSON.parse(JSON.stringify(o));

export class V4Grid {
  constructor(room, units) {
    this.room = room;
    this.units = units;
    this.state = { on: false, hint: false, colour: '#ffffff', ver: 4 };
    this.lines = [];              // {id, wall, kind, surf, a:{s,h|d}, b:{s,h|d}}
    this.nodesS = {};             // wall -> sorted s values of the square columns (snap targets)
    this.selected = null;         // line id
    this.undoStack = [];
    this.group = new THREE.Group();
    this.group.name = 'v4grid';
    this.box = new THREE.BoxGeometry(1, 1, 1);
    this.mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.45 });
    this.stubMat = new THREE.MeshStandardMaterial({ color: 0xe9d9b8, roughness: 0.55 }); // printed stubs: a touch warmer than the PVC so they read
    this.prevMat = new THREE.MeshBasicMaterial({ color: 0xff8a3d, transparent: true, opacity: 0.75 });
    this.nodeMat = new THREE.MeshBasicMaterial({ color: 0xff6a00 });
    this.preview = new THREE.Mesh(this.box, this.prevMat); this.preview.visible = false;
    this.node = new THREE.Mesh(new THREE.SphereGeometry(0.03, 16, 12), this.nodeMat); this.node.visible = false;
    this.group.add(this.preview, this.node);
    this.stubs = new THREE.InstancedMesh(this.box, this.stubMat, 2 * (units.capacity ?? 240));
    this.stubs.count = 0; this.stubs.frustumCulled = false; this.stubs.castShadow = true; this.stubs.name = 'v4stubs';
    this.group.add(this.stubs);
    this.build();
  }

  get H() { return this.room.wallHeight; }
  // Version 5 (v9 cover): continuous tilt, channel straight through, no printed stubs
  get cont() { return this.state.ver === 5; }
  get verName() { return this.cont ? V5_NAME : V4_NAME; }
  wallIds() { return [...new Set(this.lines.map((l) => l.wall))]; }

  // ------------------------------------------------------------------ frames
  sg(wall) { return this.room.wall(wall)?.side === 'left' ? -1 : 1; }
  // unfolded (s, y) of a line end / unit
  yOf(surf, p) { return surf === 'wall' ? p.h : surf === 'floor' ? -p.d : this.H + p.d; }
  pOf(surf, s, y) { return surf === 'wall' ? { s: r2(s), h: r2(y) } : { s: r2(s), d: r2(surf === 'floor' ? -y : y - this.H) }; }
  // plan point of (s, d) on a wall frame (d along the face normal); s may run past the ends (straight extension)
  planOf(wall, s, d = 0) {
    const w = this.room.wall(wall);
    let seg = w.segs[w.segs.length - 1];
    for (const g of w.segs) if (s <= g.s0 + g.len) { seg = g; break; }
    const t = s - seg.s0;
    return { x: seg.a[0] + seg.u[0] * t + seg.n[0] * d, y: seg.a[1] + seg.u[1] * t + seg.n[1] * d, u: seg.u, n: seg.n };
  }
  // plan point -> (s, d) on a wall frame (unclamped along the nearest segment)
  wallCoords(wall, x, y) {
    const w = this.room.wall(wall);
    let best = null;
    for (const g of w.segs) {
      const dx = x - g.a[0], dy = y - g.a[1];
      const t = dx * g.u[0] + dy * g.u[1], d = dx * g.n[0] + dy * g.n[1];
      const tc = Math.max(0, Math.min(g.len, t));
      const dist = Math.hypot(x - (g.a[0] + g.u[0] * tc), y - (g.a[1] + g.u[1] * tc));
      if (!best || dist < best.dist) best = { s: g.s0 + t, d, dist, seg: g };
    }
    return best;
  }
  // world point (THREE.Vector3, metres) of an unfolded (s, y) on a wall frame, `off` cm off the surface
  world(wall, surf, s, y, off = 0, out = new THREE.Vector3()) {
    if (surf === 'wall') { const p = this.planOf(wall, s, off); return out.set(p.x * CM, y * CM, p.y * CM); }
    const d = surf === 'floor' ? -y : y - this.H;
    const p = this.planOf(wall, s, d);
    return out.set(p.x * CM, (surf === 'floor' ? off : this.H - off) * CM, p.y * CM);
  }
  // the v4 walls the floor / ceiling points are measured from: the nearest one (to the face, inside its length)
  nearestWall(x, y) {
    let best = null;
    for (const id of G_ORDER) {
      if (!this.room.wall(id)) continue;
      const c = this.wallCoords(id, x, y);
      if (c.d < -1) continue;
      if (!best || c.dist < best.c.dist) best = { wall: id, c };
    }
    return best;
  }

  // ------------------------------------------------------------------ units: sim <-> unfolded frame
  isV4Unit(u) { return u && u.tilt !== undefined && u.tilt !== null; }
  surfOfUnit(u) { return u.wall === 'FLOOR' ? 'floor' : u.wall === 'CEIL' ? 'ceiling' : 'wall'; }
  refOfUnit(u) { return u.wall === 'FLOOR' || u.wall === 'CEIL' ? u.ref : u.wall; }
  // unit -> {wall, surf, c:[s, y], ax:[as, ay]} in its wall's unfolded frame
  unitFrame(u) {
    const surf = this.surfOfUnit(u), wall = this.refOfUnit(u);
    if (!wall || !this.room.wall(wall)) return null;
    const r = u.rot * D2R;
    if (surf === 'wall') { const sg = this.sg(wall); return { wall, surf, c: [u.s, u.h], ax: [-sg * Math.sin(r), Math.cos(r)] }; }
    const c = this.wallCoords(wall, u.s, u.h), { u: uu, n } = c.seg;
    const tip = surf === 'floor' ? [-Math.sin(r), -Math.cos(r)] : [-Math.sin(r), Math.cos(r)]; // plan direction of the tip
    const as = tip[0] * uu[0] + tip[1] * uu[1], an = tip[0] * n[0] + tip[1] * n[1];
    return surf === 'floor' ? { wall, surf, c: [c.s, -c.d], ax: [as, -an] } : { wall, surf, c: [c.s, this.H + c.d], ax: [as, an] };
  }
  // write a unit from an unfolded centre + axis
  setUnitFrame(u, wall, surf, c, ax) {
    if (surf === 'wall') {
      const sg = this.sg(wall);
      u.wall = wall; delete u.ref; u.s = r2(c[0]); u.h = r2(c[1]);
      u.rot = r2(Math.atan2(-sg * ax[0], ax[1]) / D2R);
      return u;
    }
    const d = surf === 'floor' ? -c[1] : c[1] - this.H;
    const p = this.planOf(wall, c[0], d);
    const ay = surf === 'floor' ? -ax[1] : ax[1];
    const tip = [ax[0] * p.u[0] + ay * p.n[0], ax[0] * p.u[1] + ay * p.n[1]];
    u.wall = surf === 'floor' ? 'FLOOR' : 'CEIL'; u.ref = wall;
    u.s = r2(p.x); u.h = r2(p.y);
    u.rot = r2((surf === 'floor' ? Math.atan2(-tip[0], -tip[1]) : Math.atan2(-tip[0], tip[1])) / D2R);
    return u;
  }
  // JSON unit (input schema) -> sim unit
  fromJsonUnit(j, extra = {}) {
    const surf = j.surf ?? 'wall';
    const r = (j.rot ?? 0) * D2R, sg = this.sg(j.wall);
    const ax = [-sg * Math.sin(r), Math.cos(r)];
    const y = this.yOf(surf, j);
    const u = { id: j.id, rpm: j.rpm ?? extra.rpm ?? 5, dir: j.dir ?? extra.dir ?? 'cw', on: j.on ?? extra.on ?? true, hidden: false, tilt: j.tilt ?? 0, lk: j.line_kind ?? j.lk };
    return this.setUnitFrame(u, j.wall, surf, [j.s, y], ax);
  }
  // sim unit -> JSON unit (input schema)
  toJsonUnit(u) {
    const f = this.unitFrame(u);
    if (!f) return null;
    const sg = this.sg(f.wall);
    const rot = r2(Math.atan2(-sg * f.ax[0], f.ax[1]) / D2R);
    return { id: u.id, wall: f.wall, surf: f.surf, ...this.pOf(f.surf, f.c[0], f.c[1]), rot, tilt: u.tilt, line_kind: u.lk ?? null, rpm: u.rpm, dir: u.dir, on: u.on };
  }

  // ------------------------------------------------------------------ data in / out
  newId() { return 'L' + String(1 + Math.max(0, ...this.lines.map((l) => +String(l.id).replace(/\D/g, '') || 0))).padStart(3, '0'); }
  // input schema {types, lines, units} -> lines (+ returns sim units)
  importData(d, rpmById = {}) {
    if (!Array.isArray(d?.lines) || !Array.isArray(d?.units)) throw new Error('not a Version 4 grid file (needs "lines" and "units")');
    const lines = d.lines.map((l, i) => {
      if (!this.room.wall(l.wall)) throw new Error(`line ${i + 1}: unknown wall "${l.wall}"`);
      const surf = l.surf ?? 'wall';
      const pt = (p) => (surf === 'wall' ? { s: +p.s, h: +p.h } : { s: +p.s, d: +p.d });
      return { id: l.id ?? `L${String(i + 1).padStart(3, '0')}`, wall: l.wall, kind: l.kind ?? 'n', surf, a: pt(l.a), b: pt(l.b) };
    });
    // a Version 5 file names the v9 cover / tilt_max; a Version 4 file carries the 7 printed types
    if (d.cover === 'v9' || d.tilt_max !== undefined) this.state.ver = 5;
    else if (Array.isArray(d.types)) this.state.ver = 4;
    this.setLines(lines, d.nodesS);
    return d.units.map((j) => this.fromJsonUnit(j, rpmById[j.id]));
  }
  exportData(units) {
    if (this.cont) return {
      _doc: [
        'Pinrose Version 5 (v9 cover), exported from the gallery simulator. Same schema as sim/tools/grid_ref/grid_v5_v9units.json.',
        'Wall coords: s = cm along the wall (room.json), h = cm up. Floor / ceiling: d = cm out from that wall into the room (floor h=0, ceiling h=wall height).',
        `Every line is a 17x17 channel. Units: the channel passes straight through the v9 cover; tilt = deg between the channel and square-to-the-unit axis (continuous, |tilt| <= ${TMAX}).`,
      ],
      cover: 'v9',
      tilt_max: TMAX,
      lines: this.lines.map((l) => ({ id: l.id, wall: l.wall, kind: l.kind, surf: l.surf, a: { ...l.a }, b: { ...l.b } })),
      units: units.filter((u) => this.isV4Unit(u) && !u.hidden).map((u) => this.toJsonUnit(u)).filter(Boolean),
      nodesS: this.nodesS,
    };
    return {
      _doc: [
        'Pinrose Version 4 square grid, exported from the gallery simulator. Same schema as sim/tools/grid_ref/grid_v4_square_spill.json.',
        'Wall coords: s = cm along the wall (room.json), h = cm up. Floor / ceiling: d = cm out from that wall into the room (floor h=0, ceiling h=wall height).',
        'Every line is a 17x17 channel (kind is only where it came from: v/h/cv dark, s/t thin squares, f floor spill, c ceiling spill, n new). Units: tilt = printed type (0, +12, -14, +25, -27, +38, -40).',
      ],
      types: TYPES,
      lines: this.lines.map((l) => ({ id: l.id, wall: l.wall, kind: l.kind, surf: l.surf, a: { ...(l.surf === 'wall' ? {} : { surf: l.surf }), ...l.a }, b: { ...(l.surf === 'wall' ? {} : { surf: l.surf }), ...l.b } })),
      units: units.filter((u) => this.isV4Unit(u) && !u.hidden).map((u) => this.toJsonUnit(u)).filter(Boolean),
      nodesS: this.nodesS,
    };
  }
  toJSON() { return { ...this.state, lines: deepCopy(this.lines), nodesS: this.nodesS }; }
  fromJSON(d) {
    this.state = { on: false, hint: false, colour: '#ffffff', ver: 4, ...(d ?? {}) };
    delete this.state.lines; delete this.state.nodesS;
    this.undoStack = [];
    this.setLines(d?.lines ?? [], d?.nodesS);
    if (!d) this.state.on = false;
  }
  setLines(lines, nodesS) {
    this.lines = lines.map((l) => deepCopy(l));
    this.selected = null;
    // snap columns: every vertical's s on each wall (kept even if those lines are removed later)
    if (nodesS && Object.keys(nodesS).length) this.nodesS = deepCopy(nodesS);
    else {
      const S = {};
      for (const l of this.lines) if (Math.abs(l.a.s - l.b.s) < 0.01) (S[l.wall] ??= new Set()).add(r2(l.a.s));
      this.nodesS = Object.fromEntries(Object.entries(S).map(([k, v]) => [k, [...v].sort((a, b) => a - b)]));
    }
    this.build();
  }
  set(p) { Object.assign(this.state, p); this.applyVisibility(); this.colourise(); }
  applyVisibility() { this.group.visible = !!this.state.on; }

  // ------------------------------------------------------------------ geometry of the lines
  ends(l) { return [[l.a.s, this.yOf(l.surf, l.a)], [l.b.s, this.yOf(l.surf, l.b)]]; }
  lenCm(l) { const [p, q] = this.ends(l); return Math.hypot(q[0] - p[0], q[1] - p[1]); }
  readout() {
    const m = { wall: 0, ceiling: 0, floor: 0 };
    for (const l of this.lines) m[l.surf] = (m[l.surf] ?? 0) + this.lenCm(l) / 100;
    return { ...m, total: m.wall + m.ceiling + m.floor, n: this.lines.length };
  }
  // world boxes of one line (split at wall bends): [{pos, X, Y, Z, len}]
  boxesOf(l) {
    const [p, q] = this.ends(l);
    const w = this.room.wall(l.wall), out = [];
    // split points along s at the segment boundaries
    const cuts = [0, 1];
    if (Math.abs(q[0] - p[0]) > 1e-6) for (const g of w.segs.slice(1)) { const t = (g.s0 - p[0]) / (q[0] - p[0]); if (t > 1e-6 && t < 1 - 1e-6) cuts.push(t); }
    cuts.sort((a, b) => a - b);
    const off = W_CM / 2 + 0.05;
    for (let i = 0; i < cuts.length - 1; i++) {
      const t0 = cuts[i], t1 = cuts[i + 1];
      const A = [p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0], B = [p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1];
      // nudge the ends a hair into the piece so planOf picks the right segment
      const eps = 1e-4, Ae = [A[0] + (B[0] - A[0]) * eps, A[1] + (B[1] - A[1]) * eps], Be = [B[0] + (A[0] - B[0]) * eps, B[1] + (A[1] - B[1]) * eps];
      const wa = this.world(l.wall, l.surf, Ae[0], Ae[1], off), wb = this.world(l.wall, l.surf, Be[0], Be[1], off);
      const X = wb.clone().sub(wa); const len = X.length(); if (len < 1e-6) continue; X.normalize();
      const mid = this.planOf(l.wall, (A[0] + B[0]) / 2);
      const Z = l.surf === 'wall' ? new THREE.Vector3(mid.n[0], 0, mid.n[1]) : new THREE.Vector3(0, l.surf === 'floor' ? 1 : -1, 0);
      const Y = new THREE.Vector3().crossVectors(Z, X).normalize();
      out.push({ pos: wa.clone().add(wb).multiplyScalar(0.5), X, Y, Z, len: len / CM });
    }
    return out;
  }
  boxMatrix(b, extra = W_CM, M = new THREE.Matrix4()) {
    M.makeBasis(b.X, b.Y, b.Z).setPosition(b.pos);
    return M.multiply(new THREE.Matrix4().makeScale((b.len + extra) * CM, W_CM * CM, W_CM * CM));
  }
  build() {
    if (this.mesh) { this.group.remove(this.mesh); this.mesh.dispose(); }
    const items = [];
    this.lines.forEach((l, li) => { for (const b of this.boxesOf(l)) items.push([li, b]); });
    const m = new THREE.InstancedMesh(this.box, this.mat, Math.max(1, items.length));
    m.name = 'v4channels'; m.count = items.length; m.castShadow = true; m.receiveShadow = true;
    this.instLine = [];
    const M = new THREE.Matrix4();
    items.forEach(([li, b], i) => { m.setMatrixAt(i, this.boxMatrix(b, W_CM, M)); this.instLine[i] = li; });
    m.instanceMatrix.needsUpdate = true;
    m.computeBoundingSphere(); m.computeBoundingBox?.();
    this.mesh = m;
    this.group.add(m);
    // 3D segments for picking by distance
    this.seg3 = this.lines.map((l) => { const [p, q] = this.ends(l); return [this.world(l.wall, l.surf, p[0], p[1], W_CM / 2), this.world(l.wall, l.surf, q[0], q[1], W_CM / 2)]; });
    this.colourise();
    this.applyVisibility();
  }
  colourise() {
    if (!this.mesh) return;
    const base = new THREE.Color(this.state.colour ?? '#ffffff'), dark = new THREE.Color(0x8c8c8c), sel = new THREE.Color(0xff8a3d);
    for (let i = 0; i < this.mesh.count; i++) {
      const l = this.lines[this.instLine[i]];
      this.mesh.setColorAt(i, l.id === this.selected ? sel : this.state.hint && DARK.has(l.kind) ? dark : base);
    }
    if (this.mesh.instanceColor) this.mesh.instanceColor.needsUpdate = true;
  }
  select(id) { this.selected = id; this.colourise(); }

  // ------------------------------------------------------------------ picking
  // nearest line to a world point (same surface kind), within tolCm
  nearestLine(wp, surf, tolCm = 12) {
    let best = null;
    const ab = new THREE.Vector3(), ap = new THREE.Vector3();
    this.lines.forEach((l, i) => {
      if (surf && l.surf !== surf) return;
      const [A, B] = this.seg3[i];
      ab.subVectors(B, A); ap.subVectors(wp, A);
      const t = Math.max(0, Math.min(1, ap.dot(ab) / Math.max(1e-12, ab.lengthSq())));
      const d = ap.sub(ab.multiplyScalar(t)).length() / CM;
      if (d < tolCm && (!best || d < best.d)) best = { l, d };
    });
    return best?.l ?? null;
  }
  lineById(id) { return this.lines.find((l) => l.id === id); }
  // where on the line (unfolded) is the world point
  paramOn(l, wp) {
    const i = this.lines.indexOf(l), [A, B] = this.seg3[i];
    const ab = B.clone().sub(A);
    return Math.max(0, Math.min(1, wp.clone().sub(A).dot(ab) / Math.max(1e-12, ab.lengthSq())));
  }

  // ------------------------------------------------------------------ snapping for new channels
  rowsY(wall, surf) {
    const H = this.H, out = new Set();
    if (surf === 'wall') { out.add(0); out.add(H); for (let k = 0; HB + HM * k <= H + 1e-6; k++) out.add(HB + HM * k); }
    else if (surf === 'floor') { out.add(0); for (let k = 1; k <= 4; k++) out.add(HB - HM * k); }
    else { out.add(H); out.add(H + 80); for (let k = 1; HB + HM * k <= H + 300; k++) if (HB + HM * k > H) out.add(HB + HM * k); }
    for (const l of this.lines) if (l.wall === wall && l.surf === surf) for (const [, y] of this.ends(l)) out.add(r2(y));
    return [...out].sort((a, b) => a - b);
  }
  colsS(wall) {
    const L = this.room.wall(wall).length;
    const out = new Set([0, r2(L), ...(this.nodesS[wall] ?? [])]);
    for (const l of this.lines) if (l.wall === wall) for (const [s] of this.ends(l)) out.add(r2(s));
    return [...out].sort((a, b) => a - b);
  }
  snap(wall, surf, s, y, from = null) {
    const near = (arr, v) => arr.reduce((b, x) => (Math.abs(x - v) < Math.abs(b - v) ? x : b), arr[0]);
    let S = near(this.colsS(wall), s), Y = near(this.rowsY(wall, surf), y);
    if (from) { if (Math.abs(S - from[0]) >= Math.abs(Y - from[1])) Y = from[1]; else S = from[0]; }
    return [S, Y];
  }
  // a surface hit (from main.js) -> {wall, surf, s, y} in an unfolded frame (wallHint keeps the first point's wall)
  frameOfHit(hit, wallHint = null) {
    const x = hit.point.x / CM, z = hit.point.z / CM;
    if (hit.surf === 'wall') {
      const c = this.wallCoords(hit.wall, x, z);
      return { wall: hit.wall, surf: 'wall', s: c.s, y: hit.point.y / CM };
    }
    let wall = wallHint;
    if (!wall) { const nw = this.nearestWall(x, z); if (!nw) return null; wall = nw.wall; }
    const c = this.wallCoords(wall, x, z);
    return { wall, surf: hit.surf, s: c.s, y: hit.surf === 'floor' ? -c.d : this.H + c.d };
  }
  setPreview(a, b, wall, surf) {
    if (!a) { this.preview.visible = false; this.node.visible = false; return; }
    this.node.visible = true;
    this.world(wall, surf, (b ?? a)[0], (b ?? a)[1], W_CM / 2, this.node.position);
    if (!b || Math.hypot(b[0] - a[0], b[1] - a[1]) < 0.5) { this.preview.visible = false; return; }
    const bx = this.boxesOf({ wall, surf, a: this.pOf(surf, ...a), b: this.pOf(surf, ...b) })[0];
    if (!bx) { this.preview.visible = false; return; }
    this.boxMatrix(bx, W_CM + 0.2, this.preview.matrix);
    this.preview.matrixAutoUpdate = false;
    this.preview.visible = true;
  }

  // ------------------------------------------------------------------ edits (with undo)
  snapshot() { return { lines: deepCopy(this.lines), units: deepCopy(this.units.units) }; }
  pushUndo() { this.undoStack.push(this.snapshot()); if (this.undoStack.length > 200) this.undoStack.shift(); }
  undo() {
    const s = this.undoStack.pop();
    if (!s) return null;
    this.lines = s.lines; this.selected = null; this.build();
    return s.units;
  }
  addLine(wall, surf, a, b, kind = 'n') {
    const l = { id: this.newId(), wall, kind, surf, a: this.pOf(surf, ...a), b: this.pOf(surf, ...b) };
    this.lines.push(l); this.build();
    return l;
  }
  removeLine(id) {
    const n = this.lines.length;
    this.lines = this.lines.filter((l) => l.id !== id);
    if (this.selected === id) this.selected = null;
    if (this.lines.length !== n) this.build();
    return this.lines.length !== n;
  }

  // ------------------------------------------------------------------ units on the channels
  // the piece of line l between its neighbouring crossings (same wall + surface) that contains parameter t (0..1)
  pieceOf(l, t) {
    const [p, q] = this.ends(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const dv = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
    const ts = [0, L];
    for (const o of this.lines) {
      if (o === l || o.wall !== l.wall || o.surf !== l.surf) continue;
      const [a, b] = this.ends(o);
      const ev = [b[0] - a[0], b[1] - a[1]];
      const den = dv[0] * ev[1] - dv[1] * ev[0];
      if (Math.abs(den) < 1e-9) continue;
      const rx = a[0] - p[0], ry = a[1] - p[1];
      const tl = (rx * ev[1] - ry * ev[0]) / den, to = (rx * dv[1] - ry * dv[0]) / den;
      if (tl > 0.5 && tl < L - 0.5 && to >= -1e-6 && to <= 1 + 1e-6) ts.push(tl);
    }
    ts.sort((a, b) => a - b);
    const x = t * L;
    let i = 0; while (i < ts.length - 2 && x > ts[i + 1]) i++;
    const m = (ts[i] + ts[i + 1]) / 2;
    return { foot: [p[0] + dv[0] * m, p[1] + dv[1] * m], dv, len: ts[i + 1] - ts[i] };
  }
  // seat a unit on line l at the piece containing t, keeping axis `ax` as well as the 7 types allow (or a forced tilt)
  seat(u, l, t, ax, forceTilt = null) {
    if (this.cont) return this.seatAt(u, l, t, ax, forceTilt);
    const { foot, dv } = this.pieceOf(l, t);
    let n = [-dv[1], dv[0]];
    const a0 = Math.atan2(ax[1], ax[0]) / D2R;
    let diff = wrap180(a0 - Math.atan2(n[1], n[0]) / D2R);
    if (Math.abs(diff) > 90) { n = [-n[0], -n[1]]; diff = wrap180(diff - 180); }
    const tilt = forceTilt ?? TYPES.reduce((b, x) => (Math.abs(diff - x) < Math.abs(diff - b) ? x : b), 0);
    const an = Math.atan2(n[1], n[0]) + tilt * D2R, axn = [Math.cos(an), Math.sin(an)];
    u.tilt = tilt; u.lk = l.kind;
    return this.setUnitFrame(u, l.wall, l.surf, [foot[0] - axn[0] * CH, foot[1] - axn[1] * CH], axn);
  }
  // Version 5: the unit is centred where the channel was clicked / dragged (anywhere along it, kept 6 cm inside the
  // ends); tilt = forced, else the unit's own angle to the channel clamped to +-TMAX
  seatAt(u, l, t, ax, forceTilt = null) {
    const [p, q] = this.ends(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    const dv = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
    const x = L > 12 ? Math.max(6, Math.min(L - 6, t * L)) : L / 2;
    const foot = [p[0] + dv[0] * x, p[1] + dv[1] * x];
    let n = [-dv[1], dv[0]];
    const a0 = Math.atan2(ax[1], ax[0]) / D2R;
    let diff = wrap180(a0 - Math.atan2(n[1], n[0]) / D2R);
    if (Math.abs(diff) > 90) { n = [-n[0], -n[1]]; diff = wrap180(diff - 180); }
    const tilt = Math.max(-TMAX, Math.min(TMAX, forceTilt ?? r2(diff)));
    const an = Math.atan2(n[1], n[0]) + tilt * D2R, axn = [Math.cos(an), Math.sin(an)];
    u.tilt = tilt; u.lk = l.kind;
    return this.setUnitFrame(u, l.wall, l.surf, [foot[0] - axn[0] * CH, foot[1] - axn[1] * CH], axn);
  }
  // Version 5: R / shift-R turn the unit `deg` degrees about its crossing point, clamped to +-TMAX vs the channel
  rotateTilt(u, deg) {
    const f = this.unitFrame(u); if (!f) return false;
    const foot = [f.c[0] + f.ax[0] * CH, f.c[1] + f.ax[1] * CH];
    const an0 = Math.atan2(f.ax[1], f.ax[0]) - (u.tilt ?? 0) * D2R;
    const t = Math.max(-TMAX, Math.min(TMAX, Math.round(((u.tilt ?? 0) + deg) * 100) / 100));
    const an = an0 + t * D2R, axn = [Math.cos(an), Math.sin(an)];
    u.tilt = t;
    this.setUnitFrame(u, f.wall, f.surf, [foot[0] - axn[0] * CH, foot[1] - axn[1] * CH], axn);
    return true;
  }
  tiltStats(units) {
    const vs = units.filter((u) => this.isV4Unit(u) && !u.hidden), T = vs.map((u) => Math.abs(u.tilt));
    return { n: T.length, min: T.length ? Math.min(...T) : 0, max: T.length ? Math.max(...T) : 0, mean: T.length ? T.reduce((a, b) => a + b, 0) / T.length : 0,
      over: vs.filter((u) => Math.abs(u.tilt) > TMAX + 1e-6).map((u) => u.id) };
  }
  // R / shift-R: next / previous printed type about the same crossing point; F: tip to the other side (same type)
  stepType(u, dir) {
    const f = this.unitFrame(u); if (!f) return false;
    const foot = [f.c[0] + f.ax[0] * CH, f.c[1] + f.ax[1] * CH];
    const an0 = Math.atan2(f.ax[1], f.ax[0]) - (u.tilt ?? 0) * D2R; // the channel normal on the tip side
    const k = TYPES_SORTED.indexOf(u.tilt ?? 0);
    const t = TYPES_SORTED[(Math.max(0, k) + dir + TYPES_SORTED.length) % TYPES_SORTED.length];
    const an = an0 + t * D2R, axn = [Math.cos(an), Math.sin(an)];
    u.tilt = t;
    this.setUnitFrame(u, f.wall, f.surf, [foot[0] - axn[0] * CH, foot[1] - axn[1] * CH], axn);
    return true;
  }
  flip(u) {
    const f = this.unitFrame(u); if (!f) return false;
    const foot = [f.c[0] + f.ax[0] * CH, f.c[1] + f.ax[1] * CH], axn = [-f.ax[0], -f.ax[1]];
    this.setUnitFrame(u, f.wall, f.surf, [foot[0] - axn[0] * CH, foot[1] - axn[1] * CH], axn);
    return true;
  }
  typeCounts(units) {
    const c = Object.fromEntries(TYPES_SORTED.map((t) => [t, 0]));
    let n = 0;
    for (const u of units) if (this.isV4Unit(u) && !u.hidden) { c[u.tilt] = (c[u.tilt] ?? 0) + 1; n++; }
    return { by: c, n };
  }

  // printed stubs: 17x17, ~20 mm out of each straight side, along the channel through the unit at its type angle
  buildStubs() {
    const U = this.units, sides = U.geos ? U.coverSides() : null;
    let k = 0;
    if (sides && this.state.on && !this.cont) {
      const M = new THREE.Matrix4(), L = new THREE.Matrix4(), S = new THREE.Matrix4();
      U.units.forEach((u) => {
        if (!this.isV4Unit(u) || u.hidden) return;
        const f = this.unitFrame(u); if (!f) return;
        const sg = f.surf === 'wall' ? this.sg(f.wall) : 1;
        const tau = sg * u.tilt * D2R;
        const dv = [Math.cos(tau), -Math.sin(tau)], p0 = [0, CH];
        U.unitMatrix(u, M);
        for (const [a, b] of sides) {
          const hit = cross2(p0, dv, a, b);
          if (!hit) continue;
          const out = Math.sign(hit.t) || 1, len = 2.4;
          const c = [p0[0] + dv[0] * (hit.t + out * (len / 2 - 0.4)), p0[1] + dv[1] * (hit.t + out * (len / 2 - 0.4))];
          L.makeRotationZ(Math.atan2(dv[1], dv[0])).setPosition(c[0] * CM, c[1] * CM, (W_CM / 2 + 0.02) * CM);
          S.makeScale(len * CM, (W_CM + 0.25) * CM, (W_CM + 0.25) * CM);
          this.stubs.setMatrixAt(k++, M.clone().multiply(L).multiply(S));
        }
      });
    }
    this.stubs.count = k;
    this.stubs.instanceMatrix.needsUpdate = true;
    this.stubs.computeBoundingSphere();
  }

  // ------------------------------------------------------------------ check: does a channel pass through both straight
  // sides of the REAL cover outline of every unit? The two long edges of the GLB cover hull go through the unit's
  // instance matrix, into the unit's wall frame (unfolded), and are intersected with every line on that surface.
  check(units = this.units.units) {
    const U = this.units, sides = U.coverSides(), M = new THREE.Matrix4(), v = new THREE.Vector3();
    const out = [];
    for (const u of units) {
      if (!this.isV4Unit(u) || u.hidden) continue;
      const f = this.unitFrame(u);
      U.unitMatrix(u, M);
      const to2 = (p) => {
        v.set(p[0] / 100, p[1] / 100, 0).applyMatrix4(M);
        const c = this.wallCoords(f.wall, v.x / CM, v.z / CM);
        return [c.s, f.surf === 'wall' ? v.y / CM : f.surf === 'floor' ? -c.d : this.H + c.d];
      };
      const S2 = sides.map(([a, b]) => [to2(a), to2(b)]);
      let best = null;
      for (const l of this.lines) {
        if (l.wall !== f.wall || l.surf !== f.surf) continue;
        const [p, q] = this.ends(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]);
        const dv = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
        const hs = S2.map(([a, b]) => cross2(p, dv, a, b));
        if (hs.some((h) => !h)) continue;
        const onSeg = hs.every((h) => h.t >= -0.01 && h.t <= L + 0.01);
        // mm from the side middle, and mm of side left past the channel on the short end
        const sd = hs.map((h, i) => { const sl = Math.hypot(S2[i][1][0] - S2[i][0][0], S2[i][1][1] - S2[i][0][1]); return { offMm: +((h.s - 0.5) * sl * 10).toFixed(1), endMm: +(Math.min(h.s, 1 - h.s) * sl * 10).toFixed(1) }; });
        // the angle the line really makes with square-to-the-unit axis (from the geometry, not the stored tilt)
        const nn = [-dv[1], dv[0]];
        const realTilt = +wrap90(Math.atan2(f.ax[1], f.ax[0]) / D2R - Math.atan2(nn[1], nn[0]) / D2R).toFixed(2);
        const rec = { line: l.id, kind: l.kind, onSeg, sides: sd, minEndMm: Math.min(...sd.map((x) => x.endMm)), realTilt };
        rec.band = !this.cont || Math.abs(realTilt) <= TMAX + 0.05;
        if (onSeg && (!best || rec.band > best.band || (rec.band === best.band && rec.minEndMm > best.minEndMm))) best = rec;
      }
      // Version 5: the crossing line must also run inside the v9 band (within +-TMAX of square to the unit)
      const inBand = !!best && best.band;
      out.push({ id: u.id, wall: f.wall, surf: f.surf, tilt: u.tilt, ok: !!best && best.minEndMm >= W_CM * 10 / 2 && inBand, inBand, ...(best ?? { line: null }) });
    }
    return { n: out.length, bad: out.filter((r) => !r.ok).map((r) => r.id), minEndMm: out.length ? Math.min(...out.map((r) => r.minEndMm ?? -1)) : null, units: out };
  }
}

// the v4 walls in order (the generator's ORDER; W-window carries no squares)
export const G_ORDER = ['W-chamfer', 'N-west', 'N-east', 'E', 'S-west', 'W-south', 'W-north', 'W-window'];

// intersect the infinite line p + t dv with the segment a-b: {t (along the line), s (0..1 along a-b)} or null
function cross2(p, dv, a, b) {
  const e = [b[0] - a[0], b[1] - a[1]];
  const den = dv[0] * e[1] - dv[1] * e[0];
  if (Math.abs(den) < 1e-12) return null;
  const rx = a[0] - p[0], ry = a[1] - p[1];
  const t = (rx * e[1] - ry * e[0]) / den, s = (rx * dv[1] - ry * dv[0]) / den;
  return s >= 0 && s <= 1 ? { t, s } : null;
}
