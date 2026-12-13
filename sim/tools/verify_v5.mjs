// Headless check of Version 5 = v15 units (7 printed angle types, real v15 cover per type, the channel through the unit
// centre at the type angle going ~10 mm into each notch and stopping) + THICK ceiling-grid lines (v / h / cv), + screenshots.
// `npm run dev` first (port 5178), then: node tools/verify_v5.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/v5', import.meta.url).pathname;
const DATA = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v4_square_spill.json', import.meta.url)));
const META = JSON.parse(fs.readFileSync(new URL('../assets/unit_v15.json', import.meta.url)));
const V5 = 'Version 5 - v15 units (7 angles) + thick ceiling-grid lines';
const DARK = new Set(['v', 'h', 'cv']);
fs.mkdirSync(OUT, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const ctx = await browser.newContext({ viewport: { width: 1600, height: 900 }, acceptDownloads: true });
const page = await ctx.newPage();
const logs = [];
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) logs.push(m.type() + ': ' + m.text()); });
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
let fails = 0;
const ok = (name, cond, extra = '') => { if (!cond) fails++; console.log((cond ? 'PASS ' : 'FAIL ') + name + (extra ? '  ' + extra : '')); };
const E = (f, a) => page.evaluate(f, a);
const URL0 = process.env.SIM_URL || 'http://127.0.0.1:5178/';
const boot = async () => { await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 30000 }); await page.waitForTimeout(900); };
await page.goto(URL0);
await boot();
// fresh start: drop any saved Version 5 so the grid file is what opens
await E(() => { const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}'); for (const k of Object.keys(o)) if (k.startsWith('Version 5')) delete o[k]; localStorage.setItem('pinrose.versions', JSON.stringify(o)); });
await page.reload(); await boot();
await E(() => {
  window.__scr = (p) => {
    const s = __sim, cam = s.app.mode === 'plan' ? s.ortho : s.app.mode === 'wall' ? s.elev : s.persp;
    const v = p.clone().project(cam), r = s.renderer.domElement.getBoundingClientRect();
    return [((v.x + 1) / 2) * r.width + r.left, ((1 - v.y) / 2) * r.height + r.top];
  };
  window.__unit = (u) => { const c = __sim.v4.check([u]).units[0]; return { id: u.id, tilt: u.tilt, rot: u.rot, ok: c.ok, line: c.line, real: c.realTilt, endDistMm: c.endDistMm, mDistMm: c.mDistMm, minEndMm: c.minEndMm }; };
  window.__focus = (p, zoom) => { const s = __sim; s.elev.zoom = zoom; const dx = p.x - s.elevCtl.target.x, dy = p.y - s.elevCtl.target.y, dz = p.z - s.elevCtl.target.z; s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elevCtl.target.z += dz; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.position.z += dz; s.elev.updateProjectionMatrix(); s.elevCtl.update(); };
});

// ---------------------------------------------------------------- 1. opens on Version 5
const st = await E(() => {
  const s = __sim, V = s.v4;
  return { ver: s.app.versionName, v5: V.v5, on: V.state.on, sponge: s.sponge.state.on, old: s.grid.profilesVisible, lines: V.lines.length, units: s.units.units.length,
    vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')), stubs: V.stubs.count, v15On: s.units.v15On,
    v15: Object.fromEntries(Object.entries(s.units.v15).map(([t, m]) => [t, { n: m.count, tris: m.geometry.index ? m.geometry.index.count / 3 : m.geometry.attributes.position.count / 3 }])),
    panel: [...document.querySelectorAll('details.sec summary')].map((x) => x.textContent).find((t) => t.startsWith('Version 5')) };
});
ok('opens on "Version 5 - v15 units (7 angles) + thick ceiling-grid lines"', st.ver === V5 && st.v5 && st.on, JSON.stringify({ ver: st.ver, panel: st.panel }));
ok('sponge grid + older drawn lines hidden (one version drawn)', st.sponge === false && st.old === false);
ok('Versions 1-5 all in the list', ['Version 1 (Eily, 28.11)', 'Version 2 (Eily, 2.12)', 'Version 3 sponge grid', 'Version 4 square grid', V5].every((n) => st.vers.includes(n)), st.vers.join(' | '));
ok('227 lines = the Version 4 grid file, 50 units on the 7 types (the Version 4 units)', st.lines === 227 && st.units === 50);
const want = DATA.units.reduce((a, u) => ((a[u.tilt] = (a[u.tilt] ?? 0) + 1), a), {});
ok('each unit drawn with ITS OWN v15 cover (7 cover meshes, instance count per type = units of that type)', st.v15On && Object.keys(st.v15).length === 7 && Object.entries(want).every(([t, n]) => st.v15[t].n === n),
  JSON.stringify(Object.fromEntries(Object.entries(st.v15).map(([t, v]) => [t, `${v.n} units, ${v.tris} tris`]))));
ok('no printed stub boxes', st.stubs === 0, `${st.stubs}`);

// ---------------------------------------------------------------- 2. thick lines + metres
const R = await E(() => {
  const V = __sim.v4, R = V.readout();
  const thick = V.lines.filter((l) => V.isThick(l)), thin = V.lines.filter((l) => !V.isThick(l));
  // the rendered box sizes: every instance's width / depth (from its matrix)
  const m = new __sim.THREE.Matrix4(), sc = new __sim.THREE.Vector3(), dims = { thick: new Set(), thin: new Set() };
  for (let i = 0; i < V.mesh.count; i++) { V.mesh.getMatrixAt(i, m); sc.setFromMatrixScale(m); const l = V.lines[V.instLine[i]]; dims[V.isThick(l) ? 'thick' : 'thin'].add(`${Math.round(sc.y * 1000)}x${Math.round(sc.z * 1000)}`); }
  return { R, kinds: [...new Set(thick.map((l) => l.kind))].sort(), thinKinds: [...new Set(thin.map((l) => l.kind))].sort(), nThick: thick.length, dims: { thick: [...dims.thick], thin: [...dims.thin] } };
});
const nDark = DATA.lines.filter((l) => DARK.has(l.kind)).length;
ok(`thick lines = exactly the dark lines v / h / cv (${nDark} of 227)`, R.nThick === nDark && JSON.stringify(R.kinds) === JSON.stringify(['cv', 'h', 'v']) && !R.thinKinds.some((k) => DARK.has(k)), `thick kinds ${R.kinds} · thin kinds ${R.thinKinds}`);
ok('rendered sizes: thick 30 x 17 mm (width x depth, artist spec), thin 17 x 17 mm', JSON.stringify(R.dims.thick) === '["30x17"]' && JSON.stringify(R.dims.thin) === '["17x17"]', JSON.stringify(R.dims));
const near = (v, t, tol) => Math.abs(v - t) <= tol;
ok('metres same as Version 4: total ≈ 438.3 (wall 309.7 / ceiling 54.1 / floor 74.5)', near(R.R.total, 438.3, 0.2) && near(R.R.wall, 309.7, 0.2) && near(R.R.ceiling, 54.05, 0.2) && near(R.R.floor, 74.54, 0.2), `total ${R.R.total.toFixed(1)}`);
ok('metres split thin / thick (sum = total)', near(R.R.thin + R.R.thick, R.R.total, 0.01) && R.R.thick > 0, `thin ${R.R.thin.toFixed(1)} m · thick ${R.R.thick.toFixed(1)} m (${R.R.nThick} lines)`);
const panelM = await E(() => [...document.querySelectorAll('.readout')].map((x) => x.textContent).join(' | '));
ok('panel shows the thin / thick metres', /thin 17×17/.test(panelM) && /thick 30×17/.test(panelM), panelM.slice(0, 160));
// artist's expected per-kind metres (comment on t_e259f04d)
const BK = R.R.byKind, EXP = { thick: { 'wall v': 66.5, 'wall h': 77.9, 'ceiling cv': 15.2 }, thin: { 'wall s': 87.5, 'wall t': 77.9, 'ceiling c': 38.9, 'floor f': 74.5 } };
const kOk = Object.entries(EXP).every(([sz, o]) => Object.entries(o).every(([k, v]) => near(BK[sz][k] ?? 0, v, 0.1)));
ok('per-kind metres = artist data: thick wall v 66.5 / wall h 77.9 / ceiling cv 15.2 (159.6); thin wall s 87.5 / wall t 77.9 / ceiling c 38.9 / floor f 74.5 (278.7)', kOk && near(R.R.thick, 159.6, 0.1) && near(R.R.thin, 278.7, 0.1), JSON.stringify(Object.fromEntries(Object.entries(BK).map(([s, o]) => [s, Object.fromEntries(Object.entries(o).map(([k, v]) => [k, +v.toFixed(2)]))]))));
const barsE = (x) => Math.ceil((x * 1.1) / 2 - 1e-9);
ok('2 m lengths with 10% waste per size (thin / thick / total) in readout + panel', R.R.thinBars === barsE(R.R.thin) && R.R.thickBars === barsE(R.R.thick) && R.R.totalBars === R.R.thinBars + R.R.thickBars && /2 m lengths \(\+10%\)/.test(panelM) && panelM.includes(`${R.R.thin.toFixed(1)}${R.R.thinBars}`) && panelM.includes(`${R.R.thick.toFixed(1)}${R.R.thickBars}`), `thin ${R.R.thinBars} · thick ${R.R.thickBars} · total ${R.R.totalBars}`);
// an older save with depth 20 mm loads as 17 mm
const mig = await E(() => { const V = __sim.v4, j = V.toJSON(); j.thickD = 2.0; V.fromJSON(j); __sim.app.units.refresh(); const d = V.state.thickD; return d; });
ok('older saves (thick depth 20) load with depth 17 mm', mig === 1.7, String(mig));

// ---------------------------------------------------------------- 3. every unit on a channel, notch line through its centre at its type angle
const C = await E(() => {
  const V = __sim.v4, c = V.check(), g = V.unitGaps();
  return { n: c.n, bad: c.bad, minEndMm: c.minEndMm, maxEnd: Math.max(...c.units.map((u) => u.endDistMm)), maxM: Math.max(...c.units.map((u) => u.mDistMm)),
    maxAng: Math.max(...c.units.map((u) => Math.abs(Math.abs(u.realTilt) - Math.abs(u.tilt)))), onThick: c.units.filter((u) => ['v', 'h', 'cv'].includes(u.kind)).map((u) => u.id),
    gaps: [...g.byLine.values()].flat().length,
    // each unit's gap vs the distance between its type's two notch ends (unit_v15.json)
    gapErr: Math.max(...__sim.units.units.map((u) => { const T = V.v15.types[String(u.tilt)], [a, b] = T.ends.map((e) => e.p), want = Math.hypot(b[0] - a[0], b[1] - a[1]);
      const cc = V.check([u]).units[0], li = V.lines.findIndex((l) => l.id === cc.line), gs = g.byLine.get(li) ?? [];
      return Math.min(...gs.map(([x, y]) => Math.abs((y - x) * V.lenCm(V.lines[li]) - want))); })),
    gapLen: [...g.byLine.entries()].flatMap(([li, gs]) => gs.map(([a, b]) => (b - a) * V.lenCm(V.lines[li]))),
    surf: c.units.reduce((a, u) => ((a[u.surf] = (a[u.surf] ?? 0) + 1), a), {}) };
});
ok('all 50 units sit on a channel crossing BOTH straight sides of the real cover outline', C.n === 50 && C.bad.length === 0, `bad: ${C.bad.join(' ') || 'none'} · least side past the channel ${C.minEndMm} mm · ${JSON.stringify(C.surf)}`);
ok('v15 notch line = that channel: both channel END points (in the notches) and the centre point M on it (≤ 1 mm), angle = the type (≤ 0.1°)', C.maxEnd <= 1 && C.maxM <= 1 && C.maxAng < 0.1,
  `max end-point offset ${C.maxEnd} mm, M offset ${C.maxM} mm (the v15 line point is 0.43 mm off the funnel axis), angle ${C.maxAng.toFixed(3)}°`);
ok('units sit on the thin channels only (never on a thick ceiling-grid line)', C.onThick.length === 0, C.onThick.join(' '));
const gl = C.gapLen.map((x) => +x.toFixed(2));
ok('the channel stops inside each unit: 50 gaps in the drawn channel, each = the distance between that type\'s two notch ends (≤ 0.2 mm)', C.gaps === 50 && C.gapErr <= 0.02, `gap cm min ${Math.min(...gl)} max ${Math.max(...gl)} · worst vs notch ends ${(C.gapErr * 10).toFixed(3)} mm`);
ok('per-type counts = the grid file', await E((w) => { const T = __sim.v4.typeCounts(__sim.units.units); return T.n === 50 && Object.entries(w).every(([t, n]) => T.by[t] === n); }, want));
const rt = await E((D) => {
  const x = __sim.v4.exportData(__sim.units.units);
  let dmax = 0, rmax = 0, miss = 0;
  for (const u of D.units) {
    const e = x.units.find((q) => q.id === u.id);
    if (!e || e.wall !== u.wall || e.surf !== u.surf || e.tilt !== u.tilt) { miss++; continue; }
    const k = u.surf === 'wall' ? 'h' : 'd';
    dmax = Math.max(dmax, Math.abs(e.s - u.s), Math.abs(e[k] - u[k]));
    rmax = Math.max(rmax, Math.abs(((e.rot - u.rot + 540) % 360) - 180));
  }
  return { miss, dmax, rmax, nl: x.lines.length, nu: x.units.length, version: x.version, cover: x.cover, thick: x.thick, types: x.types };
}, DATA);
ok('Export JSON = the grid-file schema (+ version 5, cover v15, thick settings), round trip ≤ 0.01 cm / 0.01°', rt.miss === 0 && rt.dmax <= 0.01 && rt.rmax <= 0.01 && rt.nl === 227 && rt.nu === 50 && rt.version === 5 && rt.cover === 'v15' && rt.thick.width_mm === 30 && rt.thick.depth_mm === 17 && rt.types.length === 7,
  JSON.stringify({ ...rt, types: undefined }));

// ---------------------------------------------------------------- screenshots
await E(() => { const s = __sim; s.room.setWallTone(0.72); s.setMode('overview'); s.persp.position.set(9.6, 12.5, 17.0); s.orbit.target.set(10.3, 0.3, 5.0); s.orbit.update(); });
await page.waitForTimeout(600);
await page.screenshot({ path: `${OUT}/01-whole-room.png` });
await E(() => { __sim.app.setUnitDots(false); __sim.viewWall('N-east'); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/02-N-east-front.png` });
// unit close-ups straight on: a -40 and a +25 unit on N-east (own cover, channel into both notches)
const cus = [];
for (const [t, name] of [[-40, '03a-unit-closeup-m40'], [25, '03b-unit-closeup-p25'], [0, '03c-unit-closeup-t0']]) {
  const cu = await E((t) => {
    const s = __sim, L = s.units.units.map((u, i) => [u, i]).filter(([u]) => u.tilt === t && u.wall !== 'FLOOR' && u.wall !== 'CEIL');
    const pick = L.find(([u]) => u.wall === 'N-east') ?? L.find(([u]) => u.wall === 'E') ?? L[0]; // the well-lit walls first
    if (!pick) return null;
    const i = pick[1];
    s.viewWall(s.units.units[i].wall); const p = s.units.worldPosition(i); p.y += 0.06; __focus(p, 13);
    return { id: s.units.units[i].id, wall: s.units.units[i].wall, tilt: t };
  }, t);
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${OUT}/${name}.png` });
  cus.push(cu);
}
console.log('   close-ups:', JSON.stringify(cus));
// slanted close-up (perspective): the channel enters the notches and stops; the thick ceiling-grid line next to it
await E((id) => {
  const s = __sim, i = s.units.units.findIndex((u) => u.id === id), p = s.units.worldPosition(i);
  const u = s.units.units[i], w = s.room.pointAt(s.room.wall(u.wall), u.s), n = w.n;
  s.setMode('overview'); s.persp.position.set(p.x + n[0] * 0.28 + 0.12, p.y + 0.1, p.z + n[1] * 0.28 + 0.05); s.orbit.target.set(p.x, p.y + 0.05, p.z); s.orbit.update();
}, cus[0].id);
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/03d-unit-closeup-angle.png` });
// thick vs thin: a corner of N-east where the thick ceiling-grid vertical meets the 310 run and the ceiling link
await E(() => { const s = __sim, V = s.v4; s.viewWall('N-east'); const l = V.lines.find((x) => x.wall === 'N-east' && x.kind === 'v'); __focus(V.world('N-east', 'wall', l.a.s, 300, 0), 4); });
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/04-thick-ceiling-grid-lines.png` });
// floor
await E(() => { const s = __sim; s.setMode('overview'); s.persp.position.set(16.0, 1.5, 2.0); s.orbit.target.set(14.9, 0.0, 0.7); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/05-floor.png` });
// ceiling: under ceiling unit U24 looking up (thick ceiling links + thin ceiling spill)
await E(() => {
  const s = __sim, u = s.units.units.find((q) => q.id === 'U24') ?? s.units.units.find((q) => q.wall === 'CEIL'), b = s.room.bounds();
  const cx = (b.minX + b.maxX) / 2, cy = (b.minY + b.maxY) / 2, dx = cx - u.s, dy = cy - u.h, L = Math.hypot(dx, dy);
  const ex = u.s + (dx / L) * 170, ey = u.h + (dy / L) * 170;
  s.setMode('walk'); s.setWalkPose(ex, ey, (Math.atan2(-(u.s - ex), -(u.h - ey)) * 180) / Math.PI, 55);
});
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/06-ceiling.png` });
await E(() => { __sim.setMode('overview'); });

