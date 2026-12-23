// Headless check of Version 6 = inner-square grid (artist, Dec 16, on grid_v6_inner.png): the V4 lines + kind 'i' (inner
// squares + their runs to the cell frame) = 587 lines, thick 30x17 for v / h / cv and thin 17x17 for the rest (white),
// 60 Pinroses on the 9 printed v17 types, each one's CHANNEL POINT (where the channel crosses the cover between its
// straight sides) on its 'i' line at the file position, tilted tau to that line, tip on the file's side. Free move, R /
// shift-R through the 9 x 4 states, F, add / delete / undo, kept per version, export / import. + screenshots.
// `npm run dev` first (port 5178), then: node tools/verify_v6.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/v6', import.meta.url).pathname;
const DATA = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v6_inner_square.json', import.meta.url)));
const V6 = 'Version 6 - inner squares (60 Pinroses, 9 angles)';
const V5 = 'Version 5 - v15 units (7 angles) + thick ceiling-grid lines';
const DARK = new Set(['v', 'h', 'cv']);
const TYPES9 = [0, 12, -14, 25, -27, 38, -40, 45, 50];
const EXPECT_COUNTS = { 0: 6, 12: 6, '-14': 8, 25: 5, '-27': 7, 38: 7, '-40': 7, 45: 7, 50: 7 };
const w180 = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
const STATES = TYPES9.flatMap((t) => [0, 90, 180, -90].map((n) => ({ a: w180(n + t), t }))).sort((p, q) => p.a - q.a || p.t - q.t);
const isState = (a, t) => STATES.some((s) => s.t === t && Math.abs(w180(a - s.a)) <= 0.01);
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
// the sim opens on Version 7 since Dec 23: every boot here opens Version 6 (her saved one, else fresh) before the checks
const boot = async () => { await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 40000 }); await page.evaluate(() => __sim.openVersion6(false)); await page.waitForTimeout(900); };
await page.goto(URL0);
await boot();
// fresh start: drop any saved Version 6 so the grid file is what opens
await E(() => { const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}'); for (const k of Object.keys(o)) if (k.startsWith('Version 6')) delete o[k]; localStorage.setItem('pinrose.versions', JSON.stringify(o)); });
await page.reload(); await boot();
const helpers = () => E(() => {
  window.__scr = (p) => {
    const s = __sim, cam = s.app.mode === 'plan' ? s.ortho : s.app.mode === 'wall' ? s.elev : s.persp;
    const v = p.clone().project(cam), r = s.renderer.domElement.getBoundingClientRect();
    return [((v.x + 1) / 2) * r.width + r.left, ((1 - v.y) / 2) * r.height + r.top];
  };
  // a unit's state: channel point p + funnel centre c in its wall's unfolded frame (cm), tip angle (deg), type
  window.__u = (u) => { const V = __sim.v4, f = V.unitFrame(u), p = V.anchorOf(u, f); return { id: u.id, wall: u.wall, ref: f.wall, surf: f.surf, p: p.map((x) => +x.toFixed(4)), c: f.c.map((x) => +x.toFixed(4)), a: +V.unitAngle(u, f).toFixed(4), tilt: u.tilt }; };
  window.__frame = (x, y, hint) => { const s = __sim, h = s.v5Hit(x, y); if (!h) return null; const f = s.v4.frameOfHit(h, hint ?? null); return f && { wall: f.wall, surf: f.surf, s: f.s, y: f.y }; };
  window.__focus = (p, zoom) => { const s = __sim; s.elev.zoom = zoom; const dx = p.x - s.elevCtl.target.x, dy = p.y - s.elevCtl.target.y, dz = p.z - s.elevCtl.target.z; s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elevCtl.target.z += dz; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.position.z += dz; s.elev.updateProjectionMatrix(); s.elevCtl.update(); };
});
await helpers();

// ---------------------------------------------------------------- 1. opens on Version 6
const st = await E(() => {
  const s = __sim, V = s.v4;
  return { ver: s.app.versionName, v6: V.v6, free: V.free, on: V.state.on, sponge: s.sponge.state.on, old: s.grid.profilesVisible, lines: V.lines.length, units: s.units.units.length,
    vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')), stubs: V.stubs.count, v15On: s.units.v15On, set: s.units.coverSet,
    counts: Object.fromEntries(Object.entries(s.units.v15).map(([k, m]) => [k, m.count])), title: document.querySelector('details.sec summary')?.textContent };
});
ok(`opens on "${V6}" (the default is Version 7 since Dec 23)`, st.ver === V6 && st.v6 && st.free && st.on, JSON.stringify({ ver: st.ver }));
ok('sponge grid + older drawn lines hidden (one version drawn)', st.sponge === false && st.old === false);
ok('Versions 1-6 all in the list', ['Version 1 (Eily, 28.11)', 'Version 2 (Eily, 2.12)', 'Version 3 sponge grid', 'Version 4 square grid', V5, V6].every((n) => st.vers.includes(n)), st.vers.join(' | '));
ok('587 lines (all 227 V4 lines + 360 inner-square lines) and 60 Pinroses (54 wall, 6 floor)', st.lines === 587 && st.units === 60 && DATA.lines.length === 587, `${st.lines} lines, ${st.units} units`);
const sameV4 = await E((d) => { const V = __sim.v4, key = (l) => [l.wall, l.kind, l.surf, l.a.s, l.a.h ?? l.a.d, l.b.s, l.b.h ?? l.b.d].join('|'); const have = new Set(V.lines.map(key)); return d.filter((l) => !have.has(key(l))).length; }, DATA.lines);
ok('every line of the file is drawn, at the file coordinates', sameV4 === 0, `${sameV4} missing`);
ok('units drawn with the UNCUT v17 cover by default (60 instances), no stubs', st.v15On && st.set === 'v17' && st.counts.v17 === 60 && st.stubs === 0, JSON.stringify(st.counts));

// ---------------------------------------------------------------- 2. channels: thick / thin / colour + metres
const R = await E(() => {
  const V = __sim.v4, R = V.readout();
  const thick = V.lines.filter((l) => V.isThick(l)), thin = V.lines.filter((l) => !V.isThick(l));
  const m = new __sim.THREE.Matrix4(), sc = new __sim.THREE.Vector3(), c = new __sim.THREE.Color(), dims = { thick: new Set(), thin: new Set() }, cols = {};
  for (let i = 0; i < V.mesh.count; i++) { V.mesh.getMatrixAt(i, m); sc.setFromMatrixScale(m); const l = V.lines[V.instLine[i]]; dims[V.isThick(l) ? 'thick' : 'thin'].add(`${Math.round(sc.y * 1000)}x${Math.round(sc.z * 1000)}`); V.mesh.getColorAt(i, c); (cols[l.kind] ??= new Set()).add(c.getHexString()); }
  return { R, kinds: [...new Set(thick.map((l) => l.kind))].sort(), thinKinds: [...new Set(thin.map((l) => l.kind))].sort(), nThick: thick.length, dims: { thick: [...dims.thick], thin: [...dims.thin] }, cols: Object.fromEntries(Object.entries(cols).map(([k, v]) => [k, [...v]])) };
});
const nDark = DATA.lines.filter((l) => DARK.has(l.kind)).length;
ok(`thick = exactly v / h / cv (${nDark} lines); thin = s, t, f, c, i`, R.nThick === nDark && JSON.stringify(R.kinds) === JSON.stringify(['cv', 'h', 'v']) && JSON.stringify(R.thinKinds) === JSON.stringify(['c', 'f', 'i', 's', 't']), `thick ${R.kinds} · thin ${R.thinKinds}`);
ok('rendered sizes: thick 30 x 17 mm (30 face, 17 deep), thin 17 x 17 mm', JSON.stringify(R.dims.thick) === '["30x17"]' && JSON.stringify(R.dims.thin) === '["17x17"]', JSON.stringify(R.dims));
ok('inner-square lines in the same white as the other thin channels', JSON.stringify(R.cols.i) === JSON.stringify(R.cols.s) && JSON.stringify(R.cols.i) === JSON.stringify(R.cols.f) && R.cols.i.length === 1, JSON.stringify(R.cols));
const lenOf = (l) => { const y = (p) => (l.surf === 'wall' ? p.h : l.surf === 'floor' ? -p.d : 350 + p.d); return Math.hypot(l.b.s - l.a.s, y(l.b) - y(l.a)) / 100; };
const expThin = DATA.lines.filter((l) => !DARK.has(l.kind)).reduce((a, l) => a + lenOf(l), 0), expThick = DATA.lines.filter((l) => DARK.has(l.kind)).reduce((a, l) => a + lenOf(l), 0);
const near = (v, t, tol) => Math.abs(v - t) <= tol;
const bars = (x) => Math.ceil((x * 1.1) / 2 - 1e-9);
ok('metres thin / thick / total = the file (computed here independently)', near(R.R.thin, expThin, 0.01) && near(R.R.thick, expThick, 0.01) && near(R.R.total, expThin + expThick, 0.01),
  `thin ${R.R.thin.toFixed(1)} m (file ${expThin.toFixed(1)}) · thick ${R.R.thick.toFixed(1)} m · total ${R.R.total.toFixed(1)} m · inner squares ${((R.R.byKind.thin['wall i'] ?? 0) + (R.R.byKind.thin['floor i'] ?? 0)).toFixed(1)} m`);
const panelM = await E(() => [...document.querySelectorAll('.readout')].map((x) => x.textContent).join(' | '));
ok('2 m lengths with 10% waste per size in readout + panel', R.R.thinBars === bars(expThin) && R.R.thickBars === bars(expThick) && R.R.totalBars === R.R.thinBars + R.R.thickBars && /thin 17×17/.test(panelM) && /thick 30×17/.test(panelM) && /2 m lengths \(\+10%\)/.test(panelM),
  `thin ${R.R.thinBars} · thick ${R.R.thickBars} · total ${R.R.totalBars} lengths`);

// ---------------------------------------------------------------- 3. the 60 units vs the file
const T = await E(() => __sim.v4.typeCounts(__sim.units.units));
ok('per-type counts 0:6, +12:6, -14:8, +25:5, -27:7, +38:7, -40:7, +45:7, +50:7 (in readout + panel)', T.n === 60 && Object.entries(EXPECT_COUNTS).every(([t, n]) => T.by[t] === n) && /v17 printed type/.test(panelM) && /\+45°/.test(panelM) && /\+50°/.test(panelM), JSON.stringify(T.by));
const G = await E((units) => {
  const s = __sim, V = s.v4, THREE = s.THREE, out = [];
  const D2R = Math.PI / 180, w180 = (a) => ((((a + 180) % 360) + 360) % 360) - 180;
  for (const j of units) {
    const u = s.units.units.find((x) => x.id === j.id); if (!u) { out.push({ id: j.id, miss: true }); continue; }
    const f = V.unitFrame(u), p = V.anchorOf(u, f), surf = j.surf ?? 'wall';
    const jy = surf === 'wall' ? j.h : surf === 'floor' ? -j.d : 350 + j.d;
    // the 'i' lines through the channel point, same wall / surface, direction = j.line
    const on = V.lines.filter((l) => l.kind === 'i' && l.wall === j.wall && l.surf === surf).map((l) => {
      const [A, B] = V.ends(l), L = Math.hypot(B[0] - A[0], B[1] - A[1]), d = [(B[0] - A[0]) / L, (B[1] - A[1]) / L];
      const t = (p[0] - A[0]) * d[0] + (p[1] - A[1]) * d[1], dist = Math.abs((p[0] - A[0]) * d[1] - (p[1] - A[1]) * d[0]);
      return { l, d, t, L, dist, dir: Math.abs(d[0]) > 0.99 ? 'h' : Math.abs(d[1]) > 0.99 ? 'v' : '?' };
    }).filter((x) => x.dist <= 0.02 && x.t >= -0.01 && x.t <= x.L + 0.01);
    const ln = on[0];
    // tilt: tip axis vs the line normal on the tip side
    const a = V.unitAngle(u, f), ax = [Math.cos(a * D2R), Math.sin(a * D2R)];
    const nrm = ln ? [-ln.d[1], ln.d[0]] : [0, 0], side = Math.sign(ax[0] * nrm[0] + ax[1] * nrm[1]) || 1, n2 = [nrm[0] * side, nrm[1] * side];
    const tilt = w180(a - Math.atan2(n2[1], n2[0]) / D2R);
    const tt = j.tip_toward, tipN = surf === 'wall' ? [tt.ds, tt.dh] : [tt.ds, (surf === 'floor' ? -1 : 1) * tt.dd];
    // the printed cover's own notch line (v17 meta, unit frame) carried through the instance matrix: must lie on the line
    const T = V.v17.types[String(u.tilt)], to2 = V.unfolder(u, f), M2 = to2(T.M), D2 = to2([T.M[0] + T.d[0] * 10, T.M[1] + T.d[1] * 10]), E2 = T.ends.map((e) => to2(e.p));
    const cd = [D2[0] - M2[0], D2[1] - M2[1]], cL = Math.hypot(...cd);
    const coverAng = ln ? Math.abs(Math.asin(Math.max(-1, Math.min(1, (cd[0] * ln.d[1] - cd[1] * ln.d[0]) / cL)))) / D2R : 99;
    const endDist = ln ? Math.max(...E2.map((e) => Math.abs((e[0] - ln.l.a.s) * ln.d[1] - (e[1] - V.ends(ln.l)[0][1]) * ln.d[0]))) : 99;
    out.push({ id: j.id, wall: j.wall, surf, tilt: u.tilt, tau: j.tau, dPos: Math.hypot(p[0] - j.s, p[1] - jy), nOn: on.length, lineDir: ln?.dir, jLine: j.line,
      measTilt: +tilt.toFixed(4), tipDot: tipN[0] * ax[0] + tipN[1] * ax[1], tipSideOk: (tipN[0] * n2[0] + tipN[1] * n2[1]) > 0.99, coverAng, endDistMm: endDist * 10 });
  }
  return out;
}, DATA.units);
const miss = G.filter((g) => g.miss).length;
ok('all 60 file units are in the sim (54 wall, 6 floor)', miss === 0 && G.filter((g) => g.surf === 'wall').length === 54 && G.filter((g) => g.surf === 'floor').length === 6);
const dPosMax = Math.max(...G.map((g) => g.dPos));
ok('every unit\'s channel point at its file position (≤ 0.02 cm)', dPosMax <= 0.02, `max ${(dPosMax * 10).toFixed(3)} mm`);
const offLine = G.filter((g) => !g.nOn || g.lineDir !== g.jLine);
ok('every unit\'s channel point ON an \'i\' line (≤ 0.2 mm) running the file\'s way (h / v)', offLine.length === 0, offLine.length ? JSON.stringify(offLine.slice(0, 3)) : `${G.length} units, ${G.reduce((a, g) => a + g.nOn, 0)} line hits`);
const tiltBad = G.filter((g) => Math.abs(g.measTilt - g.tau) > 0.01 || g.tilt !== g.tau);
ok('tilt measured from the geometry = tau to that line (≤ 0.01°) and type = tau', tiltBad.length === 0, tiltBad.length ? JSON.stringify(tiltBad.slice(0, 3)) : `max ${Math.max(...G.map((g) => Math.abs(g.measTilt - g.tau))).toFixed(4)}°`);
const tipBad = G.filter((g) => !g.tipSideOk || g.tipDot <= 0);
ok('tip on the file\'s side of the line (tip_toward)', tipBad.length === 0, tipBad.map((g) => g.id).join(','));
const cvMax = Math.max(...G.map((g) => g.coverAng)), edMax = Math.max(...G.map((g) => g.endDistMm));
ok('the printed v17 cover of each unit has its notch line ALONG the \'i\' line (both channel ends in the notches on it)', cvMax <= 0.02 && edMax <= 0.3, `max ${cvMax.toFixed(4)}° · ends ≤ ${edMax.toFixed(3)} mm off the line`);
const cf = await E(() => __sim.v4.checkFree());
ok('all 60 at one of the 9 x 4 allowed states', cf.n === 60 && cf.bad.length === 0 && cf.maxErrDeg <= 0.01, `max ${cf.maxErrDeg}°`);

// ---------------------------------------------------------------- 4. screenshots
await E(() => { const s = __sim; s.room.setWallTone(0.72); s.setMode('overview'); s.persp.position.set(9.6, 12.5, 17.0); s.orbit.target.set(10.3, 0.3, 5.0); s.orbit.update(); });
await page.waitForTimeout(700);
await page.screenshot({ path: `${OUT}/01-whole-room.png` });
await E(() => { __sim.app.setUnitDots(false); __sim.viewWall('E'); });
await page.waitForTimeout(600);
await page.screenshot({ path: `${OUT}/02-wall-E-front.png` });
// close-up: 2-3 inner squares on wall E (the busiest stretch)
const cl = await E(() => {
  const s = __sim, V = s.v4, us = s.units.units.filter((u) => u.wall === 'E').map((u) => ({ u, p: V.anchorOf(u) }));
  let best = null;
  for (const a of us) { const nb = us.filter((b) => Math.abs(b.p[0] - a.p[0]) < 120 && Math.abs(b.p[1] - a.p[1]) < 60); if (!best || nb.length > best.nb.length) best = { a, nb }; }
  const cx = best.nb.reduce((x, b) => x + b.p[0], 0) / best.nb.length, cy = best.nb.reduce((x, b) => x + b.p[1], 0) / best.nb.length;
  s.viewWall('E'); __focus(V.world('E', 'wall', cx, cy, 0), 5.5);
  return best.nb.map((b) => `${b.u.id} ${b.u.tilt}`);
});
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/03a-closeup-inner-squares.png` });
// the panel checkbox (as she would)
const printedBox = () => E(() => [...document.querySelectorAll('label')].find((l) => l.textContent.includes('printed v17 covers')).querySelector('input').click());
await printedBox();
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/03b-closeup-inner-squares-printed-covers.png` });
const pc = await E(() => Object.fromEntries(Object.entries(__sim.units.v15).filter(([k]) => k.startsWith('v17:')).map(([k, m]) => [k.slice(4), m.count])));
ok('"printed v17 covers" on: each unit drawn with its own type\'s cover (9 meshes incl. +45 / +50, counts = types)', Object.entries(EXPECT_COUNTS).every(([t, n]) => pc[t] === n), JSON.stringify(pc));
// one +45 and one +50 unit up close, printed
for (const [t, name] of [[45, '03c-p45-unit-printed'], [50, '03d-p50-unit-printed']]) {
  await E((t) => { const s = __sim, L = s.units.units.filter((u) => u.tilt === t && u.wall !== 'FLOOR'), u = L.find((x) => x.wall === 'E') ?? L.find((x) => x.wall === 'N-east') ?? L[0]; s.viewWall(u.wall); __focus(s.v4.world(u.wall, 'wall', ...s.v4.anchorOf(u), 0), 11); }, t);
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${OUT}/${name}.png` });
}
await printedBox();
ok('printed covers off again -> uncut v17 shell', await E(() => __sim.units.v15.v17.count === 60 && !__sim.v4.state.printed));
console.log('   close-up units:', cl.join(', '));
// floor units: look down at the E-wall floor spill (3 floor units there)
await E(() => { const s = __sim, fl = s.units.units.filter((u) => u.wall === 'FLOOR' && u.ref === 'E'); const x = fl.reduce((a, u) => a + u.s, 0) / fl.length, y = fl.reduce((a, u) => a + u.h, 0) / fl.length; s.setMode('overview'); s.persp.position.set((x - 230) / 100, 2.3, (y + 20) / 100); s.orbit.target.set(x / 100, 0, y / 100); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/04-floor-units-E.png` });
await E(() => { const s = __sim, fl = s.units.units.filter((u) => u.wall === 'FLOOR'); s.setMode('plan'); s.select(fl.map((u) => s.units.units.indexOf(u))); });
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/05-plan-floor-units-selected.png` });
await E(() => { __sim.select([]); __sim.setMode('overview'); });

// ---------------------------------------------------------------- 5. + Add Pinrose on an inner line, R x 36, Shift+R, F, Alt, drag, delete / undo
await E(() => { const s = __sim, V = s.v4, u = s.units.units.find((x) => x.id === 'U1'); s.viewWall('N-west'); __focus(V.world('N-west', 'wall', 230, 175, 0), 2.6); });
await page.waitForTimeout(300);
await E(() => __sim.app.v4SetTool('unit'));
// a point on an 'i' line with no Pinrose near: the middle of a side that carries none (N-west)
const ap = await E(() => {
  const s = __sim, V = s.v4, us = s.units.units.map((u) => ({ u, p: V.anchorOf(u) })).filter((x) => x.u.wall === 'N-west');
  const l = V.lines.filter((l) => l.kind === 'i' && l.wall === 'N-west' && l.surf === 'wall' && l.a.h === l.b.h).find((l) => { const m = [(l.a.s + l.b.s) / 2, l.a.h]; return us.every((x) => Math.hypot(x.p[0] - m[0], x.p[1] - m[1]) > 15); });
  const m = [(l.a.s + l.b.s) / 2, l.a.h];
  __focus(V.world('N-west', 'wall', m[0], m[1], 0), 6);
  return { id: l.id, m };
});
await page.waitForTimeout(300);
const apxy = await E((m) => __scr(__sim.v4.world('N-west', 'wall', m[0], m[1], 0)), ap.m);
const fr = await E((p) => __frame(p[0], p[1]), apxy);
await page.mouse.click(apxy[0], apxy[1]);
await page.waitForTimeout(150);
const nu = await E(() => { const s = __sim, u = s.units.units.at(-1); return { n: s.units.units.length, u: __u(u), drawn: s.units.v15.v17.userData.idx.slice(0, s.units.v15.v17.count).includes(s.units.units.length - 1) }; });
ok('+ Add Pinrose: its CHANNEL POINT goes exactly where clicked (on the inner-square line, ≤ 0.02 cm), at an allowed state, uncut v17 cover',
  nu.n === 61 && nu.u.ref === 'N-west' && Math.abs(nu.u.p[0] - fr.s) <= 0.02 && Math.abs(nu.u.p[1] - fr.y) <= 0.02 && Math.abs(fr.y - ap.m[1]) < 0.6 && isState(nu.u.a, nu.u.tilt) && nu.drawn,
  `clicked s ${fr.s.toFixed(2)} h ${fr.y.toFixed(2)} (line ${ap.id} at h ${ap.m[1]}) -> channel point ${nu.u.p.join(', ')} · type ${nu.u.tilt}`);
await E(() => __sim.app.v4SetTool(null));
await page.screenshot({ path: `${OUT}/06-pinrose-added-on-inner-line.png` });
const cyc = [];
for (let k = 0; k < 36; k++) { await page.keyboard.press('r'); cyc.push(await E(() => __u(__sim.units.units.at(-1)))); }
const distinct = new Set(cyc.map((x) => `${Math.round(w180(x.a) * 100) / 100}|${x.tilt}`));
const k0 = STATES.findIndex((s) => s.t === nu.u.tilt && Math.abs(w180(s.a - nu.u.a)) < 0.01);
const stepOk = cyc.every((x, i) => { const s = STATES[(k0 + i + 1) % 36]; return x.tilt === s.t && Math.abs(w180(x.a - s.a)) < 0.01; });
ok('R steps through the 36 states (9 types x 4 directions) in order, back to the start', distinct.size === 36 && stepOk && cyc[35].tilt === nu.u.tilt && Math.abs(w180(cyc[35].a - nu.u.a)) < 0.01,
  `types: ${cyc.slice(0, 12).map((x) => x.tilt).join(' ')} …`);
const pivotMax = Math.max(...cyc.map((x) => Math.hypot(x.p[0] - nu.u.p[0], x.p[1] - nu.u.p[1])));
ok('turning keeps the channel point fixed (it stays on its line)', pivotMax <= 0.02, `max ${(pivotMax * 10).toFixed(3)} mm`);
ok('+50° and −40° are both reachable at the same angle (different types)', cyc.some((x) => x.tilt === 50) && cyc.some((x) => x.tilt === -40) && STATES.filter((s) => s.a === 50).length === 2);
await page.keyboard.press('Shift+R');
const sr = await E(() => __u(__sim.units.units.at(-1)));
const ps = STATES[(k0 - 1 + 36) % 36];
ok('Shift+R steps to the previous state', sr.tilt === ps.t && Math.abs(w180(sr.a - ps.a)) < 0.01, `${nu.u.a}°/${nu.u.tilt} -> ${sr.a}°/${sr.tilt}`);
await page.keyboard.press('f');
const ff = await E(() => __u(__sim.units.units.at(-1)));
ok('F flips the tip to the other side of the line: +180°, same type, same channel point', Math.abs(Math.abs(w180(ff.a - sr.a)) - 180) < 0.01 && ff.tilt === sr.tilt && Math.hypot(ff.p[0] - sr.p[0], ff.p[1] - sr.p[1]) <= 0.02, `${sr.a}° -> ${ff.a}°`);
const ptAll = await E(() => [...document.querySelectorAll('.props')].map((x) => x.textContent).join(' | '));
ok('panel shows the selected Pinrose: type, angle to the grid, channel point', /type /.test(ptAll) && /to the grid/.test(ptAll) && /channel point/.test(ptAll), (ptAll.match(/Pinrose U\d+[^|]*/) ?? [''])[0].slice(0, 160));
await page.keyboard.press('Delete');
await page.waitForTimeout(100);
ok('Delete removes the selected Pinrose', await E(() => __sim.units.units.length === 60));
await page.keyboard.press('Control+z');
ok('Ctrl+Z brings it back', await E(() => __sim.units.units.length === 61));
// drag U5-ish (a wall unit on E): moves exactly with the cursor, no snap, keeps angle / type
const dr = await E(() => { const s = __sim, i = s.units.units.findIndex((u) => u.wall === 'E'); const u = s.units.units[i]; s.viewWall('E'); const V = s.v4, f = V.unitFrame(u); __focus(V.world('E', 'wall', f.c[0], f.c[1], 0), 3); return { i, id: u.id }; });
await page.waitForTimeout(300);
const drp = await E((i) => { const s = __sim, u = s.units.units[i], V = s.v4, f = V.unitFrame(u); return { from: __scr(s.units.pickPoint(i)), to: __scr(V.world(u.wall, 'wall', f.c[0] + 23.3, f.c[1] - 11.7, 1)), u0: __u(u) }; }, dr.i);
const g0 = await E((p) => __frame(p[0], p[1]), drp.from);
await page.mouse.move(drp.from[0], drp.from[1]); await page.mouse.down();
await page.mouse.move(drp.to[0], drp.to[1], { steps: 8 }); await page.mouse.up();
await page.waitForTimeout(150);
const g1 = await E((p) => __frame(p[0], p[1]), drp.to);
const dc = await E((i) => __u(__sim.units.units[i]), dr.i);
const exp = [drp.u0.c[0] + (g1.s - g0.s), drp.u0.c[1] + (g1.y - g0.y)];
ok('drag: the Pinrose moves exactly with the cursor, no snap (≤ 0.02 cm), keeps angle + type', Math.abs(dc.c[0] - exp[0]) <= 0.02 && Math.abs(dc.c[1] - exp[1]) <= 0.02 && Math.hypot(dc.c[0] - drp.u0.c[0], dc.c[1] - drp.u0.c[1]) > 15 && Math.abs(w180(dc.a - drp.u0.a)) < 0.01 && dc.tilt === drp.u0.tilt,
  `${dr.id} moved ${(dc.c[0] - drp.u0.c[0]).toFixed(2)}, ${(dc.c[1] - drp.u0.c[1]).toFixed(2)} cm`);
await page.keyboard.press('Control+z');
ok('Ctrl+Z puts it back', await E((u0) => { const x = __u(__sim.units.units.find((u) => u.id === u0.id)); return Math.hypot(x.p[0] - u0.p[0], x.p[1] - u0.p[1]) <= 0.02; }, drp.u0));

// ---------------------------------------------------------------- 6. kept per version; Export / Import
const mv = await E(() => { const s = __sim, V = s.v4, u = s.units.units.find((q) => q.id === 'U7'); V.pushUndo(); V.nudge(u, 3.37, -2.71); V.stepAngle(u, 1); s.units.refresh(); s.app.autosave(); return __u(u); });
await page.waitForTimeout(700);
await page.reload(); await boot(); await helpers();
const keep = await E(() => ({ ver: __sim.app.versionName, v6: __sim.v4.v6, n: __sim.v4.lines.length, u: __sim.units.units.length, U7: __u(__sim.units.units.find((q) => q.id === 'U7')) }));
ok('edits kept for Version 6 after reload (61 units) and a moved + turned Pinrose keeps its exact place, angle, type', keep.ver === V6 && keep.v6 && keep.n === 587 && keep.u === 61 && Math.hypot(keep.U7.p[0] - mv.p[0], keep.U7.p[1] - mv.p[1]) <= 0.02 && Math.abs(w180(keep.U7.a - mv.a)) < 0.01 && keep.U7.tilt === mv.tilt,
  JSON.stringify(keep.U7));
const [dl] = await Promise.all([page.waitForEvent('download'), E(() => __sim.app.v4Export())]);
const ex = JSON.parse(fs.readFileSync(await dl.path(), 'utf8'));
ok('⬇ Export JSON: version 6, cover v17, placement "channel_point", 9 types, units with s/h|d, line, tau, tip_toward (file schema)', ex.version === 6 && ex.cover === 'v17' && ex.placement === 'channel_point' && ex.types.length === 9 && ex.lines.length === 587 && ex.units.length === 61 && ex.units.every((u) => ['line', 'tau', 'tip_toward', 's'].every((k) => k in u)),
  dl.suggestedFilename());
const exSame = DATA.units.filter((j) => j.id !== 'U7').every((j) => { const e = ex.units.find((x) => x.id === j.id); const y = (p) => (p.surf === 'wall' ? p.h : p.d); return e && e.wall === j.wall && e.surf === j.surf && e.line === j.line && e.tau === j.tau && JSON.stringify(e.tip_toward) === JSON.stringify(j.tip_toward) && Math.abs(e.s - j.s) <= 0.02 && Math.abs(y(e) - y(j)) <= 0.02; });
ok('the export of the untouched units = the artist\'s file (wall, point ≤ 0.2 mm, line, tau, tip)', exSame);
const before = await E(() => __sim.units.units.map(__u));
await E((t) => __sim.app.v4Import(t), JSON.stringify(ex));
const after = await E(() => __sim.units.units.map(__u));
let dmax = 0, amax = 0, missI = 0;
for (const b of before) { const a = after.find((x) => x.id === b.id); if (!a || a.surf !== b.surf || a.ref !== b.ref || a.tilt !== b.tilt) { missI++; continue; } dmax = Math.max(dmax, Math.hypot(a.p[0] - b.p[0], a.p[1] - b.p[1])); amax = Math.max(amax, Math.abs(w180(a.a - b.a))); }
ok('⬆ Import of that export: every Pinrose back at the same channel point (≤ 0.02 cm), angle and type', missI === 0 && before.length === 61 && dmax <= 0.02 && amax <= 0.01, `max ${(dmax * 10).toFixed(3)} mm, ${amax.toFixed(4)}°`);
await E((t) => __sim.app.v4Import(t), JSON.stringify(DATA));
const imp = await E(() => ({ ver: __sim.app.versionName, v6: __sim.v4.v6, n: __sim.v4.lines.length, u: __sim.units.units.length, bad: __sim.v4.checkFree().bad.length }));
ok('⬆ Import JSON (the original grid_v6 file) -> 587 lines, 60 units, stays Version 6', imp.n === 587 && imp.u === 60 && imp.bad === 0 && imp.v6 && imp.ver === V6, JSON.stringify(imp));

// ---------------------------------------------------------------- 7. other versions still open
const sw = await E(() => {
  const s = __sim, o = JSON.parse(localStorage.getItem('pinrose.versions'));
  const st = () => ({ grid: s.v4.state.on, ver: s.v4.state.ver, sponge: s.sponge.state.on, units: s.units.units.length, lines: s.v4.lines.length, stubs: s.v4.stubs.count, v15On: s.units.v15On, set: s.units.coverSet, uncut: s.units.v15.uncut.count, nT: Object.keys(s.v4.typeCounts(s.units.units).by).length });
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json); const v3 = st();
  s.app.openVersion('Version 4 square grid', o['Version 4 square grid'].json); const v4 = st();
  s.app.openVersion('Version 5 - v15 units (7 angles) + thick ceiling-grid lines', o['Version 5 - v15 units (7 angles) + thick ceiling-grid lines'].json); const v5 = st();
  const v5bad = s.v4.checkFree().bad.length;
  s.app.openVersion6(false); const v6 = st();
  return { v3, v4, v5, v5bad, v6 };
});
ok('Version 3 opens with the sponge grid only', sw.v3.sponge && !sw.v3.grid, JSON.stringify(sw.v3));
ok('Version 4 still as before (227 lines, stubs, generic cover)', sw.v4.grid && sw.v4.ver === 4 && sw.v4.lines === 227 && sw.v4.stubs > 0 && !sw.v4.v15On, JSON.stringify(sw.v4));
ok('Version 5 still as before (227 lines, uncut v15 cover, 7 types, all at allowed angles)', sw.v5.grid && sw.v5.ver === 5 && sw.v5.lines === 227 && sw.v5.v15On && sw.v5.set === 'v15' && sw.v5.uncut === sw.v5.units && sw.v5.nT === 7 && sw.v5bad === 0, JSON.stringify(sw.v5));
ok('Version 6 opens again from the list', sw.v6.ver === 6 && sw.v6.lines === 587 && sw.v6.set === 'v17' && sw.v6.nT === 9, JSON.stringify(sw.v6));

// panel
await page.waitForTimeout(200);
const panel = await page.locator('details.sec', { hasText: 'Version 6' }).first();
await panel.screenshot({ path: `${OUT}/07-panel.png` });
ok('no page errors', !logs.some((l) => l.startsWith('pageerror') || l.startsWith('error')), logs.slice(0, 5).join(' | '));
console.log(fails ? `${fails} FAILED` : 'ALL PASS', '· screenshots in', OUT);
await browser.close();
process.exit(fails ? 1 : 0);
