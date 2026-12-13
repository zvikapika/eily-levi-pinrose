// Headless check of Version 4 (square grid + floor / ceiling spill, 50 Pinroses on 7 printed types) + screenshots.
// `npm run dev` first (port 5178), then: node tools/verify_v4.mjs [outDir]
import { chromium } from 'playwright-core';
import fs from 'node:fs';
const OUT = process.argv[2] || new URL('../docs/v4', import.meta.url).pathname;
const DATA = JSON.parse(fs.readFileSync(new URL('./grid_ref/grid_v4_square_spill.json', import.meta.url)));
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
const boot = async () => { await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 30000 }); await page.waitForTimeout(700); };
await page.goto(URL0);
await boot();
// the sim opens on Version 5 since round 9: open Version 4 fresh from its grid file
await E(() => __sim.openVersion4(true));
await page.waitForTimeout(500);
// world point -> screen pixel with the active camera
await E(() => {
  window.__scr = (p) => {
    const s = __sim, cam = s.app.mode === 'plan' ? s.ortho : s.app.mode === 'wall' ? s.elev : s.persp;
    const v = p.clone().project(cam), r = s.renderer.domElement.getBoundingClientRect();
    return [((v.x + 1) / 2) * r.width + r.left, ((1 - v.y) / 2) * r.height + r.top];
  };
  window.__lineMid = (id) => { const V = __sim.v4, i = V.lines.findIndex((l) => l.id === id); return V.seg3[i][0].clone().add(V.seg3[i][1]).multiplyScalar(0.5); };
});

// ---------------------------------------------------------------- 1. opens on Version 4
const st = await E(() => {
  const s = __sim, V = s.v4;
  return { ver: s.app.versionName, on: V.state.on, sponge: s.sponge.state.on, old: s.grid.profilesVisible, lines: V.lines.length, units: s.units.units.length,
    v4units: s.units.units.filter((u) => V.isV4Unit(u)).length, vers: Object.keys(JSON.parse(localStorage.getItem('pinrose.versions') || '{}')),
    kinds: V.lines.reduce((a, l) => ((a[l.kind] = (a[l.kind] ?? 0) + 1), a), {}), mesh: V.mesh.count, stubs: V.stubs.count };
});
ok('opens Version 4 square grid (Versions list / Open Version 4)', st.ver === 'Version 4 square grid' && st.on, JSON.stringify({ ver: st.ver }));
ok('sponge grid + older drawn lines hidden (one version drawn)', st.sponge === false && st.old === false);
ok('227 channel lines loaded', st.lines === 227 && st.lines === DATA.lines.length, `${st.lines} lines, ${st.mesh} rendered boxes, kinds ${JSON.stringify(st.kinds)}`);
ok('50 units loaded, all Version 4 units', st.units === 50 && st.v4units === 50);
ok('Versions 1 / 2 / 3 / 4 listed', ['Version 1 (Eily, 28.11)', 'Version 2 (Eily, 2.12)', 'Version 3 sponge grid', 'Version 4 square grid'].every((n) => st.vers.includes(n)), st.vers.join(' | '));
ok('printed stubs: 2 per unit', st.stubs === 100, `${st.stubs}`);

// ---------------------------------------------------------------- 2. metres
const R = await E(() => __sim.v4.readout());
const near = (v, t, tol) => Math.abs(v - t) <= tol;
ok('metres: wall ≈ 309', near(R.wall, 309, 2), R.wall.toFixed(2));
ok('metres: ceiling ≈ 54', near(R.ceiling, 54, 1), R.ceiling.toFixed(2));
ok('metres: floor ≈ 75', near(R.floor, 75, 1), R.floor.toFixed(2));
ok('metres: total ≈ 438', near(R.total, 438, 2), R.total.toFixed(2));

