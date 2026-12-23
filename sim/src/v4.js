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
// Version 5 = the same square grid and the Version 4 units (7 printed types), drawn with the real v15 covers per type,
// the channel line through the unit centre at the type angle going ~10 mm into each notch and stopping there (no stubs),
// and the dark lines (ceiling-grid lines down the walls, the 40 / 310 runs, the ceiling links) as THICK channels.
// Same class, state.ver = 5.
// Version 5 FREE placement (artist, Dec 13): a Pinrose is no longer tied to a channel. It sits anywhere on a wall / the
// floor / the ceiling (its centre = the funnel axis, exactly where it was put), is drawn with the UNCUT v15 cover (no
// notches, no channel into it), and its rotation only takes the 7 chosen angles relative to the grid: the tip axis in the
// unfolded frame = type + k*90 deg (k = 0..3; 0, +12, -14, +25, -27, +38, -40 are all different mod 90, so the angle
// alone tells the type). The channels stay their own objects.
export const V5_NAME = 'Version 5 - v15 units (7 angles) + thick ceiling-grid lines';
// Version 6 (artist, Dec 16: "make me a simulation of this in the space" on grid_v6_inner.png): all V4 lines + kind 'i'
// = the inner squares (middle third of each Pinrose's cell) and the Pinrose's side run on to the cell frame
// (grid_v6_inner_square.json). 60 units on 9 printed v17 types. A V6 unit's file point is the CHANNEL POINT (where the
// 'i' line crosses the cover between its two straight sides = the v17 notch line point M, 7.15 cm from the funnel axis
// toward the tip); its tip axis = the line's normal toward tip_toward, turned +tau CCW in the unfolded frame. Free move
// as V5; rotation only to the 9 types x 4 directions (36 states: +50 and -40 share an angle but sit on the other line,
// so the type is kept on the unit, not read off the angle); R / F turn about the channel point.
export const V6_NAME = 'Version 6 - inner squares (60 Pinroses, 9 angles)';
// Version 7 (artist, Dec 23): the MEASURED space (room_v7.json) with the real ceiling grid and the 13 sockets; the V5 grid
// principle on it (grid_v7_measured.json, tools/grid_ref/grid_v7.py); units as Version 6 (9 v17 types, channel point);
// plus channels in free 3D space (space.js). Same class, state.ver = 7 (everything 'v6' also holds for 7).
export const V7_NAME = 'Version 7 - measured space (real ceiling grid + sockets)';
export const V7_DEMO_NAME = 'Version 7 + 3D demo';
export const FILE_CH = 7.0;       // cm: the grid files place the unit centre this far from the channel along the tip axis
export const TYPES = [0, 12, -14, 25, -27, 38, -40];
export const TYPES_SORTED = [...TYPES].sort((a, b) => a - b);
export const TYPES9 = [0, 12, -14, 25, -27, 38, -40, 45, 50];
export const TYPES9_SORTED = [...TYPES9].sort((a, b) => a - b);
export const V17_M = 7.1462;      // cm, funnel axis -> channel point along the tip axis (cad/out_v17/chans.json, all 9 types)
export const CH = 7.0;            // cm, unit centre -> the channel (chord through the two straight-side middles, real cover)
export const W_CM = 1.7;          // channel 17 x 17 mm
const HB = 40, HM = 90;           // square rows: 40 + 90 k (wall), spill rows continue the same lattice
const DARK = new Set(['v', 'h', 'cv']);
const D2R = Math.PI / 180;
const wrap90 = (a) => ((((a + 90) % 180) + 180) % 180) - 90;
const wrap180 = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const r2 = (v) => Math.round(v * 100) / 100;
const mod = (a, m) => ((a % m) + m) % m;
// Version 5: the allowed tip-axis angles in the unfolded frame (deg, -180..180): every type + k*90, sorted (28 angles)
export const ALLOWED = [...new Set(TYPES.flatMap((t) => [0, 1, 2, 3].map((k) => wrap180(t + 90 * k))))].sort((a, b) => a - b);
// the printed type a tip-axis angle belongs to (the type of the nearest allowed angle)
export function typeOfAngle(a) { return TYPES.reduce((b, t) => { const d = Math.min(mod(a - t, 90), 90 - mod(a - t, 90)); return d < b.d ? { t, d } : b; }, { t: 0, d: 1e9 }).t; }
// the nearest allowed angle (deg, -180..180)
export function snapAngle(a) { return ALLOWED.reduce((b, x) => (Math.abs(wrap180(a - x)) < Math.abs(wrap180(a - b)) ? x : b), ALLOWED[0]); }
// deg from the nearest allowed angle
export function angleErr(a) { return Math.abs(wrap180(a - snapAngle(a))); }
// Version 6: the 36 (angle, type) states = 9 types x 4 line normals (0 = +s, 90 = up, 180, -90), sorted by angle then type
export const STATES9 = TYPES9.flatMap((t) => [0, 90, 180, -90].map((n) => ({ a: wrap180(n + t), t, n }))).sort((p, q) => p.a - q.a || p.t - q.t);
// the nearest state to angle a; among states at the same angle the one of type `pref` (if it is one of them)
export function snapState9(a, pref = null) {
  let best = null;
  for (const st of STATES9) {
    const d = Math.abs(wrap180(a - st.a)), bd = best ? Math.abs(wrap180(a - best.a)) : 1e9;
    if (d < bd - 1e-6 || (Math.abs(d - bd) <= 1e-6 && st.t === pref)) best = st;
  }
  return best;
}
const deepCopy = (o) => JSON.parse(JSON.stringify(o));