// ---------------------------------------------------------------- 4. thick controls
const tc = await E(() => {
  const s = __sim, V = s.v4, m = new s.THREE.Matrix4(), sc = new s.THREE.Vector3();
  const widths = () => { const w = new Set(); for (let i = 0; i < V.mesh.count; i++) { if (!['v', 'h', 'cv'].includes(V.lines[V.instLine[i]].kind)) continue; V.mesh.getMatrixAt(i, m); sc.setFromMatrixScale(m); w.add(Math.round(sc.y * 1000)); } return [...w]; };
  const rng = [...document.querySelectorAll('input[type=range]')].find((x) => x.min === '17' && x.max === '40');
  rng.value = 40; rng.dispatchEvent(new Event('input')); const w40 = widths(), p40 = V.check().bad.length;
  const chk = [...document.querySelectorAll('label')].find((l) => l.textContent.includes('Thick dark lines')).querySelector('input');
  chk.click(); const off = { w: widths(), thick: V.readout().thick, nThick: V.readout().nThick };
  chk.click(); rng.value = 30; rng.dispatchEvent(new Event('input'));
  return { w40, p40, off, back: widths(), state: { thick: V.state.thick, w: V.state.thickW } };
});
ok('thick width control 17..40 mm: 40 -> every thick line 40 mm wide, units still on their channels', JSON.stringify(tc.w40) === '[40]' && tc.p40 === 0, JSON.stringify(tc.w40));
ok('"Thick dark lines" off -> drawn 17 x 17, thick metres 0; on again + 30 mm restores', JSON.stringify(tc.off.w) === '[17]' && tc.off.thick === 0 && JSON.stringify(tc.back) === '[30]' && tc.state.thick === true && tc.state.w === 3, JSON.stringify(tc));