// ---------------------------------------------------------------- 3. every unit on a channel (real GLB outline)
const C = await E(() => {
  const V = __sim.v4, c = V.check();
  const by = {};
  for (const u of c.units) { const k = `${u.surf} ${u.tilt}`; by[k] ??= { n: 0, minEndMm: 99 }; by[k].n++; by[k].minEndMm = Math.min(by[k].minEndMm, u.minEndMm); }
  const sides = __sim.units.coverSides();
  return { n: c.n, bad: c.bad, minEndMm: c.minEndMm, by, types: V.typeCounts(__sim.units.units),
    surf: c.units.reduce((a, u) => ((a[u.surf] = (a[u.surf] ?? 0) + 1), a), {}), sides: sides.map(([a, b]) => [a.map((x) => +x.toFixed(2)), b.map((x) => +x.toFixed(2))]) };
});
ok('all 50 units sit on a channel: the line crosses BOTH straight sides of the real GLB cover outline', C.n === 50 && C.bad.length === 0, `bad: ${C.bad.join(' ') || 'none'} · least side left past a crossing ${C.minEndMm} mm`);
const want = DATA.units.reduce((a, u) => ((a[u.tilt] = (a[u.tilt] ?? 0) + 1), a), {});
ok('count per printed type = the grid file', Object.entries(want).every(([t, n]) => C.types.by[t] === n) && C.types.n === 50, JSON.stringify(C.types.by));
console.log('   units per surface', JSON.stringify(C.surf), '· real cover sides (cm, unit frame)', JSON.stringify(C.sides));
console.log('   per surface / type: n, least mm of side past the channel centre', JSON.stringify(C.by));
// the line each unit sits on is of the kind the grid file says (s/t on the walls, f floor, c ceiling)
const kinds = await E((dk) => __sim.v4.check().units.filter((u) => dk[u.id] && u.kind !== dk[u.id]).map((u) => `${u.id}:${u.kind}/${dk[u.id]}`), Object.fromEntries(DATA.units.map((u) => [u.id, u.line_kind])));
ok('each unit is on a line of the kind the file names (wall s/t, floor f, ceiling c)', kinds.length === 0, kinds.join(' '));
// round trip: export -> same coordinates as the input file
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
  let lmax = 0;
  D.lines.forEach((l, i) => { const e = x.lines[i]; const k = l.surf === 'wall' ? 'h' : 'd'; lmax = Math.max(lmax, Math.abs(e.a.s - l.a.s), Math.abs(e.b.s - l.b.s), Math.abs(e.a[k] - l.a[k]), Math.abs(e.b[k] - l.b[k])); });
  return { miss, dmax, rmax, lmax, nl: x.lines.length, nu: x.units.length, keys: Object.keys(x), ukeys: Object.keys(x.units[0]), lkeys: Object.keys(x.lines[0]) };
}, DATA);
ok('Export JSON = the input schema, round trip exact (units ≤ 0.01 cm / 0.01°, lines ≤ 0.01 cm)', rt.miss === 0 && rt.dmax <= 0.01 && rt.rmax <= 0.01 && rt.lmax <= 0.01 && rt.nl === 227 && rt.nu === 50, JSON.stringify(rt));

