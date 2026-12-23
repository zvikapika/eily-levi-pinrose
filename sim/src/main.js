import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import roomData from '../room.json';
import roomV7 from '../room_v7.json'; // Version 7: the measured space (tools/grid_ref/grid_v7.py)
import { Room, CM } from './room.js';
import { Units } from './units.js';
import { Lighting } from './lights.js';
import { Grid } from './grid.js';
import { Partitions } from './partitions.js';
import { STLExporter } from 'three/addons/exporters/STLExporter.js';
import { buildExportModel, modelStats, modelToDAE, modelToGLB, modelToSTL } from './export3d.js';
import { generateLayout, layoutToJSON, parseLayout, mulberry32 } from './layout.js';
import V1_LAYOUT from '../layouts/eily_version_1_2026-11-28.json';
import START_LAYOUT from '../layouts/eily_version_2_2026-12-02.json'; // Eily's latest arrangement: the sim opens with it (and it is listed under Versions)
import { Sponge } from './sponge.js';
import { V4Grid, V4_NAME, V5_NAME, V6_NAME, V7_NAME, V7_DEMO_NAME } from './v4.js';
import { Space, demoPaths, toW, fromW } from './space.js';
import V15_META from '../assets/unit_v15.json'; // v15 covers per printed type: notch line (M, d) + channel end points (tools/build_v15_covers.py)
import V17_META from '../assets/unit_v17.json'; // v17 covers (9 types): channel point M + line per type (tools/build_v17_covers.py)
import V4_DATA from '../tools/grid_ref/grid_v4_square_spill.json'; // Version 4: square grid + floor / ceiling spill, 50 units on 7 printed types
import V6_DATA from '../tools/grid_ref/grid_v6_inner_square.json'; // Version 6: V4 grid + inner squares, 60 units on 9 printed types
import V7_DATA from '../tools/grid_ref/grid_v7_measured.json'; // Version 7: measured space, V5 grid principle on the real ceiling grid, 60 units
import { buildUI } from './ui.js';
import './style.css';

const UNIT_GLB = new URL('../assets/unit.glb', import.meta.url).href;
const UNIT_V15_GLB = new URL('../assets/unit_v15_uncut.glb', import.meta.url).href; // Version 5: uncut v15 cover (free placement)
const UNIT_V17_UNCUT_GLB = new URL('../assets/unit_v17_uncut.glb', import.meta.url).href; // Version 6: uncut v17 cover
const UNIT_V17_GLB = new URL('../assets/unit_v17.glb', import.meta.url).href; // Version 6: the 9 printed v17 covers (decimated)
const VER_NAME = { 4: V4_NAME, 5: V5_NAME, 6: V6_NAME, 7: V7_NAME };
const ROOMS = { v1: roomData, v7: roomV7 };
const EYE_HEIGHT_CM = 160;
const WALK_SPEED = 1.4; // m/s

const viewEl = document.getElementById('view');
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance', preserveDrawingBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.shadowMap.type = THREE.PCFShadowMap;
viewEl.append(renderer.domElement);
const labelRenderer = new CSS2DRenderer();
labelRenderer.domElement.className = 'labels';
viewEl.append(labelRenderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x2b2d31);

const room = new Room(roomData);
scene.add(room.group);
const units = new Units(room);
scene.add(units.group);
const lighting = new Lighting(scene, renderer, room);
const grid = new Grid(room);
scene.add(grid.group);
grid.setLines(grid.defaultLines());
const partitions = new Partitions(room);
scene.add(partitions.group);
const sponge = new Sponge(room);
scene.add(sponge.group);
const v4 = new V4Grid(room, units);
scene.add(v4.group);
// Version 7: channels in free 3D space (+ Pinroses on them)
const space = new Space(room);
scene.add(space.group);
v4.space = space;
// the printed stubs follow the units
{ const ur = units.refresh.bind(units); units.refresh = () => { ur(); v4.buildStubs(); }; }
// the window cuts the channels: rebuild them whenever the wall features change
{ const bf = room.buildFeatures.bind(room); room.buildFeatures = () => { bf(); sponge.build(); ui?.refreshSponge?.(); }; }

let b = room.bounds();
let center = new THREE.Vector3(((b.minX + b.maxX) / 2) * CM, 0, ((b.minY + b.maxY) / 2) * CM);

// ------------------------------------------------------------------ cameras
const persp = new THREE.PerspectiveCamera(60, 1, 0.02, 200);
persp.position.set(9.6, 12.5, 17.0);
const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.1, 100);
ortho.position.set(center.x, 30, center.z);
ortho.up.set(0, 0, -1); // plan north (−y) at the top of the screen, like the drawing
ortho.lookAt(center.x, 0, center.z);
ortho.zoom = 1;

const orbit = new OrbitControls(persp, renderer.domElement);
orbit.target.set(10.3, 0.3, 5.0);
orbit.enableDamping = true;
orbit.maxPolarAngle = Math.PI * 0.495;
orbit.zoomToCursor = true;          // the wheel zooms toward the point under the cursor (Eily: the view must not 'run away')
orbit.screenSpacePanning = true;
orbit.update();
const planCtl = new OrbitControls(ortho, renderer.domElement);
planCtl.target.set(center.x, 0, center.z);
planCtl.enableRotate = false;
planCtl.screenSpacePanning = true;
planCtl.mouseButtons = { LEFT: -1, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.PAN };
planCtl.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_PAN };
planCtl.enabled = false;
planCtl.update();
const walk = { isLocked: false, lock() {}, unlock() {} }; // pointer lock removed (Eily: walk got stuck) - see walkTo()
const walkLook = { yaw: Math.PI * 0.82, pitch: 0 };
let walkGo = null; // {from, to, yaw0, yaw1, pitch0, pitch1, t, dur}
// front (elevation) view of one wall: orthographic camera facing the wall; the near plane clips everything more than
// WALL_SLAB m in front of the wall, so only that wall, its units and its grid lines show
const WALL_SLAB = 0.7, WALL_CAM_D = 30;
const elev = new THREE.OrthographicCamera(-1, 1, 1, -1, WALL_CAM_D - WALL_SLAB, WALL_CAM_D + 0.4);
const elevCtl = new OrbitControls(elev, renderer.domElement);
elevCtl.enableRotate = false;
elevCtl.screenSpacePanning = true;
elevCtl.mouseButtons = { LEFT: -1, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.PAN };
elevCtl.touches = { ONE: THREE.TOUCH.PAN, TWO: THREE.TOUCH.DOLLY_PAN };
elevCtl.enabled = false;
let walkPose = { pos: new THREE.Vector3(9.3, EYE_HEIGHT_CM * CM, 6.8), yaw: Math.PI * 0.82, pitch: 0 };
let orbitPose = null;

// wall labels (plan view)
const labels = new THREE.Group();
function buildLabels() {
for (const o of [...labels.children]) { labels.remove(o); o.element?.remove(); }
for (const w of room.walls) {
  if (w.kind === 'excluded') continue;
  const g = w.segs[Math.floor(w.segs.length / 2)];
  const div = document.createElement('div');
  div.className = `wall-label ${w.kind}`;
  div.textContent = w.id;
  div.title = room.mountable(w) ? `${w.label} — click to work on this wall from the front` : w.label;
  if (room.mountable(w)) {
    div.style.pointerEvents = 'auto';
    div.style.cursor = 'pointer';
    div.addEventListener('click', (e) => { e.stopPropagation(); viewWall(w.id); });
  }
  const o = new CSS2DObject(div);
  const mx = (g.a[0] + g.b[0]) / 2 + g.n[0] * 55, my = (g.a[1] + g.b[1]) / 2 + g.n[1] * 55;
  o.position.set(mx * CM, room.wallHeight * CM, my * CM);
  labels.add(o);
}
}
buildLabels();
scene.add(labels);
// CSS2DRenderer only checks each label's own .visible, not its parent's
function showLabels() { const v = (app.mode === 'plan' || app.mode === 'overview') && app.labelsOn; labels.children.forEach((o) => (o.visible = v)); }

// ------------------------------------------------------------------ app state
grid.partitions = partitions;
partitions.onRebuild = () => grid.buildLines();
const app = {
  room, units, lighting, grid, partitions, sponge, space, seed: 1,
  floorTool: null, floorKind: 'thin', floorStart: null, setOldLinesVisible, setFloorTool, seatWalls, seatFloor, deleteSelectedUnits, cycleTilt, flipTip, saveVersion, mode: 'overview', labelsOn: true, cutaway: true, unitDots: true,
  draw: { on: false, kind: 'line', start: null, curve: null, step: 5, snapUnits: true }, setDraw, deleteSelectedLine, onLinesChanged: null,
  exportCurve, exportJunctions,
  setAllMotors, editProfiles, exportSTL, export3D, export3DModel,
  setUnitDots(v) { app.unitDots = v; units.dots.visible = v && app.mode === 'overview'; },
  setMode, select, editSelected, viewWall, wallList, currentWall: null, setUnits, loadLayout, autosave, toast,
  setCeiling(v) { ceilingUser = v; applyCeiling(); },
  setLabels(v) { app.labelsOn = v; showLabels(); },
  setWallHeight(v) {
    room.setWallHeight(v);
    labels.children.forEach((o) => (o.position.y = v * CM));
    lighting.applyAll();
    lighting.buildFills();
    lighting.applyShadows();
    grid.build();
    partitions.rebuild();
    v4.build();
    applyCeiling();
    room.setOverlayVisible(app.mode === 'plan');
    units.refresh();
    ui.refreshSelection();
    autosave();
  },
  setOptionalWalls(v) {
    room.setOptionalEnabled(v);
    room.setOverlayVisible(app.mode === 'plan');
    const stranded = units.units.filter((u) => !room.mountable(room.wall(u.wall))).length;
    if (stranded) toast(`${stranded} unit(s) sit on walls that are now not mountable — move them or re-generate`, true);
    ui.refreshWalls();
    ui.refreshSelection();
    autosave();
  },
  setExcludedVisible(v) { room.wallMeshes.forEach((m) => { if (m.userData.kind === 'excluded') m.visible = v; }); },
  bulkRandomize, bulkDistribute,
  v4, v4Tool: null, v4Surf: 'auto', v4Brush: 90, v4BrushTilt: 0, versionName: null,
  v4SetTool, v4RemoveSelected, v4RemoveUnits, v4Undo, v4Rotate, v4Flip, v4Export, v4Import, openVersion4, openVersion5, openVersion6, openVersion7, openVersion7Demo, openGridVersion, openVersion,
  setRoomGeometry, spaceTool: null, spaceAxis: null, spacePlane: 'h', setSpaceTool, spaceAddTyped, spaceDropToFloor, spaceFinish, spaceEdit, spaceTurnUnit, socketReport: () => v4.socketReport(),
};
let ceilingUser = false;
let ui = null;
function applyCeiling() { room.setCeilingVisible(ceilingUser || app.mode === 'walk'); }

ui = buildUI(app);

function setUnits(list) {
  units.selected.clear();
  units.setUnits(list);
  ui.refreshSelection();
  autosave();
}
function loadLayout(d) {
  setRoomGeometry(d.room?.geometry ?? 'v1');
  if (d.room?.wallHeightCm) { app.setWallHeight(d.room.wallHeightCm); ui.wallHeight.set(d.room.wallHeightCm); }
  if (d.room?.optionalWallsEnabled !== undefined) { room.setOptionalEnabled(!!d.room.optionalWallsEnabled); ui.optional.checked = !!d.room.optionalWallsEnabled; ui.refreshWalls(); }
  if (d.seed !== undefined) app.seed = d.seed;
  const bad = d.units.filter((u) => !room.wall(u.wall));
  if (bad.length) throw new Error(`unknown wall id(s): ${[...new Set(bad.map((u) => u.wall))].join(', ')}`);
  lighting.fromJSON(d.lighting);
  ui.renderSpots();
  if (Array.isArray(d.lines)) grid.setLines(d.lines);
  else if (Array.isArray(d.profiles)) grid.setLines(d.profiles);
  if (d.partitions) partitions.fromJSON(d.partitions);
  sponge.fromJSON(d.sponge);
  sponge.setFloorLines(d.floorLines ?? []);
  // Version 4 square grid: on only in layouts that carry it; then the sponge grid and the older lines stay hidden
  v4.fromJSON(d.v4);
  space.fromJSON(d.space);
  if (app.spaceTool) setSpaceTool(null);
  app.v4Tool = null; v4.setPreview(null);
  if (v4.state.on) { sponge.set({ on: false }); setOldLinesVisible(false); }
  ui.refreshV4?.();
  ui.refreshSponge?.();
  if (d.led) { units.setLed({ ...units.led, ...d.led }); if (ui.ledOn) ui.ledOn.checked = !!units.led.on; }
  if (Array.isArray(d.wallFeatures)) {
    // features that are part of the room (e.g. the west window) always stay; the layout adds its own
    const builtin = room.features.filter((f) => f.builtin);
    room.data.wallFeatures = { items: [...builtin, ...d.wallFeatures.filter((f) => !f.builtin && !builtin.some((b) => b.id === f.id))] };
    room.buildFeatures();
  }
  // units left on walls that are no longer mountable (e.g. the glass facade) move to the nearest mountable wall
  let moved = 0;
  for (const u of d.units) {
    const w = room.wall(u.wall);
    if (room.mountable(w)) continue;
    if (!w) continue;
    const p = room.pointAt(w, u.s);
    const q = room.nearestMountable(p.x, p.y);
    u.wall = q.wall.id; u.s = q.s; moved++;
  }
  if (moved) toast(`${moved} unit(s) were on the glass / non-mountable walls and were moved to the nearest wall`, true);
  ui.refreshAll?.();
  const L = lighting.toJSON();
  ui.lighting.amb.set(L.ambient); ui.lighting.exp.set(L.exposure); ui.lighting.sh.checked = L.shadows;
  ui.lighting.wc.value = L.wallColor; ui.lighting.fc.value = L.floorColor;
  ui.wallTone?.set(room.wallTone);
  // units seated on the sponge grid are re-posed from their seat record with the current rule (a layout saved before
  // the real-outline fix keeps its segments / sides / tilts and gets the corrected offsets)
  for (const u of d.units) if (u.seat && !u.hidden && (u.seat.floor || sponge.off[u.wall] !== undefined)) sponge.place(u, u.seat.seg, u.seat.side, u.seat.tilt);
  space.reposeAll(d.units);
  setUnits(d.units);
  room.setOverlayVisible(app.mode === 'plan');
  ui.refreshSpace?.();
}

