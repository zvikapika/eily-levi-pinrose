// Sponge grid "B" in 3D: white PVC channels on the walls (thick 30x17 on the 110 cm lines, thin 17x17 on the 36.67 cm
// lines), floor channels drawn by hand, and "rule B" seating of the units on the channels (see sponge_geom.js).
import * as THREE from 'three';
import { CM } from './room.js';
import * as G from './sponge_geom.js';

export const SPONGE_DEFAULTS = { on: true, thick: true, thin: true, colour: '#ffffff', floorSnap: false, band: 40 };

export class Sponge {
  constructor(room) {
    this.room = room;
    this.state = { ...SPONGE_DEFAULTS };
    this.floorLines = []; // {id, a:[x, y], b:[x, y], kind: 'thick' | 'thin'}  (plan cm)
    this.selectedLine = null;
    this.wallLen = {};
    for (const id of G.ORDER) this.wallLen[id] = room.wall(id)?.length ?? 0;
    ({ off: this.off, acc: this.acc } = G.wallOffsets(this.wallLen));
    this.group = new THREE.Group();
    this.group.name = 'sponge';
    this.mat = new THREE.MeshStandardMaterial({ color: this.state.colour, roughness: 0.45 });
    this.selMat = new THREE.MeshStandardMaterial({ color: 0xff8a3d, roughness: 0.45 });
    this.prevMat = new THREE.MeshBasicMaterial({ color: 0xff8a3d, transparent: true, opacity: 0.7 });
    this.box = new THREE.BoxGeometry(1, 1, 1);
    this.wallGroup = new THREE.Group();
    this.floorGroup = new THREE.Group();
    this.group.add(this.wallGroup, this.floorGroup);
    G.tiltCanon(this.state.band);
    this.build();
  }

  windows() { return this.room.features.filter((f) => f.type === 'window'); }
  pieces() { return (this._pieces ??= G.wallPieces(this.wallLen, this.windows())); }

  // ------------------------------------------------------------ wall channels (two instanced meshes)
  build() {
    this._pieces = null;
    for (const c of [...this.wallGroup.children]) { this.wallGroup.remove(c); c.dispose?.(); }
    const P = this.pieces();
    const mk = (list, [wMm, dMm], name) => {
      const m = new THREE.InstancedMesh(this.box, this.mat, Math.max(1, list.length));
      m.name = name; m.count = list.length; m.castShadow = true; m.receiveShadow = true;
      const w = wMm / 10, d = dMm / 10 * (name === 'thin' ? 0.99 : 1); // thin a hair lower: no z-fighting at the crossings
      const M4 = new THREE.Matrix4(), S = new THREE.Matrix4();
      list.forEach((p, i) => {
        const wall = this.room.wall(p.wall);
        const hor = Math.abs(p.a[1] - p.b[1]) < 1e-9;
        const sm = (p.a[0] + p.b[0]) / 2, hm = (p.a[1] + p.b[1]) / 2, len = Math.hypot(p.b[0] - p.a[0], p.b[1] - p.a[1]);
        const q = this.room.pointAt(wall, sm);
        const X = new THREE.Vector3(q.u[0], 0, q.u[1]), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(q.n[0], 0, q.n[1]);
        M4.makeBasis(X, Y, Z).setPosition((q.x + q.n[0] * (d / 2 + 0.05)) * CM, hm * CM, (q.y + q.n[1] * (d / 2 + 0.05)) * CM);
        S.makeScale((hor ? len + w : w) * CM, (hor ? w : len + w) * CM, d * CM);
        m.setMatrixAt(i, M4.multiply(S));
      });
      m.instanceMatrix.needsUpdate = true;
      m.computeBoundingSphere?.();
      return m;
    };
    this.thickMesh = mk(P.filter((p) => p.thick), G.THICK_MM, 'thick');
    this.thinMesh = mk(P.filter((p) => !p.thick), G.THIN_MM, 'thin');
    this.wallGroup.add(this.thickMesh, this.thinMesh);
    this.buildFloor();
    this.applyVisibility();
  }
  applyVisibility() {
    const s = this.state;
    this.wallGroup.visible = s.on;
    this.thickMesh.visible = s.thick;
    this.thinMesh.visible = s.thin;
    for (const m of this.floorMeshes ?? []) m.visible = s[m.userData.kind];
    if (this.floorGrid) this.floorGrid.visible = s.floorSnap;
    this.mat.color.set(s.colour);
  }
  set(p) { Object.assign(this.state, p); this.applyVisibility(); }

