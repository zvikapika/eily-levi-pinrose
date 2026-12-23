// "Export 3D for SketchUp": the CURRENT space (whatever is on screen: room, channels, Pinroses, 3D channels...) as
//   - COLLADA .dae  (SketchUp Pro / Make / free web all import it): metres, Z up (<unit meter="1"/>, <up_axis>Z_UP</up_axis>),
//                   one named node per object inside one node per category (-> separate SketchUp groups to tag / hide),
//                   one material per category, each Pinrose type a shared definition (<library_nodes> + <instance_node>,
//                   the way SketchUp itself writes components)
//   - GLB           (same structure, glTF = metres, Y up)
//   - STL           (one mesh, millimetres, Z up)
// The model is collected once (buildExportModel) and written by the three writers, so the files always agree.
import * as THREE from 'three';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';
import { STLExporter } from 'three/addons/exporters/STLExporter.js';
import { mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';
import { UNIT_PARAMS } from './units.js';

const CM = 0.01;
// three world (metres, Y up, X = plan east, Z = plan south) -> SketchUp (Z up, Y = plan north): (x, y, z) -> (x, -z, y)
export const Y_TO_Z = new THREE.Matrix4().makeRotationX(Math.PI / 2);

// category -> default colour (the sim's colours); names are what she sees in SketchUp (groups + materials)
const CAT_COLOUR = {
  Walls: 0xf2f0ea, Walls_excluded: 0xe6e3dc, Glass_vitrine: 0xbfd8e0, Glass_doors: 0x1e1f22, Skirting: 0x3b3b3b,
  Floor: 0x8d8a85, Ceiling: 0xdedbd5, CeilingGrid: 0xf4f4f2, Sockets: 0xf7f7f5, Pier: 0xb9ad9a, Window: 0xa9cfe2,
  Wall_features: 0xff5a5a, Partitions: 0xa8784c, Light_fixtures: 0x222222, Other: 0x999999,
  Channel_3D: 0xffffff, Pinrose: 0xffffff,
};
export const tiltKey = (t) => (t === 0 ? 't0' : (t > 0 ? 'p' : 'm') + Math.abs(t));
export const tiltName = (t) => (t === 0 ? '0' : (t > 0 ? '+' : '') + t);
const fmtMm = (cm) => String(Math.round(cm * 10));

function shown(o) { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; }

// split a world matrix into rigid (rotation + translation) and the scale that is baked into the vertices
function splitMatrix(M) {
  const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3();
  M.decompose(p, q, s);
  return { rigid: new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1)), scale: s, flip: M.determinant() < 0 };
}
const geoCache = new WeakMap(); // source geometry -> position-only indexed geometry
function cleanGeo(src) {
  let g = geoCache.get(src);
  if (g) return g;
  g = new THREE.BufferGeometry();
  g.setAttribute('position', src.attributes.position.clone());
  if (src.index) g.setIndex(src.index.clone());
  else g = mergeVertices(g, 1e-7);
  g.name = src.name;
  geoCache.set(src, g);
  return g;
}
// geometry for a part: shared when the scale is 1 (same source -> same geometry -> instanced / reused by the writers)
function bakedGeo(src, scale, flip) {
  const base = cleanGeo(src);
  const unit = Math.abs(scale.x - 1) < 1e-6 && Math.abs(scale.y - 1) < 1e-6 && Math.abs(scale.z - 1) < 1e-6;
  if (unit && !flip) return base;
  const g = base.clone();
  g.scale(scale.x, scale.y, scale.z);
  if (flip !== (scale.x * scale.y * scale.z < 0)) { // winding: reverse once if the matrix mirrors
    const ix = g.index.array;
    for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
  }
  return g;
}

