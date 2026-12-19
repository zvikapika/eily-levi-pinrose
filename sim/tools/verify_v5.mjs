// Headless check of Version 5 = free placement of the v15 units (artist, Dec 13): Pinroses move freely on the walls /
// floor / ceiling (no snap to a channel), drawn with the UNCUT v15 cover (no notches, the channel never enters / is never
// cut in a unit), rotation only takes the 7 chosen angles to the grid (type + k*90); THICK ceiling-grid lines (v / h / cv)
// as before. + screenshots.
// `npm run dev` first (port 5178), then: node tools/verify_v5.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/v5b', import.meta.url).pathname;
const DATA = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v4_square_spill.json', import.meta.url)));
const V5 = 'Version 5 - v15 units (7 angles) + thick ceiling-grid lines';
const DARK = new Set(['v', 'h', 'cv']);
const TYPES = [0, 12, -14, 25, -27, 38, -40];
const w180 = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const ALLOWED = [...new Set(TYPES.flatMap((t) => [0, 1, 2, 3].map((k) => w180(t + 90 * k))))].sort((a, b) => a - b);
const isAllowed = (a) => ALLOWED.some((x) => Math.abs(w180(a - x)) <= 0.01);
const typeOf = (a) => TYPES.find((t) => { const d = ((((a - t) % 90) + 90) % 90); return Math.min(d, 90 - d) < 0.01; });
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
await page.evaluate(() => __sim.openVersion5(false)); // the sim opens on Version 6 since Dec 19: open Version 5 (fresh from its grid file here)
const helpers = () => E(() => {
  window.__scr = (p) => {
    const s = __sim, cam = s.app.mode === 'plan' ? s.ortho : s.app.mode === 'wall' ? s.elev : s.persp;
    const v = p.clone().project(cam), r = s.renderer.domElement.getBoundingClientRect();
    return [((v.x + 1) / 2) * r.width + r.left, ((1 - v.y) / 2) * r.height + r.top];
  };
  // a unit's free state: centre in its wall's unfolded frame (cm), tip angle (deg), type
  window.__u = (u) => { const V = __sim.v4, f = V.unitFrame(u); return { id: u.id, wall: u.wall, ref: f.wall, surf: f.surf, c: f.c.map((x) => +x.toFixed(4)), a: +V.unitAngle(u, f).toFixed(4), tilt: u.tilt }; };
  // the surface point (unfolded) under a screen pixel, read the way the sim reads it
  window.__frame = (x, y, hint) => { const s = __sim, h = s.v5Hit(x, y); if (!h) return null; const f = s.v4.frameOfHit(h, hint ?? null); return f && { wall: f.wall, surf: f.surf, s: f.s, y: f.y }; };
  // cm from an unfolded point to the nearest channel centre line of that wall frame / surface
  window.__chanDist = (wall, surf, c) => { const V = __sim.v4; let d = 1e9; for (const l of V.lines) { if (l.wall !== wall || l.surf !== surf) continue; const [p, q] = V.ends(l), L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, t = Math.max(0, Math.min(L, ((c[0] - p[0]) * (q[0] - p[0]) + (c[1] - p[1]) * (q[1] - p[1])) / L)); d = Math.min(d, Math.hypot(c[0] - (p[0] + (q[0] - p[0]) * t / L), c[1] - (p[1] + (q[1] - p[1]) * t / L))); } return d; };
  window.__focus = (p, zoom) => { const s = __sim; s.elev.zoom = zoom; const dx = p.x - s.elevCtl.target.x, dy = p.y - s.elevCtl.target.y, dz = p.z - s.elevCtl.target.z; s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elevCtl.target.z += dz; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.position.z += dz; s.elev.updateProjectionMatrix(); s.elevCtl.update(); };
  window.__boxCount = () => { const V = __sim.v4; return V.lines.reduce((n, l) => n + V.boxesOf(l).length, 0); };
});
await helpers();

// ---------------------------------------------------------------- 1. opens on Version 5
const st = await E(() => {
  const s = __sim, V = s.v4, m = s.units.v15.uncut;
  return { ver: s.app.versionName, v5: V.v5, free: V.free, on: V.state.on, sponge: s.sponge.state.on, old: s.grid.profilesVisible, lines: V.lines.length, units: s.units.units.length,
    vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')), stubs: V.stubs.count, v15On: s.units.v15On, meshes: Object.keys(s.units.v15), others: Object.entries(s.units.v15).filter(([k]) => k !== 'uncut').reduce((a, [, m]) => a + m.count, 0),
    uncut: { n: m.count, tris: m.geometry.index ? m.geometry.index.count / 3 : m.geometry.attributes.position.count / 3, name: m.name } };
});
ok('opens on "Version 5 - v15 units (7 angles) + thick ceiling-grid lines" (free placement)', st.ver === V5 && st.v5 && st.free && st.on, JSON.stringify({ ver: st.ver }));
ok('sponge grid + older drawn lines hidden (one version drawn)', st.sponge === false && st.old === false);
ok('Versions 1-5 all in the list', ['Version 1 (Eily, 28.11)', 'Version 2 (Eily, 2.12)', 'Version 3 sponge grid', 'Version 4 square grid', V5].every((n) => st.vers.includes(n)), st.vers.join(' | '));
ok('227 lines = the Version 4 grid file, 50 units on the 7 types', st.lines === 227 && st.units === 50);
ok('every unit drawn with the UNCUT v15 cover (one mesh, no per-type notched covers): 50 instances, 15220 tris (cad/out_v15/asm/cover_base_v6_nosnap.stl)', st.v15On && st.others === 0 && st.uncut.n === 50 && st.uncut.tris === 15220, JSON.stringify(st.uncut));
ok('no printed stub boxes', st.stubs === 0, `${st.stubs}`);