let saveTimer = 0;
function autosave() {
  clearTimeout(saveTimer);
  saveTimer = setTimeout(saveNow, 400);
}
// write the autosave (and the open Version 4's entry in the versions list) right away
function saveNow() {
  clearTimeout(saveTimer); saveTimer = 0;
  {
    const json = layoutToJSON(app);
    localStorage.setItem('pinrose.autosave', json);
    // a Version 4 layout keeps itself up to date in the versions list (her edits are never lost on reload)
    if (v4.state.on && app.versionName) {
      try {
        const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}');
        o[app.versionName] = { saved: Date.now(), units: units.units.length, json };
        localStorage.setItem('pinrose.versions', JSON.stringify(o));
        ui.renderVersions?.();
      } catch { toast('Could not save the version (browser storage full?) — use Export JSON', true); }
    }
  }
}
function openVersion(name, json) {
  if (saveTimer) { saveNow(); json = JSON.parse(localStorage.getItem('pinrose.versions') || '{}')[name]?.json ?? json; } // pending edits first
  app.versionName = name;
  loadLayout(parseLayout(json));
  ui.refreshV4?.();
}
// Version 4 from the grid file (fresh), on top of Version 2's room settings (lights, wall tone, window, motors)
// Version 5 = the same grid file opened as v15 units (own cover per type, channel into the notches) + thick dark lines
function openVersion4(fresh = false) { return openGridVersion(4, fresh); }
function openVersion5(fresh = false) { return openGridVersion(5, fresh); }
// Version 6 = grid_v6_inner_square.json: the V4 lines + inner squares, 60 units on the 9 v17 types (channel point on the line)
function openVersion6(fresh = false) { return openGridVersion(6, fresh); }
// Version 7 = the measured space (room_v7.json) + grid_v7_measured.json (V5 principle on the real ceiling grid, 13 sockets)
function openVersion7(fresh = false) { return openGridVersion(7, fresh); }
// "Version 7 + 3D demo": Version 7 with the example structure at the right corner (channels leaving the right wall into
// the space, standing, collapsing to the floor) and 3 of the 60 Pinroses moved onto it (still 60)
function openVersion7Demo(fresh = false) {
  const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}');
  if (!fresh && o[V7_DEMO_NAME]) return openVersion(V7_DEMO_NAME, o[V7_DEMO_NAME].json);
  openGridVersion(7, true, true);
  space.fromJSON({ paths: [] });
  for (const p of demoPaths(room, V7_DATA.rows?.wall)) space.addPath(p.nodes, p.kind, p.roll);
  // three Pinroses from the right wall go onto the structure (the count stays 60)
  const ids = ['P01', 'P02', 'P03'];
  const movers = units.units.filter((u) => u.wall === 'E' && !u.hidden).slice(-3);
  const spots = [[ids[0], 0, 0.55, 90, 25, 0], [ids[1], 1, 0.5, -90, -27, 0], [ids[2], 2, 0.45, 90, 45, 90]];
  movers.forEach((u, k) => { const [pid, seg, t, a, tau, face] = spots[k]; delete u.ref; space.placeUnit(u, pid, seg, t, a, tau, face); });
  setUnits(units.units);
  app.versionName = V7_DEMO_NAME;
  saveVersion(V7_DEMO_NAME);
  ui.refreshV4?.(); ui.refreshSpace?.();
}
// switch the room geometry: 'v1' = room.json (Versions 1-6), 'v7' = the measured space. Everything built on the walls
// is rebuilt (walls, ceiling grid, partitions, labels, light fills, plan camera)
function setRoomGeometry(id) {
  if (!ROOMS[id] || room.id === id) return false;
  room.setData(ROOMS[id]);
  grid.reset();
  partitions.cfg = room.data.partitions; if (partitions.cfg) partitions.build();
  try { sponge.build(); } catch { /* the sponge grid belongs to the old room */ }
  buildLabels(); showLabels();
  lighting.buildFills?.(); lighting.applyAll?.();
  b = room.bounds();
  center = new THREE.Vector3(((b.minX + b.maxX) / 2) * CM, 0, ((b.minY + b.maxY) / 2) * CM);
  planCtl.target.set(center.x, 0, center.z); ortho.position.set(center.x, 30, center.z); planCtl.update();
  v4.build(); space.build();
  applyCeiling();
  room.setOverlayVisible(app.mode === 'plan');
  onResize();
  ui?.refreshWalls?.(); ui?.refreshWallPick?.();
  return true;
}
function openGridVersion(ver, fresh = false, noSave = false) {
  const NAME = VER_NAME[ver] ?? V4_NAME;
  const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}');
  if (!fresh && o[NAME]) return openVersion(NAME, o[NAME].json);
  app.versionName = null;
  loadLayout(parseLayout(JSON.stringify(START_LAYOUT)));
  if (ver === 7) {
    // the measured room: its own geometry, height 286, its sockets + window; no 3D channels yet
    setRoomGeometry('v7');
    app.setWallHeight(room.data.wallHeightCm); ui.wallHeight?.set(room.data.wallHeightCm);
    room.buildFeatures();
    space.fromJSON({ paths: [] });
  }
  const rpm = Object.fromEntries(START_LAYOUT.units.map((u) => [u.id, { rpm: u.rpm, dir: u.dir, on: u.on }]));
  const list = v4.importData(ver === 7 ? V7_DATA : ver === 6 ? V6_DATA : V4_DATA, rpm, ver);
  v4.set({ on: true });
  sponge.set({ on: false });
  sponge.setFloorLines([]);
  setOldLinesVisible(false);
  setUnits(list);
  if (noSave) return;
  app.versionName = NAME;
  saveVersion(NAME);
  ui.refreshSponge?.(); ui.refreshV4?.(); ui.refreshSpace?.();
}

function select(idx, add = false) {
  if (!add) units.selected.clear();
  for (const i of idx) units.selected.add(i);
  units.refresh();
  ui.refreshSelection();
}
function toggle(i) {
  if (units.selected.has(i)) units.selected.delete(i); else units.selected.add(i);
  units.refresh();
  ui.refreshSelection();
}
function editSelected(fn) {
  for (const i of units.selected) {
    const u = units.units[i];
    fn(u);
    if (!room.mountable(room.wall(u.wall))) {
      // moved onto a non-mountable wall (shouldn't happen from the UI) -> snap back to nearest mountable
      const p = room.pointAt(room.wall(u.wall), u.s);
      const q = room.nearestMountable(p.x, p.y);
      u.wall = q.wall.id; u.s = q.s;
    }
  }
  units.refresh();
  ui.refreshSelection();
  autosave();
}
// selected units sorted along the walls (wall order in room.json, then distance)
function selectedOrdered() {
  const order = new Map(room.walls.map((w, i) => [w.id, i]));
  return [...units.selected].map((i) => units.units[i]).sort((a, b) => (order.get(a.wall) ?? 999) - (order.get(b.wall) ?? 999) || a.s - b.s);
}
function bulkRandomize(k, a, b) {
  if (!units.selected.size) return toast('Select some units first', true);
  const rnd = Math.random;
  editSelected((u) => {
    if (k === 'dir') { u.dir = rnd() < 0.5 ? 'cw' : 'ccw'; return; }
    if (k === 's') { const L = room.wall(u.wall).length; a ??= 0; b ??= L; }
    const lo = a ?? 0, hi = b ?? lo;
    const v = lo + rnd() * (hi - lo);
    u[k] = k === 'rpm' ? Math.round(v * 2) / 2 : Math.round(v);
  });
}
function bulkDistribute(k, a, b) {
  const sel = selectedOrdered();
  if (!sel.length) return toast('Select some units first', true);
  if (k === 's') {
    const byWall = {};
    sel.forEach((u) => (byWall[u.wall] ??= []).push(u));
    for (const [wid, list] of Object.entries(byWall)) {
      const L = room.wall(wid).length;
      const lo = a ?? 0, hi = b ?? L;
      // equal gaps, including half-gaps to the ends when using the whole wall
      list.forEach((u, i) => (u.s = a == null && b == null ? ((i + 0.5) / list.length) * L : list.length === 1 ? (lo + hi) / 2 : lo + (i / (list.length - 1)) * (hi - lo)));
    }
  } else {
    const lo = a ?? 0, hi = b ?? lo;
    sel.forEach((u, i) => { const v = sel.length === 1 ? lo : lo + (i / (sel.length - 1)) * (hi - lo); u[k] = k === 'rpm' ? Math.round(v * 2) / 2 : Math.round(v * 10) / 10; });
  }
  units.refresh();
  ui.refreshSelection();
  autosave();
}

// ---- sponge grid: seat the units on the channels (rule B), tilt / flip, floor tools
function saveVersion(name) {
  const KEY = 'pinrose.versions';
  const o = JSON.parse(localStorage.getItem(KEY) || '{}');
  o[name] = { saved: Date.now(), units: units.units.length, json: layoutToJSON(app) };
  try { localStorage.setItem(KEY, JSON.stringify(o)); } catch { toast('Could not save the version (browser storage full?) — use Download JSON', true); }
  ui.renderVersions?.();
}
function setOldLinesVisible(v) {
  grid.setProfilesVisible(v);
  for (const c of ui.oldLinesChk ?? []) c.checked = v;
}
function seatWalls(quiet = false) {
  if (v4.state.on) { toast(`${v4.verName} is open - its Pinroses already sit on the square grid. Open Version 2 or 3 (Versions) to seat on the sponge grid.`, true); return { placed: [], failed: [] }; }
  const r = sponge.seatWalls(units.units);
  sponge.set({ on: true });
  units.refresh(); ui.refreshSelection(); ui.refreshSponge?.(); autosave();
  saveVersion('Version 3 sponge grid');
  if (quiet) return r;
  const t = {}; r.placed.forEach((p) => (t[p.tilt] = (t[p.tilt] ?? 0) + 1));
  toast(`${r.placed.length} units seated on the channels (tilt 0°: ${t[0] ?? 0}, +20°: ${t[20] ?? 0}, −20°: ${t[-20] ?? 0})${r.failed.length ? ` · ${r.failed.length} could not be placed` : ''} — saved as "Version 3 sponge grid"`, !!r.failed.length);
  return r;
}
function seatFloor() {
  const r = sponge.seatFloor(units.units);
  units.refresh(); ui.refreshSelection(); ui.refreshSponge?.(); autosave();
  toast(r.placed.length ? `${r.placed.length} floor unit(s) seated on the floor grid${r.failed.length ? ` · ${r.failed.length} could not be placed` : ''}` : 'No floor units to seat', !r.placed.length);
  return r;
}
function cycleTilt() {
  let n = 0;
  for (const i of units.selected) if (sponge.cycleTilt(units.units[i])) n++;
  if (!n) return toast('Select units seated on the sponge grid first (Seat units / drag with the grid on)', true);
  units.refresh(); ui.refreshSelection(); autosave();
}
function flipTip() {
  let n = 0;
  for (const i of units.selected) if (sponge.flip(units.units[i])) n++;
  if (!n) return toast('Select units seated on the sponge grid first', true);
  units.refresh(); ui.refreshSelection(); autosave();
}
function deleteSelectedUnits(ask = true) {
  if (!units.selected.size) return toast('Select the unit(s) to delete first', true);
  const n = units.selected.size;
  if (ask && !confirm(`Delete ${n} unit(s)? (Hide keeps them; delete removes them from this version)`)) return;
  setUnits(units.units.filter((_, i) => !units.selected.has(i)));
  toast(`${n} unit(s) deleted`);
}
function nextUnitId() {
  const ids = new Set(units.units.map((u) => u.id));
  let k = units.units.length + 1;
  while (ids.has(`U${String(k).padStart(2, '0')}`)) k++;
  return `U${String(k).padStart(2, '0')}`;
}