// ---------------------------------------------------------------------------------------------- collect
// sim = { scene, room, units, grid, v4, space, sponge, partitions, lighting, versionName }
// opts = { ceiling: bool (ceiling planes), lights: bool (spot fixtures), printed: bool (printed per-type covers) }
export function buildExportModel(sim, opts = {}) {
  const o = { ceiling: false, lights: false, printed: true, ...opts };
  const { scene, room, units, grid, v4, space, sponge, partitions, lighting } = sim;
  scene.updateMatrixWorld(true);
  const cats = new Map(); // name -> {name, colour, items: []}
  const mats = new Map(); // material name -> {name, colour}
  const protos = new Map(); // key -> {key, name, parts: [{name, geo, mat, matrix}]}
  const claimed = new Set();
  const mat = (name, colour) => { if (!mats.has(name)) mats.set(name, { name, colour: new THREE.Color(colour ?? CAT_COLOUR[name] ?? 0xcccccc) }); return mats.get(name); };
  const cat = (name) => { if (!cats.has(name)) cats.set(name, { name, items: [] }); return cats.get(name); };
  // an object = list of [sourceGeometry, worldMatrix, material, partName]; its node frame = the first part's rigid frame
  const addObject = (catName, name, parts, matName = catName) => {
    if (!parts.length) return null;
    const objRigid = splitMatrix(parts[0][1]).rigid, inv = objRigid.clone().invert();
    const item = { name, matrix: objRigid, parts: [] };
    for (const [src, W, m, pn] of parts) {
      const local = inv.clone().multiply(W);
      const { rigid, scale, flip } = splitMatrix(local);
      item.parts.push({ name: pn ?? name, geo: bakedGeo(src, scale, flip), mat: m ?? mat(matName), matrix: rigid });
    }
    cat(catName).items.push(item);
    return item;
  };
  const instM = (mesh, i) => { const m = new THREE.Matrix4(); mesh.getMatrixAt(i, m); return m.premultiply(mesh.matrixWorld); };

  // ---- room: walls (window opening cut out), glass, skirting, doors, floor, ceiling
  const windows = room.features.filter((f) => f.type === 'window');
  const wallCount = {};
  for (const m of room.wallMeshes ?? []) {
    claimed.add(m);
    const { wallId, kind } = m.userData;
    const c = kind === 'glass' ? 'Glass_vitrine' : kind === 'excluded' ? 'Walls_excluded' : 'Walls';
    const k = (wallCount[wallId] = (wallCount[wallId] ?? 0) + 1);
    const w = room.wall(wallId), segs = w?.segs ?? [];
    const seg = segs[k - 1];
    const p = m.geometry.parameters; // BoxGeometry(len, H, th) centred
    const holes = seg ? windows.filter((f) => f.wall === wallId && f.s > seg.s0 - 1e-6 && f.s < seg.s0 + seg.len + 1e-6) : [];
    if (!holes.length || !p) { addObject(c, `${wallId}${segs.length > 1 ? '_' + k : ''}`, [[m.geometry, m.matrixWorld, null, wallId]]); continue; }
    // the wall with real openings: boxes around each window rectangle (local x along the wall, y up from the centre)
    const L = p.width, H = p.height, T = p.depth, pieces = [];
    const box = (x0, x1, y0, y1) => { if (x1 - x0 > 1e-5 && y1 - y0 > 1e-5) pieces.push([new THREE.BoxGeometry(x1 - x0, y1 - y0, T), m.matrixWorld.clone().multiply(new THREE.Matrix4().makeTranslation((x0 + x1) / 2, (y0 + y1) / 2, 0)), null, wallId]); };
    const hs = holes.map((f) => { const xc = (f.s - seg.s0) * CM - L / 2, yc = f.h * CM - H / 2; return [Math.max(-L / 2, xc - f.w * CM / 2), Math.min(L / 2, xc + f.w * CM / 2), Math.max(-H / 2, yc - f.hgt * CM / 2), Math.min(H / 2, yc + f.hgt * CM / 2)]; }).sort((a, b) => a[0] - b[0]);
    let x = -L / 2;
    for (const [x0, x1, y0, y1] of hs) { box(x, x0, -H / 2, H / 2); box(x0, x1, -H / 2, y0); box(x0, x1, y1, H / 2); x = x1; }
    box(x, L / 2, -H / 2, H / 2);
    addObject(c, `${wallId}${segs.length > 1 ? '_' + k : ''} (window opening)`, pieces);
  }
  let nSk = 0, nDoor = 0;
  const doorParts = [];
  for (const m of room.group.children) {
    if (!m.isMesh || claimed.has(m)) continue;
    if (m.userData.skirting) { claimed.add(m); addObject('Skirting', `Skirting_${++nSk}`, [[m.geometry, m.matrixWorld]]); }
    else if (m.material === room.frameMat) { claimed.add(m); doorParts.push([m.geometry, m.matrixWorld, null, `Frame_${++nDoor}`]); }
  }
  if (doorParts.length) addObject('Glass_doors', 'Glass_doors', doorParts);
  if (room.floorMesh) { claimed.add(room.floorMesh); addObject('Floor', 'Floor', [[room.floorMesh.geometry, room.floorMesh.matrixWorld]]); }
  for (const m of [room.ceiling, ...(room.lowCeilings ?? [])].filter(Boolean)) {
    claimed.add(m);
    if (o.ceiling) addObject('Ceiling', m === room.ceiling ? 'Ceiling' : m.name === 'lowCeiling' ? 'Ceiling_entrance (H 2.34)' : 'Ceiling_drop', [[m.geometry, m.matrixWorld]]);
  }
  for (const n of ['ground']) room.group.children.filter((c) => c.name === n).forEach((c) => claimed.add(c));
  room.planOverlay?.traverse((c) => claimed.add(c));
  // wall features: sockets (plate + 2 holes), pier, window (glass + frame), other
  if (room.featGroup) {
    const byFeat = new Map();
    let cur = null;
    for (const c of room.featGroup.children) {
      if (c.userData.feature) cur = c.userData.feature;
      if (!cur) continue;
      if (!byFeat.has(cur)) byFeat.set(cur, []);
      c.updateMatrixWorld(true);
      c.traverse((x) => { if (x.isMesh) { claimed.add(x); byFeat.get(cur).push([x.geometry, x.matrixWorld, x.material === room.featMats?.frame ? mat(x === c ? 'Window_frame' : 'Socket_holes', 0x55585c) : null, x.userData.feature ? 'plate' : 'detail']); } });
    }
    for (const f of room.features) {
      const parts = byFeat.get(f.id); if (!parts?.length) continue;
      const c = f.type === 'socket' ? 'Sockets' : f.type === 'pier' ? 'Pier' : f.type === 'window' ? 'Window' : 'Wall_features';
      addObject(c, `${f.type === 'socket' ? 'Socket' : f.type === 'pier' ? 'Pier' : f.type === 'window' ? 'Window' : 'Feature'}_${f.id} (${f.wall})`, parts);
    }
  }

  // ---- the real ceiling grid
  if (grid?.ceil) {
    grid.ceil.children.forEach((m, i) => { claimed.add(m); if (m.isMesh && shown(m)) addObject('CeilingGrid', `CeilingGrid_${i + 1}`, [[m.geometry, m.matrixWorld]]); });
  }

  // ---- channels on walls / floor / ceiling (Versions 4-7 grid): one object per line, its pieces (split at wall corners)
  const thickName = (w, d) => `Channel_thick_${fmtMm(d)}x${fmtMm(w)}`;
  if (v4?.mesh) {
    claimed.add(v4.mesh); claimed.add(v4.stubs);
    if (shown(v4.mesh)) {
      const byLine = new Map();
      for (let i = 0; i < v4.mesh.count; i++) { const li = v4.instLine[i]; if (!byLine.has(li)) byLine.set(li, []); byLine.get(li).push(i); }
      for (const [li, idx] of byLine) {
        const l = v4.lines[li], [w, d] = v4.dims(l), thick = v4.isThick(l);
        const c = thick ? thickName(w, d) : `Channel_thin_${fmtMm(d)}x${fmtMm(w)}`;
        addObject(c, `${l.id} ${l.surf} ${l.wall} (${l.kind})`, idx.map((i, k) => [v4.box, instM(v4.mesh, i), mat(c, 0xffffff), `piece_${k + 1}`]));
      }
    }
    if (shown(v4.stubs)) for (let i = 0; i < v4.stubs.count; i++) addObject('Channel_stubs', `stub_${i + 1}`, [[v4.box, instM(v4.stubs, i), mat('Channel_stubs', 0xe9d9b8)]]);
  }
  // ---- channels in free 3D space: one object per structure (path), one part per segment
  if (space) {
    for (const m of [space.mesh, space.selMesh, space.nodes, space.preview, space.cursor, space.axisLine]) if (m) claimed.add(m);
    space.gizmo?.traverse((x) => claimed.add(x));
    if (shown(space.group)) {
      space.group.updateMatrixWorld(true);
      for (const p of space.paths) {
        const [w, d] = space.dims(p), thick = p.kind === 'thick';
        const mn = `Channel_3D_${thick ? 'thick' : 'thin'}_${fmtMm(d)}x${fmtMm(w)}`;
        const parts = space.segs(p).map(([a, b], i) => [space.box, space.segMatrix(p, a, b).premultiply(space.group.matrixWorld), mat(mn, 0xffffff), `segment_${i + 1}`]);
        addObject('Channel_3D', `${p.id} (${thick ? 'thick' : 'thin'}, ${parts.length} segments)`, parts);
      }
    }
  }
  // ---- older grids: sponge (Version 3) and the drawn profiles (Versions 1-2)
  if (sponge?.group) {
    sponge.group.traverse((m) => {
      if (!m.isMesh) return;
      claimed.add(m);
      if (!shown(m)) return;
      const thick = /thick/.test(m.name) || m.userData.kind === 'thick';
      const c = thick ? 'Channel_thick_17x30' : 'Channel_thin_17x17';
      if (m.isInstancedMesh) for (let i = 0; i < m.count; i++) addObject(c, `sponge_${m.name || 'line'}_${i + 1}`, [[m.geometry, instM(m, i), mat(c, 0xffffff)]]);
      else addObject(c, `sponge_${m.name || 'line'}`, [[m.geometry, m.matrixWorld, mat(c, 0xffffff)]]);
    });
  }
  for (const m of grid?.lineMeshes ?? []) {
    claimed.add(m);
    if (m.isMesh && shown(m)) addObject('Channel_thin_17x17', `${m.userData.lineId ?? 'line'}`, [[m.geometry, m.matrixWorld, mat('Channel_thin_17x17', 0xffffff)]]);
  }
  grid?.prof?.traverse((x) => { if (x.isMesh && !claimed.has(x)) { claimed.add(x); if (shown(x)) addObject('Channel_thin_17x17', x.userData.lineId ?? 'profile', [[x.geometry, x.matrixWorld, mat('Channel_thin_17x17', 0xffffff)]]); } });

  // ---- partitions (rotating cork panels + the linkage)
  if (partitions?.group) {
    let k = 0;
    for (const g of partitions.group.children) {
      const parts = [];
      const pm = (x) => x.material === partitions.panelMat ? mat('Partition_cork', 0xa8784c) : x.material === partitions.aluMat ? mat('Partition_aluminium', 0xc9ccd0) : x.material === partitions.metalMat ? mat('Partition_steel', 0x55595f) : x.material === partitions.motorMat ? mat('Partition_motor', 0x202226) : mat('Partitions');
      g.traverse((x) => { if (x.isMesh) { claimed.add(x); if (shown(x) && !x.userData.lineId) parts.push([x.geometry, x.matrixWorld, pm(x)]); } });
      const isPanel = g.children.some((x) => x.userData?.partIndex !== undefined);
      if (parts.length) addObject('Partitions', isPanel ? `Partition_${++k}` : 'Partition_mechanism', parts);
    }
  }

  // ---- Pinroses: one shared definition per printed type (cover + bracket + ring + funnel, rest pose)
  if (units?.units?.length && units.geos) {
    for (const m of units.group.children) claimed.add(m);
    // funnel rest pose (spin 0) = pivot (back face of the clamp ring) * wobble, as in Units.animate
    const funnelLocal = new THREE.Matrix4().makeTranslation(0, 0, UNIT_PARAMS.pivotZ ?? 0).multiply(new THREE.Matrix4().makeRotationX(THREE.MathUtils.degToRad(UNIT_PARAMS.wobbleDeg ?? 0)));
    const white = mat('Pinrose_cover', 0xffffff), tan = mat('Pinrose_funnel', 0xead6aa), ringM = mat('Pinrose_ring', 0xf0ede6), brM = mat('Pinrose_bracket', 0xffffff);
    const protoFor = (u) => {
      const typed = u.tilt !== undefined && u.tilt !== null;
      let coverMesh = null, key, label;
      if (typed && o.printed && units.v15?.[`v17:${u.tilt}`]) { coverMesh = units.v15[`v17:${u.tilt}`]; key = 'v17_' + tiltKey(u.tilt); label = `Pinrose_${tiltName(u.tilt)}`; }
      else if (typed && units.v15On) { coverMesh = units.coverMeshFor(u); key = coverMesh.name + '_' + tiltKey(u.tilt); label = `Pinrose_${tiltName(u.tilt)}`; }
      else { coverMesh = units.cover; key = 'generic'; label = 'Pinrose_generic'; }
      if (!protos.has(key)) {
        const I = new THREE.Matrix4();
        protos.set(key, { key, name: label, parts: [
          { name: 'cover', geo: cleanGeo(coverMesh.geometry), mat: white, matrix: I },
          { name: 'bracket', geo: cleanGeo(units.geos.bracket), mat: brM, matrix: I },
          { name: 'ring', geo: cleanGeo(units.geos.ring), mat: ringM, matrix: I },
          { name: 'funnel', geo: cleanGeo(units.geos.funnel), mat: tan, matrix: funnelLocal.clone() },
        ] });
      }
      return protos.get(key);
    };
    units.units.forEach((u, i) => {
      if (u.hidden) return;
      const base = units.unitMatrix(u, new THREE.Matrix4()).premultiply(units.group.matrixWorld);
      const pr = protoFor(u);
      const { rigid } = splitMatrix(base);
      cat(pr.name).items.push({ name: `${pr.name}_${u.id ?? i + 1} (${u.wall}${u.wall === 'AIR' ? '' : ` s ${Math.round(u.s)} h ${Math.round(u.h)}`}, rot ${Math.round(u.rot)})`, matrix: rigid, proto: pr.key });
    });
  }

  // ---- spot light fixtures
  for (const s of lighting?.spots ?? []) {
    claimed.add(s.fixture);
    if (o.lights && s.fixture) addObject('Light_fixtures', `Spot_${lighting.spots.indexOf(s) + 1}`, [[s.fixture.geometry, s.fixture.matrixWorld]]);
  }
  // ---- anything else on screen that is a real solid (so nothing silently goes missing)
  const other = [];
  scene.traverse((x) => {
    if (!x.isMesh || claimed.has(x) || !shown(x) || x.isInstancedMesh && x.count === 0) return;
    if (x.material?.transparent && x.material.opacity < 0.5) return; // helpers / glows
    if (x.material?.isMeshBasicMaterial || x.material?.isSpriteMaterial) return;
    other.push(x);
  });
  for (const x of other) addObject('Other', x.name || x.parent?.name || 'object', x.isInstancedMesh ? Array.from({ length: x.count }, (_, i) => [x.geometry, instM(x, i)]) : [[x.geometry, x.matrixWorld]]);

  // order: room first, then the grid, channels, Pinroses
  const ORDER = ['Walls', 'Walls_excluded', 'Glass_vitrine', 'Glass_doors', 'Skirting', 'Window', 'Pier', 'Sockets', 'Wall_features', 'Floor', 'Ceiling', 'CeilingGrid', 'Partitions'];
  const rank = (n) => { const i = ORDER.indexOf(n); return i >= 0 ? i : n.startsWith('Channel_thick') ? 20 : n.startsWith('Channel_thin') ? 21 : n.startsWith('Channel') ? 22 : n.startsWith('Pinrose') ? 30 : 40; };
  const list = [...cats.values()].filter((c) => c.items.length).sort((a, b) => rank(a.name) - rank(b.name) || a.name.localeCompare(b.name, 'en', { numeric: true }));
  for (const c of list) mat(c.name); // a material per category (Pinroses keep cover / ring / funnel materials)
  return { cats: list, mats, protos, opts: o, versionName: sim.versionName ?? '', other: other.length };
}

