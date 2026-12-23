// Headless check of Version 7 = the MEASURED space (media/measured/space_measured_2026-12.jpg): room_v7.json walls / heights,
// the real ceiling grid (2 fields, 2.8 cm, at 273), the 11 sockets + the 0.10 pier zone, the V5-principle grid on it (thick runs 40 / 246, thick
// verticals = the real ceiling-grid lines continued onto the walls), 60 Pinroses on the 9 v17 types (none on a socket),
// channels in free 3D space (draw with axis lock / gizmo / typed nodes / drop to floor, edit: move a node / segment /
// channel / whole structure by drag or typed Δ, split / delete / copy by Δ / mirror about a typed plane / undo, Pinroses on
// them, metres "in the space", saved + export / import), the "Version 7 + 3D demo" version, and the older
// versions still on the old room. + screenshots in docs/v7.
// `npm run dev` first (port 5178), then: node tools/verify_v7.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/v7', import.meta.url).pathname;
const ROOM = JSON.parse(fs.readFileSync(new URL('../room_v7.json', import.meta.url)));
const DATA = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v7_measured.json', import.meta.url)));
const V7 = 'Version 7 - measured space (real ceiling grid + sockets)', V7D = 'Version 7 + 3D demo', V6 = 'Version 6 - inner squares (60 Pinroses, 9 angles)';
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, acceptDownloads: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (['error'].includes(m.type())) logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
let fails = 0;
const ok = (name, cond, extra = '') => { if (!cond) fails++; console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra ? '  ' + extra : '')); };
const E = (f, a) => page.evaluate(f, a);
const URL0 = process.env.SIM_URL || 'http://127.0.0.1:5178/';
const boot = async () => { await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 40000 }); await page.waitForTimeout(900); };
await page.goto(URL0); await boot();
// fresh: drop saved Version 7s so the files are what opens
await E(() => { const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}'); for (const k of Object.keys(o)) if (k.startsWith('Version 7')) delete o[k]; localStorage.setItem('pinrose.versions', JSON.stringify(o)); });
await page.reload(); await boot();
const helpers = () => E(() => {
  window.__scr = (p) => { const s = __sim, cam = s.app.mode === 'plan' ? s.ortho : s.app.mode === 'wall' ? s.elev : s.persp; const v = p.clone().project(cam), r = s.renderer.domElement.getBoundingClientRect(); return [((v.x + 1) / 2) * r.width + r.left, ((1 - v.y) / 2) * r.height + r.top]; };
  window.__look = (pos, tgt) => { const s = __sim; s.setMode('overview'); s.persp.position.set(...pos); s.orbit.target.set(...tgt); s.orbit.update(); };
});
await helpers();
const shot = async (name) => { await page.waitForTimeout(500); await E(() => { const t = document.getElementById('toast'); if (t) t.className = ''; __sim.ui.refreshSpace?.(); __sim.ui.refreshV4?.(); }); await page.waitForTimeout(700); await page.screenshot({ path: `${OUT}/${name}` }); };

// ---------------------------------------------------------------- 1. opens on Version 7, the measured room
const st = await E(() => {
  const s = __sim, V = s.v4, U = s.units.units;
  return { ver: s.app.versionName, room: s.room.id, H: s.room.wallHeight, v7: V.v7, lines: V.lines.length, n: U.length, wall: U.filter((u) => !['FLOOR', 'CEIL', 'AIR'].includes(u.wall)).length, floor: U.filter((u) => u.wall === 'FLOOR').length,
    vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')), types: V.typeCounts(U).by, sponge: s.sponge.state.on, old: s.grid.profilesVisible,
    walls: Object.fromEntries(s.room.walls.map((w) => [w.id, +w.length.toFixed(1)])), set: s.units.coverSet };
});
ok(`opens by default on "${V7}" (room v7, ceiling 286)`, st.ver === V7 && st.room === 'v7' && st.H === 286 && st.v7, JSON.stringify({ ver: st.ver, room: st.room, H: st.H }));
ok('Versions 1-6, Version 7 and "Version 7 + 3D demo" all in the list', ['Version 1 (Eily, 28.11)', 'Version 2 (Eily, 2.12)', 'Version 3 sponge grid', 'Version 4 square grid', V6, V7, V7D].every((n) => st.vers.includes(n)), st.vers.length + ' versions');
ok(DATA.lines.length + ' channels (= grid_v7_measured.json) and EXACTLY 60 Pinroses (54 on walls, 6 on the floor)', st.lines === DATA.lines.length && DATA.lines.length === 278 && st.n === 60 && st.wall === 54 && st.floor === 6, `${st.lines} / ${st.n} (${st.wall} + ${st.floor})`);
ok('all 9 v17 types used (0 +12 -14 +25 -27 +38 -40 +45 +50), v17 covers', Object.keys(st.types).length === 9 && Object.values(st.types).every((c) => c > 0) && st.set.startsWith('v17'), JSON.stringify(st.types));
const W = st.walls;
ok('walls = the drawing: 3.665 / 5.976 / 9.879 / 8.35 / 6.364 / left 5.717 (window piece incl.)', Math.abs(W['W-chamfer'] - 366.5) < 0.2 && Math.abs(W['N-west'] - 597.6) < 0.2 && Math.abs(W['N-east'] - 987.9) < 0.2 && Math.abs(W.E - 835) < 0.2 && Math.abs(W['S-west'] - 636.4) < 0.2 && Math.abs(W['W-south'] + W['W-window'] + W['W-north'] - 571.7) < 0.3, JSON.stringify(W));
ok('foyer walls 3.655 / 1.520 / opening 2.761 closes the plan (column from the two lengths)', Math.abs(W['X-3655'] - 365.5) < 0.2 && Math.abs(W['X-stub'] - 152) < 0.2 && (() => { const B = ROOM.walls.find((w) => w.id === 'S-west').points[0], C = ROOM.walls.find((w) => w.id === 'X-3655').points[0]; return Math.abs(Math.hypot(C[0] - B[0], C[1] - B[1]) - 276.1) < 0.2; })());

// ---------------------------------------------------------------- 2. the real ceiling grid, heights, sockets
const cg = await E(() => {
  const s = __sim, G = s.grid, segs = G.ceilingSegments(), ys = new Set(G.ceil.children.map((m) => +(m.position.y * 100).toFixed(1)));
  const z = s.room.data.zones.find((z) => z.ceilingCm);
  return { n: segs.length, ys: [...ys], prof: G.cfg.profileCm, H: G.cfg.heightCm, foyer: z && { c: z.ceilingCm, g: z.gridCm }, low: s.room.lowCeilings.length,
    socks: s.room.features.filter((f) => f.type === 'socket').map((f) => ({ id: f.id, wall: f.wall, s: f.s, h: f.h, w: f.w, hgt: f.hgt })) };
});
ok('ceiling grid: the 2 measured fields (profile 2.8 cm) hung at 273 (top of the profile)', cg.prof === 2.8 && cg.H === 273 && cg.ys.length === 1 && Math.abs(cg.ys[0] - (273 - 1.4)) < 0.05 && cg.n === 19, JSON.stringify({ n: cg.n, ys: cg.ys }));
const xL = ROOM.ceilingGrid.zones.inner.xs, xR = ROOM.ceilingGrid.zones.outer.xs, yL = ROOM.ceilingGrid.zones.inner.ys, yR = ROOM.ceilingGrid.zones.outer.ys;
const cells = (a) => a.slice(1).map((v, i) => +(v - a[i] - 2.8).toFixed(1));
ok('cell sizes = the blue numbers (left 204.2/204.6/205.9 x 195.6/216.6/215.8, right 247.3/243.9/248.8 x 196.8/214.7/215.1)', JSON.stringify(cells(xL)) === '[204.2,204.6,205.9]' && JSON.stringify(cells(yL)) === '[195.6,216.6,215.8]' && JSON.stringify(cells(xR)) === '[247.3,243.9,248.8]' && JSON.stringify(cells(yR)) === '[196.8,214.7,215.1]', `${cells(xL)} x ${cells(yL)} | ${cells(xR)} x ${cells(yR)}`);
ok('fields 1 m from the walls (left / top / right) and 2.634 m apart (drawn 2.637)', Math.abs(xL[0] - 1.4 - 100) < 0.01 && Math.abs(yL[0] - 1.4 - 100) < 0.01 && Math.abs(ROOM.walls.find((w) => w.id === 'E').points[0][0] - (xR[3] + 1.4) - 100) < 0.1 && Math.abs(xR[0] - xL[3] - 2.8 - 263.4) < 0.2);
ok('entrance: ceiling 234 / grid 224 kept as geometry (excluded)', cg.foyer?.c === 234 && cg.foyer?.g === 224 && cg.low > 0);
ok('11 socket plates (top 4, right 3, left 2, bottom-left 2), 22 x 17 cm, bottom 28 cm above the floor', cg.socks.length === 11 && cg.socks.every((k) => k.w === 22 && k.hgt === 17 && Math.abs(k.h - k.hgt / 2 - 28) < 1e-6), cg.socks.map((k) => `${k.id} ${k.wall} ${k.s}`).join(', '));
const sk = Object.fromEntries(cg.socks.map((k) => [k.id, k]));
ok('socket gaps edge-to-edge from the corner: right wall 0.95 / 2.55 / 2.61 (centres 106 / 383 / 666), bottom-left 0.43 / 4.66 (centres 582.4 / 94.4 from its start)',
  [['S05', 106], ['S06', 383], ['S07', 666]].every(([id, s]) => Math.abs(sk[id].s - s) < 0.2) && Math.abs(sk.S10.s - 582.4) < 0.2 && Math.abs(sk.S11.s - 94.4) < 0.2);
const pier = await E(() => __sim.room.features.find((f) => f.type === 'pier'));
// top wall: corner 0.05 S 4.17 S 1.30 [pier 0.10] 1.17 S 6.63 S 1.63 corner, the 7.5 cm over spread proportionally over the 6 gaps
const TG = [5, 417, 130, 117, 663, 163], TL = 597.6 + 987.9, kk = (TL - 4 * 22 - 10) / TG.reduce((a, b) => a + b), tg = TG.map((x) => x * kk);
const tc1 = tg[0] + 11, tc2 = tc1 + 22 + tg[1], tp = tc2 + 11 + tg[2] + 5, tc3 = tp + 5 + tg[3] + 11, tc4 = tc3 + 22 + tg[4];
ok('top wall: 4 sockets + the 0.10 pier, gaps edge to edge, the 7.5 cm over spread over the 6 gaps (×' + kk.toFixed(5) + '); the pier lands on the 5.196 inner line (≤ 1 cm)',
  sk.S01.wall === 'N-west' && Math.abs(sk.S01.s - tc1) < 0.1 && Math.abs(sk.S02.s - tc2) < 0.1 && sk.S03.wall === 'N-east' && Math.abs(sk.S03.s - (tc3 - 597.6)) < 0.1 && Math.abs(sk.S04.s - (tc4 - 597.6)) < 0.1 && pier && pier.w === 10 && Math.abs(pier.s + (pier.wall === 'N-east' ? 597.6 : 0) - tp) < 0.1 && Math.abs(tp - 597.6) < 1 && Math.abs(TL - tc4 - 11 - tg[5]) < 1e-6,
  `S01 ${sk.S01.s} S02 ${sk.S02.s} S03 ${sk.S03.s} S04 ${sk.S04.s} pier ${pier?.wall} ${pier?.s} (inner line at 597.6 from the corner)`);

// ---------------------------------------------------------------- 3. the grid (V5 principle on the real ceiling grid)
const gr = await E(() => {
  const V = __sim.v4, R = __sim.room;
  const hs = [...new Set(V.lines.filter((l) => l.surf === 'wall' && l.kind === 'h').map((l) => l.a.h))].sort((a, b) => a - b);
  const ts = [...new Set(V.lines.filter((l) => l.surf === 'wall' && l.kind === 't').map((l) => +l.a.h.toFixed(2)))].sort((a, b) => a - b);
  // every thick vertical: its plan point must lie on a real ceiling-grid line (x or y of a field)
  const G = R.data.ceilingGrid.zones, X = [...G.inner.xs, ...G.outer.xs], Y = [...G.inner.ys, ...G.outer.ys];
  const vs = V.lines.filter((l) => l.surf === 'wall' && l.kind === 'v').map((l) => { const p = R.pointAt(R.wall(l.wall), l.a.s); return Math.min(...X.map((x) => Math.abs(p.x - x)), ...Y.map((y) => Math.abs(p.y - y))); });
  const thick = V.lines.filter((l) => V.isThick(l)).map((l) => l.kind);
  const vert = V.lines.filter((l) => l.surf === 'wall' && (l.kind === 'v' || l.kind === 's'));
  const bottomRun = V.lines.filter((l) => l.surf === 'wall' && l.kind === 'h' && l.a.h === 48.5);
  return { hs, ts, vs: vs.length, vErr: Math.max(...vs), thickKinds: [...new Set(thick)].sort(), cv: V.lines.filter((l) => l.kind === 'cv').length,
    cut: vert.filter((l) => Math.min(l.a.h, l.b.h) === 48.5).length, floorV: vert.filter((l) => Math.min(l.a.h, l.b.h) === 0).length,
    walls: new Set(V.lines.filter((l) => l.surf === 'wall').map((l) => l.wall)).size, hWalls: new Set(bottomRun.map((l) => l.wall)).size };
});
ok('bottom thick run just above the sockets (centre 48.5, lower edge 47.0 = 2 cm above the plate tops at 45) on every wall, top run 40 below the ceiling (246); 2 thin rows between, equal (114.33 / 180.17)', JSON.stringify(gr.hs) === '[48.5,246]' && JSON.stringify(gr.ts) === '[114.33,180.17]' && gr.hWalls === gr.walls && 48.5 - 1.5 - 45 === 2, JSON.stringify(gr));
ok('verticals that would cross a socket start at the bottom run (7: thick on N-east / E / W-north, thin on N-east / E / W-south); the rest reach the floor', gr.cut === 7 && gr.floorV > 40, `${gr.cut} cut, ${gr.floorV} to the floor`);
ok('19 thick verticals, each the continuation of a REAL ceiling-grid line (<= 0.1 cm) + 19 thick ceiling links', gr.vs === 19 && gr.vErr <= 0.1 && gr.cv === 19 && JSON.stringify(gr.thickKinds) === '["cv","h","v"]', `max off ${gr.vErr.toFixed(3)} cm`);

// ---------------------------------------------------------------- 4. sockets vs Pinroses / channels, free check
const so = await E(() => { const s = __sim; return { rep: s.app.socketReport(), free: s.v4.checkFree(), panel: document.body.innerText.includes('Sockets 11 plates'), space: document.body.innerText.includes('in the space (3D): thin') }; });
ok('no Pinrose on a socket (all nudged off by the generator, <= 10 cm)', so.rep.units.length === 0, JSON.stringify(so.rep.units));
ok('NO channel over a socket plate (0 crossings: the bottom run is above them, verticals there start at the run)', so.rep.channels.length === 0 && so.panel, so.rep.channels.map((c) => c.line + '/' + c.socket).join(' '));
ok('every Pinrose at one of the 36 (type x direction) states', so.free.n === 60 && so.free.bad.length === 0 && so.free.maxErrDeg <= 0.01);
ok('metres panel has the "in the space" line', so.space);

// ---------------------------------------------------------------- screenshots of the space
await E(() => { const s = __sim; s.setMode('plan'); });
await shot('01-plan-ceiling-grid.png');
await E(() => __look([5.2, 9.5, 15.5], [9.6, 0.6, 4.6]));
await shot('02-whole-room.png');
await E(() => __sim.viewWall('N-east'));
await shot('03-wall-N-east-front-sockets.png');
await E(() => __sim.viewWall('E'));
await shot('04-wall-E-front-sockets.png');
await E(() => { const s = __sim; s.viewWall('N-west'); s.elev.zoom = 3.2; const k = s.room.features.find((f) => f.id === 'S02'), w = s.room.wall(k.wall), p = s.room.pointAt(w, k.s); const dx = p.x * 0.01 - s.elevCtl.target.x, dz = p.y * 0.01 - s.elevCtl.target.z, dy = 0.6 - s.elevCtl.target.y; s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elevCtl.target.z += dz; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.position.z += dz; s.elev.updateProjectionMatrix(); s.elevCtl.update(); });
await shot('05-socket-closeup-N-west.png');

// ---------------------------------------------------------------- 5. the 3D channel tool (real mouse / keys)
await E(() => __look([13.6, 2.7, 9.2], [16.6, 1.0, 2.2]));
await page.waitForTimeout(300);
await E(() => __sim.app.setSpaceTool('draw'));
// start on the right wall's grid node: thick vertical at y = 301 x the 246 run
const startW = await E(() => { const s = __sim, V = s.v4, l = V.lines.find((l) => l.wall === 'E' && l.kind === 'v' && Math.abs(l.a.s - 301) < 1); const W = V.world('E', 'wall', l.a.s, 246, 0.9); return { scr: __scr(W), p: s.fromW(W) }; });
await page.mouse.move(startW.scr[0], startW.scr[1]); await page.mouse.click(startW.scr[0], startW.scr[1]);
const t1 = await E(() => __sim.app.spaceStart);
ok('3D tool: the first click snaps onto the wall grid node (right wall, thick vertical x 246 run)', t1 && Math.abs(t1[1] - 301) < 0.2 && Math.abs(t1[2] - 246) < 0.2, JSON.stringify(t1));
// X lock: move the mouse along -x, click
await page.keyboard.press('KeyX');
const tgt = await E((p) => __scr(__sim.toW([p[0] - 120, p[1], p[2]])), t1);
await page.mouse.move(tgt[0], tgt[1]); await page.mouse.click(tgt[0], tgt[1]);
const t2 = await E(() => { const s = __sim, p = s.space.path(s.app.spaceCur); return p && p.nodes; });
ok('X lock: the 2nd node moves only in x, snapped to the 5 cm step', t2 && t2.length === 2 && t2[1][1] === t2[0][1] && t2[1][2] === t2[0][2] && Math.abs(t2[1][0] % 5) < 1e-6 && t2[0][0] - t2[1][0] > 60, JSON.stringify(t2));
await page.keyboard.press('KeyX'); // unlock
// typed node: 0 0 -100 (down 1 m), then polar 120 cm at turn 180 going down 45 deg, then straight down to the floor
await E(() => { __sim.app.spaceAddTyped('rel', [0, 0, -100]); __sim.app.spaceAddTyped('polar', [120, 180, -45]); __sim.app.spaceDropToFloor(); });
await shot('06-3d-tool-drawing.png');
await page.keyboard.press('Enter');
const t3 = await E(() => { const s = __sim, p = s.space.paths.at(-1); return { nodes: p.nodes, len: s.space.lengths(), cur: s.app.spaceCur, panel: document.body.innerText.match(/in the space \(3D\): thick\s+([\d.]+)/)?.[1] }; });
const n3 = t3.nodes;
ok('typed nodes: Δz −100, then 120 cm at 180° down 45°, then straight down to the floor; Enter finishes', n3.length === 5 && Math.abs(n3[2][2] - (n3[1][2] - 100)) < 0.2 && Math.abs(Math.hypot(n3[3][0] - n3[2][0], n3[3][2] - n3[2][2]) - 120) < 0.3 && n3[4][2] === 0 && n3[4][0] === n3[3][0] && !t3.cur, JSON.stringify(n3));
ok('its length is counted in the metres panel ("in the space")', Math.abs(+t3.panel - t3.len.thick) < 0.01 && t3.len.thick > 3, `${t3.panel} m thick`);
await E(() => __sim.app.setSpaceTool(null));
// select a node by clicking it, drag it with the Z lock
const pid = await E(() => __sim.space.paths.at(-1).id);
const nscr = await E((id) => __scr(__sim.toW(__sim.space.path(id).nodes[1])), pid);
await page.mouse.click(nscr[0], nscr[1]);
const sel = await E(() => __sim.space.selected);
ok('click a 3D channel node selects it', sel && sel.path === pid && sel.node === 1, JSON.stringify(sel));
await page.keyboard.press('KeyZ');
const before = await E((id) => [...__sim.space.path(id).nodes[1]], pid);
await page.mouse.move(nscr[0], nscr[1]); await page.mouse.down();
for (let k = 1; k <= 8; k++) await page.mouse.move(nscr[0] + k, nscr[1] - k * 6);
await page.mouse.up();
await page.keyboard.press('KeyZ');
const after = await E((id) => [...__sim.space.path(id).nodes[1]], pid);
ok('drag a node with the Z lock: only its height changes (snapped to 5 cm)', after[0] === before[0] && after[1] === before[1] && after[2] > before[2] && Math.abs(after[2] % 5) < 1e-6, `${before} -> ${after}`);
await page.keyboard.press('Control+KeyZ');
const undone = await E((id) => [...__sim.space.path(id).nodes[1]], pid);
ok('Ctrl+Z undoes the node move', JSON.stringify(undone) === JSON.stringify(before));
// split / copy / mirror / delete
const ed = await E((id) => {
  const s = __sim, S = s.space, r = {};
  S.selected = { path: id, seg: 0 }; s.app.spaceEdit('split'); r.split = S.path(id).nodes.length;
  const n0 = S.paths.length; S.selected = { path: id }; s.app.spaceEdit('duplicate', { off: [0, 60, 0] }); r.dup = S.paths.length - n0;
  const c = S.paths.at(-1); r.dupOff = c.nodes[0][1] - S.path(id).nodes[0][1];
  S.selected = { path: c.id }; s.app.spaceEdit('mirror', { axis: 'y' }); r.mir = S.paths.length - n0;
  const m = S.paths.at(-1); r.mirSum = +(m.nodes[0][1] + c.nodes[0][1]).toFixed(1); r.cy = 2 * ((Math.min(...c.nodes.map((n) => n[1])) + Math.max(...c.nodes.map((n) => n[1]))) / 2);
  S.selected = { path: m.id }; s.app.spaceEdit('kind'); r.kind = S.path(m.id).kind;
  S.selected = { path: m.id }; s.app.spaceEdit('roll', 45); r.roll = S.path(m.id).roll;
  S.selected = { path: m.id, seg: 1 }; const before = S.paths.length; s.app.spaceEdit('delete'); r.delSeg = S.paths.length - before;
  return r;
}, pid);
ok('split a segment (+1 node), copy the structure (+60 y), mirror it (y), thick <-> thin, profile turned 45°, delete a middle segment (path splits in 2)', ed.split === 6 && ed.dup === 1 && ed.dupOff === 60 && ed.mir === 2 && Math.abs(ed.mirSum - ed.cy) < 0.2 && ed.kind === 'thin' && ed.roll === 45 && ed.delSeg === 1, JSON.stringify(ed));
// move: a test structure (an L standing in the room), click its segment, drag it with the X lock (real mouse); Shift-drag = whole structure
const mvId = await E(() => { const s = __sim, p = s.space.addPath([[1500, 600, 200], [1500, 600, 0]], 'thick'); s.space.addPath([[1500, 600, 200], [1400, 600, 200]], 'thin'); s.app.autosave(); return p.id; });
await E(() => __look([13.6, 2.4, 9.6], [15.0, 1.0, 6.0]));
await page.waitForTimeout(300);
const segMid = await E((id) => { const p = __sim.space.path(id); return __scr(__sim.toW([1500, 600, 100])); }, mvId);
await page.mouse.click(segMid[0], segMid[1]);
const selSeg = await E(() => __sim.space.selected);
await page.keyboard.press('KeyX');
const gz = await E(() => ({ vis: __sim.space.gizmo.visible, ax: __sim.app.spaceAxis }));
const tgtX = await E(() => __scr(__sim.toW([1440, 600, 100])));
await page.mouse.move(segMid[0], segMid[1]); await page.mouse.down();
for (let k = 1; k <= 10; k++) await page.mouse.move(segMid[0] + (tgtX[0] - segMid[0]) * k / 10, segMid[1] + (tgtX[1] - segMid[1]) * k / 10);
await page.mouse.up();
await page.keyboard.press('KeyX');
const mv1 = await E((id) => __sim.space.path(id).nodes, mvId);
ok('click a 3D segment selects it; X shows the axis gizmo; drag it with the X lock: both its nodes move only in x (5 cm steps)', selSeg?.path === mvId && selSeg.seg === 0 && gz.vis && gz.ax === 'x' && mv1[0][0] === mv1[1][0] && mv1[0][0] < 1500 && mv1[0][0] % 5 === 0 && mv1[0][1] === 600 && mv1[0][2] === 200 && mv1[1][2] === 0, JSON.stringify(mv1));
await page.keyboard.press('Control+KeyZ');
const mvU = await E((id) => __sim.space.path(id).nodes, mvId);
ok('Ctrl+Z puts the segment back', JSON.stringify(mvU) === '[[1500,600,200],[1500,600,0]]', JSON.stringify(mvU));
// Shift-drag with the Z lock: the whole structure (both channels) goes up
await E((id) => { __sim.space.selected = { path: id, seg: 0 }; __sim.space.setShowNodes(true); }, mvId);
await page.keyboard.press('KeyZ');
const tgtZ = await E(() => __scr(__sim.toW([1500, 600, 140])));
await page.keyboard.down('Shift');
await page.mouse.move(segMid[0], segMid[1]); await page.mouse.down();
for (let k = 1; k <= 10; k++) await page.mouse.move(segMid[0] + (tgtZ[0] - segMid[0]) * k / 10, segMid[1] + (tgtZ[1] - segMid[1]) * k / 10);
await page.mouse.up();
await page.keyboard.up('Shift');
await page.keyboard.press('KeyZ');
const mv2 = await E((id) => { const S = __sim.space, ids = S.structureOf(id); return ids.map((i) => S.path(i).nodes); }, mvId);
const dz = mv2[0][0][2] - 200;
await E((id) => { __sim.space.selected = { path: id }; __sim.space.setShowNodes(true); __sim.space.setGizmo(__sim.space.path(id).nodes[0], null); document.querySelectorAll('details.sec').forEach((d) => { d.open = /3D channels/.test(d.querySelector('summary').textContent); }); [...document.querySelectorAll('details.sec')].find((d) => /3D channels/.test(d.querySelector('summary').textContent))?.scrollIntoView(); }, mvId);
await shot('11-3d-move-structure-panel.png');
await E(() => { __sim.space.setGizmo(null); document.querySelectorAll('details.sec').forEach((d) => { d.open = true; }); });
ok('Shift-drag with the Z lock moves the whole connected structure up (both channels, same Δz)', mv2.length === 2 && dz > 0 && mv2.every((ns) => ns.every((n) => n[0] <= 1500 && n[1] === 600)) && mv2[0][1][2] === dz && mv2[1][1][2] === 200 + dz, JSON.stringify(mv2));
// typed: move the structure by Δ, copy it by Δ, mirror about a typed plane
const ty = await E((id) => {
  const s = __sim, S = s.space, r = {};
  const ids0 = S.structureOf(id), n0 = S.paths.length, before = new Set(S.paths.map((p) => p.id));
  S.selected = { path: id }; s.app.spaceEdit('move', { off: [0, 0, -1000], scope: 'structure' });
  r.floor = Math.min(...S.structureOf(id).flatMap((i) => S.path(i).nodes.map((n) => n[2])));
  S.selected = { path: id }; s.app.spaceEdit('move', { off: [10, -20, 0], scope: 'structure' });
  r.moved = S.path(id).nodes[0];
  S.selected = { path: id }; s.app.spaceEdit('duplicate', { off: [-200, 0, 30] });
  r.copies = S.paths.length - n0; r.copy0 = S.path(S.selected.path).nodes[0];
  S.selected = { path: id }; s.app.spaceEdit('mirror', { axis: 'x', c: 1600 });
  r.mir0 = S.path(S.selected.path).nodes[0];
  r.total = S.paths.length - n0;
  // clean up: remove everything this test made
  for (const p of [...S.paths]) if (!before.has(p.id) || ids0.includes(p.id)) S.deletePath(p.id);
  s.app.autosave();
  return r;
}, mvId);
ok('typed: move structure by Δ (can\'t go below the floor), copy structure by a typed Δ (2 channels), mirror about a typed plane x = 1600', ty.floor === 0 && ty.moved[0] === ty.copy0[0] + 200 && ty.moved[1] === 580 && ty.copies === 2 && ty.copy0[2] === ty.moved[2] + 30 && ty.mir0[0] === 3200 - ty.moved[0] && ty.total === 4, JSON.stringify(ty));

// ---------------------------------------------------------------- 6. a Pinrose on a 3D channel
await E(() => __sim.app.setSpaceTool('unit'));
const segScr = await E((id) => { const p = __sim.space.path(id); return __scr(__sim.toW(p.nodes[0].map((v, k) => (v + p.nodes[1][k]) / 2))); }, pid);
await page.mouse.click(segScr[0], segScr[1]);
const pu = await E(() => { const s = __sim, u = s.units.units.at(-1); return { n: s.units.units.length, wall: u.wall, on3d: u.on3d, chk: s.space.checkUnits(s.units.units), cover: s.units.v15On }; });
ok('+ Pinrose on a 3D channel: it sits on the segment (channel point on it, <= 0.5 mm), type from the brush', pu.wall === 'AIR' && pu.on3d?.path === pid && pu.chk.n === 1 && pu.chk.bad.length === 0 && pu.n === 61, JSON.stringify(pu.chk.units));
await E(() => __sim.app.setSpaceTool(null));
await page.keyboard.press('KeyR'); await page.keyboard.press('KeyR'); await page.keyboard.press('KeyF'); await page.keyboard.press('KeyG');
const pu2 = await E(() => { const s = __sim, u = s.units.units.at(-1); return { o: u.on3d, chk: s.space.checkUnits(s.units.units) }; });
ok('R / R / F / G: next angles (the 9 types x 2 sides), other side, turned 45° about the channel - still on it', pu2.chk.bad.length === 0 && pu2.o.face === 45 && pu2.o.tau !== pu.on3d.tau, JSON.stringify(pu2.o));
await E(() => __look([14.8, 2.0, 6.0], [16.9, 1.3, 3.2]));
await shot('07-pinrose-on-3d-channel.png');
// drag it along the channel
const dsc = await E(() => __scr(new __sim.THREE.Vector3(...__sim.units.units.at(-1).air.o)));
const seg2 = await E((id) => { const p = __sim.space.path(id); return __scr(__sim.toW(p.nodes[0].map((v, k) => v * 0.8 + p.nodes[1][k] * 0.2))); }, pid);
await E(() => __sim.select([__sim.units.units.length - 1]));
await page.mouse.move(dsc[0], dsc[1]); await page.mouse.down();
for (let k = 1; k <= 10; k++) await page.mouse.move(dsc[0] + (seg2[0] - dsc[0]) * k / 10, dsc[1] + (seg2[1] - dsc[1]) * k / 10);
await page.mouse.up();
const pu3 = await E(() => { const s = __sim, u = s.units.units.at(-1); return { o: u.on3d, chk: s.space.checkUnits(s.units.units) }; });
ok('drag the Pinrose: it slides along the 3D channel and stays on it', pu3.o.path === pid && pu3.chk.bad.length === 0 && Math.abs(pu3.o.t - pu2.o.t) > 0.05, `t ${pu2.o.t.toFixed(2)} -> ${pu3.o.t.toFixed(2)}`);
// back to 60: remove it
await E(() => { const s = __sim; s.select([s.units.units.length - 1]); s.app.v4RemoveUnits(); });

// ---------------------------------------------------------------- 7. kept: reload, export / import
await page.waitForTimeout(700);
const keep = await E(() => ({ paths: __sim.space.paths.length, n: __sim.units.units.length }));
await page.reload(); await boot(); await helpers();
const kept = await E(() => ({ ver: __sim.app.versionName, paths: __sim.space.paths.length, n: __sim.units.units.length, room: __sim.room.id }));
ok('3D channels are kept with the version (reload opens Version 7 with them)', kept.ver === V7 && kept.paths === keep.paths && kept.n === 60 && kept.room === 'v7', JSON.stringify(kept));
const ex = await E(() => {
  const s = __sim; s.app.v4Export(); // download (ignored)
  const u = s.units.units.find((x) => x.wall === 'E'); s.space.placeUnit(u, s.space.paths[0].id, 0, 0.5, 90, 12, 0); s.units.refresh();
  const d = s.v4.exportData(s.units.units); d.space = { paths: s.space.toJSON().paths }; d.air_units = s.units.units.filter((x) => x.wall === 'AIR').map((x) => ({ id: x.id, ...x.on3d }));
  const txt = JSON.stringify(d);
  s.space.fromJSON({ paths: [] });
  s.app.v4Import(txt);
  return { version: d.version, room: d.room, lines: s.v4.lines.length, paths: s.space.paths.length, n: s.units.units.length, air: s.units.units.filter((x) => x.wall === 'AIR').length, chk: s.space.checkUnits(s.units.units).bad };
});
ok('export / import (version 7 file): channels, 3D channels and the Pinroses on them come back', ex.version === 7 && ex.room === 'v7' && ex.lines === DATA.lines.length && ex.paths === kept.paths && ex.n === 60 && ex.air === 1 && ex.chk.length === 0, JSON.stringify(ex));

// ---------------------------------------------------------------- 8. the demo version
await E(() => __sim.openVersion7Demo(false));
await page.waitForTimeout(500);
const dm = await E(() => { const s = __sim; return { thinZ: s.space.paths.filter((p) => p.kind === 'thin').map((p) => p.nodes.at(-1)[2]), ver: s.app.versionName, paths: s.space.paths.length, kinds: s.space.paths.map((p) => p.kind), n: s.units.units.length, air: s.units.units.filter((u) => u.wall === 'AIR').length, floor: s.units.units.filter((u) => u.wall === 'FLOOR').length, chk: s.space.checkUnits(s.units.units), len: s.space.lengths(), z: s.space.paths.filter((p) => p.kind === 'thick').map((p) => [p.nodes[0][2], p.nodes.at(-1)[2], p.nodes[0][0]]) }; });
ok('"Version 7 + 3D demo": channels leave the right wall at the 246 run, stand, and collapse to the floor; thin bars at the wall rows (246 / 180.2 / 114.3), the brace lands on the bottom run 48.5 (above the sockets)', dm.ver === V7D && JSON.stringify(dm.thinZ) === '[246,180.2,114.3,48.5]' && dm.paths === 7 && dm.z.length === 3 && dm.z.every(([a, b, x]) => a === 246 && b === 0 && x > 1838), JSON.stringify(dm.z));
ok('demo: still exactly 60 Pinroses (3 of them on the 3D channels, 6 on the floor), all on their channel', dm.n === 60 && dm.air === 3 && dm.floor === 6 && dm.chk.bad.length === 0, `thin ${dm.len.thin.toFixed(2)} m, thick ${dm.len.thick.toFixed(2)} m`);
await E(() => __look([11.6, 2.3, 7.4], [16.9, 1.0, 2.4]));
await shot('08-3d-demo-right-corner.png');
await E(() => { const s = __sim; s.select([s.units.units.findIndex((u) => u.wall === 'AIR')]); s.space.selected = { path: 'P01', node: 2 }; s.space.setShowNodes(true); s.app.v4.set({}); });
await E(() => { document.querySelectorAll('details.sec').forEach((d) => { d.open = /3D channels|Version 7/.test(d.querySelector('summary').textContent); }); });
await E(() => { [...document.querySelectorAll('details.sec')].find((d) => /3D channels/.test(d.querySelector('summary').textContent))?.scrollIntoView(); });
await shot('09-panel-3d-channels.png');
await E(() => { [...document.querySelectorAll('details.sec')].find((d) => /Version 7/.test(d.querySelector('summary').textContent))?.scrollIntoView(); });
await shot('10-panel-version7.png');

// ---------------------------------------------------------------- 9. the older versions stay on the old room
const v6 = await E((n) => { const s = __sim; s.openVersion(n, JSON.parse(localStorage.getItem('pinrose.versions'))[n].json); return { room: s.room.id, H: s.room.wallHeight, lines: s.v4.lines.length, n: s.units.units.length, paths: s.space.paths.length, NE: s.room.wall('N-east').length }; }, V6);
ok('Version 6 still opens on the old room (350, 587 lines, no 3D channels)', v6.room === 'v1' && v6.H === 350 && v6.lines === 587 && v6.n === 60 && v6.paths === 0 && v6.NE === 994, JSON.stringify(v6));
const back = await E(() => { __sim.openVersion7(false); const s = __sim; return { room: s.room.id, H: s.room.wallHeight, lines: s.v4.lines.length, ver: s.app.versionName }; });
ok('and back to Version 7 (measured room)', back.room === 'v7' && back.H === 286 && back.lines === DATA.lines.length && back.ver === V7, JSON.stringify(back));

// ---------------------------------------------------------------- 10. a Version 7 saved by the earlier build (bottom run 40) is kept as "(old ...)"
await E((n) => { const o = JSON.parse(localStorage.getItem('pinrose.versions')); const L = JSON.parse(o[n].json); L.v4.rows.wall[0] = 40; o[n].json = JSON.stringify(L); localStorage.setItem('pinrose.versions', JSON.stringify(o)); }, V7);
await page.reload(); await boot();
const mig = await E(() => ({ names: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions'))), ver: __sim.app.versionName, rB: __sim.v4.state.rows?.wall?.[0] }));
ok('an old saved Version 7 (bottom run 40) is kept as "Version 7 … (old: bottom run 40)" and Version 7 opens fresh on the new grid', mig.names.includes(`${V7} (old: bottom run 40)`) && mig.names.includes(V7) && mig.ver === V7 && mig.rB === 48.5, JSON.stringify(mig));

ok('no page errors', logs.length === 0, logs.slice(0, 5).join(' | '));
console.log(fails ? `${fails} FAILED` : 'ALL PASS');
await browser.close();
process.exit(fails ? 1 : 0);