// ------------------------------------------------------------------ Version 4: square grid tools
// tool: 'channel' = click two grid nodes on one wall / the floor / the ceiling (snaps to the 90 cm squares, straight only);
//       'unit' = click a channel: a Pinrose goes to the middle of that piece at the nearest of the 7 printed types
function v4SetTool(t) {
  if (t && app.draw.on) setDraw(false);
  if (t && app.floorTool) setFloorTool(null);
  if (t && !v4.state.on) { v4.set({ on: true }); sponge.set({ on: false }); ui.refreshSponge?.(); }
  app.v4Tool = t; app.v4Start = null;
  v4.setPreview(null);
  canvas.style.cursor = t ? 'crosshair' : '';
  ui.refreshV4?.();
}
const ceilPlane = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0);
// what is under the cursor for the Version 4 tools: {surf: wall|floor|ceiling, wall?, point, line?}
function v4Hit(x, y) {
  ray.setFromCamera(toNDC(x, y), activeCam());
  const far = (h) => app.mode !== 'wall' || h.distance > WALL_CAM_D - WALL_SLAB;
  if (app.v4Surf === 'ceiling') {
    const H = room.wallHeight * CM;
    ceilPlane.constant = H;
    const hc = v4.mesh ? ray.intersectObject(v4.mesh, false).filter(far).find((h) => v4.lines[v4.instLine[h.instanceId]]?.surf === 'ceiling') : null;
    if (hc) return { surf: 'ceiling', point: hc.point, line: v4.lines[v4.instLine[hc.instanceId]] };
    const p = ray.ray.intersectPlane(ceilPlane, new THREE.Vector3());
    if (!p || !room.insideFloor(p.x / CM, p.z / CM)) return null;
    return { surf: 'ceiling', point: p };
  }
  const walls = app.mode === 'wall' ? room.wallMeshes.filter((m) => m.userData.wallId === app.currentWall)
    : room.wallMeshes.filter((m) => m.visible && m.material !== room.ghostMat && room.mountable(room.wall(m.userData.wallId)));
  const targets = [...(v4.mesh && v4.state.on ? [v4.mesh] : []), ...walls, room.floorMesh];
  const h = ray.intersectObjects(targets, false).filter(far)[0];
  if (!h) return null;
  if (h.object === v4.mesh) { const l = v4.lines[v4.instLine[h.instanceId]]; return { surf: l.surf, wall: l.wall, point: h.point, line: l }; }
  if (h.object === room.floorMesh) return { surf: 'floor', point: h.point };
  if (h.face && Math.abs(h.face.normal.y) > 0.5) return null; // wall top
  return { surf: 'wall', wall: h.object.userData.wallId, point: h.point };
}
// Version 5 (free placement): the surface under the cursor = v4Hit, plus the ceiling plane when the eye is below the
// ceiling (walk / low views: look up and drop a Pinrose on the ceiling) and the ceiling is nearer than the wall / floor hit
function v5Hit(x, y) {
  const h = v4Hit(x, y);
  if (app.v4Surf === 'ceiling') return h;
  const cam = activeCam(), H = room.wallHeight * CM;
  if (app.mode === 'plan' || cam.position.y >= H - 0.01) return h;
  ray.setFromCamera(toNDC(x, y), cam);
  ceilPlane.constant = H;
  const p = ray.ray.intersectPlane(ceilPlane, new THREE.Vector3());
  if (!p || !room.insideFloor(p.x / CM, p.z / CM)) return h;
  if (h && h.point.distanceTo(cam.position) <= p.distanceTo(cam.position) + 1e-6) return h;
  return { surf: 'ceiling', point: p };
}
function v4Click(e) {
  const hit = v4.free && app.v4Tool === 'unit' ? v5Hit(e.clientX, e.clientY) : v4Hit(e.clientX, e.clientY);
  if (app.v4Tool === 'unit' && v4.free) {
    // Version 5: the Pinrose goes exactly where clicked (any point on a wall / the floor / the ceiling), at the brush angle
    const f = hit && v4.frameOfHit(hit);
    if (!f) return toast('Click on a wall, the floor or the ceiling', true);
    v4.pushUndo();
    const u = { id: nextUnitId(), rpm: 5, dir: 'cw', on: true, hidden: false };
    v4.placeNew(u, f.wall, f.surf, [f.s, f.y], app.v4Brush, app.v4BrushTilt);
    units.units.push(u);
    units.setUnits(units.units);
    select([units.units.length - 1]);
    autosave(); ui.refreshV4?.();
    toast(`${u.id} added on ${f.surf === 'wall' ? f.wall : f.surf} · type ${u.tilt > 0 ? '+' : ''}${u.tilt}° · drag to move · R / shift-R: next angle · F: flip`);
    return;
  }
  if (app.v4Tool === 'unit') {
    const l = hit && (hit.line ?? v4.nearestLine(hit.point, hit.surf, 15));
    if (!l) return toast(hit ? 'Click on a channel (or right next to one)' : 'Click on a channel on a wall, the floor or the ceiling', true);
    v4.pushUndo();
    const u = { id: nextUnitId(), rpm: 5, dir: 'cw', on: true, hidden: false };
    const a = (app.v4Brush * Math.PI) / 180;
    v4.seat(u, l, v4.paramOn(l, hit.point), [Math.cos(a), Math.sin(a)]);
    units.units.push(u);
    units.setUnits(units.units);
    select([units.units.length - 1]);
    autosave(); ui.refreshV4?.();
    toast(`${u.id} added on ${l.wall} (${l.surf}) · type ${u.tilt > 0 ? '+' : ''}${u.tilt}° · R / shift-R: next type · F: flip`);
    return;
  }
  // channel tool
  if (!hit) return toast(app.v4Surf === 'ceiling' ? 'Click on the ceiling (inside the gallery)' : 'Click on a wall or the floor (set "Clicks go to" = Ceiling for the ceiling)', true);
  const st = app.v4Start;
  const sameKind = st && st.surf === hit.surf;
  const f = v4.frameOfHit({ ...hit, wall: hit.wall }, sameKind && hit.surf !== 'wall' ? st.wall : null);
  if (!f) return toast('Too far from the walls', true);
  if (!st) {
    const p = v4.snap(f.wall, f.surf, f.s, f.y);
    app.v4Start = { wall: f.wall, surf: f.surf, p };
    v4.setPreview(p, null, f.wall, f.surf);
    return;
  }
  if (!sameKind || (f.surf === 'wall' && f.wall !== st.wall)) return toast(`A channel stays on one surface: click again on ${st.surf === 'wall' ? 'wall ' + st.wall : 'the ' + st.surf} (Esc = stop)`, true);
  const q = v4.snap(st.wall, st.surf, f.s, f.y, st.p);
  if (Math.hypot(q[0] - st.p[0], q[1] - st.p[1]) < 1) { app.v4Start = null; v4.setPreview(null); return; } // same node again = stop
  v4.pushUndo();
  const l = v4.addLine(st.wall, st.surf, st.p, q);
  app.v4Start = { ...st, p: q }; // continue from the end (a path); Esc / the same node again stops
  v4.setPreview(q, null, st.wall, st.surf);
  autosave(); ui.refreshV4?.();
  toast(`Channel ${l.id} added · ${(v4.lenCm(l) / 100).toFixed(2)} m`);
}
function v4Move(e) {
  const st = app.v4Start;
  const hit = v4Hit(e.clientX, e.clientY);
  if (app.v4Tool !== 'channel') return;
  if (!hit) { if (st) v4.setPreview(st.p, null, st.wall, st.surf); else v4.setPreview(null); return; }
  const sameKind = st && st.surf === hit.surf && (hit.surf !== 'wall' || hit.wall === st.wall);
  const f = v4.frameOfHit(hit, sameKind && hit.surf !== 'wall' ? st.wall : null);
  if (!f) return;
  if (st && sameKind) v4.setPreview(st.p, v4.snap(st.wall, st.surf, f.s, f.y, st.p), st.wall, st.surf);
  else if (st) v4.setPreview(st.p, null, st.wall, st.surf);
  else v4.setPreview(v4.snap(f.wall, f.surf, f.s, f.y), null, f.wall, f.surf);
}
function v4PickLine(x, y) {
  if (!v4.state.on || !v4.mesh) return null;
  ray.setFromCamera(toNDC(x, y), activeCam());
  const far = (h) => app.mode !== 'wall' || h.distance > WALL_CAM_D - WALL_SLAB;
  const h = ray.intersectObject(v4.mesh, false).filter(far)[0];
  if (h) return v4.lines[v4.instLine[h.instanceId]];
  const s = v4Hit(x, y);
  return s ? v4.nearestLine(s.point, s.surf, 5) : null;
}
function v4RemoveSelected() {
  if (!v4.selected) return toast('Click a channel first to select it', true);
  v4.pushUndo();
  const id = v4.selected;
  v4.removeLine(id);
  autosave(); ui.refreshV4?.();
  toast(`Channel ${id} removed · Ctrl+Z brings it back`);
}
function v4RemoveUnits() {
  if (!units.selected.size) return toast('Select the Pinrose(s) to remove first', true);
  v4.pushUndo();
  const n = units.selected.size;
  setUnits(units.units.filter((_, i) => !units.selected.has(i)));
  ui.refreshV4?.();
  toast(`${n} Pinrose(s) removed · Ctrl+Z brings them back`);
}
function v4Undo() {
  const list = v4.undo();
  if (!list) return toast('Nothing to undo', true);
  units.selected.clear();
  units.setUnits(list);
  ui.refreshSelection(); ui.refreshV4?.(); autosave();
  toast('Undone');
}
function v4Rotate(dir) {
  const sel = [...units.selected].map((i) => units.units[i]).filter((u) => v4.isV4Unit(u));
  if (v4.free) {
    // Version 5 / 6: next / previous allowed angle (type + k*90; V6: the 36 type x direction states) about the pivot
    if (!sel.length) {
      const s = v4.stepState(app.v4Brush, app.v4BrushTilt, dir);
      app.v4Brush = s.a; app.v4BrushTilt = s.t;
      ui.refreshV4?.();
      return toast(`New Pinroses: tip at ${Math.round(((app.v4Brush - 90 + 540) % 360) - 180)}° to the grid · type ${s.t > 0 ? '+' : ''}${s.t}° (select a Pinrose to turn it)`);
    }
    v4.pushUndo();
    for (const u of sel) if (u.wall === 'AIR') space.stepUnit(u, dir); else v4.stepAngle(u, dir);
    app.v4Brush = v4.unitAngle(sel[sel.length - 1]) ?? app.v4Brush; app.v4BrushTilt = sel[sel.length - 1].tilt ?? 0;
    units.refresh(); ui.refreshSelection(); ui.refreshV4?.(); autosave();
    const a = v4.unitAngle(sel[0]) ?? (sel[0].on3d?.a ?? 90);
    return toast(sel.length === 1 ? `${sel[0].id}: ${Math.round(((a - 90 + 540) % 360) - 180)}° to the grid · type ${sel[0].tilt > 0 ? '+' : ''}${sel[0].tilt}°` : `${sel.length} Pinroses turned to the ${dir > 0 ? 'next' : 'previous'} angle`);
  }
  if (!sel.length) {
    app.v4Brush = (app.v4Brush + dir * 15 + 360) % 360;
    ui.refreshV4?.();
    return toast(`New Pinroses: tip at ${Math.round(app.v4Brush - 90)}° (select a Pinrose to step it through the 7 types)`);
  }
  v4.pushUndo();
  for (const u of sel) v4.stepType(u, dir);
  const f = v4.unitFrame(sel[sel.length - 1]); if (f) app.v4Brush = (Math.atan2(f.ax[1], f.ax[0]) * 180) / Math.PI;
  units.refresh(); ui.refreshSelection(); ui.refreshV4?.(); autosave();
  toast(sel.length === 1 ? `${sel[0].id}: type ${sel[0].tilt > 0 ? '+' : ''}${sel[0].tilt}°` : `${sel.length} Pinroses stepped to the ${dir > 0 ? 'next' : 'previous'} type`);
}
function v4Flip() {
  const sel = [...units.selected].map((i) => units.units[i]).filter((u) => v4.isV4Unit(u));
  if (!sel.length) return toast('Select a Pinrose first', true);
  v4.pushUndo();
  for (const u of sel) u.wall === 'AIR' ? space.flipUnit(u) : v4.free ? v4.flipFree(u) : v4.flip(u);
  units.refresh(); ui.refreshSelection(); ui.refreshV4?.(); autosave();
}
function v4Export() {
  const d = v4.exportData(units.units);
  if (v4.v7) {
    // Version 7: + the channels in free space and the Pinroses on them
    d.space = { _doc: 'paths: polylines of straight channels in free space, nodes [x, y, z] cm (x, y = plan as room_v7.json, z = height); kind thin 17x17 / thick 30x17; roll = profile turned about its axis (deg). air_units: Pinroses on them - path, seg (0 = first segment), t (0..1 along it), a = tip angle to the segment in its face plane (+-90 + tau), tau = v17 type, face = turned about the channel (deg).', paths: space.toJSON().paths };
    d.air_units = units.units.filter((u) => u.wall === 'AIR' && !u.hidden && u.on3d).map((u) => ({ id: u.id, ...u.on3d, rpm: u.rpm, dir: u.dir, on: u.on }));
  }
  const stamp = new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-');
  saveBlob(v4.v7 ? `pinrose-v7-measured-${stamp}.json` : v4.v6 ? `pinrose-v6-inner-squares-${stamp}.json` : v4.v5 ? `pinrose-v5-v15-units-${stamp}.json` : `pinrose-v4-square-grid-${stamp}.json`, JSON.stringify(d, null, 1), 'application/json');
  toast(`Exported ${d.lines.length} channels + ${d.units.length} Pinroses`);
  return d;
}
function v4Import(text) {
  const d = JSON.parse(text);
  if (d.format === 'pinrose-layout') { app.versionName = null; loadLayout(parseLayout(text)); return; }
  v4.pushUndo();
  const keep = Object.fromEntries(units.units.map((u) => [u.id, { rpm: u.rpm, dir: u.dir, on: u.on }]));
  if (d.version === 7 || d.room === 'v7') { setRoomGeometry('v7'); app.setWallHeight(room.data.wallHeightCm); }
  const list = v4.importData(d, keep);
  if (Array.isArray(d.space?.paths)) space.fromJSON({ paths: d.space.paths });
  for (const j of d.air_units ?? []) { const u = { id: j.id, rpm: j.rpm ?? 5, dir: j.dir ?? 'cw', on: j.on ?? true, hidden: false }; if (space.placeUnit(u, j.path, j.seg, j.t, j.a, j.tau, j.face ?? 0)) list.push(u); }
  v4.set({ on: true }); sponge.set({ on: false }); setOldLinesVisible(false);
  if (!app.versionName || [V4_NAME, V5_NAME, V6_NAME, V7_NAME].includes(app.versionName)) app.versionName = v4.verName; // a file saying version 5 / 6 lands in that version
  setUnits(list);
  ui.refreshSponge?.(); ui.refreshV4?.();
  toast(`Imported ${v4.lines.length} channels + ${list.length} Pinroses`);
}
// floor tools: 'unit' = click the floor to add a unit, 'channel' = click-click to draw floor channels
function setFloorTool(t) {
  if (t && app.draw.on) setDraw(false);
  if (t && app.v4Tool) v4SetTool(null);
  app.floorTool = t;
  app.floorStart = null;
  sponge.setPreview(null);
  canvas.style.cursor = t ? 'crosshair' : '';
  ui.setFloorTool?.(t);
}
function floorPoint(e) {
  ray.setFromCamera(toNDC(e.clientX, e.clientY), activeCam());
  const h = ray.intersectObject(room.floorMesh, false)[0];
  if (!h) return null;
  return sponge.snapFloor([h.point.x / CM, h.point.z / CM]);
}
function floorClick(e) {
  const p = floorPoint(e);
  if (!p) return toast('Click on the gallery floor', true);
  if (app.floorTool === 'unit') {
    const u = { id: nextUnitId(), wall: 'FLOOR', s: Math.round(p[0] * 10) / 10, h: Math.round(p[1] * 10) / 10, rot: 0, rpm: 5, dir: 'cw', on: true, hidden: false };
    if (sponge.state.floorSnap) sponge.snapUnit(u, units.units);
    units.units.push(u);
    units.setUnits(units.units);
    select([units.units.length - 1]);
    autosave(); ui.refreshSponge?.();
    return;
  }
  const st = app.floorStart;
  if (!st) { app.floorStart = p; return; }
  if (Math.hypot(p[0] - st[0], p[1] - st[1]) < 1) { app.floorStart = null; sponge.setPreview(null); return; } // same point = stop
  sponge.addFloorLine(st, p, app.floorKind);
  app.floorStart = p; // continue from the end (a path); Esc / the same point again stops
  sponge.setPreview(null);
  ui.refreshSponge?.(); autosave();
}
function floorMove(e) {
  if (app.floorTool !== 'channel' || !app.floorStart) return;
  const p = floorPoint(e);
  sponge.setPreview(p ? { id: 'preview', a: app.floorStart, b: p, kind: app.floorKind } : null);
}
function pickFloorLine(x, y) {
  if (!sponge.floorMeshes.length) return null;
  ray.setFromCamera(toNDC(x, y), activeCam());
  const h = ray.intersectObjects(sponge.floorMeshes.filter((m) => m.visible), false)[0];
  return h ? h.object.userData.floorLine : null;
}

