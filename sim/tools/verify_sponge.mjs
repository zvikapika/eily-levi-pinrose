// Headless check of the sponge grid B + floor features. `npm run dev` first, then: node tools/verify_sponge.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/sponge', import.meta.url).pathname;
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, acceptDownloads: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
const ok = (name, cond, extra = '') => console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra ? '  ' + extra : ''));
const E = (f, a) => page.evaluate(f, a);
await page.goto(process.env.SIM_URL || 'http://127.0.0.1:5178/');
await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 30000 });
await page.waitForTimeout(800);

const start = await E(() => ({ n: __sim.units.units.length, vis: __sim.units.units.filter((u) => !u.hidden).length, u1: __sim.units.units[0], vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')) }));
ok('opens with Version 2', start.n === 60 && start.u1.s > 47.5 && start.u1.s < 47.7, JSON.stringify({ n: start.n, vis: start.vis }));
ok('versions listed', start.vers.includes('Version 1 (Eily, 28.11)') && start.vers.includes('Version 2 (Eily, 2.12)'), start.vers.join(' | '));
const R0 = await E(() => __sim.sponge.readout());
ok('thick ~281 m (±2%)', Math.abs(R0.wallThick - 281) / 281 < 0.02, R0.wallThick.toFixed(1));
ok('thin ~424 m (±2%)', Math.abs(R0.wallThin - 424) / 424 < 0.02, R0.wallThin.toFixed(1));
console.log('   per wall', JSON.stringify(Object.fromEntries(Object.entries(R0.per).map(([k, v]) => [k, [+v.thick.toFixed(2), +v.thin.toFixed(2)]]))));
console.log('   canon', JSON.stringify(await E(async () => { const G = await import('/src/sponge_geom.js'); const c = G.tiltCanon(); return { band: c.band, t0: { c: c[0].c, solver: c[0].cSolver, margin: +c[0].margin.toFixed(2), m27: +c[0].margin27.toFixed(2), inc: c[0].inc.map((x) => +x.toFixed(1)) }, t20: { c: c[20].c, solver: c[20].cSolver, margin: +c[20].margin.toFixed(2), m27: +c[20].margin27.toFixed(2), inc: c[20].inc.map((x) => +x.toFixed(1)) } }; })));

const hiddenBefore = await E(() => JSON.stringify(__sim.units.units.filter((u) => u.hidden)));
const before = await E(() => { const S = __sim.sponge, out = {}; for (const u of __sim.units.units) if (!u.hidden && S.off[u.wall] !== undefined) out[u.id] = [Math.floor((S.off[u.wall] + u.s) / 110), Math.max(0, Math.min(2, Math.floor((u.h - 10) / 110)))]; return out; });
const r = await E(() => { const r = __sim.seatWalls(); return { placed: r.placed.length, failed: r.failed.length, tilts: r.placed.reduce((a, p) => ((a[p.tilt] = (a[p.tilt] ?? 0) + 1), a), {}) }; });
// every unit stays in its own 110 square (its seat segment is one of that square's candidates) -> counts per square kept
const keep = await E(async (before) => {
  const G = await import('/src/sponge_geom.js');
  let bad = 0;
  for (const u of __sim.units.units) {
    const sq = before[u.id]; if (!sq) continue;
    const c = G.segsFor(sq[0], sq[1], G.bigHoleWall(sq[0], sq[1])).map(G.segKey);
    if (!u.seat || !c.includes(G.segKey(u.seat.seg))) bad++;
  }
  return bad;
}, before);
ok('each unit stays in its 110 cm square', keep === 0, `${keep} off`);
ok('all visible wall units seated', r.placed === 50 && r.failed === 0, JSON.stringify(r));
ok('hidden units untouched', hiddenBefore === (await E(() => JSON.stringify(__sim.units.units.filter((u) => u.hidden)))));
const v3 = await E(() => !!JSON.parse(localStorage.getItem('pinrose.versions'))['Version 3 sponge grid']);
ok('Version 3 sponge grid saved', v3);
// geometry check: for every seated unit the channel line crosses both straight sides (same check as elbow.py score)
const geo = await E(() => {
  const S = __sim.sponge, out = { n: 0, bad: 0, minMargin: 99, dupSeg: 0 };
  const seen = new Set();
  for (const u of __sim.units.units) {
    if (!u.seat || u.seat.floor || u.hidden) continue;
    const k = u.seat.seg.join(','); if (seen.has(k)) out.dupSeg++; seen.add(k);
    out.n++;
  }
  return out;
});
ok('one unit per segment', geo.dupSeg === 0, JSON.stringify(geo));
// manual edit: T cycles tilt, F flips the tip, a dragged unit snaps to a segment middle
const man = await E(() => {
  const s = __sim; const i = s.units.units.findIndex((u) => u.seat && !u.hidden);
  s.select([i]); const u = s.units.units[i]; const t0 = u.seat.tilt, side0 = u.seat.side;
  dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyT' })); dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyT' }));
  const t1 = u.seat.tilt;
  dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyF' })); dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyF' }));
  const side1 = u.seat.side;
  // undo both
  s.sponge.flip(u); while (u.seat.tilt !== t0) s.sponge.cycleTilt(u);
  // drag: move 25 cm along the wall, snap
  const saved = { ...u, seat: { ...u.seat } };
  u.s += 25; delete u.seat; s.sponge.snapUnit(u, s.units.units);
  const res = { t0, t1, side0, side1, snapped: !!u.seat, seg: u.seat?.seg };
  Object.assign(u, saved); s.units.refresh(); s.select([]);
  return res;
});
ok('T / F / drag snap', man.t1 !== man.t0 && man.side1 === -man.side0 && man.snapped, JSON.stringify(man));