// ---------------------------------------------------------------- 2. thick lines + metres (unchanged)
const R = await E(() => {
  const V = __sim.v4, R = V.readout();
  const thick = V.lines.filter((l) => V.isThick(l)), thin = V.lines.filter((l) => !V.isThick(l));
  const m = new __sim.THREE.Matrix4(), sc = new __sim.THREE.Vector3(), dims = { thick: new Set(), thin: new Set() };
  for (let i = 0; i < V.mesh.count; i++) { V.mesh.getMatrixAt(i, m); sc.setFromMatrixScale(m); const l = V.lines[V.instLine[i]]; dims[V.isThick(l) ? 'thick' : 'thin'].add(`${Math.round(sc.y * 1000)}x${Math.round(sc.z * 1000)}`); }
  return { R, kinds: [...new Set(thick.map((l) => l.kind))].sort(), thinKinds: [...new Set(thin.map((l) => l.kind))].sort(), nThick: thick.length, dims: { thick: [...dims.thick], thin: [...dims.thin] } };
});
const nDark = DATA.lines.filter((l) => DARK.has(l.kind)).length;
ok(`thick lines = exactly the dark lines v / h / cv (${nDark} of 227)`, R.nThick === nDark && JSON.stringify(R.kinds) === JSON.stringify(['cv', 'h', 'v']) && !R.thinKinds.some((k) => DARK.has(k)), `thick kinds ${R.kinds} · thin kinds ${R.thinKinds}`);
ok('rendered sizes: thick 30 x 17 mm (width x depth), thin 17 x 17 mm', JSON.stringify(R.dims.thick) === '["30x17"]' && JSON.stringify(R.dims.thin) === '["17x17"]', JSON.stringify(R.dims));
const near = (v, t, tol) => Math.abs(v - t) <= tol;
ok('metres: total ≈ 438.3 (wall 309.7 / ceiling 54.1 / floor 74.5)', near(R.R.total, 438.3, 0.2) && near(R.R.wall, 309.7, 0.2) && near(R.R.ceiling, 54.05, 0.2) && near(R.R.floor, 74.54, 0.2), `total ${R.R.total.toFixed(1)}`);
const panelM = await E(() => [...document.querySelectorAll('.readout')].map((x) => x.textContent).join(' | '));
const BK = R.R.byKind, EXP = { thick: { 'wall v': 66.5, 'wall h': 77.9, 'ceiling cv': 15.2 }, thin: { 'wall s': 87.5, 'wall t': 77.9, 'ceiling c': 38.9, 'floor f': 74.5 } };
const kOk = Object.entries(EXP).every(([sz, o]) => Object.entries(o).every(([k, v]) => near(BK[sz][k] ?? 0, v, 0.1)));
ok('per-kind metres = artist data (thick v 66.5 / h 77.9 / cv 15.2; thin s 87.5 / t 77.9 / c 38.9 / f 74.5)', kOk && near(R.R.thick, 159.6, 0.1) && near(R.R.thin, 278.7, 0.1));
const barsE = (x) => Math.ceil((x * 1.1) / 2 - 1e-9);
ok('metres per size with 2 m lengths at +10% (thin / thick / total) in readout + panel', R.R.thinBars === barsE(R.R.thin) && R.R.thickBars === barsE(R.R.thick) && R.R.totalBars === R.R.thinBars + R.R.thickBars && /thin 17×17/.test(panelM) && /thick 30×17/.test(panelM) && /2 m lengths \(\+10%\)/.test(panelM),
  `thin ${R.R.thin.toFixed(1)} m / ${R.R.thinBars} · thick ${R.R.thick.toFixed(1)} m / ${R.R.thickBars} · total ${R.R.totalBars}`);
const mig = await E(() => { const V = __sim.v4, j = V.toJSON(); j.thickD = 2.0; V.fromJSON(j); __sim.app.units.refresh(); return V.state.thickD; });
ok('older saves (thick depth 20) load with depth 17 mm', mig === 1.7, String(mig));