export function modelStats(model) {
  const by = {};
  let tris = 0;
  const pt = (g) => (g.index ? g.index.count : g.attributes.position.count) / 3;
  for (const c of model.cats) {
    by[c.name] = c.items.length;
    for (const it of c.items) {
      if (it.proto) tris += model.protos.get(it.proto).parts.reduce((s, p) => s + pt(p.geo), 0);
      else tris += it.parts.reduce((s, p) => s + pt(p.geo), 0);
    }
  }
  return { by, objects: Object.values(by).reduce((a, b) => a + b, 0), tris: Math.round(tris) };
}

// ---------------------------------------------------------------------------------------------- COLLADA
const xmlEsc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const ncname = (s) => String(s).replace(/[^A-Za-z0-9_.-]/g, '_').replace(/^([^A-Za-z_])/, '_$1');
const num = (v, d = 6) => { const s = v.toFixed(d); return s.includes('.') ? s.replace(/\.?0+$/, '') || '0' : s; };
const rowMajor = (M) => { const e = M.elements, out = []; for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) out.push(num(e[c * 4 + r], 7)); return out.join(' '); };

export function modelToDAE(model, { title = 'Pinrose gallery' } = {}) {
  const now = new Date().toISOString().replace(/\.\d+Z$/, 'Z');
  const geoIds = new Map(), geoXml = [], matIds = new Map();
  for (const m of model.mats.values()) matIds.set(m, ncname('mat_' + m.name));
  const used = new Set();
  const geoId = (g, hint) => {
    if (geoIds.has(g)) return geoIds.get(g);
    const id = ncname(`geo${geoIds.size + 1}_${hint}`.slice(0, 60));
    geoIds.set(g, id);
    const P = g.attributes.position.array, n = g.attributes.position.count;
    const pos = new Array(n * 3);
    for (let i = 0; i < n * 3; i++) pos[i] = num(P[i], 6);
    const ix = g.index ? g.index.array : Array.from({ length: n }, (_, i) => i);
    geoXml.push(`<geometry id="${id}" name="${xmlEsc(hint)}"><mesh>` +
      `<source id="${id}-pos"><float_array id="${id}-pos-arr" count="${n * 3}">${pos.join(' ')}</float_array>` +
      `<technique_common><accessor source="#${id}-pos-arr" count="${n}" stride="3"><param name="X" type="float"/><param name="Y" type="float"/><param name="Z" type="float"/></accessor></technique_common></source>` +
      `<vertices id="${id}-vtx"><input semantic="POSITION" source="#${id}-pos"/></vertices>` +
      `<triangles count="${ix.length / 3}" material="m0"><input semantic="VERTEX" source="#${id}-vtx" offset="0"/><p>${Array.prototype.join.call(ix, ' ')}</p></triangles>` +
      `</mesh></geometry>`);
    return id;
  };
  const instGeo = (p, hint) => { used.add(p.mat); return `<instance_geometry url="#${geoId(p.geo, hint)}"><bind_material><technique_common><instance_material symbol="m0" target="#${matIds.get(p.mat)}"/></technique_common></bind_material></instance_geometry>`; };
  const isI = (M) => M.equals(new THREE.Matrix4());
  let nid = 0;
  const nodeId = (s) => ncname(`n${++nid}_${s}`.slice(0, 50));
  const partNode = (p, hint) => `<node id="${nodeId(p.name)}" name="${xmlEsc(p.name)}">${isI(p.matrix) ? '' : `<matrix>${rowMajor(p.matrix)}</matrix>`}${instGeo(p, hint)}</node>`;
  // shared Pinrose definitions
  const libNodes = [];
  const protoId = new Map();
  for (const pr of model.protos.values()) {
    const id = ncname('def_' + pr.key);
    protoId.set(pr.key, id);
    libNodes.push(`<node id="${id}" name="${xmlEsc(pr.name)}">${pr.parts.map((p) => partNode(p, pr.key + '_' + p.name)).join('')}</node>`);
  }
  const sceneNodes = [];
  for (const c of model.cats) {
    const kids = c.items.map((it) => {
      const M = Y_TO_Z.clone().multiply(it.matrix);
      let body;
      if (it.proto) body = `<instance_node url="#${protoId.get(it.proto)}"/>`;
      else if (it.parts.length === 1 && isI(it.parts[0].matrix)) body = instGeo(it.parts[0], c.name);
      else body = it.parts.map((p) => partNode(p, c.name)).join('');
      return `<node id="${nodeId(it.name)}" name="${xmlEsc(it.name)}"><matrix>${rowMajor(M)}</matrix>${body}</node>`;
    });
    sceneNodes.push(`<node id="${nodeId(c.name)}" name="${xmlEsc(c.name)}">\n${kids.join('\n')}\n</node>`);
  }
  for (const pr of model.protos.values()) for (const p of pr.parts) used.add(p.mat);
  const effects = [], materials = [];
  for (const m of model.mats.values()) {
    if (!used.has(m)) continue;
    const id = matIds.get(m), c = m.colour.getRGB({}, THREE.SRGBColorSpace); // display (sRGB) values, as SketchUp shows them
    effects.push(`<effect id="${id}-fx"><profile_COMMON><technique sid="common"><lambert><diffuse><color>${num(c.r, 4)} ${num(c.g, 4)} ${num(c.b, 4)} 1</color></diffuse></lambert></technique></profile_COMMON></effect>`);
    materials.push(`<material id="${id}" name="${xmlEsc(m.name)}"><instance_effect url="#${id}-fx"/></material>`);
  }
  return `<?xml version="1.0" encoding="utf-8"?>
<COLLADA xmlns="http://www.collada.org/2005/11/COLLADASchema" version="1.4.1">
<asset><contributor><authoring_tool>Pinrose gallery simulator (sim/src/export3d.js)</authoring_tool><comments>${xmlEsc(`${title}${model.versionName ? ' - ' + model.versionName : ''}. Units: metres (1 unit = 1 m). Z up, Y = plan north.`)}</comments></contributor><created>${now}</created><modified>${now}</modified><unit meter="1" name="meter"/><up_axis>Z_UP</up_axis></asset>
<library_effects>
${effects.join('\n')}
</library_effects>
<library_materials>
${materials.join('\n')}
</library_materials>
<library_geometries>
${geoXml.join('\n')}
</library_geometries>
<library_nodes>
${libNodes.join('\n')}
</library_nodes>
<library_visual_scenes>
<visual_scene id="scene" name="${xmlEsc(title)}">
${sceneNodes.join('\n')}
</visual_scene>
</library_visual_scenes>
<scene><instance_visual_scene url="#scene"/></scene>
</COLLADA>
`;
}