function setAllMotors(on) {
  units.units.forEach((u) => (u.on = on));
  units.refresh(); ui.refreshSelection(); autosave();
}
function editProfiles() {
  grid.buildLines();
  autosave();
  app.onLinesChanged?.();
}
// ---- drawing grid lines on walls / floor
function setDraw(on, kind = app.draw.kind ?? 'line') {
  if (!on && app.draw.curve && app.draw.kind === 'curve') finishCurve();
  if (on && app.floorTool) setFloorTool(null);
  if (on && app.v4Tool) v4SetTool(null);
  app.draw.on = on;
  app.draw.kind = kind;
  app.draw.start = null;
  app.draw.curve = null;
  grid.setPreview(null);
  canvas.style.cursor = on ? 'crosshair' : '';
  ui.setDrawState?.(on);
}
function deleteSelectedLine() {
  if (!grid.selected) return toast('Click a line first (with drawing off)', true);
  grid.remove(grid.selected);
  editProfiles();
}
// surface under the cursor: a mountable wall face or the floor -> {surf, uv}
// walk: click a spot on the floor -> walk there facing the walking direction; click a wall / door / unit -> walk to
// ~1.6 m in front of it and face it
function walkTo(x, y) {
  ray.setFromCamera(toNDC(x, y), persp);
  const targets = [room.floorMesh, ...room.wallMeshes.filter((m) => m.visible), ...partitionPanels()];
  const h = ray.intersectObjects(targets, false)[0];
  if (!h) return;
  const from = persp.position.clone();
  let tx, tz, yaw1, pitch1 = 0;
  if (h.object === room.floorMesh) {
    tx = h.point.x; tz = h.point.z;
    const dx = tx - from.x, dz = tz - from.z;
    if (Math.hypot(dx, dz) < 0.05) return;
    yaw1 = Math.atan2(-dx, -dz);
  } else {
    const n = h.face.normal.clone().transformDirection(h.object.matrixWorld);
    n.y = 0;
    if (n.lengthSq() < 1e-6) return;
    n.normalize();
    if (n.dot(ray.ray.direction) > 0) n.negate(); // the face we look at
    tx = h.point.x + n.x * 1.6; tz = h.point.z + n.z * 1.6;
    yaw1 = Math.atan2(n.x, n.z);
    pitch1 = THREE.MathUtils.clamp(Math.atan2(h.point.y - EYE_HEIGHT_CM * CM, 1.6), -0.6, 0.6);
  }
  const [cx, cz] = room.collide(tx / CM, tz / CM, 30);
  const to = new THREE.Vector3(cx * CM, EYE_HEIGHT_CM * CM, cz * CM);
  let dyaw = yaw1 - walkLook.yaw;
  dyaw = Math.atan2(Math.sin(dyaw), Math.cos(dyaw)); // shortest turn
  const dist = from.distanceTo(to);
  walkGo = { from, to, yaw0: walkLook.yaw, yaw1: walkLook.yaw + dyaw, pitch0: walkLook.pitch, pitch1, t: 0, dur: Math.max(0.5, dist / 1.8) };
}
renderer.domElement.addEventListener('wheel', (e) => {
  if (app.mode !== 'walk') return;
  e.preventDefault();
  persp.getWorldDirection(fwd); fwd.y = 0; fwd.normalize();
  const step = -Math.sign(e.deltaY) * 0.35;
  const [nx, ny] = room.collide((persp.position.x + fwd.x * step) / CM, (persp.position.z + fwd.z * step) / CM, 30);
  persp.position.set(nx * CM, EYE_HEIGHT_CM * CM, ny * CM);
}, { passive: false });

function partitionPanels() {
  if (!partitions.panels || !partitions.group.visible) return [];
  return partitions.panels.map((p) => p.panel);
}
function surfaceHit(x, y) {
  ray.setFromCamera(toNDC(x, y), activeCam());
  const targets = app.mode === 'wall' ? [...room.wallMeshes.filter((m) => m.userData.wallId === app.currentWall), room.floorMesh]
    : [...room.wallMeshes.filter((m) => m.visible && m.material !== room.ghostMat && room.mountable(room.wall(m.userData.wallId))), room.floorMesh, ...partitionPanels()];
  const hits = ray.intersectObjects(targets, false).filter((h) => app.mode !== 'wall' || h.distance > WALL_CAM_D - WALL_SLAB);
  if (!hits.length) return null;
  const h = hits[0];
  if (h.object.userData.partIndex !== undefined) {
    // a door panel: the front or back face (not the edges)
    if (!h.face || Math.abs(h.face.normal.z) < 0.5) return null;
    const surf = `P${h.object.userData.partIndex + 1}${h.face.normal.z > 0 ? '+' : '-'}`;
    return { surf, uv: grid.toSurf(surf, h.point) };
  }
  const surf = h.object === room.floorMesh ? 'FLOOR' : h.object.userData.wallId;
  if (surf !== 'FLOOR') {
    // only the mounting face counts (not the wall's back or top)
    const n = h.object.userData.n;
    if (h.face && Math.abs(h.face.normal.y) > 0.5) return null;
    void n;
  }
  return { surf, uv: grid.toSurf(surf, h.point) };
}
// snapping: unit tips and line ends on the same surface, then the step grid; shift = straight (axis-locked)
function snapUV(surf, uv, from, shift) {
  let [u, v] = uv;
  let snapped = null;
  const near = (p, tol) => Math.hypot(p[0] - u, p[1] - v) < tol;
  if (app.draw.snapUnits) {
    for (let i = 0; i < units.units.length; i++) {
      const un = units.units[i];
      if (un.hidden || un.wall !== surf) continue;
      const t = grid.toSurf(surf, units.tipPoint(i, tmpV));
      if (near(t, 12)) { snapped = t; break; }
    }
  }
  if (!snapped) for (const l of grid.lines) {
    if (l.surf !== surf) continue;
    for (const p of [l.a, l.b]) if (near(p, 8)) { snapped = [...p]; break; }
    if (snapped) break;
  }
  if (snapped) [u, v] = snapped;
  else if (app.draw.step > 0) { const st = app.draw.step; u = Math.round(u / st) * st; v = Math.round(v / st) * st; }
  if (shift && from) { if (Math.abs(u - from[0]) > Math.abs(v - from[1])) v = from[1]; else u = from[0]; }
  return [Math.round(u * 10) / 10, Math.round(v * 10) / 10];
}
// one drawing step: a snapped point on a surface + its world position (and plan x, y, height for 3D use)
function drawPoint(e) {
  const hit = surfaceHit(e.clientX, e.clientY);
  if (!hit) return null;
  const st = app.draw.start;
  const uv = snapUV(hit.surf, hit.uv, st && st.surf === hit.surf ? st.uv : null, e.shiftKey);
  const w = grid.toWorld(hit.surf, uv);
  // snap to the end of a 3D line / curve nearby (those don't belong to a surface)
  for (const l of grid.lines) {
    if (grid.isArm(l.surf)) { // ends of door arms: continuing from one keeps the new segment on the same door
      for (const q of [l.a, l.b]) { const W = grid.toWorld(l.surf, q); if (W.distanceTo(w) < 0.08) return { surf: l.surf, uv: [...q], w: W, air: true }; }
      continue;
    }
    const pts = l.type === 'curve' || l.type === 'arc' ? [l.pts[0], l.pts[l.pts.length - 1]].map((q) => grid.toWorld('AIR', q)) : l.surf === 'AIR' ? [l.a, l.b].map((q) => grid.toWorld('AIR', q)) : [];
    for (const q of pts) if (q.distanceTo(w) < 0.08) return { surf: 'AIR', uv: grid.toSurf('AIR', q), w: q, air: true };
  }
  return { surf: hit.surf, uv, w };
}
const air = (pt) => grid.toSurf('AIR', pt.w).map((v) => Math.round(v * 10) / 10);
// one straight segment between two drawing points:
//  - both on the same surface -> a line on that surface
//  - one end on a door (or on a door arm) -> a door ARM: fixed to that door, the rest may stick out into the air,
//    and the whole line swings with the door like a crane arm
//  - otherwise -> a 3D line through the space
function segment(st, pt) {
  if (st.surf === pt.surf && !pt.air && !grid.isArm(st.surf)) return { surf: pt.surf, a: st.uv, b: pt.uv };
  const door = grid.isPart(st.surf) ? st.surf : grid.isPart(pt.surf) ? pt.surf : null;
  if (door) {
    const arm = 'PA' + grid.doorOf(door);
    return { surf: arm, a: grid.toSurf(arm, st.w), b: grid.toSurf(arm, pt.w) };
  }
  return { surf: 'AIR', a: air(st), b: air(pt) };
}
function finishCurve() {
  const c = app.draw.curve;
  if (c && c.length >= 2) { grid.lines.push({ id: grid.newId(), type: 'curve', pts: c.map((q) => [...q]) }); editProfiles(); toast('Curve added — select it to export it for printing'); }
  app.draw.curve = null; app.draw.start = null; grid.setPreview(null);
}
function drawClick(e) {
  const pt = drawPoint(e);
  if (!pt) return toast('Click on a wall, the floor or the end of a line', true);
  if (app.draw.kind === 'arc') {
    // SketchUp-style: click the start, click the end, then move to bend the arc and click to fix it
    const c = (app.draw.curve ??= []);
    const q = air(pt);
    if (c.length < 2) {
      if (c.length === 1 && Math.hypot(q[0] - c[0][0], q[1] - c[0][1], q[2] - c[0][2]) < 2) return; // end on the start: ignore
      c.push(q); app.draw.start = pt;
      if (c.length === 2) toast('Now move to bend the arc and click');
      return;
    }
    grid.lines.push({ id: grid.newId(), type: 'arc', pts: [c[0], q, c[1]] });
    app.draw.curve = null; app.draw.start = null; grid.setPreview(null);
    editProfiles();
    return;
  }
  if (app.draw.kind === 'curve') {
    const c = (app.draw.curve ??= []);
    const q = air(pt);
    if (c.length && Math.hypot(q[0] - c[c.length - 1][0], q[1] - c[c.length - 1][1], q[2] - c[c.length - 1][2]) < 2) return finishCurve(); // same point twice = finish
    c.push(q);
    app.draw.start = pt;
    return;
  }
  const st = app.draw.start;
  if (!st) { app.draw.start = pt; return; }
  if (pt.w.distanceTo(st.w) < 0.02) { app.draw.start = null; grid.setPreview(null); return; } // same point twice = finish
  grid.lines.push({ id: grid.newId(), ...segment(st, pt) });
  app.draw.start = pt; // keep drawing from the end point (polyline); Esc / click the same point to stop
  grid.setPreview(null);
  editProfiles();
}
function drawMove(e) {
  const st = app.draw.start;
  if (!st) return;
  const pt = drawPoint(e);
  if (!pt) { grid.setPreview(null); return; }
  if (app.draw.kind === 'curve') { grid.setPreview({ id: 'preview', type: 'curve', pts: [...app.draw.curve, air(pt)] }); return; }
  if (app.draw.kind === 'arc') {
    const c = app.draw.curve ?? [], q = air(pt);
    if (c.length === 1) grid.setPreview({ id: 'preview', surf: 'AIR', a: c[0], b: q });
    else if (c.length === 2) grid.setPreview({ id: 'preview', type: 'arc', pts: [c[0], q, c[1]] });
    return;
  }
  grid.setPreview({ id: 'preview', ...segment(st, pt) });
}
function pickLine(x, y) {
  ray.setFromCamera(toNDC(x, y), activeCam());
  const hits = ray.intersectObjects(grid.lineMeshes, false).filter((h) => app.mode !== 'wall' || h.distance > WALL_CAM_D - WALL_SLAB);
  return hits.length ? hits[0].object.userData.lineId : null;
}
function saveBlob(name, data, type) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
// a printable curved rail: hollow square channel (outer = profile size), mm, Z up, lying on the bed
function exportCurve(id, wallMm = 2) {
  const l = grid.lines.find((x) => x.id === id && (x.type === 'curve' || x.type === 'arc'));
  if (!l) return toast('Select a curve first', true);
  const g = grid.curveGeometry(l, { mm: true, hollow: true, wallMm });
  if (l.type === 'arc') {
    // lay the arc flat on the bed: its plane -> XY
    const [A, M, B] = l.pts.map((p) => new THREE.Vector3(p[0], p[2], p[1]));
    const n = new THREE.Vector3().crossVectors(A.clone().sub(M), B.clone().sub(M));
    if (n.lengthSq() > 1e-9) g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(n.normalize(), new THREE.Vector3(0, 0, 1)));
  } else g.applyMatrix4(new THREE.Matrix4().makeRotationX(Math.PI / 2)); // Y up -> Z up
  g.computeBoundingBox();
  const bb = g.boundingBox;
  g.translate(-(bb.min.x + bb.max.x) / 2, -(bb.min.y + bb.max.y) / 2, -bb.min.z);
  const data = new STLExporter().parse(new THREE.Mesh(g), { binary: true });
  saveBlob(`pinrose-rail-${id}.stl`, data, 'model/stl');
}
// every junction (2+ line ends meeting) with its arm directions: send this file to get exact printable connectors
function exportJunctions() {
  const j = grid.junctions();
  saveBlob('pinrose-junctions.json', JSON.stringify({ format: 'pinrose-junctions', version: 1, profileMm: (grid.pcfg.sizeCm ?? 1.7) * 10, junctions: j }, null, 1), 'application/json');
  toast(`${j.length} junction(s) exported`);
}
// "Export 3D for SketchUp": the current space as COLLADA (.dae, SketchUp), GLB or STL - grouped by category, real
// scale (src/export3d.js). opts: {ceiling, lights, printed}
function export3DModel(opts = {}) {
  return buildExportModel({ scene, room, units, grid, v4, space, sponge, partitions, lighting, versionName: app.versionName }, opts);
}
async function export3D(fmt = 'dae', opts = {}) {
  const model = export3DModel(opts);
  const st = modelStats(model);
  const slug = (app.versionName || 'space').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_|_$/g, '').slice(0, 40);
  const name = `pinrose_${slug}_${new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-')}`;
  if (fmt === 'dae') saveBlob(`${name}.dae`, modelToDAE(model), 'model/vnd.collada+xml');
  else if (fmt === 'glb') saveBlob(`${name}.glb`, await modelToGLB(model), 'model/gltf-binary');
  else saveBlob(`${name}.stl`, modelToSTL(model), 'model/stl');
  toast(`Exported ${fmt.toUpperCase()}: ${st.objects} objects in ${model.cats.length} groups`);
  return st;
}
function exportSTL() {
  // static snapshot of the whole scene (metres -> mm), for SketchUp (STL import needs a SketchUp subscription)
  const tmp = new THREE.Group();
  scene.updateMatrixWorld(true);
  const add = (mesh, i) => {
    const g = mesh.geometry.clone();
    const m = new THREE.Matrix4();
    if (i !== undefined) { mesh.getMatrixAt(i, m); m.premultiply(mesh.matrixWorld); } else m.copy(mesh.matrixWorld);
    g.applyMatrix4(m);
    // metres, Y up -> millimetres, Z up (SketchUp): (x, y, z) -> (x, -z, y)
    g.applyMatrix4(new THREE.Matrix4().makeScale(1000, 1000, 1000).premultiply(new THREE.Matrix4().makeRotationX(Math.PI / 2)));
    tmp.add(new THREE.Mesh(g));
  };
  scene.traverse((o) => {
    if (!o.isMesh || !o.visible) return;
    let p = o; while (p) { if (!p.visible) return; p = p.parent; }
    if (o === units.ledHalo || o === units.ledCore || o === units.dots || o === units.halos || o === units.markers) return;
    if (o.parent?.name === 'planOverlay' || o.name === 'ground') return;
    if (o === space.preview || o === space.cursor || o === space.nodes || o.parent === space.gizmo) return; // 3D-tool helpers
    if (o.isInstancedMesh) { for (let i = 0; i < o.count; i++) if (!units.units[i]?.hidden) add(o, i); }
    else add(o);
  });
  const data = new STLExporter().parse(tmp, { binary: true });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([data], { type: 'model/stl' }));
  a.download = 'pinrose-gallery.stl';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

