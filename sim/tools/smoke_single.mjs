import { chromium } from 'playwright-core';
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist'] });
const page = await (await browser.newContext({ viewport: { width: 1400, height: 800 } })).newPage();
const logs = [];
page.on('pageerror', (e) => logs.push('pageerror: ' + e.message));
page.on('console', (m) => { if (m.type() === 'error') logs.push(m.text()); });
await page.goto('file://' + process.argv[2]);
await page.waitForFunction(() => document.body.classList.contains('ready'), null, { timeout: 30000 });
await page.waitForTimeout(800);
const r = await page.evaluate(() => {
  const s = __sim, V = s.v4;
  const grid = () => { const R = V.readout(), C = V.check(); return { version: s.app.versionName, v5: V.v5, on: V.state.on, sponge: s.sponge.state.on, lines: V.lines.length, units: s.units.units.length, total: R.total.toFixed(1), thin: R.thin.toFixed(1), thick: R.thick.toFixed(1), nThick: R.nThick, onChannel: C.n - C.bad.length, minEndMm: C.minEndMm, stubs: V.stubs.count, types: V.typeCounts(s.units.units).by }; };
  // opens on Version 7: the measured space, 60 Pinroses, sockets; + the 3D demo version
  const CF7 = V.checkFree(), SR = s.app.socketReport(), L7 = s.space.lengths();
  const v7 = { version: s.app.versionName, room: s.room.id, H: s.room.wallHeight, lines: V.lines.length, units: s.units.units.length, anglesOk: CF7.n - CF7.bad.length, sockets: SR.sockets, unitsOnSockets: SR.units.length, paths: s.space.paths.length };
  s.openVersion7Demo(false);
  const v7d = { version: s.app.versionName, paths: s.space.paths.length, units: s.units.units.length, air: s.units.units.filter((u) => u.wall === 'AIR').length, onChannel: s.space.checkUnits(s.units.units).bad.length === 0, spaceM: +(s.space.lengths().thin + s.space.lengths().thick).toFixed(2) };
  // Version 6: inner squares, 60 Pinroses on the 9 v17 types (channel point on the line), uncut v17 cover (old room)
  s.openVersion6(false);
  const CF6 = V.checkFree();
  const v6 = { version: s.app.versionName, room: s.room.id, v6: V.v6, lines: V.lines.length, units: s.units.units.length, thin: V.readout().thin.toFixed(1), thick: V.readout().thick.toFixed(1), coverSet: s.units.coverSet, v17: s.units.v15.v17.count, anglesOk: CF6.n - CF6.bad.length, types: V.typeCounts(s.units.units).by };
  const o = JSON.parse(localStorage.getItem('pinrose.versions'));
  // Version 5: free placement, uncut v15 cover, thick ceiling-grid lines
  s.app.openVersion('Version 5 - v15 units (7 angles) + thick ceiling-grid lines', o['Version 5 - v15 units (7 angles) + thick ceiling-grid lines'].json);
  const CF = V.checkFree();
  const v5 = { ...grid(), free: V.free, v15On: s.units.v15On, uncut: s.units.v15.uncut.count, anglesOk: CF.n - CF.bad.length, maxAngleErr: CF.maxErrDeg, gaps: V.unitGaps().byLine.size };
  // Version 4 (7 printed types, stubs) still opens
  s.app.openVersion('Version 4 square grid', o['Version 4 square grid'].json);
  const v4 = { ...grid(), v15On: s.units.v15On };
  // Version 3 (sponge grid) still opens, seated on its channels
  s.app.openVersion('Version 3 sponge grid', o['Version 3 sponge grid'].json);
  const SC = s.sponge.seatCheck(s.units);
  const v3 = { gridOn: V.state.on, sponge: s.sponge.state.on, units: s.units.units.length, seatCheck: { n: SC.n, crossBoth: SC.units.every((u) => u.sides.every((x) => x.cross && x.onSeg && x.rendered)) } };
  return { v7, v7d, v6, v5, v4, v3, versions: Object.keys(o) };
});
console.log(JSON.stringify(r), logs.length ? logs : 'no errors');
await browser.close();