// ---------------------------------------------------------------- 5. channels: select + Delete + undo, add
const focus = () => E(() => { const s = __sim; s.viewWall('N-east'); __focus(s.v4.world('N-east', 'wall', 360, 175, 0), 2.6); });
await focus();
await page.waitForTimeout(300);
const target = await E(() => { const V = __sim.v4; const l = V.lines.filter((x) => x.wall === 'N-east' && x.surf === 'wall' && x.a.s === x.b.s && x.kind === 's').sort((a, b) => Math.abs(a.a.s - 360) - Math.abs(b.a.s - 360))[0]; return { id: l.id }; });
const off = await E((id) => { const V = __sim.v4, i = V.lines.findIndex((l) => l.id === id); const [A, B] = V.seg3[i]; return __scr(A.clone().lerp(B, 0.3)); }, target.id);
await page.mouse.click(off[0], off[1]);
await page.waitForTimeout(150);
ok('click selects the channel under the cursor', (await E(() => __sim.v4.selected)) === target.id);
await page.keyboard.press('Delete');
await page.waitForTimeout(150);
const afterDel = await E(() => ({ n: __sim.v4.lines.length, R: __sim.v4.readout().total, off: __sim.v4.check().bad }));
ok('Delete removes it (226 lines, metres drop, its Pinroses flagged off-channel)', afterDel.n === 226 && afterDel.R < R.R.total - 1, `${afterDel.n} lines, ${afterDel.R.toFixed(1)} m, off-channel: ${afterDel.off.join(' ') || 'none'}`);
await page.keyboard.press('Control+z');
await page.waitForTimeout(150);
ok('Ctrl+Z brings it back', await E((id) => __sim.v4.lines.length === 227 && __sim.v4.lines.some((l) => l.id === id) && __sim.v4.check().bad.length === 0, target.id));
// a thick line can be selected / removed too
const tk = await E(() => { const V = __sim.v4, l = V.lines.find((x) => x.kind === 'v' && x.wall === 'N-east'); V.select(l.id); __sim.app.v4RemoveSelected(); const r = { n: V.lines.length, thick: V.readout().nThick }; __sim.app.v4Undo(); return { ...r, back: V.readout().nThick }; });
ok('a thick line is removable + undo', tk.n === 226 && tk.thick === nDark - 1 && tk.back === nDark, JSON.stringify(tk));
await E(() => __sim.app.v4SetTool('channel'));
const pts = await E(() => { const V = __sim.v4, w = 'N-east', S = V.colsS(w); return { a: __scr(V.world(w, 'wall', S[3] + 7, 133, 1)), b: __scr(V.world(w, 'wall', S[5] - 6, 141, 1)), S1: S[3], S2: S[5] }; });
await page.mouse.click(pts.a[0], pts.a[1]); await page.waitForTimeout(80); await page.mouse.click(pts.b[0], pts.b[1]); await page.waitForTimeout(150);
const nl = await E(() => { const V = __sim.v4; return { n: V.lines.length, l: V.lines.at(-1), R: V.readout() }; });
ok('+ Add channel: snapped, straight, thin (new lines are 17 x 17), metres grow', nl.n === 228 && nl.l.a.h === 130 && nl.l.b.h === 130 && Math.abs(nl.l.a.s - pts.S1) < 0.01 && Math.abs(nl.l.b.s - pts.S2) < 0.01 && nl.R.total > R.R.total && nl.R.nThick === nDark, `${JSON.stringify(nl.l)} · ${nl.R.total.toFixed(1)} m`);
await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
await page.keyboard.press('Control+z');
ok('Ctrl+Z removes the new channel', await E(() => __sim.v4.lines.length === 227));