// ---------------------------------------------------------------- 3. uncut: no channel into / cut in a unit; angles
const C = await E(() => {
  const V = __sim.v4, c = V.checkFree();
  return { n: c.n, bad: c.bad, maxErr: c.maxErrDeg, gaps: V.unitGaps().byLine.size, boxes: V.mesh.count, want: __boxCount(), angles: [...new Set(c.units.map((u) => u.angle))] };
});
ok('channels are NOT cut inside units: no gaps, the drawn channel boxes = the full lines (same count as with no units)', C.gaps === 0 && C.boxes === C.want, `${C.boxes} boxes, ${C.want} for the bare lines`);
ok('all 50 units at an allowed angle (type + k·90°, ≤ 0.01°) and their type = the type of that angle', C.n === 50 && C.bad.length === 0 && C.maxErr <= 0.01 && C.angles.every(isAllowed), `max off ${C.maxErr}° · ${C.angles.length} different angles in use`);
const want = DATA.units.reduce((a, u) => ((a[u.tilt] = (a[u.tilt] ?? 0) + 1), a), {});
ok('per-type counts = the grid file', await E((w) => { const T = __sim.v4.typeCounts(__sim.units.units); return T.n === 50 && Object.entries(w).every(([t, n]) => T.by[t] === n); }, want));
const panelT = await E(() => [...document.querySelectorAll('.readout')].map((x) => x.textContent).join(' | '));
ok('panel says free placement / uncut (no "not on a channel" warning)', /move freely/.test(panelT) && !/not on a channel/.test(panelT), (panelT.match(/Pinroses move[^|]*/) ?? [''])[0].slice(0, 120));