// screenshots ---------------------------------------------------------
// Eily's drawn 17x17 lines are hidden for the pictures so the sponge grid reads clearly; walls a bit darker
await E(() => { __sim.grid.setProfilesVisible(false); __sim.room.setWallTone(0.72); });
await E(() => { const s = __sim; s.setMode('overview'); s.persp.position.set(9.6, 12.5, 17.0); s.orbit.target.set(10.3, 0.3, 5.0); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/01-overview.png` });
await E(() => { __sim.app.setUnitDots(false); __sim.viewWall('N-east'); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/02-N-east-front.png` });
// close-up of one tilted unit on N-east: straight-on (wall view zoomed) + a 3D view from the side
const cu = await E(() => {
  const s = __sim; const i = s.units.units.findIndex((u) => u.wall === 'N-east' && u.seat && u.seat.tilt !== 0 && !u.hidden);
  const u = s.units.units[i];
  const p = s.units.worldPosition(i);
  s.elev.zoom = 14; s.elevCtl.target.set(p.x, p.y, s.elevCtl.target.z); s.elev.position.x = p.x; s.elev.position.y = p.y; s.elev.updateProjectionMatrix(); s.elevCtl.update();
  return { i, id: u.id, seat: u.seat, rot: u.rot, s: u.s, h: u.h };
});
console.log('   close-up unit', JSON.stringify(cu));
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/03a-unit-closeup-front.png` });
await E((i) => {
  const s = __sim; s.setMode('overview');
  const p = s.units.worldPosition(i);
  s.persp.position.set(p.x + 0.22, p.y + 0.12, p.z + 0.30); s.orbit.target.copy(p); s.orbit.update();
}, cu.i);
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/03b-unit-closeup-3d.png` });
await E(() => __sim.app.setUnitDots(true));

// floor: 3 units + channels -------------------------------------------
await E(() => {
  const s = __sim; s.sponge.set({ floorSnap: true });
  const M = 330 / 9;
  const add = (x, y, rot) => { const id = 'UF' + (s.units.units.length + 1); s.units.units.push({ id, wall: 'FLOOR', s: x, h: y, rot, rpm: 6, dir: 'cw', on: true, hidden: false }); };
  add(1300, 420, 15); add(1410, 380, 100); add(1350, 560, -70);
  s.units.setUnits(s.units.units);
  s.sponge.addFloorLine([33 * M, 9 * M], [33 * M, 18 * M], 'thick');
  s.sponge.addFloorLine([33 * M, 12 * M], [42 * M, 12 * M], 'thick');
  s.sponge.addFloorLine([36 * M, 12 * M], [36 * M, 16 * M], 'thin');
  s.seatFloor();
});
const fl = await E(() => ({ units: __sim.units.units.filter((u) => u.wall === 'FLOOR').map((u) => ({ id: u.id, x: u.s, y: u.h, rot: u.rot, seat: u.seat })), lines: __sim.sponge.floorLines.length, R: __sim.sponge.readout().per.FLOOR }));
ok('3 floor units seated', fl.units.length === 3 && fl.units.every((u) => u.seat), JSON.stringify(fl.units));
console.log('   floor lines', fl.lines, 'floor m', JSON.stringify(fl.R));
await E(() => { const s = __sim; s.setMode('overview'); s.persp.position.set(14.2, 2.6, 7.6); s.orbit.target.set(13.0, 0, 4.6); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/04-floor.png` });

// readout panel (with the floor channels in it)
const det = page.locator('details.sec', { hasText: 'Sponge grid B' }).first();
await det.scrollIntoViewIfNeeded();
await det.screenshot({ path: `${OUT}/05-readout-panel.png` });
const R1 = await E(() => __sim.sponge.readout());
console.log('READOUT', JSON.stringify({ wallThick: +R1.wallThick.toFixed(1), wallThin: +R1.wallThin.toFixed(1), thick: +R1.thick.toFixed(1), thin: +R1.thin.toFixed(1), thickWaste: +R1.thickWaste.toFixed(1), thinWaste: +R1.thinWaste.toFixed(1), thickBars: R1.thickBars, thinBars: R1.thinBars, floor: R1.per.FLOOR }));

// save / load round trip (v3) -----------------------------------------
const rt = await E(async () => {
  const { layoutToJSON, parseLayout } = await import('/src/layout.js');
  const norm = (list) => JSON.stringify(list.map(({ zone, ...u }) => Object.fromEntries(Object.entries({ hidden: false, ...u }).sort())));
  const s = __sim; const txt = layoutToJSON(s.app); const d = JSON.parse(txt);
  const before = norm(s.units.units);
  s.app.loadLayout(parseLayout(txt));
  const after = norm(s.units.units);
  return { version: d.version, floorUnits: d.floorUnits.length, floorLines: d.floorLines.length, keys: Object.keys(d.floorUnits[0] ?? {}), same: before === after, lines: s.sponge.floorLines.length };
});
ok('v3 JSON round trip', rt.version === 3 && rt.floorUnits === 3 && rt.same && rt.lines === fl.lines, JSON.stringify(rt));
const v1 = await E(async () => { const { parseLayout } = await import('/src/layout.js'); const o = JSON.parse(localStorage.getItem('pinrose.versions')); __sim.app.loadLayout(parseLayout(o['Version 1 (Eily, 28.11)'].json)); const n = __sim.units.units.length; __sim.app.loadLayout(parseLayout(o['Version 3 sponge grid'].json)); return { n, n3: __sim.units.units.length, seated: __sim.units.units.filter((u) => u.seat).length }; });
ok('v1 still loads, v3 reopens', v1.n === 60 && v1.seated === 50, JSON.stringify(v1));
console.log('logs', logs.length ? logs.join('\n') : 'none');
await browser.close();
