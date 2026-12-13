// Headless check of Version 5 (v9 cover: the same square grid as Version 4, 50 Pinroses re-spread, the channel passes
// straight through each unit, continuous tilt |tilt| <= 20) + screenshots.
// `npm run dev` first (port 5178), then: node tools/verify_v5.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/v5', import.meta.url).pathname;
const DATA = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v5_v9units.json', import.meta.url)));
const DATA4 = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v4_square_spill.json', import.meta.url)));
const V5 = 'Version 5 - v9 cover (straight through, up to 20°)';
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
// fresh start: drop any saved Version 5 so the file is what opens
await E(() => { const o = JSON.parse(localStorage.getItem('pinrose.versions') || '{}'); delete o['Version 5 - v9 cover (straight through, up to 20°)']; localStorage.setItem('pinrose.versions', JSON.stringify(o)); });
await page.reload(); await boot();
await E(() => {
  window.__scr = (p) => {
    const s = __sim, cam = s.app.mode === 'plan' ? s.ortho : s.app.mode === 'wall' ? s.elev : s.persp;
    const v = p.clone().project(cam), r = s.renderer.domElement.getBoundingClientRect();
    return [((v.x + 1) / 2) * r.width + r.left, ((1 - v.y) / 2) * r.height + r.top];
  };
  window.__unit = (u) => { const c = __sim.v4.check([u]).units[0]; return { id: u.id, tilt: u.tilt, rot: u.rot, s: u.s, h: u.h, ok: c.ok, line: c.line, real: c.realTilt, band: c.inBand, minEndMm: c.minEndMm }; };
});

// ---------------------------------------------------------------- 1. opens on Version 5
const st = await E(() => {
  const s = __sim, V = s.v4;
  return { ver: s.app.versionName, cont: V.cont, on: V.state.on, sponge: s.sponge.state.on, old: s.grid.profilesVisible, lines: V.lines.length, units: s.units.units.length,
    vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')), stubs: V.stubs.count, title: document.querySelector('details.sec summary')?.textContent,
    sumTitle: [...document.querySelectorAll('details.sec summary')].map((x) => x.textContent).find((t) => t.startsWith('Version 5')) };
});
ok('opens on "Version 5 - v9 cover (straight through, up to 20°)"', st.ver === V5 && st.cont && st.on, JSON.stringify({ ver: st.ver, panel: st.sumTitle }));
ok('sponge grid + older drawn lines hidden (one version drawn)', st.sponge === false && st.old === false);
ok('Versions 1-5 all in the list', ['Version 1 (Eily, 28.11)', 'Version 2 (Eily, 2.12)', 'Version 3 sponge grid', 'Version 4 square grid', V5].every((n) => st.vers.includes(n)), st.vers.join(' | '));
ok('50 units loaded', st.units === 50 && DATA.units.length === 50);
ok('no printed stub boxes on the v9 units', st.stubs === 0, `${st.stubs}`);
const sameLines = await E((L4) => { const x = __sim.v4.exportData(__sim.units.units).lines; let d = 0; L4.forEach((l, i) => { const e = x[i]; const k = l.surf === 'wall' ? 'h' : 'd'; d = Math.max(d, Math.abs(e.a.s - l.a.s), Math.abs(e.b.s - l.b.s), Math.abs(e.a[k] - l.a[k]), Math.abs(e.b[k] - l.b[k])); if (e.wall !== l.wall || e.surf !== l.surf) d = 1e9; }); return { n: x.length, d }; }, DATA4.lines);
ok('227 channel lines = exactly the Version 4 lines', sameLines.n === 227 && sameLines.d <= 0.01 && JSON.stringify(DATA.lines) === JSON.stringify(DATA4.lines), JSON.stringify(sameLines));

// ---------------------------------------------------------------- 2. metres (same as V4)
const R = await E(() => __sim.v4.readout());
const near = (v, t, tol) => Math.abs(v - t) <= tol;
ok('metres same as Version 4: wall ≈ 309.7 / ceiling ≈ 54.1 / floor ≈ 74.5 / total ≈ 438.3', near(R.wall, 309.7, 0.2) && near(R.ceiling, 54.05, 0.2) && near(R.floor, 74.54, 0.2) && near(R.total, 438.3, 0.2),
  `wall ${R.wall.toFixed(1)} · ceiling ${R.ceiling.toFixed(1)} · floor ${R.floor.toFixed(1)} · total ${R.total.toFixed(1)}`);