let toastTimer = 0;
function toast(msg, warn = false) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.className = 'show' + (warn ? ' warn' : '');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => (t.className = ''), 3200);
}

// ------------------------------------------------------------------ modes
function setMode(m) {
  if (app.mode === m) { ui.setMode(m); return; }
  if (app.mode === 'walk') {
    walkPose = { pos: persp.position.clone(), yaw: walkLook.yaw, pitch: walkLook.pitch };
    walkGo = null;
  }
  if (app.mode === 'overview') orbitPose = { pos: persp.position.clone(), target: orbit.target.clone() };
  app.mode = m;
  orbit.enabled = m === 'overview';
  planCtl.enabled = m === 'plan';
  elevCtl.enabled = m === 'wall';
  if (m === 'wall' && !app.currentWall) app.currentWall = wallList()[0];
  units.setPlanMarkersVisible(m === 'plan');
  units.dots.visible = m === 'overview' && app.unitDots;
  room.setOverlayVisible(m === 'plan');
  showLabels();
  document.getElementById('crosshair').style.display = 'none';
  if (m === 'walk') {
    persp.position.copy(walkPose.pos);
    walkLook.yaw = walkPose.yaw ?? 0; walkLook.pitch = walkPose.pitch ?? 0;
    persp.rotation.set(walkLook.pitch, walkLook.yaw, 0, 'YXZ');
  } else if (m === 'overview' && orbitPose) {
    persp.position.copy(orbitPose.pos);
    orbit.target.copy(orbitPose.target);
    orbit.update();
  }
  applyCeiling();
  ui.setMode(m);
  onResize();
  if (m === 'wall') viewWall(app.currentWall);
}

// ------------------------------------------------------------------ input
const keys = {};
addEventListener('keydown', (e) => {
  if (e.target.closest?.('input, select, textarea')) return;
  // Version 5: arrow keys nudge the selected Pinroses (1 cm, Shift 10 cm) instead of moving the view (not in walk mode)
  if (e.code.startsWith('Arrow') && v4.state.on && v4.free && app.mode !== 'walk' && [...units.selected].some((i) => v4.isV4Unit(units.units[i]))) {
    e.preventDefault();
    if (!e.repeat) v4.pushUndo();
    v5Nudge(e.code, e.shiftKey);
    return;
  }
  keys[e.code] = true;
  // Version 7 3D channels: axis lock / plane / surface / finish (while drawing or with a 3D node selected)
  if ((app.spaceTool === 'draw' || space.selected) && !(e.ctrlKey || e.metaKey || e.altKey)) {
    const ax = { KeyX: 'x', KeyY: 'y', KeyZ: 'z' }[e.code];
    const selAt = () => { const S = space.selected, p = S && space.path(S.path); if (!p) return null; return S.node !== undefined ? p.nodes[S.node] : p.nodes[S.seg ?? 0]; };
    if (ax) { app.spaceAxis = app.spaceAxis === ax ? null : ax; space.setAxis(spaceLast() ?? selAt(), app.spaceAxis); ui.refreshSpace?.(); return; }
    if (e.code === 'KeyV') { app.spacePlane = app.spacePlane === 'v' ? 'h' : 'v'; ui.refreshSpace?.(); return; }
  }
  if (app.spaceTool === 'draw' && !(e.ctrlKey || e.metaKey)) {
    if (e.code === 'KeyS') { keys.KeyS = false; app.spaceSurf = !app.spaceSurf; ui.refreshSpace?.(); return; }
    if (e.code === 'Enter' || e.code === 'NumpadEnter') { spaceFinish(); return; }
    if (e.code === 'Escape') { if (spaceLast()) spaceFinish(); else setSpaceTool(null); return; }
    if (e.code === 'Backspace' && app.spaceCur) { e.preventDefault(); const p = space.path(app.spaceCur); v4.pushUndo(); p.nodes.pop(); if (p.nodes.length < 2) { app.spaceStart = p.nodes[0]; space.deletePath(p.id); app.spaceCur = null; } else space.build(); spaceFixUnits('none', p.id, 0); autosave(); ui.refreshSpace?.(); return; }
  }
  if (app.spaceTool === 'unit' && e.code === 'Escape') { setSpaceTool(null); return; }
  if (space.selected && !app.spaceTool && (e.code === 'Delete' || e.code === 'Backspace')) { e.preventDefault(); spaceEdit('delete'); return; }
  if (e.code === 'KeyG' && !(e.ctrlKey || e.metaKey) && [...units.selected].some((i) => units.units[i]?.wall === 'AIR')) { spaceTurnUnit(e.shiftKey ? -45 : 45); return; }
  if (true) {
    if (e.code === 'Digit1') setMode('overview');
    if (e.code === 'Digit2') setMode('walk');
    if (e.code === 'Digit3') setMode('plan');
    if (e.code === 'Digit4') setMode('wall');
    if (app.mode === 'wall' && (e.code === 'BracketRight' || e.code === 'PageDown')) stepWall(1);
    if (app.mode === 'wall' && (e.code === 'BracketLeft' || e.code === 'PageUp')) stepWall(-1);
    if ((e.ctrlKey || e.metaKey) && e.code === 'KeyA') { e.preventDefault(); select([...units.units.keys()]); }
    if (e.code === 'KeyL') setDraw(!(app.draw.on && app.draw.kind === 'line'), 'line');
    if ((e.code === 'KeyC' || e.code === 'KeyA' && e.altKey) && !(e.ctrlKey || e.metaKey)) setDraw(!(app.draw.on && app.draw.kind === 'arc'), 'arc');
    if ((e.code === 'Enter' || e.code === 'NumpadEnter') && app.draw.curve && app.draw.kind === 'curve') finishCurve();
    if (e.code === 'Escape' && app.draw.on) { if (app.draw.curve && app.draw.kind === 'arc') { app.draw.curve = null; app.draw.start = null; grid.setPreview(null); } else if (app.draw.curve) finishCurve(); else if (app.draw.start) { app.draw.start = null; grid.setPreview(null); } else setDraw(false); }
    if ((e.code === 'Delete' || e.code === 'Backspace') && grid.selected) { e.preventDefault(); deleteSelectedLine(); }
    if ((e.code === 'Delete' || e.code === 'Backspace') && sponge.selectedLine) { e.preventDefault(); sponge.removeFloorLine(sponge.selectedLine); ui.refreshSponge?.(); autosave(); }
    if ((e.code === 'Delete' || e.code === 'Backspace') && v4.state.on) {
      // Version 4: removes the selected channel, else the selected Pinrose(s) (Ctrl+Z brings them back)
      e.preventDefault();
      if (v4.selected) v4RemoveSelected(); else if (units.selected.size) v4RemoveUnits();
    }
    if ((e.ctrlKey || e.metaKey) && e.code === 'KeyZ' && v4.state.on) { e.preventDefault(); v4Undo(); }
    if (e.code === 'KeyR' && !(e.ctrlKey || e.metaKey) && v4.state.on) v4Rotate(e.shiftKey ? -1 : 1);
    if (e.code === 'Escape' && app.v4Tool) { if (app.v4Start) { app.v4Start = null; v4.setPreview(null); } else v4SetTool(null); }
    if (e.code === 'KeyT' && !(e.ctrlKey || e.metaKey)) cycleTilt();
    if (e.code === 'KeyF' && !(e.ctrlKey || e.metaKey)) { if (v4.state.on && [...units.selected].some((i) => v4.isV4Unit(units.units[i]))) v4Flip(); else flipTip(); }
    if (e.code === 'Escape' && app.floorTool) { if (app.floorStart) { app.floorStart = null; sponge.setPreview(null); } else setFloorTool(null); }
  }
});
addEventListener('keyup', (e) => (keys[e.code] = false));
addEventListener('blur', () => Object.keys(keys).forEach((k) => (keys[k] = false)));