// ---------------------------------------------------------------- screenshots (room, wall, close-ups, floor, ceiling)
await E(() => { const s = __sim; s.room.setWallTone(0.72); s.setMode('overview'); s.persp.position.set(9.6, 12.5, 17.0); s.orbit.target.set(10.3, 0.3, 5.0); s.orbit.update(); });
await page.waitForTimeout(600);
await page.screenshot({ path: `${OUT}/01-whole-room.png` });
await E(() => { __sim.app.setUnitDots(false); __sim.viewWall('N-east'); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/02-N-east-front.png` });
const cus = [];
for (const [t, name] of [[-40, '03a-uncut-unit-m40'], [25, '03b-uncut-unit-p25']]) {
  const cu = await E((t) => {
    const s = __sim, L = s.units.units.map((u, i) => [u, i]).filter(([u]) => u.tilt === t && u.wall !== 'FLOOR' && u.wall !== 'CEIL');
    const pick = L.find(([u]) => u.wall === 'N-east') ?? L.find(([u]) => u.wall === 'E') ?? L[0];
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
await E((id) => {
  const s = __sim, i = s.units.units.findIndex((u) => u.id === id), p = s.units.worldPosition(i);
  const u = s.units.units[i], w = s.room.pointAt(s.room.wall(u.wall), u.s), n = w.n;
  s.setMode('overview'); s.persp.position.set(p.x + n[0] * 0.28 + 0.12, p.y + 0.1, p.z + n[1] * 0.28 + 0.05); s.orbit.target.set(p.x, p.y + 0.05, p.z); s.orbit.update();
}, cus[0].id);
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/03c-uncut-unit-angle.png` });
await E(() => { const s = __sim, V = s.v4; s.viewWall('N-east'); const l = V.lines.find((x) => x.wall === 'N-east' && x.kind === 'v'); __focus(V.world('N-east', 'wall', l.a.s, 300, 0), 4); });
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/04-thick-ceiling-grid-lines.png` });
await E(() => { const s = __sim; s.setMode('overview'); s.persp.position.set(16.0, 1.5, 2.0); s.orbit.target.set(14.9, 0.0, 0.7); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/05-floor.png` });
await E(() => {
  const s = __sim, u = s.units.units.find((q) => q.id === 'U24') ?? s.units.units.find((q) => q.wall === 'CEIL'), b = s.room.bounds();
  const cx = (b.minX + b.maxX) / 2, cy = (b.minY + b.maxY) / 2, dx = cx - u.s, dy = cy - u.h, L = Math.hypot(dx, dy);
  const ex = u.s + (dx / L) * 170, ey = u.h + (dy / L) * 170;
  s.setMode('walk'); s.setWalkPose(ex, ey, (Math.atan2(-(u.s - ex), -(u.h - ey)) * 180) / Math.PI, 55);
});
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/06-ceiling.png` });
await E(() => { __sim.setMode('overview'); });

// ---------------------------------------------------------------- 4. thick controls (unchanged)
const tc = await E(() => {
  const s = __sim, V = s.v4, m = new s.THREE.Matrix4(), sc = new s.THREE.Vector3();
  const widths = () => { const w = new Set(); for (let i = 0; i < V.mesh.count; i++) { if (!['v', 'h', 'cv'].includes(V.lines[V.instLine[i]].kind)) continue; V.mesh.getMatrixAt(i, m); sc.setFromMatrixScale(m); w.add(Math.round(sc.y * 1000)); } return [...w]; };
  const rng = [...document.querySelectorAll('input[type=range]')].find((x) => x.min === '17' && x.max === '40');
  rng.value = 40; rng.dispatchEvent(new Event('input')); const w40 = widths();
  const chk = [...document.querySelectorAll('label')].find((l) => l.textContent.includes('Thick dark lines')).querySelector('input');
  chk.click(); const off = { w: widths(), thick: V.readout().thick };
  chk.click(); rng.value = 30; rng.dispatchEvent(new Event('input'));
  return { w40, off, back: widths(), state: { thick: V.state.thick, w: V.state.thickW } };
});
ok('thick width control 17..40 mm; "Thick dark lines" off -> 17 x 17, thick metres 0; back to 30 mm', JSON.stringify(tc.w40) === '[40]' && JSON.stringify(tc.off.w) === '[17]' && tc.off.thick === 0 && JSON.stringify(tc.back) === '[30]' && tc.state.thick === true && tc.state.w === 3, JSON.stringify(tc));

// ---------------------------------------------------------------- 5. channels: select + Delete + undo, add (Pinroses don't depend on them)
const focus = () => E(() => { const s = __sim; s.viewWall('N-east'); __focus(s.v4.world('N-east', 'wall', 360, 175, 0), 2.6); });
await focus();
await page.waitForTimeout(300);
const target = await E(() => { const V = __sim.v4; const l = V.lines.filter((x) => x.wall === 'N-east' && x.surf === 'wall' && x.a.s === x.b.s && x.kind === 's').sort((a, b) => Math.abs(a.a.s - 360) - Math.abs(b.a.s - 360))[0]; return { id: l.id }; });
const before5 = await E(() => __sim.units.units.map(__u));
const offp = await E((id) => { const V = __sim.v4, i = V.lines.findIndex((l) => l.id === id); const [A, B] = V.seg3[i]; return __scr(A.clone().lerp(B, 0.3)); }, target.id);
await page.mouse.click(offp[0], offp[1]);
await page.waitForTimeout(150);
ok('click selects the channel under the cursor', (await E(() => __sim.v4.selected)) === target.id);
await page.keyboard.press('Delete');
await page.waitForTimeout(150);
const afterDel = await E(() => ({ n: __sim.v4.lines.length, R: __sim.v4.readout().total, units: __sim.units.units.map(__u) }));
ok('Delete removes the channel (226 lines, metres drop) and NO Pinrose moves (independent of the channels)', afterDel.n === 226 && afterDel.R < R.R.total - 1 && JSON.stringify(afterDel.units) === JSON.stringify(before5), `${afterDel.n} lines, ${afterDel.R.toFixed(1)} m`);
await page.keyboard.press('Control+z');
await page.waitForTimeout(150);
ok('Ctrl+Z brings it back', await E((id) => __sim.v4.lines.length === 227 && __sim.v4.lines.some((l) => l.id === id), target.id));
await E(() => __sim.app.v4SetTool('channel'));
const pts = await E(() => { const V = __sim.v4, w = 'N-east', S = V.colsS(w); return { a: __scr(V.world(w, 'wall', S[3] + 7, 133, 1)), b: __scr(V.world(w, 'wall', S[5] - 6, 141, 1)), S1: S[3], S2: S[5] }; });
await page.mouse.click(pts.a[0], pts.a[1]); await page.waitForTimeout(80); await page.mouse.click(pts.b[0], pts.b[1]); await page.waitForTimeout(150);
const nl = await E(() => { const V = __sim.v4; return { n: V.lines.length, l: V.lines.at(-1), R: V.readout() }; });
ok('+ Add channel: snapped to the squares, straight, thin, metres grow (channels still snap - only Pinroses are free)', nl.n === 228 && nl.l.a.h === 130 && nl.l.b.h === 130 && Math.abs(nl.l.a.s - pts.S1) < 0.01 && Math.abs(nl.l.b.s - pts.S2) < 0.01 && nl.R.total > R.R.total && nl.R.nThick === nDark, `${JSON.stringify(nl.l)} · ${nl.R.total.toFixed(1)} m`);
await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
await page.keyboard.press('Control+z');
ok('Ctrl+Z removes the new channel', await E(() => __sim.v4.lines.length === 227));

// ---------------------------------------------------------------- 6. + Add Pinrose anywhere, R / shift-R, F, Alt+drag, drag, arrows
await focus();
await page.waitForTimeout(200);
await E(() => __sim.app.v4SetTool('unit'));
// an empty point in the middle of a square, away from every channel
const ap = await E(() => { const V = __sim.v4, S = V.colsS('N-east'); const s0 = (S[3] + S[4]) / 2 + 3.7, y0 = 40 + 90 + 45 + 2.3; return { xy: __scr(V.world('N-east', 'wall', s0, y0, 0)) }; });
const fr = await E((p) => __frame(p[0], p[1]), ap.xy);
await page.mouse.click(ap.xy[0], ap.xy[1]);
await page.waitForTimeout(150);
const nu = await E(() => { const s = __sim, u = s.units.units.at(-1), x = __u(u), m = s.units.v15.uncut; return { n: s.units.units.length, u: x, chan: __chanDist(x.ref, x.surf, x.c), drawn: m.userData.idx.slice(0, m.count).includes(s.units.units.length - 1), gaps: s.v4.unitGaps().byLine.size }; });
ok('+ Add Pinrose: goes EXACTLY where clicked, in the middle of a square, not on a channel (≤ 0.01 cm from the clicked surface point)',
  nu.n === 51 && nu.u.surf === 'wall' && nu.u.ref === 'N-east' && Math.abs(nu.u.c[0] - fr.s) <= 0.01 && Math.abs(nu.u.c[1] - fr.y) <= 0.01 && nu.chan > 20,
  `clicked s ${fr.s.toFixed(2)} h ${fr.y.toFixed(2)} -> unit s ${nu.u.c[0]} h ${nu.u.c[1]} · ${nu.chan.toFixed(1)} cm from the nearest channel`);
ok('the new Pinrose: one of the 7 types at an allowed angle, uncut cover, no channel cut', TYPES.includes(nu.u.tilt) && isAllowed(nu.u.a) && nu.drawn && nu.gaps === 0, JSON.stringify(nu.u));
await E(() => __sim.app.v4SetTool(null));
await E(() => { const s = __sim, i = s.units.units.length - 1, p = s.units.worldPosition(i); p.y += 0.06; __focus(p, 6); });
await page.waitForTimeout(300);
await page.screenshot({ path: `${OUT}/07-pinrose-added-anywhere.png` });
// R round the whole circle: 28 distinct allowed angles, about the same centre, type follows the angle
const cyc = [];
for (let k = 0; k < 28; k++) { await page.keyboard.press('r'); cyc.push(await E(() => __u(__sim.units.units.at(-1)))); }
const distinct = new Set(cyc.map((x) => Math.round(w180(x.a) * 100) / 100));
const stepOk = cyc.every((x, i) => { const prev = i ? cyc[i - 1].a : nu.u.a; const k = ALLOWED.findIndex((y) => Math.abs(w180(prev - y)) < 0.01); return Math.abs(w180(x.a - ALLOWED[(k + 1) % ALLOWED.length])) < 0.01; });
ok('R steps to the NEXT allowed angle each time: 28 presses = all 28 allowed angles (7 types × 4) once, back to the start', distinct.size === 28 && cyc.every((x) => isAllowed(x.a)) && stepOk && Math.abs(w180(cyc[27].a - nu.u.a)) < 0.01,
  `angles to the grid: ${cyc.slice(0, 9).map((x) => Math.round(w180(x.a - 90))).join(', ')} …`);
ok('the type follows the angle (type = angle mod 90) and the centre never moves while turning', cyc.every((x) => typeOf(x.a) === x.tilt) && cyc.every((x) => Math.abs(x.c[0] - nu.u.c[0]) <= 0.01 && Math.abs(x.c[1] - nu.u.c[1]) <= 0.01), `types ${cyc.slice(0, 9).map((x) => x.tilt).join(' ')} …`);
await page.keyboard.press('Shift+R');
const sr = await E(() => __u(__sim.units.units.at(-1)));
const kk = ALLOWED.findIndex((y) => Math.abs(w180(nu.u.a - y)) < 0.01);
ok('Shift+R steps to the previous allowed angle', Math.abs(w180(sr.a - ALLOWED[(kk - 1 + 28) % 28])) < 0.01, `${nu.u.a}° -> ${sr.a}° (type ${sr.tilt})`);
await page.keyboard.press('f');
const ff = await E(() => __u(__sim.units.units.at(-1)));
ok('F flips the tip side: +180°, same type, same centre', Math.abs(Math.abs(w180(ff.a - sr.a)) - 180) < 0.01 && ff.tilt === sr.tilt && Math.abs(ff.c[0] - sr.c[0]) <= 0.01 && Math.abs(ff.c[1] - sr.c[1]) <= 0.01, `${sr.a}° -> ${ff.a}°`);
const ptAll = await E(() => [...document.querySelectorAll('.props')].map((x) => x.textContent).join(' | '));
ok('panel shows the selected Pinrose\'s type and its angle to the grid', new RegExp(`type ${ff.tilt > 0 ? '\\+' : ff.tilt < 0 ? '−' : ''}${Math.abs(ff.tilt)}°`).test(ptAll) && /to the grid/.test(ptAll), (ptAll.match(/Pinrose U\d+[^|]*/) ?? [''])[0].slice(0, 140));
// Alt+drag: the tip turns toward the cursor, snapped to the allowed angles
const alt = await E(() => { const s = __sim, i = s.units.units.length - 1, u = s.units.units[i], f = s.v4.unitFrame(u), V = s.v4; const dir = 47 * Math.PI / 180; return { from: __scr(s.units.pickPoint(i)), to: __scr(V.world(f.wall, f.surf, f.c[0] + Math.cos(dir) * 40, f.c[1] + Math.sin(dir) * 40, 0)), c: f.c }; });
await page.keyboard.down('Alt');
await page.mouse.move(alt.from[0], alt.from[1]); await page.mouse.down();
await page.mouse.move(alt.to[0], alt.to[1], { steps: 8 }); await page.mouse.up();
await page.keyboard.up('Alt');
await page.waitForTimeout(100);
const al = await E(() => __u(__sim.units.units.at(-1)));
const rawDir = await E((p) => { const u = __sim.units.units.at(-1), f = __sim.v4.unitFrame(u), q = __frame(p[0], p[1], f.wall); return Math.atan2(q.y - f.c[1], q.s - f.c[0]) * 180 / Math.PI; }, alt.to);
const nearestA = ALLOWED.reduce((b, x) => (Math.abs(w180(rawDir - x)) < Math.abs(w180(rawDir - b)) ? x : b), ALLOWED[0]);
ok('Alt+drag turns it: the tip points at the cursor, snapped to the nearest allowed angle (centre fixed)', Math.abs(w180(al.a - nearestA)) < 0.01 && Math.abs(al.c[0] - alt.c[0]) <= 0.01 && Math.abs(al.c[1] - alt.c[1]) <= 0.01,
  `cursor at ${rawDir.toFixed(2)}° -> ${al.a}° (type ${al.tilt})`);
await page.keyboard.press('Delete');
await page.waitForTimeout(100);
ok('Delete removes the selected Pinrose', await E(() => __sim.units.units.length === 50));
await page.keyboard.press('Control+z');
ok('Ctrl+Z brings it back', await E(() => __sim.units.units.length === 51));
// drag U21 on its wall by an arbitrary amount: it moves exactly with the cursor (no snap), angle / type unchanged
const dr = await E(() => { const s = __sim, i = s.units.units.findIndex((u) => u.id === 'U21'); const u = s.units.units[i]; s.viewWall(u.wall); const V = s.v4, f = V.unitFrame(u); return { i, from: __scr(s.units.pickPoint(i)), to: __scr(V.world(u.wall, 'wall', f.c[0] + 37.3, f.c[1] + 13.7, 1)), u0: __u(u) }; });
await page.waitForTimeout(200);
const g0 = await E((p) => __frame(p[0], p[1]), dr.from);
await page.mouse.move(dr.from[0], dr.from[1]); await page.mouse.down();
await page.mouse.move((dr.from[0] + dr.to[0]) / 2, (dr.from[1] + dr.to[1]) / 2, { steps: 4 }); await page.mouse.move(dr.to[0], dr.to[1], { steps: 4 }); await page.mouse.up();
await page.waitForTimeout(150);
const g1 = await E((p) => __frame(p[0], p[1]), dr.to);
const dc = await E((i) => { const u = __sim.units.units[i], x = __u(u); return { ...x, chan: __chanDist(x.ref, x.surf, x.c) }; }, dr.i);
const exp = [dr.u0.c[0] + (g1.s - g0.s), dr.u0.c[1] + (g1.y - g0.y)];
ok('drag: the Pinrose moves exactly with the cursor - no snap to a channel or channel centre (≤ 0.02 cm from start + cursor travel)', Math.abs(dc.c[0] - exp[0]) <= 0.02 && Math.abs(dc.c[1] - exp[1]) <= 0.02 && Math.hypot(dc.c[0] - dr.u0.c[0], dc.c[1] - dr.u0.c[1]) > 20,
  `moved ${(dc.c[0] - dr.u0.c[0]).toFixed(2)}, ${(dc.c[1] - dr.u0.c[1]).toFixed(2)} cm (cursor ${(g1.s - g0.s).toFixed(2)}, ${(g1.y - g0.y).toFixed(2)}) · ${dc.chan.toFixed(1)} cm from the nearest channel centre`);
ok('drag keeps its angle and type', Math.abs(w180(dc.a - dr.u0.a)) < 0.01 && dc.tilt === dr.u0.tilt, `${dr.u0.a}° type ${dr.u0.tilt}`);
// arrow keys: 1 cm, Shift 10 cm, in the screen direction
const ar = [];
await page.keyboard.press('ArrowRight'); ar.push(await E((i) => __u(__sim.units.units[i]), dr.i));
await page.keyboard.press('Shift+ArrowUp'); ar.push(await E((i) => __u(__sim.units.units[i]), dr.i));
await page.keyboard.press('ArrowLeft'); await page.keyboard.press('Shift+ArrowDown'); ar.push(await E((i) => __u(__sim.units.units[i]), dr.i));
const sgn = await E((i) => { const s = __sim, u = s.units.units[i], f = s.v4.unitFrame(u), V = s.v4; const a = V.world(f.wall, f.surf, f.c[0], f.c[1]), b = V.world(f.wall, f.surf, f.c[0] + 1, f.c[1]); const e = s.elev.matrixWorld.elements; return Math.sign((b.x - a.x) * e[0] + (b.y - a.y) * e[1] + (b.z - a.z) * e[2]); }, dr.i);
ok('arrow keys nudge: → 1 cm to the right on screen, Shift+↑ 10 cm up, ← + Shift+↓ back exactly', Math.abs(ar[0].c[0] - dc.c[0] - sgn) <= 0.011 && Math.abs(ar[0].c[1] - dc.c[1]) <= 0.011 && Math.abs(ar[1].c[1] - ar[0].c[1] - 10) <= 0.011 && Math.abs(ar[2].c[0] - dc.c[0]) <= 0.011 && Math.abs(ar[2].c[1] - dc.c[1]) <= 0.011,
  ar.map((x) => x.c.map((v) => v.toFixed(2)).join(',')).join(' -> '));
// in the overview the arrows nudge the unit, not the camera
const ov = await E((i) => { const s = __sim; s.setMode('overview'); s.select([i]); return { p: s.persp.position.toArray(), u: __u(s.units.units[i]) }; }, dr.i);
await page.keyboard.press('ArrowUp');
await page.waitForTimeout(250);
const ov2 = await E((i) => ({ p: __sim.persp.position.toArray(), u: __u(__sim.units.units[i]) }), dr.i);
ok('overview: with a Pinrose selected the arrows move the Pinrose (1 cm), the view stays', ov.p.every((v, k) => Math.abs(v - ov2.p[k]) < 1e-6) && Math.abs(Math.hypot(ov2.u.c[0] - ov.u.c[0], ov2.u.c[1] - ov.u.c[1]) - 1) <= 0.011, `unit moved ${Math.hypot(ov2.u.c[0] - ov.u.c[0], ov2.u.c[1] - ov.u.c[1]).toFixed(2)} cm`);
for (let k = 0; k < 6; k++) await page.keyboard.press('Control+z');
ok('Ctrl+Z undoes the nudges and the drag (back to the original place)', await E((u0) => { const x = __u(__sim.units.units.find((u) => u.id === u0.id)); return Math.abs(x.c[0] - u0.c[0]) <= 0.011 && Math.abs(x.c[1] - u0.c[1]) <= 0.011; }, dr.u0));
// drag a wall unit down onto the floor (perspective view): it lands exactly at the cursor, keeps its angle to the grid
const fl = await E(() => {
  const s = __sim, V = s.v4, L = s.units.units.map((u, i) => [u, i]).filter(([u]) => u.wall === 'N-east').sort((a, b) => a[0].h - b[0].h);
  const [u, i] = L[0], f = V.unitFrame(u), w = s.room.pointAt(s.room.wall(u.wall), u.s);
  s.setMode('overview'); s.select([]);
  const p = s.units.worldPosition(i);
  s.persp.position.set(p.x + w.n[0] * 2.4, 1.5, p.z + w.n[1] * 2.4); s.orbit.target.set(p.x + w.n[0] * 0.5, Math.max(0.1, p.y * 0.5), p.z + w.n[1] * 0.5); s.orbit.update();
  s.persp.updateMatrixWorld();
  return { i, id: u.id, u0: __u(u), from: __scr(s.units.pickPoint(i)), to: __scr(V.world(u.wall, 'floor', f.c[0] + 12.4, -48.6, 0)) };
});
await page.waitForTimeout(300);
const gF = await E((p) => __frame(p[0], p[1], 'N-east'), fl.to);
await page.mouse.move(fl.from[0], fl.from[1]); await page.mouse.down();
await page.mouse.move(fl.to[0], fl.to[1], { steps: 10 }); await page.mouse.up();
await page.waitForTimeout(150);
const fd = await E((i) => __u(__sim.units.units[i]), fl.i);
ok('drag across from the wall onto the FLOOR: lands exactly at the cursor (≤ 0.02 cm), same angle to the grid / type', fd.surf === 'floor' && fd.wall === 'FLOOR' && fd.ref === 'N-east' && Math.abs(fd.c[0] - gF.s) <= 0.02 && Math.abs(fd.c[1] - gF.y) <= 0.02 && Math.abs(w180(fd.a - fl.u0.a)) < 0.01 && fd.tilt === fl.u0.tilt,
  `${fl.id}: wall s ${fl.u0.c[0]} h ${fl.u0.c[1]} -> floor s ${fd.c[0]} d ${(-fd.c[1]).toFixed(2)} (cursor s ${gF?.s.toFixed(2)} d ${(-gF?.y).toFixed(2)}) · type ${fd.tilt}`);
await page.screenshot({ path: `${OUT}/08-dragged-onto-floor.png` });
await page.keyboard.press('Control+z');
ok('Ctrl+Z puts it back on the wall', await E((u0) => { const x = __u(__sim.units.units.find((u) => u.id === u0.id)); return x.surf === 'wall' && Math.abs(x.c[0] - u0.c[0]) <= 0.011 && Math.abs(x.c[1] - u0.c[1]) <= 0.011; }, fl.u0));
// ceiling: look up from walking height and add a Pinrose on the ceiling (no channel there)
const ce = await E(() => { const s = __sim; s.setMode('walk'); s.setWalkPose(1000, 500, 30, 70); s.persp.updateMatrixWorld(); const r = s.renderer.domElement.getBoundingClientRect(); return [r.left + r.width / 2 + 23, r.top + r.height / 2 - 17]; });
await page.waitForTimeout(300);
await E(() => __sim.app.v4SetTool('unit'));
const gC = await E((p) => __frame(p[0], p[1]), ce);
await E((p) => __sim.v4Click({ clientX: p[0], clientY: p[1] }), ce);
const cu = await E(() => __u(__sim.units.units.at(-1)));
ok('+ Add Pinrose on the CEILING (looking up): exactly at the clicked point, allowed angle', !!gC && gC.surf === 'ceiling' && cu.surf === 'ceiling' && Math.abs(cu.c[0] - gC.s) <= 0.01 && Math.abs(cu.c[1] - gC.y) <= 0.01 && isAllowed(cu.a), `${JSON.stringify(cu)}`);
await page.screenshot({ path: `${OUT}/08b-pinrose-added-on-ceiling.png` });
await E(() => { __sim.app.v4SetTool(null); __sim.setMode('overview'); });

// ---------------------------------------------------------------- 7. kept per version; Export / Import (exact centres + angles)
const mv = await E(() => { const s = __sim, V = s.v4, u = s.units.units.find((q) => q.id === 'U05'); V.pushUndo(); V.nudge(u, 3.37, -2.71); V.stepAngle(u, 1); s.units.refresh(); s.app.autosave(); return __u(u); });
await E(() => { const V = __sim.v4; V.select(V.lines.find((l) => l.kind === 'c').id); __sim.app.v4RemoveSelected(); V.state.thickW = 3.4; __sim.app.autosave(); });
await page.waitForTimeout(700);
await page.reload();
await boot(); await helpers();
await page.evaluate(() => __sim.openVersion5(false)); // Version 5 keeps its own saved entry (the sim opens on Version 6)
const keep = await E(() => ({ ver: __sim.app.versionName, v5: __sim.v4.v5, n: __sim.v4.lines.length, u: __sim.units.units.length, w: __sim.v4.state.thickW, U05: __u(__sim.units.units.find((q) => q.id === 'U05')) }));
ok('edits kept for Version 5 after reload (226 lines, 52 units, thick 34 mm) and a moved Pinrose keeps its exact place + angle', keep.ver === V5 && keep.v5 && keep.n === 226 && keep.u === 52 && keep.w === 3.4 && Math.abs(keep.U05.c[0] - mv.c[0]) <= 0.01 && Math.abs(keep.U05.c[1] - mv.c[1]) <= 0.01 && Math.abs(w180(keep.U05.a - mv.a)) < 0.01 && keep.U05.tilt === mv.tilt,
  JSON.stringify({ n: keep.n, u: keep.u, U05: keep.U05 }));
await E(() => { __sim.v4.state.thickW = 3; __sim.v4.build(); });
const [dl] = await Promise.all([page.waitForEvent('download'), E(() => __sim.app.v4Export())]);
const ex = JSON.parse(fs.readFileSync(await dl.path(), 'utf8'));
const exU = ex.units.find((u) => u.id === 'U05');
const gaOk = ex.units.every((u) => typeOf(u.grid_angle) === u.tilt);
ok('⬇ Export JSON: version 5, cover v15, placement "centre"; every unit: s / h|d = its centre, rot, tilt (type), grid_angle = type + k·90', ex.version === 5 && ex.cover === 'v15' && ex.placement === 'centre' && ex.types.length === 7 && ex.lines.length === 226 && ex.units.length === 52 && gaOk && ex.units.every((u) => 'rot' in u && 'tilt' in u && 'grid_angle' in u),
  `${dl.suggestedFilename()} · U05 ${JSON.stringify({ s: exU.s, h: exU.h, rot: exU.rot, tilt: exU.tilt, grid_angle: exU.grid_angle })}`);
const before = await E(() => __sim.units.units.map(__u));
await E((t) => __sim.app.v4Import(t), JSON.stringify(ex));
const after = await E(() => __sim.units.units.map(__u));
let dmax = 0, amax = 0, miss = 0;
for (const b of before) { const a = after.find((x) => x.id === b.id); if (!a || a.surf !== b.surf || a.ref !== b.ref || a.tilt !== b.tilt) { miss++; continue; } dmax = Math.max(dmax, Math.abs(a.c[0] - b.c[0]), Math.abs(a.c[1] - b.c[1])); amax = Math.max(amax, Math.abs(w180(a.a - b.a))); }
ok('⬆ Import of that export: every Pinrose back at the same centre (≤ 0.01 cm), angle (≤ 0.01°) and type', miss === 0 && before.length === 52 && dmax <= 0.01 && amax <= 0.01, `max ${dmax.toFixed(4)} cm, ${amax.toFixed(4)}°`);
await E((t) => __sim.app.v4Import(t), JSON.stringify(DATA));
const imp = await E(() => ({ ver: __sim.app.versionName, v5: __sim.v4.v5, n: __sim.v4.lines.length, u: __sim.units.units.length, bad: __sim.v4.checkFree().bad.length }));
ok('⬆ Import JSON (the original grid file) while Version 5 is open -> 227 lines, 50 units at allowed angles, stays Version 5', imp.n === 227 && imp.u === 50 && imp.bad === 0 && imp.v5 && imp.ver === V5, JSON.stringify(imp));

// ---------------------------------------------------------------- 8. other versions still open (unchanged)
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
ok('Version 5 opens again (uncut v15 covers, thick lines, no stubs)', sw.v5.grid && sw.v5.v5 && sw.v5.v15On && sw.v5.stubs === 0 && sw.v5.thick === nDark && sw.v5.units === 50, JSON.stringify(sw.v5));
ok('opening other versions does not overwrite them', sw.v3untouched);

// panel with a Pinrose selected
await E(() => { const s = __sim, i = s.units.units.findIndex((u) => u.id === 'U21'); s.select([i]); __sim.app.onLinesChanged?.(); });
await page.waitForTimeout(200);
const panel = await page.locator('details.sec', { hasText: 'Version 5' }).first();
await panel.screenshot({ path: `${OUT}/09-panel.png` });
ok('no page errors', !logs.some((l) => l.startsWith('pageerror') || l.startsWith('error')), logs.slice(0, 5).join(' | '));
console.log(fails ? `${fails} FAILED` : 'ALL PASS', '· screenshots in', OUT);
await browser.close();
process.exit(fails ? 1 : 0);