// ---------------------------------------------------------------- 3. every unit on a channel, through both straight sides of the real cover, inside the v9 band
const C = await E(() => {
  const V = __sim.v4, c = V.check(), S = V.tiltStats(__sim.units.units);
  return { n: c.n, bad: c.bad, minEndMm: c.minEndMm, S, maxReal: Math.max(...c.units.map((u) => Math.abs(u.realTilt))), maxDiff: Math.max(...c.units.map((u) => Math.abs(u.realTilt - u.tilt))),
    outBand: c.units.filter((u) => !u.inBand).map((u) => u.id), surf: c.units.reduce((a, u) => ((a[u.surf] = (a[u.surf] ?? 0) + 1), a), {}),
    sides: __sim.units.coverSides().map(([a, b]) => [a.map((x) => +x.toFixed(2)), b.map((x) => +x.toFixed(2))]) };
});
ok('all 50 units on a channel: the line crosses BOTH straight sides of the real GLB cover outline', C.n === 50 && C.bad.length === 0, `bad: ${C.bad.join(' ') || 'none'} · least side left past the channel ${C.minEndMm} mm`);
ok('…and that line runs inside the v9 band (within ±20° of square to the unit, measured from the geometry)', C.outBand.length === 0 && C.maxReal <= 20.05, `max measured |tilt| ${C.maxReal}°, measured vs stored ≤ ${C.maxDiff.toFixed(3)}°`);
ok('all |tilt| ≤ 20 (stored)', C.S.max <= 20 && C.S.over.length === 0, `min ${C.S.min} max ${C.S.max} mean ${C.S.mean.toFixed(2)}`);
console.log('   units per surface', JSON.stringify(C.surf), '· real cover sides (cm, unit frame)', JSON.stringify(C.sides));
const kinds = await E((dk) => __sim.v4.check().units.filter((u) => dk[u.id] && u.kind !== dk[u.id]).map((u) => `${u.id}:${u.kind}/${dk[u.id]}`), Object.fromEntries(DATA.units.map((u) => [u.id, u.line_kind])));
ok('each unit is on a line of the kind the file names (wall s/t, floor f, ceiling c)', kinds.length === 0, kinds.join(' '));
const rt = await E((D) => {
  const x = __sim.v4.exportData(__sim.units.units);
  let dmax = 0, rmax = 0, tmax = 0, miss = 0;
  for (const u of D.units) {
    const e = x.units.find((q) => q.id === u.id);
    if (!e || e.wall !== u.wall || e.surf !== u.surf) { miss++; continue; }
    const k = u.surf === 'wall' ? 'h' : 'd';
    dmax = Math.max(dmax, Math.abs(e.s - u.s), Math.abs(e[k] - u[k]));
    rmax = Math.max(rmax, Math.abs(((e.rot - u.rot + 540) % 360) - 180));
    tmax = Math.max(tmax, Math.abs(e.tilt - u.tilt));
  }
  return { miss, dmax, rmax, tmax, nl: x.lines.length, nu: x.units.length, cover: x.cover, tilt_max: x.tilt_max, types: 'types' in x };
}, DATA);
ok('Export JSON = the v5 schema (cover v9, tilt_max 20, no types), round trip ≤ 0.01 cm / 0.01°', rt.miss === 0 && rt.dmax <= 0.01 && rt.rmax <= 0.01 && rt.tmax <= 0.01 && rt.nl === 227 && rt.nu === 50 && rt.cover === 'v9' && rt.tilt_max === 20 && !rt.types, JSON.stringify(rt));