const ray = new THREE.Raycaster();
const ndc = new THREE.Vector2();
const tmpV = new THREE.Vector3();
const activeCam = () => (app.mode === 'plan' ? ortho : app.mode === 'wall' ? elev : persp);
function wallList() { return room.mountableWalls().map((w) => w.id); }
function stepWall(d) {
  const L = wallList(), i = L.indexOf(app.currentWall);
  viewWall(L[(i + d + L.length) % L.length]);
}
// look straight at one wall, framed to fit it
function viewWall(id) {
  const w = room.wall(id);
  if (!w) return;
  app.currentWall = id;
  const g = w.segs[0];
  const mid = room.pointAt(w, w.length / 2);
  const H = room.wallHeight * CM;
  const c = new THREE.Vector3(mid.x * CM, H / 2, mid.y * CM);
  const n = new THREE.Vector3(g.n[0], 0, g.n[1]);
  elev.position.copy(c).addScaledVector(n, WALL_CAM_D);
  elev.up.set(0, 1, 0);
  elev.lookAt(c);
  elevCtl.target.copy(c);
  elev.zoom = 1;
  app._wallFit = { len: w.length * CM + 1.0, h: H + 0.8 };
  if (app.mode !== 'wall') setMode('wall');
  onResize();
  elevCtl.update();
  ui.setWall?.(id);
}
function toNDC(x, y) {
  const r = renderer.domElement.getBoundingClientRect();
  return ndc.set(((x - r.left) / r.width) * 2 - 1, -((y - r.top) / r.height) * 2 + 1);
}
// pick a unit: exact raycast first (3D views), then nearest projected unit within `tol` px
function pick(x, y, tol = 14) {
  const cam = activeCam();
  const r = renderer.domElement.getBoundingClientRect();
  let maxDist = Infinity;
  if (app.mode !== 'plan') {
    ray.setFromCamera(toNDC(x, y), cam);
    const blockers = app.mode === 'wall' ? room.wallMeshes.filter((m) => m.userData.wallId === app.currentWall)
      : room.wallMeshes.filter((m) => m.visible && m.material !== room.ghostMat);
    const hits = ray.intersectObjects([units.cover, units.bracket, units.funnel, ...units.v15Meshes(), ...blockers], false)
      .filter((h) => app.mode !== 'wall' || h.distance > WALL_CAM_D - WALL_SLAB);
    if (hits.length) {
      const h0 = hits[0], idx = h0.object.userData.idx ? h0.object.userData.idx[h0.instanceId] : h0.instanceId; // v15 covers map instance -> unit
      if (h0.object.isInstancedMesh && !units.units[idx]?.hidden) return idx;
      maxDist = hits[0].distance + 0.1; // a wall is in front: only units before it are pickable
    }
  }
  let best = -1, bd = tol;
  const camDir = cam.getWorldDirection(new THREE.Vector3());
  const rel = new THREE.Vector3();
  for (let i = 0; i < units.units.length; i++) {
    if (units.units[i].hidden) continue;
    if (app.mode === 'wall' && units.units[i].wall !== app.currentWall) continue;
    let p;
    if (app.mode === 'plan') {
      units.markers.getMatrixAt(i, _mm);
      p = tmpV.setFromMatrixPosition(_mm);
    } else {
      p = units.pickPoint(i, tmpV);
      rel.copy(p).sub(cam.position);
      if (rel.dot(camDir) < 0 || rel.length() > maxDist) continue;
    }
    p.project(cam);
    const sx = ((p.x + 1) / 2) * r.width + r.left, sy = ((1 - p.y) / 2) * r.height + r.top;
    const d = Math.hypot(sx - x, sy - y);
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}
const _mm = new THREE.Matrix4();

// drag state
let down = null; // {x,y,unit,box,moved}
const boxEl = document.getElementById('box');
const canvas = renderer.domElement;

addEventListener('pointerdown', (e) => {
  if (e.target !== canvas || e.button !== 0) return;
  if (app.mode === 'walk') {
    // no pointer lock: drag = look around, click = walk there (the view turns to the walking direction)
    down = { x: e.clientX, y: e.clientY, walk: true, moved: false, yaw: walkLook.yaw, pitch: walkLook.pitch };
    return;
  }
  if (app.draw.on) { down = { x: e.clientX, y: e.clientY, unit: -1, moved: false, draw: true }; return; }
  if (app.floorTool) { down = { x: e.clientX, y: e.clientY, unit: -1, moved: false, floor: true }; return; }
  if (app.v4Tool) { down = { x: e.clientX, y: e.clientY, unit: -1, moved: false, v4: true }; return; }
  if (app.spaceTool) { down = { x: e.clientX, y: e.clientY, unit: -1, moved: false, space: true }; return; }
  // a node of a 3D channel under the cursor (while one is selected or nodes are shown): drag it
  if (space.showNodes && space.paths.length) {
    const sp = space.pick(activeCam(), canvas.getBoundingClientRect(), e.clientX, e.clientY, 10, true);
    if (sp && sp.node !== undefined) { orbit.enabled = false; down = { x: e.clientX, y: e.clientY, unit: -1, moved: false, spaceNode: { path: sp.path, node: sp.node, from: [...space.path(sp.path).nodes[sp.node]] } }; return; }
    // the selected 3D channel itself (segment or whole channel): drag = move it (Shift = the whole connected structure)
    const S0 = space.selected;
    if (sp && S0 && S0.node === undefined && sp.path === S0.path && (S0.seg === undefined || S0.seg === sp.seg || e.shiftKey)) {
      const p = space.path(sp.path), a = p.nodes[sp.seg], b = p.nodes[sp.seg + 1];
      const ids = e.shiftKey ? space.structureOf(sp.path) : [sp.path];
      orbit.enabled = false;
      down = { x: e.clientX, y: e.clientY, unit: -1, moved: false, spaceMove: { ids, seg: e.shiftKey || S0.seg === undefined ? null : S0.seg, grab: a.map((v, k) => v + (b[k] - v) * sp.t), orig: Object.fromEntries(ids.map((id) => [id, space.path(id).nodes.map((n) => [...n])])) } };
      return;
    }
  }
  const i = pick(e.clientX, e.clientY);
  down = { x: e.clientX, y: e.clientY, unit: i, moved: false, add: e.shiftKey || e.ctrlKey || e.metaKey, alt: e.altKey };
  if (i >= 0) {
    orbit.enabled = false; // grabbing a unit: don't orbit
  } else if (app.mode === 'plan') {
    down.box = true;
  }
}, { capture: true });

// double-click in the overview: glide the view centre (the orbit pivot) to the clicked point on a wall / the floor
let glide = null;
canvas.addEventListener('dblclick', (e) => {
  if (app.mode !== 'overview' || app.draw.on) return;
  ray.setFromCamera(toNDC(e.clientX, e.clientY), persp);
  const hits = ray.intersectObjects([...room.wallMeshes.filter((m) => m.visible && m.material !== room.ghostMat), room.floorMesh], false);
  if (!hits.length) return;
  const to = hits[0].point.clone();
  const shift = to.clone().sub(orbit.target);
  glide = { t: 0, from: orbit.target.clone(), camFrom: persp.position.clone(), shift };
});

addEventListener('pointermove', (e) => {
  if (app.draw.on && e.target === canvas) drawMove(e);
  if (app.floorTool && e.target === canvas) floorMove(e);
  if (app.v4Tool && e.target === canvas) v4Move(e);
  if (app.spaceTool && e.target === canvas) spaceMove(e);
  if (!down) return;
  if (down.walk) {
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    if (!down.moved && Math.hypot(dx, dy) > 4) down.moved = true;
    if (down.moved) {
      walkGo = null;
      walkLook.yaw = down.yaw + dx * 0.004;
      walkLook.pitch = THREE.MathUtils.clamp(down.pitch + dy * 0.004, -1.2, 1.2);
      persp.rotation.set(walkLook.pitch, walkLook.yaw, 0, 'YXZ');
    }
    return;
  }
  if (down.draw || down.floor || down.v4 || down.space) { if (Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) down.moved = true; return; }
  if (down.spaceNode) {
    if (!down.moved && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) { down.moved = true; v4.pushUndo(); space.selected = { path: down.spaceNode.path, node: down.spaceNode.node }; }
    if (down.moved) spaceDragNode(down.spaceNode, e.clientX, e.clientY);
    return;
  }
  if (down.spaceMove) {
    if (!down.moved && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 4) { down.moved = true; v4.pushUndo(); }
    if (down.moved) spaceDragMove(down.spaceMove, e.clientX, e.clientY);
    return;
  }
  const dx = e.clientX - down.x, dy = e.clientY - down.y;
  if (!down.moved && Math.hypot(dx, dy) > 4) {
    down.moved = true;
    if (down.unit >= 0 && !units.selected.has(down.unit)) select([down.unit], down.add);
    if (down.unit >= 0 && v4.state.on && v4.isV4Unit(units.units[down.unit])) v4.pushUndo();
  }
  if (!down.moved) return;
  if (down.box) {
    const r = canvas.getBoundingClientRect();
    Object.assign(boxEl.style, {
      display: 'block', left: Math.min(e.clientX, down.x) - r.left + 'px', top: Math.min(e.clientY, down.y) - r.top + 'px',
      width: Math.abs(dx) + 'px', height: Math.abs(dy) + 'px',
    });
  } else if (down.unit >= 0) {
    dragUnit(down.unit, e.clientX, e.clientY);
  }
});

addEventListener('pointerup', (e) => {
  if (!down) return;
  const d = down;
  down = null;
  if (d.walk) { if (!d.moved) walkTo(e.clientX, e.clientY); return; }
  orbit.enabled = app.mode === 'overview';
  if (d.draw) { if (!d.moved) drawClick(e); return; }
  if (d.floor) { if (!d.moved) floorClick(e); return; }
  if (d.v4) { if (!d.moved) v4Click(e); return; }
  if (d.space) { if (!d.moved) spaceClick(e); return; }
  if (d.spaceNode) { space.setAxis(null); if (!d.moved) { space.selected = { path: d.spaceNode.path, node: d.spaceNode.node }; space.build(); } else autosave(); ui.refreshSpace?.(); ui.refreshV4?.(); return; }
  if (d.spaceMove) {
    space.setAxis(null);
    if (d.moved) { autosave(); ui.refreshSpace?.(); ui.refreshV4?.(); return; }
    // a plain click on the selected channel: select the clicked segment
    const sp = spacePickAt(e.clientX, e.clientY);
    if (sp) { space.selected = sp.node !== undefined ? { path: sp.path, node: sp.node } : { path: sp.path, seg: sp.seg }; space.build(); ui.refreshSpace?.(); }
    return;
  }
  if (d.box && d.moved) {
    boxEl.style.display = 'none';
    const r = canvas.getBoundingClientRect();
    const x0 = Math.min(e.clientX, d.x), x1 = Math.max(e.clientX, d.x), y0 = Math.min(e.clientY, d.y), y1 = Math.max(e.clientY, d.y);
    const hit = [];
    for (let i = 0; i < units.units.length; i++) {
      if (units.units[i].hidden) continue;
      units.markers.getMatrixAt(i, _mm);
      const p = tmpV.setFromMatrixPosition(_mm).project(ortho);
      const sx = ((p.x + 1) / 2) * r.width + r.left, sy = ((1 - p.y) / 2) * r.height + r.top;
      if (sx >= x0 && sx <= x1 && sy >= y0 && sy <= y1) hit.push(i);
    }
    select(hit, d.add);
    return;
  }
  if (d.moved && d.unit >= 0) { autosave(); ui.refreshSelection(); ui.refreshV4?.(); return; }
  if (d.moved) return; // orbit/pan gesture
  if (d.unit >= 0) { d.add ? toggle(d.unit) : select([d.unit]); if (grid.selected) { grid.select(null); app.onLinesChanged?.(); } if (sponge.selectedLine) { sponge.selectFloorLine(null); ui.refreshSponge?.(); } if (v4.selected) { v4.select(null); ui.refreshV4?.(); } return; }
  const sp = spacePickAt(e.clientX, e.clientY);
  if (sp) { space.selected = sp.node !== undefined ? { path: sp.path, node: sp.node } : { path: sp.path, seg: sp.seg }; space.setShowNodes(true); ui.refreshSpace?.(); if (!d.add) select([]); return; }
  if (space.selected) { space.selected = null; space.setShowNodes(!!app.spaceTool); ui.refreshSpace?.(); }
  const vl = v4PickLine(e.clientX, e.clientY);
  if (vl) { v4.select(vl.id); ui.refreshV4?.(); if (!d.add) select([]); return; }
  if (v4.selected) { v4.select(null); ui.refreshV4?.(); }
  const fid = pickFloorLine(e.clientX, e.clientY);
  if (fid) { sponge.selectFloorLine(fid); ui.refreshSponge?.(); if (grid.selected) { grid.select(null); app.onLinesChanged?.(); } if (!d.add) select([]); return; }
  if (sponge.selectedLine) { sponge.selectFloorLine(null); ui.refreshSponge?.(); }
  const lid = pickLine(e.clientX, e.clientY);
  if (lid) { grid.select(lid); app.onLinesChanged?.(); if (!d.add) select([]); return; }
  if (grid.selected) { grid.select(null); app.onLinesChanged?.(); }
  if (!d.add) select([]);
});

// slide a unit along the mountable walls under the cursor
const floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
function dragUnit(i, x, y) {
  const u = units.units[i];
  if (u.wall === 'AIR') { dragAir(u, x, y); return; }
  if (v4.state.on && v4.free && v4.isV4Unit(u)) {
    // Version 7: a Pinrose dragged onto a 3D channel sits on it
    const sp = v4.v7 && space.paths.length ? space.pick(activeCam(), canvas.getBoundingClientRect(), x, y, 10, false) : null;
    if (sp && sp.seg !== undefined) { dragAir(u, x, y); return; }
    dragFree(u, x, y); return;
  }
  if (v4.state.on && v4.isV4Unit(u)) {
    // Version 4: a Pinrose only moves along / between channels - it jumps to the middle of the piece under the cursor
    const hit = v4Hit(x, y);
    const l = hit && (hit.line ?? v4.nearestLine(hit.point, hit.surf, 20));
    if (!l) return;
    const f = v4.unitFrame(u);
    v4.seat(u, l, v4.paramOn(l, hit.point), f ? f.ax : [0, 1]);
    units.refresh();
    ui.refreshSelection();
    return;
  }
  ray.setFromCamera(toNDC(x, y), activeCam());
  if (app.mode === 'plan') {
    floorPlane.constant = 0;
    const p = ray.ray.intersectPlane(floorPlane, tmpV);
    if (!p) return;
    const px = p.x / CM, py = p.z / CM;
    if (u.wall === 'FLOOR') { u.s = px; u.h = py; }
    else { const q = room.nearestMountable(px, py); if (!q) return; u.wall = q.wall.id; u.s = q.s; }
  } else {
    // free placement on any mountable wall face or on the floor
    const hit = surfaceHit(x, y);
    if (!hit) return;
    u.wall = hit.surf; u.s = hit.uv[0]; u.h = hit.uv[1];
  }
  // with the sponge grid on, a wall unit snaps to the middle of a channel segment (floor units: with floor snap on)
  const snap = u.wall === 'FLOOR' ? sponge.state.floorSnap : sponge.state.on;
  if (!(snap && sponge.snapUnit(u, units.units))) delete u.seat;
  units.refresh();
  ui.refreshSelection();
}

// ------------------------------------------------------------------ Version 5: free move / rotate of a Pinrose
// drag: the unit's centre follows the cursor on whatever surface is under it (wall / floor / ceiling, across walls), no
// snapping; it keeps its angle relative to the grid (so its type). Alt+drag: turn it - the tip points at the cursor,
// snapped to the allowed angles (type + k*90).
function dragFree(u, x, y) {
  const f0 = v4.unitFrame(u);
  if (!f0) return;
  const a0 = v4.unitAngle(u, f0);
  // the surface point (unfolded frame) under screen (x, y)
  const frameAt = (x, y) => {
    if (app.mode === 'plan') {
      ray.setFromCamera(toNDC(x, y), ortho);
      floorPlane.constant = 0;
      const p = ray.ray.intersectPlane(floorPlane, tmpV);
      if (!p) return null;
      const c = v4.wallCoords(f0.wall, p.x / CM, p.z / CM);
      return f0.surf === 'wall' ? { wall: f0.wall, surf: 'wall', s: c.s, y: f0.c[1] } // along its wall, same height
        : { wall: f0.wall, surf: f0.surf, s: c.s, y: f0.surf === 'floor' ? -c.d : v4.H + c.d };
    }
    const hit = v5Hit(x, y);
    if (!hit) return null;
    // floor / ceiling keep the wall frame the unit came from (its grid), else the nearest wall
    return v4.frameOfHit(hit, hit.surf !== 'wall' && (f0.surf === hit.surf || f0.surf === 'wall') ? f0.wall : null);
  };
  const f = frameAt(x, y);
  if (!f) return;
  if (down?.alt) {
    // rotate in place: tip toward the cursor (same surface frame only)
    if (f.wall !== f0.wall || f.surf !== f0.surf) return;
    const dx = f.s - f0.c[0], dy = f.y - f0.c[1];
    if (Math.hypot(dx, dy) < 2) return;
    const s = v4.snapFree((Math.atan2(dy, dx) * 180) / Math.PI, u.tilt);
    if (v4.v6) v4.turnFree(u, s.a, s.t); // about the channel point
    else v4.placeFree(u, f0.wall, f0.surf, f0.c, s.a);
  } else {
    // grab offset = unit centre - the surface point where the button went down (kept while on that surface), so the
    // unit moves exactly with the cursor; on another surface its centre goes to the cursor
    if (down && !down.grab) {
      const g0 = frameAt(down.x, down.y), off = g0 ? [f0.c[0] - g0.s, f0.c[1] - g0.y] : [0, 0];
      down.grab = g0 && g0.wall === f0.wall && g0.surf === f0.surf && Math.hypot(...off) < 30 ? { wall: g0.wall, surf: g0.surf, off } : { off: [0, 0] };
    }
    const g = down?.grab;
    const same = g && g.wall === f.wall && g.surf === f.surf;
    v4.placeFree(u, f.wall, f.surf, [f.s + (same ? g.off[0] : 0), f.y + (same ? g.off[1] : 0)], a0);
  }
  units.refresh();
  ui.refreshSelection(); ui.refreshV4?.();
}
// arrow keys (Version 5): nudge the selected Pinroses 1 cm (Shift 10 cm) along the surface, in the screen direction of the
// key snapped to the surface's grid axes (along the wall / up-down; on the floor / ceiling along / away from its wall)
function v5Nudge(code, big) {
  const sel = [...units.selected].map((i) => units.units[i]).filter((u) => v4.isV4Unit(u) && !u.hidden);
  if (!sel.length) return false;
  const cam = activeCam(), e = cam.matrixWorld.elements;
  const R = new THREE.Vector3(e[0], e[1], e[2]), Up = new THREE.Vector3(e[4], e[5], e[6]);
  const dir = code === 'ArrowRight' ? R : code === 'ArrowLeft' ? R.negate() : code === 'ArrowUp' ? Up : Up.negate();
  const step = big ? 10 : 1;
  for (const u of sel) {
    const f = v4.unitFrame(u); if (!f) continue;
    const p0 = v4.world(f.wall, f.surf, f.c[0], f.c[1]), es = v4.world(f.wall, f.surf, f.c[0] + 1, f.c[1]).sub(p0).normalize(), ey = v4.world(f.wall, f.surf, f.c[0], f.c[1] + 1).sub(p0).normalize();
    const a = dir.dot(es), b = dir.dot(ey);
    if (Math.abs(a) < 1e-3 && Math.abs(b) < 1e-3) continue;
    if (Math.abs(a) >= Math.abs(b)) v4.nudge(u, Math.sign(a) * step, 0); else v4.nudge(u, 0, Math.sign(b) * step);
  }
  units.refresh(); ui.refreshSelection(); ui.refreshV4?.(); autosave();
  return true;
}

// ------------------------------------------------------------------ Version 7: channels in free 3D space
// tools: 'draw' = a polyline of straight channels in the air (first click snaps to a channel node / end or a surface;
// then each click adds a node: X / Y / Z lock an axis, V toggles the level / upright drawing plane, S = end on a surface,
// 45 / 90 degree + grid-step snapping from the panel, typed coordinates; Enter / Esc / the last node again = finish);
// 'unit' = click a 3D channel to put a Pinrose on it. Without a tool: click a 3D channel / node to select it, drag a node
// to move it (X / Y / Z lock), Delete removes it.
function setSpaceTool(t) {
  if (t && app.v4Tool) v4SetTool(null);
  if (t && app.draw.on) setDraw(false);
  if (t && app.floorTool) setFloorTool(null);
  if (app.spaceTool === 'draw' && t !== 'draw') spaceFinish(true);
  app.spaceTool = t; app.spaceStart = null; app.spaceCur = null; app.spaceNext = null; app.spaceAxis = null; app.spaceSurf = false;
  space.setPreview(null); space.setAxis(null);
  space.setShowNodes(!!t || !!space.selected);
  canvas.style.cursor = t ? 'crosshair' : '';
  ui.refreshSpace?.();
}
// every channel node of the wall / floor / ceiling grid (line ends + crossings on the same surface), world metres
let _v4NodeCache = null;
function v4Nodes() {
  const sig = `${room.id}:${room.wallHeight}:${v4.lines.length}:${v4.lines[0]?.id}:${v4.lines.at(-1)?.id}:${v4.state.on}`;
  if (_v4NodeCache?.sig === sig) return _v4NodeCache.pts;
  const pts = [];
  if (v4.state.on) {
    const by = {};
    for (const l of v4.lines) (by[`${l.wall}|${l.surf}`] ??= []).push(l);
    for (const list of Object.values(by)) {
      const E = list.map((l) => v4.ends(l));
      for (let i = 0; i < list.length; i++) {
        for (const p of E[i]) pts.push([list[i], p]);
        for (let j = i + 1; j < list.length; j++) {
          const [p, q] = E[i], [a, c] = E[j];
          const d1 = [q[0] - p[0], q[1] - p[1]], d2 = [c[0] - a[0], c[1] - a[1]], den = d1[0] * d2[1] - d1[1] * d2[0];
          if (Math.abs(den) < 1e-9) continue;
          const rx = a[0] - p[0], ry = a[1] - p[1], t = (rx * d2[1] - ry * d2[0]) / den, u = (rx * d1[1] - ry * d1[0]) / den;
          if (t >= -1e-6 && t <= 1 + 1e-6 && u >= -1e-6 && u <= 1 + 1e-6) pts.push([list[i], [p[0] + d1[0] * t, p[1] + d1[1] * t]]);
        }
      }
    }
  }
  const out = pts.map(([l, p]) => v4.world(l.wall, l.surf, p[0], p[1], 0.9));
  _v4NodeCache = { sig, pts: out };
  return out;
}
// the channel node (3D path node or grid node) nearest to the cursor within tol px -> plan cm [x, y, z]
function spaceSnapPoint(x, y, tol = 14, skip = null) {
  const cam = activeCam(), r = canvas.getBoundingClientRect(), v = new THREE.Vector3();
  let best = null;
  const test = (W, tag) => {
    v.copy(W).project(cam); if (v.z > 1) return;
    const sx = ((v.x + 1) / 2) * r.width + r.left, sy = ((1 - v.y) / 2) * r.height + r.top, d = Math.hypot(sx - x, sy - y);
    if (d < tol && (!best || d < best.d)) best = { d, p: fromW(W).map((q) => Math.round(q * 10) / 10), tag };
  };
  for (const n of space.pathNodes()) if (!(skip && skip.path === n.path && skip.node === n.node)) test(toW(n.p), 'node');
  for (const W of v4Nodes()) test(W, 'grid');
  return best;
}
// the point on a wall / the floor / the ceiling under the cursor, 0.9 cm off it (a channel ending on that surface)
function spaceSurfacePoint(x, y) {
  const h = v5Hit(x, y); if (!h) return null;
  const p = h.point.clone();
  if (h.surf === 'wall' && h.wall) { const w = room.wall(h.wall), q = room.projectOnWall(w, p.x / CM, p.z / CM), pt = room.pointAt(w, q.s); p.x += pt.n[0] * 0.009; p.z += pt.n[1] * 0.009; }
  else if (h.surf === 'floor') p.y = 0.009; else if (h.surf === 'ceiling') p.y = room.wallHeight * CM - 0.009;
  return fromW(p).map((q) => Math.round(q * 10) / 10);
}
function spaceLast() { return app.spaceCur ? space.path(app.spaceCur)?.nodes.at(-1) : app.spaceStart; }
function spaceCandidate(x, y) {
  const last = spaceLast(); if (!last) return null;
  if (!app.spaceAxis) { const s = spaceSnapPoint(x, y); if (s) return s.p; }
  if (app.spaceSurf) { const p = spaceSurfacePoint(x, y); if (p) return p; }
  ray.setFromCamera(toNDC(x, y), activeCam());
  const plane = app.mode === 'plan' ? 'h' : app.spacePlane;
  return space.nextNode(last, ray.ray, app.spaceAxis, plane, activeCam().getWorldDirection(new THREE.Vector3()));
}
function spaceMove(e) {
  const x = e.clientX, y = e.clientY;
  if (app.spaceTool !== 'draw') return;
  const last = spaceLast();
  if (!last) { const s = spaceSnapPoint(x, y) ?? (() => { const p = spaceSurfacePoint(x, y); return p && { p }; })(); space.setPreview(null, s?.p ?? null); return; }
  const n = spaceCandidate(x, y);
  app.spaceNext = n;
  space.setPreview(last, n);
  space.setAxis(last, app.spaceAxis);
  ui.refreshSpace?.();
}
function spacePushNode(n) {
  const last = spaceLast(); if (!last || !n) return false;
  if (space.lenCm(last, n) < 0.5) { spaceFinish(); return false; }
  v4.pushUndo();
  if (!app.spaceCur) app.spaceCur = space.addPath([last, n]).id;
  else { space.path(app.spaceCur).nodes.push(n.map((v) => Math.round(v * 10) / 10)); space.build(); }
  space.setPreview(n, null); space.setGizmo(n, app.spaceAxis);
  autosave(); ui.refreshV4?.(); ui.refreshSpace?.();
  return true;
}
function spaceClick(e) {
  const x = e.clientX, y = e.clientY;
  if (app.spaceTool === 'unit') {
    const hit = space.pick(activeCam(), canvas.getBoundingClientRect(), x, y, 12, false);
    if (!hit || hit.seg === undefined) return toast('Click on a channel in the space', true);
    v4.pushUndo();
    ray.setFromCamera(toNDC(x, y), activeCam());
    const u = { id: nextUnitId(), rpm: 5, dir: 'cw', on: true, hidden: false };
    const st = SEG_STATE_OF(app.v4BrushTilt);
    space.placeUnit(u, hit.path, hit.seg, space.rayParam(hit.path, hit.seg, ray.ray), st.a, st.t, 0);
    units.units.push(u); units.setUnits(units.units); select([units.units.length - 1]);
    autosave(); ui.refreshV4?.(); ui.refreshSpace?.();
    return toast(`${u.id} on the 3D channel ${hit.path} · type ${u.tilt > 0 ? '+' : ''}${u.tilt}° · R / shift-R: next angle · F: other side · drag along the channel`);
  }
  if (app.spaceTool !== 'draw') return;
  if (!spaceLast()) {
    const s = spaceSnapPoint(x, y);
    const p = s?.p ?? spaceSurfacePoint(x, y);
    if (!p) return toast('Start on a channel node / end, or on a wall / the floor / the ceiling', true);
    app.spaceStart = p; app.spaceCur = null;
    space.setPreview(p, null); space.setGizmo(p, app.spaceAxis); ui.refreshSpace?.();
    return toast(`Start at x ${p[0]} y ${p[1]} h ${p[2]} cm${s ? ' (on a channel ' + (s.tag === 'node' ? 'node of a 3D channel' : 'node') + ')' : ''} · move + click to add nodes · X / Y / Z lock an axis · V upright plane · S end on a surface · Enter / Esc finish`);
  }
  const n = app.spaceNext ?? spaceCandidate(x, y);
  spacePushNode(n);
}
const SEG_STATE_OF = (t) => ({ a: 90 + (t ?? 0), t: t ?? 0 });
// typed node: mode 'rel' [dx, dy, dz] | 'abs' [x, y, z] | 'polar' [length, horizontal angle (deg, 0 = +x / right, 90 = +y),
// vertical angle (deg, + up)] - from the last node
function spaceAddTyped(mode, v) {
  const last = spaceLast();
  if (!last) return toast('Start a 3D channel first (+ Add 3D channel, click a channel node or a surface)', true);
  let n;
  if (mode === 'abs') n = [...v];
  else if (mode === 'polar') { const [L, az, el] = v, a = (az * Math.PI) / 180, b = (el * Math.PI) / 180; n = [last[0] + L * Math.cos(b) * Math.cos(a), last[1] + L * Math.cos(b) * Math.sin(a), last[2] + L * Math.sin(b)]; }
  else n = last.map((q, k) => q + v[k]);
  n[2] = Math.max(0, n[2]);
  return spacePushNode(n.map((q) => Math.round(q * 10) / 10));
}
// straight down to the floor from the last node
function spaceDropToFloor() { const last = spaceLast(); if (!last) return toast('Start a 3D channel first', true); return spacePushNode([last[0], last[1], 0]); }
function spaceFinish(quiet = false) {
  const id = app.spaceCur;
  app.spaceStart = null; app.spaceCur = null; app.spaceNext = null; app.spaceAxis = null;
  space.setPreview(null); space.setAxis(null);
  if (id && !quiet) { const p = space.path(id); toast(`3D channel ${id}: ${p.nodes.length - 1} segment(s), ${(space.segs(p).reduce((a, [q, w]) => a + space.lenCm(q, w), 0) / 100).toFixed(2)} m · click to start another (Esc again = stop the tool)`); }
  ui.refreshSpace?.(); ui.refreshV4?.();
}
// units on 3D channels after an edit that renumbers segments: keep them on the same piece of channel
function spaceFixUnits(op, id, i) {
  for (const u of units.units) {
    const o = u.on3d; if (!o || o.path !== id) continue;
    if (op === 'split') { if (o.seg === i) { if (o.t < 0.5) o.t *= 2; else { o.seg++; o.t = (o.t - 0.5) * 2; } } else if (o.seg > i) o.seg++; }
    if (op === 'delNode') { if (o.seg >= i && o.seg > 0) o.seg--; }
  }
  const lost = [];
  for (const u of units.units) {
    if (u.wall !== 'AIR') continue;
    const p = space.path(u.on3d?.path);
    if (p && u.on3d.seg > p.nodes.length - 2) u.on3d.seg = p.nodes.length - 2;
    if (!space.poseUnit(u)) lost.push(u);
  }
  if (lost.length) {
    // their channel is gone: they go back to the nearest wall (still counted)
    for (const u of lost) { const q = room.nearestMountable(u.s, u.h); delete u.on3d; delete u.air; v4.placeNew(u, q.wall.id, 'wall', [q.s, 140], 90, u.tilt ?? 0); }
    toast(`${lost.length} Pinrose(s) lost their 3D channel and went to the nearest wall: ${lost.map((u) => u.id).join(', ')}`, true);
  }
  units.refresh();
}
// panel / key edits of the selected 3D channel: split, delete, duplicate, mirror, kind, roll
function spaceEdit(op, arg) {
  const S = space.selected;
  if (!S && op !== 'demo') return toast('Click a 3D channel or a node first', true);
  v4.pushUndo();
  const struct = S ? space.structureOf(S.path) : [];
  if (op === 'delete') {
    if (S.node !== undefined) { const i = S.node; space.deleteNode(S.path, i); spaceFixUnits('delNode', S.path, i); }
    else if (S.seg !== undefined) {
      // units on the removed piece go back to a wall; the others stay on their part of the path
      const ids = space.deleteSeg(S.path, S.seg);
      for (const u of units.units) {
        const o = u.on3d; if (!o || o.path !== S.path) continue;
        if (o.seg === S.seg) o.path = null; else if (o.seg < S.seg) o.path = ids.a; else { o.path = ids.b; o.seg -= S.seg + 1; }
      }
      spaceFixUnits('none', S.path, 0);
    } else { space.deletePath(S.path); spaceFixUnits('none', S.path, 0); }
  } else if (op === 'deletePath') { for (const id of arg === 'structure' ? struct : [S.path]) space.deletePath(id); spaceFixUnits('none', S.path, 0); }
  else if (op === 'split') {
    if (S.seg === undefined) return toast('Select a segment (not a node) to split it', true);
    space.splitSeg(S.path, S.seg); spaceFixUnits('split', S.path, S.seg);
  } else if (op === 'duplicate') { const c = space.duplicate(arg?.whole === false ? [S.path] : struct, arg?.off ?? [0, 60, 0]); space.selected = { path: c[0].id }; }
  else if (op === 'mirror') { const c = space.mirror(arg?.whole === false ? [S.path] : struct, arg?.axis ?? 'x', arg?.copy ?? true, Number.isFinite(arg?.c) ? arg.c : null); if (c[0]) space.selected = { path: c[0].id }; }
  else if (op === 'kind') { const p = space.path(S.path); p.kind = p.kind === 'thick' ? 'thin' : 'thick'; space.build(); spaceFixUnits('none', S.path, 0); }
  else if (op === 'roll') { const p = space.path(S.path); p.roll = (((p.roll ?? 0) + (arg ?? 45)) % 360 + 360) % 360; space.build(); spaceFixUnits('none', S.path, 0); }
  else if (op === 'moveNode') { space.moveNode(S.path, S.node, arg); spaceFixUnits('none', S.path, 0); }
  else if (op === 'move') {
    // typed move by [dx, dy, dz] cm: scope 'structure' = the whole connected structure, else the selection (node / segment / channel)
    const off = [...(arg?.off ?? [0, 0, 0])], scope = arg?.scope ?? 'selection';
    // never below the floor: the lowest moved node stops at 0 (the shape is kept)
    const p0 = space.path(S.path), movedNodes = scope === 'structure' ? struct.flatMap((id) => space.path(id).nodes) : S.node !== undefined ? [p0.nodes[S.node]] : S.seg !== undefined ? [p0.nodes[S.seg], p0.nodes[S.seg + 1]] : p0.nodes;
    const minZ = Math.min(...movedNodes.map((n) => n[2])); if (minZ + off[2] < 0) off[2] = -minZ;
    if (scope === 'structure') space.translate(struct, off);
    else if (S.node !== undefined) { const p = space.path(S.path); space.moveNode(S.path, S.node, p.nodes[S.node].map((v, k) => k === 2 ? Math.max(0, v + off[k]) : v + off[k])); }
    else if (S.seg !== undefined) space.translate([S.path], off, S.seg);
    else space.translate([S.path], off);
    for (const id of scope === 'structure' ? struct : [S.path]) spaceFixUnits('none', id, 0);
  }
  space.setShowNodes(true);
  units.refresh(); ui.refreshSelection(); ui.refreshV4?.(); ui.refreshSpace?.(); autosave();
}
function spaceTurnUnit(deg) {
  const sel = [...units.selected].map((i) => units.units[i]).filter((u) => u.wall === 'AIR');
  if (!sel.length) return toast('Select a Pinrose on a 3D channel first', true);
  v4.pushUndo();
  for (const u of sel) space.turnAround(u, deg);
  units.refresh(); ui.refreshSelection(); ui.refreshV4?.(); autosave();
}
// what 3D thing is under the cursor (node first)
function spacePickAt(x, y) { return space.paths.length ? space.pick(activeCam(), canvas.getBoundingClientRect(), x, y, 10, true) : null; }
// drag a selected node: along a locked axis, else in the level plane (V: upright), snapped to the grid step; ends snap
// to channel nodes
function spaceDragNode(d, x, y) {
  const p = space.path(d.path); if (!p) return;
  const from = d.from;
  let n = null;
  if (!app.spaceAxis) { const s = spaceSnapPoint(x, y, 12, { path: d.path, node: d.node }); if (s) n = s.p; }
  if (!n) {
    ray.setFromCamera(toNDC(x, y), activeCam());
    const sv = space.state.angleSnap; space.state.angleSnap = false;
    n = space.nextNode(from, ray.ray, app.spaceAxis, app.mode === 'plan' ? 'h' : app.spacePlane, activeCam().getWorldDirection(new THREE.Vector3()));
    space.state.angleSnap = sv;
  }
  if (!n) return;
  p.nodes[d.node] = n; space.build();
  space.setAxis(from, app.spaceAxis);
  for (const u of units.units) if (u.on3d?.path === d.path) space.poseUnit(u);
  units.refresh(); ui.refreshSpace?.();
}
// drag the selected segment / channel / structure (Shift): the grab point follows the cursor (X / Y / Z lock, level or
// upright plane), snapped to the grid step; the moved nodes keep their shape
function spaceDragMove(d, x, y) {
  ray.setFromCamera(toNDC(x, y), activeCam());
  const sv = space.state.angleSnap; space.state.angleSnap = false;
  const g2 = space.nextNode(d.grab, ray.ray, app.spaceAxis, app.mode === 'plan' ? 'h' : app.spacePlane, activeCam().getWorldDirection(new THREE.Vector3()));
  space.state.angleSnap = sv;
  if (!g2) return;
  const off = g2.map((v, k) => space.q(v - d.grab[k]));
  // never below the floor
  const minZ = Math.min(...d.ids.flatMap((id) => (d.seg !== null ? [d.orig[id][d.seg], d.orig[id][d.seg + 1]] : d.orig[id]).map((n) => n[2])));
  if (minZ + off[2] < 0) off[2] = -minZ;
  for (const id of d.ids) { const p = space.path(id); if (p) p.nodes = d.orig[id].map((n) => [...n]); }
  space.translate(d.ids, off, d.seg);
  space.setAxis(d.grab.map((v, k) => v + off[k]), app.spaceAxis);
  for (const u of units.units) if (u.on3d && d.ids.includes(u.on3d.path)) space.poseUnit(u);
  units.refresh(); ui.refreshSpace?.();
}
// a Pinrose on a 3D channel follows the cursor along the channels; off them it goes onto the wall / floor under it
function dragAir(u, x, y) {
  const hit = space.pick(activeCam(), canvas.getBoundingClientRect(), x, y, 16, false);
  if (hit && hit.seg !== undefined) {
    ray.setFromCamera(toNDC(x, y), activeCam());
    const o = u.on3d ?? { a: 90, tau: u.tilt ?? 0, face: 0 };
    space.placeUnit(u, hit.path, hit.seg, space.rayParam(hit.path, hit.seg, ray.ray), o.a, o.tau, o.face ?? 0);
  } else {
    const h = v5Hit(x, y), f = h && v4.frameOfHit(h);
    if (!f) return;
    delete u.on3d; delete u.air;
    v4.placeNew(u, f.wall, f.surf, [f.s, f.y], 90, u.tilt ?? 0);
  }
  units.refresh(); ui.refreshSelection(); ui.refreshV4?.();
}

// ------------------------------------------------------------------ loop
function onResize() {
  const w = viewEl.clientWidth, hgt = viewEl.clientHeight;
  renderer.setSize(w, hgt);
  labelRenderer.setSize(w, hgt);
  persp.aspect = w / hgt;
  persp.updateProjectionMatrix();
  // ortho frustum sized to fit the room (metres), keep aspect
  const rw = (b.maxX - b.minX) * CM + 3, rh = (b.maxY - b.minY) * CM + 3;
  const half = Math.max(rw / 2, (rh / 2) * (w / hgt));
  ortho.left = -half; ortho.right = half; ortho.top = half * (hgt / w); ortho.bottom = -half * (hgt / w);
  ortho.updateProjectionMatrix();
  if (app._wallFit) {
    const { len, h } = app._wallFit;
    const hw = Math.max(len / 2, (h / 2) * (w / hgt));
    elev.left = -hw; elev.right = hw; elev.top = hw * (hgt / w); elev.bottom = -hw * (hgt / w);
    elev.updateProjectionMatrix();
  }
}
addEventListener('resize', onResize);

const fpsEl = document.getElementById('fps');
let last = performance.now(), acc = 0, frames = 0;
const fwd = new THREE.Vector3(), side = new THREE.Vector3();
function tick(now) {
  const dt = Math.min(0.1, (now - last) / 1000);
  last = now;
  if (app.mode === 'walk' && walkGo) {
    walkGo.t = Math.min(1, walkGo.t + dt / walkGo.dur);
    const k = walkGo.t * walkGo.t * (3 - 2 * walkGo.t);
    const kt = Math.min(1, walkGo.t * 2.2); // turn first, quickly
    const kk = kt * kt * (3 - 2 * kt);
    persp.position.lerpVectors(walkGo.from, walkGo.to, k);
    walkLook.yaw = walkGo.yaw0 + (walkGo.yaw1 - walkGo.yaw0) * kk;
    walkLook.pitch = walkGo.pitch0 + (walkGo.pitch1 - walkGo.pitch0) * kk;
    persp.rotation.set(walkLook.pitch, walkLook.yaw, 0, 'YXZ');
    if (walkGo.t >= 1) walkGo = null;
  }
  if (app.mode === 'walk') {
    const sp = WALK_SPEED * (keys.ShiftLeft || keys.ShiftRight ? 2.5 : 1) * dt;
    persp.getWorldDirection(fwd); fwd.y = 0; fwd.normalize();
    side.crossVectors(fwd, persp.up).normalize();
    const mv = new THREE.Vector3();
    if (keys.KeyW || keys.ArrowUp) mv.add(fwd);
    if (keys.KeyS || keys.ArrowDown) mv.sub(fwd);
    if (keys.KeyD || keys.ArrowRight) mv.add(side);
    if (keys.KeyA || keys.ArrowLeft) mv.sub(side);
    if (mv.lengthSq()) {
      mv.normalize().multiplyScalar(sp);
      const [nx, ny] = room.collide((persp.position.x + mv.x) / CM, (persp.position.z + mv.z) / CM, 30);
      persp.position.set(nx * CM, EYE_HEIGHT_CM * CM, ny * CM);
    }
  } else if (app.mode === 'overview') {
    // WASD / arrows: slide the view sideways / forward (on the floor plane), Q / E: down / up - the view keeps its angle
    const sp = 3.0 * (keys.ShiftLeft || keys.ShiftRight ? 3 : 1) * dt;
    persp.getWorldDirection(fwd); fwd.y = 0; fwd.normalize();
    side.crossVectors(fwd, persp.up).normalize();
    const mv = new THREE.Vector3();
    if (keys.KeyW || keys.ArrowUp) mv.add(fwd);
    if (keys.KeyS || keys.ArrowDown) mv.sub(fwd);
    if (keys.KeyD || keys.ArrowRight) mv.add(side);
    if (keys.KeyA || keys.ArrowLeft) mv.sub(side);
    if (keys.KeyE) mv.y += 1;
    if (keys.KeyQ) mv.y -= 1;
    if (mv.lengthSq() && !(keys.ControlLeft || keys.MetaLeft)) { mv.normalize().multiplyScalar(sp); persp.position.add(mv); orbit.target.add(mv); }
    if (glide) {
      glide.t = Math.min(1, glide.t + dt / 0.45);
      const k = glide.t * glide.t * (3 - 2 * glide.t);
      orbit.target.copy(glide.from).addScaledVector(glide.shift, k);
      persp.position.copy(glide.camFrom).addScaledVector(glide.shift, k);
      if (glide.t >= 1) glide = null;
    }
    orbit.update();
  }
  else if (app.mode === 'wall') elevCtl.update();
  else planCtl.update();
  units.animate(dt);
  partitions.update(dt);
  room.cutaway(persp.position, app.mode === 'overview' && app.cutaway);
  const cam = activeCam();
  renderer.render(scene, cam);
  labelRenderer.render(scene, cam);
  frames++; acc += dt;
  if (acc > 0.5) { app.fps = frames / acc; fpsEl.textContent = `${app.fps.toFixed(0)} fps · ${units.units.length} units`; frames = 0; acc = 0; }
  requestAnimationFrame(tick);
}

// ------------------------------------------------------------------ boot
(async () => {
  try {
    await units.load(UNIT_GLB);
    // Version 5: the uncut v15 cover (free placement) + the v15 meta (kept for the line geometry)
    await units.loadV15(UNIT_V15_GLB);
    v4.v15 = V15_META;
    // Version 6: the v17 covers (uncut shell + the 9 printed types) + the v17 meta (channel point M)
    await units.loadV17(UNIT_V17_UNCUT_GLB, UNIT_V17_GLB, Object.fromEntries(Object.entries(V17_META.types).map(([t, v]) => [t, v.name])));
    v4.v17 = V17_META;
    // seat offsets are solved for the real cover outline (its two straight sides), not elbow.py's ideal teardrop
    sponge.useUnitOutline(units.coverSides());
  } catch (err) {
    toast('Failed to load unit model: ' + err.message, true);
    throw err;
  }
  setUnits(generateLayout(room, { seed: app.seed }));
  try {
    loadLayout(parseLayout(JSON.stringify(START_LAYOUT)));
    // keep Eily's versions in the list, so they are always one click away
    const KEY = 'pinrose.versions';
    const o = JSON.parse(localStorage.getItem(KEY) || '{}');
    let added = false;
    for (const [name, L] of [['Version 1 (Eily, 28.11)', V1_LAYOUT], ['Version 2 (Eily, 2.12)', START_LAYOUT]]) {
      if (o[name]) continue;
      o[name] = { saved: Date.parse(L.savedAt) || Date.now(), units: L.units.length, json: JSON.stringify(L) };
      added = true;
    }
    if (added) { localStorage.setItem(KEY, JSON.stringify(o)); ui.renderVersions?.(); }
    // Version 7 saved before the bottom run moved above the sockets (rows differ from the grid file): kept under an
    // "(old ...)" name so her edits are not lost, and Version 7 / the demo open fresh on the new grid
    {
      const o2 = JSON.parse(localStorage.getItem(KEY) || '{}'); let moved = false;
      for (const n of [V7_NAME, V7_DEMO_NAME]) {
        if (!o2[n]) continue;
        let rB = null; try { rB = JSON.parse(o2[n].json)?.v4?.rows?.wall?.[0] ?? null; } catch { rB = null; }
        if (rB === V7_DATA.rows.wall[0]) continue;
        o2[`${n} (old: bottom run ${rB ?? '?'})`] = o2[n]; delete o2[n]; moved = true;
      }
      if (moved) { localStorage.setItem(KEY, JSON.stringify(o2)); ui.renderVersions?.(); }
    }
    // Version 3 (sponge grid) stays in the list: seated fresh from Version 2 the first time
    if (!o['Version 3 sponge grid']) seatWalls(true);
    // open on Version 6 (inner squares, 60 Pinroses on the 9 v17 types; her own if she already edited it, else fresh
    // from the grid file). Versions 4 and 5 are put in the list first (fresh the first time). The sponge grid and the
    // older drawn lines stay hidden so two versions never sit on top of each other
    if (!JSON.parse(localStorage.getItem(KEY) || '{}')[V4_NAME]) openVersion4(false);
    if (!JSON.parse(localStorage.getItem(KEY) || '{}')[V5_NAME]) openVersion5(false);
    if (!JSON.parse(localStorage.getItem(KEY) || '{}')[V6_NAME]) openVersion6(false);
    if (!JSON.parse(localStorage.getItem(KEY) || '{}')[V7_DEMO_NAME]) openVersion7Demo(false);
    // open on Version 7 (the measured space)
    openVersion7(false);
    setOldLinesVisible(false);
    ui.refreshSponge?.();
    ui.refreshV4?.();
  } catch (err) { toast('Could not open the saved arrangement: ' + err.message, true); }
  ui.setMode('overview');
  units.dots.visible = app.unitDots;
  showLabels();
  onResize();
  requestAnimationFrame(tick);
  document.body.classList.add('ready');
})();

// test / console hooks
window.__sim = { get ui() { return ui; }, export3D, export3DModel, exportLib: { modelToDAE, modelToGLB, modelToSTL, modelStats }, segment, app, sponge, v4, space, setRoomGeometry, openVersion7, openVersion7Demo, spaceClick, spaceMove, spacePickAt, toW, fromW, v4Hit, v5Hit, v5Nudge, v4Click, v4PickLine, openVersion4, openVersion5, openVersion6, openVersion, seatWalls, seatFloor, setFloorTool, floorClick, grid, partitions, elev, elevCtl, viewWall, surfaceHit, snapUV, THREE, scene, persp, ortho, orbit, walk, units, room, lighting, setMode, select, mulberry32, renderer,
  // benchmark helper: n synchronous animate+render passes, returns ms per frame (includes GPU via readPixels sync)
  bench(n = 60) {
    const gl = renderer.getContext(), px = new Uint8Array(4);
    const t0 = performance.now();
    for (let i = 0; i < n; i++) { units.animate(1 / 60); renderer.render(scene, activeCam()); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); }
    return (performance.now() - t0) / n;
  },
  setWalkPose(xcm, ycm, yawDeg, pitchDeg = 0) {
    persp.position.set(xcm * CM, EYE_HEIGHT_CM * CM, ycm * CM);
    persp.rotation.set(THREE.MathUtils.degToRad(pitchDeg), THREE.MathUtils.degToRad(yawDeg), 0, 'YXZ');
  },
};