// ---------------------------------------------------------------- 6. + Add Pinrose (7 types), R / shift-R, F, delete / undo, drag
await focus();
await page.waitForTimeout(200);
await E(() => __sim.app.v4SetTool('unit'));
const up = await E(() => {
  const V = __sim.v4;
  const l = V.lines.filter((x) => x.wall === 'N-east' && x.surf === 'wall' && x.kind === 's' && x.a.s === x.b.s && !__sim.units.units.some((u) => u.wall === 'N-east' && Math.abs(u.s - x.a.s) < 15 && u.h > 120 && u.h < 230)).sort((a, b) => Math.abs(a.a.s - 360) - Math.abs(b.a.s - 360))[0];
  const i = V.lines.indexOf(l); const [A, B] = V.seg3[i];
  return { id: l.id, xy: __scr(A.clone().lerp(B, 0.5)) };
});
await page.mouse.click(up.xy[0], up.xy[1]);
await page.waitForTimeout(150);
const nu = await E(() => { const s = __sim, u = s.units.units.at(-1); return { n: s.units.units.length, u: __unit(u), cov: s.units.v15[u.tilt]?.userData.idx.includes(s.units.units.length - 1) }; });
ok('+ Add Pinrose: click a channel -> centred on that piece, one of the 7 types, notch line on the channel, drawn with that type\'s v15 cover', nu.n === 51 && [0, 12, -14, 25, -27, 38, -40].includes(nu.u.tilt) && nu.u.ok && nu.u.line === up.id && nu.cov, JSON.stringify(nu.u));
await E(() => __sim.app.v4SetTool(null));
const steps = [];
for (const key of ['r', 'r', 'Shift+R', 'f']) {
  await page.keyboard.press(key);
  await page.waitForTimeout(60);
  steps.push(await E(() => { const s = __sim, u = s.units.units.at(-1); return { ...__unit(u), cov: s.units.v15[u.tilt]?.userData.idx.includes(s.units.units.length - 1), gaps: s.v4.unitGaps().byLine.size }; }));
}
const T = [-40, -27, -14, 0, 12, 25, 38], k0 = T.indexOf(nu.u.tilt);
ok('R / shift-R step through the 7 types about the same crossing (cover swaps to the type, stays on the channel)', steps[0].tilt === T[(k0 + 1) % 7] && steps[1].tilt === T[(k0 + 2) % 7] && steps[2].tilt === T[(k0 + 1) % 7] && steps.slice(0, 3).every((x) => x.ok && x.line === up.id && x.cov), JSON.stringify(steps.slice(0, 3).map((x) => [x.tilt, x.ok, x.line])));
ok('F flips the tip side (same type, still on the channel)', steps[3].tilt === steps[2].tilt && Math.abs(((steps[3].rot - steps[2].rot + 540) % 360) - 180) > 170 && steps[3].ok && steps[3].line === up.id, JSON.stringify(steps[3]));
await E(() => { const s = __sim, i = s.units.units.length - 1, p = s.units.worldPosition(i); p.y += 0.06; __focus(p, 9); });
await page.waitForTimeout(300);
await page.screenshot({ path: `${OUT}/07-pinrose-added.png` });
await page.keyboard.press('Delete');
await page.waitForTimeout(100);
ok('Delete removes the selected Pinrose (its gap in the channel closes)', await E(() => __sim.units.units.length === 50 && [...__sim.v4.unitGaps().byLine.values()].flat().length === 50));
await page.keyboard.press('Control+z');
ok('Ctrl+Z brings it back', await E(() => __sim.units.units.length === 51));
const dr = await E(() => { const s = __sim, i = s.units.units.findIndex((u) => u.id === 'U21'); const u = s.units.units[i]; s.viewWall(u.wall); const p = s.units.pickPoint(i); const V = s.v4; const f = V.unitFrame(u); return { i, from: __scr(p), to: __scr(V.world(u.wall, 'wall', f.c[0] + 85, f.c[1] + 10, 1)) }; });
await page.waitForTimeout(200);
await page.mouse.move(dr.from[0], dr.from[1]); await page.mouse.down();
await page.mouse.move((dr.from[0] + dr.to[0]) / 2, (dr.from[1] + dr.to[1]) / 2, { steps: 4 }); await page.mouse.move(dr.to[0], dr.to[1], { steps: 4 }); await page.mouse.up();
await page.waitForTimeout(150);
const dc = await E((i) => { const s = __sim, u = s.units.units[i]; return { ...__unit(u), s: u.s }; }, dr.i);
ok('drag: the Pinrose jumps along the channels and stays on one (notch line on it)', dc.ok, JSON.stringify(dc));
await page.keyboard.press('Control+z');
ok('Ctrl+Z undoes the drag', await E(() => __sim.v4.check().bad.length === 0 && __sim.units.units.length === 51));
await E(() => { const s = __sim; s.select([s.units.units.length - 1]); s.app.v4RemoveUnits(); s.select([]); });