export class V4Grid {
  constructor(room, units) {
    this.room = room;
    this.units = units;
    this.state = { on: false, hint: false, colour: '#ffffff', ver: 4, thick: true, thickW: 3.0, thickD: 1.7 };
    this.v15 = null;              // unit_v15.json (per type: M, d, channel end points; unit frame cm)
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
  // v5 = the free-placement / thick-channel behaviour (Versions 5 and 6); v6 = Version 6 (9 types, channel point)
  get v5() { return this.state.ver >= 5; }
  get v6() { return this.state.ver >= 6; }
  get v7() { return this.state.ver === 7; }
  get verName() { return this.v7 ? V7_NAME : this.v6 ? V6_NAME : this.v5 ? V5_NAME : V4_NAME; }
  get types() { return this.v6 ? TYPES9 : TYPES; }
  get nTypes() { return this.types.length; }
  // cm from the unit centre (funnel axis) to the channel along the tip axis: V5 = the v15 cover's notch line (M), V4 = CH
  get ch() { return this.v5 && this.v15 ? this.v15.types['0'].M[1] : CH; }
  // is line l drawn as a thick channel (V5: the dark lines v / h / cv)?
  isThick(l) { return this.v5 && !!this.state.thick && DARK.has(l.kind); }
  // [width across the line, depth off the surface] in cm
  dims(l) { return this.isThick(l) ? [this.state.thickW ?? 3, this.state.thickD ?? 1.7] : [W_CM, W_CM]; }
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
    if (!wall || u.wall === 'AIR' || !this.room.wall(wall)?.segs?.length && surf === 'wall') return null; // AIR: on a 3D channel (space.js)
    if (!this.room.wall(wall)) return null;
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
  // JSON unit (input schema) -> sim unit. The files put the unit centre FILE_CH from the channel; the sim keeps it this.ch
  // away (V5: the v15 notch line), so the centre moves along the tip axis and the crossing stays on the same channel point.
  // Version 5 free exports (placement 'centre') carry the exact unit centre: no shift (centre = true).
  fromJsonUnit(j, extra = {}, centre = false) {
    const surf = j.surf ?? 'wall';
    const r = (j.rot ?? 0) * D2R, sg = this.sg(j.wall);
    const ax = [-sg * Math.sin(r), Math.cos(r)];
    const y = this.yOf(surf, j), k = centre ? 0 : FILE_CH - this.ch;
    const u = { id: j.id, rpm: j.rpm ?? extra.rpm ?? 5, dir: j.dir ?? extra.dir ?? 'cw', on: j.on ?? extra.on ?? true, hidden: false, tilt: j.tilt ?? 0, lk: j.line_kind ?? j.lk };
    return this.setUnitFrame(u, j.wall, surf, [j.s + ax[0] * k, y + ax[1] * k], ax);
  }
  // sim unit -> JSON unit (input schema, centre FILE_CH from the channel as in the grid files)
  toJsonUnit(u) {
    const f = this.unitFrame(u);
    if (!f) return null;
    const sg = this.sg(f.wall), k = this.free ? 0 : this.ch - FILE_CH;
    const rot = r2(Math.atan2(-sg * f.ax[0], f.ax[1]) / D2R);
    const extra = this.free ? { grid_angle: r2(wrap180(this.unitAngle(u, f) - 90)) } : {};
    return { id: u.id, wall: f.wall, surf: f.surf, ...this.pOf(f.surf, f.c[0] + f.ax[0] * k, f.c[1] + f.ax[1] * k), rot, tilt: u.tilt, ...extra, line_kind: u.lk ?? null, rpm: u.rpm, dir: u.dir, on: u.on };
  }

  // ------------------------------------------------------------------ data in / out
  newId() { return 'L' + String(1 + Math.max(0, ...this.lines.map((l) => +String(l.id).replace(/\D/g, '') || 0))).padStart(3, '0'); }
  // input schema {types, lines, units} -> lines (+ returns sim units). ver: open as Version 4 or 5 (default: the file's
  // own "version" if it says 5, else the one open now)
  importData(d, rpmById = {}, ver = null) {
    if (!Array.isArray(d?.lines) || !Array.isArray(d?.units)) throw new Error('not a Version 4 grid file (needs "lines" and "units")');
    const isV6 = d.version >= 6 || d.units.some((j) => j.tau !== undefined && j.line);
    this.state.ver = ver ?? (d.version === 7 ? 7 : isV6 ? 6 : d.version === 5 ? 5 : d.version === 4 ? 4 : this.state.ver ?? 4);
    // Version 7: its own rows (bottom run 48.5 above the sockets / top run 246, the thin rows between, floor / ceiling spill rows)
    this.state.rows = d.rows ?? null;
    const lines = d.lines.map((l, i) => {
      if (!this.room.wall(l.wall)) throw new Error(`line ${i + 1}: unknown wall "${l.wall}"`);
      const surf = l.surf ?? 'wall';
      const pt = (p) => (surf === 'wall' ? { s: +p.s, h: +p.h } : { s: +p.s, d: +p.d });
      return { id: l.id ?? `L${String(i + 1).padStart(3, '0')}`, wall: l.wall, kind: l.kind ?? 'n', surf, a: pt(l.a), b: pt(l.b) };
    });
    this.setLines(lines, d.nodesS);
    // Version 5 (free): a 'centre' file has the exact unit centres; every rotation is snapped to the allowed angles
    const centre = d.placement === 'centre';
    return d.units.map((j) => {
      if (this.v6 && j.tau !== undefined && j.line) return this.fromV6Unit(j, rpmById[j.id]);
      const u = this.fromJsonUnit(j, rpmById[j.id], centre); if (this.free) this.snapUnitAngle(u); return u;
    });
  }
  // ------------------------------------------------------------------ Version 6: channel point + line + tau + tip
  // the v17 channel point M of a unit (unit frame cm), from the v17 meta (same for all 9 types)
  get v17M() { return this.v17?.types?.['0']?.M ?? [-0.0427, V17_M]; }
  // the unit's channel point in its unfolded frame (through the unit's own instance matrix: exact, any surface)
  anchorOf(u, f = this.unitFrame(u)) { return f ? this.unfolder(u, f)(this.v17M) : null; }
  // put the unit so its channel point is exactly at p (unfolded), tip axis at angle a (deg), type t
  placeAnchor(u, wall, surf, p, a, t) {
    const ax = [Math.cos(a * D2R), Math.sin(a * D2R)], m = this.v17M[1];
    u.tilt = t; delete u.lk;
    this.setUnitFrame(u, wall, surf, [p[0] - ax[0] * m, p[1] - ax[1] * m], ax);
    // the rigid unit frame also has M's tiny across-offset (0.4 mm): one exact correction through the instance matrix
    const q = this.anchorOf(u);
    if (q) this.setUnitFrame(u, wall, surf, [p[0] - ax[0] * m + (p[0] - q[0]), p[1] - ax[1] * m + (p[1] - q[1])], ax);
    return u;
  }
  // tip axis angle (deg, unfolded) of a V6 file unit: the line's normal toward tip_toward, turned +tau CCW
  static v6Angle(j) {
    const tt = j.tip_toward ?? {};
    const n = (j.surf ?? 'wall') === 'wall' ? [tt.ds ?? 0, tt.dh ?? 0] : [tt.ds ?? 0, (j.surf === 'floor' ? -1 : 1) * (tt.dd ?? 0)];
    return Math.atan2(n[1], n[0]) / D2R + j.tau;
  }
  fromV6Unit(j, extra = {}) {
    const surf = j.surf ?? 'wall';
    const u = { id: j.id, rpm: j.rpm ?? extra?.rpm ?? 5, dir: j.dir ?? extra?.dir ?? 'cw', on: j.on ?? extra?.on ?? true, hidden: false };
    const st = snapState9(V4Grid.v6Angle(j), j.tau);
    return this.placeAnchor(u, j.wall, surf, [j.s, this.yOf(surf, j)], st.a, st.t);
  }
  // line ('h' along s / 'v' across) and tip side of a V6 unit, from its angle and type
  v6LineOf(u, f = this.unitFrame(u)) {
    const n = Math.round(wrap180(this.unitAngle(u, f) - (u.tilt ?? 0)) / 90) * 90;
    const nv = [Math.round(Math.cos(n * D2R)), Math.round(Math.sin(n * D2R))];
    const tip = f.surf === 'wall' ? { ds: nv[0], dh: nv[1] } : { ds: nv[0], dd: (f.surf === 'floor' ? -1 : 1) * nv[1] };
    return { line: nv[0] === 0 ? 'h' : 'v', tip_toward: tip, normal: wrap180(n) };
  }
  toV6Unit(u) {
    const f = this.unitFrame(u); if (!f) return null;
    const p = this.anchorOf(u, f), L = this.v6LineOf(u, f), sg = this.sg(f.wall);
    return { id: u.id, wall: f.wall, surf: f.surf, ...this.pOf(f.surf, p[0], p[1]), line: L.line, tau: u.tilt, tip_toward: L.tip_toward,
      grid_angle: r2(wrap180(this.unitAngle(u, f) - 90)), funnel: this.pOf(f.surf, f.c[0], f.c[1]), rot: r2(Math.atan2(-sg * f.ax[0], f.ax[1]) / D2R),
      rpm: u.rpm, dir: u.dir, on: u.on };
  }
  exportData(units) {
    if (this.v6) return {
      _doc: [
        `Pinrose ${this.verName}, exported from the gallery simulator. Same schema as sim/tools/grid_ref/grid_v6_inner_square.json.`,
        'Wall coords: s = cm along the wall (room.json), h = cm up. Floor / ceiling: d = cm out from that wall into the room (floor h=0, ceiling h=wall height).',
        `Lines: kind v/h/cv (ceiling-grid lines) = THICK channel ${Math.round((this.state.thickW ?? 3) * 10)} x ${Math.round((this.state.thickD ?? 1.7) * 10)} mm${this.state.thick ? '' : ' (drawn thin: thick lines off)'}; s/t/f/c/i/n = 17x17 thin channel (i = inner squares + their runs to the cell frame).`,
        'Units (placement "channel_point"): s/h (or s/d) = the CHANNEL POINT = where the channel crosses the v17 cover between its straight sides (7.15 cm from the funnel axis toward the tip); line = h / v (the direction of that channel on the surface); tau = printed v17 type (0, +12, -14, +25, -27, +38, -40, +45, +50); tip_toward = the side of the line the tip points to; the tip axis = that normal turned +tau counter-clockwise in the unfolded front view (floor: s right, d down). funnel = the funnel axis point; grid_angle = tip direction in deg from "up the wall". Units are placed freely: a moved unit keeps its line/tau/tip but its point need not be on a line.',
      ],
      version: this.v7 ? 7 : 6, ...(this.v7 ? { room: this.room.id, rows: this.state.rows } : {}), cover: 'v17', placement: 'channel_point',
      thick: { on: !!this.state.thick, width_mm: Math.round((this.state.thickW ?? 3) * 10), depth_mm: Math.round((this.state.thickD ?? 1.7) * 10), kinds: [...DARK] },
      types: TYPES9,
      lines: this.lines.map((l) => ({ id: l.id, wall: l.wall, kind: l.kind, surf: l.surf, a: { ...l.a }, b: { ...l.b } })),
      units: units.filter((u) => this.isV4Unit(u) && !u.hidden).map((u) => this.toV6Unit(u)).filter(Boolean),
      nodesS: this.nodesS,
    };
    return {
      _doc: [
        `Pinrose ${this.verName}, exported from the gallery simulator. Same schema as sim/tools/grid_ref/grid_v4_square_spill.json.`,
        'Wall coords: s = cm along the wall (room.json), h = cm up. Floor / ceiling: d = cm out from that wall into the room (floor h=0, ceiling h=wall height).',
        this.v5 ? `Lines: kind v/h/cv (ceiling-grid lines) = THICK channel ${Math.round((this.state.thickW ?? 3) * 10)} x ${Math.round((this.state.thickD ?? 1.7) * 10)} mm${this.state.thick ? '' : ' (drawn thin: thick lines off)'}; s/t/f/c/n = 17x17 thin channel. Units placed FREELY (not tied to a channel): s/h (or s/d) = the exact unit centre (funnel axis), placement "centre"; rot = sim roll; grid_angle = tip direction relative to the grid in the wall's unfolded frame (deg from "up the wall"; floor / ceiling unfolded flat from that wall) = type + k*90; tilt = printed v15 type (0, +12, -14, +25, -27, +38, -40).`
          : 'Every line is a 17x17 channel (kind is only where it came from: v/h/cv dark, s/t thin squares, f floor spill, c ceiling spill, n new). Units: tilt = printed type (0, +12, -14, +25, -27, +38, -40).',
      ],
      version: this.v5 ? 5 : 4,
      ...(this.v5 ? { cover: 'v15', placement: 'centre', thick: { on: !!this.state.thick, width_mm: Math.round((this.state.thickW ?? 3) * 10), depth_mm: Math.round((this.state.thickD ?? 1.7) * 10), kinds: [...DARK] } } : {}),
      types: TYPES,
      lines: this.lines.map((l) => ({ id: l.id, wall: l.wall, kind: l.kind, surf: l.surf, a: { ...(l.surf === 'wall' ? {} : { surf: l.surf }), ...l.a }, b: { ...(l.surf === 'wall' ? {} : { surf: l.surf }), ...l.b } })),
      units: units.filter((u) => this.isV4Unit(u) && !u.hidden).map((u) => this.toJsonUnit(u)).filter(Boolean),
      nodesS: this.nodesS,
    };
  }
  toJSON() { return { ...this.state, lines: deepCopy(this.lines), nodesS: this.nodesS }; }
  fromJSON(d) {
    this.state = { on: false, hint: false, colour: '#ffffff', ver: 4, thick: true, thickW: 3.0, ...(d ?? {}) };
    // the thick channel is always 17 mm deep off the surface (artist: 30 wide x 17 deep); older saves had 20
    this.state.thickD = 1.7;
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
  applyVisibility() {
    this.group.visible = !!this.state.on;
    // Version 5 draws the units with their own v15 covers; Version 6 with the v17 covers (uncut shell, or the printed
    // cover of each type with its notches when "printed covers" is on)
    if (this.units) {
      this.units.v15On = !!this.state.on && this.v5 && !!this.units.v15;
      this.units.coverSet = this.v6 ? (this.state.printed ? 'v17p' : 'v17') : 'v15';
    }
  }

  // ------------------------------------------------------------------ geometry of the lines
  ends(l) { return [[l.a.s, this.yOf(l.surf, l.a)], [l.b.s, this.yOf(l.surf, l.b)]]; }
  lenCm(l) { const [p, q] = this.ends(l); return Math.hypot(q[0] - p[0], q[1] - p[1]); }
  readout() {
    const m = { wall: 0, ceiling: 0, floor: 0 }, k = { thin: 0, thick: 0, nThick: 0 }, byKind = { thin: {}, thick: {} };
    for (const l of this.lines) {
      const len = this.lenCm(l) / 100;
      m[l.surf] = (m[l.surf] ?? 0) + len;
      const sz = this.isThick(l) ? 'thick' : 'thin', key = `${l.surf} ${l.kind}`;
      byKind[sz][key] = (byKind[sz][key] ?? 0) + len;
      if (sz === 'thick') { k.thick += len; k.nThick++; } else k.thin += len;
    }
    // stock: 2 m lengths per size, with 10% waste
    const bars = (x) => Math.ceil((x * 1.1) / 2 - 1e-9);
    return { ...m, ...k, byKind, total: m.wall + m.ceiling + m.floor, n: this.lines.length, thinBars: bars(k.thin), thickBars: bars(k.thick), totalBars: bars(k.thin) + bars(k.thick) };
  }
  // world boxes of one line (split at wall bends, and in Version 5 cut out inside each unit between the two notch ends):
  // [{pos, X, Y, Z, len, w, d}]. gaps = [[t0, t1], ...] (0..1 along the line) where no channel is drawn.
  boxesOf(l, gaps = []) {
    const [p, q] = this.ends(l);
    const w = this.room.wall(l.wall), out = [];
    const [bw, bd] = this.dims(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1;
    // split points along s at the segment boundaries
    const cuts = [0, 1];
    if (Math.abs(q[0] - p[0]) > 1e-6) for (const g of w.segs.slice(1)) { const t = (g.s0 - p[0]) / (q[0] - p[0]); if (t > 1e-6 && t < 1 - 1e-6) cuts.push(t); }
    const gEnd = new Set();
    for (const [g0, g1] of gaps) for (const t of [g0, g1]) if (t > 1e-6 && t < 1 - 1e-6) { cuts.push(t); gEnd.add(t); }
    cuts.sort((a, b) => a - b);
    const off = bd / 2 + 0.05;
    for (let i = 0; i < cuts.length - 1; i++) {
      let t0 = cuts[i], t1 = cuts[i + 1];
      const mid = (t0 + t1) / 2;
      if (gaps.some(([g0, g1]) => mid > g0 && mid < g1)) continue; // inside a unit: the channel stops in the notches
      // a piece ending at a notch stops exactly there (the box matrix adds bw/2 at each end for the joints)
      if (gEnd.has(t0)) t0 += bw / 2 / L;
      if (gEnd.has(t1)) t1 -= bw / 2 / L;
      if (t1 <= t0) continue;
      const A = [p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0], B = [p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1];
      // nudge the ends a hair into the piece so planOf picks the right segment
      const eps = 1e-4, Ae = [A[0] + (B[0] - A[0]) * eps, A[1] + (B[1] - A[1]) * eps], Be = [B[0] + (A[0] - B[0]) * eps, B[1] + (A[1] - B[1]) * eps];
      const wa = this.world(l.wall, l.surf, Ae[0], Ae[1], off), wb = this.world(l.wall, l.surf, Be[0], Be[1], off);
      const X = wb.clone().sub(wa); const len = X.length(); if (len < 1e-6) continue; X.normalize();
      const pm = this.planOf(l.wall, (A[0] + B[0]) / 2);
      const Z = l.surf === 'wall' ? new THREE.Vector3(pm.n[0], 0, pm.n[1]) : new THREE.Vector3(0, l.surf === 'floor' ? 1 : -1, 0);
      const Y = new THREE.Vector3().crossVectors(Z, X).normalize();
      out.push({ pos: wa.clone().add(wb).multiplyScalar(0.5), X, Y, Z, len: len / CM, w: bw, d: bd });
    }
    return out;
  }
  boxMatrix(b, extra = b.w ?? W_CM, M = new THREE.Matrix4()) {
    M.makeBasis(b.X, b.Y, b.Z).setPosition(b.pos);
    return M.multiply(new THREE.Matrix4().makeScale((b.len + extra) * CM, (b.w ?? W_CM) * CM, (b.d ?? W_CM) * CM));
  }
  build() {
    if (this.mesh) { this.group.remove(this.mesh); this.mesh.dispose(); }
    const gaps = this.unitGaps();
    this._gapSig = gaps.sig;
    const items = [];
    this.lines.forEach((l, li) => { for (const b of this.boxesOf(l, gaps.byLine.get(li) ?? [])) items.push([li, b]); });
    const m = new THREE.InstancedMesh(this.box, this.mat, Math.max(1, items.length));
    m.name = 'v4channels'; m.count = items.length; m.castShadow = true; m.receiveShadow = true;
    this.instLine = [];
    const M = new THREE.Matrix4();
    items.forEach(([li, b], i) => { m.setMatrixAt(i, this.boxMatrix(b, b.w, M)); this.instLine[i] = li; });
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
    const R = this.state.rows;
    if (R) {
      // Version 7: the file's rows (wall h; floor / ceiling d out from the wall)
      if (surf === 'wall') [0, H, ...R.wall].forEach((y) => out.add(r2(y)));
      else if (surf === 'floor') R.floor.forEach((d) => out.add(r2(-d)));
      else R.ceiling.forEach((d) => out.add(r2(H + d)));
    }
    else if (surf === 'wall') { out.add(0); out.add(H); for (let k = 0; HB + HM * k <= H + 1e-6; k++) out.add(HB + HM * k); }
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
  snapshot() { return { lines: deepCopy(this.lines), units: deepCopy(this.units.units), space: this.space ? deepCopy(this.space.paths) : null }; }
  pushUndo() { this.undoStack.push(this.snapshot()); if (this.undoStack.length > 200) this.undoStack.shift(); }
  undo() {
    const s = this.undoStack.pop();
    if (!s) return null;
    this.lines = s.lines; this.selected = null; this.build();
    if (s.space && this.space) { this.space.paths = s.space; this.space.selected = null; this.space.build(); this.space.reposeAll(s.units); }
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
    const { foot, dv } = this.pieceOf(l, t);
    let n = [-dv[1], dv[0]];
    const a0 = Math.atan2(ax[1], ax[0]) / D2R;
    let diff = wrap180(a0 - Math.atan2(n[1], n[0]) / D2R);
    if (Math.abs(diff) > 90) { n = [-n[0], -n[1]]; diff = wrap180(diff - 180); }
    const tilt = forceTilt ?? TYPES.reduce((b, x) => (Math.abs(diff - x) < Math.abs(diff - b) ? x : b), 0);
    const an = Math.atan2(n[1], n[0]) + tilt * D2R, axn = [Math.cos(an), Math.sin(an)];
    u.tilt = tilt; u.lk = l.kind;
    return this.setUnitFrame(u, l.wall, l.surf, [foot[0] - axn[0] * this.ch, foot[1] - axn[1] * this.ch], axn);
  }
  // R / shift-R: next / previous printed type about the same crossing point; F: tip to the other side (same type)
  stepType(u, dir) {
    const f = this.unitFrame(u); if (!f) return false;
    const foot = [f.c[0] + f.ax[0] * this.ch, f.c[1] + f.ax[1] * this.ch];
    const an0 = Math.atan2(f.ax[1], f.ax[0]) - (u.tilt ?? 0) * D2R; // the channel normal on the tip side
    const k = TYPES_SORTED.indexOf(u.tilt ?? 0);
    const t = TYPES_SORTED[(Math.max(0, k) + dir + TYPES_SORTED.length) % TYPES_SORTED.length];
    const an = an0 + t * D2R, axn = [Math.cos(an), Math.sin(an)];
    u.tilt = t;
    this.setUnitFrame(u, f.wall, f.surf, [foot[0] - axn[0] * this.ch, foot[1] - axn[1] * this.ch], axn);
    return true;
  }
  flip(u) {
    const f = this.unitFrame(u); if (!f) return false;
    const foot = [f.c[0] + f.ax[0] * this.ch, f.c[1] + f.ax[1] * this.ch], axn = [-f.ax[0], -f.ax[1]];
    this.setUnitFrame(u, f.wall, f.surf, [foot[0] - axn[0] * this.ch, foot[1] - axn[1] * this.ch], axn);
    return true;
  }
  // ------------------------------------------------------------------ Version 5: free placement
  get free() { return this.v5; }
  typeOfAngle(a, pref = null) { return this.v6 ? snapState9(a, pref).t : typeOfAngle(a); }
  // the snapped tip angle for a requested angle (V6: also the type, preferring `pref` where two types share the angle)
  snapFree(a, pref = null) { if (this.v6) { const st = snapState9(a, pref); return { a: st.a, t: st.t }; } const s = snapAngle(a); return { a: s, t: typeOfAngle(s) }; }
  // the allowed states in order (R / shift-R step through them): V5 28 angles, V6 36 (angle, type) states
  states() { return this.v6 ? STATES9 : ALLOWED.map((a) => ({ a, t: typeOfAngle(a) })); }
  stepState(a, t, dir) {
    const S = this.states(), cur = this.snapFree(a, t);
    let k = S.findIndex((s) => Math.abs(wrap180(s.a - cur.a)) < 1e-6 && s.t === cur.t); if (k < 0) k = 0;
    return S[(k + dir + S.length) % S.length];
  }
  // the unit's tip-axis angle in its unfolded frame (deg)
  unitAngle(u, f = this.unitFrame(u)) { return f ? Math.atan2(f.ax[1], f.ax[0]) / D2R : null; }
  // put a unit with its centre exactly at unfolded c on (wall, surf), tip angle snapped to the allowed ones; type follows
  // (V6: c is the funnel centre too - drag / nudge keep the grab; turning goes through turnFree about the channel point)
  placeFree(u, wall, surf, c, angleDeg, pref = u.tilt ?? null) {
    const { a, t } = this.snapFree(angleDeg, pref);
    u.tilt = t; delete u.lk;
    return this.setUnitFrame(u, wall, surf, c, [Math.cos(a * D2R), Math.sin(a * D2R)]);
  }
  // a NEW Pinrose at the clicked point p: V5 its centre there, V6 its channel point there (click on a line = on the line)
  placeNew(u, wall, surf, p, angleDeg, pref = null) {
    if (!this.v6) return this.placeFree(u, wall, surf, p, angleDeg);
    const { a, t } = this.snapFree(angleDeg, pref);
    return this.placeAnchor(u, wall, surf, p, a, t);
  }
  // turn to (angle, type) about the pivot: V5 the centre, V6 the channel point (the unit stays on its channel)
  turnFree(u, a, t) {
    const f = this.unitFrame(u); if (!f) return false;
    if (this.v6) this.placeAnchor(u, f.wall, f.surf, this.anchorOf(u, f), a, t);
    else this.placeFree(u, f.wall, f.surf, f.c, a);
    return true;
  }
  // snap an existing unit's rotation to the allowed angles (about its centre)
  snapUnitAngle(u) { const f = this.unitFrame(u); if (!f) return false; this.placeFree(u, f.wall, f.surf, f.c, this.unitAngle(u, f)); return true; }
  // R / shift-R (free): next / previous allowed angle (V6: state) about the pivot (the type changes with it)
  stepAngle(u, dir) {
    const f = this.unitFrame(u); if (!f) return false;
    const s = this.stepState(this.unitAngle(u, f), u.tilt, dir);
    return this.turnFree(u, s.a, s.t);
  }
  // F (free): tip to the other side about the pivot (+180, same type)
  flipFree(u) { const f = this.unitFrame(u); if (!f) return false; const s = this.snapFree(this.unitAngle(u, f) + 180, u.tilt); return this.turnFree(u, s.a, s.t); }
  // move by (ds, dy) cm in the unit's unfolded frame
  nudge(u, ds, dy) { const f = this.unitFrame(u); if (!f) return false; this.placeFree(u, f.wall, f.surf, [f.c[0] + ds, f.c[1] + dy], this.unitAngle(u, f)); return true; }
  // check (free): every unit's angle is one of the allowed ones and its type matches the angle
  checkFree(units = this.units.units) {
    const out = [];
    for (const u of units) {
      if (!this.isV4Unit(u) || u.hidden || u.wall === 'AIR') continue; // units on 3D channels: checked by space.js
      const a = this.unitAngle(u);
      let err, ok;
      if (this.v6) {
        const st = snapState9(a, u.tilt); err = Math.abs(wrap180(a - st.a)); ok = err <= 0.01 && st.t === u.tilt && TYPES9.includes(u.tilt);
      } else { err = angleErr(a); ok = err <= 0.01 && typeOfAngle(a) === u.tilt; }
      out.push({ id: u.id, tilt: u.tilt, angle: +a.toFixed(3), gridAngle: +wrap180(a - 90).toFixed(2), errDeg: +err.toFixed(4), ok });
    }
    return { n: out.length, bad: out.filter((r) => !r.ok).map((r) => r.id), maxErrDeg: out.length ? Math.max(...out.map((r) => r.errDeg)) : 0, units: out };
  }

  // ------------------------------------------------------------------ Version 7: what lies on a socket plate
  // the unit outline = the v17 cover bounds (unit frame: x +-4.08, y -3.2 .. 13.4 cm from the funnel axis) in the
  // unfolded wall frame; a channel = its box (thick 3 cm / thin 1.7 cm wide). Socket = room feature type 'socket'.
  unitOutline(u, f = this.unitFrame(u)) {
    if (!f) return null;
    const a = f.ax, p = [a[1], -a[0]], c = f.c;
    return [[-4.08, -3.2], [4.08, -3.2], [4.08, 13.4], [-4.08, 13.4]].map(([x, y]) => [c[0] + p[0] * x + a[0] * y, c[1] + p[1] * x + a[1] * y]);
  }
  socketReport(units = this.units.units) {
    const socks = this.room.features.filter((f) => f.type === 'socket');
    const rect = (k) => [[k.s - k.w / 2, k.h - k.hgt / 2], [k.s + k.w / 2, k.h - k.hgt / 2], [k.s + k.w / 2, k.h + k.hgt / 2], [k.s - k.w / 2, k.h + k.hgt / 2]];
    const out = { sockets: socks.length, channels: [], units: [] };
    for (const k of socks) {
      const R = rect(k);
      for (const l of this.lines) {
        if (l.surf !== 'wall' || l.wall !== k.wall) continue;
        const [p, q] = this.ends(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, hw = this.dims(l)[0] / 2;
        const n = [-(q[1] - p[1]) / L * hw, (q[0] - p[0]) / L * hw];
        if (satHit([[p[0] - n[0], p[1] - n[1]], [q[0] - n[0], q[1] - n[1]], [q[0] + n[0], q[1] + n[1]], [p[0] + n[0], p[1] + n[1]]], R)) out.channels.push({ line: l.id, kind: l.kind, thick: this.isThick(l), wall: l.wall, socket: k.id });
      }
      for (const u of units) {
        if (!this.isV4Unit(u) || u.hidden || u.wall !== k.wall) continue;
        const P = this.unitOutline(u);
        if (P && satHit(P, R)) out.units.push({ id: u.id, wall: u.wall, socket: k.id });
      }
    }
    return out;
  }

  typeCounts(units) {
    const c = Object.fromEntries((this.v6 ? TYPES9_SORTED : TYPES_SORTED).map((t) => [t, 0]));
    let n = 0;
    for (const u of units) if (this.isV4Unit(u) && !u.hidden) { c[u.tilt] = (c[u.tilt] ?? 0) + 1; n++; }
    return { by: c, n };
  }

  // printed stubs: 17x17, ~20 mm out of each straight side, along the channel through the unit at its type angle.
  // Version 5 has no stubs: the wall channel itself goes into the notches and stops; the channel boxes are rebuilt when a
  // unit moves (its gap moves with it)
  buildStubs() {
    const U = this.units, sides = U.geos ? U.coverSides() : null;
    let k = 0;
    if (this.v5) { if (this.state.on && this.unitGaps().sig !== this._gapSig) this.build(); }
    else if (sides && this.state.on) {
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

  // ------------------------------------------------------------------ Version 5: the v15 channel ends of every unit
  // unit-frame point (cm) -> the unit's wall frame (unfolded s, y), through the unit's own instance matrix
  unfolder(u, f = this.unitFrame(u)) {
    const M = this.units.unitMatrix(u, new THREE.Matrix4()), v = new THREE.Vector3();
    return (p) => {
      v.set(p[0] / 100, p[1] / 100, 0).applyMatrix4(M);
      const c = this.wallCoords(f.wall, v.x / CM, v.z / CM);
      return [c.s, f.surf === 'wall' ? v.y / CM : f.surf === 'floor' ? -c.d : this.H + c.d];
    };
  }
  // per v15 unit: its type's two channel END points (inside the notches) and M (the line point), unfolded
  v15Ends(u) {
    const T = this.v15?.types?.[String(u.tilt)];
    const f = T && this.unitFrame(u);
    if (!f) return null;
    const to2 = this.unfolder(u, f);
    return { f, ends: T.ends.map((e) => to2(e.p)), M: to2(T.M), d: T.d };
  }
  // the line a v15 unit sits on (both channel ends on it, within 1 mm) and the gap [t0, t1] (0..1) between those ends
  unitGaps() {
    const byLine = new Map(); let sig = '';
    // Version 5 is free placement now (artist, Dec 13): the channels are never cut inside a unit (uncut covers)
    if (!this.v5 || this.free || !this.v15 || !this.units?.units) return { byLine, sig };
    this.units.units.forEach((u) => {
      if (!this.isV4Unit(u) || u.hidden) return;
      const E = this.v15Ends(u); if (!E) return;
      this.lines.forEach((l, li) => {
        if (l.wall !== E.f.wall || l.surf !== E.f.surf) return;
        const [p, q] = this.ends(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]);
        const dv = [(q[0] - p[0]) / L, (q[1] - p[1]) / L];
        const ts = [];
        for (const e of E.ends) {
          const rx = e[0] - p[0], ry = e[1] - p[1], t = rx * dv[0] + ry * dv[1], dist = Math.abs(rx * dv[1] - ry * dv[0]);
          if (dist > 0.1 || t < -0.5 || t > L + 0.5) return;
          ts.push(t / L);
        }
        const g = [Math.max(0, Math.min(...ts)), Math.min(1, Math.max(...ts))];
        (byLine.get(li) ?? byLine.set(li, []).get(li)).push(g);
        sig += `${li}:${g[0].toFixed(5)},${g[1].toFixed(5)};`;
      });
    });
    return { byLine, sig };
  }

  // ------------------------------------------------------------------ check: does a channel pass through both straight
  // sides of the REAL cover outline of every unit? The two long edges of the GLB cover hull go through the unit's
  // instance matrix, into the unit's wall frame (unfolded), and are intersected with every line on that surface.
  // Version 5 also: the unit's v15 notch line (through M at the type angle, cad/out_v15/chans.json) IS that channel -
  // both channel end points inside the notches and M lie on it (<= 1 mm), and its measured angle = the type.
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
      const E = this.v5 ? this.v15Ends(u) : null;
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
        const rec = { line: l.id, kind: l.kind, onSeg, sides: sd, minEndMm: Math.min(...sd.map((x) => x.endMm)) };
        // the angle the line really makes with square-to-the-unit axis (geometry, not the stored type)
        rec.realTilt = +wrap90(Math.atan2(f.ax[1], f.ax[0]) / D2R - Math.atan2(dv[0], -dv[1]) / D2R).toFixed(2);
        if (E) {
          const dist = (pt) => Math.abs((pt[0] - p[0]) * dv[1] - (pt[1] - p[1]) * dv[0]) * 10;
          rec.endDistMm = +Math.max(...E.ends.map(dist)).toFixed(2);
          rec.mDistMm = +dist(E.M).toFixed(2);
          rec.notch = rec.endDistMm <= 1 && rec.mDistMm <= 1 && Math.abs(Math.abs(rec.realTilt) - Math.abs(u.tilt)) < 0.1;
        }
        const score = (r) => (r.notch ? 1000 : 0) + r.minEndMm;
        if (onSeg && (!best || score(rec) > score(best))) best = rec;
      }
      const ok = !!best && best.minEndMm >= W_CM * 10 / 2 && (!this.v5 || !!best.notch);
      out.push({ id: u.id, wall: f.wall, surf: f.surf, tilt: u.tilt, ok, ...(best ?? { line: null }) });
    }
    return { n: out.length, bad: out.filter((r) => !r.ok).map((r) => r.id), minEndMm: out.length ? Math.min(...out.map((r) => r.minEndMm ?? -1)) : null, units: out };
  }
}

// the v4 walls in order (the generator's ORDER; W-window carries no squares)
export const G_ORDER = ['W-chamfer', 'N-west', 'N-east', 'E', 'S-west', 'W-south', 'W-north', 'W-window'];

// separating-axis overlap of two convex polygons ([[x, y], ...])
function satHit(A, B) {
  for (const P of [A, B]) for (let i = 0; i < P.length; i++) {
    const a = P[i], b = P[(i + 1) % P.length], n = [a[1] - b[1], b[0] - a[0]];
    const pa = A.map((p) => p[0] * n[0] + p[1] * n[1]), pb = B.map((p) => p[0] * n[0] + p[1] * n[1]);
    if (Math.max(...pa) < Math.min(...pb) - 1e-9 || Math.max(...pb) < Math.min(...pa) - 1e-9) return false;
  }
  return true;
}

// intersect the infinite line p + t dv with the segment a-b: {t (along the line), s (0..1 along a-b)} or null
function cross2(p, dv, a, b) {
  const e = [b[0] - a[0], b[1] - a[1]];
  const den = dv[0] * e[1] - dv[1] * e[0];
  if (Math.abs(den) < 1e-12) return null;
  const rx = a[0] - p[0], ry = a[1] - p[1];
  const t = (rx * e[1] - ry * e[0]) / den, s = (rx * dv[1] - ry * dv[0]) / den;
  return s >= 0 && s <= 1 ? { t, s } : null;
}
