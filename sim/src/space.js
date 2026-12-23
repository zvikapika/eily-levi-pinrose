// Version 7: channels in free 3D space (artist, Dec 23): "build, from the right corner, the grid coming out into 3D -
// standing in the space and then collapsing to the floor".
//
// A path = a polyline of straight channel segments: {id, kind: 'thin' | 'thick', roll (deg), nodes: [[x, y, z], ...]}
// in cm: x, y = plan (same frame as room.json), z = height above the floor. Every segment is a 17x17 (thin) or 30x17
// (thick) box; `roll` turns the profile about its own axis (0 = the 30 mm face looks up on a level segment, toward plan +y
// on a vertical one). A Pinrose can sit on a segment (unit.wall = 'AIR', unit.on3d = {path, seg, t, face, a, tau}):
// its back on the channel's back face, the channel through its notches (channel point on the segment), tip at angle
// a = +-90 + tau to the segment in the face plane (the same 9 types x 2 sides as on a wall line), `face` = how far the
// Pinrose is turned about the channel (deg, 45-degree steps).
import * as THREE from 'three';
import { CM } from './room.js';
import { TYPES9_SORTED } from './v4.js';

const D2R = Math.PI / 180;
const V17_M = 7.1462;           // cm, funnel axis -> channel point (v17, all 9 types)
const UP = new THREE.Vector3(0, 1, 0);
const r1 = (v) => Math.round(v * 10) / 10;
const deep = (o) => JSON.parse(JSON.stringify(o));
// plan cm (x, y, z) -> world metres (three: X = plan x, Y = up, Z = plan y)
export const toW = (p, out = new THREE.Vector3()) => out.set(p[0] * CM, p[2] * CM, p[1] * CM);
export const fromW = (v) => [v.x / CM, v.z / CM, v.y / CM];
// the 18 tip angles on one segment: the 9 types on each side (a = +90 + tau: tip to the +side; -90 + tau: the other)
export const SEG_STATES = [90, -90].flatMap((n) => TYPES9_SORTED.map((t) => ({ a: n + t, t, side: n > 0 ? 1 : -1 }))).sort((p, q) => p.a - q.a || p.t - q.t);