  // ------------------------------------------------------------ floor channels + floor grid overlay
  floorLineMesh(l, mat) {
    const [wMm, dMm] = l.kind === 'thick' ? G.THICK_MM : G.THIN_MM;
    const w = wMm / 10, d = dMm / 10;
    const dx = l.b[0] - l.a[0], dy = l.b[1] - l.a[1], len = Math.hypot(dx, dy);
    if (len < 0.1) return null;
    const m = new THREE.Mesh(this.box, mat);
    m.position.set(((l.a[0] + l.b[0]) / 2) * CM, (d / 2) * CM + 0.0005, ((l.a[1] + l.b[1]) / 2) * CM);
    m.rotation.y = Math.atan2(-dy, dx);
    m.scale.set((len + w) * CM, d * CM, w * CM);
    m.castShadow = true; m.receiveShadow = true;
    m.userData = { floorLine: l.id, kind: l.kind };
    return m;
  }
  buildFloor() {
    for (const c of [...this.floorGroup.children]) { this.floorGroup.remove(c); if (c.isLineSegments) c.geometry.dispose(); }
    this.floorMeshes = [];
    for (const l of this.floorLines) {
      const m = this.floorLineMesh(l, l.id === this.selectedLine ? this.selMat : this.mat);
      if (m) { this.floorGroup.add(m); this.floorMeshes.push(m); }
    }
    // the floor sponge grid (snap targets), drawn as thin lines on the floor
    const b = this.room.bounds(), pts = [], cols = [];
    const c1 = new THREE.Color(0x1a3a6a), c2 = new THREE.Color(0x5a7ab0);
    for (const e of G.floorGridLines(b.minX, b.maxX, -b.maxY, -b.minY)) {
      const [p, q] = G.segEnds(e.s, 0);
      const mx = (p[0] + q[0]) / 2, my = -(p[1] + q[1]) / 2;
      if (!this.room.insideFloor(mx, my)) continue;
      pts.push(p[0] * CM, 0.003, -p[1] * CM, q[0] * CM, 0.003, -q[1] * CM);
      const c = e.thick ? c1 : c2; cols.push(c.r, c.g, c.b, c.r, c.g, c.b);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pts, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(cols, 3));
    this.floorGrid = new THREE.LineSegments(g, new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, opacity: 0.8 }));
    this.floorGroup.add(this.floorGrid);
    this.setPreview(this.preview);
    this.applyVisibility();
  }
  setPreview(l) {
    this.preview = l;
    if (this.previewMesh) { this.floorGroup.remove(this.previewMesh); this.previewMesh = null; }
    if (!l) return;
    const m = this.floorLineMesh(l, this.prevMat);
    if (m) { this.previewMesh = m; this.floorGroup.add(m); }
  }
  newLineId() { return 'F' + String(1 + Math.max(0, ...this.floorLines.map((l) => +String(l.id).replace(/\D/g, '') || 0))).padStart(3, '0'); }
  addFloorLine(a, b, kind) {
    const l = { id: this.newLineId(), a: a.map((v) => Math.round(v * 10) / 10), b: b.map((v) => Math.round(v * 10) / 10), kind };
    this.floorLines.push(l);
    this.buildFloor();
    return l;
  }
  removeFloorLine(id) { this.floorLines = this.floorLines.filter((l) => l.id !== id); if (this.selectedLine === id) this.selectedLine = null; this.buildFloor(); }
  selectFloorLine(id) { this.selectedLine = id; this.buildFloor(); }
  // plan point -> snapped to the floor module (36.67 cm lattice) when floor snap is on
  snapFloor([x, y]) {
    if (!this.state.floorSnap) return [x, y];
    return [Math.round(x / G.M) * G.M, Math.round(y / G.M) * G.M];
  }

  // ------------------------------------------------------------ readout
  readout() {
    const L = G.lengthsCm(this.pieces());
    const per = {};
    for (const w of G.ORDER) per[w] = { thick: (L.per[w]?.thick ?? 0) / 100, thin: (L.per[w]?.thin ?? 0) / 100 };
    const fl = { thick: 0, thin: 0 };
    for (const l of this.floorLines) fl[l.kind] += Math.hypot(l.b[0] - l.a[0], l.b[1] - l.a[1]) / 100;
    per.FLOOR = fl;
    const thick = L.thick / 100 + fl.thick, thin = L.thin / 100 + fl.thin;
    const bars = (m) => Math.ceil((m * 1.1) / 2);
    return { per, thick, thin, thickWaste: thick * 1.1, thinWaste: thin * 1.1, thickBars: bars(thick), thinBars: bars(thin), wallThick: L.thick / 100, wallThin: L.thin / 100 };
  }

  // ------------------------------------------------------------ seating (rule B)
  // wall unit -> its global grid point (g, y) / axis angle
  gOf(u) { return [this.off[u.wall] + u.s, u.h]; }
  wallAtG(g) {
    for (let i = 0; i < G.ORDER.length; i++) {
      const w = G.ORDER[i], o = this.off[w], L = this.wallLen[w];
      if (g < o + L || i === G.ORDER.length - 1) return { wall: w, s: Math.max(0, Math.min(L, g - o)) };
    }
  }
  // candidate filter: the segment must be on the walls and not in a window
  allowedWall(seg) {
    const [g, y] = G.segMid(seg);
    if (g < 0 || g > this.acc) return false;
    const { wall, s } = this.wallAtG(g);
    for (const f of this.windows()) if (f.wall === wall && Math.abs(s - f.s) < f.w / 2 && Math.abs(y - f.h) < f.hgt / 2) return false;
    return true;
  }
  allowedFloor(seg) { const [x, v] = G.segMid(seg, 0); return this.room.insideFloor(x, -v); }

  // put one unit on a segment with a side / tilt (writes wall, s, h, rot + the seat record)
  place(u, seg, side, tilt) {
    if (u.wall === 'FLOOR') {
      const p = G.seatPose(seg, side, tilt, 0);
      u.s = Math.round(p.c[0] * 100) / 100; u.h = Math.round(-p.c[1] * 100) / 100; u.rot = G.rotOfAxis(p.axis);
      u.seat = { seg: [...seg], side, tilt, floor: true };
      return;
    }
    const p = G.seatPose(seg, side, tilt);
    const q = this.wallAtG(p.c[0]);
    u.wall = q.wall; u.s = Math.round(q.s * 100) / 100; u.h = Math.round(p.c[1] * 100) / 100; u.rot = G.rotOfAxis(p.axis);
    u.seat = { seg: [...seg], side, tilt };
  }

  seatWalls(units) {
    const items = units.filter((u) => !u.hidden && this.off[u.wall] !== undefined).map((u) => ({ u, g: this.gOf(u), axis: G.axisOfRot(u.rot) }));
    const r = G.seatAll(items, { sqOf: (g) => G.sqOfWall(g[0], g[1]), big: G.bigHoleWall, allowed: (s) => this.allowedWall(s) });
    for (const p of r.placed) this.place(p.u, p.seg, p.side, p.tilt);
    return r;
  }
  seatFloor(units) {
    const items = units.filter((u) => !u.hidden && u.wall === 'FLOOR').map((u) => ({ u, g: [u.s, -u.h], axis: G.axisOfRot(u.rot) }));
    const r = G.seatAll(items, { sqOf: (g) => G.sqOfFloor(g[0], g[1]), big: G.bigHoleFloor, allowed: (s) => this.allowedFloor(s), y0: 0 });
    for (const p of r.placed) { this.place(p.u, p.seg, p.side, p.tilt); this.ensureFloorSeg(p.seg); }
    if (r.placed.length) this.buildFloor();
    return r;
  }
  // the thin channel piece a floor unit sits on (added once)
  ensureFloorSeg(seg) {
    const [p, q] = G.segEnds(seg, 0).map(([x, v]) => [Math.round(x * 10) / 10, Math.round(-v * 10) / 10]);
    const same = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]) < 0.5;
    const covered = this.floorLines.some((l) => {
      // a straight line that contains both ends
      const d = [l.b[0] - l.a[0], l.b[1] - l.a[1]], L = Math.hypot(...d);
      if (L < 1e-6) return false;
      const on = (P) => { const t = ((P[0] - l.a[0]) * d[0] + (P[1] - l.a[1]) * d[1]) / (L * L); const cx = l.a[0] + d[0] * t - P[0], cy = l.a[1] + d[1] * t - P[1]; return t > -0.01 && t < 1.01 && Math.hypot(cx, cy) < 0.5; };
      return (same(l.a, p) && same(l.b, q)) || (same(l.a, q) && same(l.b, p)) || (on(p) && on(q));
    });
    if (!covered) this.floorLines.push({ id: this.newLineId(), a: p, b: q, kind: G.isMain(seg) ? 'thick' : 'thin' });
  }

  // drag snap: the unit goes to the middle of the nearest free segment of the square under the point
  snapUnit(u, others) {
    const floor = u.wall === 'FLOOR';
    if (!floor && this.off[u.wall] === undefined) return false;
    const g = floor ? [u.s, -u.h] : this.gOf(u);
    const [ci, cj] = floor ? G.sqOfFloor(...g) : G.sqOfWall(...g);
    const y0 = floor ? 0 : G.Y0;
    const used = new Set(others.filter((o) => o !== u && o.seat && !o.hidden && !!o.seat.floor === floor).map((o) => G.segKey(o.seat.seg)));
    const cand = G.segsFor(ci, cj, floor ? G.bigHoleFloor(ci, cj) : G.bigHoleWall(ci, cj))
      .filter((s) => !used.has(G.segKey(s)) && (floor ? this.allowedFloor(s) : this.allowedWall(s)));
    if (!cand.length) return false;
    const seg = cand.reduce((b, s) => (Math.hypot(...G.segMid(s, y0).map((v, k) => v - g[k])) < Math.hypot(...G.segMid(b, y0).map((v, k) => v - g[k])) ? s : b));
    const st = u.seat && u.seat.seg[2] === seg[2] ? u.seat : { ...G.sideAndTilt(seg, G.axisOfRot(u.rot)), ...(u.seat ? { tilt: u.seat.tilt } : {}) };
    this.place(u, seg, st.side, st.tilt);
    if (floor) { this.ensureFloorSeg(seg); this.buildFloor(); }
    return true;
  }
  cycleTilt(u) { if (!u.seat) return false; const t = { 0: 20, 20: -20, '-20': 0 }[u.seat.tilt]; this.place(u, u.seat.seg, u.seat.side, t); return true; }
  flip(u) { if (!u.seat) return false; this.place(u, u.seat.seg, -u.seat.side, u.seat.tilt); return true; }

  // ------------------------------------------------------------ save / load
  toJSON() { return { ...this.state }; }
  fromJSON(d) { this.state = { ...SPONGE_DEFAULTS, ...(d ?? {}) }; this.applyVisibility(); }
  setFloorLines(list) { this.floorLines = (list ?? []).map((l) => ({ id: l.id, a: [...l.a], b: [...l.b], kind: l.kind === 'thick' ? 'thick' : 'thin' })); this.selectedLine = null; this.buildFloor(); }
}