// ---------------------------------------------------------------------------------------------- three scene (GLB / STL)
// Y up, metres (glTF convention). zUpMm = true -> the STL frame (mm, Z up)
export function modelToObject3D(model, { zUpMm = false } = {}) {
  const root = new THREE.Group();
  root.name = 'Pinrose_gallery';
  if (zUpMm) { root.matrixAutoUpdate = false; root.matrix.copy(Y_TO_Z).multiply(new THREE.Matrix4().makeScale(1000, 1000, 1000)); }
  const tm = new Map();
  const tmat = (m) => { if (!tm.has(m)) { const x = new THREE.MeshStandardMaterial({ color: m.colour, roughness: 0.7 }); x.name = m.name; tm.set(m, x); } return tm.get(m); };
  const place = (o, M) => { o.matrixAutoUpdate = false; o.matrix.copy(M); return o; };
  const partMesh = (p) => { const me = place(new THREE.Mesh(p.geo, tmat(p.mat)), p.matrix); me.name = p.name; return me; };
  for (const c of model.cats) {
    const g = new THREE.Group(); g.name = c.name; root.add(g);
    for (const it of c.items) {
      const parts = it.proto ? model.protos.get(it.proto).parts : it.parts;
      const o = place(new THREE.Group(), it.matrix); o.name = it.name;
      for (const p of parts) o.add(partMesh(p));
      g.add(o);
    }
  }
  root.updateMatrixWorld(true);
  return root;
}
export async function modelToGLB(model) {
  return new GLTFExporter().parseAsync(modelToObject3D(model), { binary: true });
}
export function modelToSTL(model) {
  return new STLExporter().parse(modelToObject3D(model, { zUpMm: true }), { binary: true });
}