export class Space {
  constructor(room) {
    this.room = room;
    this.paths = [];
    this.state = { step: 5, snap: true, angleSnap: true, kind: 'thick', roll: 0, thickW: 3.0, thinW: 1.7, depth: 1.7 };
    this.selected = null;       // {path, node} | {path, seg} | {path}
    this.group = new THREE.Group();
    this.group.name = 'space';
    this.box = new THREE.BoxGeometry(1, 1, 1);
    this.mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.45 });
    this.selMat = new THREE.MeshStandardMaterial({ color: 0xff8a3d, roughness: 0.45 });
    this.prevMat = new THREE.MeshBasicMaterial({ color: 0xff8a3d, transparent: true, opacity: 0.75 });
    this.nodeGeo = new THREE.SphereGeometry(0.022, 12, 8);
    this.nodeMat = new THREE.MeshBasicMaterial({ color: 0x2f80ed, depthTest: false, transparent: true });
    this.nodeSelMat = new THREE.MeshBasicMaterial({ color: 0xff6a00, depthTest: false, transparent: true });
    this.preview = new THREE.Mesh(this.box, this.prevMat); this.preview.visible = false; this.preview.matrixAutoUpdate = false;
    this.cursor = new THREE.Mesh(new THREE.SphereGeometry(0.03, 14, 10), new THREE.MeshBasicMaterial({ color: 0xff6a00, depthTest: false, transparent: true }));
    this.cursor.visible = false; this.cursor.renderOrder = 10;
    this.axisLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]), new THREE.LineBasicMaterial({ color: 0xff3b3b, depthTest: false }));
    this.axisLine.visible = false; this.axisLine.renderOrder = 9;
    // axis gizmo at the active node: red = x, green = y (plan), blue = z (up), 40 cm each way; the locked one bright, the others faint
    this.gizmo = new THREE.Group(); this.gizmo.visible = false; this.gizmo.renderOrder = 9;
    this.gizmoArms = [[0, 0, Math.PI / 2, 0xff3b3b], [Math.PI / 2, 0, 0, 0x2fb04f], [0, 0, 0, 0x2f80ed]].map(([rx, ry, rz, c]) => {
      const l = new THREE.Mesh(new THREE.CylinderGeometry(0.005, 0.005, 0.8, 8), new THREE.MeshBasicMaterial({ color: c, depthTest: false, transparent: true, opacity: 0.8 }));
      l.rotation.set(rx, ry, rz); l.renderOrder = 9; this.gizmo.add(l); return l;
    });
    this.group.add(this.preview, this.cursor, this.axisLine, this.gizmo);
    this.showNodes = false;
    this.build();
  }

  // ------------------------------------------------------------------ data
  newId() { return 'P' + String(1 + Math.max(0, ...this.paths.map((p) => +String(p.id).replace(/\D/g, '') || 0))).padStart(2, '0'); }
  path(id) { return this.paths.find((p) => p.id === id); }
  toJSON() { return { paths: deep(this.paths), state: { ...this.state } }; }
  fromJSON(d) {
    this.paths = deep(d?.paths ?? []);
    if (d?.state) Object.assign(this.state, d.state);
    this.selected = null;
    this.build();
  }
  segs(p) { const out = []; for (let i = 0; i + 1 < p.nodes.length; i++) out.push([p.nodes[i], p.nodes[i + 1]]); return out; }
  lenCm(a, b) { return Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]); }
  // metres per size (for the metres panel)
  lengths() {
    const m = { thin: 0, thick: 0, n: 0 };
    for (const p of this.paths) for (const [a, b] of this.segs(p)) { m[p.kind === 'thick' ? 'thick' : 'thin'] += this.lenCm(a, b) / 100; m.n++; }
    return m;
  }

  // ------------------------------------------------------------------ geometry
  // frame of a segment: X along it, Z = the face normal (the 17 mm depth direction) after the roll, Y = across (width)
  segFrame(a, b, roll = 0) {
    const A = toW(a), B = toW(b);
    const X = B.clone().sub(A); const len = X.length(); X.normalize();
    let ref = Math.abs(X.y) > 0.98 ? new THREE.Vector3(0, 0, 1) : UP.clone();
    const Z = ref.sub(X.clone().multiplyScalar(ref.dot(X))).normalize();
    if (roll) Z.applyAxisAngle(X, roll * D2R);
    const Y = new THREE.Vector3().crossVectors(Z, X).normalize();
    return { A, B, X, Y, Z, len };
  }
  dims(p) { return [p.kind === 'thick' ? this.state.thickW : this.state.thinW, this.state.depth]; }
  segMatrix(p, a, b, M = new THREE.Matrix4(), extra = null) {
    const f = this.segFrame(a, b, p.roll), [w, d] = this.dims(p);
    M.makeBasis(f.X, f.Y, f.Z).setPosition(f.A.clone().add(f.B).multiplyScalar(0.5));
    return M.multiply(new THREE.Matrix4().makeScale(f.len + (extra ?? w) * CM, w * CM, d * CM));
  }
  build() {
    for (const m of [this.mesh, this.selMesh, this.nodes]) if (m) { this.group.remove(m); m.dispose?.(); }
    const items = [], sel = [];
    this.paths.forEach((p) => this.segs(p).forEach(([a, b], i) => {
      const isSel = this.selected?.path === p.id && (this.selected.seg === i || (this.selected.seg === undefined && this.selected.node === undefined));
      (isSel ? sel : items).push([p, a, b]);
    }));
    const mk = (list, mat, name) => {
      const m = new THREE.InstancedMesh(this.box, mat, Math.max(1, list.length));
      m.count = list.length; m.name = name; m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false;
      const M = new THREE.Matrix4();
      list.forEach(([p, a, b], k) => m.setMatrixAt(k, this.segMatrix(p, a, b, M)));
      m.instanceMatrix.needsUpdate = true;
      this.group.add(m);
      return m;
    };
    this.mesh = mk(items, this.mat, 'space3d');
    this.selMesh = mk(sel, this.selMat, 'space3dSel');
    // node markers (while drawing / editing)
    const all = this.paths.flatMap((p) => p.nodes.map((n, i) => ({ p, n, i })));
    const nm = new THREE.InstancedMesh(this.nodeGeo, this.nodeMat, Math.max(1, all.length));
    nm.count = this.showNodes ? all.length : 0; nm.renderOrder = 8; nm.frustumCulled = false;
    const M = new THREE.Matrix4(), c = new THREE.Color();
    all.forEach(({ p, n, i }, k) => {
      nm.setMatrixAt(k, M.makeTranslation(toW(n)));
      nm.setColorAt(k, this.selected?.path === p.id && this.selected.node === i ? c.set(0xff6a00) : c.set(0x2f80ed));
    });
    nm.instanceMatrix.needsUpdate = true; if (nm.instanceColor) nm.instanceColor.needsUpdate = true;
    this.nodes = nm; this.group.add(nm);
  }
  setShowNodes(v) { this.showNodes = v; this.build(); }

  // ------------------------------------------------------------------ preview of the segment being drawn
  setPreview(a, b, kind = this.state.kind, roll = this.state.roll) {
    if (!a || !b || this.lenCm(a, b) < 0.5) { this.preview.visible = false; }
    else { this.segMatrix({ kind, roll }, a, b, this.preview.matrix); this.preview.visible = true; }
    if (b) { toW(b, this.cursor.position); this.cursor.visible = true; } else this.cursor.visible = false;
  }
  setGizmo(at, axis = null) {
    if (!at) { this.gizmo.visible = false; return; }
    toW(at, this.gizmo.position); this.gizmo.visible = true;
    this.gizmoArms.forEach((l, i) => { l.material.opacity = !axis ? 0.8 : ['x', 'y', 'z'][i] === axis ? 1 : 0.2; });
  }
  setAxis(from, axis) {
    this.setGizmo(from, axis);
    if (!from || !axis) { this.axisLine.visible = false; return; }
    const d = axis === 'x' ? [1, 0, 0] : axis === 'y' ? [0, 1, 0] : [0, 0, 1];
    const a = from.map((v, k) => v - d[k] * 2000), b = from.map((v, k) => v + d[k] * 2000);
    this.axisLine.geometry.setFromPoints([toW(a), toW(b)]);
    this.axisLine.material.color.set(axis === 'x' ? 0xff3b3b : axis === 'y' ? 0x2fb04f : 0x2f80ed);
    this.axisLine.visible = true;
  }

  // ------------------------------------------------------------------ snapping
  // round to the grid step (cm) when the snap is on
  q(v) { return this.state.snap && this.state.step > 0 ? Math.round(v / this.state.step) * this.state.step : r1(v); }
  // candidate next node from the last one, given the mouse ray (world) and an axis lock ('x' | 'y' | 'z' | null) or a plane
  // ('h' = level plane through the last node, 'v' = the vertical plane facing the camera)
  nextNode(last, ray, axis, plane, camDir) {
    const L = toW(last);
    if (axis) {
      const d = axis === 'x' ? new THREE.Vector3(1, 0, 0) : axis === 'y' ? new THREE.Vector3(0, 0, 1) : UP.clone();
      // closest point on the axis line to the ray
      const w0 = L.clone().sub(ray.origin), b = d.dot(ray.direction), dd = d.dot(w0), e = ray.direction.dot(w0);
      const den = 1 - b * b; if (Math.abs(den) < 1e-6) return null;
      const t = (b * e - dd) / den;
      const k = axis === 'x' ? 0 : axis === 'y' ? 1 : 2, n = [...last];
      n[k] = this.q(last[k] + t / CM);
      if (k === 2) n[2] = Math.max(0, n[2]);
      return n;
    }
    let pl;
    if (plane === 'v') { const n = camDir.clone(); n.y = 0; if (n.lengthSq() < 1e-6) n.set(0, 0, 1); n.normalize(); pl = new THREE.Plane().setFromNormalAndCoplanarPoint(n, L); }
    else pl = new THREE.Plane().setFromNormalAndCoplanarPoint(UP, L);
    const hit = ray.intersectPlane(pl, new THREE.Vector3()); if (!hit) return null;
    let p = fromW(hit), dv = [p[0] - last[0], p[1] - last[1], p[2] - last[2]], len = Math.hypot(...dv);
    if (len < 0.01) return [...last];
    if (this.state.angleSnap) {
      // direction to the nearest 45 degrees in that plane
      if (plane === 'v') {
        const hdir = [dv[0], dv[1]], hl = Math.hypot(...hdir);
        const ang = Math.round(Math.atan2(dv[2], hl) / (Math.PI / 4)) * (Math.PI / 4);
        const hu = hl > 1e-6 ? [hdir[0] / hl, hdir[1] / hl] : [1, 0];
        dv = [hu[0] * Math.cos(ang), hu[1] * Math.cos(ang), Math.sin(ang)];
      } else {
        const ang = Math.round(Math.atan2(dv[1], dv[0]) / (Math.PI / 4)) * (Math.PI / 4);
        dv = [Math.cos(ang), Math.sin(ang), 0];
      }
      const l2 = this.q(len);
      p = [last[0] + dv[0] * l2, last[1] + dv[1] * l2, last[2] + dv[2] * l2].map(r1);
    } else p = p.map((v) => this.q(v));
    p[2] = Math.max(0, p[2]);
    return p;
  }
  // every node of the 3D paths (for snapping): [{p, path, node}]
  pathNodes() { return this.paths.flatMap((pa) => pa.nodes.map((n, i) => ({ p: n, path: pa.id, node: i }))); }

  // ------------------------------------------------------------------ edits
  addPath(nodes, kind = this.state.kind, roll = this.state.roll) {
    const p = { id: this.newId(), kind, roll, nodes: nodes.map((n) => n.map(r1)) };
    this.paths.push(p); this.build();
    return p;
  }
  moveNode(id, i, n) { const p = this.path(id); if (!p) return; p.nodes[i] = n.map(r1); this.build(); }
  // delete a node: the path closes over it (2 nodes left -> 1 segment; fewer -> the path goes)
  deleteNode(id, i) {
    const p = this.path(id); if (!p) return;
    p.nodes.splice(i, 1);
    if (p.nodes.length < 2) this.paths = this.paths.filter((x) => x !== p);
    this.selected = null; this.build();
  }
  // delete a segment: the path splits in two (pieces of one node are dropped)
  deleteSeg(id, i) {
    const p = this.path(id); if (!p) return;
    const A = p.nodes.slice(0, i + 1), B = p.nodes.slice(i + 1);
    const k = this.paths.indexOf(p);
    const repl = [], ids = { a: null, b: null };
    if (A.length >= 2) { repl.push({ ...p, nodes: A }); ids.a = p.id; }
    if (B.length >= 2) { ids.b = repl.length ? this.newIdAfter(p.id) : p.id; repl.push({ ...p, id: ids.b, nodes: B }); }
    this.paths.splice(k, 1, ...repl);
    this.selected = null; this.build();
    return ids;
  }
  newIdAfter() { return 'P' + String(1 + Math.max(0, ...this.paths.map((p) => +String(p.id).replace(/\D/g, '') || 0))).padStart(2, '0'); }
  // split a segment in the middle (a new node to bend / branch from)
  splitSeg(id, i) {
    const p = this.path(id); if (!p) return null;
    const a = p.nodes[i], b = p.nodes[i + 1], m = a.map((v, k) => r1((v + b[k]) / 2));
    p.nodes.splice(i + 1, 0, m);
    this.selected = { path: id, node: i + 1 }; this.build();
    return m;
  }
  deletePath(id) { this.paths = this.paths.filter((p) => p.id !== id); this.selected = null; this.build(); }
  // copy a path (or several), moved by off [dx, dy, dz] cm
  duplicate(ids, off = [50, 0, 0]) {
    const out = [];
    for (const id of ids) {
      const p = this.path(id); if (!p) continue;
      const c = { ...deep(p), id: this.newId(), nodes: p.nodes.map((n) => n.map((v, k) => r1(v + off[k]))) };
      this.paths.push(c); out.push(c);
    }
    this.build();
    return out;
  }
  // move paths (or one segment = its 2 nodes) by off [dx, dy, dz] cm; heights stay >= 0
  translate(ids, off, seg = null) {
    const mv = (n) => n.map((v, k) => r1(k === 2 ? Math.max(0, v + off[k]) : v + off[k]));
    for (const id of ids) {
      const p = this.path(id); if (!p) continue;
      if (seg !== null && ids.length === 1) { p.nodes[seg] = mv(p.nodes[seg]); p.nodes[seg + 1] = mv(p.nodes[seg + 1]); }
      else p.nodes = p.nodes.map(mv);
    }
    this.build();
  }
  // mirror paths in a vertical plane: axis 'x' = across x = c (left <-> right), 'y' = across y = c; c = their middle
  // ('z' = upside down about height c)
  mirror(ids, axis = 'x', copy = true, c = null) {
    const ps = ids.map((id) => this.path(id)).filter(Boolean); if (!ps.length) return [];
    const k = axis === 'x' ? 0 : axis === 'y' ? 1 : 2;
    const vals = ps.flatMap((p) => p.nodes.map((n) => n[k]));
    const cc = c ?? (Math.min(...vals) + Math.max(...vals)) / 2;
    const out = [];
    for (const p of ps) {
      const nodes = p.nodes.map((n) => { const m = [...n]; m[k] = r1(2 * cc - n[k]); if (k === 2) m[2] = Math.max(0, m[2]); return m; });
      if (copy) { const q = { ...deep(p), id: this.newId(), nodes }; this.paths.push(q); out.push(q); }
      else { p.nodes = nodes; out.push(p); }
    }
    this.build();
    return out;
  }
  // the whole connected structure a path belongs to (paths sharing a node, within 1 cm)
  structureOf(id) {
    const seen = new Set([id]), q = [id];
    while (q.length) {
      const p = this.path(q.pop());
      for (const o of this.paths) {
        if (seen.has(o.id)) continue;
        if (o.nodes.some((n) => p.nodes.some((m) => this.lenCm(n, m) < 1) || this.segs(p).some(([a, b]) => distToSeg(n, a, b) < 1)) ||
          p.nodes.some((n) => this.segs(o).some(([a, b]) => distToSeg(n, a, b) < 1))) { seen.add(o.id); q.push(o.id); }
      }
    }
    return [...seen];
  }

  // ------------------------------------------------------------------ picking (screen space)
  // nearest node / segment to screen point (px) within tol: {path, node} | {path, seg, t}
  pick(cam, rect, x, y, tol = 10, nodesFirst = true) {
    const sp = (p) => { const v = toW(p).project(cam); return v.z > 1 ? null : [((v.x + 1) / 2) * rect.width + rect.left, ((1 - v.y) / 2) * rect.height + rect.top]; };
    let best = null;
    if (nodesFirst) for (const p of this.paths) p.nodes.forEach((n, i) => {
      const s = sp(n); if (!s) return;
      const d = Math.hypot(s[0] - x, s[1] - y);
      if (d < tol && (!best || d < best.d)) best = { path: p.id, node: i, d };
    });
    if (best) return best;
    for (const p of this.paths) this.segs(p).forEach(([a, b], i) => {
      const A = sp(a), B = sp(b); if (!A || !B) return;
      const ex = B[0] - A[0], ey = B[1] - A[1], L2 = ex * ex + ey * ey || 1;
      const t = Math.max(0, Math.min(1, ((x - A[0]) * ex + (y - A[1]) * ey) / L2));
      const d = Math.hypot(A[0] + ex * t - x, A[1] + ey * t - y);
      if (d < tol && (!best || d < best.d)) best = { path: p.id, seg: i, t, d };
    });
    return best;
  }
  // parameter (0..1) on a segment nearest to a world ray
  rayParam(id, i, ray) {
    const p = this.path(id), a = toW(p.nodes[i]), b = toW(p.nodes[i + 1]);
    const d = b.clone().sub(a), L = d.length(); d.normalize();
    const w0 = a.clone().sub(ray.origin), bb = d.dot(ray.direction), dd = d.dot(w0), e = ray.direction.dot(w0), den = 1 - bb * bb;
    if (Math.abs(den) < 1e-6) return 0.5;
    return Math.max(0, Math.min(1, (bb * e - dd) / den / L));
  }

  // ------------------------------------------------------------------ Pinroses on 3D channels
  // pose of a unit from u.on3d -> u.air (world frame) + u.s / u.h (plan x, y of the funnel, for markers / zones)
  poseUnit(u) {
    const o = u.on3d, p = o && this.path(o.path);
    if (!p || o.seg >= p.nodes.length - 1) return false;
    const f = this.segFrame(p.nodes[o.seg], p.nodes[o.seg + 1], p.roll);
    const N = f.Z.clone().applyAxisAngle(f.X, (o.face ?? 0) * D2R); // the face the Pinrose sits on
    const E2 = new THREE.Vector3().crossVectors(N, f.X);             // in that face, square to the channel
    const a = o.a * D2R;
    const tip = f.X.clone().multiplyScalar(Math.cos(a)).addScaledVector(E2, Math.sin(a)).normalize();
    const [, d] = this.dims(p);
    const P = f.A.clone().lerp(f.B, o.t);
    const back = P.clone().addScaledVector(N, -(d / 2) * CM);       // the cover's back plane = the channel's back face
    const O = back.addScaledVector(tip, -V17_M * CM);                // funnel axis = channel point - M along the tip
    const X = new THREE.Vector3().crossVectors(tip, N).normalize();
    u.air = { o: [O.x, O.y, O.z], X: [X.x, X.y, X.z], Y: [tip.x, tip.y, tip.z], Z: [N.x, N.y, N.z] };
    u.s = r1(O.x / CM); u.h = r1(O.z / CM);
    u.tilt = o.tau; u.wall = 'AIR';
    return true;
  }
  placeUnit(u, path, seg, t, a = 90, tau = 0, face = 0) {
    a = (a >= 0 ? 90 : -90) + tau; // the side of the channel the tip is on (sign of a), turned by the type
    u.on3d = { path, seg, t: Math.max(0.02, Math.min(0.98, t)), a, tau, face };
    return this.poseUnit(u);
  }
  // R / shift-R: next / previous of the 18 states about the channel point; F: the other side (same type)
  stepUnit(u, dir) {
    const o = u.on3d; if (!o) return false;
    let k = SEG_STATES.findIndex((s) => Math.abs(s.a - o.a) < 1e-6 && s.t === o.tau); if (k < 0) k = 0;
    const s = SEG_STATES[(k + dir + SEG_STATES.length) % SEG_STATES.length];
    o.a = s.a; o.tau = s.t; return this.poseUnit(u);
  }
  flipUnit(u) { const o = u.on3d; if (!o) return false; o.a = o.a > 0 ? o.a - 180 : o.a + 180; return this.poseUnit(u); }
  turnAround(u, deg = 45) { const o = u.on3d; if (!o) return false; o.face = (((o.face ?? 0) + deg) % 360 + 360) % 360; return this.poseUnit(u); }
  // after an edit: re-pose every unit on a 3D channel; units whose segment is gone are returned (the caller drops them)
  reposeAll(units) {
    const lost = [];
    for (const u of units) if (u.wall === 'AIR' && !this.poseUnit(u)) lost.push(u);
    return lost;
  }
  // check: every 3D Pinrose has a valid state and its channel point lies on its segment (mm)
  checkUnits(units) {
    const out = [];
    for (const u of units) {
      if (u.wall !== 'AIR') continue;
      const o = u.on3d, p = o && this.path(o.path);
      if (!p) { out.push({ id: u.id, ok: false, why: 'no segment' }); continue; }
      const a = toW(p.nodes[o.seg]), b = toW(p.nodes[o.seg + 1]);
      const A = u.air, tip = new THREE.Vector3(...A.Y), N = new THREE.Vector3(...A.Z);
      const M = new THREE.Vector3(...A.o).addScaledVector(tip, V17_M * CM).addScaledVector(N, (this.dims(p)[1] / 2) * CM);
      const ab = b.clone().sub(a), t = Math.max(0, Math.min(1, M.clone().sub(a).dot(ab) / ab.lengthSq()));
      const dist = M.distanceTo(a.clone().addScaledVector(ab, t)) / CM * 10;
      const ang = Math.acos(Math.max(-1, Math.min(1, Math.abs(tip.dot(ab.clone().normalize()))))) / D2R; // tip vs channel
      const okState = SEG_STATES.some((s) => Math.abs(s.a - o.a) < 1e-6 && s.t === o.tau);
      out.push({ id: u.id, ok: okState && dist < 0.5 && Math.abs(90 - ang - Math.abs(o.tau)) < 0.05, distMm: +dist.toFixed(3), tau: o.tau });
    }
    return { n: out.length, bad: out.filter((r) => !r.ok).map((r) => r.id), units: out };
  }
}