// ---------------------------------------------------------------- 7. kept per version; Export / Import
await E(() => { const V = __sim.v4; V.select(V.lines.find((l) => l.kind === 'c').id); __sim.app.v4RemoveSelected(); V.state.thickW = 3.4; __sim.app.autosave(); });
await page.waitForTimeout(700);
await page.reload();
await boot();
const keep = await E(() => ({ ver: __sim.app.versionName, v5: __sim.v4.v5, n: __sim.v4.lines.length, u: __sim.units.units.length, w: __sim.v4.state.thickW }));
ok('edits are kept for Version 5 (after reload: 226 lines, 50 units, thick width 34 mm kept)', keep.ver === V5 && keep.v5 && keep.n === 226 && keep.u === 50 && keep.w === 3.4, JSON.stringify(keep));
await E(() => { __sim.v4.state.thickW = 3; __sim.v4.build(); });
const [dl] = await Promise.all([page.waitForEvent('download'), E(() => __sim.app.v4Export())]);
const exp = JSON.parse(fs.readFileSync(await dl.path(), 'utf8'));
ok('⬇ Export JSON downloads it (version 5, cover v15, 7 types)', exp.version === 5 && exp.cover === 'v15' && exp.types.length === 7 && exp.lines.length === 226 && exp.units.length === 50, `${dl.suggestedFilename()} · ${exp.lines.length} lines · ${exp.units.length} units`);
await E((t) => __sim.app.v4Import(t), JSON.stringify(DATA));
const imp = await E(() => ({ ver: __sim.app.versionName, v5: __sim.v4.v5, n: __sim.v4.lines.length, u: __sim.units.units.length, bad: __sim.v4.check().bad.length }));
ok('⬆ Import JSON (the original grid file) while Version 5 is open -> 227 lines, 50 units, all on a channel, stays Version 5', imp.n === 227 && imp.u === 50 && imp.bad === 0 && imp.v5 && imp.ver === V5, JSON.stringify(imp));