// ---------------------------------------------------------------- screenshots of the layout
await E(() => { const s = __sim; s.room.setWallTone(0.72); s.setMode('overview'); s.persp.position.set(9.6, 12.5, 17.0); s.orbit.target.set(10.3, 0.3, 5.0); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/01-whole-room.png` });
await E(() => { __sim.app.setUnitDots(false); __sim.viewWall('N-east'); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/02-N-east-front.png` });
// floor corner: the spill onto the floor in front of N-east, floor unit U25 lying on a floor channel
await E(() => { const s = __sim; s.setMode('overview'); s.persp.position.set(16.0, 1.5, 2.0); s.orbit.target.set(14.9, 0.0, 0.7); s.orbit.update(); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/03-floor-corner.png` });
// ceiling spill: walking under N-east, looking up at the ceiling channels and ceiling unit U24
await E(() => { const s = __sim; s.setMode('walk'); s.setWalkPose(1460, 235, 8, 50); });
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/04-ceiling-spill.png` });
await E(() => { __sim.setMode('overview'); });
// unit close-up straight on: the channel through the unit at its type angle + the printed stubs
await E(() => {
  const s = __sim, i = s.units.units.findIndex((u) => u.wall === 'N-east' && u.tilt === -40);
  s.viewWall('N-east'); const p = s.units.worldPosition(i);
  s.elev.zoom = 12; const dx = p.x - s.elevCtl.target.x, dy = p.y + 0.05 - s.elevCtl.target.y;
  s.elevCtl.target.x += dx; s.elevCtl.target.y += dy; s.elev.position.x += dx; s.elev.position.y += dy; s.elev.updateProjectionMatrix(); s.elevCtl.update();
});
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/06-unit-closeup-stubs.png` });

// ---------------------------------------------------------------- 4. select + remove a channel (real clicks), undo
// wall view of N-east, zoomed on the middle third (s 200..520) so the edits can be seen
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
// click a bit off the middle of the line (between units)
const off = await E((id) => { const V = __sim.v4, i = V.lines.findIndex((l) => l.id === id); const [A, B] = V.seg3[i]; return __scr(A.clone().lerp(B, 0.3)); }, target.id);
await page.mouse.click(off[0], off[1]);
await page.waitForTimeout(150);
const sel = await E(() => __sim.v4.selected);
ok('click selects the channel under the cursor (highlighted)', sel === target.id, `${sel} vs ${target.id}`);
await page.screenshot({ path: `${OUT}/05a-channel-selected.png` });
await page.keyboard.press('Delete');
await page.waitForTimeout(150);
const afterDel = await E(() => ({ n: __sim.v4.lines.length, gone: !__sim.v4.lines.some((l) => l.id === __sim.v4.selected), R: __sim.v4.readout().total, off: __sim.v4.check().bad }));
ok('Delete removes it (226 lines, metres drop; the Pinroses that sat on it are flagged off-channel)', afterDel.n === 226 && afterDel.R < R.total - 1, `${afterDel.n} lines, ${afterDel.R.toFixed(1)} m, off-channel now: ${afterDel.off.join(' ') || 'none'}`);
await page.screenshot({ path: `${OUT}/05b-channel-removed.png` });
await page.keyboard.press('Control+z');
await page.waitForTimeout(150);
ok('Ctrl+Z brings it back', await E((id) => __sim.v4.lines.length === 227 && __sim.v4.lines.some((l) => l.id === id), target.id));
// the button removes too
await E((id) => { __sim.v4.select(id); __sim.app.v4RemoveSelected(); }, target.id);
ok('"Remove channel" button removes the selected channel', await E(() => __sim.v4.lines.length === 226));
await page.keyboard.press('Control+z');

// ---------------------------------------------------------------- 5. + Add channel: two clicks, snapped to the 90 cm squares, straight
await E(() => __sim.app.v4SetTool('channel'));
const pts = await E(() => {
  const V = __sim.v4, w = 'N-east';
  // two points near (but not on) nodes: s ~ S1+7, h 133 -> s ~ S2-6, h 141 (should snap to h 130 and the columns)
  const S = V.colsS(w), s1 = S[3] + 7, s2 = S[5] - 6;
  return { a: __scr(V.world(w, 'wall', s1, 133, 1)), b: __scr(V.world(w, 'wall', s2, 141, 1)), S1: S[3], S2: S[5] };
});
await page.mouse.move(pts.a[0], pts.a[1]); await page.mouse.down(); await page.mouse.up();
await page.mouse.move(pts.b[0], pts.b[1]);
await page.waitForTimeout(200);
await page.screenshot({ path: `${OUT}/05c-adding-channel-preview.png` });
await page.mouse.down(); await page.mouse.up();
await page.waitForTimeout(150);
await page.screenshot({ path: `${OUT}/05d-channel-added.png` });
const nl = await E(() => { const V = __sim.v4; return { n: V.lines.length, l: V.lines.at(-1) }; });
ok('+ Add channel: a new line, snapped to grid nodes and straight', nl.n === 228 && nl.l.wall === 'N-east' && nl.l.a.h === 130 && nl.l.b.h === 130 && Math.abs(nl.l.a.s - pts.S1) < 0.01 && Math.abs(nl.l.b.s - pts.S2) < 0.01, JSON.stringify(nl.l));
await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
// floor: two clicks on the floor in front of N-east -> one floor line in N-east's frame, on the spill rows
await E(() => __sim.setMode('overview'));
await E(() => { const s = __sim; s.persp.position.set(13.0, 5.0, 6.0); s.orbit.target.set(13.0, 0, 1.5); s.orbit.update(); s.app.v4SetTool('channel'); });
await page.waitForTimeout(200);
const fp = await E(() => { const V = __sim.v4, S = V.colsS('N-east'); return { a: __scr(V.world('N-east', 'floor', S[4] + 4, -137, 0)), b: __scr(V.world('N-east', 'floor', S[6] - 3, -146, 0)), S4: S[4], S6: S[6] }; });
await page.mouse.click(fp.a[0], fp.a[1]); await page.waitForTimeout(80); await page.mouse.click(fp.b[0], fp.b[1]); await page.waitForTimeout(150);
const fl = await E(() => __sim.v4.lines.at(-1));
ok('+ Add channel on the floor: spill row d = 140, snapped columns', fl.surf === 'floor' && fl.wall === 'N-east' && fl.a.d === 140 && fl.b.d === 140 && Math.abs(fl.a.s - fp.S4) < 0.01 && Math.abs(fl.b.s - fp.S6) < 0.01, JSON.stringify(fl));
await page.keyboard.press('Escape');
// ceiling: "Clicks go to" = ceiling
await E(() => { const s = __sim; s.app.v4Surf = 'ceiling'; s.app.v4Start = null; s.persp.position.set(13.0, 6.5, 8.5); s.orbit.target.set(13.0, 1.5, 1.0); s.orbit.update(); });
await page.waitForTimeout(150);
const cp = await E(() => { const V = __sim.v4, S = V.colsS('N-east'), c = S.reduce((b, x) => (Math.abs(x - 440) < Math.abs(b - 440) ? x : b)); return { a: __scr(V.world('N-east', 'ceiling', c, 350 + 47, 0)), b: __scr(V.world('N-east', 'ceiling', c + 3, 350 + 82, 0)), S2: c }; });
await page.mouse.click(cp.a[0], cp.a[1]); await page.waitForTimeout(80); await page.mouse.click(cp.b[0], cp.b[1]); await page.waitForTimeout(150);
const cl = await E(() => __sim.v4.lines.at(-1));
ok('+ Add channel on the ceiling: vertical in the wall frame, rows d 50 -> 80 (to the ceiling grid)', cl.surf === 'ceiling' && cl.a.d === 50 && cl.b.d === 80 && Math.abs(cl.a.s - cp.S2) < 0.01 && cl.a.s === cl.b.s, JSON.stringify(cl));
await E(() => { __sim.app.v4Surf = 'auto'; __sim.app.v4SetTool(null); });
const R2 = await E(() => __sim.v4.readout());
ok('live metres follow (wall / floor / ceiling all grew)', R2.wall > R.wall && R2.floor > R.floor && R2.ceiling > R.ceiling, `wall ${R2.wall.toFixed(1)} floor ${R2.floor.toFixed(1)} ceiling ${R2.ceiling.toFixed(1)} total ${R2.total.toFixed(1)}`);
for (let k = 0; k < 3; k++) await page.keyboard.press('Control+z');
ok('3 × Ctrl+Z removes the three new channels', await E(() => __sim.v4.lines.length === 227));

// ---------------------------------------------------------------- 6. + Add Pinrose, R / shift-R, F, remove, undo
await focus();
await page.waitForTimeout(200);
await E(() => __sim.app.v4SetTool('unit'));
const up = await E(() => { const V = __sim.v4; const l = V.lines.find((x) => x.wall === 'N-east' && x.surf === 'wall' && x.a.s === x.b.s && x.a.s > 230 && x.a.s < 500 && !__sim.units.units.some((u) => u.wall === 'N-east' && Math.abs(u.s - x.a.s) < 12 && u.h > 130 && u.h < 220)); const i = V.lines.indexOf(l); const [A, B] = V.seg3[i]; return { id: l.id, xy: __scr(A.clone().lerp(B, 0.5)) }; });
await page.mouse.click(up.xy[0], up.xy[1]);
await page.waitForTimeout(150);
const nu = await E(() => { const s = __sim, u = s.units.units.at(-1); const c = s.v4.check([u]).units[0]; return { n: s.units.units.length, u: { ...u }, c, sel: [...s.units.selected] }; });
ok('+ Add Pinrose: click a channel -> a unit centred on that piece, one of the 7 types, on the channel', nu.n === 51 && [0, 12, -14, 25, -27, 38, -40].includes(nu.u.tilt) && nu.c.ok && nu.c.line === up.id, `${nu.u.id} type ${nu.u.tilt} on ${nu.c.line} (${nu.c.minEndMm} mm)`);
await E(() => __sim.app.v4SetTool(null));
const steps = [];
for (const key of ['r', 'r', 'Shift+R', 'f']) {
  await page.keyboard.press(key);
  await page.waitForTimeout(60);
  steps.push(await E(() => { const s = __sim, u = s.units.units.at(-1); const c = s.v4.check([u]).units[0]; return { tilt: u.tilt, rot: u.rot, ok: c.ok, line: c.line }; }));
}
const T = [-40, -27, -14, 0, 12, 25, 38], k0 = T.indexOf(nu.u.tilt);
ok('R / shift-R step through the 7 types about the same crossing (stays on the channel)', steps[0].tilt === T[(k0 + 1) % 7] && steps[1].tilt === T[(k0 + 2) % 7] && steps[2].tilt === T[(k0 + 1) % 7] && steps.slice(0, 3).every((x) => x.ok && x.line === up.id), JSON.stringify(steps.slice(0, 3)));
ok('F flips the tip to the other side (same type, still on the channel)', steps[3].tilt === steps[2].tilt && Math.abs(((steps[3].rot - steps[2].rot + 540) % 360) - 180) > 170 && steps[3].ok && steps[3].line === up.id, JSON.stringify(steps[3]));
await E(() => __sim.v4.flip(__sim.units.units.at(-1)));
await page.screenshot({ path: `${OUT}/05e-pinrose-added.png` });
await page.keyboard.press('Delete');
await page.waitForTimeout(100);
ok('Delete removes the selected Pinrose', await E(() => __sim.units.units.length === 50));
await page.keyboard.press('Control+z');
ok('Ctrl+Z brings it back', await E(() => __sim.units.units.length === 51));
// remove an original unit with the button, then undo everything back to the file's 50
await E(() => { const s = __sim; s.select([s.units.units.findIndex((u) => u.id === 'U18')]); s.app.v4RemoveUnits(); });
ok('"Remove Pinrose" button removes a unit (ceiling unit U18)', await E(() => !__sim.units.units.some((u) => u.id === 'U18') && __sim.units.units.length === 50));
await page.keyboard.press('Control+z');
ok('…and Ctrl+Z restores it', await E(() => __sim.units.units.some((u) => u.id === 'U18')));
// drag: a Pinrose dragged along the wall jumps to the middle of the channel piece under the cursor
const dr = await E(() => { const s = __sim, i = s.units.units.findIndex((u) => u.id === 'U21'); const u = s.units.units[i]; s.viewWall(u.wall); const p = s.units.pickPoint(i); const V = s.v4; const f = V.unitFrame(u); return { i, wall: u.wall, from: __scr(p), to: __scr(V.world(u.wall, 'wall', f.c[0] + 85, f.c[1] + 10, 1)) }; });
await page.waitForTimeout(200);
await page.mouse.move(dr.from[0], dr.from[1]); await page.mouse.down();
await page.mouse.move((dr.from[0] + dr.to[0]) / 2, (dr.from[1] + dr.to[1]) / 2, { steps: 4 }); await page.mouse.move(dr.to[0], dr.to[1], { steps: 4 }); await page.mouse.up();
await page.waitForTimeout(150);
const dc = await E((i) => { const s = __sim, u = s.units.units[i]; return { id: u.id, s: u.s, c: s.v4.check([u]).units[0] }; }, dr.i);
ok('drag: the Pinrose jumps along the channels and stays on one', dc.c.ok, `${dc.id} s=${dc.s} on ${dc.c.line}`);
await page.keyboard.press('Control+z');
ok('Ctrl+Z undoes the drag', await E(() => __sim.v4.check().bad.length === 0 && __sim.units.units.length === 51));
await E(() => { const s = __sim; s.select([s.units.units.length - 1]); s.app.v4RemoveUnits(); s.select([]); });

// ---------------------------------------------------------------- 7. kept per version in this browser; Export / Import
await E(() => { const V = __sim.v4; V.select(V.lines.find((l) => l.kind === 'c').id); __sim.app.v4RemoveSelected(); });
await page.waitForTimeout(700);
await page.reload();
await boot();
await E(() => __sim.openVersion4(false)); // the sim opens on Version 5 now; Version 4 keeps its own saved entry
const keep = await E(() => ({ ver: __sim.app.versionName, n: __sim.v4.lines.length, u: __sim.units.units.length }));
ok('an edit is kept in localStorage for Version 4 (after reload: 226 lines, 50 units)', keep.ver === 'Version 4 square grid' && keep.n === 226 && keep.u === 50, JSON.stringify(keep));
const [dl] = await Promise.all([page.waitForEvent('download'), E(() => __sim.app.v4Export())]);
const exp = JSON.parse(fs.readFileSync(await dl.path(), 'utf8'));
ok('⬇ Export JSON downloads the grid file schema (types, lines, units)', Array.isArray(exp.types) && exp.lines.length === 226 && exp.units.length === 50 && exp.units.every((u) => 'wall' in u && 'surf' in u && 's' in u && ('h' in u || 'd' in u) && 'rot' in u && 'tilt' in u), `${dl.suggestedFilename()} · ${exp.lines.length} lines · ${exp.units.length} units`);
await E((t) => __sim.app.v4Import(t), JSON.stringify(DATA));
const imp = await E(() => ({ n: __sim.v4.lines.length, u: __sim.units.units.length, bad: __sim.v4.check().bad.length, R: __sim.v4.readout().total }));
ok('⬆ Import JSON (the original file) -> 227 lines, 50 units, all on a channel', imp.n === 227 && imp.u === 50 && imp.bad === 0, JSON.stringify(imp));

// ---------------------------------------------------------------- 8. other versions still open, never two on top of each other
const sw = await E(() => {
  const s = __sim, o = JSON.parse(localStorage.getItem('pinrose.versions'));
  const st = () => ({ v4: s.v4.state.on, sponge: s.sponge.state.on, units: s.units.units.length });
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json); const v3 = st();
  s.app.openVersion('Version 2 (Eily, 2.12)', o['Version 2 (Eily, 2.12)'].json); const v2 = st();
  s.app.openVersion('Version 1 (Eily, 28.11)', o['Version 1 (Eily, 28.11)'].json); const v1 = st();
  const o2 = JSON.parse(localStorage.getItem('pinrose.versions'));
  s.app.openVersion('Version 4 square grid', o2['Version 4 square grid'].json); const v4 = st();
  return { v1, v2, v3, v4, v4lines: s.v4.lines.length, v3untouched: o2['Version 3 sponge grid'].json === o['Version 3 sponge grid'].json };
});
ok('Version 3 opens with the sponge grid only', sw.v3.sponge && !sw.v3.v4, JSON.stringify(sw.v3));
ok('Versions 1 / 2 open without the Version 4 channels', !sw.v1.v4 && !sw.v2.v4, JSON.stringify({ v1: sw.v1, v2: sw.v2 }));
ok('Version 4 opens again with its channels only (sponge off)', sw.v4.v4 && !sw.v4.sponge && sw.v4lines === 227, JSON.stringify(sw.v4));
ok('opening other versions does not overwrite them', sw.v3untouched);

// panel crop
const panel = await page.locator('details.sec', { hasText: 'Version 4' }).first();
await panel.screenshot({ path: `${OUT}/07-panel.png` });
ok('no page errors', !logs.some((l) => l.startsWith('pageerror') || l.startsWith('error')), logs.slice(0, 5).join(' | '));
console.log(fails ? `${fails} FAILED` : 'ALL PASS', '· screenshots in', OUT);
await browser.close();
process.exit(fails ? 1 : 0);