function distToSeg(n, a, b) {
  const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]], an = [n[0] - a[0], n[1] - a[1], n[2] - a[2]];
  const L2 = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2 || 1;
  const t = Math.max(0, Math.min(1, (an[0] * ab[0] + an[1] * ab[1] + an[2] * ab[2]) / L2));
  return Math.hypot(an[0] - ab[0] * t, an[1] - ab[1] * t, an[2] - ab[2] * t);
}

// the demo structure at the right corner (NE: the right wall near the top wall): three thick channels continue the real
// ceiling-grid lines that reach the right wall (y = 101.4 / 301.0 / 518.5), leave the wall at the 246 run, stand in the
// space, and collapse to the floor; thin bars tie them across (a grid standing up in the room). `rows` = the Version 7
// wall rows [bottom run, thin, thin, top run] (cm); default = grid_v7_measured.json (48.5 / 114.33 / 180.17 / 246)
export function demoPaths(room, rows = [48.5, 114.33, 180.17, 246]) {
  const E = room.wall('E'); const x0 = (E?.points?.[0]?.[0] ?? 1840.4) - 0.9;
  const ys = [101.4, 301.0, 518.5];
  const [rB, r1_, r2_, rT] = rows.map(r1);
  const out = [];
  ys.forEach((y, i) => {
    const xo = 1690 - i * 40, xf = xo - 150 - i * 30;
    out.push({ kind: 'thick', roll: 0, nodes: [[x0, y, rT], [xo, y, rT], [xo, y, r1_], [xf, y, 0], [xf - 120, y, 0]] });
  });
  // thin cross bars between the standing posts (at the wall rows: top run and the two thin rows)
  for (const z of [rT, r2_, r1_]) out.push({ kind: 'thin', roll: 0, nodes: ys.map((y, i) => [1690 - i * 40, y, z]) });
  // a thin diagonal brace from the top of the first post down to the right wall's bottom run (above the sockets)
  out.push({ kind: 'thin', roll: 0, nodes: [[1690, 101.4, rT], [x0, 200, rB]] });
  return out;
}