// ---------------------------------------------------------------- screenshots of the layout
await E(() => { const s = __sim; s.room.setWallTone(0.72); s.setMode('overview'); s.persp.position.set(9.6, 12.5, 17.0); s.orbit.target.set(10.3, 0.3, 5.0); s.orbit.update(); });
await page.waitForTimeout(600);
await page.screenshot({ path: `${OUT}/01-whole-room.png` });
await E(() => { __sim.app.setUnitDots(false); __sim.viewWall('N-east'); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/02-N-east-front.png` });
// unit close-up straight on: the most tilted unit on N-east, the channel running straight through it
const cu = await E(() => {
  const s = __sim, L = s.units.units.map((u, i) => [u, i]).filter(([u]) => u.wall === 'N-east');
  const [u, i] = L.reduce((b, x) => (Math.abs(x[0].tilt) > Math.abs(b[0].tilt) ? x : b));
  s.viewWall('N-east'); const p = s.units.worldPosition(i);
  s.elev.zoom = 12; const dx = p.x - s.elevCtl.target.x, dy = p.y + 0.05 - s.elevCtl.target.y;
  s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.updateProjectionMatrix(); s.elevCtl.update();
  return { id: u.id, tilt: u.tilt };
});
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/03-unit-closeup.png` });
console.log('   close-up:', JSON.stringify(cu));
// a slanted close-up too (perspective): the channel enters one straight side and leaves the other
await E((id) => {
  const s = __sim, i = s.units.units.findIndex((u) => u.id === id), p = s.units.worldPosition(i);
  s.setMode('overview'); const w = s.room.wall('N-east'), n = w.segs[0].n;
  s.persp.position.set(p.x + n[0] * 0.55 + 0.25, p.y + 0.12, p.z + n[1] * 0.55); s.orbit.target.copy(p); s.orbit.update();
}, cu.id);
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/03b-unit-closeup-angle.png` });
// floor: the spill in front of N-east with the floor units lying on floor channels
await E(() => { const s = __sim; s.setMode('overview'); s.persp.position.set(16.0, 1.5, 2.0); s.orbit.target.set(14.9, 0.0, 0.7); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/04-floor.png` });
// ceiling: standing under a ceiling Pinrose, looking up at it and the ceiling spill channels
await E(() => {
  const s = __sim, u = s.units.units.find((q) => q.id === 'U24') ?? s.units.units.find((q) => q.wall === 'CEIL'), b = s.room.bounds();
  const cx = (b.minX + b.maxX) / 2, cy = (b.minY + b.maxY) / 2, dx = cx - u.s, dy = cy - u.h, L = Math.hypot(dx, dy);
  const ex = u.s + (dx / L) * 170, ey = u.h + (dy / L) * 170; // stand 1.7 m into the room from it
  s.setMode('walk'); s.setWalkPose(ex, ey, (Math.atan2(-(u.s - ex), -(u.h - ey)) * 180) / Math.PI, 55);
});
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/05-ceiling.png` });
await E(() => { __sim.setMode('overview'); });

// ---------------------------------------------------------------- 4. channels: select + Delete + undo, add (all V4 editing kept)
const focus = () => E(() => {
  const s = __sim; s.viewWall('N-east');
  const V = s.v4, c = V.world('N-east', 'wall', 360, 175, 0);
  const dx = c.x - s.elevCtl.target.x, dy = c.y - s.elevCtl.target.y, dz = c.z - s.elevCtl.target.z;
  s.elev.zoom = 2.6; s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elevCtl.target.z += dz;
  s.elev.position.x += dx; s.elev.position.y += dy; s.elev.position.z += dz; s.elev.updateProjectionMatrix(); s.elevCtl.update();
});
await focus();
await page.waitForTimeout(300);
const target = await E(() => { const V = __sim.v4; const l = V.lines.find((x) => x.wall === 'N-east' && x.surf === 'wall' && x.a.s === x.b.s && x.a.s > 300 && x.a.s < 420); return { id: l.id }; });
const off = await E((id) => { const V = __sim.v4, i = V.lines.findIndex((l) => l.id === id); const [A, B] = V.seg3[i]; return __scr(A.clone().lerp(B, 0.3)); }, target.id);
await page.mouse.click(off[0], off[1]);
await page.waitForTimeout(150);
ok('click selects the channel under the cursor', (await E(() => __sim.v4.selected)) === target.id);
await page.keyboard.press('Delete');
await page.waitForTimeout(150);
const afterDel = await E(() => ({ n: __sim.v4.lines.length, R: __sim.v4.readout().total }));
ok('Delete removes it (226 lines, metres drop)', afterDel.n === 226 && afterDel.R < R.total - 1, `${afterDel.n} lines, ${afterDel.R.toFixed(1)} m`);
await page.keyboard.press('Control+z');
await page.waitForTimeout(150);
ok('Ctrl+Z brings it back', await E((id) => __sim.v4.lines.length === 227 && __sim.v4.lines.some((l) => l.id === id), target.id));
await E(() => __sim.app.v4SetTool('channel'));
const pts = await E(() => { const V = __sim.v4, w = 'N-east', S = V.colsS(w); return { a: __scr(V.world(w, 'wall', S[3] + 7, 133, 1)), b: __scr(V.world(w, 'wall', S[5] - 6, 141, 1)), S1: S[3], S2: S[5] }; });
await page.mouse.click(pts.a[0], pts.a[1]); await page.waitForTimeout(80); await page.mouse.click(pts.b[0], pts.b[1]); await page.waitForTimeout(150);
const nl = await E(() => { const V = __sim.v4; return { n: V.lines.length, l: V.lines.at(-1), R: V.readout().total }; });
ok('+ Add channel: a new line, snapped to grid nodes and straight, metres grow', nl.n === 228 && nl.l.a.h === 130 && nl.l.b.h === 130 && Math.abs(nl.l.a.s - pts.S1) < 0.01 && Math.abs(nl.l.b.s - pts.S2) < 0.01 && nl.R > R.total, `${JSON.stringify(nl.l)} · ${nl.R.toFixed(1)} m`);
await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
await page.keyboard.press('Control+z');
ok('Ctrl+Z removes the new channel', await E(() => __sim.v4.lines.length === 227));

// ---------------------------------------------------------------- 5. + Add Pinrose: centred where clicked, tilt 0; R / Alt-R / shift-R; clamp; F; delete / undo
await focus();
await page.waitForTimeout(200);
await E(() => __sim.app.v4SetTool('unit'));
const up = await E(() => {
  const V = __sim.v4;
  const l = V.lines.find((x) => x.wall === 'N-east' && x.surf === 'wall' && x.a.s === x.b.s && x.a.s > 230 && x.a.s < 500 && !__sim.units.units.some((u) => u.wall === 'N-east' && Math.abs(u.s - x.a.s) < 15 && u.h > 120 && u.h < 230));
  const i = V.lines.indexOf(l); const [A, B] = V.seg3[i];
  return { id: l.id, s: l.a.s, xy: __scr(A.clone().lerp(B, 0.5)), hMid: (l.a.h + l.b.h) / 2 };
});
await page.mouse.click(up.xy[0], up.xy[1]);
await page.waitForTimeout(150);
const nu = await E(() => { const s = __sim, u = s.units.units.at(-1), V = s.v4, f = V.unitFrame(u); return { n: s.units.units.length, u: __unit(u), foot: [f.c[0] + f.ax[0] * 7, f.c[1] + f.ax[1] * 7] }; });
ok('+ Add Pinrose: click a channel -> a unit centred THERE (crossing at the click point), tilt 0, on that channel', nu.n === 51 && nu.u.tilt === 0 && nu.u.ok && nu.u.line === up.id && Math.abs(nu.foot[0] - up.s) < 0.05 && Math.abs(nu.foot[1] - up.hMid) < 3,
  `${nu.u.id} tilt ${nu.u.tilt} on ${nu.u.line}, crossing at s ${nu.foot[0].toFixed(2)} h ${nu.foot[1].toFixed(1)} (clicked s ${up.s}, h ${up.hMid})`);
await E(() => __sim.app.v4SetTool(null));
const steps = [];
for (const key of ['r', 'r', 'r', 'Alt+r', 'Shift+R', 'Alt+Shift+R', 'Alt+r', 'Alt+r', 'Alt+r', 'Alt+r', 'Alt+r', 'f']) {
  await page.keyboard.press(key);
  await page.waitForTimeout(50);
  steps.push(await E(() => __unit(__sim.units.units.at(-1))));
}
const tl = steps.map((x) => x.tilt);
ok('R ×3 = +3°, Alt+R = +5° (8°), shift-R = −1° (7°), Alt+shift-R = −5° (2°)', tl[0] === 1 && tl[1] === 2 && tl[2] === 3 && tl[3] === 8 && tl[4] === 7 && tl[5] === 2, tl.slice(0, 6).join(' → '));
ok('clamped at +20° (Alt+R ×5 from 2° stops at 20)', tl[6] === 7 && tl[10] === 20 && tl[9] === 20, tl.slice(6, 11).join(' → '));
ok('every step stays on the same channel, inside the band, measured tilt = shown tilt', steps.every((x) => x.ok && x.band && x.line === up.id && Math.abs(x.real - x.tilt) < 0.05), JSON.stringify(steps.map((x) => [x.tilt, x.real])));
ok('F flips the tip to the other side (same tilt, still on the channel)', steps[11].tilt === steps[10].tilt && Math.abs(((steps[11].rot - steps[10].rot + 540) % 360) - 180) > 140 && steps[11].ok && steps[11].line === up.id, JSON.stringify(steps[11]));
for (let k = 0; k < 8; k++) await page.keyboard.press('Shift+R');
await page.keyboard.press('Shift+R'); await page.waitForTimeout(60);
await E(() => { const s = __sim; for (let k = 0; k < 10; k++) s.app.v4Rotate(-1, true); });
const neg = await E(() => __unit(__sim.units.units.at(-1)));
ok('clamped at −20° too', neg.tilt === -20 && neg.ok, JSON.stringify(neg));
await E(() => { const s = __sim; s.app.v4Rotate(1, true); s.app.v4Rotate(1, true); s.app.v4Rotate(1); s.app.v4Rotate(1); }); // -> -8
await page.waitForTimeout(100);
// screenshot: the added Pinrose (selected) on its channel
await E(() => { const s = __sim, i = s.units.units.length - 1, p = s.units.worldPosition(i); s.elev.zoom = 8; const dx = p.x - s.elevCtl.target.x, dy = p.y - s.elevCtl.target.y; s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.updateProjectionMatrix(); s.elevCtl.update(); });
await page.waitForTimeout(300);
await page.screenshot({ path: `${OUT}/06-pinrose-added-tilted.png` });
await page.keyboard.press('Delete');
await page.waitForTimeout(100);
ok('Delete removes the selected Pinrose', await E(() => __sim.units.units.length === 50));
await page.keyboard.press('Control+z');
ok('Ctrl+Z brings it back', await E(() => __sim.units.units.length === 51));
// a unit beyond ±20 (e.g. from an edited import) gets the warning badge
await E(() => { const u = __sim.units.units.at(-1); window.__t0 = u.tilt; u.tilt = 27; });
await E(() => { __sim.select([__sim.units.units.length - 1]); });
await page.waitForTimeout(100);
const bt = await E(() => [...document.querySelectorAll('.warn.badge')].map((x) => x.textContent).join(' | '));
ok('warning badge on a unit beyond ±20°', /beyond ±20°/.test(bt) && bt.includes(await E(() => __sim.units.units.at(-1).id)), bt);
await E(() => { __sim.units.units.at(-1).tilt = window.__t0; __sim.select([]); });
// drag: slides along the channel, keeps its tilt, stays on a channel
const dr = await E(() => {
  const s = __sim, i = s.units.units.findIndex((u) => u.id === 'U21'); const u = s.units.units[i]; s.viewWall(u.wall);
  const p = s.units.pickPoint(i); const V = s.v4; const f = V.unitFrame(u); const c = V.check([u]).units[0]; const l = V.lineById(c.line);
  const [a, b] = V.ends(l), L = Math.hypot(b[0] - a[0], b[1] - a[1]), dv = [(b[0] - a[0]) / L, (b[1] - a[1]) / L];
  const foot = [f.c[0] + f.ax[0] * 7, f.c[1] + f.ax[1] * 7];
  const to = [foot[0] + dv[0] * 22, foot[1] + dv[1] * 22];
  return { i, line: c.line, tilt: u.tilt, from: __scr(p), to: __scr(V.world(u.wall, l.surf, to[0], to[1], 1)), foot };
});
await page.waitForTimeout(200);
await page.mouse.move(dr.from[0], dr.from[1]); await page.mouse.down();
await page.mouse.move((dr.from[0] + dr.to[0]) / 2, (dr.from[1] + dr.to[1]) / 2, { steps: 4 }); await page.mouse.move(dr.to[0], dr.to[1], { steps: 4 }); await page.mouse.up();
await page.waitForTimeout(150);
const dc = await E((i) => { const s = __sim, u = s.units.units[i], f = s.v4.unitFrame(u); return { ...__unit(u), foot: [f.c[0] + f.ax[0] * 7, f.c[1] + f.ax[1] * 7] }; }, dr.i);
const moved = Math.hypot(dc.foot[0] - dr.foot[0], dc.foot[1] - dr.foot[1]);
ok('drag: the Pinrose slides along its channel (continuous), keeps its tilt, stays on the channel', dc.ok && dc.line === dr.line && Math.abs(dc.tilt - dr.tilt) < 0.01 && moved > 5, `${dc.id} on ${dc.line}, tilt ${dr.tilt} -> ${dc.tilt}, moved ${moved.toFixed(1)} cm`);
await page.keyboard.press('Control+z');
ok('Ctrl+Z undoes the drag', await E(() => __sim.v4.check().bad.length === 0 && __sim.units.units.length === 51));
await E(() => { const s = __sim; s.select([s.units.units.length - 1]); s.app.v4RemoveUnits(); s.select([]); });

// ---------------------------------------------------------------- 6. kept per version; Export / Import
await E(() => { const V = __sim.v4; V.select(V.lines.find((l) => l.kind === 'c').id); __sim.app.v4RemoveSelected(); });
await page.waitForTimeout(700);
await page.reload();
await boot();
const keep = await E(() => ({ ver: __sim.app.versionName, cont: __sim.v4.cont, n: __sim.v4.lines.length, u: __sim.units.units.length }));
ok('an edit is kept for Version 5 (after reload it opens on V5: 226 lines, 50 units)', keep.ver === V5 && keep.cont && keep.n === 226 && keep.u === 50, JSON.stringify(keep));
const [dl] = await Promise.all([page.waitForEvent('download'), E(() => __sim.app.v4Export())]);
const exp = JSON.parse(fs.readFileSync(await dl.path(), 'utf8'));
ok('⬇ Export JSON downloads the v5 schema', exp.cover === 'v9' && exp.tilt_max === 20 && !exp.types && exp.lines.length === 226 && exp.units.length === 50 && exp.units.every((u) => Math.abs(u.tilt) <= 20), `${dl.suggestedFilename()} · ${exp.lines.length} lines · ${exp.units.length} units`);
await E((t) => __sim.app.v4Import(t), JSON.stringify(DATA));
const imp = await E(() => ({ ver: __sim.app.versionName, cont: __sim.v4.cont, n: __sim.v4.lines.length, u: __sim.units.units.length, bad: __sim.v4.check().bad.length }));
ok('⬆ Import JSON (the original v5 file) -> 227 lines, 50 units, all on a channel, still Version 5', imp.n === 227 && imp.u === 50 && imp.bad === 0 && imp.cont && imp.ver === V5, JSON.stringify(imp));

// ---------------------------------------------------------------- 7. other versions still open, never two on top of each other
const sw = await E(() => {
  const s = __sim, o = JSON.parse(localStorage.getItem('pinrose.versions'));
  const st = () => ({ grid: s.v4.state.on, cont: s.v4.cont, sponge: s.sponge.state.on, units: s.units.units.length, stubs: s.v4.stubs.count });
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json); const v3 = st();
  s.app.openVersion('Version 2 (Eily, 2.12)', o['Version 2 (Eily, 2.12)'].json); const v2 = st();
  s.app.openVersion('Version 1 (Eily, 28.11)', o['Version 1 (Eily, 28.11)'].json); const v1 = st();
  s.app.openVersion('Version 4 square grid', o['Version 4 square grid'].json); const v4 = st();
  const v4types = s.v4.typeCounts(s.units.units).n, v4bad = s.v4.check().bad.length;
  const o2 = JSON.parse(localStorage.getItem('pinrose.versions'));
  s.app.openVersion('Version 5 - v9 cover (straight through, up to 20°)', o2['Version 5 - v9 cover (straight through, up to 20°)'].json); const v5 = st();
  return { v1, v2, v3, v4, v5, v4types, v4bad, v3untouched: o2['Version 3 sponge grid'].json === o['Version 3 sponge grid'].json };
});
ok('Version 3 opens with the sponge grid only', sw.v3.sponge && !sw.v3.grid, JSON.stringify(sw.v3));
ok('Versions 1 / 2 open without the square grid', !sw.v1.grid && !sw.v2.grid, JSON.stringify({ v1: sw.v1, v2: sw.v2 }));
ok('Version 4 still opens as before (7 types, printed stubs, all on a channel)', sw.v4.grid && !sw.v4.cont && sw.v4.stubs === 100 && sw.v4types === 50 && sw.v4bad === 0, JSON.stringify(sw.v4));
ok('Version 5 opens again (continuous, no stubs)', sw.v5.grid && sw.v5.cont && sw.v5.stubs === 0 && sw.v5.units === 50, JSON.stringify(sw.v5));
ok('opening other versions does not overwrite them', sw.v3untouched);

// panel crop
await page.waitForTimeout(200);
const panel = await page.locator('details.sec', { hasText: 'Version 5' }).first();
await panel.screenshot({ path: `${OUT}/07-panel.png` });
ok('no page errors', !logs.some((l) => l.startsWith('pageerror') || l.startsWith('error')), logs.slice(0, 5).join(' | '));
console.log(fails ? `${fails} FAILED` : 'ALL PASS', '· screenshots in', OUT);
await browser.close();
process.exit(fails ? 1 : 0);