// ---------------------------------------------------------------- 8. other versions still open
const sw = await E(() => {
  const s = __sim, o = JSON.parse(localStorage.getItem('pinrose.versions'));
  const st = () => ({ grid: s.v4.state.on, v5: s.v4.v5, sponge: s.sponge.state.on, units: s.units.units.length, stubs: s.v4.stubs.count, v15On: s.units.v15On, thick: s.v4.readout().nThick });
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json); const v3 = st();
  s.app.openVersion('Version 2 (Eily, 2.12)', o['Version 2 (Eily, 2.12)'].json); const v2 = st();
  s.app.openVersion('Version 1 (Eily, 28.11)', o['Version 1 (Eily, 28.11)'].json); const v1 = st();
  s.app.openVersion('Version 4 square grid', o['Version 4 square grid'].json); const v4 = st();
  const v4bad = s.v4.check().bad.length;
  const o2 = JSON.parse(localStorage.getItem('pinrose.versions'));
  s.app.openVersion('Version 5 - v15 units (7 angles) + thick ceiling-grid lines', o2['Version 5 - v15 units (7 angles) + thick ceiling-grid lines'].json); const v5 = st();
  return { v1, v2, v3, v4, v5, v4bad, v3untouched: o2['Version 3 sponge grid'].json === o['Version 3 sponge grid'].json };
});
ok('Version 3 opens with the sponge grid only (generic covers)', sw.v3.sponge && !sw.v3.grid && !sw.v3.v15On, JSON.stringify(sw.v3));
ok('Versions 1 / 2 open without the square grid', !sw.v1.grid && !sw.v2.grid, JSON.stringify({ v1: sw.v1, v2: sw.v2 }));
ok('Version 4 still as before (thin lines only, printed stubs, generic cover, all on a channel)', sw.v4.grid && !sw.v4.v5 && sw.v4.stubs === 100 && !sw.v4.v15On && sw.v4.thick === 0 && sw.v4bad === 0, JSON.stringify(sw.v4));
ok('Version 5 opens again (v15 covers, thick lines, no stubs)', sw.v5.grid && sw.v5.v5 && sw.v5.v15On && sw.v5.stubs === 0 && sw.v5.thick === nDark && sw.v5.units === 50, JSON.stringify(sw.v5));
ok('opening other versions does not overwrite them', sw.v3untouched);

await page.waitForTimeout(200);
const panel = await page.locator('details.sec', { hasText: 'Version 5' }).first();
await panel.screenshot({ path: `${OUT}/08-panel.png` });
ok('no page errors', !logs.some((l) => l.startsWith('pageerror') || l.startsWith('error')), logs.slice(0, 5).join(' | '));
console.log(fails ? `${fails} FAILED` : 'ALL PASS', '· screenshots in', OUT);
await browser.close();
process.exit(fails ? 1 : 0);
